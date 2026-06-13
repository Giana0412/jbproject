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

from common.data_paths import normalize_field_name, company_agent_dir, field_common_dir
from common.universe_targets import load_universe_targets


def _target_dict(t: Any) -> dict[str, Any]:
    return t.to_dict() if hasattr(t, "to_dict") else dict(t)


def check_all(*, field: str, require_daily_csv: bool = False) -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for t in [_target_dict(x) for x in load_universe_targets(field)]:
        company_dir = t.get("company_dir") or t.get("company")
        company = t.get("company") or company_dir
        intake_dir = company_agent_dir(company_dir, "liquidity", create=False) / "intake"
        manifest_path = intake_dir / "liquidity_intake_manifest.json"
        daily_path = intake_dir / "liquidity_daily_ohlcv.csv"
        metrics_path = intake_dir / "liquidity_metrics.csv"
        ok = True
        issues: list[str] = []
        manifest: dict[str, Any] = {}
        if not manifest_path.exists():
            ok = False; issues.append("missing_manifest")
        else:
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception as exc:
                ok = False; issues.append(f"manifest_json_error:{exc}")
        status = manifest.get("status") if manifest else None
        if status == "ERROR_NO_DAILY_DATA":
            ok = False; issues.append("status_ERROR_NO_DAILY_DATA")
        if require_daily_csv and not daily_path.exists():
            ok = False; issues.append("missing_daily_csv")
        if not metrics_path.exists():
            ok = False; issues.append("missing_metrics_csv")
        router = manifest.get("upstream_jb_affiliate_router", {}) if isinstance(manifest, dict) else {}
        row = {
            "company_dir": company_dir,
            "company": company,
            "status": status,
            "manifest": str(manifest_path),
            "daily_csv_exists": daily_path.exists(),
            "metrics_csv_exists": metrics_path.exists(),
            "router_status": router.get("status") if isinstance(router, dict) else "",
            "ok": ok,
            "issues": ";".join(issues),
        }
        rows.append(row)
        if not ok:
            failures.append(row)
    out_dir = field_common_dir("liquidity", field=field, create=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "check": "liquidity_intake_30",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "field": field,
        "expected_companies": len(rows),
        "pass_count": len(rows) - len(failures),
        "fail_count": len(failures),
        "failures": failures,
        "rows": rows,
    }
    json_path = out_dir / "liquidity_intake_30_check.json"
    csv_path = out_dir / "liquidity_intake_30_check.csv"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    try:
        import pandas as pd
        pd.DataFrame(rows).to_csv(csv_path, index=False, encoding="utf-8-sig")
    except Exception:
        pass
    print("=== Liquidity Intake 30 Check ===")
    print(f"field: {field}")
    print(f"expected_companies: {payload['expected_companies']}")
    print(f"pass_count: {payload['pass_count']}")
    print(f"fail_count: {payload['fail_count']}")
    print(f"failures: {failures}")
    print(f"check_json: {json_path}")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check Liquidity Intake outputs for 30 companies.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--require-daily-csv", action="store_true")
    args = p.parse_args(argv)
    result = check_all(field=args.field, require_daily_csv=args.require_daily_csv)
    return 0 if result["fail_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
