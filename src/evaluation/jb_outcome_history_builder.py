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
from common.jb_agent_outcome_targets import AGENT_OUTCOME_TARGETS, AFFILIATE_OUTCOME_TARGETS
from common.jb_dma_history_schema import (
    AGENT_OUTCOME_COLUMNS,
    AFFILIATE_OUTCOME_COLUMNS,
    SIGNAL_EXPORT_COLUMNS,
    create_evaluation_templates,
    write_csv_template,
)

NEGATIVE_TARGET_KEYWORDS = (
    "deterioration", "credit_event", "net_debt", "drawdown", "slippage",
    "dry_up", "exit_pressure", "reversal", "spread_change", "stress_event",
    "hard_gate", "restatement", "trading_halt", "shortfall", "contingent",
    "condition_count", "collection_risk", "receivable_deterioration",
    "cancellation", "post_decision_risk", "group_exposure", "overhang",
    "residual_value_shortfall", "collateral_shortfall",
)
POSITIVE_TARGET_KEYWORDS = (
    "interest_coverage", "revenue_persistence", "facility_approval",
    "repossession_quality", "lease_capacity", "commercialization_event",
    "customer_contract_event", "citation_growth", "revenue_conversion",
    "deal_success", "valuation_range_hit", "actual_affiliate_assignment",
    "actual_committee_decision", "next_20d_excess_return", "next_60d_excess_return",
    "next_120d_excess_return", "sector_relative_return", "sector_return",
    "fx_sensitive_return", "customer_shock_return",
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


def _merge_preserving_existing(path: Path, columns: list[str], skeleton_rows: list[dict[str, Any]], key_cols: tuple[str, ...]) -> tuple[int, int]:
    """Create or extend a realized history CSV without overwriting target values.

    Returns (existing_or_preserved_count, appended_count).
    """
    existing = _read_csv(path)
    if not existing:
        _write_csv(path, columns, skeleton_rows)
        return (0, len(skeleton_rows))
    seen = {tuple(str(r.get(k, "")) for k in key_cols) for r in existing}
    appended = []
    for row in skeleton_rows:
        key = tuple(str(row.get(k, "")) for k in key_cols)
        if key not in seen:
            appended.append(row)
            seen.add(key)
    if appended:
        _write_csv(path, columns, existing + appended)
    return (len(existing), len(appended))


def _read_json(path: Path) -> Any:
    if not path.exists():
        return None
    for enc in ("utf-8", "utf-8-sig", "cp949"):
        try:
            return json.loads(path.read_text(encoding=enc))
        except Exception:
            continue
    return None


def target_direction_for(target_name: str) -> str:
    low = str(target_name or "").lower()
    if any(k in low for k in NEGATIVE_TARGET_KEYWORDS):
        return "-1"
    if any(k in low for k in POSITIVE_TARGET_KEYWORDS):
        return "1"
    return "1"


def target_unit_for(target_name: str) -> str:
    low = str(target_name or "").lower()
    if "return" in low or "drawdown" in low or "slippage" in low or "spread_change" in low:
        return "%"
    if "flag" in low or "assignment" in low or "decision" in low or "success" in low or "hit" in low or "quality" in low:
        return "0/1"
    if "count" in low or "condition_count" in low or "event" in low:
        return "건"
    if "coverage" in low or "net_debt_ebitda" in low:
        return "배"
    if "capacity" in low:
        return "% 또는 KRW"
    return "표준화수치"


def _normal_signal_export_rows(base: Path) -> list[dict[str, str]]:
    rows = _read_csv(base / "agent_signal_export.csv")
    return [r for r in rows if str(r.get("company", "")).strip() and str(r.get("agent", "")).strip()]


def build_agent_outcome_skeleton(signal_rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Expand exported Agent signals into fillable outcome-history rows.

    target_value and outcome_date are intentionally blank.  They must be filled
    only after realized outcomes exist.  Everything else is copied from the
    Agent signal export so the user does not have to manually type 30x11 context.
    """
    out: list[dict[str, Any]] = []
    for row in signal_rows:
        agent = str(row.get("agent", "")).strip()
        targets = AGENT_OUTCOME_TARGETS.get(agent, {}).get("targets", [])
        if not targets:
            continue
        for target in targets:
            out.append({
                "as_of": row.get("as_of", ""),
                "field": row.get("field", ""),
                "company": row.get("company", ""),
                "ticker": row.get("ticker", ""),
                "agent": agent,
                "component_name": row.get("component_name", ""),
                "signal_date": row.get("as_of", ""),
                "outcome_date": "",
                "domain_signal": row.get("domain_signal", ""),
                "component_signal": row.get("component_signal", ""),
                "target_name": target,
                "target_value": "",
                "target_unit": target_unit_for(target),
                "target_direction": target_direction_for(target),
                "actual_committee_decision": "",
                "actual_affiliate_assignment": "",
                "notes": "target_value는 예측 이후 실제 사후성과가 확인된 뒤 입력",
            })
    return out


def _bridge_path(field: str, company: str) -> Path:
    display = company_name(company)
    return PROJECT_ROOT / "data" / field / display / "jb_business" / f"{display}_jb_business_bridge.json"


def build_affiliate_outcome_skeleton(field: str, companies: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for company in companies:
        display = company_name(company)
        obj = _read_json(_bridge_path(field, display))
        if not isinstance(obj, dict):
            continue
        comp = obj.get("company") if isinstance(obj.get("company"), dict) else {}
        as_of = obj.get("as_of", "")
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
                        "signal_date": as_of,
                        "outcome_date": "",
                        "agent_signal": agent_signal,
                        "affiliate_signal": affiliate_signal,
                        "target_name": target,
                        "target_value": "",
                        "target_unit": target_unit_for(target),
                        "target_direction": target_direction_for(target),
                        "actual_committee_decision": "",
                        "notes": "target_value는 실제 계열사 배정·승인결과·사후 리스크 확인 뒤 입력",
                    })
    return out


def init_templates(field: str, *, reset_history: bool = False) -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    base = PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation"
    paths = create_evaluation_templates(base, preserve_signal_export=True, preserve_realized_history=not reset_history)

    signal_rows = _normal_signal_export_rows(base)
    agent_rows = build_agent_outcome_skeleton(signal_rows)
    # Always refresh template; it is generated from current Agent signals.
    _write_csv(base / "agent_outcome_history_template.csv", AGENT_OUTCOME_COLUMNS, agent_rows)
    if reset_history:
        _write_csv(base / "agent_outcome_history.csv", AGENT_OUTCOME_COLUMNS, agent_rows)
        agent_preserved, agent_appended = (0, len(agent_rows))
    else:
        agent_preserved, agent_appended = _merge_preserving_existing(
            base / "agent_outcome_history.csv",
            AGENT_OUTCOME_COLUMNS,
            agent_rows,
            ("as_of", "company", "ticker", "agent", "component_name", "target_name"),
        )

    companies = sorted({r.get("company", "") for r in signal_rows if str(r.get("company", "")).strip()})
    if not companies:
        companies = [company_name(x) for x in KNOWN_COMPANY_DIRS]
    affiliate_rows = build_affiliate_outcome_skeleton(field, companies)
    _write_csv(base / "affiliate_outcome_history_template.csv", AFFILIATE_OUTCOME_COLUMNS, affiliate_rows)
    if reset_history:
        _write_csv(base / "affiliate_outcome_history.csv", AFFILIATE_OUTCOME_COLUMNS, affiliate_rows)
        affiliate_preserved, affiliate_appended = (0, len(affiliate_rows))
    else:
        affiliate_preserved, affiliate_appended = _merge_preserving_existing(
            base / "affiliate_outcome_history.csv",
            AFFILIATE_OUTCOME_COLUMNS,
            affiliate_rows,
            ("as_of", "company", "ticker", "affiliate", "agent_model", "target_name"),
        )

    paths.update({
        "signal_rows": len(signal_rows),
        "agent_template_rows": len(agent_rows),
        "agent_history_preserved_rows": agent_preserved,
        "agent_history_appended_rows": agent_appended,
        "affiliate_template_rows": len(affiliate_rows),
        "affiliate_history_preserved_rows": affiliate_preserved,
        "affiliate_history_appended_rows": affiliate_appended,
    })
    return paths


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Create DMA realized-outcome skeletons from agent_signal_export.csv without overwriting filled target_value rows.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--reset-history", action="store_true", help="Overwrite agent_outcome_history.csv and affiliate_outcome_history.csv with blank skeleton rows. Use only when you intentionally want to discard filled target_value values.")
    args = parser.parse_args(argv)
    paths = init_templates(args.field, reset_history=bool(args.reset_history))
    for key, value in paths.items():
        print(f"[template] {key}: {value}")
    if not paths.get("signal_rows"):
        print("[template][WARN] agent_signal_export.csv has no signal rows. Run export_jb_agent_signals_30.py after Agent generation.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
