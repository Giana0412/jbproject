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

from common.data_paths import normalize_field_name, field_dir, company_agent_dir
from common.universe_targets import load_universe_targets

DEFAULT_FIELD = "반도체"
PASS_STATUSES = {"OK", "PARTIAL", "SKIPPED_NETWORK_DISABLED", "WARN_NO_DART_COLLECTION"}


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
        intake_candidates = [
            fd / t.company_dir / "credit_collateral" / "intake",
            fd / t.company / "credit_collateral" / "intake",
        ]
        try:
            intake_candidates.insert(0, company_agent_dir(t.company_dir, "credit_collateral", create=False) / "intake")
        except Exception:
            pass
        intake_dir = next((p for p in intake_candidates if (p / "credit_collateral_intake_manifest.json").exists()), intake_candidates[0])
        manifest_path = intake_dir / "credit_collateral_intake_manifest.json"
        events_path = intake_dir / "credit_collateral_source_events.csv"
        amounts_path = intake_dir / "credit_collateral_amount_candidates.csv"
        manifest = _read_json(manifest_path) if manifest_path.exists() else {}
        status = str(manifest.get("status") or "MISSING")
        counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
        router = manifest.get("credit_collateral_router_bridge") if isinstance(manifest.get("credit_collateral_router_bridge"), dict) else {}
        event_rows = _read_csv_count(events_path)
        amount_rows = _read_csv_count(amounts_path)
        problems: list[str] = []
        if not manifest_path.exists():
            problems.append("manifest_missing")
        if status not in PASS_STATUSES:
            problems.append(f"status_not_pass:{status}")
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
            "event_rows": event_rows,
            "amount_rows": amount_rows,
            "manifest": str(manifest_path),
            "problems": problems,
            "note_found_rows": counts.get("note_found_rows", ""),
            "amount_candidate_rows": counts.get("amount_candidate_rows", ""),
        }
        rows.append(row)
        if problems:
            failures.append(row)
    payload = {
        "pass_count": len(rows) - len(failures),
        "fail_count": len(failures),
        "target_count": len(rows),
        "failures": failures,
        "rows": rows,
    }
    print(json.dumps({"pass_count": payload["pass_count"], "fail_count": payload["fail_count"], "target_count": payload["target_count"], "failures": failures[:5]}, ensure_ascii=False, indent=2))
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check Credit & Collateral Intake outputs for 30-company universe.")
    p.add_argument("--field", default=DEFAULT_FIELD)
    p.add_argument("--require-events-csv", action="store_true")
    p.add_argument("--require-dart-success", action="store_true")
    args = p.parse_args(argv)
    payload = check_all(field=args.field, require_events_csv=args.require_events_csv, require_dart_success=args.require_dart_success)
    return 0 if payload["fail_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
