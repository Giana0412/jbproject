from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from common.data_paths import normalize_field_name
from common.jb_agent_outcome_targets import AGENTS, AFFILIATE_OUTCOME_TARGETS, AGENT_OUTCOME_TARGETS
from common.jb_dma_posterior_update import (
    PosteriorResult,
    row_likelihood,
    update_posterior_from_history,
    write_weight_report,
)
from common.jb_dma_history_schema import DMA_WEIGHT_COLUMNS
from common.jb_date_cutoff import norm_date_text

PORTFOLIO_MODELS = ["liquidity", "risk", "market", "valuation"]
AFFILIATES = list(AFFILIATE_OUTCOME_TARGETS.keys())
KNOWN_AGENT_TARGETS = {t for spec in AGENT_OUTCOME_TARGETS.values() for t in spec.get("targets", [])}
KNOWN_AFFILIATE_TARGETS = {t for ts in AFFILIATE_OUTCOME_TARGETS.values() for t in ts}


def read_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            with path.open("r", newline="", encoding=enc) as f:
                return list(csv.DictReader(f))
        except Exception:
            pass
    return []


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=DMA_WEIGHT_COLUMNS)
        writer.writeheader()
        writer.writerows([{c: r.get(c, "") for c in DMA_WEIGHT_COLUMNS} for r in rows])


def _valid_history_count(rows: list[dict]) -> int:
    return sum(1 for r in rows if row_likelihood(r) is not None)


def _escaped_unicode_folder(text: str) -> str:
    return "".join(f"#U{ord(ch):04x}" for ch in str(text))


def _evaluation_dir(field: str) -> Path:
    direct = PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation"
    escaped = PROJECT_ROOT / "data" / _escaped_unicode_folder(field) / "_sector_common" / "evaluation"
    if direct.exists() or not escaped.exists():
        return direct
    return escaped


def _norm_date_text(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    for fmt in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except Exception:
            pass
    return text[:10]


def _row_snapshot_date(row: dict[str, Any]) -> str:
    return _norm_date_text(row.get("as_of") or row.get("signal_date") or row.get("data_cut_off"))


def _row_cutoff_date(row: dict[str, Any]) -> str:
    return _norm_date_text(row.get("data_cut_off") or row.get("signal_date") or row.get("as_of"))


def _filter_history_rows(
    rows: list[dict[str, Any]],
    *,
    as_of_date: str = "",
    data_cut_off: str = "",
    history_mode: str = "snapshot",
    known_targets: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Keep only rows that belong to the requested backtest snapshot.

    history_mode=snapshot: exact as_of/data_cut_off match. This is the safest
    contest backtest mode and prevents 2026-06 rows from contaminating a
    2025-12-31 posterior.

    history_mode=up_to: use rows with signal/as_of <= as_of_date. This is useful
    later when multiple historical snapshots are intentionally accumulated.
    """
    target_asof = _norm_date_text(as_of_date)
    target_cut = _norm_date_text(data_cut_off)
    mode = str(history_mode or "snapshot").strip().lower()
    out: list[dict[str, Any]] = []
    for r in rows:
        if known_targets is not None and str(r.get("target_name") or "") not in known_targets:
            continue
        rr = dict(r)
        if not str(rr.get("data_cut_off") or "").strip():
            rr["data_cut_off"] = str(rr.get("signal_date") or rr.get("as_of") or "")
        row_asof = _row_snapshot_date(rr)
        row_cut = _row_cutoff_date(rr)
        if target_asof:
            if mode == "up_to":
                if row_asof and row_asof > target_asof:
                    continue
            elif row_asof != target_asof:
                continue
        if target_cut and mode == "snapshot":
            if row_cut != target_cut:
                continue
        out.append(rr)
    return out


def _company_ticker_map(*groups: list[dict[str, Any]]) -> dict[str, str]:
    m: dict[str, str] = {}
    for rows in groups:
        for r in rows:
            c = str(r.get("company") or "").strip()
            t = str(r.get("ticker") or "").strip()
            if c and t and c not in m:
                m[c] = t
    return m


def _company_list(*groups: list[dict[str, Any]]) -> list[str]:
    names = sorted({str(r.get("company") or "").strip() for rows in groups for r in rows if str(r.get("company") or "").strip()})
    return names


def _report_to_rows(
    report: PosteriorResult,
    *,
    scope: str,
    field: str,
    as_of: str,
    company: str = "",
    ticker: str = "",
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    model_order = list(report.priors.keys())
    for model in report.weights.keys():
        if model not in model_order:
            model_order.append(model)
    for model in report.pruned:
        if model not in model_order:
            model_order.append(model)
    for model in model_order:
        weight = report.weights.get(model, 0.0)
        model_history_rows = int(report.history_rows.get(model, 0) or 0)
        out.append({
            "as_of": _norm_date_text(as_of) or as_of,
            "scope": scope,
            "field": field,
            "company": company,
            "ticker": ticker,
            "agent": model if scope in {"agent", "portfolio_fit", "company_agent", "company_portfolio_fit"} else "",
            "affiliate": model if scope in {"affiliate", "company_affiliate"} else "",
            "model_name": model,
            "prior_weight": report.priors.get(model, ""),
            "predictive_likelihood": report.likelihoods.get(model, ""),
            "posterior_weight": weight,
            "history_rows": model_history_rows,
            "history_used": model_history_rows > 0,
            "pruned_by_occam_window": model in report.pruned,
        })
    return out


def update(
    field: str,
    alpha: float = 0.99,
    occam_ratio: float = 0.05,
    as_of_date: str = "",
    data_cut_off: str = "",
    history_mode: str = "snapshot",
    include_company_scopes: bool = True,
) -> dict:
    field = normalize_field_name(field, "반도체")
    base = _evaluation_dir(field)
    agent_hist_path = base / "agent_outcome_history.csv"
    aff_hist_path = base / "affiliate_outcome_history.csv"
    agent_hist_all = read_rows(agent_hist_path)
    aff_hist_all = read_rows(aff_hist_path)

    if not agent_hist_all and not agent_hist_path.exists():
        agent_hist_all = read_rows(base / "agent_outcome_history_template.csv")
    if not aff_hist_all and not aff_hist_path.exists():
        aff_hist_all = read_rows(base / "affiliate_outcome_history_template.csv")

    # Safety: when as_of_date is supplied, use only that snapshot by default.
    # This fixes the mixed 2026-06-13 + 2025-12-31 history issue.
    agent_hist = _filter_history_rows(
        agent_hist_all,
        as_of_date=as_of_date,
        data_cut_off=data_cut_off or as_of_date,
        history_mode=history_mode,
        known_targets=KNOWN_AGENT_TARGETS,
    )
    aff_hist = _filter_history_rows(
        aff_hist_all,
        as_of_date=as_of_date,
        data_cut_off=data_cut_off or as_of_date,
        history_mode=history_mode,
        known_targets=KNOWN_AFFILIATE_TARGETS,
    )

    reports: dict[str, PosteriorResult] = {}
    reports["agent"] = update_posterior_from_history(
        AGENTS,
        agent_hist,
        scope="agent",
        alpha=alpha,
        occam_ratio=occam_ratio,
    )
    reports["portfolio_fit"] = update_posterior_from_history(
        PORTFOLIO_MODELS,
        agent_hist,
        scope="agent",
        alpha=alpha,
        occam_ratio=occam_ratio,
    )
    reports["affiliate"] = update_posterior_from_history(
        AFFILIATES,
        aff_hist,
        scope="affiliate",
        alpha=alpha,
        occam_ratio=occam_ratio,
    )

    csv_rows: list[dict[str, Any]] = []
    report_asof = _norm_date_text(as_of_date) or _norm_date_text(data_cut_off) or ""
    for key, report in reports.items():
        csv_rows.extend(_report_to_rows(report, scope=key, field=field, as_of=report_asof))

    company_tickers = _company_ticker_map(agent_hist, aff_hist, agent_hist_all, aff_hist_all)
    company_reports: dict[str, Any] = {}
    if include_company_scopes:
        companies = _company_list(agent_hist, aff_hist)
        for company in companies:
            ticker = company_tickers.get(company, "")
            c_agent = [r for r in agent_hist if str(r.get("company") or "").strip() == company]
            c_aff = [r for r in aff_hist if str(r.get("company") or "").strip() == company]
            c_reports = {
                "company_agent": update_posterior_from_history(AGENTS, c_agent, scope="agent", alpha=alpha, occam_ratio=occam_ratio),
                "company_portfolio_fit": update_posterior_from_history(PORTFOLIO_MODELS, c_agent, scope="agent", alpha=alpha, occam_ratio=occam_ratio),
                "company_affiliate": update_posterior_from_history(AFFILIATES, c_aff, scope="affiliate", alpha=alpha, occam_ratio=occam_ratio),
            }
            company_reports[company] = {k: v.to_dict() for k, v in c_reports.items()}
            for scope, report in c_reports.items():
                csv_rows.extend(_report_to_rows(report, scope=scope, field=field, as_of=report_asof, company=company, ticker=ticker))

    json_report: dict[str, Any] = {k: v.to_dict() for k, v in reports.items()}
    json_report["company_reports"] = company_reports
    json_report["input_status"] = {
        "agent_outcome_history_path": str(agent_hist_path),
        "affiliate_outcome_history_path": str(aff_hist_path),
        "agent_history_rows_total_all_snapshots": len(agent_hist_all),
        "agent_history_rows_used_after_filter": len(agent_hist),
        "agent_history_rows_with_target_value_after_filter": _valid_history_count(agent_hist),
        "affiliate_history_rows_total_all_snapshots": len(aff_hist_all),
        "affiliate_history_rows_used_after_filter": len(aff_hist),
        "affiliate_history_rows_with_target_value_after_filter": _valid_history_count(aff_hist),
        "as_of_date": as_of_date,
        "data_cut_off": data_cut_off or as_of_date,
        "history_mode": history_mode,
        "include_company_scopes": include_company_scopes,
        "note": "Aggregate rows have blank company/ticker by design. company_agent/company_portfolio_fit/company_affiliate rows are 30-company rows with company/ticker filled.",
    }

    out_json = base / "dma_posterior_weights.json"
    write_weight_report(out_json, json_report, as_of=report_asof)
    out_csv = base / "dma_posterior_weights.csv"
    write_csv(out_csv, csv_rows)
    print(f"[dma-update] as_of_date={as_of_date or '-'} data_cut_off={data_cut_off or as_of_date or '-'} history_mode={history_mode}")
    print(f"[dma-update] agent_history_rows_total_all={len(agent_hist_all)} used={len(agent_hist)} valid_target_rows={_valid_history_count(agent_hist)}")
    print(f"[dma-update] affiliate_history_rows_total_all={len(aff_hist_all)} used={len(aff_hist)} valid_target_rows={_valid_history_count(aff_hist)}")
    print(f"[dma-update] output_rows={len(csv_rows)} company_scopes={'yes' if include_company_scopes else 'no'}")
    print(f"[dma-update] json={out_json}")
    print(f"[dma-update] csv={out_csv}")
    return json_report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--alpha", type=float, default=0.99)
    parser.add_argument("--occam-ratio", type=float, default=0.05)
    parser.add_argument("--as-of-date", default="")
    parser.add_argument("--date-cut-off", default="", help="Official cutoff; legacy CSV column remains data_cut_off.")
    parser.add_argument("--data-cut-off", default="", help="Legacy alias for --date-cut-off.")
    parser.add_argument("--history-mode", choices=["snapshot", "up_to"], default="snapshot")
    parser.add_argument("--no-company-scopes", action="store_true", help="Only write aggregate agent/portfolio/affiliate rows.")
    args = parser.parse_args(argv)
    update(
        args.field,
        args.alpha,
        args.occam_ratio,
        args.as_of_date,
        norm_date_text(args.date_cut_off or args.data_cut_off),
        args.history_mode,
        include_company_scopes=not bool(args.no_company_scopes),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
