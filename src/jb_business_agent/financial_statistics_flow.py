"""Run the JB Business financial-statistics handoff flow.

This module is a small orchestration layer for the sequence the project uses
when FISIS / financial-statistics data is refreshed:

    financial_statistics_api_client -> group_strategy_client -> jb_business_intake -> jb_business_agent

It does not replace the full ``pipeline_runner``.  It is useful when you only
want to refresh the JB Business industry-capacity context and immediately
regenerate the JB Business Agent packet without running all 11 agents.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from typing import Any, Sequence

from .financial_statistics_api_client import (
    DEFAULT_MAX_ROWS_PER_LOOKUP,
    DEFAULT_START_YEAR,
    DEFAULT_TIMEOUT_SECONDS,
    FISIS_API_BASE_URL,
    run_financial_statistics_api_client,
)

FLOW_VERSION = "jb_business_financial_statistics_flow_v1.1_group_strategy"


def _split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.replace(";", ",").split(",") if item.strip()]


def _output_file(payload: dict[str, Any] | None, key: str) -> str:
    if not isinstance(payload, dict):
        return ""
    files = payload.get("output_files")
    if not isinstance(files, dict):
        return ""
    return str(files.get(key) or "")


def _financial_statistics_skipped_payload(*, company_dir: str, company: str, field: str, reason: str) -> dict[str, Any]:
    return {
        "agent": "jb_business_financial_statistics_api_client",
        "agent_display_name": "JB Business Financial Statistics API Client",
        "client_version": "skipped_by_financial_statistics_flow",
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "network_mode": "skipped",
        "status": "skipped",
        "reason": reason,
        "api_key_env": "FISIS_API_KEY",
        "api_key_present": bool(os.getenv("FISIS_API_KEY")),
        "financial_statistics_results": {
            "fetched_targets": [],
            "manual_reference_targets": [],
            "note": reason,
        },
        "output_files": {},
    }


def run_financial_statistics_jb_business_flow(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    affiliates: Sequence[str] | None = None,
    api_key: str | None = None,
    api_key_env: str | None = "FISIS_API_KEY",
    start_base_mm: str | None = None,
    end_base_mm: str | None = None,
    term: str = "Q",
    start_year: int = DEFAULT_START_YEAR,
    dry_run_financial_statistics: bool = False,
    fetch_statistics: bool = False,
    skip_network: bool = False,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    max_rows: int = DEFAULT_MAX_ROWS_PER_LOOKUP,
    api_base_url: str = FISIS_API_BASE_URL,
    intake_out_dir: str | None = None,
    agent_out_dir: str | None = None,
    include_agent_summaries: bool = True,
    strict_agent: bool = False,
) -> dict[str, Any]:
    """Run FISIS discovery/fetch, rebuild JB Business Intake, then Agent packet.

    The function always attempts the intake and agent steps after the financial
    statistics step.  If ``skip_network`` is true, the FISIS API call is skipped
    but intake/agent still run using any existing
    ``financial_statistics_results.json`` that may already be present.
    """

    timings: dict[str, float] = {}
    total_started = time.perf_counter()

    if skip_network:
        financial_statistics_payload = _financial_statistics_skipped_payload(
            company_dir=company_dir,
            company=company,
            field=field,
            reason="--skip-network enabled; using existing financial_statistics_results.json if available",
        )
    else:
        started = time.perf_counter()
        financial_statistics_payload = run_financial_statistics_api_client(
            company_dir=company_dir,
            company=company,
            field=field,
            affiliates=affiliates,
            api_key=api_key,
            api_key_env=api_key_env,
            start_base_mm=start_base_mm,
            end_base_mm=end_base_mm,
            term=term,
            start_year=start_year,
            out_dir=None,
            dry_run=dry_run_financial_statistics,
            fetch_statistics=fetch_statistics,
            timeout=timeout,
            max_rows=max_rows,
            api_base_url=api_base_url,
        )
        timings["financial_statistics_api_client"] = round(time.perf_counter() - started, 3)

    from jb_business_agent.group_strategy_client import build_group_strategy_results
    from data_intake.jb_business_intake.runner import run_jb_business_intake
    from jb_business_agent.runner import run_jb_business_agent

    started = time.perf_counter()
    group_strategy_payload = build_group_strategy_results(
        company_dir=company_dir,
        company=company,
        field=field,
        write_files=True,
    )
    timings["group_strategy_client"] = round(time.perf_counter() - started, 3)

    started = time.perf_counter()
    intake_payload = run_jb_business_intake(
        company_dir=company_dir,
        company=company,
        field=field,
        out_dir=intake_out_dir,
        include_agent_summaries=include_agent_summaries,
    )
    timings["jb_business_intake"] = round(time.perf_counter() - started, 3)

    bundle_path = _output_file(intake_payload, "intake_bundle_json")

    started = time.perf_counter()
    agent_payload = run_jb_business_agent(
        company_dir=company_dir,
        company=company,
        field=field,
        input_bundle_path=bundle_path or None,
        out_dir=agent_out_dir,
        write_files=True,
        strict=strict_agent,
    )
    timings["jb_business_agent"] = round(time.perf_counter() - started, 3)
    timings["total"] = round(time.perf_counter() - total_started, 3)

    return {
        "flow": "financial_statistics_api_client -> group_strategy_client -> jb_business_intake -> jb_business_agent",
        "flow_version": FLOW_VERSION,
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "status": "completed",
        "period": financial_statistics_payload.get("period") if isinstance(financial_statistics_payload, dict) else {},
        "steps": {
            "financial_statistics_api_client": {
                "status": financial_statistics_payload.get("status", "ok") if isinstance(financial_statistics_payload, dict) else "unknown",
                "network_mode": financial_statistics_payload.get("network_mode") if isinstance(financial_statistics_payload, dict) else None,
                "api_key_present": financial_statistics_payload.get("api_key_present") if isinstance(financial_statistics_payload, dict) else None,
                "output_files": financial_statistics_payload.get("output_files", {}) if isinstance(financial_statistics_payload, dict) else {},
                "reason": financial_statistics_payload.get("reason") if isinstance(financial_statistics_payload, dict) else None,
            },
            "group_strategy_client": {
                "status": group_strategy_payload.get("status"),
                "client_version": group_strategy_payload.get("client_version"),
                "output_files": group_strategy_payload.get("output_files", {}),
            },
            "jb_business_intake": {
                "status": intake_payload.get("status"),
                "intake_readiness": intake_payload.get("intake_readiness"),
                "output_files": intake_payload.get("output_files", {}),
            },
            "jb_business_agent": {
                "status": agent_payload.get("status"),
                "domain_label": agent_payload.get("domain_label"),
                "domain_signal": agent_payload.get("domain_signal"),
                "output_files": agent_payload.get("output_files", {}),
            },
        },
        "artifacts": {
            "financial_statistics_results_json": _output_file(financial_statistics_payload, "financial_statistics_results_json"),
            "group_strategy_results_json": _output_file(group_strategy_payload, "group_strategy_results_json"),
            "intake_bundle_json": _output_file(intake_payload, "intake_bundle_json"),
            "agent_packet_json": _output_file(agent_payload, "agent_packet_json"),
            "latest_agent_packet_json": _output_file(agent_payload, "latest_agent_packet_json"),
        },
        "timings_sec": timings,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run financial_statistics_api_client -> group_strategy_client -> jb_business_intake -> jb_business_agent"
    )
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--affiliates", default="", help="Optional comma-separated affiliate filter")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--api-key-env", default="FISIS_API_KEY")
    parser.add_argument("--start-base-mm", default=None)
    parser.add_argument("--end-base-mm", default=None)
    parser.add_argument("--term", default="Q", choices=["Q", "Y", "H"])
    parser.add_argument("--start-year", type=int, default=DEFAULT_START_YEAR)
    parser.add_argument("--dry-run-financial-statistics", action="store_true")
    parser.add_argument("--fetch-statistics", action="store_true")
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS_PER_LOOKUP)
    parser.add_argument("--api-base-url", default=FISIS_API_BASE_URL)
    parser.add_argument("--intake-out-dir", default=None)
    parser.add_argument("--agent-out-dir", default=None)
    parser.add_argument("--no-agent-summaries", action="store_true")
    parser.add_argument("--strict-agent", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    payload = run_financial_statistics_jb_business_flow(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        affiliates=_split_csv(args.affiliates) or None,
        api_key=args.api_key,
        api_key_env=args.api_key_env,
        start_base_mm=args.start_base_mm,
        end_base_mm=args.end_base_mm,
        term=args.term,
        start_year=args.start_year,
        dry_run_financial_statistics=args.dry_run_financial_statistics,
        fetch_statistics=args.fetch_statistics,
        skip_network=args.skip_network,
        timeout=args.timeout,
        max_rows=args.max_rows,
        api_base_url=args.api_base_url,
        intake_out_dir=args.intake_out_dir,
        agent_out_dir=args.agent_out_dir,
        include_agent_summaries=not args.no_agent_summaries,
        strict_agent=args.strict_agent,
    )

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        artifacts = payload.get("artifacts") or {}
        print("[JB Business Financial Statistics Flow] completed")
        print(f"- financial_statistics_results_json: {artifacts.get('financial_statistics_results_json') or '-'}")
        print(f"- intake_bundle_json: {artifacts.get('intake_bundle_json') or '-'}")
        print(f"- agent_packet_json: {artifacts.get('agent_packet_json') or '-'}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = ["FLOW_VERSION", "run_financial_statistics_jb_business_flow", "main"]
