from __future__ import annotations

from typing import Any


def _last_n(rows: list[dict[str, Any]], n: int) -> list[dict[str, Any]]:
    return rows[-n:] if len(rows) > n else rows


def build_dashboard_payload(
    company_dir: str,
    company: str,
    normalized: list[dict[str, Any]],
    wacc: dict[str, Any],
    dcf: dict[str, Any],
    peer: dict[str, Any],
    ml: dict[str, Any],
    validation: dict[str, Any],
    *,
    price_history: list[dict[str, Any]] | None = None,
    price_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    latest = normalized[-1] if normalized else {}
    projection = dcf.get("projection") or []
    peer_rows = peer.get("peer_rows") or []
    price_history = price_history or []
    price_summary = price_summary or {}
    price_chart = [
        {
            "date": r.get("date"),
            "close": r.get("close"),
            "ma20": r.get("ma20"),
            "ma60": r.get("ma60"),
            "ma120": r.get("ma120"),
            "drawdown": r.get("drawdown"),
            "rolling_vol_20": r.get("rolling_vol_20"),
            "return_60d": r.get("return_60d"),
            "trading_value": r.get("trading_value"),
            "turnover_ratio": r.get("turnover_ratio"),
        }
        for r in _last_n(price_history, 260)
    ]
    return {
        "agent": "valuation",
        "company_dir": company_dir,
        "company": company,
        "status": validation.get("status"),
        "korean_label": "독립 가치평가 에이전트",
        "summary_cards": {
            "wacc": {"label": "WACC", "value": wacc.get("wacc"), "format": "percent"},
            "enterprise_value": {"label": "DCF 기업가치", "value": dcf.get("enterprise_value"), "format": "krw"},
            "equity_value": {"label": "DCF 지분가치", "value": dcf.get("equity_value"), "format": "krw"},
            "latest_close": {"label": "현재가", "value": price_summary.get("latest_close") or dcf.get("latest_close"), "format": "krw_per_share"},
            "implied_price": {"label": "DCF 내재주가", "value": dcf.get("implied_price"), "format": "krw_per_share"},
            "upside_downside_pct": {"label": "현재가 대비 괴리율", "value": dcf.get("upside_downside_pct"), "format": "percent"},
            "return_1y": {"label": "1년 수익률", "value": price_summary.get("return_1y"), "format": "percent"},
            "mdd": {"label": "MDD", "value": price_summary.get("mdd"), "format": "percent"},
            "volatility": {"label": "연환산 변동성", "value": price_summary.get("volatility_annualized"), "format": "percent"},
            "market_cap": {"label": "시가총액", "value": price_summary.get("market_cap"), "format": "krw"},
            "shares_outstanding": {"label": "발행주식 수", "value": price_summary.get("shares_outstanding"), "format": "shares"},
            "avg_trading_value_20d": {"label": "20일 평균 거래대금", "value": price_summary.get("avg_trading_value_20d"), "format": "krw"},
            "turnover_latest": {"label": "최근 거래회전율", "value": price_summary.get("turnover_latest"), "format": "percent"},
            "ml_composite_score": {"label": "ML 보조 품질점수", "value": ml.get("composite_score"), "format": "score"},
            "ml_label": {"label": "ML 보조 라벨", "value": ml.get("label_kr") or ml.get("label"), "format": "text"},
            "validation_status": {"label": "검증 상태", "value": validation.get("status"), "format": "text"},
        },
        "latest_financials": latest,
        "price_summary": price_summary,
        "wacc": wacc,
        "dcf": {k: v for k, v in dcf.items() if k != "projection"},
        "chart_series": {
            "historical_financials": [
                {"year": r.get("year"), "revenue": r.get("revenue"), "operating_profit": r.get("operating_profit"), "fcf": r.get("fcf")}
                for r in normalized
            ],
            "price_history": price_chart,
            "fcf_projection": [
                {"year": r.get("year"), "revenue": r.get("revenue"), "fcf": r.get("fcf"), "pv_fcf": r.get("pv_fcf")}
                for r in projection
            ],
            "peer_multiples": [
                {"company": r.get("company"), "psr": r.get("psr"), "per": r.get("per"), "pbr": r.get("pbr"), "ev_sales": r.get("ev_sales")}
                for r in peer_rows
            ],
        },
        "peer_comps": peer,
        "ml_overlay": ml,
        "validation": validation,
        "dashboard_usage_note": "Streamlit/React dashboard can render Korean cards, price charts, historical/projection charts, peer bar charts, validation alerts, and downloadable valuation workbook from this payload.",
    }
