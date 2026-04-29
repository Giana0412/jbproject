from __future__ import annotations

import argparse
import io
import sys
from typing import Any

from common.grounded_output import finalize_agent_output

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


def run_all_macro_tasks(company: str) -> dict:
    """4개 매크로 task를 모두 실행하고 표준 JSON 의견서를 반환합니다."""
    outputs: dict[str, str] = {}
    errors: list[str] = []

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
        "opinion": "해당없음",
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
        },
    }

    packet = finalize_agent_output(
        packet,
        agent_name="macro",
        company_name=company,
    )

    return packet


def build_parser():
    parser = argparse.ArgumentParser(description="매크로 에이전트 실행기")
    parser.add_argument(
        "--task",
        required=True,
        choices=sorted(RUNNER_MAP.keys()),
        help="실행할 매크로 작업 이름",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    RUNNER_MAP[args.task]()
