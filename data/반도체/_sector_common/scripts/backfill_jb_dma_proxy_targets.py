from __future__ import annotations

"""Backfill newly added proxy target rows into existing JB DMA outcome history.

Use this after applying the proxy-target patch to a project that already has
Jan~Apr or Jan~Oct rows created by v5.  It does not overwrite manually entered
actual target values.  It only appends missing proxy target skeleton rows and,
optionally, fills their realized values from post-signal data.
"""

import argparse
import csv
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from common.data_paths import normalize_field_name
from common.jb_agent_outcome_targets import AGENT_OUTCOME_TARGETS, target_direction_for_name, target_unit_for_name
from common.jb_dma_history_schema import AGENT_OUTCOME_COLUMNS
from evaluation.jb_realized_outcome_calculator import fill_agent_history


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


def _between(value: str, start: str, end: str) -> bool:
    v = str(value or "")[:10]
    return (not start or v >= start) and (not end or v <= end)


def backfill_proxy_rows(field: str, *, start: str = "", end: str = "") -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    base = PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation"
    path = base / "agent_outcome_history.csv"
    rows = _read_csv(path)
    if not rows:
        return {"path": str(path), "rows": 0, "appended": 0, "status": "NO_HISTORY"}

    key_cols = ("as_of", "data_cut_off", "company", "ticker", "agent", "component_name", "target_name")
    existing_keys = {tuple(str(r.get(k, "")) for k in key_cols) for r in rows}

    signal_seen: set[tuple[str, ...]] = set()
    appended: list[dict[str, Any]] = []
    for r in rows:
        as_of = str(r.get("as_of") or r.get("signal_date") or "")[:10]
        if not _between(as_of, start, end):
            continue
        agent = str(r.get("agent") or "").strip()
        if not agent or agent not in AGENT_OUTCOME_TARGETS:
            continue
        sig_key = (
            str(r.get("as_of", "")), str(r.get("data_cut_off", "")), str(r.get("field", field)),
            str(r.get("company", "")), str(r.get("ticker", "")), agent, str(r.get("component_name", "")),
            str(r.get("domain_signal", "")), str(r.get("component_signal", "")),
        )
        if sig_key in signal_seen:
            continue
        signal_seen.add(sig_key)
        for target in AGENT_OUTCOME_TARGETS.get(agent, {}).get("targets", []):
            new_key = (sig_key[0], sig_key[1], sig_key[3], sig_key[4], sig_key[5], sig_key[6], str(target))
            if new_key in existing_keys:
                continue
            rr = {c: "" for c in AGENT_OUTCOME_COLUMNS}
            rr.update({
                "as_of": sig_key[0],
                "field": sig_key[2],
                "company": sig_key[3],
                "ticker": sig_key[4],
                "agent": sig_key[5],
                "component_name": sig_key[6],
                "data_cut_off": sig_key[1] or sig_key[0],
                "signal_date": sig_key[0],
                "domain_signal": sig_key[7],
                "component_signal": sig_key[8],
                "target_name": target,
                "target_unit": target_unit_for_name(str(target)),
                "target_direction": target_direction_for_name(str(target)),
                "target_status": "PENDING_PROXY_REALIZED_OUTCOME",
                "notes": "v7 proxy target backfill row; target_value는 post-signal data로 자동 산출 가능하면 채움",
            })
            appended.append(rr)
            existing_keys.add(new_key)

    if appended:
        _write_csv(path, AGENT_OUTCOME_COLUMNS, rows + appended)
    return {"path": str(path), "rows_before": len(rows), "appended": len(appended), "rows_after": len(rows) + len(appended), "snapshots_seen": len(signal_seen)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Backfill v7 proxy target rows and optionally fill target_value.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--start", default="")
    parser.add_argument("--end", default="")
    parser.add_argument("--fill", action="store_true")
    parser.add_argument("--overwrite", action="store_true", help="Recompute existing target_value too. Avoid after manual edits unless intended.")
    parser.add_argument("--only-ready", action="store_true", default=True)
    args = parser.parse_args(argv)

    report = backfill_proxy_rows(args.field, start=args.start.strip(), end=args.end.strip())
    print("[proxy-backfill][rows] " + " ".join(f"{k}={v}" for k, v in report.items()))
    if args.fill:
        # Fill all matching snapshots at once. Existing manual target values are preserved unless --overwrite is set.
        fill_report = fill_agent_history(args.field, overwrite=bool(args.overwrite), only_ready=True, as_of_date="", data_cut_off="")
        print("[proxy-backfill][fill] " + " ".join(f"{k}={v}" for k, v in fill_report.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
