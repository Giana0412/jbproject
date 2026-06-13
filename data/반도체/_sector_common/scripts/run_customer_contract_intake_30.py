# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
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
from data_intake.customer_contract_intake.runner import run_customer_contract_intake

DEFAULT_FIELD = "반도체"
DEFAULT_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(PROJECT_ROOT.resolve())).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = [
        "company_dir", "company", "ticker", "market", "status", "coverage_ratio", "warning_count", "error_count",
        "yearly_metric_rows", "receivable_metric_rows", "supply_contract_rows", "snippet_rows", "source_event_rows",
        "manifest_json", "yearly_metrics_csv", "receivable_metrics_csv", "supply_contracts_csv", "source_events_csv", "error",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in cols})


def _row_from_manifest(target: Any, manifest: dict[str, Any], error: str = "") -> dict[str, Any]:
    counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
    norm = manifest.get("normalized") if isinstance(manifest.get("normalized"), dict) else {}
    dq = norm.get("data_quality") if isinstance(norm.get("data_quality"), dict) else {}
    outputs = manifest.get("output_files") if isinstance(manifest.get("output_files"), dict) else {}
    return {
        "company_dir": getattr(target, "company_dir", ""),
        "company": getattr(target, "company", ""),
        "ticker": getattr(target, "ticker", ""),
        "market": getattr(target, "market", ""),
        "status": manifest.get("status", "ERROR"),
        "coverage_ratio": dq.get("coverage_ratio", ""),
        "warning_count": dq.get("warning_count", ""),
        "error_count": dq.get("error_count", ""),
        "yearly_metric_rows": counts.get("yearly_metric_rows", ""),
        "receivable_metric_rows": counts.get("receivable_metric_rows", ""),
        "supply_contract_rows": counts.get("supply_contract_rows", ""),
        "snippet_rows": counts.get("snippet_rows", ""),
        "source_event_rows": counts.get("source_event_rows", ""),
        "manifest_json": outputs.get("manifest_json", ""),
        "yearly_metrics_csv": outputs.get("yearly_metrics_csv", ""),
        "receivable_metrics_csv": outputs.get("receivable_metrics_csv", ""),
        "supply_contracts_csv": outputs.get("supply_contracts_csv", ""),
        "source_events_csv": outputs.get("source_events_csv", ""),
        "error": error,
    }


def _is_failure_status(status: Any) -> bool:
    s = str(status or "").upper()
    return s in {"ERROR", "FAILED", "FAILED_NO_CORP_CODE"} or s.startswith("FAILED")


def run_all(*, field: str, years: list[int], only: str | None, skip_network: bool, max_workers: int, stop_on_error: bool) -> dict[str, Any]:
    field = normalize_field_name(field, DEFAULT_FIELD)
    targets = load_universe_targets(field, only=only, strict_count=None)
    if only:
        targets = [t for t in targets if only in {getattr(t, "company_dir", ""), getattr(t, "company", ""), getattr(t, "ticker", "")}]
    print(f"[Customer Contract Intake] 병렬 실행 활성화: max_workers={max_workers}")
    print(f"[Customer Contract Intake] target_count={len(targets)} years={years} skip_network={skip_network}")
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    def one(target: Any) -> dict[str, Any]:
        print(f"[customer-contract] {target.company} ({target.ticker}) / years={years} / skip_network={skip_network}")
        manifest = run_customer_contract_intake(
            company_dir=target.company_dir,
            company=target.company,
            field=field,
            stock_code=getattr(target, "ticker", "") or "",
            years=years,
            skip_network=skip_network,
        )
        return _row_from_manifest(target, manifest)

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(one, t): t for t in targets}
        for fut in as_completed(futures):
            t = futures[fut]
            try:
                row = fut.result()
            except Exception as exc:
                row = _row_from_manifest(t, {"status": "ERROR"}, str(exc))
                print(f"[Customer Contract Intake][ERROR] {getattr(t, 'company', '')}: {exc}")
            rows.append(row)
            if row.get("error") or _is_failure_status(row.get("status")):
                failures.append(row)
                if stop_on_error:
                    raise SystemExit(1)

    rows.sort(key=lambda r: str(r.get("company_dir", "")))
    out_dir = field_dir(field, create=True) / "_sector_common" / "customer_contract"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "intake": "customer_contract_intake",
        "status": "CUSTOMER_CONTRACT_INTAKE_30_READY" if not failures else "CUSTOMER_CONTRACT_INTAKE_30_PARTIAL",
        "created_at": _now(),
        "field": field,
        "years": years,
        "target_count": len(targets),
        "pass_count": len(rows) - len(failures),
        "fail_count": len(failures),
        "rows": rows,
        "failures": failures,
    }
    json_path = out_dir / "customer_contract_intake_30_run_summary.json"
    csv_path = out_dir / "customer_contract_intake_30_run_summary.csv"
    payload["output_files"] = {"summary_json": _rel(json_path), "summary_csv": _rel(csv_path)}
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(csv_path, rows)
    print("=" * 80)
    print(f"[Customer Contract Intake] 완료: pass_count={payload['pass_count']} fail_count={payload['fail_count']}")
    print(f"[Customer Contract Intake] summary 저장: {json_path}")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run Customer Contract Intake for 30-company universe.")
    p.add_argument("--field", default=DEFAULT_FIELD)
    p.add_argument("--years", type=int, nargs="+", default=list(DEFAULT_YEARS))
    p.add_argument("--only", default=None)
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--max-workers", type=int, default=int(os.getenv("CUSTOMER_CONTRACT_INTAKE_MAX_WORKERS", "3")))
    p.add_argument("--stop-on-error", action="store_true")
    args = p.parse_args(argv)
    run_all(field=args.field, years=args.years, only=args.only, skip_network=args.skip_network, max_workers=max(1, args.max_workers), stop_on_error=args.stop_on_error)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
