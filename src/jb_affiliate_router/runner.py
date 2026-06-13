from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from .prompts import JB_AFFILIATE_ROUTER_SYSTEM_PROMPT_KO
from .rules import build_jb_affiliate_routing_context, load_deal_role_context

AGENT_NAME = "jb_affiliate_router"
DISPLAY_NAME = "JB Affiliate Router"
DEFAULT_FIELD = "반도체"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"JSON object expected: {path}")
    return data


def _resolve_company_agent_dir(company_dir: str, agent: str, field: str, out_dir: str | None = None) -> Path:
    if out_dir:
        path = Path(out_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    try:
        from common.data_paths import company_agent_dir  # type: ignore

        return company_agent_dir(company_dir, agent, create=True)
    except Exception:
        root = Path(os.getenv("ALPHAPROVE_ROOT", Path.cwd()))
        path = root / "data" / field / company_dir / agent
        path.mkdir(parents=True, exist_ok=True)
        return path


def _candidate_deal_role_paths(company_dir: str, field: str) -> list[Path]:
    candidates: list[Path] = []
    try:
        from common.data_paths import company_agent_dir  # type: ignore

        candidates.append(company_agent_dir(company_dir, "deal_role", create=False) / "deal_role_policy_context.json")
    except Exception:
        pass

    root = Path(os.getenv("ALPHAPROVE_ROOT", Path.cwd()))
    candidates.extend(
        [
            root / "data" / field / company_dir / "deal_role" / "deal_role_policy_context.json",
            Path.cwd() / "data" / field / company_dir / "deal_role" / "deal_role_policy_context.json",
        ]
    )

    unique: list[Path] = []
    seen: set[str] = set()
    for path in candidates:
        key = str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _resolve_deal_role_json(company_dir: str, field: str, explicit_path: str | None = None) -> Path:
    if explicit_path:
        path = Path(explicit_path)
        if not path.exists():
            raise FileNotFoundError(f"--deal-role-json not found: {path}")
        return path

    for path in _candidate_deal_role_paths(company_dir, field):
        if path.exists():
            return path

    searched = "\n".join(f"- {p}" for p in _candidate_deal_role_paths(company_dir, field))
    raise FileNotFoundError(
        "deal_role_policy_context.json을 찾지 못했습니다. 먼저 0단계 deal_role을 실행하거나 "
        "--deal-role-json으로 경로를 직접 지정하세요.\n검색 경로:\n" + searched
    )


def _render_list(lines: list[str], value: Any) -> None:
    items = value if isinstance(value, list) else []
    if not items:
        lines.append("- 없음")
        return
    lines.extend(f"- {item}" for item in items)


def _to_markdown(payload: dict[str, Any]) -> str:
    ctx = payload.get("jb_affiliate_routing_context", payload)
    lines = ["# JB Affiliate Router", ""]
    lines.append(f"- generated_at: {payload.get('generated_at', '')}")
    lines.append(f"- router_policy_version: {ctx.get('router_policy_version', '')}")
    lines.append(f"- joint_review_required: {ctx.get('joint_review_required', False)}")
    lines.append("")

    for title, key in [
        ("Primary Affiliate Candidates", "primary_affiliate_candidates"),
        ("Secondary Affiliate Candidates", "secondary_affiliate_candidates"),
        ("Group Coordinator Candidates", "group_coordinator_candidates"),
        ("Monitor Only Affiliates", "monitor_only_affiliates"),
        ("Deferred Affiliates", "deferred_affiliates"),
    ]:
        lines.append(f"## {title}")
        _render_list(lines, ctx.get(key) or [])
        lines.append("")

    lines.append("## Routing Reason")
    lines.append(str(ctx.get("routing_reason", "")))
    lines.append("")

    for title, key in [
        ("Affiliate Routing Matrix", "affiliate_routing_matrix"),
        ("Specialist Activation Plan", "specialist_activation_plan"),
        ("Intake Activation Plan", "intake_activation_plan"),
        ("Next-Best-Action Seed", "next_best_action_seed"),
        ("Post-Monitoring Seed", "post_monitoring_seed"),
        ("Auditor Handoff", "auditor_handoff"),
        ("Chair Handoff", "chair_handoff"),
        ("Role Inputs", "role_inputs"),
        ("Upstream Deal Role DMA", "upstream_deal_role_dma"),
        ("Router DMA Inputs", "router_dma_inputs"),
        ("Router DMA Handoff", "router_dma_handoff"),
    ]:
        lines.append(f"## {title}")
        lines.append("```json")
        lines.append(json.dumps(ctx.get(key, {}), ensure_ascii=False, indent=2))
        lines.append("```")
        lines.append("")
    return "\n".join(lines)


def run_jb_affiliate_router(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD,
    deal_role_json: str | None = None,
    deal_role_payload: dict[str, Any] | None = None,
    out_dir: str | None = None,
    write_files: bool = True,
    compat_copy_to_jb_business: bool = False,
    **_: Any,
) -> dict[str, Any]:
    if deal_role_payload is None:
        deal_role_path = _resolve_deal_role_json(company_dir, field, deal_role_json)
        deal_role_context = load_deal_role_context(deal_role_path)
        deal_role_path_str = str(deal_role_path)
    else:
        deal_role_context = deal_role_payload
        deal_role_path_str = "<in-memory>"

    context = build_jb_affiliate_routing_context(deal_role_context)
    output: dict[str, Any] = {
        "agent": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "deal_role_context_path": deal_role_path_str,
        "generated_at": _now(),
        **context.to_payload(),
        "output_files": {},
    }

    if write_files:
        target = _resolve_company_agent_dir(company_dir, AGENT_NAME, field, out_dir=out_dir)
        json_path = target / "jb_affiliate_routing_context.json"
        md_path = target / "jb_affiliate_routing_context.md"
        prompt_path = target / "jb_affiliate_router_prompt_snapshot.md"

        json_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(_to_markdown(output), encoding="utf-8")
        prompt_path.write_text(JB_AFFILIATE_ROUTER_SYSTEM_PROMPT_KO, encoding="utf-8")

        output["output_files"] = {
            "routing_context_json": str(json_path),
            "routing_context_md": str(md_path),
            "prompt_snapshot_md": str(prompt_path),
        }

        if compat_copy_to_jb_business:
            compat_dir = _resolve_company_agent_dir(company_dir, "jb_business", field, out_dir=None)
            compat_path = compat_dir / "jb_affiliate_routing_context.json"
            compat_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
            output["output_files"]["compat_jb_business_copy"] = str(compat_path)

        json_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    return output


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run 1단계 JB Affiliate Router.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--deal-role-json", help="0단계 deal_role_policy_context.json 경로")
    parser.add_argument("--out-dir", help="출력 폴더. 미지정 시 data/<field>/<company>/jb_affiliate_router")
    parser.add_argument("--no-write", action="store_true", help="파일 저장 없이 stdout만 출력")
    parser.add_argument("--print-prompt", action="store_true", help="1단계 시스템 프롬프트만 출력")
    parser.add_argument(
        "--compat-copy-to-jb-business",
        action="store_true",
        help="호환용으로 jb_business 폴더에도 라우팅 JSON 사본 저장",
    )
    args = parser.parse_args(argv)

    if args.print_prompt:
        print(JB_AFFILIATE_ROUTER_SYSTEM_PROMPT_KO)
        return 0

    result = run_jb_affiliate_router(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        deal_role_json=args.deal_role_json,
        out_dir=args.out_dir,
        write_files=not args.no_write,
        compat_copy_to_jb_business=args.compat_copy_to_jb_business,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
