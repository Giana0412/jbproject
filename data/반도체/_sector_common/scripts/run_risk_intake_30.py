# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
PROJECT_ROOT = SCRIPT_PATH.parents[4]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("PYTHONPATH", str(SRC_DIR))
try:
    from common.stdio import configure_utf8_stdio
    configure_utf8_stdio()
except Exception:
    pass

def load_dotenv() -> None:
    for path in [PROJECT_ROOT / ".env", Path.cwd() / ".env"]:
        try:
            if not path.exists():
                continue
            for raw in path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
        except Exception:
            continue
load_dotenv()

from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
from common.data_paths import normalize_field_name, DATA_DIR
from common.universe_targets import load_universe_targets
from data_intake.risk_intake.runner import run_risk_intake, RISK_INTAKE_VERSION


def _has_dart_key() -> bool:
    return bool(os.getenv("DART_API_KEY") or os.getenv("OPENDART_API_KEY") or os.getenv("OPEN_DART_API_KEY"))


def _row_from_packet(packet: dict, error: str = "") -> dict:
    company = packet.get("company") or {}
    domain = packet.get("domain_preview") or {}
    counts = ((packet.get("output_files") or {}),)
    return {
        "company": company.get("name", ""),
        "company_dir": company.get("company_dir", ""),
        "stock_code": company.get("stock_code", ""),
        "status": packet.get("status", "ERROR" if error else ""),
        "domain_label": domain.get("domain_label", ""),
        "event_count": len(packet.get("events") or []),
        "hard_gate_count": len(packet.get("hard_gate_events") or []),
        "elevated_count": len(packet.get("elevated_events") or []),
        "missing_metric_count": len(packet.get("data_gaps") or []),
        "router_status": (packet.get("upstream_jb_affiliate_router") or {}).get("status", ""),
        "bundle_json": (packet.get("output_files") or {}).get("bundle_json", ""),
        "manifest_json": (packet.get("output_files") or {}).get("manifest_json", ""),
        "error": error,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Risk Intake for canonical 30 semiconductor companies.")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--start-date", default="20210101")
    ap.add_argument("--end-date", default="")
    ap.add_argument("--skip-network", action="store_true", help="DART/KIND live collection off. Creates source-ref/local-file evidence only.")
    ap.add_argument("--fetch-dart", action="store_true", help="Force OpenDART list/document.xml collection.")
    ap.add_argument("--no-fetch-dart", action="store_true", help="Disable OpenDART even when an API key is available.")
    ap.add_argument("--fetch-kind-pages", action="store_true")
    ap.add_argument("--fetch-kind-dynamic", action="store_true", help="Read local KIND/KRX xls/csv files or Selenium depending on mode.")
    ap.add_argument("--kind-dynamic-mode", default="files", choices=["auto", "files", "selenium"])
    ap.add_argument("--kind-dynamic-dir", default=None)
    ap.add_argument("--warning-csv", default=None)
    ap.add_argument("--max-disclosures", type=int, default=120)
    ap.add_argument("--max-documents", type=int, default=8)
    ap.add_argument("--max-snippets", type=int, default=8)
    ap.add_argument("--only", action="append", default=None, help="회사명/slug/종목코드 일부만 실행. 여러 번 지정 가능.")
    ap.add_argument("--max-workers", type=int, default=int(os.getenv("RISK_INTAKE_MAX_WORKERS", "3")))
    ap.add_argument("--no-parallel", action="store_true")
    ap.add_argument("--stop-on-error", action="store_true")
    args = ap.parse_args()

    field = normalize_field_name(args.field)
    targets = load_universe_targets(field, strict_count=None)
    if args.only:
        needles = {x.strip().lower() for x in args.only if str(x).strip()}
        targets = [t for t in targets if any(n in (t.company.lower(), t.company_dir.lower(), t.ticker.lower()) for n in needles)]
    if not targets:
        raise SystemExit("No universe targets matched.")

    end_date = args.end_date or None
    fetch_dart = False
    if not args.skip_network and not args.no_fetch_dart:
        fetch_dart = bool(args.fetch_dart or _has_dart_key())
    if not args.skip_network and not fetch_dart:
        print("[Risk Intake] warning: DART API key not found. DART live collection is skipped; set DART_API_KEY or pass --fetch-dart after configuring .env.")
    if args.skip_network:
        print("[Risk Intake] skip-network=True: DART/KIND live collection disabled.")

    workers = 1 if args.no_parallel else max(1, int(args.max_workers or 1))
    if workers > 1:
        print(f"[Risk Intake] 병렬 실행 활성화: max_workers={workers}")
    else:
        print("[Risk Intake] 순차 실행")

    def run_one(t):
        print(f"[risk] {t.company} ({t.ticker}) / start={args.start_date} / fetch_dart={fetch_dart} / skip_network={args.skip_network}")
        return run_risk_intake(
            company_dir=t.company_dir,
            company=t.company,
            field=field,
            stock_code=t.ticker,
            start_date=args.start_date,
            end_date=end_date or __import__('datetime').datetime.now().strftime('%Y%m%d'),
            fetch_dart=fetch_dart,
            fetch_kind_pages=(False if args.skip_network else bool(args.fetch_kind_pages)),
            fetch_kind_dynamic=(False if args.skip_network else bool(args.fetch_kind_dynamic)),
            kind_dynamic_mode=args.kind_dynamic_mode,
            kind_dynamic_dir=args.kind_dynamic_dir,
            warning_csv=args.warning_csv,
            max_disclosures=args.max_disclosures,
            max_documents=args.max_documents,
            max_snippets=args.max_snippets,
        )

    rows=[]; errors=[]
    if workers > 1:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs={ex.submit(run_one,t): t for t in targets}
            for fut in as_completed(futs):
                t=futs[fut]
                try:
                    packet=fut.result()
                    rows.append(_row_from_packet(packet))
                except Exception as exc:
                    err={"company":t.company,"company_dir":t.company_dir,"stock_code":t.ticker,"error":str(exc)}
                    print(f"[Risk Intake] ERROR: {err}")
                    errors.append(err)
                    rows.append({"company":t.company,"company_dir":t.company_dir,"stock_code":t.ticker,"status":"ERROR","error":str(exc)})
                    if args.stop_on_error:
                        raise
    else:
        for t in targets:
            try:
                packet=run_one(t); rows.append(_row_from_packet(packet))
            except Exception as exc:
                err={"company":t.company,"company_dir":t.company_dir,"stock_code":t.ticker,"error":str(exc)}
                print(f"[Risk Intake] ERROR: {err}")
                errors.append(err); rows.append({"company":t.company,"company_dir":t.company_dir,"stock_code":t.ticker,"status":"ERROR","error":str(exc)})
                if args.stop_on_error: raise

    out_dir = DATA_DIR / field / "_sector_common" / "risk"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload={
        "agent":"risk", "intake":"risk_intake", "intake_version": RISK_INTAKE_VERSION,
        "status":"RISK_INTAKE_30_READY" if not errors else "RISK_INTAKE_30_PARTIAL",
        "field":field, "company_count":len(targets), "success_count":len([r for r in rows if not r.get('error')]),
        "error_count":len(errors), "errors":errors, "rows":rows,
    }
    (out_dir/"risk_intake_30_run_summary.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.DataFrame(rows).to_csv(out_dir/"risk_intake_30_run_summary.csv", index=False, encoding="utf-8-sig")
    print(f"[Risk Intake] 30개 실행 요약 저장: {out_dir/'risk_intake_30_run_summary.json'}")
    print(f"[Risk Intake] 완료: success_count={payload['success_count']} error_count={payload['error_count']}")
    return 0 if not errors else 1

if __name__ == "__main__":
    raise SystemExit(main())
