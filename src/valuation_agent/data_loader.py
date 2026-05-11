from __future__ import annotations

from pathlib import Path
from typing import Any

from common.data_paths import company_agent_dir

from .schemas import ValuationContext
from .utils import read_csv, read_json, to_float


PRICE_CANONICAL = "valuation_price_history.csv"


def valuation_dir(company_dir: str) -> Path:
    return company_agent_dir(company_dir, "valuation", create=True)


def intake_dir(company_dir: str) -> Path:
    path = valuation_dir(company_dir) / "intake"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _project_root() -> Path:
    # src/valuation_agent/data_loader.py -> project root is parents[2]
    return Path(__file__).resolve().parents[2]


def _resolve_rel_path(value: Any) -> Path | None:
    if not value:
        return None
    text = str(value).strip().strip('"').strip("'")
    if not text:
        return None
    p = Path(text)
    if p.is_absolute():
        return p
    return _project_root() / p


def _read_csv_first_existing(paths: list[Path | None]) -> tuple[list[dict[str, Any]], Path | None]:
    for p in paths:
        if p is None:
            continue
        try:
            if p.exists() and p.is_file():
                rows = read_csv(p)
                if rows:
                    return rows, p
        except Exception:
            continue
    return [], None


def _find_price_csv(i: Path, source_map: dict[str, Any]) -> tuple[list[dict[str, Any]], Path | None]:
    """Robustly load valuation price history.

    The Valuation Agent must not read finance/market agent outputs.  It should,
    however, tolerate older patch versions where the price file path is stored in
    source_map, or where the filename differs slightly.  This prevents false
    NO_PRICE_HISTORY warnings even when valuation-intake collected prices.
    """
    files = source_map.get("files") if isinstance(source_map, dict) else {}
    candidates: list[Path | None] = [
        i / PRICE_CANONICAL,
        _resolve_rel_path(files.get("price_history_csv") if isinstance(files, dict) else None),
        i / "valuation_stock_prices.csv",
        i / "price_history.csv",
    ]
    # Last-resort scan inside valuation/intake only.  Do not scan finance_agent folders.
    for pattern in ["*price*history*.csv", "*price*.csv", "*주가*.csv"]:
        try:
            candidates.extend(sorted(i.glob(pattern)))
        except Exception:
            pass
    rows, used = _read_csv_first_existing(candidates)
    if not rows:
        return [], used
    return _normalize_price_rows(rows), used


def _normalize_price_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    aliases = {
        "일자": "date", "날짜": "date", "Date": "date",
        "시가": "open", "Open": "open",
        "고가": "high", "High": "high",
        "저가": "low", "Low": "low",
        "종가": "close", "Close": "close",
        "수정종가": "adj_close", "Adj Close": "adj_close", "Adj_Close": "adj_close",
        "거래량": "volume", "Volume": "volume",
        "일수익률": "daily_return", "Daily Return": "daily_return",
        "드로다운": "drawdown", "MDD": "drawdown",
        "20일선": "ma20", "60일선": "ma60", "120일선": "ma120",
        "출처": "source", "티커": "ticker",
    }
    out: list[dict[str, Any]] = []
    for r in rows:
        nr: dict[str, Any] = {}
        for k, v in r.items():
            key = aliases.get(k, k)
            nr[key] = v
        if nr.get("date") is None and nr.get("index") is not None:
            nr["date"] = nr.get("index")
        # Coerce numeric columns. Keep strings for source/ticker.
        for key in [
            "open", "high", "low", "close", "adj_close", "volume", "daily_return", "drawdown",
            "ma20", "ma60", "ma120", "rolling_vol_20", "rolling_vol_60", "return_20d", "return_60d",
            "return_120d", "distance_to_ma20", "distance_to_ma60", "distance_to_ma120", "price_to_52w_high",
            "price_to_52w_low", "rolling_high_52w", "rolling_low_52w", "shares_outstanding", "market_cap",
            "trading_value", "trading_value_ma20", "turnover_ratio",
        ]:
            if key in nr:
                nr[key] = to_float(nr.get(key))
        if nr.get("close") is not None or nr.get("date") is not None:
            out.append(nr)
    out.sort(key=lambda x: str(x.get("date") or ""))
    return out


def _synthetic_price_row_from_summary(price_summary: dict[str, Any]) -> list[dict[str, Any]]:
    """Provide a single dashboard-safe row if the raw CSV is absent but summary exists.

    This does not pretend to be full price history; it prevents empty workbook
    blocks and clearly marks the source as summary-only.
    """
    if not isinstance(price_summary, dict):
        return []
    latest_close = to_float(price_summary.get("latest_close"))
    if latest_close is None:
        return []
    return [{
        "date": price_summary.get("price_end") or price_summary.get("latest_date") or "summary_only",
        "open": None,
        "high": price_summary.get("high_52w"),
        "low": price_summary.get("low_52w"),
        "close": latest_close,
        "adj_close": latest_close,
        "volume": None,
        "daily_return": None,
        "drawdown": price_summary.get("mdd"),
        "ma20": None,
        "ma60": None,
        "ma120": None,
        "source": "valuation_price_summary_json_only",
        "ticker": None,
        "data_quality_note": "원천 주가 CSV가 없어 summary JSON의 최신가만 표시",
    }]


def has_required_intake(company_dir: str) -> bool:
    i = intake_dir(company_dir)
    return (i / "valuation_intake_manifest.json").exists() and (
        (i / "valuation_normalized_financials.csv").exists()
        or (i / PRICE_CANONICAL).exists()
        or (i / "valuation_price_summary.json").exists()
    )


def intake_quality(company_dir: str) -> dict[str, Any]:
    i = intake_dir(company_dir)
    manifest = read_json(i / "valuation_intake_manifest.json", {}) or {}
    source_map = read_json(i / "valuation_source_map.json", {}) or {}
    price_summary = read_json(i / "valuation_price_summary.json", {}) or {}
    price_rows, price_path = _find_price_csv(i, source_map)
    financials = read_csv(i / "valuation_normalized_financials.csv")
    return {
        "has_manifest": bool(manifest),
        "financial_rows": len(financials),
        "price_rows_loaded": len(price_rows),
        "price_rows_manifest": ((manifest.get("counts") or {}).get("price_rows") if isinstance(manifest, dict) else None),
        "price_rows_summary": price_summary.get("price_rows") if isinstance(price_summary, dict) else None,
        "price_path": str(price_path) if price_path else None,
    }


def load_context(company_dir: str, company: str) -> ValuationContext:
    i = intake_dir(company_dir)
    source_map = read_json(i / "valuation_source_map.json", {}) or {}
    price_summary = read_json(i / "valuation_price_summary.json", {}) or {}
    price_rows, price_path = _find_price_csv(i, source_map)
    if not price_rows:
        price_rows = _synthetic_price_row_from_summary(price_summary)
    if isinstance(source_map, dict):
        source_map.setdefault("loader_diagnostics", {})
        source_map["loader_diagnostics"].update({
            "price_history_loaded_rows": len(price_rows),
            "price_history_loaded_from": str(price_path) if price_path else ("valuation_price_summary.json" if price_rows else None),
        })
    return ValuationContext(
        company_dir=company_dir,
        company=company,
        financials=read_csv(i / "valuation_normalized_financials.csv"),
        raw_accounts=read_csv(i / "valuation_raw_dart_accounts.csv"),
        price_history=price_rows,
        share_count=read_csv(i / "valuation_share_count.csv"),
        peers=read_csv(i / "valuation_peer_input.csv"),
        assumptions=read_json(i / "valuation_assumptions.json", {}) or {},
        price_summary=price_summary,
        template_catalog=read_json(i / "valuation_modeling_template_catalog.json", []) or [],
        source_map=source_map,
        intake_manifest=read_json(i / "valuation_intake_manifest.json", {}) or {},
    )
