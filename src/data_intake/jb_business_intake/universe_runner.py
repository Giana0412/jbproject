# -*- coding: utf-8 -*-
from __future__ import annotations

"""Run JB Business Intake for the canonical 30-company semiconductor universe."""

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

try:
    from common.universe_targets import canonical_output_field_root, load_universe_targets
    from common.output_paths import rel_project_path
except Exception:  # pragma: no cover
    def canonical_output_field_root(field: str = "반도체", *, create: bool = True) -> Path:
        p = Path.cwd() / "data" / (field or "반도체")
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    def load_universe_targets(field: str = "반도체", **_: Any) -> list[Any]:
        return []

    def rel_project_path(path: Path) -> str:
        return str(path)

from .runner import run_jb_business_intake

DEFAULT_FIELD = "반도체"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = ["company_dir", "company", "ticker", "market", "status", "bundle_json", "manifest_json", "error"]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for row in rows:
            w.writerow({c: row.get(c, "") for c in cols})


def run_jb_business_intake_universe(*, field: str = DEFAULT_FIELD, only: str | None = None, allow_failures: bool = False) -> dict[str, Any]:
    targets = load_universe_targets(field, only=only, strict_count=30)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    print(f"[JB Business Intake Universe] field={field}")
    print(f"[JB Business Intake Universe] target_count={len(targets)}")
    for i, target in enumerate(targets, 1):
        company_dir = target.company_dir
        company = target.company
        print("=" * 100)
        print(f"[{i}/{len(targets)}] {company} / company_dir={company_dir}")
        row = {"company_dir": company_dir, "company": company, "ticker": target.ticker, "market": target.market, "error": ""}
        try:
            payload = run_jb_business_intake(company_dir=company_dir, company=company, field=field)
            out = payload.get("output_files") if isinstance(payload.get("output_files"), dict) else {}
            row.update({"status": payload.get("status"), "bundle_json": out.get("bundle_json"), "manifest_json": out.get("manifest_json")})
            print(f"[OK] {company}: {row.get('status')}")
        except Exception as exc:
            row.update({"status": "ERROR", "error": str(exc)})
            failures.append(row)
            print(f"[FAILED] {company}: {exc}")
        rows.append(row)
    out_dir = canonical_output_field_root(field, create=True) / "_sector_common" / "jb_business"
    out_dir.mkdir(parents=True, exist_ok=True)
    status = "JB_BUSINESS_INTAKE_UNIVERSE_READY" if not failures else "JB_BUSINESS_INTAKE_UNIVERSE_PARTIAL"
    payload = {
        "intake": "jb_business_intake",
        "status": status,
        "created_at": _now(),
        "field": field,
        "target_count": len(targets),
        "success_count": len(rows) - len(failures),
        "error_count": len(failures),
        "rows": rows,
    }
    json_path = out_dir / "jb_business_intake_universe_summary.json"
    csv_path = out_dir / "jb_business_intake_universe_summary.csv"
    payload["output_files"] = {"summary_json": rel_project_path(json_path), "summary_csv": rel_project_path(csv_path)}
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(csv_path, rows)
    print("=" * 100)
    print(f"[JB Business Intake Universe] status={status}")
    print(f"[JB Business Intake Universe] success_count={payload['success_count']} error_count={payload['error_count']}")
    print(f"[JB Business Intake Universe] summary={rel_project_path(json_path)}")
    if failures and not allow_failures:
        raise SystemExit(1)
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run JB Business Intake for canonical universe 30.")
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--only", default=None)
    parser.add_argument("--allow-failures", action="store_true")
    args = parser.parse_args(argv)
    run_jb_business_intake_universe(field=args.field, only=args.only, allow_failures=args.allow_failures)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
