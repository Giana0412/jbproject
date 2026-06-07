# src/data_intake/liquidity_intake/runner.py
"""
Liquidity Intake Runner
KRX/pykrx에서 유동성·거래대금·시가총액·변동성 데이터를 수집합니다.

출처:
  - pykrx → 일별 종가, 거래대금, 거래량, 시가총액
  - 계산 → 20일/60일/120일 변동성, MDD, 베타(KOSPI/KOSDAQ 대비)
  - 계산 → 편입 한도 capacity (ADV20 × participation_rate)

사용 예시:
  python -m src.data_intake.liquidity_intake.runner \
    --company-dir DB하이텍 --company DB하이텍 --ticker 000990
"""

from __future__ import annotations

import argparse
from dotenv import load_dotenv
import json
load_dotenv()
import os
from datetime import datetime, timedelta
from typing import Any, Sequence

from common.data_paths import company_agent_dir

AGENT_NAME    = "liquidity"
INTAKE_NAME   = "liquidity_intake"
DISPLAY_NAME  = "Liquidity"
DATA_OWNERSHIP = [
    "일평균 거래대금, 거래량, 회전율",
    "시가총액, 유통주식수, 변동성, MDD, 베타",
    "포트폴리오 편입 가능 금액 및 유동성 제약",
]

# JB자산운용 포트폴리오 편입 참여율 기본값 (config에서 덮어씌울 수 있음)
DEFAULT_PARTICIPATION_RATE = 0.05   # 일평균 거래대금의 5%


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ─────────────────────────────────────────────────────────────
# 1. pykrx 데이터 수집
# ─────────────────────────────────────────────────────────────

def _fetch_krx_ohlcv(
    ticker: str,
    start: str,
    end: str,
) -> "pd.DataFrame | None":
    """pykrx로 일별 OHLCV + 시가총액 수집"""
    try:
        from pykrx import stock as krx
        import pandas as pd

        df = krx.get_market_ohlcv_by_date(start, end, ticker)
        cap_df = krx.get_market_cap_by_date(start, end, ticker)

        if df.empty:
            return None

        # 컬럼 영문화
        df = df.rename(columns={
            "시가": "open", "고가": "high", "저가": "low",
            "종가": "close", "거래량": "volume", "거래대금": "trading_value",
        })
        if not cap_df.empty:
            df["market_cap"] = cap_df.get("시가총액", None)
            df["shares_outstanding"] = cap_df.get("상장주식수", None)

        df.index = pd.to_datetime(df.index)
        return df.sort_index()

    except ImportError:
        return None
    except Exception:
        return None


def _fetch_market_ohlcv(market: str, start: str, end: str) -> "pd.DataFrame | None":
    """시장 지수(KOSPI/KOSDAQ) 수집 (베타 계산용)"""
    try:
        from pykrx import stock as krx
        import pandas as pd

        index_ticker = "1001" if market == "KOSPI" else "2001"
        df = krx.get_index_ohlcv_by_date(start, end, index_ticker)
        if df.empty:
            return None
        df = df.rename(columns={"종가": "close"})
        df.index = pd.to_datetime(df.index)
        return df[["close"]].sort_index()
    except Exception:
        return None


def _detect_market(ticker: str) -> str:
    """종목코드로 시장 구분 (간단 휴리스틱)"""
    try:
        from pykrx import stock as krx
        markets = krx.get_market_ticker_list(market="KOSPI")
        return "KOSPI" if ticker in markets else "KOSDAQ"
    except Exception:
        return "KOSPI"


# ─────────────────────────────────────────────────────────────
# 2. 지표 계산
# ─────────────────────────────────────────────────────────────

def _compute_liquidity_metrics(df: "pd.DataFrame") -> dict[str, Any]:
    """유동성 지표 계산"""
    try:
        import numpy as np
        import pandas as pd

        metrics: dict[str, Any] = {}

        # 일평균 거래대금
        tv = df["trading_value"].dropna()
        metrics["adv_20d"]  = float(tv.tail(20).mean())  if len(tv) >= 20 else None
        metrics["adv_60d"]  = float(tv.tail(60).mean())  if len(tv) >= 60 else None

        # 시가총액
        if "market_cap" in df.columns:
            mc = df["market_cap"].dropna()
            metrics["latest_market_cap"] = float(mc.iloc[-1]) if not mc.empty else None

        # 변동성 (로그수익률 기준)
        ret = np.log(df["close"] / df["close"].shift(1)).dropna()
        metrics["vol_20d"]  = float(ret.tail(20).std()  * np.sqrt(252)) if len(ret) >= 20  else None
        metrics["vol_60d"]  = float(ret.tail(60).std()  * np.sqrt(252)) if len(ret) >= 60  else None
        metrics["vol_120d"] = float(ret.tail(120).std() * np.sqrt(252)) if len(ret) >= 120 else None

        # MDD
        cum_ret = (1 + ret).cumprod()
        roll_max = cum_ret.cummax()
        drawdowns = (cum_ret - roll_max) / roll_max
        metrics["mdd_1y"] = float(drawdowns.tail(252).min()) if len(drawdowns) >= 252 else float(drawdowns.min())

        # 회전율 proxy (거래량 / 상장주식수)
        if "shares_outstanding" in df.columns and "volume" in df.columns:
            shares = df["shares_outstanding"].dropna()
            vol    = df["volume"].dropna()
            if not shares.empty and not vol.empty:
                combined = pd.concat([shares.rename("shares"), vol.rename("vol")], axis=1).dropna()
                if not combined.empty and combined["shares"].mean() > 0:
                    metrics["turnover_20d"] = float(
                        (combined["vol"].tail(20) / combined["shares"].tail(20)).mean()
                    )

        return metrics

    except Exception as e:
        return {"compute_error": str(e)}


def _compute_beta(
    stock_df: "pd.DataFrame",
    market_df: "pd.DataFrame",
    window: int = 252,
) -> float | None:
    """베타 계산 (단순 OLS)"""
    try:
        import numpy as np
        import pandas as pd

        s_ret = np.log(stock_df["close"]  / stock_df["close"].shift(1)).dropna()
        m_ret = np.log(market_df["close"] / market_df["close"].shift(1)).dropna()

        combined = pd.concat([s_ret.rename("s"), m_ret.rename("m")], axis=1).dropna().tail(window)
        if len(combined) < 30:
            return None

        cov = np.cov(combined["s"], combined["m"])
        if cov[1, 1] == 0:
            return None
        return float(cov[0, 1] / cov[1, 1])

    except Exception:
        return None


def _compute_position_capacity(adv_20d: float | None, participation_rate: float) -> float | None:
    """편입 가능 금액 = 일평균 거래대금 × 참여율"""
    if adv_20d is None:
        return None
    return adv_20d * participation_rate


# ─────────────────────────────────────────────────────────────
# 3. 수집 파이프라인
# ─────────────────────────────────────────────────────────────

def _collect_liquidity_data(
    ticker: str,
    lookback_days: int = 400,
    participation_rate: float = DEFAULT_PARTICIPATION_RATE,
) -> dict[str, Any]:
    end   = datetime.today().strftime("%Y%m%d")
    start = (datetime.today() - timedelta(days=lookback_days)).strftime("%Y%m%d")

    results: dict[str, Any] = {
        "ticker":    ticker,
        "start":     start,
        "end":       end,
        "metrics":   {},
        "beta":      None,
        "market":    None,
        "position_capacity": None,
        "collection_errors": [],
    }

    # OHLCV 수집
    df = _fetch_krx_ohlcv(ticker, start, end)
    if df is None or df.empty:
        results["collection_errors"].append(f"pykrx OHLCV 수집 실패: {ticker}")
        return results

    # 지표 계산
    metrics = _compute_liquidity_metrics(df)
    results["metrics"] = metrics

    # 베타
    market = _detect_market(ticker)
    results["market"] = market
    market_df = _fetch_market_ohlcv(market, start, end)
    if market_df is not None and not market_df.empty:
        results["beta"] = _compute_beta(df, market_df)
    else:
        results["collection_errors"].append("시장지수 수집 실패 → 베타 미계산")

    # 편입 한도
    adv_20d = metrics.get("adv_20d")
    results["position_capacity"] = _compute_position_capacity(adv_20d, participation_rate)

    return results


def _normalize_liquidity(raw: dict[str, Any]) -> dict[str, Any]:
    m = raw.get("metrics", {})
    return {
        "adv_20d_krw":           m.get("adv_20d"),
        "adv_60d_krw":           m.get("adv_60d"),
        "latest_market_cap_krw": m.get("latest_market_cap"),
        "volatility": {
            "20d":  m.get("vol_20d"),
            "60d":  m.get("vol_60d"),
            "120d": m.get("vol_120d"),
        },
        "mdd_1y":                m.get("mdd_1y"),
        "turnover_20d":          m.get("turnover_20d"),
        "beta":                  raw.get("beta"),
        "position_capacity_krw": raw.get("position_capacity"),
        "market":                raw.get("market"),
        "data_quality": {
            "collection_errors": raw.get("collection_errors", []),
            "adv_available":     m.get("adv_20d") is not None,
            "beta_available":    raw.get("beta") is not None,
        },
    }


def _validate_liquidity(normalized: dict[str, Any]) -> list[str]:
    issues = []
    dq = normalized.get("data_quality", {})
    if not dq.get("adv_available"):
        issues.append("일평균 거래대금(ADV) 수집 실패 - pykrx 설치 여부 확인")
    if not dq.get("beta_available"):
        issues.append("베타 계산 실패 - 시장지수 데이터 없음")
    for err in dq.get("collection_errors", []):
        issues.append(f"수집 오류: {err}")
    return issues


# ─────────────────────────────────────────────────────────────
# 4. 저장 & 진입점
# ─────────────────────────────────────────────────────────────

def _save_manifest(
    *, company_dir, company, field, raw, normalized, issues, ticker, status,
) -> dict[str, Any]:
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = out_dir / f"{AGENT_NAME}_intake_manifest.json"
    raw_path      = out_dir / f"{AGENT_NAME}_raw.json"

    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest: dict[str, Any] = {
        "agent": AGENT_NAME, "intake": INTAKE_NAME, "display_name": DISPLAY_NAME,
        "status": status, "created_at": _now(),
        "company_dir": company_dir, "company": company, "field": field,
        "ticker": ticker,
        "data_ownership": DATA_OWNERSHIP,
        "collection_mode": "pykrx",
        "normalized": normalized,
        "validation_issues": issues,
        "output_files": {"manifest_json": str(manifest_path), "raw_json": str(raw_path)},
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{DISPLAY_NAME} Intake] 저장 완료: {manifest_path}")
    return manifest


def run_liquidity_intake(
    *, company_dir: str, company: str, field: str = "반도체",
    ticker: str | None = None,
    lookback_days: int = 400,
    participation_rate: float = DEFAULT_PARTICIPATION_RATE,
    skip_network: bool = False,
    **_: Any,
) -> dict[str, Any]:

    if skip_network or not ticker:
        return _save_manifest(
            company_dir=company_dir, company=company, field=field,
            raw={}, normalized={},
            issues=["ticker 없음" if not ticker else "skip_network 지정"],
            ticker=ticker, status="SKIPPED_NETWORK_DISABLED",
        )

    print(f"[{DISPLAY_NAME} Intake] {company} ({ticker}) 유동성 수집 시작")
    raw        = _collect_liquidity_data(ticker, lookback_days, participation_rate)
    normalized = _normalize_liquidity(raw)
    issues     = _validate_liquidity(normalized)
    status     = "OK" if not raw.get("collection_errors") else "PARTIAL"

    return _save_manifest(
        company_dir=company_dir, company=company, field=field,
        raw=raw, normalized=normalized, issues=issues,
        ticker=ticker, status=status,
    )


def run_intake(*, company_dir: str, company: str, field: str = "반도체", **kwargs: Any) -> dict[str, Any]:
    return run_liquidity_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Run {DISPLAY_NAME} intake.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company",     required=True)
    parser.add_argument("--field",       default="반도체")
    parser.add_argument("--ticker",      default=None, help="KRX 종목코드 6자리")
    parser.add_argument("--lookback-days", type=int, default=400)
    parser.add_argument("--participation-rate", type=float, default=DEFAULT_PARTICIPATION_RATE)
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args(argv)
    run_liquidity_intake(
        company_dir=args.company_dir, company=args.company, field=args.field,
        ticker=args.ticker, lookback_days=args.lookback_days,
        participation_rate=args.participation_rate, skip_network=args.skip_network,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
