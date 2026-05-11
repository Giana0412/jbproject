from __future__ import annotations

from typing import Any

from .utils import safe_div, to_float


def compute_peer_multiples(peers: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for p in peers:
        revenue = to_float(p.get("revenue"))
        net_income = to_float(p.get("net_income"))
        operating_profit = to_float(p.get("operating_profit"))
        equity = to_float(p.get("equity"))
        liabilities = to_float(p.get("liabilities"))
        fcf = to_float(p.get("fcf"))
        latest_close = to_float(p.get("latest_close"))
        shares = to_float(p.get("shares_outstanding"))
        market_cap = to_float(p.get("market_cap"))
        if market_cap is None and latest_close is not None and shares is not None:
            market_cap = latest_close * shares
        enterprise_value = market_cap + (liabilities or 0.0) if market_cap is not None else None
        row = dict(p)
        row["market_cap"] = market_cap
        row["enterprise_value_proxy"] = enterprise_value
        row["psr"] = safe_div(market_cap, revenue)
        row["per"] = safe_div(market_cap, net_income)
        row["pbr"] = safe_div(market_cap, equity)
        row["ev_sales"] = safe_div(enterprise_value, revenue)
        row["ev_ebit"] = safe_div(enterprise_value, operating_profit)
        row["p_fcf"] = safe_div(market_cap, fcf)
        row["op_margin"] = safe_div(operating_profit, revenue)
        row["roe"] = safe_div(net_income, equity)
        row["debt_ratio"] = safe_div(liabilities, equity)
        rows.append(row)

    def median(values: list[float | None]) -> float | None:
        clean = sorted(float(v) for v in values if v is not None)
        if not clean:
            return None
        n = len(clean)
        mid = n // 2
        return clean[mid] if n % 2 else (clean[mid - 1] + clean[mid]) / 2

    return {
        "peer_rows": rows,
        "median_psr": median([r.get("psr") for r in rows]),
        "median_per": median([r.get("per") for r in rows]),
        "median_pbr": median([r.get("pbr") for r in rows]),
        "median_ev_sales": median([r.get("ev_sales") for r in rows]),
        "median_ev_ebit": median([r.get("ev_ebit") for r in rows]),
        "median_p_fcf": median([r.get("p_fcf") for r in rows]),
        "median_op_margin": median([r.get("op_margin") for r in rows]),
        "median_roe": median([r.get("roe") for r in rows]),
        "peer_count": len(rows),
    }
