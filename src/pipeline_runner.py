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




def _run_optional_jb_business_law_api(args: argparse.Namespace) -> dict[str, Any] | None:
    """Run JB Business law API lookup before data_intake.

    This stage writes data/<field>/<company_dir>/jb_business/law_api_results.json
    so data_intake.jb_business_intake can bundle it for JB Business Agent.
    It is intentionally skipped when --skip-network is enabled.
    """
    if not args.run_jb_business_law_api:
        return None

    if args.skip_network:
        print("[Pipeline] 1.5단계 JB Business Law API 건너뜀: --skip-network 활성화")
        return {
            "agent": "jb_business_law_api_client",
            "agent_display_name": "JB Business Law API Client",
            "status": "skipped",
            "reason": "--skip-network enabled",
            "output_files": {},
        }

    try:
        from jb_business_agent.law_api_client import save_law_api_results
    except Exception as exc:  # pragma: no cover - optional module absent
        raise RuntimeError(
            "--run-jb-business-law-api was requested, but "
            "src/jb_business_agent/law_api_client.py is not importable. "
            "Apply the JB Business law API patch first, or remove --run-jb-business-law-api."
        ) from exc

    print("[Pipeline] 1.5단계 JB Business Law API 실행")
    result = save_law_api_results(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        fetch_detail=args.jb_business_law_fetch_detail,
        write_files=True,
    )
    _record_context_env(result, "law_api_results_json", "ALPHAPROVE_JB_BUSINESS_LAW_API_RESULTS_JSON")

    law_results = result.get("law_api_results") if isinstance(result, dict) else {}
    success_count = law_results.get("success_count") if isinstance(law_results, dict) else None
    no_hit_count = law_results.get("no_hit_count") if isinstance(law_results, dict) else None
    error_count = law_results.get("error_count") if isinstance(law_results, dict) else None
    print(
        "[Pipeline] 1.5단계 완료: "
        f"success={success_count if success_count is not None else 'n/a'}, "
        f"no_hit={no_hit_count if no_hit_count is not None else 'n/a'}, "
        f"error={error_count if error_count is not None else 'n/a'}"
    )
    return result



def _run_optional_jb_business_financial_statistics(args: argparse.Namespace) -> dict[str, Any] | None:
    """Run JB Business financial-statistics API lookup before data_intake.

    This stage writes data/<field>/<company_dir>/jb_business/financial_statistics_results.json
    so data_intake.jb_business_intake can bundle it for JB Business Agent.
    It is intentionally skipped when --skip-network is enabled.
    """
    if not args.run_jb_business_financial_statistics:
        return None

    if args.skip_network:
        print("[Pipeline] 1.6단계 JB Business Financial Statistics API 건너뜀: --skip-network 활성화")
        return {
            "agent": "jb_business_financial_statistics_api_client",
            "agent_display_name": "JB Business Financial Statistics API Client",
            "status": "skipped",
            "reason": "--skip-network enabled",
            "network_mode": "skipped",
            "output_files": {},
        }

    try:
        from jb_business_agent.financial_statistics_api_client import run_financial_statistics_api_client
    except Exception as exc:  # pragma: no cover - optional module absent
        raise RuntimeError(
            "--run-jb-business-financial-statistics was requested, but "
            "src/jb_business_agent/financial_statistics_api_client.py is not importable. "
            "Apply the JB Business financial statistics patch first, or remove --run-jb-business-financial-statistics."
        ) from exc

    print("[Pipeline] 1.6단계 JB Business Financial Statistics API 실행")
    result = run_financial_statistics_api_client(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        affiliates=_split_csv(args.jb_business_financial_statistics_affiliates) or None,
        api_key_env=args.jb_business_financial_statistics_api_key_env,
        start_base_mm=args.jb_business_financial_statistics_start_base_mm,
        end_base_mm=args.jb_business_financial_statistics_end_base_mm,
        term=args.jb_business_financial_statistics_term,
        start_year=args.jb_business_financial_statistics_start_year,
        dry_run=args.jb_business_financial_statistics_dry_run,
        fetch_statistics=args.jb_business_financial_statistics_fetch_statistics,
        timeout=args.jb_business_financial_statistics_timeout,
        max_rows=args.jb_business_financial_statistics_max_rows,
    )
    _record_context_env(result, "financial_statistics_results_json", "ALPHAPROVE_JB_BUSINESS_FINANCIAL_STATISTICS_RESULTS_JSON")

    inner = result.get("financial_statistics_results") if isinstance(result, dict) else {}
    success_count = inner.get("success_count") if isinstance(inner, dict) else None
    no_hit_count = inner.get("no_hit_count") if isinstance(inner, dict) else None
    print(
        "[Pipeline] 1.6단계 완료: "
        f"network_mode={result.get('network_mode') if isinstance(result, dict) else 'n/a'}, "
        f"success={success_count if success_count is not None else 'n/a'}, "
        f"no_hit={no_hit_count if no_hit_count is not None else 'n/a'}"
    )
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




def _summarize_jb_business_law_api_result(result: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(result, dict):
        return None
    law_results = result.get("law_api_results") if isinstance(result.get("law_api_results"), dict) else {}
    return {
        "status": result.get("status", "ok"),
        "network_mode": result.get("network_mode"),
        "api_key_present": result.get("api_key_present"),
        "success_count": law_results.get("success_count"),
        "no_hit_count": law_results.get("no_hit_count"),
        "error_count": law_results.get("error_count"),
        "detail_lookup_enabled": law_results.get("detail_lookup_enabled"),
        "output_files": result.get("output_files", {}),
        "reason": result.get("reason"),
    }



def _summarize_jb_business_financial_statistics_result(result: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(result, dict):
        return None
    inner = result.get("financial_statistics_results") if isinstance(result.get("financial_statistics_results"), dict) else {}
    return {
        "status": result.get("status", "ok"),
        "network_mode": result.get("network_mode"),
        "api_key_present": result.get("api_key_present"),
        "period": result.get("period"),
        "success_count": inner.get("success_count"),
        "no_hit_count": inner.get("no_hit_count"),
        "output_files": result.get("output_files", {}),
        "reason": result.get("reason"),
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
            "data_intake: deal_role -> jb_affiliate_router -> jb_business_law_api -> jb_business_financial_statistics -> data_intake -> agents -> auditor -> chair."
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
        "--run-jb-business-law-api",
        action="store_true",
        help="1.5단계 JB Business 법률 API 조회를 data_intake 전에 실행",
    )
    parser.add_argument(
        "--jb-business-law-fetch-detail",
        action="store_true",
        help="1.5단계에서 lawService.do 상세조회 snippet도 함께 시도",
    )
    parser.add_argument(
        "--run-jb-business-financial-statistics",
        action="store_true",
        help="1.6단계 JB Business 금융통계정보시스템/FISIS API 조회를 data_intake 전에 실행",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-fetch-statistics",
        action="store_true",
        help="1.6단계에서 statisticsInfoSearch 샘플 조회까지 시도",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-dry-run",
        action="store_true",
        help="1.6단계 FISIS 실제 호출 없이 query_plan만 생성",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-affiliates",
        default="",
        help="1.6단계 조회 계열사 필터. 예: 전북은행,JB우리캐피탈,JB금융지주",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-term",
        default="Q",
        choices=["Q", "Y", "H"],
        help="1.6단계 FISIS 기간 단위. 기본 Q",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-start-year",
        type=int,
        default=2021,
        help="1.6단계 기본 수집 시작연도. --start-base-mm 미지정 시 사용. 기본 2021",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-start-base-mm",
        default=None,
        help="1.6단계 FISIS startBaseMm 수동 지정. 예: 202103",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-end-base-mm",
        default=None,
        help="1.6단계 FISIS endBaseMm 수동 지정. 미지정 시 최신 확정 base month",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-api-key-env",
        default="FISIS_API_KEY",
        help="1.6단계 FISIS API key 환경변수명. 기본 FISIS_API_KEY",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-timeout",
        type=int,
        default=20,
        help="1.6단계 FISIS API 호출 timeout seconds",
    )
    parser.add_argument(
        "--jb-business-financial-statistics-max-rows",
        type=int,
        default=8,
        help="1.6단계 discovery 결과에서 저장할 최대 row 수",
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
    if args.run_jb_business_law_api:
        optional_stages.append("jb_business_law_api")
    if args.run_jb_business_financial_statistics:
        optional_stages.append("jb_business_financial_statistics")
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
    jb_business_law_api_result = _safe_optional_stage(
        "jb_business_law_api",
        lambda: _run_optional_jb_business_law_api(args),
        args,
    )
    jb_business_financial_statistics_result = _safe_optional_stage(
        "jb_business_financial_statistics",
        lambda: _run_optional_jb_business_financial_statistics(args),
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
                "jb_business_law_api_result": jb_business_law_api_result,
                "jb_business_financial_statistics_result": jb_business_financial_statistics_result,
                "pipeline_deal_role_already_ran": bool(deal_role_result),
                "pipeline_jb_affiliate_router_already_ran": bool(jb_affiliate_router_result),
                "pipeline_jb_business_law_api_already_ran": bool(jb_business_law_api_result),
                "pipeline_jb_business_financial_statistics_already_ran": bool(jb_business_financial_statistics_result),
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
            "jb_business_law_api": _summarize_jb_business_law_api_result(jb_business_law_api_result),
            "jb_business_financial_statistics": _summarize_jb_business_financial_statistics_result(jb_business_financial_statistics_result),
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
