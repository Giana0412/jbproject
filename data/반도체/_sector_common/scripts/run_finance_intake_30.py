# -*- coding: utf-8 -*-
"""Run Finance Intake for the canonical 30 semiconductor universe.

Canonical location:
    data/반도체/_sector_common/scripts/run_finance_intake_30.py

This runner consumes upstream 1. JB Affiliate Router output and writes:
    data/<field>/<company>/finance/intake/finance_intake_manifest.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.data_paths import company_agent_dir, field_agent_dir, normalize_field_name
from common.universe_targets import load_universe_targets
from data_intake.finance_intake.runner import run_finance_intake


def _status_ok(status: str) -> bool:
    return str(status or "").upper() in {"OK", "PARTIAL", "SKIPPED_NETWORK_DISABLED"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Finance Intake for canonical 30 companies")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--only", default=None, help="company/company_dir/ticker filter")
    parser.add_argument("--mode", choices=["warning", "financial", "stock", "vkospi", "all"], default="all")
    parser.add_argument("--years", type=int, nargs="*", default=None)
    parser.add_argument("--skip-network", action="store_true", help="write router-connected manifest only; skip DART/KIND/yfinance")
    parser.add_argument("--continue-on-error", action="store_true", default=True)
    parser.add_argument("--strict", action="store_true", help="return nonzero if any company fails")
    args = parser.parse_args(argv)

    field = normalize_field_name(args.field, "반도체")
    targets = load_universe_targets(field, only=args.only, strict_count=None if args.only else 30)

    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for target in targets:
        try:
            manifest = run_finance_intake(
                company_dir=target.company_dir,
                company=target.company,
                field=field,
                stock_code=target.ticker,
                mode=args.mode,
                years=args.years,
                skip_network=args.skip_network,
                continue_on_error=args.continue_on_error,
            ) or {}
            out_path = company_agent_dir(target.company_dir, "finance", create=True) / "intake" / "finance_intake_manifest.json"
            bridge = manifest.get("finance_router_bridge") or {}
            upstream = manifest.get("upstream_jb_affiliate_router") or {}
            row = {
                "company": target.company,
                "company_dir": target.company_dir,
                "stock_code": target.ticker,
                "market": target.market,
                "peer_group": target.peer_group,
                "status": manifest.get("status"),
                "mode": manifest.get("mode"),
                "router_status": upstream.get("status"),
                "primary_role": bridge.get("primary_role"),
                "primary_affiliates": bridge.get("primary_affiliates"),
                "secondary_affiliates": bridge.get("secondary_affiliates"),
                "group_coordinators": bridge.get("group_coordinators"),
                "finance_relevance_score": bridge.get("finance_relevance_score"),
                "decision_label_scope": manifest.get("decision_label_scope"),
                "manifest_path": str(out_path),
            }
            rows.append(row)
            if not _status_ok(str(manifest.get("status"))):
                failures.append({"company": target.company, "company_dir": target.company_dir, "status": manifest.get("status"), "manifest_path": str(out_path)})
        except Exception as exc:
            failures.append({"company": target.company, "company_dir": target.company_dir, "error": str(exc)})

    summary = {
        "agent": "finance_intake",
        "scope": "2. Finance Intake connected to 1. JB Affiliate Router",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "field": field,
        "mode": args.mode,
        "skip_network": args.skip_network,
        "total_companies": len(targets),
        "success_count": len(rows) - len(failures),
        "failure_count": len(failures),
        "rows": rows,
        "failures": failures,
    }

    out_dir = field_agent_dir("finance_intake", field=field, create=True)
    (out_dir / "finance_intake_30_run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out_dir / "finance_intake_30_run_summary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        fieldnames = [
            "company", "company_dir", "stock_code", "market", "peer_group", "status", "mode",
            "router_status", "primary_role", "primary_affiliates", "secondary_affiliates", "group_coordinators",
            "finance_relevance_score", "decision_label_scope", "manifest_path",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    md_lines = [
        "# Finance Intake 30 Run Summary",
        "",
        f"- field: {field}",
        f"- mode: {args.mode}",
        f"- skip_network: {args.skip_network}",
        f"- success_count: {summary['success_count']}",
        f"- failure_count: {summary['failure_count']}",
        "",
        "| company | status | router | primary role | primary affiliates | manifest |",
        "|---|---:|---:|---|---|---|",
    ]
    for row in rows:
        md_lines.append(f"| {row.get('company')} | {row.get('status')} | {row.get('router_status')} | {row.get('primary_role')} | {row.get('primary_affiliates')} | `{row.get('manifest_path')}` |")
    (out_dir / "finance_intake_30_run_summary.md").write_text("\n".join(md_lines), encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if args.strict and failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
