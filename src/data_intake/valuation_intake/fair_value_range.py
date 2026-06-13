"""fair_value_range.py
=====================
Compute the 적정가 범위 (fair value price range) for a Korean listed company
using peer multiples and dilution data already collected by:
  - peer_multiples.collect_peer_multiples()
  - dilution.collect_dilution_data()

Output structure
----------------
{
    "floor_price"       : float,   # 하단: 보수적 (Peer × 80% discount, fully-diluted)
    "ceiling_price"     : float,   # 상단: 낙관적 (Peer multiple, basic shares)
    "floor_market_cap"  : float,
    "ceiling_market_cap": float,
    "floor_per_based"   : float | None,   # PER 기반 하단
    "ceiling_per_based" : float | None,
    "floor_ev_ebitda_based"   : float | None,
    "ceiling_ev_ebitda_based" : float | None,
    "fully_diluted_shares"    : float,
    "basic_shares"            : float,
    "peer_avg_multiple_used"  : dict,
    "discount_rate_floor_pct" : float,   # default 20 %
    "premium_rate_ceiling_pct": float,   # default 0 % (or 10-20 % for tech premium)
    "summary_kr"              : str,
}

Usage (standalone)
------------------
    from data_intake.valuation_intake.peer_multiples import collect_peer_multiples
    from data_intake.valuation_intake.dilution import collect_dilution_data
    from data_intake.valuation_intake.fair_value_range import compute_fair_value_range

    peer_rows, peer_summary = collect_peer_multiples(...)
    dilution_result = collect_dilution_data(...)

    fv = compute_fair_value_range(
        peer_summary=peer_summary,
        dilution_result=dilution_result,
        target_net_income=50_000_000_000,
        target_ebitda=70_000_000_000,
        target_net_debt=30_000_000_000,
        current_stock_price=85_000,
        discount_rate_floor=0.20,        # 20% 할인 → 하단
        premium_rate_ceiling=0.0,        # 할증 없음 → 상단
        diagnostics=[],
    )

Integration with runner.py
--------------------------
Write fv to ``intake_dir / "valuation_fair_value_range.json"``
"""

from __future__ import annotations

from datetime import datetime
from typing import Any


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        text = str(value).strip().replace(",", "")
        if text in {"", "-", "nan", "None", "null"}:
            return None
        return float(text)
    except Exception:
        return None


def _fmt_krw(value: float | None, unit: str = "억원") -> str:
    if value is None:
        return "N/A"
    if unit == "억원":
        return f"{value / 1e8:,.0f}억원"
    if unit == "원":
        return f"{value:,.0f}원"
    return str(value)


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_fair_value_range(
    peer_summary: dict[str, Any],
    dilution_result: dict[str, Any],
    target_net_income: float | None = None,
    target_ebitda: float | None = None,
    target_net_debt: float | None = None,
    current_stock_price: float | None = None,
    discount_rate_floor: float = 0.20,        # 하단 할인율 (20%)
    premium_rate_ceiling: float = 0.0,        # 상단 할증률 (기술력 우수 기업은 0.10~0.20)
    diagnostics: list[str] | None = None,
) -> dict[str, Any]:
    """
    Compute floor (보수적) and ceiling (낙관적) fair value prices.

    하단 (보수적 기준)
    -----------------
    - Peer 평균 Multiple × (1 - discount_rate_floor)  →  적정 시총(하단)
    - 적정 주가(하단) = 적정 시총(하단) / Fully Diluted 주식수

    상단 (낙관적 기준)
    -----------------
    - Peer 평균 Multiple × (1 + premium_rate_ceiling)  → 적정 시총(상단)
    - 적정 주가(상단) = 적정 시총(상단) / 현재 발행주식수 (희석 없음 가정)

    둘 다 EV/EBITDA (주 방법) 과 PER (보조 방법) 으로 산출 후 병기.
    """
    diag: list[str] = diagnostics if diagnostics is not None else []
    result: dict[str, Any] = {
        "created_at": _now(),
        "discount_rate_floor_pct": discount_rate_floor * 100,
        "premium_rate_ceiling_pct": premium_rate_ceiling * 100,
    }

    # ── 1. Peer multiples ────────────────────────────────────────────────────
    avg_ev_ebitda = _to_float(peer_summary.get("peer_avg_ev_ebitda"))
    avg_per = _to_float(peer_summary.get("peer_avg_per"))
    avg_psr = _to_float(peer_summary.get("peer_avg_psr"))
    result["peer_avg_multiple_used"] = {
        "ev_ebitda": avg_ev_ebitda,
        "per": avg_per,
        "psr": avg_psr,
    }

    # ── 2. Dilution data ─────────────────────────────────────────────────────
    dil = dilution_result.get("dilution") or {}
    basic_shares = _to_float(dil.get("current_shares")) or 0.0
    potential_new_shares = _to_float(dil.get("potential_new_shares")) or 0.0
    fully_diluted_shares = basic_shares + potential_new_shares
    result["basic_shares"] = basic_shares
    result["fully_diluted_shares"] = fully_diluted_shares
    result["potential_new_shares"] = potential_new_shares

    # Use peer_summary's implied values if caller didn't pass them
    if target_net_income is None:
        target_net_income = _to_float(peer_summary.get("target_net_income_input"))
    if target_ebitda is None:
        target_ebitda = _to_float(peer_summary.get("target_ebitda_input"))
    if target_net_debt is None:
        target_net_debt = _to_float(peer_summary.get("target_net_debt_input")) or 0.0

    result["target_net_income"] = target_net_income
    result["target_ebitda"] = target_ebitda
    result["target_net_debt"] = target_net_debt

    # ── 3. EV/EBITDA method ──────────────────────────────────────────────────
    floor_price_ev: float | None = None
    ceiling_price_ev: float | None = None
    floor_mktcap_ev: float | None = None
    ceiling_mktcap_ev: float | None = None

    if avg_ev_ebitda and target_ebitda and target_ebitda > 0:
        # 상단: Peer avg × (1 + premium)
        ceil_multiple_ev = avg_ev_ebitda * (1 + premium_rate_ceiling)
        ceil_ev = target_ebitda * ceil_multiple_ev
        net_debt = target_net_debt or 0.0
        ceiling_mktcap_ev = ceil_ev - net_debt

        # 하단: Peer avg × (1 - discount)
        floor_multiple_ev = avg_ev_ebitda * (1 - discount_rate_floor)
        floor_ev = target_ebitda * floor_multiple_ev
        floor_mktcap_ev = floor_ev - net_debt

        if fully_diluted_shares > 0:
            floor_price_ev = floor_mktcap_ev / fully_diluted_shares
        if basic_shares > 0:
            ceiling_price_ev = ceiling_mktcap_ev / basic_shares

        result["ev_ebitda_floor_multiple"] = floor_multiple_ev
        result["ev_ebitda_ceiling_multiple"] = ceil_multiple_ev
        result["floor_market_cap_ev_ebitda"] = floor_mktcap_ev
        result["ceiling_market_cap_ev_ebitda"] = ceiling_mktcap_ev
        result["floor_price_ev_ebitda"] = floor_price_ev
        result["ceiling_price_ev_ebitda"] = ceiling_price_ev

    # ── 4. PER method ────────────────────────────────────────────────────────
    floor_price_per: float | None = None
    ceiling_price_per: float | None = None
    floor_mktcap_per: float | None = None
    ceiling_mktcap_per: float | None = None

    if avg_per and target_net_income and target_net_income > 0:
        ceil_multiple_per = avg_per * (1 + premium_rate_ceiling)
        ceiling_mktcap_per = target_net_income * ceil_multiple_per

        floor_multiple_per = avg_per * (1 - discount_rate_floor)
        floor_mktcap_per = target_net_income * floor_multiple_per

        if fully_diluted_shares > 0:
            floor_price_per = floor_mktcap_per / fully_diluted_shares
        if basic_shares > 0:
            ceiling_price_per = ceiling_mktcap_per / basic_shares

        result["per_floor_multiple"] = floor_multiple_per
        result["per_ceiling_multiple"] = ceil_multiple_per
        result["floor_market_cap_per"] = floor_mktcap_per
        result["ceiling_market_cap_per"] = ceiling_mktcap_per
        result["floor_price_per"] = floor_price_per
        result["ceiling_price_per"] = ceiling_price_per

    # ── 5. Consensus floor / ceiling (EV/EBITDA primary; PER secondary) ──────
    # Primary: EV/EBITDA; if not available fall back to PER
    floor_price = floor_price_ev if floor_price_ev is not None else floor_price_per
    ceiling_price = ceiling_price_ev if ceiling_price_ev is not None else ceiling_price_per
    floor_mktcap = floor_mktcap_ev if floor_mktcap_ev is not None else floor_mktcap_per
    ceiling_mktcap = ceiling_mktcap_ev if ceiling_mktcap_ev is not None else ceiling_mktcap_per

    result["floor_price"] = floor_price
    result["ceiling_price"] = ceiling_price
    result["floor_market_cap"] = floor_mktcap
    result["ceiling_market_cap"] = ceiling_mktcap
    result["primary_method"] = "EV/EBITDA" if floor_price_ev is not None else ("PER" if floor_price_per is not None else "N/A")

    # ── 6. Upside / downside vs current price ────────────────────────────────
    if current_stock_price and current_stock_price > 0:
        result["current_stock_price"] = current_stock_price
        if floor_price:
            result["upside_to_floor_pct"] = (floor_price / current_stock_price - 1) * 100
        if ceiling_price:
            result["upside_to_ceiling_pct"] = (ceiling_price / current_stock_price - 1) * 100

    # ── 7. Korean summary ─────────────────────────────────────────────────────
    lines = [
        "=" * 60,
        "  ▶ 적정가 범위 산출 결과",
        "=" * 60,
        f"  주요 방법       : {result.get('primary_method', 'N/A')}",
        f"  Peer 평균 EV/EBITDA : {avg_ev_ebitda:.1f}x" if avg_ev_ebitda else "  Peer 평균 EV/EBITDA : N/A",
        f"  Peer 평균 PER       : {avg_per:.1f}x" if avg_per else "  Peer 평균 PER       : N/A",
        "",
        f"  기준 발행주식수     : {basic_shares:>15,.0f} 주",
        f"  완전 희석 주식수    : {fully_diluted_shares:>15,.0f} 주",
        f"  잠재신주수          : {potential_new_shares:>15,.0f} 주",
        "",
        "  ─── 하단 (보수적) ───────────────────────────────",
        f"    할인율         : {discount_rate_floor*100:.0f}%",
        f"    기준           : 희석 후 주식수 적용",
        f"    적정 시가총액  : {_fmt_krw(floor_mktcap)}",
        f"    적정 주가      : {_fmt_krw(floor_price, '원')}",
        "",
        "  ─── 상단 (낙관적) ───────────────────────────────",
        f"    할증률         : {premium_rate_ceiling*100:.0f}%",
        f"    기준           : 현재 발행주식수 적용 (희석 없음 가정)",
        f"    적정 시가총액  : {_fmt_krw(ceiling_mktcap)}",
        f"    적정 주가      : {_fmt_krw(ceiling_price, '원')}",
    ]
    if current_stock_price:
        lines += [
            "",
            f"  현재 주가      : {_fmt_krw(current_stock_price, '원')}",
        ]
        if result.get("upside_to_floor_pct") is not None:
            lines.append(f"  하단 대비 현재 : {result['upside_to_floor_pct']:+.1f}%")
        if result.get("upside_to_ceiling_pct") is not None:
            lines.append(f"  상단 대비 현재 : {result['upside_to_ceiling_pct']:+.1f}%")
    lines += [
        "",
        f"  ▶ 적정가 범위 = {_fmt_krw(floor_price, '원')} ~ {_fmt_krw(ceiling_price, '원')}",
        "=" * 60,
    ]
    result["summary_kr"] = "\n".join(lines)
    diag.append(
        f"Fair value range: floor={_fmt_krw(floor_price, '원')}, ceiling={_fmt_krw(ceiling_price, '원')}"
    )
    return result


# ---------------------------------------------------------------------------
# Convenience: combine peer_multiples + dilution → range in one call
# ---------------------------------------------------------------------------

def compute_fair_value_range_from_inputs(
    target_ticker: str,
    target_name: str,
    peer_tickers: list[str],
    peer_names: list[str] | None = None,
    dart_api_key: str | None = None,
    equity_value: float | None = None,
    current_stock_price: float | None = None,
    net_income_controlling: float | None = None,
    target_ebitda: float | None = None,
    target_net_debt: float | None = None,
    discount_rate_floor: float = 0.20,
    premium_rate_ceiling: float = 0.0,
    diagnostics: list[str] | None = None,
) -> dict[str, Any]:
    """
    One-shot helper that calls peer_multiples + dilution + fair_value_range
    and returns a combined result dict.
    """
    from .peer_multiples import collect_peer_multiples
    from .dilution import collect_dilution_data

    diag: list[str] = diagnostics if diagnostics is not None else []

    peer_rows, peer_summary = collect_peer_multiples(
        target_ticker=target_ticker,
        target_name=target_name,
        peer_tickers=peer_tickers,
        peer_names=peer_names,
        dart_api_key=dart_api_key,
        diagnostics=diag,
        target_ebitda=target_ebitda,
        target_net_income=net_income_controlling,
        target_net_debt=target_net_debt,
    )

    dilution_result = collect_dilution_data(
        stock_code=target_ticker,
        company_name=target_name,
        dart_api_key=dart_api_key,
        equity_value=equity_value,
        current_stock_price=current_stock_price,
        net_income_controlling=net_income_controlling,
        diagnostics=diag,
    )

    fv = compute_fair_value_range(
        peer_summary=peer_summary,
        dilution_result=dilution_result,
        target_net_income=net_income_controlling,
        target_ebitda=target_ebitda,
        target_net_debt=target_net_debt,
        current_stock_price=current_stock_price,
        discount_rate_floor=discount_rate_floor,
        premium_rate_ceiling=premium_rate_ceiling,
        diagnostics=diag,
    )

    return {
        "peer_rows": peer_rows,
        "peer_summary": peer_summary,
        "dilution_result": dilution_result,
        "fair_value_range": fv,
        "diagnostics": diag,
    }