from __future__ import annotations
import argparse, json, os, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.universe_targets import load_universe_targets
from common.data_paths import normalize_field_name, DATA_DIR, safe_name
from data_intake.tech_intake.runner import run_intake


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Tech Intake for 30 semiconductor companies")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--max-workers", type=int, default=int(os.getenv("TECH_INTAKE_MAX_WORKERS", "3")))
    ap.add_argument("--no-parallel", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-network", action="store_true", help="Compatibility option; CSV-backed tech intake never uses network.")
    ap.add_argument("--stop-on-error", action="store_true")
    ns = ap.parse_args()
    field = normalize_field_name(ns.field, "반도체")
    targets = [t.to_dict() if hasattr(t, "to_dict") else dict(t) for t in load_universe_targets(field, strict_count=None)]
    if ns.only:
        q = ns.only.strip().lower()
        targets = [t for t in targets if q in str(t.get("company", "")).lower() or q in str(t.get("company_dir", "")).lower() or q in str(t.get("ticker", "")).lower()]
    results, failures = [], []
    print(f"[Tech Intake] 병렬 실행 {'비활성화' if ns.no_parallel else '활성화'}: max_workers={ns.max_workers}")
    def one(t):
        company = t.get("company", "")
        company_dir = t.get("company_dir", "")
        ticker = t.get("ticker", "")
        market = t.get("market", "")
        print(f"[tech] {company} ({ticker}) / csv_backed=True / skip_network=True")
        return run_intake(company, company_dir, ticker, market, field)
    if ns.no_parallel or ns.max_workers <= 1:
        for t in targets:
            try:
                results.append(one(t))
            except Exception as e:
                failures.append({"company": t.get("company"), "error": repr(e)})
                print(f"[Tech Intake][ERROR] {t.get('company')}: {e}")
                if ns.stop_on_error:
                    raise
    else:
        with ThreadPoolExecutor(max_workers=ns.max_workers) as ex:
            futs = {ex.submit(one, t): t for t in targets}
            for fut in as_completed(futs):
                t = futs[fut]
                try:
                    results.append(fut.result())
                except Exception as e:
                    failures.append({"company": t.get("company"), "error": repr(e)})
                    print(f"[Tech Intake][ERROR] {t.get('company')}: {e}")
                    if ns.stop_on_error:
                        raise
    out_dir = DATA_DIR / safe_name(field, "반도체") / "_sector_common" / "tech"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "field": field,
        "target_count": len(targets),
        "pass_count": sum(1 for r in results if r.get("status") in {"OK", "PARTIAL"}),
        "fail_count": len(failures),
        "failures": failures,
        "results": [{"company": r.get("company"), "status": r.get("status"), "counts": r.get("counts", {})} for r in results],
    }
    (out_dir / "tech_intake_30_run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        import pandas as pd
        pd.DataFrame(summary["results"]).to_csv(out_dir / "tech_intake_30_run_summary.csv", index=False, encoding="utf-8-sig")
    except Exception:
        pass
    print(f"[Tech Intake] 완료: pass_count={summary['pass_count']} fail_count={summary['fail_count']}")
    return 0 if not failures else 1

if __name__ == "__main__":
    raise SystemExit(main())
