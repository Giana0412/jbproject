from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Any, Sequence

from common.stdio import configure_utf8_stdio
from data_intake.runner import run_data_intake
from chair_agent.graph import build_chair_graph

configure_utf8_stdio()


DEFAULT_PIPELINE_AGENTS = "finance,facility_leasing,liquidity,risk,macro,jb_business,credit_collateral,customer_contract,tech,valuation,market"
SHEETS_BACKEND_VALUES = {"sheets", "google_sheets", "gsheets", "google"}


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_int(name: str, default: int) -> int:
    try:
        value = str(os.getenv(name, "")).strip()
        return int(value) if value else default
    except Exception:
        return default


def _sheets_output_requested() -> bool:
    backend = os.getenv("ALPHAPROVE_CHAIR_OUTPUT_BACKEND", "").strip().lower()
    return backend in SHEETS_BACKEND_VALUES or _env_bool("CHAIR_USE_GOOGLE_SHEETS", False)


def _force_local_chair_history() -> None:
    """Keep full-pipeline runs independent from stale Google Sheets .env values."""
    if _sheets_output_requested():
        return
    os.environ["ALPHAPROVE_HISTORY_BACKEND"] = "local"
    os.environ["ALPHAPROVE_DISABLE_GOOGLE_SHEETS"] = "1"
    os.environ["ALPHAPROVE_CHAIR_OUTPUT_BACKEND"] = "local"
    os.environ["CHAIR_FORCE_LOCAL_OUTPUT"] = "1"
    os.environ["ALPHAPROVE_SHEETS_DB_ONLY"] = "0"
    os.environ["ALPHAPROVE_HISTORY_LOCAL_WRITE_DISABLED"] = "0"
    os.environ.setdefault("CHAIR_FORCE_TEMPLATE_REPORT", "1")



def _split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.replace(";", ",").split(",") if item.strip()]


def _load_json_file(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"JSON object expected: {path}")
    return data


def _extract_inner(payload: dict[str, Any], key: str) -> dict[str, Any]:
    inner = payload.get(key)
    return inner if isinstance(inner, dict) else payload


def _record_context_env(result: dict[str, Any] | None, output_key: str, env_name: str) -> None:
    if not isinstance(result, dict):
        return
    output_files = result.get("output_files")
    if not isinstance(output_files, dict):
        return
    path = output_files.get(output_key)
    if path:
        os.environ[env_name] = str(path)


def _run_optional_deal_role(args: argparse.Namespace) -> dict[str, Any] | None:
    if not args.run_deal_role:
        return None

    try:
        from deal_role.runner import run_deal_role
    except Exception as exc:  # pragma: no cover - only hit when optional module is absent
        raise RuntimeError(
            "--run-deal-role was requested, but src/deal_role is not importable. "
            "Apply the deal_role patch first, or remove --run-deal-role."
        ) from exc

    input_payload = _load_json_file(args.deal_role_input)
    signals = _split_csv(args.deal_role_signals)

    print("[Pipeline] 0단계 Deal Role & Business Opportunity Lens 실행")
    result = run_deal_role(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        input_payload=input_payload,
        deal_summary=args.deal_role_summary,
        routing_signals=signals,
        out_dir=args.deal_role_out_dir,
        write_files=True,
    )
    _record_context_env(result, "policy_context_json", "ALPHAPROVE_DEAL_ROLE_CONTEXT_JSON")

    ctx = _extract_inner(result, "deal_role_policy_context")
    primary_role = ctx.get("primary_role")
    if primary_role:
        os.environ["ALPHAPROVE_DEAL_ROLE_PRIMARY_ROLE"] = str(primary_role)
    print(f"[Pipeline] 0단계 완료: primary_role={primary_role or 'unknown'}")
    return result


def _run_optional_jb_affiliate_router(
    args: argparse.Namespace,
    deal_role_result: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not args.run_jb_affiliate_router:
        return None

    try:
        from jb_affiliate_router.runner import run_jb_affiliate_router
    except Exception as exc:  # pragma: no cover - only hit when optional module is absent
        raise RuntimeError(
            "--run-jb-affiliate-router was requested, but src/jb_affiliate_router is not importable. "
            "Apply the jb_affiliate_router patch first, or remove --run-jb-affiliate-router."
        ) from exc

    print("[Pipeline] 1단계 JB Affiliate Router 실행")
    result = run_jb_affiliate_router(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        deal_role_json=args.deal_role_json,
        deal_role_payload=deal_role_result if deal_role_result is not None else None,
        out_dir=args.jb_affiliate_router_out_dir,
        write_files=True,
        compat_copy_to_jb_business=args.jb_affiliate_router_compat_copy_to_jb_business,
    )
    _record_context_env(result, "routing_context_json", "ALPHAPROVE_JB_AFFILIATE_ROUTING_CONTEXT_JSON")

    ctx = _extract_inner(result, "jb_affiliate_routing_context")
    primary_affiliates = ctx.get("primary_affiliate_candidates") or []
    if primary_affiliates:
        os.environ["ALPHAPROVE_PRIMARY_AFFILIATE_CANDIDATES"] = ",".join(str(x) for x in primary_affiliates)
    print(f"[Pipeline] 1단계 완료: primary_affiliates={primary_affiliates or []}")
    return result


def _summarize_deal_role_result(result: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(result, dict):
        return None
    ctx = _extract_inner(result, "deal_role_policy_context")
    return {
        "status": result.get("status", "ok"),
        "primary_role": ctx.get("primary_role"),
        "secondary_roles": ctx.get("secondary_roles"),
        "business_opportunity_tags": ctx.get("business_opportunity_tags"),
        "output_files": result.get("output_files", {}),
    }


def _summarize_jb_affiliate_router_result(result: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(result, dict):
        return None
    ctx = _extract_inner(result, "jb_affiliate_routing_context")
    return {
        "status": result.get("status", "ok"),
        "primary_affiliate_candidates": ctx.get("primary_affiliate_candidates"),
        "secondary_affiliate_candidates": ctx.get("secondary_affiliate_candidates"),
        "group_coordinator_candidates": ctx.get("group_coordinator_candidates"),
        "joint_review_required": ctx.get("joint_review_required"),
        "output_files": result.get("output_files", {}),
    }


def _safe_optional_stage(stage_name: str, func, args: argparse.Namespace) -> dict[str, Any] | None:
    try:
        return func()
    except Exception as exc:
        if not args.continue_on_role_router_error:
            raise
        print(f"[Pipeline][WARN] {stage_name} 실패: {exc}")
        return {
            "agent": stage_name,
            "status": "error",
            "error": str(exc),
        }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run the full JB Future Deal Screening AI flow. Optional 0/1 stages can run before "
            "data_intake: deal_role -> jb_affiliate_router -> data_intake -> agents -> auditor -> chair."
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
    parser.add_argument(
        "--intake-concurrency",
        type=int,
        default=_env_int("PIPELINE_INTAKE_CONCURRENCY", 4),
        help="data_intake agent 병렬 실행 수. 1이면 순차 실행",
    )
    parser.add_argument(
        "--agent-concurrency",
        type=int,
        default=_env_int("PIPELINE_AGENT_CONCURRENCY", 11),
        help="Chair graph specialist agent 병렬 실행 수",
    )
    parser.add_argument(
        "--market-llm-timeout",
        type=int,
        default=_env_int("PIPELINE_MARKET_LLM_TIMEOUT", 20),
        help="pipeline 실행 중 Market Agent LLM 1회 요청 timeout",
    )
    parser.add_argument(
        "--market-gemini-retries",
        type=int,
        default=_env_int("PIPELINE_MARKET_GEMINI_RETRIES", 0),
        help="pipeline 실행 중 Market Agent Gemini 재시도 횟수",
    )
    parser.add_argument(
        "--tech-intake-run-agent",
        action="store_true",
        help="호환용: data_intake의 tech_intake 안에서도 Tech Agent를 실행",
    )
    parser.add_argument(
        "--run-deal-role",
        action="store_true",
        help="0단계 Deal Role & Business Opportunity Lens를 data_intake 전에 실행",
    )
    parser.add_argument(
        "--deal-role-summary",
        default="",
        help="0단계에 전달할 딜/기업 요약 텍스트",
    )
    parser.add_argument(
        "--deal-role-signals",
        default="",
        help="0단계에 전달할 쉼표 구분 routing signals. 예: CAPEX,설비투자,장비,리스",
    )
    parser.add_argument(
        "--deal-role-input",
        help="0단계에 추가로 전달할 JSON 입력 파일 경로",
    )
    parser.add_argument(
        "--deal-role-out-dir",
        help="0단계 출력 폴더. 미지정 시 data/<field>/<company_dir>/deal_role",
    )
    parser.add_argument(
        "--run-jb-affiliate-router",
        action="store_true",
        help="1단계 JB Affiliate Router를 data_intake 전에 실행",
    )
    parser.add_argument(
        "--deal-role-json",
        help="1단계 Router가 읽을 deal_role_policy_context.json 경로. 미지정 시 기본 경로 또는 0단계 메모리 결과 사용",
    )
    parser.add_argument(
        "--jb-affiliate-router-out-dir",
        help="1단계 출력 폴더. 미지정 시 data/<field>/<company_dir>/jb_affiliate_router",
    )
    parser.add_argument(
        "--jb-affiliate-router-compat-copy-to-jb-business",
        action="store_true",
        help="1단계 라우팅 결과를 jb_business 폴더에도 호환용으로 복사",
    )
    parser.add_argument(
        "--continue-on-role-router-error",
        action="store_true",
        help="0/1단계가 실패해도 기존 data_intake 이후 파이프라인을 계속 실행",
    )
    parser.add_argument("--stop-on-intake-error", action="store_true")
    parser.add_argument("--fail-open", action="store_true", help="Auditor가 실패해도 Chair 보고서 생성을 시도")
    parser.add_argument("--json", action="store_true", help="최종 state 요약 JSON 출력")
    args = parser.parse_args(argv)

    _force_local_chair_history()
    os.environ.setdefault("PARALLEL_LLM_PROVIDER", "gemini")

    if args.fail_open:
        os.environ["AUDITOR_FIRST_FAIL_OPEN"] = "1"

    print("=" * 88)
    print(f"AlphaProve Full Pipeline 시작: {args.company} / {args.company_dir}")
    optional_stages = []
    if args.run_deal_role:
        optional_stages.append("deal_role")
    if args.run_jb_affiliate_router:
        optional_stages.append("jb_affiliate_router")
    stage_prefix = " -> ".join(optional_stages + ["data_intake"])
    print(f"단계: {stage_prefix} -> 11 agents(finance/facility_leasing/liquidity/risk/macro/jb_business/credit_collateral/customer_contract/tech/valuation/market) -> auditor -> chair")
    print(f"병렬 설정: data_intake={max(1, args.intake_concurrency)}, chair_agents={max(1, args.agent_concurrency)}")
    print(f"Market LLM budget: timeout={max(1, args.market_llm_timeout)}s, retries={max(0, args.market_gemini_retries)}")
    print("=" * 88)

    total_started = time.perf_counter()

    deal_role_result = _safe_optional_stage(
        "deal_role",
        lambda: _run_optional_deal_role(args),
        args,
    )
    jb_affiliate_router_result = _safe_optional_stage(
        "jb_affiliate_router",
        lambda: _run_optional_jb_affiliate_router(args, deal_role_result),
        args,
    )

    intake_started = time.perf_counter()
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
        skip_network=args.skip_network,
        tech_skip_network=args.skip_network,
        # The full pipeline runs Tech Agent in the Chair graph's tech node.
        # Running it inside tech_intake as well doubles that specialist stage.
        tech_skip_agent=not args.tech_intake_run_agent,
        parallel=args.intake_concurrency != 1,
        max_workers=max(1, args.intake_concurrency),
    )
    intake_seconds = time.perf_counter() - intake_started

    graph = build_chair_graph()

    # Data Intake already ran above. Chair must NOT run it again.
    # Set both state and temporary env guards so the no-rerun contract is honored
    # even if an older chair graph is still imported from cache or another path.
    previous_disable = os.environ.get("CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS")
    previous_run = os.environ.get("CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS")
    os.environ["CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS"] = "1"
    os.environ["CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS"] = "0"
    market_speed_defaults = {
        "MARKET_AGENT_SKIP_LIVE_REFRESH": "1",
        "MARKET_LLM_MAX_ATTEMPTS": "3",
        "MARKET_GEMINI_TIMEOUT": str(max(1, args.market_llm_timeout)),
        "MARKET_GEMINI_MAX_RETRIES": str(max(0, args.market_gemini_retries)),
        "MARKET_MAX_TOKENS": "2048",
    }
    previous_market_speed = {key: os.environ.get(key) for key in market_speed_defaults}
    for key, value in market_speed_defaults.items():
        os.environ.setdefault(key, value)
    chair_started = time.perf_counter()
    try:
        state = graph.invoke(
            {
                "company_dir": args.company_dir,
                "company": args.company,
                "run_data_intake": False,
                "data_intake_result": intake_result,
                "pipeline_data_intake_already_ran": True,
                "deal_role_result": deal_role_result,
                "jb_affiliate_router_result": jb_affiliate_router_result,
                "pipeline_deal_role_already_ran": bool(deal_role_result),
                "pipeline_jb_affiliate_router_already_ran": bool(jb_affiliate_router_result),
            },
            config={"max_concurrency": max(1, args.agent_concurrency)},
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
        for key, previous_value in previous_market_speed.items():
            if previous_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = previous_value
    chair_seconds = time.perf_counter() - chair_started
    total_seconds = time.perf_counter() - total_started

    report = state.get("chair_report") or ""
    print("=" * 88)
    print("[Pipeline] 완료")
    print(f"[Pipeline] data_intake_status={intake_result.get('status')}")
    print(f"[Pipeline] opinions={len(state.get('opinions') or [])}")
    print(f"[Pipeline] report_chars={len(report)}")
    print(
        "[Pipeline] timings: "
        f"data_intake={intake_seconds:.1f}s, chair_graph={chair_seconds:.1f}s, total={total_seconds:.1f}s"
    )
    print("=" * 88)

    if args.json:
        payload: dict[str, Any] = {
            "company_dir": args.company_dir,
            "company": args.company,
            "data_intake_status": intake_result.get("status"),
            "opinion_agents": [o.get("agent") for o in (state.get("opinions") or []) if isinstance(o, dict)],
            "auditor_result": state.get("auditor_result"),
            "report_chars": len(report),
            "deal_role": _summarize_deal_role_result(deal_role_result),
            "jb_affiliate_router": _summarize_jb_affiliate_router_result(jb_affiliate_router_result),
            "timings_sec": {
                "data_intake": round(intake_seconds, 3),
                "chair_graph": round(chair_seconds, 3),
                "total": round(total_seconds, 3),
            },
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
