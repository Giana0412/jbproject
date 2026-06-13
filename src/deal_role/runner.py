from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from .prompts import DEAL_ROLE_BUSINESS_OPPORTUNITY_LENS_PROMPT_KO
from .rules import build_policy_context

AGENT_NAME = "deal_role"
DISPLAY_NAME = "Deal Role & Business Opportunity Lens"


FORBIDDEN_OUTPUT_KEYS = {
    "research_basis",
    "source_catalog",
    "active_source_basis",
    "required_evidence",
    "missing_evidence",
    "evidence_to_collect",
    "commercial_evidence",
    "role_evidence_hits",
    "required_evidence_by_role",
    "risk_flags_by_role",
}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _load_json(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"input file not found: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("input JSON must be an object")
    return data


def _resolve_out_dir(company_dir: str, field: str = "반도체", out_dir: str | None = None) -> Path:
    if out_dir:
        path = Path(out_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    try:
        from common.data_paths import company_agent_dir  # type: ignore

        return company_agent_dir(company_dir, AGENT_NAME, create=True)
    except Exception:
        root = Path(os.getenv("ALPHAPROVE_ROOT", Path.cwd()))
        path = root / "data" / field / company_dir / AGENT_NAME
        path.mkdir(parents=True, exist_ok=True)
        return path


def _render_list(lines: list[str], value: Any) -> None:
    if isinstance(value, list):
        if not value:
            lines.append("- 없음")
        else:
            lines.extend(f"- {item}" for item in value)
    else:
        lines.append(str(value))


def _remove_forbidden_keys(value: Any) -> Any:
    """이 버전에서 출력하지 않기로 한 evidence/source 계열 키를 재귀적으로 제거한다."""
    if isinstance(value, dict):
        return {
            key: _remove_forbidden_keys(item)
            for key, item in value.items()
            if key not in FORBIDDEN_OUTPUT_KEYS
        }
    if isinstance(value, list):
        return [_remove_forbidden_keys(item) for item in value]
    return value


def _to_markdown(payload: dict[str, Any]) -> str:
    ctx = payload.get("deal_role_policy_context", payload)
    lines = ["# Deal Role & Business Opportunity Lens", ""]
    lines.append(f"- generated_at: {payload.get('generated_at', '')}")
    lines.append(f"- primary_role: {ctx.get('primary_role', '')}")
    lines.append(f"- secondary_roles: {', '.join(ctx.get('secondary_roles') or [])}")
    lines.append(f"- role_confidence: {ctx.get('role_confidence', '')}")
    lines.append(f"- source_policy_version: {ctx.get('source_policy_version', '')}")
    lines.append("")

    section_order = [
        ("Role Reason", "role_reason"),
        ("Core Question", "core_question"),
        ("Business Opportunity Tags", "business_opportunity_tags"),
        ("Primary Agents", "primary_agents"),
        ("Supporting Agents", "supporting_agents"),
        ("Decision Questions", "decision_questions"),
        ("Scoring Dimensions", "scoring_dimensions"),
        ("Risk Flags", "risk_flags"),
        ("Exclusion Rules", "exclusion_rules"),
        ("Next-Best-Action Focus", "next_best_action_focus"),
        ("Post-Monitoring Focus", "post_monitoring_focus"),
    ]
    for title, key in section_order:
        lines.append(f"## {title}")
        value = ctx.get(key) or []
        if key in {"role_reason", "core_question"}:
            lines.append(str(value))
        else:
            _render_list(lines, value)
        lines.append("")

    for title, key in [
        ("Affiliate Mapping Hint", "affiliate_mapping_hint"),
        ("JB Affiliate Alignment", "jb_affiliate_alignment"),
        ("Auditor Handoff", "auditor_handoff"),
        ("Role Scores", "role_scores"),
        ("Role Trigger Hits", "role_trigger_hits"),
        ("DMA Role Priors", "dma_role_priors"),
        ("DMA Inputs", "dma_inputs"),
        ("DMA Handoff", "dma_handoff"),
    ]:
        lines.append(f"## {title}")
        lines.append("```json")
        lines.append(json.dumps(ctx.get(key, {}), ensure_ascii=False, indent=2))
        lines.append("```")
        lines.append("")

    lines.append("## Next Router Instruction")
    lines.append(str(ctx.get("next_router_instruction", "")))
    lines.append("")
    return "\n".join(lines)


def run_deal_role(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    input_payload: dict[str, Any] | None = None,
    deal_summary: str | None = None,
    routing_signals: list[str] | None = None,
    out_dir: str | None = None,
    write_files: bool = True,
    **_: Any,
) -> dict[str, Any]:
    """Build and optionally save the 0단계 policy_context.

    이 함수는 기존 11개 Agent의 schema를 수정하지 않는다.
    0단계 업무 Role과 JB Affiliate Router에 넘길 맥락만 생성한다.
    """
    payload: dict[str, Any] = dict(input_payload or {})
    payload.setdefault("company_dir", company_dir)
    payload.setdefault("company", company)
    payload.setdefault("field", field)
    if deal_summary:
        payload["deal_summary"] = deal_summary
    if routing_signals:
        payload["routing_signals"] = routing_signals

    context = build_policy_context(payload)
    output: dict[str, Any] = {
        "agent": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "generated_at": _now(),
        **context.to_policy_payload(),
        "output_files": {},
    }
    output = _remove_forbidden_keys(output)

    if write_files:
        target = _resolve_out_dir(company_dir, field=field, out_dir=out_dir)
        json_path = target / "deal_role_policy_context.json"
        md_path = target / "deal_role_policy_context.md"
        prompt_path = target / "deal_role_prompt_snapshot.md"

        json_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(_to_markdown(output), encoding="utf-8")
        prompt_path.write_text(DEAL_ROLE_BUSINESS_OPPORTUNITY_LENS_PROMPT_KO, encoding="utf-8")

        output["output_files"] = {
            "policy_context_json": str(json_path),
            "policy_context_md": str(md_path),
            "prompt_snapshot_md": str(prompt_path),
        }
        output = _remove_forbidden_keys(output)
        json_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    return output


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run 0단계 Deal Role & Business Opportunity Lens.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--input", help="0단계 입력 JSON 파일 경로")
    parser.add_argument("--summary", help="딜 요약 텍스트")
    parser.add_argument("--signals", default="", help="쉼표로 구분한 routing signals")
    parser.add_argument("--flags", default="", help="이전 실행 예시 호환용 별칭. --signals와 합쳐서 처리")
    parser.add_argument("--out-dir", help="출력 폴더. 미지정 시 data/<field>/<company_dir>/deal_role")
    parser.add_argument("--no-write", action="store_true", help="파일 저장 없이 stdout만 출력")
    parser.add_argument("--print-prompt", action="store_true", help="0단계 시스템 프롬프트만 출력")
    args = parser.parse_args(argv)

    if args.print_prompt:
        print(DEAL_ROLE_BUSINESS_OPPORTUNITY_LENS_PROMPT_KO)
        return 0

    payload = _load_json(args.input)
    signals = [item.strip() for item in f"{args.signals},{args.flags}".split(",") if item.strip()]
    result = run_deal_role(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        input_payload=payload,
        deal_summary=args.summary,
        routing_signals=signals,
        out_dir=args.out_dir,
        write_files=not args.no_write,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
