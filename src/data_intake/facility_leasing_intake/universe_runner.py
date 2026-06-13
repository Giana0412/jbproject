# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from common.data_paths import normalize_field_name, field_dir
from common.universe_targets import load_universe_targets
from .runner import run_facility_leasing_intake

DEFAULT_FIELD = "반도체"
DEFAULT_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve())).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = ["company_dir", "company", "ticker", "market", "status", "source_event_rows", "capex_metric_rows", "asset_lease_metric_rows", "capex_years", "manifest_json", "error"]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def _row(target: Any, manifest: dict[str, Any], error: str = "") -> dict[str, Any]:
    counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
    outputs = manifest.get("output_files") if isinstance(manifest.get("output_files"), dict) else {}
    return {
        "company_dir": getattr(target, "company_dir", ""),
        "company": getattr(target, "company", ""),
        "ticker": getattr(target, "ticker", ""),
        "market": getattr(target, "market", ""),
        "status": manifest.get("status", "ERROR"),
        "source_event_rows": counts.get("source_event_rows", ""),
        "capex_metric_rows": counts.get("capex_metric_rows", ""),
        "asset_lease_metric_rows": counts.get("asset_lease_metric_rows", ""),
        "capex_years": counts.get("capex_years", ""),
        "manifest_json": outputs.get("manifest_json", ""),
        "error": error,
    }


def run_facility_leasing_intake_universe(*, field: str = DEFAULT_FIELD, only: str | None = None, years: list[int] | None = None, skip_network: bool = False, allow_failures: bool = True) -> dict[str, Any]:
    field = normalize_field_name(field, DEFAULT_FIELD)
    years = years or list(DEFAULT_YEARS)
    targets = load_universe_targets(field, only=only, strict_count=None)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    print(f"[Facility & Leasing Intake Universe] field={field} target_count={len(targets)} years={years} skip_network={skip_network}")
    for i, target in enumerate(targets, 1):
        print("=" * 80)
        print(f"[{i}/{len(targets)}] {target.company} / {target.company_dir} / {target.ticker}")
        try:
            manifest = run_facility_leasing_intake(company_dir=target.company_dir, company=target.company, field=field, stock_code=getattr(target, 'ticker', ''), years=years, skip_network=skip_network)
            row = _row(target, manifest)
        except Exception as exc:
            row = _row(target, {"status": "ERROR"}, str(exc))
            print(f"[Facility & Leasing Intake Universe][ERROR] {target.company}: {exc}")
        rows.append(row)
        if row.get("status") == "ERROR" or row.get("error"):
            failures.append(row)
    out_dir = field_dir(field, create=True) / "_sector_common" / "facility_leasing"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"intake": "facility_leasing_intake", "status": "FACILITY_LEASING_INTAKE_UNIVERSE_READY" if not failures else "FACILITY_LEASING_INTAKE_UNIVERSE_PARTIAL", "created_at": _now(), "field": field, "years": years, "target_count": len(targets), "pass_count": len(rows) - len(failures), "fail_count": len(failures), "rows": rows, "failures": failures}
    json_path = out_dir / "facility_leasing_intake_universe_summary.json"
    csv_path = out_dir / "facility_leasing_intake_universe_summary.csv"
    payload["output_files"] = {"summary_json": _rel(json_path), "summary_csv": _rel(csv_path)}
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(csv_path, rows)
    print("=" * 80)
    print(f"[Facility & Leasing Intake Universe] 완료: pass_count={payload['pass_count']} fail_count={payload['fail_count']}")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run Facility & Leasing Intake for 30-company universe.")
    p.add_argument("--field", default=DEFAULT_FIELD)
    p.add_argument("--only", default=None)
    p.add_argument("--years", type=int, nargs="+", default=list(DEFAULT_YEARS))
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--allow-failures", action="store_true")
    args = p.parse_args(argv)
    payload = run_facility_leasing_intake_universe(field=args.field, only=args.only, years=args.years, skip_network=args.skip_network, allow_failures=args.allow_failures)
    return 0 if payload.get("fail_count", 0) == 0 or args.allow_failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
