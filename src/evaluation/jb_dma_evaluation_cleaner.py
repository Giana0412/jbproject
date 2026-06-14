from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from common.data_paths import normalize_field_name
from common.jb_agent_outcome_targets import TARGET_SPECS, target_direction_for_name, target_unit_for_name
from common.jb_dma_history_schema import AGENT_OUTCOME_COLUMNS, AFFILIATE_OUTCOME_COLUMNS


def _escaped_unicode_folder(text: str) -> str:
    return "".join(f"#U{ord(ch):04x}" for ch in str(text))


def _evaluation_dir(field: str) -> Path:
    direct = PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation"
    escaped = PROJECT_ROOT / "data" / _escaped_unicode_folder(field) / "_sector_common" / "evaluation"
    if direct.exists() or not escaped.exists():
        return direct
    return escaped


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            with path.open("r", newline="", encoding=enc) as f:
                return list(csv.DictReader(f))
        except Exception:
            continue
    return []


def _write_csv(path: Path, columns: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows([{c: r.get(c, "") for c in columns} for r in rows])


def _date_text(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    for fmt in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except Exception:
            pass
    return text[:10]


def _normalize_rows(rows: list[dict[str, Any]], columns: list[str], *, keep_as_of: str = "", keep_data_cut_off: str = "", drop_deprecated_targets: bool = False) -> tuple[list[dict[str, Any]], dict[str, int]]:
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    stats = {"input": len(rows), "kept": 0, "dropped_by_snapshot": 0, "dropped_deprecated_target": 0, "dropped_duplicate": 0, "backfilled_data_cut_off": 0}
    target_asof = _date_text(keep_as_of)
    target_cut = _date_text(keep_data_cut_off)
    for r in rows:
        rr = {c: r.get(c, "") for c in columns}
        if not str(rr.get("data_cut_off") or "").strip():
            rr["data_cut_off"] = str(rr.get("signal_date") or rr.get("as_of") or "")
            stats["backfilled_data_cut_off"] += 1
        if not str(rr.get("signal_date") or "").strip():
            rr["signal_date"] = str(rr.get("as_of") or rr.get("data_cut_off") or "")
        if not str(rr.get("target_unit") or "").strip():
            rr["target_unit"] = target_unit_for_name(str(rr.get("target_name") or ""))
        if not str(rr.get("target_direction") or "").strip():
            rr["target_direction"] = target_direction_for_name(str(rr.get("target_name") or ""))
        if drop_deprecated_targets and str(rr.get("target_name") or "") not in TARGET_SPECS:
            stats["dropped_deprecated_target"] += 1
            continue
        if target_asof and _date_text(rr.get("as_of") or rr.get("signal_date")) != target_asof:
            stats["dropped_by_snapshot"] += 1
            continue
        if target_cut and _date_text(rr.get("data_cut_off") or rr.get("signal_date") or rr.get("as_of")) != target_cut:
            stats["dropped_by_snapshot"] += 1
            continue
        if "affiliate" in columns:
            key = (rr.get("as_of", ""), rr.get("data_cut_off", ""), rr.get("company", ""), rr.get("ticker", ""), rr.get("affiliate", ""), rr.get("agent_model", ""), rr.get("target_name", ""))
        else:
            key = (rr.get("as_of", ""), rr.get("data_cut_off", ""), rr.get("company", ""), rr.get("ticker", ""), rr.get("agent", ""), rr.get("component_name", ""), rr.get("target_name", ""))
        if key in seen:
            stats["dropped_duplicate"] += 1
            continue
        seen.add(key)
        out.append(rr)
    stats["kept"] = len(out)
    return out, stats


def clean(field: str, *, keep_as_of: str = "", keep_data_cut_off: str = "", drop_deprecated_targets: bool = False, write: bool = False) -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    base = _evaluation_dir(field)
    paths = {
        "agent": (base / "agent_outcome_history.csv", AGENT_OUTCOME_COLUMNS),
        "affiliate": (base / "affiliate_outcome_history.csv", AFFILIATE_OUTCOME_COLUMNS),
    }
    report: dict[str, Any] = {"field": field, "evaluation_dir": str(base), "write": bool(write), "keep_as_of": keep_as_of, "keep_data_cut_off": keep_data_cut_off, "drop_deprecated_targets": drop_deprecated_targets}
    for name, (path, cols) in paths.items():
        rows = _read_csv(path)
        cleaned, stats = _normalize_rows(rows, cols, keep_as_of=keep_as_of, keep_data_cut_off=keep_data_cut_off, drop_deprecated_targets=drop_deprecated_targets)
        report[name] = stats
        if write:
            backup = path.with_suffix(path.suffix + ".bak")
            if path.exists() and not backup.exists():
                backup.write_bytes(path.read_bytes())
            _write_csv(path, cols, cleaned)
            print(f"[dma-clean] wrote {path} backup={backup}")
        else:
            print(f"[dma-clean][DRY-RUN] {name} {stats}")
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Normalize/clean JB DMA outcome histories: backfill data_cut_off, remove duplicates, optionally keep one snapshot.")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--keep-as-of", default="", help="Optional: keep only this as_of snapshot.")
    ap.add_argument("--keep-data-cut-off", default="", help="Optional: keep only this data_cut_off snapshot.")
    ap.add_argument("--drop-deprecated-targets", action="store_true")
    ap.add_argument("--write", action="store_true", help="Actually write cleaned CSVs. Without this, only dry-run stats are printed.")
    args = ap.parse_args(argv)
    clean(args.field, keep_as_of=args.keep_as_of.strip(), keep_data_cut_off=args.keep_data_cut_off.strip(), drop_deprecated_targets=bool(args.drop_deprecated_targets), write=bool(args.write))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
