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
from data_intake.credit_collateral_intake.runner import run_credit_collateral_intake

DEFAULT_FIELD = "반도체"
DEFAULT_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
DEFAULT_REPORT_TYPES = ["A001", "A002", "A003"]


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
        "company_dir", "company", "ticker", "market", "status", "source_event_rows", "note_found_rows", "amount_candidate_rows",
        "coverage_ratio", "warning_count", "manifest_json", "source_events_csv", "amount_candidates_csv", "error",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in cols})


def _row_from_manifest(target: Any, manifest: dict[str, Any], error: str = "") -> dict[str, Any]:
    counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
    normalized = manifest.get("normalized") if isinstance(manifest.get("normalized"), dict) else {}
    outputs = manifest.get("output_files") if isinstance(manifest.get("output_files"), dict) else {}
    return {
        "company_dir": getattr(target, "company_dir", ""),
        "company": getattr(target, "company", ""),
        "ticker": getattr(target, "ticker", ""),
        "market": getattr(target, "market", ""),
        "status": manifest.get("status", "ERROR"),
        "source_event_rows": counts.get("source_event_rows", ""),
        "note_found_rows": counts.get("note_found_rows", ""),
        "amount_candidate_rows": counts.get("amount_candidate_rows", ""),
        "coverage_ratio": normalized.get("coverage_ratio", ""),
        "warning_count": counts.get("warning_count", ""),
        "manifest_json": outputs.get("manifest_json", ""),
        "source_events_csv": outputs.get("source_events_csv", ""),
        "amount_candidates_csv": outputs.get("amount_candidates_csv", ""),
        "error": error,
    }


def _is_failure_status(status: Any) -> bool:
    s = str(status or "").upper()
    return s in {"ERROR", "FAILED", "FAILED_NO_CORP_CODE"} or s.startswith("FAILED")


def run_all(*, field: str, years: list[int], report_types: list[str], only: str | None, skip_network: bool, max_workers: int, stop_on_error: bool) -> dict[str, Any]:
    field = normalize_field_name(field, DEFAULT_FIELD)
    targets = load_universe_targets(field, only=only, strict_count=None)
    if only:
        targets = [t for t in targets if only in {getattr(t, "company_dir", ""), getattr(t, "company", ""), getattr(t, "ticker", "")}]
    print(f"[Credit & Collateral Intake] 병렬 실행 활성화: max_workers={max_workers}")
    print(f"[Credit & Collateral Intake] target_count={len(targets)} years={years} report_types={report_types} skip_network={skip_network}")
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    def one(target: Any) -> dict[str, Any]:
        print(f"[credit-collateral] {target.company} ({target.ticker}) / years={years} / skip_network={skip_network}")
        manifest = run_credit_collateral_intake(
            company_dir=target.company_dir,
            company=target.company,
            field=field,
            stock_code=getattr(target, "ticker", "") or "",
            years=years,
            report_types=report_types,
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
                print(f"[Credit & Collateral Intake][ERROR] {getattr(t, 'company', '')}: {exc}")
            rows.append(row)
            if row.get("error") or _is_failure_status(row.get("status")):
                failures.append(row)
                if stop_on_error:
                    raise SystemExit(1)

    rows.sort(key=lambda r: str(r.get("company_dir", "")))
    out_dir = field_dir(field, create=True) / "_sector_common" / "credit_collateral"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "intake": "credit_collateral_intake",
        "status": "CREDIT_COLLATERAL_INTAKE_30_READY" if not failures else "CREDIT_COLLATERAL_INTAKE_30_PARTIAL",
        "created_at": _now(),
        "field": field,
        "years": years,
        "report_types": report_types,
        "target_count": len(targets),
        "pass_count": len(rows) - len(failures),
        "fail_count": len(failures),
        "rows": rows,
        "failures": failures,
    }
    json_path = out_dir / "credit_collateral_intake_30_run_summary.json"
    csv_path = out_dir / "credit_collateral_intake_30_run_summary.csv"
    payload["output_files"] = {"summary_json": _rel(json_path), "summary_csv": _rel(csv_path)}
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(csv_path, rows)
    print("=" * 80)
    print(f"[Credit & Collateral Intake] 완료: pass_count={payload['pass_count']} fail_count={payload['fail_count']}")
    print(f"[Credit & Collateral Intake] summary 저장: {json_path}")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run Credit & Collateral Intake for 30-company universe.")
    p.add_argument("--field", default=DEFAULT_FIELD)
    p.add_argument("--years", type=int, nargs="+", default=list(DEFAULT_YEARS))
    p.add_argument("--report-types", nargs="+", default=list(DEFAULT_REPORT_TYPES))
    p.add_argument("--only", default=None)
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--max-workers", type=int, default=int(os.getenv("CREDIT_COLLATERAL_INTAKE_MAX_WORKERS", "3")))
    p.add_argument("--stop-on-error", action="store_true")
    args = p.parse_args(argv)
    run_all(field=args.field, years=args.years, report_types=args.report_types, only=args.only, skip_network=args.skip_network, max_workers=max(1, args.max_workers), stop_on_error=args.stop_on_error)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
