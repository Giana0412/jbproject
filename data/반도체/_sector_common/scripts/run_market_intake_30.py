# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

# Allow execution without manually setting PYTHONPATH=src.
PROJECT_ROOT = Path(__file__).resolve()
for parent in PROJECT_ROOT.parents:
    if (parent / "src" / "common" / "data_paths.py").exists():
        sys.path.insert(0, str(parent / "src"))
        sys.path.insert(0, str(parent))
        break

from common.data_paths import normalize_field_name, field_common_dir
from common.universe_targets import load_universe_targets
from data_intake.market_intake.runner import run_market_intake


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _target_dict(t: Any) -> dict[str, Any]:
    return t.to_dict() if hasattr(t, "to_dict") else dict(t)


def _pick_targets(field: str, only: str | None) -> list[dict[str, Any]]:
    targets = [_target_dict(t) for t in load_universe_targets(field)]
    if only:
        keys = {x.strip() for x in only.split(",") if x.strip()}
        targets = [t for t in targets if str(t.get("company")) in keys or str(t.get("company_dir")) in keys or str(t.get("ticker")) in keys]
    return targets


def run_all(*, field: str, max_workers: int, skip_network: bool, start_date: str, end_date: str | None, only: str | None = None) -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    targets = _pick_targets(field, only)
    print(f"[Market Intake] 병렬 실행 활성화: max_workers={max_workers}")
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    def job(t: dict[str, Any]) -> dict[str, Any]:
        company = t.get("company") or t.get("company_dir")
        company_dir = t.get("company_dir") or company
        ticker = str(t.get("ticker") or "")
        market = str(t.get("market") or "")
        print(f"[market] {company} ({ticker}) / start={start_date} / skip_network={skip_network}")
        manifest = run_market_intake(
            company_dir=company_dir,
            company=company,
            field=field,
            ticker=ticker,
            market=market,
            start_date=start_date,
            end_date=end_date,
            skip_network=skip_network,
        )
        counts = manifest.get("counts", {}) if isinstance(manifest, dict) else {}
        snapshot = ((manifest.get("normalized") or {}).get("snapshot") or {}) if isinstance(manifest, dict) else {}
        return {
            "company_dir": company_dir,
            "company": company,
            "ticker": ticker,
            "market": market,
            "status": manifest.get("status") if isinstance(manifest, dict) else "ERROR",
            "price_rows": counts.get("price_rows"),
            "metric_rows": counts.get("metric_rows"),
            "return_3m": snapshot.get("return_3m"),
            "relative_return_vs_benchmark_3m": snapshot.get("relative_return_vs_benchmark_3m"),
            "last_close": snapshot.get("last_close"),
            "manifest_json": (manifest.get("output_files") or {}).get("manifest_json", "") if isinstance(manifest, dict) else "",
            "error": "",
        }

    if max_workers <= 1:
        for t in targets:
            try:
                rows.append(job(t))
            except Exception as exc:
                row = {"company_dir": t.get("company_dir"), "company": t.get("company"), "ticker": t.get("ticker"), "market": t.get("market"), "status": "ERROR", "error": str(exc)}
                failures.append(row); rows.append(row)
                print(f"[Market Intake] ERROR: {row}")
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futs = {ex.submit(job, t): t for t in targets}
            for fut in as_completed(futs):
                t = futs[fut]
                try:
                    rows.append(fut.result())
                except Exception as exc:
                    row = {"company_dir": t.get("company_dir"), "company": t.get("company"), "ticker": t.get("ticker"), "market": t.get("market"), "status": "ERROR", "error": str(exc)}
                    failures.append(row); rows.append(row)
                    print(f"[Market Intake] ERROR: {row}")

    out_dir = field_common_dir("market", field=field, create=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "intake": "market_intake",
        "status": "MARKET_INTAKE_30_READY" if not failures else "MARKET_INTAKE_30_PARTIAL",
        "created_at": _now(),
        "field": field,
        "target_count": len(targets),
        "success_count": len([r for r in rows if r.get("status") != "ERROR"]),
        "error_count": len(failures),
        "rows": sorted(rows, key=lambda r: str(r.get("company_dir") or "")),
    }
    json_path = out_dir / "market_intake_universe_summary.json"
    csv_path = out_dir / "market_intake_universe_summary.csv"
    md_path = out_dir / "market_intake_universe_summary.md"
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    try:
        import pandas as pd
        pd.DataFrame(summary["rows"]).to_csv(csv_path, index=False, encoding="utf-8-sig")
    except Exception:
        pass
    md_lines = [
        "# Market Intake 30 Run Summary",
        "",
        f"- status: {summary['status']}",
        f"- target_count: {summary['target_count']}",
        f"- success_count: {summary['success_count']}",
        f"- error_count: {summary['error_count']}",
    ]
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    print("=" * 80)
    print(f"[Market Intake] 완료: success_count={summary['success_count']} error_count={summary['error_count']}")
    print(f"[Market Intake] summary 저장: {json_path}")
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run Market Intake for 30 semiconductor companies.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--max-workers", type=int, default=3)
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--start-date", default="20210101")
    p.add_argument("--end-date", default=None)
    p.add_argument("--only", default=None)
    args = p.parse_args(argv)
    run_all(field=args.field, max_workers=args.max_workers, skip_network=args.skip_network, start_date=args.start_date, end_date=args.end_date, only=args.only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
