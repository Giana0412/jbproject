# -*- coding: utf-8 -*-
from __future__ import annotations

"""Market Intake Runner.

This runner regenerates Market Intake outputs for each company instead of
restoring old generated CSVs. It is designed for the current JB 0/1 router
layout and writes evidence to ``data/<field>/<company>/market/intake``.

Data ownership
--------------
Market Intake owns market-reaction evidence only:
- price momentum and benchmark-relative return,
- market/sector sensitivity proxies,
- trading-value and attention placeholders,
- M&A/exit-market proxy fields for later Market Agent use.

Final approve / conditional approve / defer / reject labels are not generated
here; they are reserved for Auditor and Chair.
"""

import argparse
import json
import math
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Sequence

try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    pass

from common.data_paths import company_agent_dir, company_root, normalize_field_name

AGENT_NAME = "market"
INTAKE_NAME = "market_intake"
DISPLAY_NAME = "Market"
DEFAULT_FIELD = "반도체"
DEFAULT_START_DATE = os.getenv("MARKET_START_DATE", "20210101")

DATA_OWNERSHIP = [
    "주가 반응: 일별 OHLCV, 수익률, 누적수익률, 이동평균 괴리율",
    "시장 상대성과: KOSPI/KOSDAQ benchmark 대비 초과수익률, beta/correlation proxy",
    "업종/peer 시장 반응: peer group, semiconductor proxy, relative momentum",
    "시장 관심도/이벤트: 뉴스·검색 관심도는 optional source로 분리하고 미수집 시 명시",
    "M&A 가능성 보조: 거래대금·시가총액·시장성 신호만 제공, 최종 회수가능성은 Valuation/Auditor로 이관",
]

WINDOWS = {
    "1m": 21,
    "3m": 63,
    "6m": 126,
    "12m": 252,
}

NO_DECISION_SCOPE = "market_evidence_only__approval_labels_reserved_for_auditor_and_chair"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _today_yyyymmdd() -> str:
    return datetime.today().strftime("%Y%m%d")


def _clean_yyyymmdd(value: str | None, default: str) -> str:
    raw = str(value or "").strip().replace("-", "").replace(".", "").replace("/", "")
    return raw if raw.isdigit() and len(raw) == 8 else default


def _yyyymmdd_to_iso(value: str) -> str:
    v = _clean_yyyymmdd(value, _today_yyyymmdd())
    return f"{v[:4]}-{v[4:6]}-{v[6:8]}"


def _iso_to_yyyymmdd(value: str | None, default: str) -> str:
    return _clean_yyyymmdd(value, default)


def _safe_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        if isinstance(value, str):
            v = value.replace(",", "").strip()
            if v in {"", "-", "None", "nan", "NaN", "NO_OFFICIAL_VALUE", "NO_SOURCE_DATA"}:
                return None
            value = v
        x = float(value)
        if math.isnan(x) or math.isinf(x):
            return None
        return x
    except Exception:
        return None


def _round(value: Any, digits: int = 6) -> float | None:
    x = _safe_float(value)
    return round(x, digits) if x is not None else None


def _fmt_path(path: Path) -> str:
    try:
        return str(path.resolve())
    except Exception:
        return str(path)


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    for enc in ("utf-8", "utf-8-sig", "cp949"):
        try:
            obj = json.loads(path.read_text(encoding=enc))
            return obj if isinstance(obj, dict) else {"value": obj}
        except UnicodeDecodeError:
            continue
        except Exception:
            return None
    return None


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def _load_router_bridge(company_dir: str, field: str) -> tuple[dict[str, Any] | None, Path]:
    root = company_root(company_dir, field=field, create=True)
    path = root / "jb_affiliate_router" / "jb_affiliate_routing_context.json"
    return _read_json(path), path


def _target_from_universe(company_dir: str | None, company: str | None, ticker: str | None = None, market: str | None = None) -> dict[str, Any]:
    try:
        from common.universe_targets import load_universe_targets  # type: ignore
        keys = {str(company_dir or "").strip(), str(company or "").strip(), str(ticker or "").strip().zfill(6)}
        for t in load_universe_targets(DEFAULT_FIELD):
            d = t.to_dict() if hasattr(t, "to_dict") else dict(t)
            cand = {str(d.get("company_dir") or ""), str(d.get("company") or ""), str(d.get("ticker") or "").zfill(6)}
            if keys & cand:
                return d
    except Exception:
        pass
    return {}


def _resolve_stock_code(company_dir: str | None, company: str | None, ticker: str | None = None) -> str | None:
    raw = str(ticker or "").strip()
    if raw:
        return raw.zfill(6) if raw.isdigit() else raw
    d = _target_from_universe(company_dir, company)
    tick = str(d.get("ticker") or "").strip()
    return tick.zfill(6) if tick.isdigit() else tick or None


def _resolve_market(company_dir: str | None, company: str | None, ticker: str | None = None, market: str | None = None) -> str:
    raw = str(market or "").strip().upper()
    if raw in {"KOSPI", "KOSDAQ"}:
        return raw
    d = _target_from_universe(company_dir, company, ticker)
    m = str(d.get("market") or "").strip().upper()
    return m if m in {"KOSPI", "KOSDAQ"} else "KOSPI"


def _yahoo_symbol(ticker: str, market: str) -> str:
    suffix = ".KS" if str(market).upper() == "KOSPI" else ".KQ"
    t = str(ticker or "").strip()
    if not t:
        return ""
    if "." in t:
        return t
    return f"{t.zfill(6)}{suffix}"


def _benchmark_symbol(market: str) -> str:
    return "^KS11" if str(market).upper() == "KOSPI" else "^KQ11"


def _normalize_columns(df: "pd.DataFrame") -> "pd.DataFrame":
    import pandas as pd

    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = [str(c[0] if isinstance(c, tuple) else c) for c in out.columns]

    def key(col: Any) -> str:
        return re.sub(r"[^0-9a-z가-힣]+", "", str(col).strip().lower())

    aliases = {
        "date": {"date", "날짜", "일자"},
        "open": {"open", "시가"},
        "high": {"high", "고가"},
        "low": {"low", "저가"},
        "close": {"close", "종가"},
        "adj_close": {"adjclose", "adj_close", "adj close", "수정종가"},
        "volume": {"volume", "거래량", "vol"},
        "trading_value": {"tradingvalue", "거래대금", "거래금액", "amount", "value"},
        "market_cap": {"marketcap", "market_cap", "시가총액", "mktcap"},
        "shares_outstanding": {"sharesoutstanding", "shares_outstanding", "상장주식수", "listedshares"},
        "foreign_net_buy": {"foreignnetbuy", "foreign_net_buy", "외국인순매수"},
        "inst_net_buy": {"instnetbuy", "inst_net_buy", "기관순매수"},
    }
    rename: dict[Any, str] = {}
    normalized_aliases = {target: {key(v) for v in vals} for target, vals in aliases.items()}
    for col in out.columns:
        k = key(col)
        for target, vals in normalized_aliases.items():
            if k in vals:
                rename[col] = target
                break
    out = out.rename(columns=rename)

    if "date" not in out.columns:
        if out.index is not None:
            out = out.reset_index().rename(columns={"index": "date"})
        else:
            out["date"] = pd.NaT
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    for col in ["open", "high", "low", "close", "adj_close", "volume", "trading_value", "market_cap", "shares_outstanding", "foreign_net_buy", "inst_net_buy"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    if "adj_close" not in out.columns or not out["adj_close"].notna().any():
        out["adj_close"] = out["close"] if "close" in out.columns else pd.NA
    if "trading_value" not in out.columns or not out["trading_value"].notna().any():
        if {"close", "volume"}.issubset(out.columns):
            out["trading_value"] = out["close"] * out["volume"]
            out["trading_value_source"] = "computed_close_x_volume_proxy"
    elif "trading_value_source" not in out.columns:
        out["trading_value_source"] = "provider_or_local_trading_value"
    out = out.dropna(subset=["date"]).sort_values("date").drop_duplicates(subset=["date"], keep="last")
    return out.reset_index(drop=True)


def _read_csv_any(path: Path) -> "pd.DataFrame":
    import pandas as pd
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
        except Exception:
            return pd.DataFrame()
    return pd.DataFrame()


def _local_price_candidates(company_dir: str, company: str, field: str) -> list[Path]:
    root = company_root(company_dir, field=field, create=True)
    cname = root.name
    return [
        root / "market" / "intake" / "market_price_timeseries.csv",
        root / "liquidity" / "intake" / "liquidity_daily_ohlcv.csv",
        root / "finance" / f"{cname}_주식.csv",
        root / "finance" / "intake" / f"{cname}_주식.csv",
        root / "valuation" / "intake" / "valuation_price_history.csv",
        root / "valuation" / "intake" / f"{cname}_밸류에이션_시장.csv",
    ]


def _fetch_yfinance(symbol: str, benchmark: str, start_iso: str, end_iso: str | None) -> tuple["pd.DataFrame", "pd.DataFrame", list[str]]:
    import pandas as pd
    errors: list[str] = []
    try:
        import yfinance as yf  # type: ignore
    except ImportError:
        return pd.DataFrame(), pd.DataFrame(), ["yfinance not installed"]
    try:
        print(f"[market-price] yfinance 수집: ticker={symbol} | benchmark={benchmark} | start={start_iso}")
        stock = yf.download(symbol, start=start_iso, end=end_iso, auto_adjust=False, progress=True, threads=False)
        bench = yf.download(benchmark, start=start_iso, end=end_iso, auto_adjust=False, progress=True, threads=False)
        stock = _normalize_columns(stock)
        bench = _normalize_columns(bench)
        if stock.empty:
            errors.append(f"yfinance stock empty: {symbol}")
        if bench.empty:
            errors.append(f"yfinance benchmark empty: {benchmark}")
        return stock, bench, errors
    except Exception as exc:
        return pd.DataFrame(), pd.DataFrame(), [f"yfinance failed: {exc}"]


def _load_local_price(company_dir: str, company: str, field: str) -> tuple["pd.DataFrame", str, list[str]]:
    import pandas as pd
    errors: list[str] = []
    for path in _local_price_candidates(company_dir, company, field):
        if not path.exists():
            continue
        df = _read_csv_any(path)
        df = _normalize_columns(df)
        if not df.empty and "close" in df.columns:
            print(f"[market-price] local fallback 로드 성공: {_fmt_path(path)} ({len(df)}행)")
            return df, str(path), errors
        errors.append(f"local file unreadable or no close: {path}")
    return pd.DataFrame(), "", errors


def _add_price_metrics(df: "pd.DataFrame", bench: "pd.DataFrame | None" = None) -> "pd.DataFrame":
    import pandas as pd
    out = df.copy()
    if out.empty:
        return out
    out["daily_return"] = pd.to_numeric(out["adj_close"], errors="coerce").pct_change()
    out["cum_return"] = (1 + out["daily_return"].fillna(0)).cumprod() - 1
    out["ma20"] = out["close"].rolling(20, min_periods=5).mean()
    out["ma60"] = out["close"].rolling(60, min_periods=20).mean()
    out["ma120"] = out["close"].rolling(120, min_periods=40).mean()
    out["ma20_gap"] = out["close"] / out["ma20"] - 1
    out["ma60_gap"] = out["close"] / out["ma60"] - 1
    out["trading_value_ma20"] = out["trading_value"].rolling(20, min_periods=5).mean() if "trading_value" in out.columns else pd.NA
    out["trading_value_ma60"] = out["trading_value"].rolling(60, min_periods=20).mean() if "trading_value" in out.columns else pd.NA
    out["rolling_high_52w"] = out["close"].rolling(252, min_periods=60).max()
    out["rolling_low_52w"] = out["close"].rolling(252, min_periods=60).min()
    out["price_to_52w_high"] = out["close"] / out["rolling_high_52w"] - 1
    out["price_to_52w_low"] = out["close"] / out["rolling_low_52w"] - 1
    for label, days in WINDOWS.items():
        out[f"return_{label}"] = out["adj_close"] / out["adj_close"].shift(days) - 1
    if bench is not None and not bench.empty:
        b = bench[["date", "adj_close"]].copy()
        b["benchmark_return"] = pd.to_numeric(b["adj_close"], errors="coerce").pct_change()
        b = b.rename(columns={"adj_close": "benchmark_adj_close"})
        out = out.merge(b[["date", "benchmark_adj_close", "benchmark_return"]], on="date", how="left")
        for label, days in WINDOWS.items():
            out[f"benchmark_return_{label}"] = out["benchmark_adj_close"] / out["benchmark_adj_close"].shift(days) - 1
            out[f"relative_return_vs_benchmark_{label}"] = out[f"return_{label}"] - out[f"benchmark_return_{label}"]
        # rolling beta/correlation proxy
        cov = out["daily_return"].rolling(120, min_periods=40).cov(out["benchmark_return"])
        var = out["benchmark_return"].rolling(120, min_periods=40).var()
        out["beta_120d"] = cov / var
        out["corr_120d"] = out["daily_return"].rolling(120, min_periods=40).corr(out["benchmark_return"])
    return out


def _metric(rows: list[dict[str, Any]], name: str, value: Any, unit: str, formula: str, source: str, note: str = "") -> None:
    v = _safe_float(value)
    rows.append({
        "metric": name,
        "value": v if v is not None else "NO_OFFICIAL_VALUE",
        "unit": unit,
        "formula": formula,
        "source_status": "OK" if v is not None else "NO_OFFICIAL_VALUE",
        "source": source,
        "note": note,
    })


def _build_metrics(df: "pd.DataFrame", *, source: str, benchmark_symbol: str) -> tuple["pd.DataFrame", dict[str, Any]]:
    import pandas as pd
    rows: list[dict[str, Any]] = []
    snapshot: dict[str, Any] = {}
    if df.empty:
        _metric(rows, "price_history_rows", 0, "rows", "count(market_price_timeseries)", source, "price series unavailable")
        return pd.DataFrame(rows), {"price_history_rows": 0}
    last = df.iloc[-1]
    close = _safe_float(last.get("close"))
    snapshot.update({
        "as_of_date": str(last.get("date"))[:10],
        "last_close": close,
        "price_history_rows": int(len(df)),
        "source": source,
        "benchmark_symbol": benchmark_symbol,
    })
    _metric(rows, "last_close", close, "KRW/share", "latest close", source)
    _metric(rows, "price_history_rows", len(df), "rows", "count(market_price_timeseries)", source)
    for label in WINDOWS:
        _metric(rows, f"return_{label}", last.get(f"return_{label}"), "decimal_return", f"adj_close_t / adj_close_t-{WINDOWS[label]} - 1", source)
        _metric(rows, f"relative_return_vs_benchmark_{label}", last.get(f"relative_return_vs_benchmark_{label}"), "decimal_return", f"return_{label} - benchmark_return_{label}", source)
        snapshot[f"return_{label}"] = _round(last.get(f"return_{label}"))
        snapshot[f"relative_return_vs_benchmark_{label}"] = _round(last.get(f"relative_return_vs_benchmark_{label}"))
    _metric(rows, "ma20_gap", last.get("ma20_gap"), "decimal", "close / ma20 - 1", source)
    _metric(rows, "ma60_gap", last.get("ma60_gap"), "decimal", "close / ma60 - 1", source)
    _metric(rows, "trading_value_ma20", last.get("trading_value_ma20"), "KRW/day", "20-day average trading value", source)
    _metric(rows, "trading_value_ma60", last.get("trading_value_ma60"), "KRW/day", "60-day average trading value", source)
    _metric(rows, "beta_120d", last.get("beta_120d"), "beta", "rolling_cov(stock, benchmark) / rolling_var(benchmark), 120d", source)
    _metric(rows, "corr_120d", last.get("corr_120d"), "correlation", "rolling_corr(stock, benchmark), 120d", source)
    _metric(rows, "price_to_52w_high", last.get("price_to_52w_high"), "decimal", "close / rolling_52w_high - 1", source)
    _metric(rows, "price_to_52w_low", last.get("price_to_52w_low"), "decimal", "close / rolling_52w_low - 1", source)
    snapshot.update({
        "ma20_gap": _round(last.get("ma20_gap")),
        "ma60_gap": _round(last.get("ma60_gap")),
        "trading_value_ma20": _round(last.get("trading_value_ma20")),
        "trading_value_ma60": _round(last.get("trading_value_ma60")),
        "beta_120d": _round(last.get("beta_120d")),
        "corr_120d": _round(last.get("corr_120d")),
        "price_to_52w_high": _round(last.get("price_to_52w_high")),
        "price_to_52w_low": _round(last.get("price_to_52w_low")),
    })
    return pd.DataFrame(rows), snapshot


def _write_attention_placeholder(path: Path, *, company: str, skip_network: bool, errors: list[str]) -> None:
    import pandas as pd
    status = "SKIPPED_NETWORK_DISABLED" if skip_network else "OPTIONAL_SOURCE_NOT_COLLECTED"
    row = {
        "company": company,
        "event_date": _now()[:10],
        "event_type": "market_attention_optional_source",
        "headline": status,
        "source": "news/gdelt/search optional; not required for core market intake",
        "source_status": status,
        "note": "; ".join(errors[:3]) if errors else "Core market intake uses price/benchmark series; attention can be backfilled later.",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([row]).to_csv(path, index=False, encoding="utf-8-sig")


def run_market_intake(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD,
    ticker: str | None = None,
    market: str | None = None,
    start_date: str = DEFAULT_START_DATE,
    end_date: str | None = None,
    skip_network: bool = False,
) -> dict[str, Any]:
    import pandas as pd

    field = normalize_field_name(field, DEFAULT_FIELD)
    stock_code = _resolve_stock_code(company_dir, company, ticker)
    market_name = _resolve_market(company_dir, company, stock_code, market)
    root = company_root(company_dir, field=field, create=True)
    output_dir = company_agent_dir(company_dir, AGENT_NAME, create=True)
    intake_dir = output_dir / "intake"
    intake_dir.mkdir(parents=True, exist_ok=True)
    start = _iso_to_yyyymmdd(start_date, DEFAULT_START_DATE)
    end = _iso_to_yyyymmdd(end_date, _today_yyyymmdd()) if end_date else None
    start_iso = _yyyymmdd_to_iso(start)
    end_iso = _yyyymmdd_to_iso(end) if end else None
    symbol = _yahoo_symbol(stock_code or "", market_name)
    benchmark = _benchmark_symbol(market_name)

    print(f"[Market Intake] 시작: {company} ({stock_code or 'NO_TICKER'}) / {company_dir}")
    router, router_path = _load_router_bridge(company_dir, field)
    print(f"[Market Intake] upstream router: {'FOUND' if router else 'MISSING'} / {_fmt_path(router_path)}")
    print(f"[Market Intake] output_dir={_fmt_path(output_dir)}")
    print(f"[Market Intake] skip_network={skip_network}, start={start_iso}, end={end_iso or 'today'}")
    print("[market-price] 초기 수집 시작")
    print(f"[market-price] {company} | ticker={symbol or stock_code or 'NO_TICKER'} | benchmark={benchmark} | start={start_iso}")

    errors: list[str] = []
    source = ""
    df = pd.DataFrame()
    bench = pd.DataFrame()
    if not skip_network and symbol:
        df, bench, errs = _fetch_yfinance(symbol, benchmark, start_iso, end_iso)
        errors.extend(errs)
        source = "yfinance_download" if not df.empty else ""
    else:
        errors.append("network disabled or ticker missing")

    if df.empty:
        local_df, local_source, local_errors = _load_local_price(company_dir, company, field)
        errors.extend(local_errors)
        if not local_df.empty:
            df = local_df
            source = f"local_fallback:{Path(local_source).name}"

    status = "OK" if not df.empty else ("SKIPPED_NETWORK_DISABLED" if skip_network else "PARTIAL_NO_PRICE_DATA")
    if not df.empty:
        df = _add_price_metrics(df, bench)
        df["company"] = company
        df["stock_code"] = stock_code or "NO_TICKER"
        df["ticker"] = symbol or stock_code or "NO_TICKER"
        df["market"] = market_name
        df["source"] = source or "local_or_provider"
        # Keep stable column order where possible.
        first_cols = ["company", "stock_code", "ticker", "market", "date", "open", "high", "low", "close", "adj_close", "volume", "trading_value", "market_cap", "shares_outstanding"]
        cols = [c for c in first_cols if c in df.columns] + [c for c in df.columns if c not in first_cols]
        df = df[cols]
    else:
        df = pd.DataFrame([{
            "company": company,
            "stock_code": stock_code or "NO_TICKER",
            "ticker": symbol or stock_code or "NO_TICKER",
            "market": market_name,
            "date": _now()[:10],
            "source": "NO_PRICE_DATA",
            "source_status": status,
            "note": "; ".join(errors[:5]) or "No official/local price source available",
        }])

    price_path = intake_dir / "market_price_timeseries.csv"
    df.to_csv(price_path, index=False, encoding="utf-8-sig")
    print(f"[market-price] 저장 완료: {_fmt_path(price_path)}")
    try:
        print(df.tail(5))
        print(f"[{min(5, len(df))} rows x {len(df.columns)} columns]")
    except Exception:
        pass

    metrics_df, snapshot = _build_metrics(df, source=source or status, benchmark_symbol=benchmark)
    metrics_path = intake_dir / "market_metrics.csv"
    metrics_df.to_csv(metrics_path, index=False, encoding="utf-8-sig")
    print(f"[market-metrics] 저장 완료: {_fmt_path(metrics_path)}")
    try:
        print(metrics_df.tail(5))
        print(f"[{min(5, len(metrics_df))} rows x {len(metrics_df.columns)} columns]")
    except Exception:
        pass

    attention_path = intake_dir / "market_attention_events.csv"
    _write_attention_placeholder(attention_path, company=company, skip_network=skip_network, errors=errors)

    normalized = {
        "company": {"name": company, "company_dir": company_dir, "stock_code": stock_code, "ticker": symbol, "market": market_name, "field": field},
        "snapshot": snapshot,
        "market_signal_inputs": {
            "price_momentum": {k: snapshot.get(k) for k in ["return_1m", "return_3m", "return_6m", "return_12m"]},
            "benchmark_relative": {k: snapshot.get(k) for k in ["relative_return_vs_benchmark_1m", "relative_return_vs_benchmark_3m", "relative_return_vs_benchmark_6m", "relative_return_vs_benchmark_12m"]},
            "market_liquidity_proxy": {k: snapshot.get(k) for k in ["trading_value_ma20", "trading_value_ma60"]},
            "market_sensitivity_proxy": {k: snapshot.get(k) for k in ["beta_120d", "corr_120d"]},
        },
        "mna_exit_market_proxy": {
            "mna_possibility_inputs_owned_by_market": [
                "market_cap", "trading_value_ma20", "price_momentum", "benchmark_relative_return", "market_attention_optional_source",
            ],
            "calculation_policy": "Market Intake only collects marketability and reaction proxies. Exit multiple/fair value are handled by Valuation Intake; final recoverability is decided by Auditor/Chair.",
        },
    }
    source_map = {
        "primary_price_source": source or status,
        "benchmark_symbol": benchmark,
        "local_fallback_candidates": [str(p) for p in _local_price_candidates(company_dir, company, field)],
        "errors_or_warnings": errors,
        "data_ownership": DATA_OWNERSHIP,
    }
    bundle = {
        "intake": INTAKE_NAME,
        "company": normalized["company"],
        "created_at": _now(),
        "status": status,
        "normalized": normalized,
        "source_map": source_map,
    }

    normalized_path = intake_dir / "market_normalized.json"
    source_map_path = intake_dir / "market_source_map.json"
    bundle_path = intake_dir / "market_intake_bundle.json"
    _write_json(normalized_path, normalized)
    _write_json(source_map_path, source_map)
    _write_json(bundle_path, bundle)

    manifest = {
        "intake": INTAKE_NAME,
        "agent": AGENT_NAME,
        "status": status,
        "created_at": _now(),
        "company": normalized["company"],
        "collection_range": {"start": start_iso, "end": end_iso or _now()[:10]},
        "counts": {
            "price_rows": int(len(df)),
            "metric_rows": int(len(metrics_df)),
            "attention_event_rows": 1,
            "warnings": len(errors),
        },
        "output_files": {
            "market_price_timeseries_csv": str(price_path),
            "market_metrics_csv": str(metrics_path),
            "market_attention_events_csv": str(attention_path),
            "market_normalized_json": str(normalized_path),
            "market_source_map_json": str(source_map_path),
            "market_intake_bundle_json": str(bundle_path),
            "manifest_json": str(intake_dir / "market_intake_manifest.json"),
        },
        "upstream_jb_affiliate_router": {
            "status": "FOUND" if router else "MISSING",
            "path": str(router_path),
            "primary_role": (router or {}).get("primary_role") or (router or {}).get("routing", {}).get("primary_role"),
            "primary_affiliates": (router or {}).get("primary_affiliates") or (router or {}).get("routing", {}).get("primary_affiliates"),
        },
        "market_router_bridge": {
            "uses_router_for_affiliate_context": True,
            "market_output_is_final_decision": False,
            "use_in_auditor_step_3_domain_logic": True,
            "use_in_auditor_step_4_dma_reconciliation": True,
        },
        "decision_label_scope": NO_DECISION_SCOPE,
        "data_ownership": DATA_OWNERSHIP,
        "source_policy": {
            "priority": ["yfinance market data", "local finance/liquidity/valuation CSV fallback"],
            "no_investment_recommendation": True,
            "approval_labels_reserved_for": ["auditor", "chair"],
        },
        "warnings": errors,
    }
    manifest_path = intake_dir / "market_intake_manifest.json"
    _write_json(manifest_path, manifest)
    md_path = intake_dir / "market_intake_summary.md"
    md_path.write_text(
        "\n".join([
            f"# Market Intake - {company}",
            "",
            f"- status: {status}",
            f"- stock_code: {stock_code or 'NO_TICKER'}",
            f"- market: {market_name}",
            f"- price_rows: {len(df)}",
            f"- source: {source or status}",
            f"- router: {'FOUND' if router else 'MISSING'}",
            "- decision_label_scope: market evidence only; final approval labels are reserved for Auditor/Chair.",
        ]),
        encoding="utf-8",
    )
    manifest["output_files"]["market_intake_summary_md"] = str(md_path)
    _write_json(manifest_path, manifest)
    print(f"[Market Intake] manifest 저장: {_fmt_path(manifest_path)}")
    print(f"[Market Intake] status: {status}")
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run Market Intake for one company.")
    p.add_argument("--company-dir", required=True)
    p.add_argument("--company", required=True)
    p.add_argument("--field", default=DEFAULT_FIELD)
    p.add_argument("--ticker", default=None)
    p.add_argument("--market", default=None)
    p.add_argument("--start-date", default=DEFAULT_START_DATE)
    p.add_argument("--end-date", default=None)
    p.add_argument("--skip-network", action="store_true")
    args = p.parse_args(argv)
    run_market_intake(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        ticker=args.ticker,
        market=args.market,
        start_date=args.start_date,
        end_date=args.end_date,
        skip_network=args.skip_network,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
