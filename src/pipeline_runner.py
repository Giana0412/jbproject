from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Sequence

from common.stdio import configure_utf8_stdio
from data_intake.runner import run_data_intake
from chair_agent.graph import build_chair_graph

configure_utf8_stdio()


DEFAULT_PIPELINE_AGENTS = "macro,market,issue,finance,tech,valuation"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run the full AlphaProve flow: data_intake -> 6 specialist agents "
            "-> First Auditor -> Chair report."
        )
    )
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--agents", default=DEFAULT_PIPELINE_AGENTS)
    parser.add_argument("--skip-network", action="store_true", help="intake 단계에서 가능한 네트워크 수집을 생략")
    parser.add_argument("--force-fetch", action="store_true", help="intake 단계에서 원천 데이터 재수집 강제")
    parser.add_argument("--tech-max-patents", type=int, default=None)
    parser.add_argument("--tech-sleep-sec", type=float, default=None)
    parser.add_argument("--tech-timeout", type=int, default=None)
    parser.add_argument("--stop-on-intake-error", action="store_true")
    parser.add_argument("--fail-open", action="store_true", help="Auditor가 실패해도 Chair 보고서 생성을 시도")
    parser.add_argument("--json", action="store_true", help="최종 state 요약 JSON 출력")
    args = parser.parse_args(argv)

    if args.fail_open:
        os.environ["AUDITOR_FIRST_FAIL_OPEN"] = "1"

    print("=" * 88)
    print(f"AlphaProve Full Pipeline 시작: {args.company} / {args.company_dir}")
    print("단계: data_intake -> 6 agents(finance/market/tech/valuation/issue/macro) -> auditor -> chair")
    print("=" * 88)

    intake_result = run_data_intake(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        agents=[a.strip() for a in args.agents.replace(";", ",").split(",") if a.strip()],
        continue_on_error=not args.stop_on_intake_error,
        tech_max_patents=args.tech_max_patents,
        tech_sleep_sec=args.tech_sleep_sec,
        tech_timeout=args.tech_timeout,
        tech_force_fetch=args.force_fetch,
        tech_skip_network=args.skip_network,
        tech_skip_agent=False,
    )

    graph = build_chair_graph()

    # Data Intake already ran above. Chair must NOT run it again.
    # Set both state and temporary env guards so the no-rerun contract is honored
    # even if an older chair graph is still imported from cache or another path.
    previous_disable = os.environ.get("CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS")
    previous_run = os.environ.get("CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS")
    os.environ["CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS"] = "1"
    os.environ["CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS"] = "0"
    try:
        state = graph.invoke(
            {
                "company_dir": args.company_dir,
                "company": args.company,
                "run_data_intake": False,
                "data_intake_result": intake_result,
                "pipeline_data_intake_already_ran": True,
            }
        )
    finally:
        if previous_disable is None:
            os.environ.pop("CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS", None)
        else:
            os.environ["CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS"] = previous_disable
        if previous_run is None:
            os.environ.pop("CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS", None)
        else:
            os.environ["CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS"] = previous_run

    report = state.get("chair_report") or ""
    print("=" * 88)
    print("[Pipeline] 완료")
    print(f"[Pipeline] data_intake_status={intake_result.get('status')}")
    print(f"[Pipeline] opinions={len(state.get('opinions') or [])}")
    print(f"[Pipeline] report_chars={len(report)}")
    print("=" * 88)

    if args.json:
        payload: dict[str, Any] = {
            "company_dir": args.company_dir,
            "company": args.company,
            "data_intake_status": intake_result.get("status"),
            "opinion_agents": [o.get("agent") for o in (state.get("opinions") or []) if isinstance(o, dict)],
            "auditor_result": state.get("auditor_result"),
            "report_chars": len(report),
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
