from __future__ import annotations

"""Backtest date-cutoff utilities for JB compact Agents and DMA evaluation.

Terminology used by the team:
- date_cut_off: the last date that an Agent is allowed to see while making a signal.
- data_cut_off: legacy column name kept in CSV files for backward compatibility.

All runners accept --date-cut-off and still accept --data-cut-off as an alias.
The helper writes both JB_DATE_CUT_OFF and JB_DATA_CUT_OFF environment variables
so older code paths remain deterministic.
"""

import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DATE_ENV_KEYS = (
    "JB_DATE_CUT_OFF",
    "JB_DATA_CUT_OFF",
    "JB_AGENT_DATE_CUT_OFF",
    "JB_AGENT_AS_OF_DATE",
    "JB_EVAL_AS_OF_DATE",
    "ALPHAPROVE_DATE_CUT_OFF",
    "ALPHAPROVE_DATA_CUTOFF_DATE",
)

AGENT_SPECIFIC_CUTOFF_ENV = {
    "finance": ("FINANCE_DATE_CUT_OFF", "FINANCE_DATA_CUT_OFF", "FINANCE_AS_OF_DATE", "FINANCE_STOCK_CUTOFF_DATE"),
    "valuation": ("VALUATION_DATE_CUT_OFF", "VALUATION_DATA_CUT_OFF", "VALUATION_AS_OF_DATE", "VALUATION_END_DATE"),
    "liquidity": ("LIQUIDITY_DATE_CUT_OFF", "LIQUIDITY_DATA_CUT_OFF", "LIQUIDITY_AS_OF_DATE"),
    "market": ("MARKET_DATE_CUT_OFF", "MARKET_DATA_CUT_OFF", "MARKET_AS_OF_DATE"),
    "macro": ("MACRO_DATE_CUT_OFF", "MACRO_DATA_CUT_OFF", "MACRO_AS_OF_DATE"),
    "risk": ("RISK_DATE_CUT_OFF", "RISK_DATA_CUT_OFF", "RISK_AS_OF_DATE"),
    "credit_collateral": ("CREDIT_COLLATERAL_DATE_CUT_OFF", "CREDIT_COLLATERAL_DATA_CUT_OFF", "CREDIT_COLLATERAL_AS_OF_DATE"),
    "customer_contract": ("CUSTOMER_CONTRACT_DATE_CUT_OFF", "CUSTOMER_CONTRACT_DATA_CUT_OFF", "CUSTOMER_CONTRACT_AS_OF_DATE"),
    "facility_leasing": ("FACILITY_LEASING_DATE_CUT_OFF", "FACILITY_LEASING_DATA_CUT_OFF", "FACILITY_LEASING_AS_OF_DATE"),
    "tech": ("TECH_DATE_CUT_OFF", "TECH_DATA_CUT_OFF", "TECH_AS_OF_DATE"),
    "jb_business": ("JB_BUSINESS_DATE_CUT_OFF", "JB_BUSINESS_DATA_CUT_OFF", "JB_BUSINESS_AS_OF_DATE"),
}

_DATE_PATTERNS = (
    r"(20\d{2})[-./](\d{1,2})[-./](\d{1,2})",
    r"(20\d{2})(\d{2})(\d{2})",
)


def parse_date(value: Any) -> date | None:
    text = str(value or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except Exception:
            pass
    if len(text) == 7:
        for fmt in ("%Y-%m", "%Y.%m", "%Y/%m"):
            try:
                # month-like value means month end because it is usually a reporting period
                d0 = datetime.strptime(text[:7].replace(".", "-").replace("/", "-"), "%Y-%m").date()
                if d0.month == 12:
                    return date(d0.year, 12, 31)
                return date(d0.year, d0.month + 1, 1) - timedelta(days=1)
            except Exception:
                pass
    for pat in _DATE_PATTERNS:
        m = re.search(pat, text)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except Exception:
                return None
    m = re.search(r"\b(20\d{2})\b", text)
    if m:
        try:
            return date(int(m.group(1)), 12, 31)
        except Exception:
            return None
    return None


def norm_date_text(value: Any) -> str:
    d = parse_date(value)
    return d.isoformat() if d else str(value or "").strip()


def kst_today() -> date:
    return datetime.now(timezone(timedelta(hours=9))).date()


def current_date_cut_off(default_today: bool = True) -> str:
    for key in DATE_ENV_KEYS:
        d = parse_date(os.getenv(key))
        if d is not None:
            return d.isoformat()
    return kst_today().isoformat() if default_today else ""


def current_as_of_date(default_today: bool = True) -> str:
    for key in ("JB_AGENT_AS_OF_DATE", "JB_EVAL_AS_OF_DATE", "JB_DATE_CUT_OFF", "JB_DATA_CUT_OFF"):
        d = parse_date(os.getenv(key))
        if d is not None:
            return d.isoformat()
    return kst_today().isoformat() if default_today else ""


def apply_date_cutoff_env(date_cut_off: str = "", *, as_of_date: str = "", agent: str = "") -> str:
    """Set canonical and legacy env vars and return normalized cut-off date."""
    cut = norm_date_text(date_cut_off or as_of_date or current_date_cut_off(default_today=False))
    asof = norm_date_text(as_of_date or cut)
    if cut:
        os.environ["JB_DATE_CUT_OFF"] = cut
        os.environ["JB_DATA_CUT_OFF"] = cut  # legacy compatibility
        os.environ["ALPHAPROVE_DATE_CUT_OFF"] = cut
        os.environ["ALPHAPROVE_DATA_CUTOFF_DATE"] = cut
    if asof:
        os.environ["JB_AGENT_AS_OF_DATE"] = asof
        os.environ["JB_EVAL_AS_OF_DATE"] = asof
    agents = [agent] if agent else list(AGENT_SPECIFIC_CUTOFF_ENV)
    for a in agents:
        for key in AGENT_SPECIFIC_CUTOFF_ENV.get(a, ()):
            if key.endswith("AS_OF_DATE") or key.endswith("END_DATE") or key.endswith("STOCK_CUTOFF_DATE"):
                os.environ[key] = asof or cut
            else:
                os.environ[key] = cut
    return cut


def row_date(row: dict[str, Any]) -> date | None:
    priority_keys = [
        "date", "Date", "일자", "기준일", "기준일자", "거래일", "trading_date",
        "rcept_dt", "접수일자", "공시일자", "report_date", "period_end", "period",
        "year", "사업연도", "결산기준일", "as_of", "as_of_date", "data_cut_off", "date_cut_off",
    ]
    for k in priority_keys:
        if k in row:
            d = parse_date(row.get(k))
            if d is not None:
                return d
    for k, v in row.items():
        lk = str(k).lower()
        if any(x in lk for x in ["date", "일자", "period", "year", "기준", "rcept", "접수", "공시"]):
            d = parse_date(v)
            if d is not None:
                return d
    return None


def row_visible_at_cutoff(row: dict[str, Any], date_cut_off: str | date | None) -> bool:
    if isinstance(date_cut_off, date):
        cut = date_cut_off
    else:
        cut = parse_date(date_cut_off)
    if cut is None:
        return True
    d = row_date(row)
    return d is None or d <= cut


def filter_rows_by_cutoff(rows: list[dict[str, Any]], date_cut_off: str | date | None) -> tuple[list[dict[str, Any]], int]:
    cut = parse_date(date_cut_off) if not isinstance(date_cut_off, date) else date_cut_off
    if cut is None:
        return rows, 0
    kept: list[dict[str, Any]] = []
    removed = 0
    for r in rows:
        if row_visible_at_cutoff(r, cut):
            kept.append(r)
        else:
            removed += 1
    return kept, removed


def text_line_visible_at_cutoff(line: str, date_cut_off: str | date | None) -> bool:
    cut = parse_date(date_cut_off) if not isinstance(date_cut_off, date) else date_cut_off
    if cut is None:
        return True
    dates: list[date] = []
    for pat in _DATE_PATTERNS:
        for m in re.finditer(pat, str(line)):
            try:
                dates.append(date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
            except Exception:
                pass
    return not dates or min(dates) <= cut


def filter_text_by_cutoff(text: str, date_cut_off: str | date | None, *, max_chars: int | None = None) -> tuple[str, int]:
    lines = str(text or "").splitlines()
    kept: list[str] = []
    removed = 0
    for line in lines:
        if text_line_visible_at_cutoff(line, date_cut_off):
            kept.append(line)
        else:
            removed += 1
    out = "\n".join(kept)
    if max_chars is not None:
        out = out[:max_chars]
    return out, removed


def month_end_dates(start: str, end: str) -> list[str]:
    s = parse_date(start)
    e = parse_date(end)
    if s is None or e is None:
        raise ValueError("start/end must be date-like")
    cur = date(s.year, s.month, 1)
    end_month = date(e.year, e.month, 1)
    out: list[str] = []
    while cur <= end_month:
        if cur.month == 12:
            me = date(cur.year, 12, 31)
            nxt = date(cur.year + 1, 1, 1)
        else:
            nxt = date(cur.year, cur.month + 1, 1)
            me = nxt - timedelta(days=1)
        if me >= s and me <= e:
            out.append(me.isoformat())
        cur = nxt
    return out
