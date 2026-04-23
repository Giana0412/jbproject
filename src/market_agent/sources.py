from __future__ import annotations

import requests
import yfinance as yf

from .config import CORP_CODES, DART_API_KEY, NEWS_API_KEY, OECD_REGIONS, TICKERS
from .data_loader import WorkbookData, fallback_oecd_from_excel


def fetch_stock(company: str) -> dict:
    ticker = TICKERS.get(company, "")
    try:
        t = yf.Ticker(ticker)
        info = t.info
        hist = t.history(period="5d")
        return {
            "current_price": info.get("currentPrice", info.get("regularMarketPrice", 0)),
            "week52_high": info.get("fiftyTwoWeekHigh", 0),
            "week52_low": info.get("fiftyTwoWeekLow", 0),
            "beta": info.get("beta", 0),
            "volume": int(hist["Volume"].iloc[-1]) if not hist.empty else 0,
            "price_change_5d": round(
                (hist["Close"].iloc[-1] - hist["Close"].iloc[0]) / hist["Close"].iloc[0] * 100,
                2,
            ) if len(hist) >= 2 else 0,
        }
    except Exception as e:
        print(f"  [{company}] 주가 오류: {e}")
        return {}


def _get_oecd_fallback(workbook: WorkbookData) -> dict:
    try:
        data = fallback_oecd_from_excel(workbook)
        if isinstance(data, dict) and data:
            return data
    except Exception:
        pass
    return {"G20": 0, "한국": 0, "미국": 0, "중국": 0}


def _extract_latest_oecd_value(data: dict) -> float:
    datasets = data.get("dataSets") or []
    if not datasets:
        raise KeyError("dataSets")

    series = datasets[0].get("series") or {}
    if not series:
        raise KeyError("series")

    if "0:0:0" in series:
        observations = series["0:0:0"].get("observations") or {}
    else:
        first_key = next(iter(series))
        observations = series[first_key].get("observations") or {}

    if not observations:
        raise KeyError("observations")

    latest_key = sorted(observations.keys())[-1]
    latest_row = observations[latest_key]
    if not latest_row:
        raise ValueError("empty observation row")

    return round(float(latest_row[0]), 2)


def fetch_oecd(workbook: WorkbookData) -> dict:
    result: dict[str, float] = {}
    fallback = _get_oecd_fallback(workbook)

    for name, code in OECD_REGIONS.items():
        url = (
            "https://stats.oecd.org/sdmx-json/data/"
            f"MEI_CLI/LOLITOAA.{code}.M/all?lastNObservations=3"
        )
        try:
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            data = r.json()
            result[name] = _extract_latest_oecd_value(data)
        except Exception as e:
            print(f"  [OECD:{name}] 오류: {e} -> fallback 사용")
            result[name] = fallback.get(name, 0)

    return result


def fetch_dart_subsidy(company: str) -> dict:
    try:
        code = CORP_CODES.get(company, "")
        r = requests.get(
            "https://opendart.fss.or.kr/api/list.json",
            params={
                "crtfc_key": DART_API_KEY,
                "corp_code": code,
                "pblntf_ty": "A",
                "last_reprt_at": "Y",
            },
            timeout=15,
        )
        r.raise_for_status()
        items = r.json().get("list", [])
        if items:
            return {
                "latest_report": items[0].get("report_nm", ""),
                "date": items[0].get("rcept_dt", ""),
            }
        return {}
    except Exception as e:
        print(f"  [{company}] DART 오류: {e}")
        return {}


def fetch_market_news(keyword: str = "반도체 업황") -> list[dict]:
    try:
        r = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": keyword,
                "language": "ko",
                "sortBy": "publishedAt",
                "pageSize": 10,
                "apiKey": NEWS_API_KEY,
            },
            timeout=15,
        )
        r.raise_for_status()
        articles = r.json().get("articles", [])
        return [{"title": a["title"], "date": a["publishedAt"][:10]} for a in articles]
    except Exception as e:
        print(f"  뉴스 오류: {e}")
        return []