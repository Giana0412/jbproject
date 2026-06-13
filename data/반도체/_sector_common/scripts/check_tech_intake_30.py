from __future__ import annotations
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.universe_targets import load_universe_targets
from common.data_paths import DATA_DIR, normalize_field_name, safe_name


def _find_company_dir(field: str, company: str, company_dir: str) -> Path:
    root = DATA_DIR / safe_name(field, "반도체")
    for name in [company, company_dir, safe_name(company, company)]:
        p = root / name
        if p.exists():
            return p
    return root / safe_name(company, company)


def main() -> int:
    ap = argparse.ArgumentParser(description="Check Tech Intake manifests for 30 companies")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--require-csv-source", action="store_true")
    ap.add_argument("--strict-ok", action="store_true")
    ns = ap.parse_args()
    field = normalize_field_name(ns.field, "반도체")
    targets = [t.to_dict() if hasattr(t, "to_dict") else dict(t) for t in load_universe_targets(field, strict_count=None)]
    failures, rows = [], []
    for t in targets:
        company = t.get("company", "")
        company_dir = t.get("company_dir", "")
        base = _find_company_dir(field, company, company_dir)
        manifest_path = base / "tech" / "intake" / "tech_intake_manifest.json"
        if not manifest_path.exists():
            failures.append({"company": company, "reason": "manifest_missing", "path": str(manifest_path)})
            continue
        try:
            m = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as e:
            failures.append({"company": company, "reason": "manifest_read_error", "error": repr(e)})
            continue
        status = m.get("status")
        counts = m.get("counts", {})
        csv_files = int(counts.get("csv_files") or 0)
        if ns.strict_ok and status != "OK":
            failures.append({"company": company, "reason": "status_not_ok", "status": status})
        elif status not in {"OK", "PARTIAL"}:
            failures.append({"company": company, "reason": "bad_status", "status": status})
        if ns.require_csv_source and csv_files <= 0:
            failures.append({"company": company, "reason": "csv_source_missing", "csv_files": csv_files})
        if not m.get("tech_router_bridge"):
            failures.append({"company": company, "reason": "tech_router_bridge_missing"})
        rows.append({"company": company, "status": status, "csv_files": csv_files, "csv_source_rows": counts.get("csv_source_rows", 0), "manifest": str(manifest_path)})
    pass_count = len(targets) - len({f["company"] for f in failures})
    out = {"pass_count": pass_count, "fail_count": len({f['company'] for f in failures}), "failures": failures, "rows": rows}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not failures else 1

if __name__ == "__main__":
    raise SystemExit(main())
