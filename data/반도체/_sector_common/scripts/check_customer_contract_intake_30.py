# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Sequence


def _bootstrap() -> Path:
    here = Path(__file__).resolve()
    for parent in [here, *here.parents]:
        if (parent / "src" / "common").exists():
            src = parent / "src"
            if str(src) not in sys.path:
                sys.path.insert(0, str(src))
            return parent
    cwd = Path.cwd()
    src = cwd / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    return cwd

PROJECT_ROOT = _bootstrap()
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")

from common.data_paths import normalize_field_name, field_dir
from common.universe_targets import load_universe_targets

DEFAULT_FIELD = "반도체"
PASS_STATUSES = {"OK", "PARTIAL", "SKIPPED_NETWORK_DISABLED"}


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def _read_csv_count(path: Path) -> int:
    if not path.exists():
        return -1
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return max(0, sum(1 for _ in csv.DictReader(f)))
    except Exception:
        return -1


def check_all(*, field: str, require_events_csv: bool, require_dart_success: bool) -> dict[str, Any]:
    field = normalize_field_name(field, DEFAULT_FIELD)
    targets = load_universe_targets(field, strict_count=None)
    fd = field_dir(field, create=True)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for t in targets:
        intake_dir = fd / t.company / "customer_contract" / "intake"
        if not intake_dir.exists():
            intake_dir = fd / t.company_dir / "customer_contract" / "intake"
        manifest_path = intake_dir / "customer_contract_intake_manifest.json"
        yearly_path = intake_dir / "customer_contract_yearly_metrics.csv"
        receivable_path = intake_dir / "customer_contract_receivable_metrics.csv"
        supply_path = intake_dir / "customer_contract_supply_contracts.csv"
        events_path = intake_dir / "customer_contract_source_events.csv"
        manifest = _read_json(manifest_path) if manifest_path.exists() else {}
        status = str(manifest.get("status") or "MISSING")
        counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
        router = manifest.get("customer_contract_router_bridge") if isinstance(manifest.get("customer_contract_router_bridge"), dict) else {}
        yearly_rows = _read_csv_count(yearly_path)
        receivable_rows = _read_csv_count(receivable_path)
        supply_rows = _read_csv_count(supply_path)
        event_rows = _read_csv_count(events_path)
        problems: list[str] = []
        if not manifest_path.exists():
            problems.append("manifest_missing")
        if status not in PASS_STATUSES:
            problems.append(f"status_not_pass:{status}")
        if yearly_rows <= 0:
            problems.append("yearly_metrics_csv_missing_or_empty")
        if receivable_rows <= 0:
            problems.append("receivable_metrics_csv_missing_or_empty")
        if require_events_csv and event_rows <= 0:
            problems.append("events_csv_missing_or_empty")
        if require_dart_success and status != "OK":
            problems.append(f"dart_success_required_but_status_{status}")
        if not router:
            problems.append("router_bridge_missing")
        row = {
            "company_dir": t.company_dir,
            "company": t.company,
            "ticker": t.ticker,
            "status": status,
            "yearly_rows": yearly_rows,
            "receivable_rows": receivable_rows,
            "supply_rows": supply_rows,
            "event_rows": event_rows,
            "manifest": str(manifest_path),
            "problems": problems,
            "coverage_ratio": ((manifest.get("normalized") or {}).get("data_quality") or {}).get("coverage_ratio", "") if isinstance(manifest.get("normalized"), dict) else "",
            "snippet_rows": counts.get("snippet_rows", ""),
        }
        rows.append(row)
        if problems:
            failures.append(row)
    payload = {"pass_count": len(rows) - len(failures), "fail_count": len(failures), "target_count": len(rows), "failures": failures, "rows": rows}
    print(json.dumps({"pass_count": payload["pass_count"], "fail_count": payload["fail_count"], "target_count": payload["target_count"], "failures": failures[:5]}, ensure_ascii=False, indent=2))
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check Customer Contract Intake outputs for 30-company universe.")
    p.add_argument("--field", default=DEFAULT_FIELD)
    p.add_argument("--require-events-csv", action="store_true")
    p.add_argument("--require-dart-success", action="store_true")
    args = p.parse_args(argv)
    payload = check_all(field=args.field, require_events_csv=args.require_events_csv, require_dart_success=args.require_dart_success)
    return 0 if payload["fail_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
