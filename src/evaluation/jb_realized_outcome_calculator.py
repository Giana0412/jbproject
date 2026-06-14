from __future__ import annotations

"""Fill realized target_value columns for JB DMA outcome history.

The calculator deliberately fills only targets that can be computed from already
stored post-signal data.  Manual/committee targets remain blank until the user
enters actual review results.

Key rule:
    domain_signal/component_signal = Agent prediction at signal_date/data_cut_off
    target_value = realized outcome after signal_date
"""

import argparse
import csv
import math
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from common.data_paths import company_name, normalize_field_name
from common.jb_dma_history_schema import AGENT_OUTCOME_COLUMNS, AFFILIATE_OUTCOME_COLUMNS
from common.jb_date_cutoff import norm_date_text

PRICE_TARGETS = {
    "next_20d_excess_return": 20,
    "next_60d_excess_return": 60,
    "sector_return_next": 60,
    "fx_sensitive_return_next": 60,
}
DRAWDOWN_TARGETS = {
    "max_drawdown_60d": 60,
}
LIQUIDITY_TARGETS = {"next_20d_slippage_proxy", "volume_dry_up_flag"}
FINANCE_TARGETS = {"cash_flow_deterioration_flag", "interest_coverage_next", "net_debt_ebitda_next"}
CUSTOMER_TARGETS = {"revenue_persistence_next", "receivable_deterioration_flag"}
RISK_TARGETS = {"future_hard_gate_flag", "restatement_next_flag"}
CREDIT_PROXY_TARGETS = {"debt_ratio_deterioration_flag", "collateral_proxy_shortfall_flag"}
FACILITY_PROXY_TARGETS = {"capex_execution_next", "residual_value_shortfall_proxy"}
TECH_PROXY_TARGETS = {"commercialization_event_next", "citation_growth_next"}
JB_BUSINESS_PROXY_TARGETS = {"simulated_committee_decision", "condition_count_proxy"}
MANUAL_TARGETS = {
    "actual_committee_decision",
    "condition_count",
    "credit_enhancement_required_flag",
    "collateral_shortfall_flag",
    "facility_approval_flag",
    "residual_value_shortfall_flag",
    "actual_affiliate_assignment",
    "post_decision_risk_event",
    "deal_success_flag",
    "group_exposure_flag",
    "credit_spread_change_next",
    "macro_stress_event_flag",
}


def _parse_date(value: Any) -> date | None:
    text = str(value or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except Exception:
            pass
    digits = re.sub(r"\D", "", text)
    if len(digits) >= 8 and digits[:4].isdigit():
        try:
            return datetime.strptime(digits[:8], "%Y%m%d").date()
        except Exception:
            pass
    if len(text) == 7:
        try:
            return datetime.strptime(text + "-01", "%Y-%m-%d").date()
        except Exception:
            pass
    if len(text) == 4 and text.isdigit():
        return date(int(text), 12, 31)
    return None


def _f(value: Any) -> float | None:
    try:
        text = str(value or "").strip().replace(",", "")
        if not text:
            return None
        v = float(text)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    except Exception:
        return None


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




def _escaped_unicode_folder(text: str) -> str:
    return "".join(f"#U{ord(ch):04x}" for ch in str(text))


def _evaluation_dir(field: str) -> Path:
    direct = PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation"
    escaped = PROJECT_ROOT / "data" / _escaped_unicode_folder(field) / "_sector_common" / "evaluation"
    if direct.exists() or not escaped.exists():
        return direct
    return escaped


def _norm_date_text(value: Any) -> str:
    d = _parse_date(value)
    return d.isoformat() if d else str(value or "").strip()


def _row_matches_snapshot(row: dict[str, Any], *, as_of_date: str = "", data_cut_off: str = "") -> bool:
    if as_of_date:
        target_asof = _norm_date_text(as_of_date)
        row_asof = _norm_date_text(row.get("as_of") or row.get("signal_date"))
        if row_asof != target_asof:
            return False
    if data_cut_off:
        target_cut = _norm_date_text(data_cut_off)
        row_cut = _norm_date_text(row.get("data_cut_off") or row.get("signal_date") or row.get("as_of"))
        if row_cut != target_cut:
            return False
    return True


def _company_root(field: str, company: str) -> Path:
    return PROJECT_ROOT / "data" / field / company_name(company)


def _first_existing(paths: Iterable[Path]) -> Path | None:
    for p in paths:
        if p.exists():
            return p
    return None


@dataclass
class Outcome:
    value: float | int | str | None
    outcome_date: str = ""
    status: str = "REALIZED"
    source: str = ""
    formula: str = ""
    note: str = ""


def _price_path(field: str, company: str) -> Path | None:
    root = _company_root(field, company)
    display = company_name(company)
    return _first_existing([
        root / "market" / "intake" / "market_price_timeseries.csv",
        root / "valuation" / "intake" / "price_history.csv",
        root / "valuation" / "intake" / "valuation_price_history.csv",
        root / "finance" / f"{display}_주식.csv",
        root / "liquidity" / "intake" / "liquidity_daily_ohlcv.csv",
    ])


def _load_price_rows(field: str, company: str) -> tuple[list[dict[str, Any]], Path | None]:
    path = _price_path(field, company)
    if not path:
        return [], None
    rows = []
    for r in _read_csv(path):
        d = _parse_date(r.get("date") or r.get("일자") or r.get("Date"))
        close = _f(r.get("adj_close"))
        if close is None:
            close = _f(r.get("close"))
        if d is None or close is None or close <= 0:
            continue
        benchmark = _f(r.get("benchmark_adj_close"))
        trading_value = _f(r.get("trading_value"))
        if trading_value is None:
            vol = _f(r.get("volume"))
            if vol is not None:
                trading_value = vol * close
        hlc_spread = _f(r.get("hlc_spread_proxy"))
        if hlc_spread is None:
            high = _f(r.get("high"))
            low = _f(r.get("low"))
            if high is not None and low is not None and close:
                hlc_spread = (high - low) / close
        daily_return = _f(r.get("daily_return"))
        if daily_return is None:
            daily_return = _f(r.get("return_1d"))
        rows.append({
            "date": d,
            "close": close,
            "benchmark": benchmark,
            "trading_value": trading_value,
            "hlc_spread": hlc_spread,
            "daily_return": daily_return,
        })
    rows.sort(key=lambda x: x["date"])
    return rows, path


def _idx_at_or_before(rows: list[dict[str, Any]], d: date) -> int | None:
    idx = None
    for i, r in enumerate(rows):
        if r["date"] <= d:
            idx = i
        else:
            break
    return idx


def _window(rows: list[dict[str, Any]], start_idx: int, horizon: int) -> list[dict[str, Any]] | None:
    end_idx = start_idx + horizon
    if end_idx >= len(rows):
        return None
    return rows[start_idx + 1 : end_idx + 1]


def _return_pct(start: float, end: float) -> float | None:
    if start is None or end is None or start <= 0:
        return None
    return (end / start - 1.0) * 100.0


def _compute_price_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    rows, path = _load_price_rows(field, row.get("company", ""))
    if not rows or not path:
        return Outcome(None, status="NO_SOURCE", note="가격 시계열 CSV 없음")
    start_idx = _idx_at_or_before(rows, signal_date)
    if start_idx is None:
        return Outcome(None, status="NO_SOURCE", source=str(path), note="signal_date 이전 가격 행 없음")

    if target in PRICE_TARGETS:
        horizon = PRICE_TARGETS[target]
        w = _window(rows, start_idx, horizon)
        if w is None:
            return Outcome(None, status="INSUFFICIENT_FUTURE_WINDOW", source=str(path), note=f"{horizon}거래일 이후 가격이 아직 없음")
        start = rows[start_idx]
        end = w[-1]
        stock_ret = _return_pct(start["close"], end["close"])
        if stock_ret is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="수익률 계산용 종가 부족")
        bench_ret = None
        if start.get("benchmark") is not None and end.get("benchmark") is not None:
            bench_ret = _return_pct(start["benchmark"], end["benchmark"])
        value = stock_ret if bench_ret is None else stock_ret - bench_ret
        status = "REALIZED" if bench_ret is not None or target in {"sector_return_next", "fx_sensitive_return_next"} else "REALIZED_WITHOUT_BENCHMARK"
        formula = f"{horizon}거래일 주가수익률 - 벤치마크수익률(벤치마크 없으면 주가수익률)"
        return Outcome(round(value, 6), outcome_date=end["date"].isoformat(), status=status, source=str(path), formula=formula)

    if target in DRAWDOWN_TARGETS:
        horizon = DRAWDOWN_TARGETS[target]
        w = _window(rows, start_idx, horizon)
        if w is None:
            return Outcome(None, status="INSUFFICIENT_FUTURE_WINDOW", source=str(path), note=f"{horizon}거래일 이후 가격이 아직 없음")
        start_close = rows[start_idx]["close"]
        dd = min(_return_pct(start_close, r["close"]) for r in w if _return_pct(start_close, r["close"]) is not None)
        return Outcome(round(float(dd), 6), outcome_date=w[-1]["date"].isoformat(), status="REALIZED", source=str(path), formula=f"signal_date 이후 {horizon}거래일 중 min(close_t/close_signal-1)")

    return Outcome(None, status="MANUAL_REQUIRED", note=f"자동 계산 미지원 target={target}")


def _compute_liquidity_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    rows, path = _load_price_rows(field, row.get("company", ""))
    if not rows or not path:
        return Outcome(None, status="NO_SOURCE", note="유동성 계산용 가격/거래대금 CSV 없음")
    start_idx = _idx_at_or_before(rows, signal_date)
    if start_idx is None:
        return Outcome(None, status="NO_SOURCE", source=str(path), note="signal_date 이전 행 없음")
    future = _window(rows, start_idx, 20)
    if future is None:
        return Outcome(None, status="INSUFFICIENT_FUTURE_WINDOW", source=str(path), note="20거래일 이후 데이터가 아직 없음")

    if target == "next_20d_slippage_proxy":
        spreads = [r.get("hlc_spread") for r in future if r.get("hlc_spread") is not None]
        if spreads:
            value = sum(spreads) / len(spreads) * 100.0
            formula = "mean((high-low)/close, next 20 trading days) * 100"
        else:
            abs_returns = [abs(r.get("daily_return")) for r in future if r.get("daily_return") is not None]
            if not abs_returns:
                return Outcome(None, status="NO_SOURCE", source=str(path), note="슬리피지 proxy 계산용 spread/return 부족")
            value = sum(abs_returns) / len(abs_returns) * 100.0
            formula = "mean(abs(daily_return), next 20 trading days) * 100"
        return Outcome(round(value, 6), outcome_date=future[-1]["date"].isoformat(), status="REALIZED", source=str(path), formula=formula)

    if target == "volume_dry_up_flag":
        prior = rows[max(0, start_idx - 19) : start_idx + 1]
        prior_values = [r.get("trading_value") for r in prior if r.get("trading_value") is not None]
        future_values = [r.get("trading_value") for r in future if r.get("trading_value") is not None]
        if not prior_values or not future_values:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="거래대금 부족")
        prior_avg = sum(prior_values) / len(prior_values)
        future_avg = sum(future_values) / len(future_values)
        flag = 1 if prior_avg > 0 and future_avg < prior_avg * 0.5 else 0
        return Outcome(flag, outcome_date=future[-1]["date"].isoformat(), status="REALIZED", source=str(path), formula="1 if next20d_avg_trading_value < prior20d_avg_trading_value * 0.5 else 0")

    return Outcome(None, status="MANUAL_REQUIRED", note=f"자동 계산 미지원 liquidity target={target}")


def _compute_regime_reversal(row: dict[str, Any], field: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    rows, path = _load_price_rows(field, row.get("company", ""))
    if not rows or not path:
        return Outcome(None, status="NO_SOURCE", note="가격 시계열 CSV 없음")
    start_idx = _idx_at_or_before(rows, signal_date)
    if start_idx is None or start_idx < 20:
        return Outcome(None, status="NO_SOURCE", source=str(path), note="이전 20거래일 모멘텀 계산 불가")
    future = _window(rows, start_idx, 20)
    if future is None:
        return Outcome(None, status="INSUFFICIENT_FUTURE_WINDOW", source=str(path), note="20거래일 이후 데이터가 아직 없음")
    prev_ret = _return_pct(rows[start_idx - 20]["close"], rows[start_idx]["close"])
    next_ret = _return_pct(rows[start_idx]["close"], future[-1]["close"])
    if prev_ret is None or next_ret is None:
        return Outcome(None, status="NO_SOURCE", source=str(path), note="반전 계산용 종가 부족")
    flag = 1 if (prev_ret * next_ret < 0 and abs(next_ret) >= 5.0) else 0
    return Outcome(flag, outcome_date=future[-1]["date"].isoformat(), status="REALIZED", source=str(path), formula="1 if prior20d_return and next20d_return have opposite signs and abs(next20d_return)>=5% else 0")


def _finance_path(field: str, company: str) -> Path | None:
    root = _company_root(field, company)
    display = company_name(company)
    return _first_existing([root / "finance" / f"{display}_재무.csv"])


def _row_year(row: dict[str, Any]) -> int | None:
    y = _f(row.get("year") or row.get("fiscal_year"))
    return int(y) if y is not None else None


def _report_available_date(row: dict[str, Any]) -> date | None:
    """Approximate when a fiscal row becomes observable to the Agent/backtest.

    This prevents a same-year interim row that was already known at signal_date
    from being used as a future target_value.
    """
    y = _row_year(row)
    if y is None:
        return None
    code = str(row.get("report_code") or "").strip()
    period = str(row.get("period_type") or row.get("reports_found") or row.get("source_period_used") or "").lower()
    if code == "11013" or ("q1" in period and "annual" not in period and "half" not in period and "q3" not in period):
        return date(y, 5, 15)
    if code == "11012" or ("half" in period and "annual" not in period and "q3" not in period):
        return date(y, 8, 15)
    if code == "11014" or ("q3" in period and "annual" not in period):
        return date(y, 11, 15)
    # Annual rows for fiscal year y are generally available in the following year.
    return date(y + 1, 3, 31)


def _metric(row: dict[str, Any], names: list[str]) -> float | None:
    for name in names:
        v = _f(row.get(name))
        if v is not None:
            return v
    return None


def _current_next_finance_rows(path: Path, signal_date: date) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    rows = [r for r in _read_csv(path) if _row_year(r) is not None and _report_available_date(r) is not None]
    rows.sort(key=lambda r: (_report_available_date(r) or date(9999, 12, 31), _row_year(r) or 0))
    current = None
    next_row = None
    for r in rows:
        available = _report_available_date(r)
        if available is None:
            continue
        if available <= signal_date:
            current = r
        elif next_row is None:
            next_row = r
            break
    return current, next_row


def _compute_finance_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    path = _finance_path(field, row.get("company", ""))
    if not path:
        return Outcome(None, status="NO_SOURCE", note="재무 CSV 없음")
    current, next_row = _current_next_finance_rows(path, signal_date)
    if next_row is None:
        return Outcome(None, status="INSUFFICIENT_FUTURE_WINDOW", source=str(path), note="signal_date 이후 다음 공시/연도 행 없음")
    available = _report_available_date(next_row)
    outcome_date = available.isoformat() if available else ""

    if target == "interest_coverage_next":
        value = _metric(next_row, ["interest_coverage", "ebitda_interest_coverage"])
        if value is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="interest_coverage 컬럼 없음")
        return Outcome(round(value, 6), outcome_date=outcome_date, status="REALIZED", source=str(path), formula="next disclosure interest_coverage or ebitda_interest_coverage")

    if target == "net_debt_ebitda_next":
        value = _metric(next_row, ["net_debt_to_ebitda", "net_debt_ebitda", "debt_to_ebitda"])
        if value is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="net_debt_to_ebitda 컬럼 없음")
        return Outcome(round(value, 6), outcome_date=outcome_date, status="REALIZED", source=str(path), formula="next disclosure net_debt_to_ebitda")

    if target == "cash_flow_deterioration_flag":
        if current is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="비교용 현재 공시 행 없음")
        cur = _metric(current, ["ocf_coverage", "ocf", "fcf"])
        nxt = _metric(next_row, ["ocf_coverage", "ocf", "fcf"])
        if cur is None or nxt is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="현금흐름 비교 컬럼 부족")
        flag = 1 if nxt < cur else 0
        return Outcome(flag, outcome_date=outcome_date, status="REALIZED", source=str(path), formula="1 if next OCF/coverage proxy < current OCF/coverage proxy else 0")

    return Outcome(None, status="MANUAL_REQUIRED", source=str(path), note=f"자동 계산 미지원 finance target={target}")


def _customer_path(field: str, company: str) -> Path | None:
    root = _company_root(field, company)
    return _first_existing([
        root / "customer_contract" / "intake" / "customer_contract_yearly_metrics.csv",
        root / "customer_contract" / "intake" / "customer_contract_receivable_metrics.csv",
    ])


def _current_next_customer_rows(path: Path, signal_date: date) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    rows = [r for r in _read_csv(path) if _row_year(r) is not None and _report_available_date(r) is not None]
    rows.sort(key=lambda r: (_report_available_date(r) or date(9999, 12, 31), _row_year(r) or 0))
    current = None
    next_row = None
    for r in rows:
        available = _report_available_date(r)
        if available is None:
            continue
        if available <= signal_date:
            current = r
        elif next_row is None:
            next_row = r
            break
    return current, next_row


def _compute_customer_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    path = _customer_path(field, row.get("company", ""))
    if not path:
        return Outcome(None, status="NO_SOURCE", note="customer_contract yearly/receivable CSV 없음")
    current, next_row = _current_next_customer_rows(path, signal_date)
    if next_row is None:
        return Outcome(None, status="INSUFFICIENT_FUTURE_WINDOW", source=str(path), note="signal_date 이후 다음 고객/매출 공시 행 없음")
    available = _report_available_date(next_row)
    outcome_date = available.isoformat() if available else ""

    if target == "revenue_persistence_next":
        if current is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="비교용 현재 매출 행 없음")
        cur_rev = _metric(current, ["revenue", "sales"])
        nxt_rev = _metric(next_row, ["revenue", "sales"])
        if cur_rev is None or nxt_rev is None or cur_rev == 0:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="매출 유지율 계산용 revenue 부족")
        value = (nxt_rev / cur_rev - 1.0) * 100.0
        return Outcome(round(value, 6), outcome_date=outcome_date, status="REALIZED", source=str(path), formula="next revenue / current revenue - 1")

    if target == "receivable_deterioration_flag":
        if current is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="비교용 현재 매출채권 행 없음")
        cur_dso = _metric(current, ["dso_average_ar_days", "dso_ending_ar_days_proxy"])
        nxt_dso = _metric(next_row, ["dso_average_ar_days", "dso_ending_ar_days_proxy"])
        cur_allow = _metric(current, ["ar_allowance_ratio_to_reported_ar", "ar_allowance_ratio_to_estimated_gross_ar"])
        nxt_allow = _metric(next_row, ["ar_allowance_ratio_to_reported_ar", "ar_allowance_ratio_to_estimated_gross_ar"])
        deteriorated = False
        usable = False
        if cur_dso is not None and nxt_dso is not None:
            usable = True
            deteriorated = deteriorated or (nxt_dso > cur_dso * 1.1)
        if cur_allow is not None and nxt_allow is not None:
            usable = True
            deteriorated = deteriorated or (nxt_allow > cur_allow * 1.1 and nxt_allow - cur_allow > 0.005)
        if not usable:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="매출채권 악화 계산용 DSO/대손비율 부족")
        return Outcome(1 if deteriorated else 0, outcome_date=outcome_date, status="REALIZED", source=str(path), formula="1 if next DSO or allowance ratio materially deteriorates else 0")

    return Outcome(None, status="MANUAL_REQUIRED", source=str(path), note=f"자동 계산 미지원 customer target={target}")



# ---------------------------------------------------------------------------
# Proxy realized targets for Agent groups whose actual review outcomes are not
# externally observable.  These targets are still post-signal outcomes: they use
# only rows/events dated after signal_date.  They are explicitly marked as
# PROXY_REALIZED so they are not confused with actual committee decisions.
# ---------------------------------------------------------------------------

def _date_plus(d: date, days: int) -> date:
    return d + timedelta(days=int(days))


def _in_future_window(event_date: date | None, signal_date: date, horizon_days: int) -> bool:
    if event_date is None:
        return False
    return signal_date < event_date <= _date_plus(signal_date, horizon_days)


def _text_blob(row: dict[str, Any], keys: list[str] | None = None) -> str:
    keys = keys or list(row.keys())
    return " ".join(str(row.get(k, "")) for k in keys if row.get(k) is not None)


def _has_any(text: str, keywords: list[str]) -> bool:
    t = str(text or "").lower()
    return any(str(k).lower() in t for k in keywords)


def _read_event_rows(path: Path | None) -> list[dict[str, Any]]:
    return _read_csv(path) if path and path.exists() else []


def _event_date(row: dict[str, Any]) -> date | None:
    for key in ("date", "rcept_dt", "rcept_date", "report_date", "event_date", "disclosure_date", "collected_at", "created_at", "citation_date", "application_date", "open_date", "publication_date", "register_date", "registration_date"):
        d = _parse_date(row.get(key))
        if d is not None:
            return d
    return None


def _risk_events_path(field: str, company: str) -> Path | None:
    root = _company_root(field, company)
    return _first_existing([
        root / "risk" / "intake" / "risk_source_events.csv",
        root / "risk" / "risk_source_events.csv",
    ])


def _compute_risk_proxy_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    path = _risk_events_path(field, row.get("company", ""))
    events = _read_event_rows(path)
    if not path:
        return Outcome(None, status="NO_SOURCE", note="risk_source_events.csv 없음")

    hard_keywords = ["거래정지", "관리종목", "상장폐지", "의견거절", "한정의견", "감사의견", "계속기업", "영업정지", "횡령", "배임", "회생", "파산", "부도", "불성실공시", "제재", "sanction", "trading halt", "going concern"]
    restatement_keywords = ["기재정정", "정정", "restatement", "correction"]
    horizon = 180 if target == "future_hard_gate_flag" else 180
    matched: list[tuple[date, dict[str, Any]]] = []
    for ev in events:
        d = _event_date(ev)
        if not _in_future_window(d, signal_date, horizon):
            continue
        blob = _text_blob(ev, ["metric_key", "event_type", "title", "risk_level", "matched_keywords", "snippet", "report_name"])
        risk_level = str(ev.get("risk_level") or "").lower()
        if target == "future_hard_gate_flag":
            if risk_level in {"critical", "hard_gate", "reject", "elevated"} or _has_any(blob, hard_keywords):
                matched.append((d, ev))
        elif target == "restatement_next_flag":
            if _has_any(blob, restatement_keywords):
                matched.append((d, ev))
    if matched:
        matched.sort(key=lambda x: x[0])
        d, ev = matched[0]
        return Outcome(1, outcome_date=d.isoformat(), status="PROXY_REALIZED", source=str(path), formula=f"1 if future risk disclosure keyword appears within {horizon} days after signal_date", note="공시 이벤트 기반 risk proxy target 자동 산출")
    return Outcome(0, outcome_date=_date_plus(signal_date, horizon).isoformat(), status="PROXY_REALIZED_NO_EVENT", source=str(path), formula=f"0 if no matched future risk event within {horizon} days in risk_source_events.csv", note="공시 이벤트 부재 기반 risk proxy target 자동 산출")


def _compute_credit_proxy_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    path = _finance_path(field, row.get("company", ""))
    if not path:
        return Outcome(None, status="NO_SOURCE", note="재무 CSV 없음")
    current, next_row = _current_next_finance_rows(path, signal_date)
    if next_row is None:
        return Outcome(None, status="INSUFFICIENT_FUTURE_WINDOW", source=str(path), note="signal_date 이후 다음 공시/연도 행 없음")
    outcome_date = (_report_available_date(next_row) or signal_date).isoformat()

    if target == "debt_ratio_deterioration_flag":
        cur = _metric(current or {}, ["debt_ratio"]) if current is not None else None
        nxt = _metric(next_row, ["debt_ratio"])
        if nxt is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="debt_ratio 컬럼 없음")
        if cur is None:
            flag = 1 if nxt >= 200.0 else 0
            formula = "1 if next debt_ratio >= 200% when current comparator is unavailable else 0"
        else:
            flag = 1 if (nxt - cur >= 10.0 or (cur > 0 and nxt / cur >= 1.20)) else 0
            formula = "1 if next debt_ratio-current debt_ratio >=10%p or next/current >=1.20 else 0"
        return Outcome(flag, outcome_date=outcome_date, status="PROXY_REALIZED", source=str(path), formula=formula, note="재무비율 기반 credit proxy target 자동 산출")

    if target == "collateral_proxy_shortfall_flag":
        cur_ratio = _metric(next_row, ["current_ratio_%", "current_ratio"])
        debt_ratio = _metric(next_row, ["debt_ratio"])
        due1y = _metric(next_row, ["debt_due_within_1y_ratio"])
        nd_ebitda = _metric(next_row, ["net_debt_to_ebitda", "net_debt_ebitda", "debt_to_ebitda"])
        signals = 0
        signals += 1 if cur_ratio is not None and cur_ratio < 100.0 else 0
        signals += 1 if debt_ratio is not None and debt_ratio >= 200.0 else 0
        signals += 1 if due1y is not None and due1y >= 60.0 else 0
        signals += 1 if nd_ebitda is not None and nd_ebitda >= 4.0 else 0
        if cur_ratio is None and debt_ratio is None and due1y is None and nd_ebitda is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="담보부족 proxy 계산용 재무비율 부족")
        flag = 1 if signals >= 2 else 0
        return Outcome(flag, outcome_date=outcome_date, status="PROXY_REALIZED", source=str(path), formula="1 if at least two next-disclosure stress proxies are triggered: current_ratio<100, debt_ratio>=200, 1y_debt_ratio>=60, net_debt/EBITDA>=4", note="재무 스트레스 기반 collateral shortfall proxy target 자동 산출")

    return Outcome(None, status="MANUAL_REQUIRED", source=str(path), note=f"자동 계산 미지원 credit proxy target={target}")


def _compute_facility_proxy_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    path = _finance_path(field, row.get("company", ""))
    if not path:
        return Outcome(None, status="NO_SOURCE", note="재무 CSV 없음")
    current, next_row = _current_next_finance_rows(path, signal_date)
    if next_row is None:
        return Outcome(None, status="INSUFFICIENT_FUTURE_WINDOW", source=str(path), note="signal_date 이후 다음 공시/연도 행 없음")
    outcome_date = (_report_available_date(next_row) or signal_date).isoformat()

    capex = _metric(next_row, ["capex_total", "capex", "capex_ppe"])
    sales = _metric(next_row, ["sales", "revenue"])
    assets = _metric(next_row, ["total_assets"])
    da = _metric(next_row, ["depreciation_amortization_total", "depreciation", "amortization"])
    debt_ratio = _metric(next_row, ["debt_ratio"])
    current_ratio = _metric(next_row, ["current_ratio_%", "current_ratio"])

    if target == "capex_execution_next":
        if capex is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="capex_total/capex_ppe 컬럼 없음")
        denom = sales if sales and sales > 0 else assets
        if not denom or denom <= 0:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="CAPEX 비율 계산용 매출/총자산 부족")
        value = capex / denom * 100.0
        return Outcome(round(value, 6), outcome_date=outcome_date, status="PROXY_REALIZED", source=str(path), formula="next disclosure CAPEX / sales(or total_assets if sales missing) * 100", note="다음 공시 CAPEX 집행률 proxy target 자동 산출")

    if target == "residual_value_shortfall_proxy":
        if capex is None and da is None and debt_ratio is None and current_ratio is None:
            return Outcome(None, status="NO_SOURCE", source=str(path), note="잔존가치 부족 proxy 계산용 재무비율 부족")
        low_reinvestment = bool(capex is not None and da is not None and capex < da * 0.75)
        thin_capex = bool(capex is not None and assets and assets > 0 and capex / assets * 100.0 < 2.0)
        balance_stress = bool((debt_ratio is not None and debt_ratio >= 200.0) or (current_ratio is not None and current_ratio < 100.0))
        flag = 1 if (low_reinvestment or thin_capex) and balance_stress else 0
        return Outcome(flag, outcome_date=outcome_date, status="PROXY_REALIZED", source=str(path), formula="1 if low CAPEX/reinvestment proxy and balance-sheet stress proxy coexist in next disclosure else 0", note="CAPEX·감가상각·재무스트레스 기반 residual value shortfall proxy target 자동 산출")

    return Outcome(None, status="MANUAL_REQUIRED", source=str(path), note=f"자동 계산 미지원 facility proxy target={target}")


def _tech_preview_path(field: str, company: str) -> Path | None:
    root = _company_root(field, company)
    return _first_existing([
        root / "tech" / "intake" / "tech_csv_preview.csv",
        root / "tech" / "intake" / "tech_intake_metrics.csv",
    ])


def _tech_event_count(field: str, company: str, signal_date: date, horizon_days: int) -> tuple[int, str, str]:
    paths = [
        _tech_preview_path(field, company),
        _company_root(field, company) / "customer_contract" / "intake" / "customer_contract_supply_contracts.csv",
        _company_root(field, company) / "customer_contract" / "intake" / "customer_contract_source_events.csv",
        _company_root(field, company) / "facility_leasing" / "intake" / "facility_leasing_source_events.csv",
    ]
    keywords = ["양산", "poc", "PoC", "제품", "적용", "공급", "계약", "수주", "상용화", "개발", "생산", "증설"]
    count = 0
    used_sources: list[str] = []
    for path in paths:
        if not path or not path.exists():
            continue
        used_sources.append(str(path))
        for r in _read_csv(path):
            d = _event_date(r)
            if not _in_future_window(d, signal_date, horizon_days):
                continue
            blob = _text_blob(r)
            if _has_any(blob, keywords):
                count += 1
    return count, ";".join(used_sources), f"count future commercialization/product/supply/patent-related events within {horizon_days} days"


def _compute_tech_proxy_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")
    path = _tech_preview_path(field, row.get("company", ""))
    if not path:
        return Outcome(None, status="NO_SOURCE", note="tech_csv_preview/tech_intake_metrics CSV 없음")
    horizon = 365

    if target == "commercialization_event_next":
        count, sources, formula = _tech_event_count(field, row.get("company", ""), signal_date, horizon)
        return Outcome(count, outcome_date=_date_plus(signal_date, horizon).isoformat(), status="PROXY_REALIZED", source=sources or str(path), formula=formula, note="기술·상용화 이벤트 count proxy target 자동 산출")

    if target == "citation_growth_next":
        rows = _read_csv(path)
        prior = 0
        future = 0
        for r in rows:
            d = _event_date(r)
            if d is None:
                continue
            blob = _text_blob(r, ["category", "citation_direction", "citation_category", "source_file"])
            is_citation = _has_any(blob, ["citation", "citations", "인용"])
            if not is_citation:
                continue
            if _date_plus(signal_date, -horizon) < d <= signal_date:
                prior += 1
            elif signal_date < d <= _date_plus(signal_date, horizon):
                future += 1
        if prior == 0 and future == 0:
            # Fallback: when citation dates are not available, use count of citation rows as level proxy and set growth to 0.
            citation_rows = [r for r in rows if _has_any(_text_blob(r, ["category", "citation_direction", "citation_category", "source_file"]), ["citation", "citations", "인용"])]
            if not citation_rows:
                return Outcome(None, status="NO_SOURCE", source=str(path), note="citation 관련 행/날짜 부족")
            return Outcome(0.0, outcome_date=_date_plus(signal_date, horizon).isoformat(), status="PROXY_REALIZED_LEVEL_ONLY", source=str(path), formula="0 when citation rows exist but dated citation growth window is unavailable", note="인용 row는 있으나 날짜창 비교 불가로 성장률 0 처리")
        growth = ((future - prior) / max(prior, 1)) * 100.0
        return Outcome(round(growth, 6), outcome_date=_date_plus(signal_date, horizon).isoformat(), status="PROXY_REALIZED", source=str(path), formula="(future365d citation_count - prior365d citation_count) / max(prior365d,1) * 100", note="특허 인용 증가율 proxy target 자동 산출")

    return Outcome(None, status="MANUAL_REQUIRED", source=str(path), note=f"자동 계산 미지원 tech proxy target={target}")


def _safe_target_value(outcome: Outcome) -> float | int | None:
    v = outcome.value
    if v is None or str(v) == "":
        return None
    try:
        return float(v)
    except Exception:
        return None


def _compute_jb_business_proxy_target(row: dict[str, Any], field: str, target: str) -> Outcome:
    signal_date = _parse_date(row.get("signal_date") or row.get("as_of") or row.get("data_cut_off"))
    if signal_date is None:
        return Outcome(None, status="NO_SIGNAL_DATE", note="signal_date를 날짜로 해석하지 못함")

    # Build future proxy flags from already-defined realized-outcome calculators.
    risk_hard = _compute_risk_proxy_target(row, field, "future_hard_gate_flag")
    restatement = _compute_risk_proxy_target(row, field, "restatement_next_flag")
    cash_bad = _compute_finance_target(row, field, "cash_flow_deterioration_flag")
    dry_up = _compute_liquidity_target(row, field, "volume_dry_up_flag")
    reversal = _compute_regime_reversal(row, field)
    debt_bad = _compute_credit_proxy_target(row, field, "debt_ratio_deterioration_flag")
    collateral_bad = _compute_credit_proxy_target(row, field, "collateral_proxy_shortfall_flag")
    residual_bad = _compute_facility_proxy_target(row, field, "residual_value_shortfall_proxy")
    dd = _compute_price_target(row, field, "max_drawdown_60d")
    ret60 = _compute_price_target(row, field, "next_60d_excess_return")

    def is_flag_one(o: Outcome) -> bool:
        v = _safe_target_value(o)
        return bool(v is not None and v >= 0.5)

    condition_count = 0
    for o in (risk_hard, restatement, cash_bad, dry_up, reversal, debt_bad, collateral_bad, residual_bad):
        if is_flag_one(o):
            condition_count += 1
    ddv = _safe_target_value(dd)
    if ddv is not None and ddv <= -20.0:
        condition_count += 1
    retv = _safe_target_value(ret60)
    if retv is not None and retv <= -15.0:
        condition_count += 1

    sources = ";".join(sorted({s for s in [risk_hard.source, restatement.source, cash_bad.source, dry_up.source, reversal.source, debt_bad.source, collateral_bad.source, residual_bad.source, dd.source, ret60.source] if s}))
    outcome_date = max([d for d in [risk_hard.outcome_date, restatement.outcome_date, cash_bad.outcome_date, dry_up.outcome_date, reversal.outcome_date, debt_bad.outcome_date, collateral_bad.outcome_date, residual_bad.outcome_date, dd.outcome_date, ret60.outcome_date] if d] or [""])

    if target == "condition_count_proxy":
        return Outcome(condition_count, outcome_date=outcome_date, status="PROXY_REALIZED", source=sources, formula="count of future proxy conditions: hard gate/restatement/cash deterioration/volume dry-up/regime reversal/debt deterioration/collateral shortfall/residual shortfall/MDD<-20/return<-15", note="실제 심사 조건 수가 아니라 사후 proxy 조건 개수")

    if target == "simulated_committee_decision":
        severe = is_flag_one(risk_hard) or condition_count >= 4
        favorable_return = bool(retv is not None and retv > -10.0)
        no_major_drawdown = bool(ddv is None or ddv > -25.0)
        decision = 0 if severe or (condition_count >= 3 and not favorable_return) else (1 if no_major_drawdown else 0)
        return Outcome(decision, outcome_date=outcome_date, status="PROXY_REALIZED", source=sources, formula="rule-based simulated decision from post-signal realized proxy outcomes; 1 if no severe hard gate and conditions are manageable else 0", note="actual_committee_decision이 아닌 백테스트용 simulated decision proxy")

    return Outcome(None, status="MANUAL_REQUIRED", note=f"자동 계산 미지원 jb_business proxy target={target}")

def compute_outcome(row: dict[str, Any], field: str) -> Outcome:
    target = str(row.get("target_name") or "").strip()
    if target in PRICE_TARGETS or target in DRAWDOWN_TARGETS:
        return _compute_price_target(row, field, target)
    if target in LIQUIDITY_TARGETS:
        return _compute_liquidity_target(row, field, target)
    if target == "regime_reversal_flag":
        return _compute_regime_reversal(row, field)
    if target in FINANCE_TARGETS:
        return _compute_finance_target(row, field, target)
    if target in CUSTOMER_TARGETS:
        return _compute_customer_target(row, field, target)
    if target in RISK_TARGETS:
        return _compute_risk_proxy_target(row, field, target)
    if target in CREDIT_PROXY_TARGETS:
        return _compute_credit_proxy_target(row, field, target)
    if target in FACILITY_PROXY_TARGETS:
        return _compute_facility_proxy_target(row, field, target)
    if target in TECH_PROXY_TARGETS:
        return _compute_tech_proxy_target(row, field, target)
    if target in JB_BUSINESS_PROXY_TARGETS:
        return _compute_jb_business_proxy_target(row, field, target)
    if target in MANUAL_TARGETS:
        return Outcome(None, status="MANUAL_REQUIRED", note="실제 심사결과/계열사 배정은 수동 입력 필요. 자동 DMA 학습에는 proxy target을 별도 사용합니다.")
    return Outcome(None, status="MANUAL_REQUIRED", note=f"정의되지 않은 target_name={target}")


def _should_fill(row: dict[str, Any], overwrite: bool) -> bool:
    if overwrite:
        return True
    return str(row.get("target_value") or "").strip() == ""


def fill_agent_history(field: str, *, overwrite: bool = False, only_ready: bool = False, as_of_date: str = "", data_cut_off: str = "") -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    base = _evaluation_dir(field)
    path = base / "agent_outcome_history.csv"
    rows = _read_csv(path)
    filled = 0
    pending = 0
    manual = 0
    no_source = 0
    insufficient = 0

    skipped_by_snapshot = 0
    for row in rows:
        if not _row_matches_snapshot(row, as_of_date=as_of_date, data_cut_off=data_cut_off):
            skipped_by_snapshot += 1
            continue
        if not str(row.get("data_cut_off") or "").strip():
            row["data_cut_off"] = str(row.get("signal_date") or row.get("as_of") or "")
        if not _should_fill(row, overwrite=overwrite):
            continue
        outcome = compute_outcome(row, field)
        status = outcome.status
        if outcome.value is not None and str(outcome.value) != "":
            row["target_value"] = outcome.value
            row["outcome_date"] = outcome.outcome_date or row.get("outcome_date", "")
            row["target_status"] = status or "REALIZED"
            row["outcome_source"] = outcome.source
            row["outcome_formula"] = outcome.formula
            row["notes"] = outcome.note or "target_value 자동 산출 완료"
            filled += 1
        else:
            if not only_ready:
                row["target_status"] = status
                row["outcome_source"] = outcome.source
                row["outcome_formula"] = outcome.formula
                row["notes"] = outcome.note
            pending += 1
            if status == "MANUAL_REQUIRED":
                manual += 1
            elif status == "NO_SOURCE":
                no_source += 1
            elif status == "INSUFFICIENT_FUTURE_WINDOW":
                insufficient += 1

    _write_csv(path, AGENT_OUTCOME_COLUMNS, rows)
    return {
        "path": str(path),
        "rows": len(rows),
        "filled": filled,
        "pending_or_unfilled": pending,
        "manual_required": manual,
        "no_source": no_source,
        "insufficient_future_window": insufficient,
        "skipped_by_snapshot_filter": skipped_by_snapshot,
        "as_of_date_filter": as_of_date,
        "data_cut_off_filter": data_cut_off,
    }


def _fill_affiliate_history(field: str, *, overwrite: bool = False, only_ready: bool = False, as_of_date: str = "", data_cut_off: str = "") -> dict[str, Any]:
    """Affiliate history mostly requires actual review outcomes, so only price targets are auto-filled."""
    field = normalize_field_name(field, "반도체")
    base = _evaluation_dir(field)
    path = base / "affiliate_outcome_history.csv"
    rows = _read_csv(path)
    filled = 0
    pending = 0
    manual = 0
    skipped_by_snapshot = 0
    for row in rows:
        if not _row_matches_snapshot(row, as_of_date=as_of_date, data_cut_off=data_cut_off):
            skipped_by_snapshot += 1
            continue
        if not str(row.get("data_cut_off") or "").strip():
            row["data_cut_off"] = str(row.get("signal_date") or row.get("as_of") or "")
        if not _should_fill(row, overwrite=overwrite):
            continue
        target = str(row.get("target_name") or "").strip()
        if target in PRICE_TARGETS or target in DRAWDOWN_TARGETS or target in LIQUIDITY_TARGETS:
            outcome = compute_outcome({**row, "agent": row.get("agent_model", "")}, field)
        else:
            outcome = Outcome(None, status="MANUAL_REQUIRED", note="계열사 실제 배정/승인/조건은 수동 입력 필요")
        if outcome.value is not None and str(outcome.value) != "":
            row["target_value"] = outcome.value
            row["outcome_date"] = outcome.outcome_date or row.get("outcome_date", "")
            row["target_status"] = outcome.status or "REALIZED"
            row["outcome_source"] = outcome.source
            row["outcome_formula"] = outcome.formula
            row["notes"] = outcome.note or "target_value 자동 산출 완료"
            filled += 1
        else:
            if not only_ready:
                row["target_status"] = outcome.status
                row["outcome_source"] = outcome.source
                row["outcome_formula"] = outcome.formula
                row["notes"] = outcome.note
            pending += 1
            if outcome.status == "MANUAL_REQUIRED":
                manual += 1
    _write_csv(path, AFFILIATE_OUTCOME_COLUMNS, rows)
    return {"path": str(path), "rows": len(rows), "filled": filled, "pending_or_unfilled": pending, "manual_required": manual, "skipped_by_snapshot_filter": skipped_by_snapshot, "as_of_date_filter": as_of_date, "data_cut_off_filter": data_cut_off}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Fill realized target_value in JB DMA outcome history from post-signal data when available.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--overwrite", action="store_true", help="Recompute even when target_value is already filled. Do not use after manual edits unless intended.")
    parser.add_argument("--only-ready", action="store_true", help="Only fill realized values; do not change status/notes for still-pending rows.")
    parser.add_argument("--skip-affiliate", action="store_true")
    parser.add_argument("--as-of-date", default="", help="Only fill rows with this as_of/signal_date snapshot.")
    parser.add_argument("--date-cut-off", default="", help="Only fill rows with this date_cut_off snapshot.")
    parser.add_argument("--data-cut-off", default="", help="Legacy alias for --date-cut-off.")
    args = parser.parse_args(argv)

    agent_report = fill_agent_history(args.field, overwrite=bool(args.overwrite), only_ready=bool(args.only_ready), as_of_date=args.as_of_date.strip(), data_cut_off=norm_date_text(args.date_cut_off.strip() or args.data_cut_off.strip()))
    print("[realized-outcomes][agent] " + " ".join(f"{k}={v}" for k, v in agent_report.items()))
    if not args.skip_affiliate:
        affiliate_report = _fill_affiliate_history(args.field, overwrite=bool(args.overwrite), only_ready=bool(args.only_ready), as_of_date=args.as_of_date.strip(), data_cut_off=norm_date_text(args.date_cut_off.strip() or args.data_cut_off.strip()))
        print("[realized-outcomes][affiliate] " + " ".join(f"{k}={v}" for k, v in affiliate_report.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
