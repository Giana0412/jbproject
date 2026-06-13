# -*- coding: utf-8 -*-
"""Validate Finance Intake manifests for canonical 30 semiconductor companies."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.data_paths import company_agent_dir, normalize_field_name
from common.universe_targets import load_universe_targets

ACCEPTABLE_STATUSES = {"OK", "PARTIAL", "SKIPPED_NETWORK_DISABLED"}


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    for enc in ("utf-8", "utf-8-sig", "cp949"):
        try:
            return json.loads(path.read_text(encoding=enc))
        except UnicodeDecodeError:
            continue
        except Exception:
            return {}
    return {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Finance Intake 30 manifests")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--only", default=None)
    parser.add_argument("--require-router", action="store_true", default=True)
    parser.add_argument("--strict-status", action="store_true", help="fail PARTIAL/SKIPPED manifests; default accepts them")
    args = parser.parse_args(argv)

    field = normalize_field_name(args.field, "반도체")
    targets = load_universe_targets(field, only=args.only, strict_count=None if args.only else 30)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    for target in targets:
        path = company_agent_dir(target.company_dir, "finance", create=False) / "intake" / "finance_intake_manifest.json"
        payload = _read_json(path)
        bridge = payload.get("finance_router_bridge") or {}
        upstream = payload.get("upstream_jb_affiliate_router") or {}
        status = str(payload.get("status") or "")
        checks: list[str] = []
        if not payload:
            checks.append("missing_manifest")
        if args.strict_status:
            if status != "OK":
                checks.append(f"bad_status:{status}")
        elif status not in ACCEPTABLE_STATUSES:
            checks.append(f"bad_status:{status}")
        if args.require_router and upstream.get("status") != "FOUND":
            checks.append("missing_upstream_router")
        if not bridge or bridge.get("bridge_version") != "finance_intake_router_bridge_v1.0":
            checks.append("missing_finance_router_bridge")
        if payload.get("decision_label_scope") != "finance_intake_evidence_only__approval_labels_reserved_for_auditor_and_chair":
            checks.append("bad_decision_label_scope")

        row = {
            "company": target.company,
            "company_dir": target.company_dir,
            "stock_code": target.ticker,
            "status": status,
            "router_status": upstream.get("status"),
            "primary_role": bridge.get("primary_role"),
            "primary_affiliates": bridge.get("primary_affiliates"),
            "finance_relevance_score": bridge.get("finance_relevance_score"),
            "path": str(path),
            "checks": checks,
        }
        rows.append(row)
        if checks:
            failures.append(row)

    summary = {
        "field": field,
        "expected_companies": 30 if not args.only else len(targets),
        "pass_count": len(rows) - len(failures),
        "fail_count": len(failures),
        "rows": rows,
        "failures": failures,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
