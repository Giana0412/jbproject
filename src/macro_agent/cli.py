from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None  # type: ignore

from common.grounded_output import finalize_agent_output
from common.output_paths import agent_output_path, company_dir_from_name, rel_project_path, write_json
from common.data_paths import (
    DATA_DIR,
    ROOT_DIR,
    company_config_path,
    company_name as canonical_company_name,
    macro_common_dir,
)

from .runners.ecos_runner import run as run_ecos
from .runners.fred_runner import run as run_fred
from .runners.regulation_news_runner import run as run_regulation_news
from .runners.rareearth_helium_runner import run as run_rareearth_helium


RUNNER_MAP = {
    "ecos": run_ecos,
    "fred": run_fred,
    "regulation_news": run_regulation_news,
    "rareearth_helium": run_rareearth_helium,
}


MACRO_ARTIFACT_PATTERNS = (
    "ecos_*.csv",
    "ext_*.csv",
    "뉴스_*.csv",
    "규제_*.csv",
    "헬륨_*.csv",
    "희토류_*.csv",
    "macro_*.csv",
    "macro_*.json",
)


def _prepare_macro_output_dir() -> Path:
    """Create and export the canonical macro artifact directory."""
    out_dir = macro_common_dir(create=True)
    os.environ["ALPHAPROVE_MACRO_OUTPUT_DIR"] = str(out_dir)
    return out_dir


def _move_macro_root_artifacts() -> list[dict[str, str]]:
    """Move macro CSV/JSON files into data/common/macro.

    Some raw macro scripts may still write files directly under:
        - data/
        - project root/

    This function cleans both locations after each macro task.
    """
    out_dir = macro_common_dir(create=True)
    moved: list[dict[str, str]] = []

    search_roots = [DATA_DIR, ROOT_DIR]

    for base in search_roots:
        for pattern in MACRO_ARTIFACT_PATTERNS:
            for src in base.glob(pattern):
                if not src.is_file():
                    continue

                try:
                    if src.parent.resolve() == out_dir.resolve():
                        continue
                except Exception:
                    pass

                dst = out_dir / src.name

                try:
                    if dst.exists():
                        dst.unlink()
                    shutil.move(str(src), str(dst))
                    moved.append(
                        {
                            "source": rel_project_path(src),
                            "target": rel_project_path(dst),
                        }
                    )
                except Exception as exc:
                    moved.append(
                        {
                            "source": rel_project_path(src),
                            "target": rel_project_path(dst),
                            "error": str(exc),
                        }
                    )

    return moved


def _display_name_from_company_dir(company_dir: str, fallback: str | None = None) -> str:
    if fallback and fallback.strip():
        return fallback.strip()

    cfg_path = company_config_path(company_dir)

    if yaml is not None and cfg_path.exists():
        try:
            data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        except UnicodeDecodeError:
            data = yaml.safe_load(cfg_path.read_text(encoding="utf-8-sig")) or {}
        except Exception:
            data = {}

        for key in ("display_name", "output_name", "corp_name", "name"):
            value = str(data.get(key) or "").strip()
            if value:
                return value

    return canonical_company_name(company_dir)


def _clean(value: Any, limit: int = 700) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())[:limit]


def _add_ev(
    rows: list[dict],
    *,
    source: str,
    metric: str,
    value: Any,
    unit: str | None = None,
    snippet: str = "",
) -> None:
    text = _clean(snippet, 320)

    if not text:
        text = f"{metric} 값은 {value}{unit or ''}입니다."

    rows.append(
        {
            "evidence_id": f"macro.ev.{len(rows) + 1:03d}",
            "source_type": "macro",
            "source": source,
            "metric": metric,
            "value": value if isinstance(value, (int, float)) and not isinstance(value, bool) else None,
            "unit": unit,
            "period": None,
            "snippet": text,
        }
    )


def _build_macro_evidences(outputs: dict[str, str], errors: list[str]) -> list[dict]:
    rows: list[dict] = []

    total_count = len(outputs)
    error_count = len(errors)
    success_count = max(total_count - error_count, 0)

    _add_ev(
        rows,
        source="macro_runner",
        metric="task_total_count",
        value=total_count,
        unit="count",
        snippet=f"매크로 에이전트에서 실행 대상 task 수는 {total_count}건입니다.",
    )
    _add_ev(
        rows,
        source="macro_runner",
        metric="task_success_count",
        value=success_count,
        unit="count",
        snippet=f"매크로 에이전트에서 오류 없이 완료된 task 수는 {success_count}건입니다.",
    )
    _add_ev(
        rows,
        source="macro_runner",
        metric="task_error_count",
        value=error_count,
        unit="count",
        snippet=f"매크로 에이전트에서 오류가 발생한 task 수는 {error_count}건입니다.",
    )

    for task_name, output in outputs.items():
        preview = _clean(output or "출력 없음", 320)

        if not preview:
            continue
        if "실행 오류" in preview or "Traceback" in preview:
            continue

        _add_ev(
            rows,
            source=f"{task_name}_runner_output",
            metric=task_name,
            value=None,
            unit=None,
            snippet=f"{task_name} 매크로 runner 출력 요약: {preview}",
        )

    return rows


def _claimable_evidence(ev: dict) -> bool:
    snippet = _clean(ev.get("snippet"), 320)

    if not snippet:
        return False

    if any(bad in snippet for bad in ["확인 불가", "입력해", "제공해", "요청", "예시", "Traceback"]):
        return False

    source_type = str(ev.get("source_type") or "").lower()
    if source_type in {"agent_output_unverified", "llm_only", "self_generated"}:
        return False

    return True


def _claims_from_evidences(evidences: list[dict], *, agent_name: str) -> list[dict]:
    claims: list[dict] = []

    for ev in evidences:
        if not _claimable_evidence(ev):
            continue

        snippet = _clean(ev.get("snippet"), 300)

        claims.append(
            {
                "claim_id": f"{agent_name}.cl.{len(claims) + 1:03d}",
                "text": snippet,
                "evidence_ids": [ev.get("evidence_id")],
            }
        )

        if len(claims) >= 6:
            break

    return claims


def _save_macro_packet(company: str, packet: dict[str, Any], company_dir: str | None = None) -> dict[str, str]:
    company_dir = company_dir_from_name(company_dir or company)

    primary = agent_output_path(company_dir, "macro", f"{company_dir}_macro.json")
    packet_path = agent_output_path(company_dir, "macro", f"{company_dir}_macro_agent_packet.json")

    write_json(primary, packet)
    write_json(packet_path, packet)

    return {
        "macro_json": rel_project_path(primary),
        "macro_agent_packet_json": rel_project_path(packet_path),
    }


def run_all_macro_tasks(company: str, company_dir: str | None = None) -> dict:
    """Run all macro tasks and return standardized macro packet."""
    company_dir = company_dir_from_name(company_dir or company)
    company = _display_name_from_company_dir(company_dir, company)

    outputs: dict[str, str] = {}
    errors: list[str] = []

    macro_artifact_dir = _prepare_macro_output_dir()
    moved_artifacts: list[dict[str, str]] = []

    for task_name, runner_fn in RUNNER_MAP.items():
        old_stdout = sys.stdout
        sys.stdout = buf = io.StringIO()

        try:
            runner_fn()
            outputs[task_name] = buf.getvalue().strip()
        except Exception as task_err:
            outputs[task_name] = f"실행 오류: {task_err}"
            errors.append(f"[{task_name}] {task_err}")
        finally:
            sys.stdout = old_stdout
            moved_artifacts.extend(_move_macro_root_artifacts())

    evidences = _build_macro_evidences(outputs, errors)
    claims = _claims_from_evidences(evidences, agent_name="macro")

    if claims:
        summary = " ".join(claim["text"] for claim in claims[:3])[:700]
    else:
        summary = f"{company} 매크로 분석에서 검증 가능한 원천 근거가 부족합니다."

    packet = {
        "agent": "macro",
        "company_name": company,
        "company": company,
        "company_dir": company_dir,
        "opinion": "보유",
        "confidence": None,
        "summary": summary,
        "key_points": [claim["text"] for claim in claims[:3]],
        "risks": [],
        "claims": claims,
        "evidences": evidences,
        "evidence": evidences,
        "raw_payload": {
            "outputs": outputs,
            "errors": errors,
            "macro_artifact_dir": rel_project_path(macro_artifact_dir),
            "moved_macro_artifacts": moved_artifacts,
        },
    }

    packet = finalize_agent_output(
        packet,
        agent_name="macro",
        company_name=company,
    )

    try:
        saved = _save_macro_packet(company, packet, company_dir=company_dir)
        packet.setdefault("output_files", {}).update(saved)
    except Exception as exc:
        print(f"[macro] output 저장 실패: {exc}")

    return packet


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Macro Agent - 거시경제 리포트 생성")

    parser.add_argument(
        "--company-dir",
        type=str,
        required=False,
        help="회사 slug/폴더명 예: nepes, hanmi, hansol, duksan, ltc",
    )
    parser.add_argument(
        "--company",
        type=str,
        required=False,
        help="표시용 회사명 예: 네패스",
    )
    parser.add_argument(
        "--task",
        required=False,
        choices=sorted(RUNNER_MAP.keys()),
        help="선택 실행할 매크로 작업 이름. 생략하면 전체 task 실행",
    )

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # Old style compatibility:
    # python main.py macro --task ecos
    if args.task and not (args.company_dir or args.company):
        _prepare_macro_output_dir()
        RUNNER_MAP[args.task]()
        _move_macro_root_artifacts()
        return 0

    company_dir = company_dir_from_name(args.company_dir or args.company or "nepes")
    company_name = _display_name_from_company_dir(company_dir, args.company)

    if args.task:
        outputs: dict[str, str] = {}
        errors: list[str] = []

        macro_artifact_dir = _prepare_macro_output_dir()
        moved_artifacts: list[dict[str, str]] = []

        old_stdout = sys.stdout
        sys.stdout = buf = io.StringIO()

        try:
            RUNNER_MAP[args.task]()
            outputs[args.task] = buf.getvalue().strip()
        except Exception as task_err:
            outputs[args.task] = f"실행 오류: {task_err}"
            errors.append(f"[{args.task}] {task_err}")
        finally:
            sys.stdout = old_stdout
            moved_artifacts.extend(_move_macro_root_artifacts())

        evidences = _build_macro_evidences(outputs, errors)

        packet = {
            "agent": "macro",
            "company_name": company_name,
            "company": company_name,
            "company_dir": company_dir,
            "opinion": "보유",
            "confidence": None,
            "summary": outputs.get(args.task, "")[:700] or f"{company_name} 단일 macro task를 실행했습니다.",
            "key_points": [],
            "risks": [],
            "claims": _claims_from_evidences(evidences, agent_name="macro"),
            "evidences": evidences,
            "evidence": evidences,
            "raw_payload": {
                "outputs": outputs,
                "errors": errors,
                "task": args.task,
                "macro_artifact_dir": rel_project_path(macro_artifact_dir),
                "moved_macro_artifacts": moved_artifacts,
            },
        }

        packet = finalize_agent_output(packet, agent_name="macro", company_name=company_name)
        saved = _save_macro_packet(company_name, packet, company_dir=company_dir)
        packet.setdefault("output_files", {}).update(saved)
    else:
        packet = run_all_macro_tasks(company_name, company_dir=company_dir)

    print(json.dumps(packet, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())