# -*- coding: utf-8 -*-
from __future__ import annotations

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
        return str(path).replace("\\", "/")

from .runner import DEFAULT_FIELD, DEFAULT_YEARS, run_customer_contract_intake


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _safe_len(value: Any) -> int:
    if isinstance(value, (list, tuple, dict, set)):
        return len(value)
    return 0


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = [
        "company_dir", "company", "ticker", "market", "status",
        "years_attempted", "coverage_ratio", "major_customer_note_years", "order_backlog_note_years",
        "receivable_note_years", "segment_note_years", "financial_ar_years", "dso_years",
        "supply_contract_total_count", "validation_issue_count", "manifest_json", "raw_json", "normalized_json", "summary_md", "error",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in cols})


def _summarize_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    normalized = _as_dict(manifest.get("normalized"))
    data_quality = _as_dict(normalized.get("data_quality"))
    counts = _as_dict(data_quality.get("coverage_counts"))
    output_files = _as_dict(manifest.get("output_files"))
    validation_issues = manifest.get("validation_issues")
    yearly = _as_dict(normalized.get("yearly_metrics"))

    def years_where(flag: str) -> str:
        ys = []
        for year, row in yearly.items():
            if bool(_as_dict(row).get(flag)):
                ys.append(str(year))
        return "|".join(sorted(ys))

    financial_ar_years = []
    dso_years = []
    for year, row in yearly.items():
        metrics = _as_dict(_as_dict(row).get("receivable_collection_metrics"))
        if metrics.get("trade_receivables_end") is not None:
            financial_ar_years.append(str(year))
        if metrics.get("dso_average_ar_days") is not None or metrics.get("dso_ending_ar_days_proxy") is not None:
            dso_years.append(str(year))

    return {
        "status": manifest.get("status", "UNKNOWN"),
        "years_attempted": data_quality.get("years_attempted", _safe_len(manifest.get("years"))),
        "coverage_ratio": data_quality.get("coverage_ratio", ""),
        "major_customer_note_years": years_where("major_customer_note_available"),
        "order_backlog_note_years": years_where("order_backlog_note_available"),
        "receivable_note_years": years_where("receivable_note_available"),
        "segment_note_years": years_where("segment_major_customer_note_available"),
        "financial_ar_years": "|".join(sorted(financial_ar_years)),
        "dso_years": "|".join(sorted(dso_years)),
        "supply_contract_total_count": normalized.get("supply_contract_total_count", 0),
        "validation_issue_count": _safe_len(validation_issues),
        "manifest_json": output_files.get("manifest_json", ""),
        "raw_json": output_files.get("raw_json", ""),
        "normalized_json": output_files.get("normalized_json", ""),
        "summary_md": output_files.get("summary_md", ""),
    }


def run_customer_contract_intake_universe(
    *,
    field: str = DEFAULT_FIELD,
    only: str | None = None,
    years: list[int] | None = None,
    allow_failures: bool = False,
    skip_network: bool = False,
) -> dict[str, Any]:
    years = years or DEFAULT_YEARS
    targets = load_universe_targets(field, only=only, strict_count=30)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    print(f"[Customer Contract Intake Universe] field={field}")
    print(f"[Customer Contract Intake Universe] target_count={len(targets)}")
    print(f"[Customer Contract Intake Universe] years={years}")

    for i, target in enumerate(targets, 1):
        company_dir = target.company_dir
        company = target.company
        ticker = target.ticker
        print("=" * 100)
        print(f"[{i}/{len(targets)}] {company} / company_dir={company_dir} / ticker={ticker}")
        row: dict[str, Any] = {
            "company_dir": company_dir,
            "company": company,
            "ticker": ticker,
            "market": getattr(target, "market", ""),
            "error": "",
        }
        try:
            manifest = run_customer_contract_intake(
                company_dir=company_dir,
                company=company,
                field=field,
                stock_code=ticker,
                years=years,
                skip_network=skip_network,
            )
            row.update(_summarize_manifest(manifest if isinstance(manifest, dict) else {}))
            print(f"[OK] {company}: {row.get('status')} coverage={row.get('coverage_ratio')}")
        except Exception as exc:
            row.update({"status": "ERROR", "error": str(exc)})
            failures.append(row)
            print(f"[FAILED] {company}: {exc}")
        rows.append(row)

    out_dir = canonical_output_field_root(field, create=True) / "_sector_common" / "customer_contract"
    out_dir.mkdir(parents=True, exist_ok=True)
    status = "CUSTOMER_CONTRACT_INTAKE_UNIVERSE_READY" if not failures else "CUSTOMER_CONTRACT_INTAKE_UNIVERSE_PARTIAL"
    payload: dict[str, Any] = {
        "intake": "customer_contract_intake",
        "status": status,
        "created_at": _now(),
        "field": field,
        "target_count": len(targets),
        "success_count": len(rows) - len(failures),
        "error_count": len(failures),
        "years": years,
        "rows": rows,
        "errors": failures,
    }
    json_path = out_dir / "customer_contract_intake_universe_summary.json"
    csv_path = out_dir / "customer_contract_intake_universe_summary.csv"
    payload["output_files"] = {
        "summary_json": rel_project_path(json_path),
        "summary_csv": rel_project_path(csv_path),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(csv_path, rows)

    print("=" * 100)
    print(f"[Customer Contract Intake Universe] status={status}")
    print(f"[Customer Contract Intake Universe] success_count={payload['success_count']} error_count={payload['error_count']}")
    print(f"[Customer Contract Intake Universe] summary={rel_project_path(json_path)}")
    if failures and not allow_failures:
        raise SystemExit(1)
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Customer Contract Intake for canonical universe 30.")
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--only", default=None)
    parser.add_argument("--years", type=int, nargs="+", default=DEFAULT_YEARS)
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--allow-failures", action="store_true")
    args = parser.parse_args(argv)
    run_customer_contract_intake_universe(
        field=args.field,
        only=args.only,
        years=args.years,
        skip_network=args.skip_network,
        allow_failures=args.allow_failures,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
