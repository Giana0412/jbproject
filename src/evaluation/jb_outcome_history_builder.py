from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from common.data_paths import KNOWN_COMPANY_DIRS, company_name, normalize_field_name
from common.jb_agent_outcome_targets import (
    AFFILIATE_OUTCOME_TARGETS,
    AGENT_OUTCOME_TARGETS,
    TARGET_SPECS,
    target_direction_for_name,
    target_unit_for_name,
)
from common.jb_dma_history_schema import (
    AGENT_OUTCOME_COLUMNS,
    AFFILIATE_OUTCOME_COLUMNS,
    create_evaluation_templates,
)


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


def _read_json(path: Path) -> Any:
    if not path.exists():
        return None
    for enc in ("utf-8", "utf-8-sig", "cp949"):
        try:
            return json.loads(path.read_text(encoding=enc))
        except Exception:
            continue
    return None


def _fallback_cutoff(row: dict[str, Any]) -> str:
    return str(row.get("data_cut_off") or row.get("signal_date") or row.get("as_of") or "").strip()


def _normalize_existing_rows(rows: list[dict[str, Any]], columns: list[str], *, drop_deprecated_targets: bool = False) -> list[dict[str, Any]]:
    allowed_targets = set(TARGET_SPECS.keys())
    out: list[dict[str, Any]] = []
    for r in rows:
        rr = {c: r.get(c, "") for c in columns}
        if not str(rr.get("data_cut_off") or "").strip():
            rr["data_cut_off"] = _fallback_cutoff(rr)
        if not str(rr.get("signal_date") or "").strip():
            rr["signal_date"] = str(rr.get("as_of") or rr.get("data_cut_off") or "")
        if not str(rr.get("target_unit") or "").strip():
            rr["target_unit"] = target_unit_for_name(str(rr.get("target_name") or ""))
        if not str(rr.get("target_direction") or "").strip():
            rr["target_direction"] = target_direction_for_name(str(rr.get("target_name") or ""))
        if drop_deprecated_targets and str(rr.get("target_name") or "") not in allowed_targets:
            continue
        out.append(rr)
    return out


def _merge_preserving_existing(path: Path, columns: list[str], skeleton_rows: list[dict[str, Any]], key_cols: tuple[str, ...], *, drop_deprecated_targets: bool = False) -> tuple[int, int, int]:
    """Create/extend realized history CSV without overwriting target_value.

    The key includes data_cut_off so different historical snapshots do not collapse
    into each other. Existing blank data_cut_off is backfilled from signal_date/as_of.

    Returns (preserved_count, appended_count, dropped_duplicate_count).
    """
    existing_raw = _read_csv(path)
    existing = _normalize_existing_rows(existing_raw, columns, drop_deprecated_targets=drop_deprecated_targets)
    if not existing:
        _write_csv(path, columns, skeleton_rows)
        return (0, len(skeleton_rows), 0)

    seen: set[tuple[str, ...]] = set()
    preserved: list[dict[str, Any]] = []
    dropped = 0
    for row in existing:
        key = tuple(str(row.get(k, "")) for k in key_cols)
        if key in seen:
            dropped += 1
            # Keep first row. This preserves any manually filled target_value in the retained row.
            continue
        seen.add(key)
        preserved.append(row)

    appended: list[dict[str, Any]] = []
    for row in skeleton_rows:
        rr = {c: row.get(c, "") for c in columns}
        if not str(rr.get("data_cut_off") or "").strip():
            rr["data_cut_off"] = _fallback_cutoff(rr)
        key = tuple(str(rr.get(k, "")) for k in key_cols)
        if key not in seen:
            appended.append(rr)
            seen.add(key)
    if appended or dropped or existing != existing_raw:
        _write_csv(path, columns, preserved + appended)
    return (len(preserved), len(appended), dropped)


def target_direction_for(target_name: str) -> str:
    return target_direction_for_name(target_name)


def target_unit_for(target_name: str) -> str:
    return target_unit_for_name(target_name)


def _normal_signal_export_rows(base: Path) -> list[dict[str, str]]:
    rows = _read_csv(base / "agent_signal_export.csv")
    return [r for r in rows if str(r.get("company", "")).strip() and str(r.get("agent", "")).strip()]


def build_agent_outcome_skeleton(signal_rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Expand exported Agent signals into fillable outcome-history rows."""
    out: list[dict[str, Any]] = []
    for row in signal_rows:
        agent = str(row.get("agent", "")).strip()
        targets = AGENT_OUTCOME_TARGETS.get(agent, {}).get("targets", [])
        if not targets:
            continue
        data_cut_off = str(row.get("data_cut_off") or row.get("as_of") or "").strip()
        signal_date = str(row.get("as_of") or data_cut_off or "").strip()
        for target in targets:
            out.append({
                "as_of": row.get("as_of", ""),
                "field": row.get("field", ""),
                "company": row.get("company", ""),
                "ticker": row.get("ticker", ""),
                "agent": agent,
                "component_name": row.get("component_name", ""),
                "data_cut_off": data_cut_off,
                "signal_date": signal_date,
                "outcome_date": "",
                "domain_signal": row.get("domain_signal", ""),
                "component_signal": row.get("component_signal", ""),
                "target_name": target,
                "target_value": "",
                "target_unit": target_unit_for(target),
                "target_direction": target_direction_for(target),
                "target_status": "PENDING_REALIZED_OUTCOME",
                "outcome_source": "",
                "outcome_formula": "",
                "actual_committee_decision": "",
                "actual_affiliate_assignment": "",
                "notes": "target_value는 예측 이후 실제 사후성과가 확인된 뒤 입력",
            })
    return out


def _bridge_path(field: str, company: str) -> Path:
    display = company_name(company)
    return PROJECT_ROOT / "data" / field / display / "jb_business" / f"{display}_jb_business_bridge.json"


def build_affiliate_outcome_skeleton(field: str, companies: list[str], *, as_of_override: str = "", data_cut_off_override: str = "") -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for company in companies:
        display = company_name(company)
        obj = _read_json(_bridge_path(field, display))
        if not isinstance(obj, dict):
            continue
        comp = obj.get("company") if isinstance(obj.get("company"), dict) else {}
        as_of = str(as_of_override or obj.get("as_of") or "")
        data_cut_off = str(data_cut_off_override or obj.get("data_cut_off") or as_of or "")
        ticker = comp.get("ticker", "")
        affiliate_fit = obj.get("affiliate_fit") if isinstance(obj.get("affiliate_fit"), dict) else {}
        for affiliate, aff_obj in affiliate_fit.items():
            if not isinstance(aff_obj, dict):
                continue
            affiliate_signal = aff_obj.get("domain_signal", "")
            component_models = aff_obj.get("dma_component_models") if isinstance(aff_obj.get("dma_component_models"), dict) else {}
            if not component_models:
                component_models = {"jb_business": affiliate_signal}
            for agent_model, agent_signal in component_models.items():
                for target in AFFILIATE_OUTCOME_TARGETS.get(str(affiliate), []):
                    out.append({
                        "as_of": as_of,
                        "field": field,
                        "company": display,
                        "ticker": ticker,
                        "affiliate": affiliate,
                        "agent_model": agent_model,
                        "data_cut_off": data_cut_off,
                        "signal_date": as_of,
                        "outcome_date": "",
                        "agent_signal": agent_signal,
                        "affiliate_signal": affiliate_signal,
                        "target_name": target,
                        "target_value": "",
                        "target_unit": target_unit_for(target),
                        "target_direction": target_direction_for(target),
                        "target_status": "PENDING_REALIZED_OUTCOME",
                        "outcome_source": "",
                        "outcome_formula": "",
                        "actual_committee_decision": "",
                        "actual_affiliate_assignment": "",
                        "notes": "target_value는 실제 계열사 배정·승인결과·사후 리스크 확인 뒤 입력",
                    })
    return out


def init_templates(field: str, *, reset_history: bool = False, drop_deprecated_targets: bool = False) -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    base = PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation"
    paths = create_evaluation_templates(base, preserve_signal_export=True, preserve_realized_history=not reset_history)

    signal_rows = _normal_signal_export_rows(base)
    agent_rows = build_agent_outcome_skeleton(signal_rows)
    _write_csv(base / "agent_outcome_history_template.csv", AGENT_OUTCOME_COLUMNS, agent_rows)
    agent_key = ("as_of", "data_cut_off", "company", "ticker", "agent", "component_name", "target_name")
    if reset_history:
        _write_csv(base / "agent_outcome_history.csv", AGENT_OUTCOME_COLUMNS, agent_rows)
        agent_preserved, agent_appended, agent_dropped = (0, len(agent_rows), 0)
    else:
        agent_preserved, agent_appended, agent_dropped = _merge_preserving_existing(
            base / "agent_outcome_history.csv",
            AGENT_OUTCOME_COLUMNS,
            agent_rows,
            agent_key,
            drop_deprecated_targets=drop_deprecated_targets,
        )

    companies = sorted({r.get("company", "") for r in signal_rows if str(r.get("company", "")).strip()})
    if not companies:
        companies = [company_name(x) for x in KNOWN_COMPANY_DIRS]
    signal_asofs = sorted({r.get("as_of", "") for r in signal_rows if str(r.get("as_of", "")).strip()})
    signal_cutoffs = sorted({r.get("data_cut_off", "") for r in signal_rows if str(r.get("data_cut_off", "")).strip()})
    affiliate_rows = build_affiliate_outcome_skeleton(
        field,
        companies,
        as_of_override=signal_asofs[-1] if len(signal_asofs) == 1 else "",
        data_cut_off_override=signal_cutoffs[-1] if len(signal_cutoffs) == 1 else "",
    )
    _write_csv(base / "affiliate_outcome_history_template.csv", AFFILIATE_OUTCOME_COLUMNS, affiliate_rows)
    affiliate_key = ("as_of", "data_cut_off", "company", "ticker", "affiliate", "agent_model", "target_name")
    if reset_history:
        _write_csv(base / "affiliate_outcome_history.csv", AFFILIATE_OUTCOME_COLUMNS, affiliate_rows)
        affiliate_preserved, affiliate_appended, affiliate_dropped = (0, len(affiliate_rows), 0)
    else:
        affiliate_preserved, affiliate_appended, affiliate_dropped = _merge_preserving_existing(
            base / "affiliate_outcome_history.csv",
            AFFILIATE_OUTCOME_COLUMNS,
            affiliate_rows,
            affiliate_key,
            drop_deprecated_targets=drop_deprecated_targets,
        )

    paths.update({
        "signal_rows": len(signal_rows),
        "signal_as_of_values": ",".join(signal_asofs),
        "signal_data_cut_off_values": ",".join(signal_cutoffs),
        "agent_template_rows": len(agent_rows),
        "agent_history_preserved_rows": agent_preserved,
        "agent_history_appended_rows": agent_appended,
        "agent_history_dropped_duplicate_rows": agent_dropped,
        "affiliate_template_rows": len(affiliate_rows),
        "affiliate_history_preserved_rows": affiliate_preserved,
        "affiliate_history_appended_rows": affiliate_appended,
        "affiliate_history_dropped_duplicate_rows": affiliate_dropped,
    })
    return paths


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Create DMA realized-outcome skeletons from agent_signal_export.csv without overwriting filled target_value rows.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--reset-history", action="store_true", help="Overwrite agent_outcome_history.csv and affiliate_outcome_history.csv with blank skeleton rows. Use only when you intentionally want to discard filled target_value values.")
    parser.add_argument("--drop-deprecated-targets", action="store_true", help="Remove targets not defined in current TARGET_SPECS while preserving current valid/manual rows.")
    args = parser.parse_args(argv)
    paths = init_templates(args.field, reset_history=bool(args.reset_history), drop_deprecated_targets=bool(args.drop_deprecated_targets))
    for key, value in paths.items():
        print(f"[template] {key}: {value}")
    if not paths.get("signal_rows"):
        print("[template][WARN] agent_signal_export.csv has no signal rows. Run export_jb_agent_signals_30.py after Agent generation.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
