# -*- coding: utf-8 -*-
from __future__ import annotations

"""Compatibility check for Macro Intake in the latest JB 0→3 pipeline.

Why this exists
---------------
The restored/latest Macro Intake primarily works through:
- global macro CSV outputs under data/_global_common/macro
- per-company macro/intake/macro_intake_manifest.json
- optional legacy company files such as som_intake_*.csv, macro_signal_*.csv, *_macro*.json

Older checks required the full legacy company layout for every company.  In the
current pipeline that is too strict: a company can be valid when the manifest
points to the global macro outputs even if optional company-level signal/SOM
files are absent.  This checker therefore keeps hard validation for files that
are actually required by downstream Macro Agent/JB Business flows and treats
legacy company CSVs as evidence-quality diagnostics unless --strict-legacy-layout
is requested.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve()
for parent in ROOT.parents:
    if (parent / "src").exists() and str(parent / "src") not in sys.path:
        sys.path.insert(0, str(parent / "src"))
        break

from common.data_paths import DATA_DIR, normalize_field_name, rel_project_path
from common.universe_targets import load_universe_targets


def _read_csv_ok(path: Path) -> tuple[bool, int, int, str]:
    if not path.exists() or path.stat().st_size <= 0:
        return False, 0, 0, "missing_or_empty"
    last_exc = None
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            df = pd.read_csv(path, encoding=enc)
            if df.empty:
                return False, 0, int(len(df.columns)), "zero_rows"
            return True, int(len(df)), int(len(df.columns)), "OK"
        except Exception as exc:  # pragma: no cover - diagnostic path
            last_exc = exc
    return False, 0, 0, f"read_error:{last_exc}"


def _read_json(path: Path) -> dict[str, Any] | list[Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _json_ok(path: Path) -> bool:
    data = _read_json(path)
    return data is not None


def _latest_csv(common: Path, pattern: str, fixed_name: str) -> Path | None:
    fixed = common / fixed_name
    if fixed.exists() and fixed.stat().st_size > 0:
        return fixed
    files = sorted(
        [p for p in common.glob(pattern) if p.is_file() and p.stat().st_size > 0],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def _latest_json(common: Path, pattern: str, fixed_name: str) -> Path | None:
    fixed = common / fixed_name
    if fixed.exists() and _json_ok(fixed):
        return fixed
    files = sorted(
        [p for p in common.glob(pattern) if p.is_file() and p.stat().st_size > 0 and _json_ok(p)],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def _manifest_is_ready(manifest_data: Any) -> tuple[bool, str, int, list[str]]:
    if not isinstance(manifest_data, dict):
        return False, "manifest_not_object", 0, []
    status = str(manifest_data.get("status") or "").upper()
    restored_file_count = int(manifest_data.get("restored_file_count") or 0)
    global_outputs = manifest_data.get("global_macro_outputs") or []
    if isinstance(global_outputs, str):
        global_outputs = [global_outputs]
    if status in {"ERROR", "FAILED", "FAIL"}:
        return False, f"bad_status:{status}", restored_file_count, list(global_outputs)
    if restored_file_count > 0 or global_outputs:
        return True, "manifest_ready", restored_file_count, list(global_outputs)
    # Some older manifests only keep status/company metadata. Still accept them
    # when status is non-empty and not a failure, because global macro files are
    # validated separately and Macro Agent can read the manifest context.
    if status:
        return True, "manifest_status_only", restored_file_count, list(global_outputs)
    return False, "manifest_has_no_ready_signal", restored_file_count, list(global_outputs)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Macro Intake restored/latest outputs for JB pipeline.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--require-company-signal", action="store_true", help="Require macro_signal_*.csv for every company.")
    parser.add_argument("--strict-legacy-layout", action="store_true", help="Require legacy SOM CSV and company macro JSON for every company, matching the old checker.")
    args = parser.parse_args()

    field = normalize_field_name(args.field, "반도체")
    field_root = DATA_DIR / field
    common = DATA_DIR / "_global_common" / "macro"
    failures: list[dict[str, Any]] = []

    global_specs = {
        "macro_common": ("macro_공통_*.csv", "macro_공통_20260608.csv"),
        "macro_monthly": ("macro_월별_*.csv", "macro_월별_20260608.csv"),
        "macro_daily": ("macro_일별_*.csv", "macro_일별_20260608.csv"),
        "macro_run_summary_csv": ("macro_run_summary_*.csv", "macro_run_summary_latest.csv"),
    }
    global_checks: list[dict[str, Any]] = []
    for key, (pattern, fixed) in global_specs.items():
        path = _latest_csv(common, pattern, fixed)
        if not path:
            row = {"key": key, "file": rel_project_path(common / fixed), "ok": False, "rows": 0, "columns": 0, "message": "missing"}
            global_checks.append(row)
            failures.append({"scope": "global", **row})
            continue
        ok, rows, cols, msg = _read_csv_ok(path)
        row = {"key": key, "file": rel_project_path(path), "ok": ok, "rows": rows, "columns": cols, "message": msg}
        global_checks.append(row)
        if not ok:
            failures.append({"scope": "global", **row})

    for key, pattern, fixed in [
        ("macro_run_summary_json", "macro_run_summary_*.json", "macro_run_summary_latest.json"),
        ("macro_run_summary_legacy_json", "macro_run_summary_20260608.json", "macro_run_summary_20260608.json"),
    ]:
        path = _latest_json(common, pattern, fixed)
        ok = bool(path and _json_ok(path))
        row = {
            "key": key,
            "file": rel_project_path(path or (common / fixed)),
            "ok": ok,
            "rows": None,
            "columns": None,
            "message": "OK" if ok else "missing_or_invalid_json",
        }
        global_checks.append(row)
        if not ok:
            failures.append({"scope": "global", **row})

    company_checks: list[dict[str, Any]] = []
    for t in load_universe_targets(field, strict_count=None):
        base = field_root / t.company / "macro"
        intake = base / "intake"
        manifest = intake / "macro_intake_manifest.json"
        manifest_data = _read_json(manifest)
        ok_manifest_json = manifest_data is not None
        manifest_ready, manifest_message, restored_file_count, global_outputs = _manifest_is_ready(manifest_data)

        som_files = sorted(intake.glob("som_intake_*.csv"))
        signal_files = sorted(base.glob("macro_signal_*.csv"))
        macro_jsons = sorted([p for p in base.glob("*_macro*.json") if p.is_file()])
        ok_som = any(_read_csv_ok(p)[0] for p in som_files)
        ok_signal = any(_read_csv_ok(p)[0] for p in signal_files)
        ok_json = any(_json_ok(p) for p in macro_jsons)

        ok = ok_manifest_json and manifest_ready
        if args.require_company_signal:
            ok = ok and ok_signal
        if args.strict_legacy_layout:
            ok = ok and ok_som and ok_json

        row = {
            "company": t.company,
            "company_dir": t.company_dir,
            "ticker": t.ticker,
            "ok": bool(ok),
            "manifest": rel_project_path(manifest),
            "manifest_message": manifest_message,
            "restored_file_count": restored_file_count,
            "global_macro_outputs": len(global_outputs),
            "som_files": len(som_files),
            "som_ok": ok_som,
            "signal_files": len(signal_files),
            "signal_ok": ok_signal,
            "macro_json_files": len(macro_jsons),
            "macro_json_ok": ok_json,
            "policy": "strict_legacy_layout" if args.strict_legacy_layout else "latest_manifest_compatible",
        }
        company_checks.append(row)
        if not ok:
            failures.append({"scope": "company", **row})

    out_dir = field_root / "_sector_common" / "macro"
    out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(global_checks).to_csv(out_dir / "macro_global_check_latest.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(company_checks).to_csv(out_dir / "macro_company_check_latest.csv", index=False, encoding="utf-8-sig")
    pass_count = sum(1 for x in company_checks if x.get("ok"))
    payload = {
        "field": field,
        "checked_at": datetime.now().isoformat(timespec="seconds"),
        "policy": "strict_legacy_layout" if args.strict_legacy_layout else "latest_manifest_compatible",
        "global_pass_count": sum(1 for x in global_checks if x.get("ok")),
        "global_fail_count": sum(1 for x in global_checks if not x.get("ok")),
        "pass_count": pass_count,
        "fail_count": len(failures),
        "global_checks": global_checks,
        "company_checks": company_checks,
        "failures": failures,
    }
    (out_dir / "macro_check_latest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"pass_count": pass_count, "fail_count": len(failures), "failures": failures[:10]}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
