# -*- coding: utf-8 -*-
from __future__ import annotations

"""Liquidity Intake Runner.

This module collects only the data required by Liquidity Intake. It does not
restore old generated CSVs; it regenerates outputs under
``data/<field>/<company>/liquidity/intake``.

Source priority
---------------
1. KRX via ``pykrx`` when available.
2. yfinance daily OHLCV fallback.
3. Existing Finance Intake stock CSV for shares_outstanding / market_cap bridge.

The intake intentionally does not make final approve/conditional/defer/reject
judgements. Those labels are reserved for Auditor/Chair.
"""

import argparse
import json
import math
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Sequence

try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    pass

from common.data_paths import company_agent_dir, company_root, normalize_field_name

AGENT_NAME = "liquidity"
INTAKE_NAME = "liquidity_intake"
DISPLAY_NAME = "Liquidity"
DEFAULT_FIELD = "반도체"
DEFAULT_START_DATE = os.getenv("LIQUIDITY_START_DATE", "20210101")
DEFAULT_PARTICIPATION_RATE = float(os.getenv("LIQUIDITY_PARTICIPATION_RATE", "0.05"))

DATA_OWNERSHIP = [
    "일평균 거래대금 20/60/120일, 거래량, 회전율",
    "시가총액, 상장주식수, 변동성, MDD, 베타",
    "포트폴리오 편입 가능 금액 = ADV × participation_rate",
    "스프레드 대체지표((high-low)/close), Amihud, zero-return/zero-volume proxy",
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _clean_yyyymmdd(value: str | None, default: str) -> str:
    raw = str(value or "").strip().replace("-", "").replace(".", "").replace("/", "")
    return raw if raw.isdigit() and len(raw) == 8 else default


def _yyyymmdd_to_iso(value: str) -> str:
    v = _clean_yyyymmdd(value, datetime.today().strftime("%Y%m%d"))
    return f"{v[:4]}-{v[4:6]}-{v[6:8]}"


def _safe_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        x = float(value)
        if math.isnan(x) or math.isinf(x):
            return None
        return x
    except Exception:
        return None


def _safe_int(value: Any) -> int | None:
    x = _safe_float(value)
    return int(x) if x is not None else None


def _fmt_path(path: Path) -> str:
    try:
        return str(path.resolve())
    except Exception:
        return str(path)


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            return None


def _load_router_bridge(company_dir: str, field: str) -> tuple[dict[str, Any] | None, Path]:
    root = company_root(company_dir, field=field, create=True)
    path = root / "jb_affiliate_router" / "jb_affiliate_routing_context.json"
    return _read_json(path), path


def _resolve_stock_code(company_dir: str | None, company: str | None, ticker: str | None = None) -> str | None:
    raw = str(ticker or "").strip()
    if raw:
        return raw.zfill(6) if raw.isdigit() else raw
    try:
        from common.universe_targets import load_universe_targets  # type: ignore
        targets = load_universe_targets("반도체")
        keys = {str(company_dir or "").strip(), str(company or "").strip()}
        for t in targets:
            d = t.to_dict() if hasattr(t, "to_dict") else dict(t)
            if d.get("company_dir") in keys or d.get("company") in keys:
                tick = str(d.get("ticker") or "").strip()
                if tick:
                    return tick.zfill(6)
    except Exception:
        pass
    try:
        from common.data_paths import KNOWN_COMPANY_NAME_TO_DIR  # type: ignore
        # reverse lookup is not guaranteed to contain ticker, so fall through
        _ = KNOWN_COMPANY_NAME_TO_DIR
    except Exception:
        pass
    return None


def _resolve_market(company_dir: str | None, company: str | None, ticker: str | None = None, market: str | None = None) -> str:
    raw = str(market or "").strip().upper()
    if raw in {"KOSPI", "KOSDAQ"}:
        return raw
    try:
        from common.universe_targets import load_universe_targets  # type: ignore
        targets = load_universe_targets("반도체")
        keys = {str(company_dir or "").strip(), str(company or "").strip(), str(ticker or "").strip()}
        for t in targets:
            d = t.to_dict() if hasattr(t, "to_dict") else dict(t)
            if d.get("company_dir") in keys or d.get("company") in keys or d.get("ticker") in keys:
                m = str(d.get("market") or "").upper()
                if m in {"KOSPI", "KOSDAQ"}:
                    return m
    except Exception:
        pass
    return "KOSPI"


def _normalize_columns(df: "pd.DataFrame") -> "pd.DataFrame":
    import pandas as pd

    def key(col: Any) -> str:
        return str(col).strip().lower().replace(" ", "").replace("_", "").replace("-", "").replace("(", "").replace(")", "")

    aliases = {
        "open": {"시가", "open"},
        "high": {"고가", "high"},
        "low": {"저가", "low"},
        "close": {"종가", "close", "adjclose", "adj_close"},
        "volume": {"거래량", "volume", "vol"},
        "trading_value": {"거래대금", "거래금액", "tradingvalue", "value", "amount"},
        "market_cap": {"시가총액", "marketcap", "market_cap", "mktcap"},
        "shares_outstanding": {"상장주식수", "sharesoutstanding", "shares_outstanding", "listedshares"},
    }
    rename: dict[Any, str] = {}
    for col in df.columns:
        k = key(col)
        for target, vals in aliases.items():
            if k in {key(v) for v in vals}:
                rename[col] = target
                break
    out = df.rename(columns=rename).copy()
    for col in ["open", "high", "low", "close", "volume", "trading_value", "market_cap", "shares_outstanding"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    if "trading_value" not in out.columns or not out["trading_value"].notna().any():
        if {"close", "volume"}.issubset(set(out.columns)):
            out["trading_value"] = out["close"] * out["volume"]
            out["trading_value_source"] = "computed_close_x_volume_proxy"
    elif "trading_value_source" not in out.columns:
        out["trading_value_source"] = "official_or_provider_trading_value"
    return out


def _fetch_pykrx(ticker: str, market: str, start: str, end: str) -> tuple["pd.DataFrame | None", "pd.DataFrame | None", str, list[str]]:
    errors: list[str] = []
    try:
        import pandas as pd
        from pykrx import stock as krx  # type: ignore
        df = krx.get_market_ohlcv_by_date(start, end, ticker)
        cap = krx.get_market_cap_by_date(start, end, ticker)
        if df is None or df.empty:
            errors.append("pykrx OHLCV empty")
            return None, None, "pykrx", errors
        df = _normalize_columns(df)
        if cap is not None and not cap.empty:
            cap2 = _normalize_columns(cap)
            for col in ["market_cap", "shares_outstanding"]:
                if col in cap2.columns:
                    df[col] = cap2[col]
        df.index = pd.to_datetime(df.index)
        idx_code = "1001" if market == "KOSPI" else "2001"
        idx = krx.get_index_ohlcv_by_date(start, end, idx_code)
        if idx is not None and not idx.empty:
            idx = _normalize_columns(idx)
            idx.index = pd.to_datetime(idx.index)
            if "close" in idx.columns:
                idx = idx[["close"]]
        else:
            idx = None
            errors.append("pykrx market index empty")
        return df.sort_index(), idx, "pykrx_krx", errors
    except ImportError:
        errors.append("pykrx not installed")
    except Exception as exc:
        errors.append(f"pykrx failed: {exc}")
    return None, None, "pykrx", errors


def _yf_symbol(ticker: str, market: str) -> str:
    suffix = ".KS" if market == "KOSPI" else ".KQ"
    if ticker.endswith((".KS", ".KQ")):
        return ticker
    return f"{ticker}{suffix}"


def _flatten_yf(df: "pd.DataFrame") -> "pd.DataFrame":
    if hasattr(df.columns, "nlevels") and getattr(df.columns, "nlevels", 1) > 1:
        df.columns = [str(c[0]) for c in df.columns]
    return df


def _fetch_yfinance(ticker: str, market: str, start: str, end: str) -> tuple["pd.DataFrame | None", "pd.DataFrame | None", str, list[str]]:
    errors: list[str] = []
    try:
        import pandas as pd
        import yfinance as yf  # type: ignore
        symbol = _yf_symbol(ticker, market)
        start_iso = _yyyymmdd_to_iso(start)
        # yfinance end is exclusive; add one day for current end date
        end_dt = datetime.strptime(_clean_yyyymmdd(end, datetime.today().strftime("%Y%m%d")), "%Y%m%d") + timedelta(days=1)
        end_iso = end_dt.strftime("%Y-%m-%d")
        print(f"[liquidity-stock] {symbol} | start={start_iso} | end={end_iso}")
        df = yf.download(symbol, start=start_iso, end=end_iso, auto_adjust=False, progress=True, threads=False)
        if df is None or df.empty:
            errors.append("yfinance OHLCV empty")
            return None, None, "yfinance", errors
        df = _flatten_yf(df)
        df = df.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close", "Adj Close": "adj_close", "Volume": "volume"})
        df = _normalize_columns(df)
        df.index = pd.to_datetime(df.index)
        # Index fallback for beta
        idx_symbol = "^KS11" if market == "KOSPI" else "^KQ11"
        idx = yf.download(idx_symbol, start=start_iso, end=end_iso, auto_adjust=False, progress=False, threads=False)
        if idx is not None and not idx.empty:
            idx = _flatten_yf(idx)
            idx = idx.rename(columns={"Close": "close", "Adj Close": "adj_close"})
            idx = _normalize_columns(idx)
            idx.index = pd.to_datetime(idx.index)
            if "close" in idx.columns:
                idx = idx[["close"]]
        else:
            idx = None
            errors.append("yfinance market index empty")
        return df.sort_index(), idx, "yfinance", errors
    except ImportError:
        errors.append("yfinance not installed")
    except Exception as exc:
        errors.append(f"yfinance failed: {exc}")
    return None, None, "yfinance", errors


def _finance_stock_csv(company_dir: str, company: str, field: str) -> Path:
    return company_root(company_dir, field=field, create=True) / "finance" / f"{company}_주식.csv"


def _merge_finance_fallback(df: "pd.DataFrame", company_dir: str, company: str, field: str) -> tuple["pd.DataFrame", dict[str, Any]]:
    import pandas as pd
    meta: dict[str, Any] = {"used": False, "path": "", "columns_used": []}
    path = _finance_stock_csv(company_dir, company, field)
    if not path.exists():
        return df, meta
    try:
        fin = pd.read_csv(path, encoding="utf-8-sig")
    except Exception:
        try:
            fin = pd.read_csv(path, encoding="cp949")
        except Exception:
            return df, meta
    if fin.empty:
        return df, meta
    # Accept either date column or index-like first column.
    date_col = None
    for c in fin.columns:
        if str(c).lower() in {"date", "datetime", "일자"}:
            date_col = c
            break
    if date_col is None:
        date_col = fin.columns[0]
    try:
        fin["__date"] = pd.to_datetime(fin[date_col]).dt.normalize()
    except Exception:
        return df, meta
    out = df.copy()
    out["__date"] = pd.to_datetime(out.index).normalize()
    use_cols = [c for c in ["market_cap", "shares_outstanding", "foreign_holding_pct"] if c in fin.columns]
    if not use_cols:
        return df, meta
    fin2 = fin[["__date", *use_cols]].drop_duplicates("__date", keep="last")
    out = out.merge(fin2, on="__date", how="left", suffixes=("", "_finance"))
    out.index = df.index
    out = out.drop(columns=["__date"], errors="ignore")
    for c in use_cols:
        fc = f"{c}_finance"
        if fc in out.columns:
            if c in out.columns:
                out[c] = out[c].combine_first(out[fc])
            else:
                out[c] = out[fc]
            out = out.drop(columns=[fc])
            meta["columns_used"].append(c)
    meta.update({"used": bool(meta["columns_used"]), "path": _fmt_path(path)})
    return out, meta


def _compute_metrics(df: "pd.DataFrame", market_df: "pd.DataFrame | None", participation_rate: float) -> tuple[dict[str, Any], "pd.DataFrame"]:
    import numpy as np
    import pandas as pd
    out = df.copy()
    for col in ["open", "high", "low", "close", "volume", "trading_value", "market_cap", "shares_outstanding"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    if "trading_value" not in out.columns and {"close", "volume"}.issubset(out.columns):
        out["trading_value"] = out["close"] * out["volume"]
        out["trading_value_source"] = "computed_close_x_volume_proxy"
    close = out["close"] if "close" in out.columns else pd.Series(dtype="float64")
    volume = out["volume"] if "volume" in out.columns else pd.Series(dtype="float64")
    tv = out["trading_value"] if "trading_value" in out.columns else pd.Series(dtype="float64")
    ret = close.pct_change(fill_method=None)
    log_ret = np.log(close / close.shift(1)).replace([np.inf, -np.inf], np.nan)
    out["return_1d"] = ret
    out["trading_value_ma20"] = tv.rolling(20, min_periods=1).mean()
    out["trading_value_ma60"] = tv.rolling(60, min_periods=1).mean()
    out["volume_ma20"] = volume.rolling(20, min_periods=1).mean()
    out["volume_ma60"] = volume.rolling(60, min_periods=1).mean()
    if {"high", "low", "close"}.issubset(out.columns):
        out["hlc_spread_proxy"] = ((out["high"] - out["low"]) / out["close"].replace(0, np.nan)).replace([np.inf, -np.inf], np.nan)
    if "shares_outstanding" in out.columns:
        out["turnover_ratio"] = (volume / out["shares_outstanding"].replace(0, np.nan)).replace([np.inf, -np.inf], np.nan)
    out["zero_return_flag"] = ret.fillna(0).eq(0)
    out["zero_volume_flag"] = volume.fillna(0).eq(0)
    out["amihud_illiq"] = (ret.abs() / (tv / 1_000_000_000).replace(0, np.nan)).replace([np.inf, -np.inf], np.nan)

    def tail_mean(s: Any, n: int) -> float | None:
        try:
            x = pd.to_numeric(s, errors="coerce").dropna().tail(n)
            return float(x.mean()) if len(x) > 0 else None
        except Exception:
            return None

    def tail_std_ann(s: Any, n: int) -> float | None:
        try:
            x = pd.to_numeric(s, errors="coerce").dropna().tail(n)
            return float(x.std() * np.sqrt(252)) if len(x) >= 2 else None
        except Exception:
            return None

    def tail_ratio_bool(s: Any, n: int) -> float | None:
        try:
            x = s.dropna().tail(n)
            return float(x.astype(bool).sum() / len(x)) if len(x) > 0 else None
        except Exception:
            return None

    metrics: dict[str, Any] = {}
    metrics["daily_record_count"] = int(len(out))
    metrics["latest_trade_date"] = str(out.index[-1].date()) if len(out) else None
    metrics["latest_close"] = _safe_float(close.dropna().iloc[-1]) if close.dropna().size else None
    metrics["latest_volume"] = _safe_int(volume.dropna().iloc[-1]) if volume.dropna().size else None
    metrics["latest_trading_value_krw"] = _safe_float(tv.dropna().iloc[-1]) if tv.dropna().size else None
    metrics["adv_20d_krw"] = tail_mean(tv, 20)
    metrics["adv_60d_krw"] = tail_mean(tv, 60)
    metrics["adv_120d_krw"] = tail_mean(tv, 120)
    metrics["avg_volume_20d"] = tail_mean(volume, 20)
    metrics["avg_volume_60d"] = tail_mean(volume, 60)
    metrics["volatility_20d"] = tail_std_ann(log_ret, 20)
    metrics["volatility_60d"] = tail_std_ann(log_ret, 60)
    metrics["volatility_120d"] = tail_std_ann(log_ret, 120)
    if len(close.dropna()) > 1:
        wealth = (1 + ret.fillna(0)).cumprod()
        dd = (wealth / wealth.cummax()) - 1
        metrics["mdd_1y"] = _safe_float(dd.dropna().tail(252).min())
    else:
        metrics["mdd_1y"] = None
    metrics["latest_market_cap_krw"] = _safe_float(out["market_cap"].dropna().iloc[-1]) if "market_cap" in out.columns and out["market_cap"].dropna().size else None
    metrics["latest_shares_outstanding"] = _safe_int(out["shares_outstanding"].dropna().iloc[-1]) if "shares_outstanding" in out.columns and out["shares_outstanding"].dropna().size else None
    metrics["turnover_20d"] = tail_mean(out.get("turnover_ratio", pd.Series(dtype="float64")), 20)
    metrics["hlc_spread_proxy_20d"] = tail_mean(out.get("hlc_spread_proxy", pd.Series(dtype="float64")), 20)
    metrics["zero_return_ratio_20d"] = tail_ratio_bool(out.get("zero_return_flag", pd.Series(dtype="bool")), 20)
    metrics["zero_volume_ratio_20d"] = tail_ratio_bool(out.get("zero_volume_flag", pd.Series(dtype="bool")), 20)
    metrics["amihud_20d"] = tail_mean(out.get("amihud_illiq", pd.Series(dtype="float64")), 20)
    metrics["participation_rate"] = float(participation_rate)
    metrics["position_capacity_20d_krw"] = _safe_float(metrics["adv_20d_krw"] * participation_rate) if metrics.get("adv_20d_krw") is not None else None
    metrics["position_capacity_60d_krw"] = _safe_float(metrics["adv_60d_krw"] * participation_rate) if metrics.get("adv_60d_krw") is not None else None
    metrics["capacity_to_market_cap"] = _safe_float(metrics["position_capacity_20d_krw"] / metrics["latest_market_cap_krw"]) if metrics.get("position_capacity_20d_krw") is not None and metrics.get("latest_market_cap_krw") else None
    # Beta
    beta = None
    if market_df is not None and not market_df.empty and "close" in market_df.columns and len(close.dropna()) > 30:
        try:
            s_ret = np.log(close / close.shift(1)).rename("s")
            m_ret = np.log(pd.to_numeric(market_df["close"], errors="coerce") / pd.to_numeric(market_df["close"], errors="coerce").shift(1)).rename("m")
            joined = pd.concat([s_ret, m_ret], axis=1).replace([np.inf, -np.inf], np.nan).dropna().tail(252)
            if len(joined) >= 30 and float(joined["m"].var()) != 0:
                beta = float(joined["s"].cov(joined["m"]) / joined["m"].var())
        except Exception:
            beta = None
    metrics["beta_1y"] = beta
    return metrics, out


def _write_metrics_csv(path: Path, metrics: dict[str, Any], source: str) -> None:
    import csv
    path.parent.mkdir(parents=True, exist_ok=True)
    definitions = {
        "adv_20d_krw": ("KRW", "mean(trading_value, last 20 trading days)"),
        "adv_60d_krw": ("KRW", "mean(trading_value, last 60 trading days)"),
        "position_capacity_20d_krw": ("KRW", "ADV20 × participation_rate"),
        "volatility_60d": ("annualized ratio", "std(log_return_1d, 60d) × sqrt(252)"),
        "mdd_1y": ("ratio", "min(cumulative return drawdown, trailing 252 trading days)"),
        "beta_1y": ("beta", "cov(stock_return, market_return) / var(market_return), trailing 252d"),
        "hlc_spread_proxy_20d": ("ratio", "mean((high-low)/close, last 20d)"),
        "amihud_20d": ("proxy", "mean(abs(return)/(trading_value/1bn KRW), last 20d)"),
    }
    cols = ["metric", "value", "unit", "formula", "source", "source_status"]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for key, value in metrics.items():
            unit, formula = definitions.get(key, ("", ""))
            w.writerow({
                "metric": key,
                "value": "" if value is None else value,
                "unit": unit,
                "formula": formula,
                "source": source,
                "source_status": "MISSING_SOURCE_VALUE" if value is None else "AVAILABLE",
            })


def _save_outputs(
    *, company_dir: str, company: str, field: str, ticker: str | None, market: str, source: str,
    raw: dict[str, Any], metrics: dict[str, Any], daily_df: "pd.DataFrame | None",
    validation_issues: list[str], router: dict[str, Any] | None, router_path: Path,
    finance_fallback: dict[str, Any], status: str,
) -> dict[str, Any]:
    import pandas as pd
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "liquidity_intake_manifest.json"
    raw_path = out_dir / "liquidity_raw.json"
    daily_path = out_dir / "liquidity_daily_ohlcv.csv"
    metrics_path = out_dir / "liquidity_metrics.csv"

    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    if daily_df is not None and not daily_df.empty:
        df = daily_df.copy()
        df.insert(0, "date", pd.to_datetime(df.index).strftime("%Y-%m-%d"))
        df.to_csv(daily_path, index=False, encoding="utf-8-sig")
        print(f"[liquidity-daily] 저장 완료: {_fmt_path(daily_path)}")
        print(df.tail(5))
        print(f"[5 rows x {len(df.columns)} columns]")
    _write_metrics_csv(metrics_path, metrics, source)
    print(f"[liquidity-metrics] 저장 완료: {_fmt_path(metrics_path)}")

    router_status = "FOUND" if router else "MISSING"
    primary_role = None
    primary_affiliates: list[Any] = []
    if isinstance(router, dict):
        primary_role = router.get("primary_role") or router.get("deal_role") or router.get("recommended_role")
        primary_affiliates = router.get("primary_affiliates") or router.get("recommended_affiliates") or []
        if not isinstance(primary_affiliates, list):
            primary_affiliates = [primary_affiliates]

    manifest = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "status": status,
        "created_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "ticker": ticker,
        "market": market,
        "collection_mode": source,
        "data_ownership": DATA_OWNERSHIP,
        "normalized": {
            "metrics": metrics,
            "data_quality": {
                "daily_record_count": metrics.get("daily_record_count", 0),
                "adv_available": metrics.get("adv_20d_krw") is not None,
                "beta_available": metrics.get("beta_1y") is not None,
                "market_cap_available": metrics.get("latest_market_cap_krw") is not None,
                "finance_fallback_used": bool(finance_fallback.get("used")),
                "validation_issues_count": len(validation_issues),
            },
        },
        "validation_issues": validation_issues,
        "upstream_jb_affiliate_router": {
            "status": router_status,
            "path": _fmt_path(router_path),
            "primary_role": primary_role,
            "primary_affiliates": primary_affiliates,
        },
        "liquidity_router_bridge": {
            "router_status": router_status,
            "use_in_asset_management_portfolio_fit": True,
            "use_in_jb_investment_recoverability": True,
            "use_in_auditor_step_4_dma_reconciliation": True,
            "liquidity_output_is_final_decision": False,
            "key_metrics_for_downstream": [
                "adv_20d_krw", "adv_60d_krw", "position_capacity_20d_krw", "volatility_60d", "mdd_1y", "beta_1y", "turnover_20d"
            ],
        },
        "decision_label_scope": "liquidity_evidence_only__approval_labels_reserved_for_auditor_and_chair",
        "output_files": {
            "manifest_json": _fmt_path(manifest_path),
            "raw_json": _fmt_path(raw_path),
            "daily_ohlcv_csv": _fmt_path(daily_path) if daily_path.exists() else "",
            "metrics_csv": _fmt_path(metrics_path),
        },
        "source_policy": {
            "primary_source": "KRX daily OHLCV and market cap via pykrx when available",
            "fallback_source": "yfinance OHLCV plus Finance Intake stock CSV for shares/market-cap bridge",
            "no_imputed_final_decision": True,
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"[{DISPLAY_NAME} Intake] manifest 저장: {_fmt_path(manifest_path)}")
    print(f"[{DISPLAY_NAME} Intake] status: {status}")
    return manifest


def run_liquidity_intake(
    *, company_dir: str, company: str, field: str = DEFAULT_FIELD,
    ticker: str | None = None, market: str | None = None,
    lookback_days: int | None = None, start_date: str | None = DEFAULT_START_DATE,
    end_date: str | None = None, participation_rate: float = DEFAULT_PARTICIPATION_RATE,
    skip_network: bool = False, **_: Any,
) -> dict[str, Any]:
    import pandas as pd
    field = normalize_field_name(field, DEFAULT_FIELD)
    ticker = _resolve_stock_code(company_dir, company, ticker)
    market = _resolve_market(company_dir, company, ticker, market)
    end = _clean_yyyymmdd(end_date, datetime.today().strftime("%Y%m%d"))
    if start_date:
        start = _clean_yyyymmdd(start_date, DEFAULT_START_DATE)
    else:
        days = int(lookback_days or 1400)
        start = (datetime.today() - timedelta(days=days)).strftime("%Y%m%d")

    print(f"[Liquidity Intake] 시작: {company} ({ticker or 'NO_TICKER'}) / {company_dir}")
    router, router_path = _load_router_bridge(company_dir, field)
    print(f"[Liquidity Intake] upstream router: {'FOUND' if router else 'MISSING'} / {_fmt_path(router_path)}")
    print(f"[Liquidity Intake] output_dir={_fmt_path(company_agent_dir(company_dir, AGENT_NAME, create=True))}")
    print(f"[Liquidity Intake] skip_network={skip_network}, participation_rate={participation_rate}")
    print(f"[Liquidity Intake] collection_range={start[:4]}-{start[4:6]}-{start[6:8]} ~ {end[:4]}-{end[4:6]}-{end[6:8]}")

    if skip_network or not ticker:
        issues = ["skip_network 지정" if skip_network else "ticker 없음"]
        return _save_outputs(
            company_dir=company_dir, company=company, field=field, ticker=ticker, market=market,
            source="skip_network", raw={"collection_errors": issues}, metrics={}, daily_df=None,
            validation_issues=issues, router=router, router_path=router_path,
            finance_fallback={"used": False}, status="SKIPPED_NETWORK_DISABLED",
        )

    source_errors: list[str] = []
    df, market_df, source, errors = _fetch_pykrx(ticker, market, start, end)
    source_errors.extend(errors)
    if df is None or df.empty:
        df, market_df, source, errors = _fetch_yfinance(ticker, market, start, end)
        source_errors.extend(errors)

    if df is None or df.empty:
        issues = [*source_errors, "liquidity daily data unavailable"]
        return _save_outputs(
            company_dir=company_dir, company=company, field=field, ticker=ticker, market=market,
            source=source or "unavailable", raw={"collection_errors": issues}, metrics={}, daily_df=None,
            validation_issues=issues, router=router, router_path=router_path,
            finance_fallback={"used": False}, status="ERROR_NO_DAILY_DATA",
        )

    df, finance_fallback = _merge_finance_fallback(df, company_dir, company, field)
    metrics, daily_df = _compute_metrics(df, market_df, participation_rate)
    validation_issues: list[str] = []
    if source_errors:
        validation_issues.extend(source_errors)
    if metrics.get("adv_20d_krw") is None:
        validation_issues.append("ADV20 산출 불가")
    if metrics.get("beta_1y") is None:
        validation_issues.append("beta_1y 산출 불가: 시장지수 또는 기간 부족")
    if metrics.get("latest_market_cap_krw") is None:
        validation_issues.append("시가총액 원천값 없음: pykrx 또는 finance stock CSV 확인 필요")
    raw = {
        "ticker": ticker,
        "market": market,
        "source": source,
        "start": start,
        "end": end,
        "participation_rate": participation_rate,
        "collection_errors": source_errors,
        "finance_fallback": finance_fallback,
        "metrics": metrics,
    }
    status = "OK" if not validation_issues else "PARTIAL"
    return _save_outputs(
        company_dir=company_dir, company=company, field=field, ticker=ticker, market=market,
        source=source, raw=raw, metrics=metrics, daily_df=daily_df,
        validation_issues=validation_issues, router=router, router_path=router_path,
        finance_fallback=finance_fallback, status=status,
    )


def run_intake(*, company_dir: str, company: str, field: str = DEFAULT_FIELD, **kwargs: Any) -> dict[str, Any]:
    return run_liquidity_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Liquidity Intake for one company.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--ticker", default=None)
    parser.add_argument("--market", default=None)
    parser.add_argument("--lookback-days", type=int, default=None)
    parser.add_argument("--start-date", default=DEFAULT_START_DATE)
    parser.add_argument("--end-date", default=None)
    parser.add_argument("--participation-rate", type=float, default=DEFAULT_PARTICIPATION_RATE)
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args(argv)
    run_liquidity_intake(
        company_dir=args.company_dir, company=args.company, field=args.field,
        ticker=args.ticker, market=args.market, lookback_days=args.lookback_days,
        start_date=args.start_date, end_date=args.end_date,
        participation_rate=args.participation_rate, skip_network=args.skip_network,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
