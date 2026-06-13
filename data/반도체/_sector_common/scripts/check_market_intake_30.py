# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

PROJECT_ROOT = Path(__file__).resolve()
for parent in PROJECT_ROOT.parents:
    if (parent / "src" / "common" / "data_paths.py").exists():
        sys.path.insert(0, str(parent / "src"))
        sys.path.insert(0, str(parent))
        break

from common.data_paths import company_root, normalize_field_name, field_common_dir
from common.universe_targets import load_universe_targets


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {"value": obj}
    except Exception:
        return None


def _target_dict(t: Any) -> dict[str, Any]:
    return t.to_dict() if hasattr(t, "to_dict") else dict(t)


def check_all(*, field: str, require_price_csv: bool = False) -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    targets = [_target_dict(t) for t in load_universe_targets(field)]
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for t in targets:
        company = t.get("company") or t.get("company_dir")
        company_dir = t.get("company_dir") or company
        root = company_root(company_dir, field=field, create=False)
        intake_dir = root / "market" / "intake"
        manifest_path = intake_dir / "market_intake_manifest.json"
        price_path = intake_dir / "market_price_timeseries.csv"
        metrics_path = intake_dir / "market_metrics.csv"
        bundle_path = intake_dir / "market_intake_bundle.json"
        m = _read_json(manifest_path)
        status = (m or {}).get("status") if m else "MISSING_MANIFEST"
        fail_reasons: list[str] = []
        if not m:
            fail_reasons.append("missing_manifest")
        if not price_path.exists():
            fail_reasons.append("missing_price_csv")
        if require_price_csv and (not price_path.exists() or price_path.stat().st_size <= 0):
            fail_reasons.append("empty_price_csv")
        if not metrics_path.exists():
            fail_reasons.append("missing_metrics_csv")
        if not bundle_path.exists():
            fail_reasons.append("missing_bundle_json")
        if m and (m.get("decision_label_scope") or "").find("approval_labels_reserved") < 0:
            fail_reasons.append("decision_label_scope_missing")
        row = {
            "company_dir": company_dir,
            "company": company,
            "ticker": t.get("ticker"),
            "status": status,
            "manifest_exists": manifest_path.exists(),
            "price_csv_exists": price_path.exists(),
            "metrics_csv_exists": metrics_path.exists(),
            "bundle_json_exists": bundle_path.exists(),
            "price_rows": ((m or {}).get("counts") or {}).get("price_rows"),
            "metric_rows": ((m or {}).get("counts") or {}).get("metric_rows"),
            "fail_reasons": ";".join(fail_reasons),
        }
        rows.append(row)
        if fail_reasons:
            failures.append(row)
    out_dir = field_common_dir("market", field=field, create=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "check": "market_intake_30",
        "field": field,
        "expected_companies": len(targets),
        "pass_count": len(targets) - len(failures),
        "fail_count": len(failures),
        "rows": rows,
        "failures": failures,
    }
    (out_dir / "market_intake_30_check.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    try:
        import pandas as pd
        pd.DataFrame(rows).to_csv(out_dir / "market_intake_30_check.csv", index=False, encoding="utf-8-sig")
    except Exception:
        pass
    print("=== Market Intake 30 Check ===")
    print(f"field: {field}")
    print(f"expected_companies: {summary['expected_companies']}")
    print(f"pass_count: {summary['pass_count']}")
    print(f"fail_count: {summary['fail_count']}")
    if failures:
        print("failures:")
        for f in failures[:10]:
            print(f"  - {f.get('company')}: {f.get('fail_reasons')}")
    else:
        print("failures: []")
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check Market Intake outputs for 30 semiconductor companies.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--require-price-csv", action="store_true")
    args = p.parse_args(argv)
    summary = check_all(field=args.field, require_price_csv=args.require_price_csv)
    return 0 if summary.get("fail_count") == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
