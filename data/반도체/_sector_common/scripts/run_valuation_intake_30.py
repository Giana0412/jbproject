from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any


def _project_root() -> Path:
    p = Path(__file__).resolve()
    for parent in [p.parent, *p.parents]:
        if (parent / "src").is_dir() and (parent / "data").is_dir():
            return parent
    return Path.cwd()

ROOT = _project_root()
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.universe_targets import load_universe_targets  # noqa: E402
from common.data_paths import field_dir, rel_project_path  # noqa: E402
from data_intake.valuation_intake.runner import run_valuation_intake  # noqa: E402


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    keys: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in keys:
                keys.append(key)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys or ["status"], extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def _run_one(target: Any, args: argparse.Namespace) -> dict[str, Any]:
    print(f"[valuation] {target.company} ({target.ticker}) / years={args.years} / skip_network={args.skip_network}")
    manifest = run_valuation_intake(
        company_dir=target.company_dir,
        company=target.company,
        field=args.field,
        years=args.years,
        start_date=args.start_date,
        end_date=args.end_date,
        skip_network=args.skip_network,
        continue_on_error=not args.stop_on_error,
    )
    outputs = manifest.get("outputs") if isinstance(manifest, dict) else {}
    counts = manifest.get("counts") if isinstance(manifest, dict) else {}
    bridge = manifest.get("valuation_router_bridge") if isinstance(manifest, dict) else {}
    upstream = manifest.get("upstream_jb_affiliate_router") if isinstance(manifest, dict) else {}
    return {
        "company": target.company,
        "company_dir": target.company_dir,
        "stock_code": target.ticker,
        "market": target.market,
        "peer_group": target.peer_group,
        "status": manifest.get("status") if isinstance(manifest, dict) else "UNKNOWN",
        "router_status": upstream.get("status") if isinstance(upstream, dict) else "UNKNOWN",
        "primary_role": bridge.get("primary_role") if isinstance(bridge, dict) else "",
        "primary_affiliates": bridge.get("primary_affiliates") if isinstance(bridge, dict) else "",
        "valuation_relevance_score": bridge.get("valuation_relevance_score") if isinstance(bridge, dict) else "",
        "normalized_financial_years": counts.get("normalized_financial_years") if isinstance(counts, dict) else 0,
        "price_rows": counts.get("price_rows") if isinstance(counts, dict) else 0,
        "peer_multiples_rows": counts.get("peer_multiples_rows") if isinstance(counts, dict) else 0,
        "dilution_securities": counts.get("dilution_securities") if isinstance(counts, dict) else 0,
        "fair_value_floor": counts.get("fair_value_floor") if isinstance(counts, dict) else "",
        "fair_value_ceiling": counts.get("fair_value_ceiling") if isinstance(counts, dict) else "",
        "manifest_path": str(ROOT / outputs.get("valuation_source_map", "")) if isinstance(outputs, dict) and outputs.get("valuation_source_map") else "",
        "intake_dir": str(ROOT / outputs.get("intake_dir", "")) if isinstance(outputs, dict) and outputs.get("intake_dir") else "",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Valuation Intake for canonical 30 semiconductor companies.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--years", type=int, default=int(os.getenv("VALUATION_INTAKE_YEARS", "5") or "5"))
    parser.add_argument("--start", dest="start_date", default=os.getenv("VALUATION_START_DATE", "2021-01-01"))
    parser.add_argument("--end", dest="end_date", default=os.getenv("VALUATION_END_DATE") or os.getenv("VALUATION_AS_OF_DATE") or os.getenv("ALPHAPROVE_DATA_CUTOFF_DATE"))
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--only", default="", help="회사명/company_dir/ticker 하나만 실행")
    parser.add_argument("--max-workers", type=int, default=int(os.getenv("VALUATION_INTAKE_MAX_WORKERS", "3") or "3"))
    parser.add_argument("--no-parallel", action="store_true")
    parser.add_argument("--stop-on-error", action="store_true")
    args = parser.parse_args()

    targets = load_universe_targets(args.field, strict_count=None)
    if args.only:
        key = str(args.only).strip().lower()
        targets = [t for t in targets if key in {t.company_dir.lower(), t.company.lower(), str(t.ticker).zfill(6)}]
    if not targets:
        raise SystemExit("No valuation targets found.")

    out_dir = field_dir(args.field, create=True) / "_sector_common" / "valuation"
    out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    started = _now()
    worker_count = max(1, min(args.max_workers, len(targets)))
    parallel = (not args.no_parallel) and worker_count > 1

    if parallel:
        print(f"[Valuation Intake] 병렬 실행 활성화: max_workers={worker_count}")
        ordered: list[dict[str, Any] | None] = [None] * len(targets)
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            future_map = {executor.submit(_run_one, t, args): (idx, t) for idx, t in enumerate(targets)}
            for future in as_completed(future_map):
                idx, target = future_map[future]
                try:
                    ordered[idx] = future.result()
                except Exception as exc:
                    tb = traceback.format_exc()
                    print(f"[Valuation Intake] FAILED {target.company}: {exc}")
                    failure = {"company": target.company, "company_dir": target.company_dir, "stock_code": target.ticker, "error": str(exc), "traceback": tb}
                    failures.append(failure)
                    ordered[idx] = {**failure, "status": "FAILED"}
                    if args.stop_on_error:
                        raise
        rows = [r for r in ordered if isinstance(r, dict)]
    else:
        for t in targets:
            try:
                rows.append(_run_one(t, args))
            except Exception as exc:
                tb = traceback.format_exc()
                print(f"[Valuation Intake] FAILED {t.company}: {exc}")
                failure = {"company": t.company, "company_dir": t.company_dir, "stock_code": t.ticker, "error": str(exc), "traceback": tb}
                failures.append(failure)
                rows.append({**failure, "status": "FAILED"})
                if args.stop_on_error:
                    raise

    status_counts: dict[str, int] = {}
    for row in rows:
        status = str(row.get("status") or "UNKNOWN")
        status_counts[status] = status_counts.get(status, 0) + 1
    summary = {
        "agent": "valuation_intake",
        "scope": "2. Valuation Intake connected to JB Affiliate Router",
        "generated_at": _now(),
        "started_at": started,
        "field": args.field,
        "total_companies": len(targets),
        "success_count": len([r for r in rows if str(r.get("status")) != "FAILED"]),
        "failure_count": len(failures),
        "status_distribution": status_counts,
        "skip_network": args.skip_network,
        "rows": rows,
        "failures": failures,
    }
    _write_json(out_dir / "valuation_intake_30_run_summary.json", summary)
    _write_csv(out_dir / "valuation_intake_30_run_summary.csv", rows)
    md = ["# Valuation Intake 30 Run Summary", "", f"- generated_at: {summary['generated_at']}", f"- success_count: {summary['success_count']}", f"- failure_count: {summary['failure_count']}", "", "## Status Distribution", ""]
    for k, v in sorted(status_counts.items()):
        md.append(f"- {k}: {v}")
    (out_dir / "valuation_intake_30_run_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
