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

import pandas as pd
from common.data_paths import normalize_field_name, DATA_DIR, company_name
from common.universe_targets import load_universe_targets


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def main() -> int:
    ap=argparse.ArgumentParser(description="Check Risk Intake outputs for canonical 30 companies.")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--require-events-csv", action="store_true")
    ap.add_argument("--require-dart-success", action="store_true")
    ap.add_argument("--strict-router", action="store_true")
    args=ap.parse_args()
    field=normalize_field_name(args.field)
    rows=[]; failures=[]
    for t in load_universe_targets(field, strict_count=None):
        cname=company_name(t.company_dir)
        intake_dir=DATA_DIR/field/cname/"risk"/"intake"
        bundle=intake_dir/"risk_intake_bundle.json"
        events=intake_dir/"risk_source_events.csv"
        smap=intake_dir/"risk_source_map.json"
        manifest=intake_dir/"risk_intake_manifest.json"
        b=read_json(bundle)
        m=read_json(manifest)
        ok=True; reasons=[]
        if not bundle.exists(): ok=False; reasons.append("missing risk_intake_bundle.json")
        if not smap.exists(): ok=False; reasons.append("missing risk_source_map.json")
        if not manifest.exists(): ok=False; reasons.append("missing risk_intake_manifest.json")
        if args.require_events_csv and not events.exists(): ok=False; reasons.append("missing risk_source_events.csv")
        event_rows=-1
        if events.exists():
            try:
                event_rows=len(pd.read_csv(events, dtype=str))
            except Exception as exc:
                ok=False; reasons.append(f"events csv read failed: {exc}")
        status=b.get("status") or m.get("status") or ""
        if status not in {"RISK_INTAKE_READY", ""}:
            ok=False; reasons.append(f"unexpected status={status}")
        router_status=(m.get("upstream_jb_affiliate_router") or b.get("upstream_jb_affiliate_router") or {}).get("status", "")
        if args.strict_router and router_status != "FOUND":
            ok=False; reasons.append(f"router_status={router_status}")
        dart_status=((m.get("collection_status") or b.get("collection_status") or {}).get("dart") or {}).get("status", "")
        if args.require_dart_success and dart_status != "success":
            ok=False; reasons.append(f"dart_status={dart_status}")
        row={
            "company":t.company, "company_dir":t.company_dir, "stock_code":t.ticker,
            "status":status, "ok":ok, "reasons":"; ".join(reasons),
            "router_status":router_status, "dart_status":dart_status,
            "event_rows":event_rows,
            "bundle":str(bundle), "manifest":str(manifest),
        }
        rows.append(row)
        if not ok: failures.append(row)
    out_dir=DATA_DIR/field/"_sector_common"/"risk"; out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out_dir/"risk_intake_30_check_summary.csv", index=False, encoding="utf-8-sig")
    payload={"pass_count":len(rows)-len(failures),"fail_count":len(failures),"failures":failures,"rows":rows}
    (out_dir/"risk_intake_30_check_summary.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"pass_count":payload["pass_count"],"fail_count":payload["fail_count"],"failures":failures[:10]}, ensure_ascii=False, indent=2))
    return 0 if not failures else 1

if __name__ == "__main__":
    raise SystemExit(main())
