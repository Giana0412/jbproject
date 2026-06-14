from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from common.data_paths import KNOWN_COMPANY_DIRS, company_name, normalize_field_name
from common.jb_dma_history_schema import SIGNAL_EXPORT_COLUMNS
from common.jb_date_cutoff import norm_date_text

AGENTS = [
    "finance",
    "valuation",
    "liquidity",
    "market",
    "macro",
    "risk",
    "credit_collateral",
    "customer_contract",
    "facility_leasing",
    "tech",
    "jb_business",
]


def read_json(path: Path) -> Any:
    for enc in ("utf-8", "utf-8-sig", "cp949"):
        try:
            return json.loads(path.read_text(encoding=enc))
        except Exception:
            continue
    return None


def compact_path(field: str, company: str, agent: str) -> Path:
    display = company_name(company)
    return PROJECT_ROOT / "data" / field / display / agent / f"{display}_{agent}.json"


def _ticker_from_obj(obj: dict[str, Any]) -> str:
    company_obj = obj.get("company") if isinstance(obj.get("company"), dict) else {}
    return str(company_obj.get("ticker") or obj.get("ticker") or "")


def _date_text(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    # Keep YYYY-MM-DD only when possible.  Non-date strings are returned as-is.
    for fmt in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except Exception:
            pass
    return text[:10]


def _date_obj(value: Any):
    text = _date_text(value)
    if not text:
        return None
    try:
        return datetime.strptime(text[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def _infer_obj_data_cut_off(obj: dict[str, Any]) -> str:
    for key in ("data_cut_off", "data_cutoff", "data_cutoff_applied", "as_of_date"):
        value = obj.get(key)
        if value and str(value).strip() != "확인 필요":
            return _date_text(value)
    source_map = obj.get("source_map") if isinstance(obj.get("source_map"), dict) else {}
    diagnostics = source_map.get("loader_diagnostics") if isinstance(source_map.get("loader_diagnostics"), dict) else {}
    value = diagnostics.get("data_cutoff_applied")
    if value:
        return _date_text(value)
    return ""


def _infer_data_cut_off(obj: dict[str, Any], explicit: str = "", as_of_override: str = "") -> str:
    if explicit:
        return _date_text(explicit)
    source_cut = _infer_obj_data_cut_off(obj)
    if source_cut:
        return source_cut
    if as_of_override:
        return _date_text(as_of_override)
    return _date_text(obj.get("as_of") or "")


def _cutoff_status(source_as_of: str, source_data_cut_off: str, requested_data_cut_off: str) -> str:
    """Tell whether a compact JSON really looks cut-off safe for this export."""
    requested = _date_obj(requested_data_cut_off)
    src_cut = _date_obj(source_data_cut_off)
    src_as = _date_obj(source_as_of)
    if requested is None:
        return "NO_REQUESTED_CUTOFF"
    if src_cut is not None:
        return "OK" if src_cut <= requested else "SOURCE_DATA_AFTER_CUTOFF"
    # If data_cut_off is absent, source_as_of is the best weak proxy.
    if src_as is not None:
        return "OK_AS_OF_PROXY" if src_as <= requested else "SOURCE_AS_OF_AFTER_CUTOFF"
    return "UNKNOWN_SOURCE_CUTOFF"


def _base_row(
    field: str,
    company: str,
    agent: str,
    obj: dict[str, Any],
    p: Path,
    *,
    as_of_override: str = "",
    data_cut_off: str = "",
) -> dict[str, Any]:
    source_as_of = _date_text(obj.get("as_of") or "")
    source_data_cut_off = _infer_obj_data_cut_off(obj)
    as_of = _date_text(as_of_override or source_as_of)
    data_cut = _infer_data_cut_off(obj, data_cut_off, as_of_override)
    return {
        "as_of": as_of,
        "field": field,
        "company": company,
        "ticker": _ticker_from_obj(obj),
        "agent": agent,
        "domain_label": obj.get("domain_label", ""),
        "domain_signal": obj.get("domain_signal", ""),
        "component_name": "",
        "component_signal": "",
        "component_weight": "",
        "metric_value": "",
        "metric_unit": "",
        "data_cut_off": data_cut,
        "source_as_of": source_as_of,
        "source_data_cut_off": source_data_cut_off,
        "data_cut_off_status": _cutoff_status(source_as_of, source_data_cut_off, data_cut),
        "source_json_path": str(p.relative_to(PROJECT_ROOT)) if p.is_relative_to(PROJECT_ROOT) else str(p),
    }


def rows_for_agent(
    field: str,
    company: str,
    agent: str,
    *,
    as_of_override: str = "",
    data_cut_off: str = "",
) -> list[dict[str, Any]]:
    p = compact_path(field, company, agent)
    obj = read_json(p)
    if not isinstance(obj, dict):
        return []

    base = _base_row(field, company, agent, obj, p, as_of_override=as_of_override, data_cut_off=data_cut_off)
    comp = obj.get("component_signals") if isinstance(obj.get("component_signals"), dict) else {}
    weights = obj.get("component_weights") if isinstance(obj.get("component_weights"), dict) else {}
    snaps = {str(m.get("name")): m for m in obj.get("metric_snapshots", []) if isinstance(m, dict)}

    if not comp:
        return [base]

    rows: list[dict[str, Any]] = []
    for cname, c in comp.items():
        snap = snaps.get(str(cname), {})
        row = dict(base)
        row.update({
            "component_name": cname,
            "component_signal": c.get("signal", "") if isinstance(c, dict) else "",
            "component_weight": weights.get(cname, ""),
            "metric_value": snap.get("value", ""),
            "metric_unit": snap.get("unit", ""),
        })
        rows.append(row)
    return rows


def export_signals(
    field: str,
    out_path: Path,
    only: str = "",
    *,
    as_of_override: str = "",
    data_cut_off: str = "",
    strict_source_cutoff: bool = False,
) -> int:
    field = normalize_field_name(field, "반도체")
    companies = [company_name(only)] if only else [company_name(x) for x in KNOWN_COMPANY_DIRS]
    rows: list[dict[str, Any]] = []
    for company in companies:
        for agent in AGENTS:
            rows.extend(rows_for_agent(field, company, agent, as_of_override=as_of_override, data_cut_off=data_cut_off))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=SIGNAL_EXPORT_COLUMNS)
        w.writeheader()
        w.writerows([{c: r.get(c, "") for c in SIGNAL_EXPORT_COLUMNS} for r in rows])
    bad = [r for r in rows if str(r.get("data_cut_off_status", "")).startswith("SOURCE_")]
    print(f"[signal-export] rows={len(rows)} path={out_path}")
    if as_of_override or data_cut_off:
        print(f"[signal-export] as_of_override={as_of_override or '-'} date_cut_off={data_cut_off or as_of_override or '-'}")
    if bad:
        print(f"[signal-export][WARN] source_cutoff_mismatch_rows={len(bad)}. Agent JSON may have been created after requested data_cut_off.")
        sample = bad[0]
        print("[signal-export][WARN] sample=" + str({k: sample.get(k, "") for k in ["company", "agent", "as_of", "data_cut_off", "source_as_of", "source_data_cut_off", "data_cut_off_status", "source_json_path"]}))
        if strict_source_cutoff:
            raise SystemExit(2)
    return len(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Export compact Agent JSON signals for DMA outcome-history/backtest use.")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--as-of-date", default="", help="Override exported as_of/signal_date label for historical backtest snapshots, e.g. 2025-12-31.")
    ap.add_argument("--date-cut-off", default="", help="Official cutoff: last source date visible to Agents.")
    ap.add_argument("--data-cut-off", default="", help="Legacy alias for --date-cut-off.")
    ap.add_argument("--strict-source-cutoff", action="store_true", help="Fail if source JSON as_of/data_cut_off is after requested --data-cut-off.")
    args = ap.parse_args(argv)
    field = normalize_field_name(args.field, "반도체")
    out = Path(args.out) if args.out else PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation" / "agent_signal_export.csv"
    export_signals(
        field,
        out,
        args.only.strip(),
        as_of_override=args.as_of_date.strip(),
        data_cut_off=norm_date_text(args.date_cut_off.strip() or args.data_cut_off.strip()),
        strict_source_cutoff=bool(args.strict_source_cutoff),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
