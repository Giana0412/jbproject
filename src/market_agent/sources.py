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
            "current_price":   info.get("currentPrice", info.get("regularMarketPrice", 0)),
            "week52_high":     info.get("fiftyTwoWeekHigh", 0),
            "week52_low":      info.get("fiftyTwoWeekLow", 0),
            "beta":            info.get("beta", 0),
            "volume":          int(hist["Volume"].iloc[-1]) if not hist.empty else 0,
            "price_change_5d": round(
                (hist["Close"].iloc[-1] - hist["Close"].iloc[0]) / hist["Close"].iloc[0] * 100, 2
            ) if len(hist) >= 2 else 0,
        }
    except Exception as e:
        print(f"  [{company}] 주가 오류: {e}")
        return {}


def fetch_oecd(workbook: WorkbookData) -> dict:
    try:
        result: dict[str, float] = {}
        for name, code in OECD_REGIONS.items():
            url = (
                "https://stats.oecd.org/sdmx-json/data/"
                f"MEI_CLI/LOLITOAA.{code}.M/all?lastNObservations=3"
            )
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            data = r.json()
            obs = data["dataSets"][0]["series"]["0:0:0"]["observations"]
            latest = sorted(obs.items())[-1]
            result[name] = round(latest[1][0], 2)
        return result
    except Exception as e:
        print(f"  OECD 오류: {e}")
        try:
            return fallback_oecd_from_excel(workbook)
        except Exception:
            return {"G20": 0, "한국": 0, "미국": 0, "중국": 0}


def fetch_dart_subsidy(company: str) -> dict:
    try:
        code = CORP_CODES.get(company, "")
        r = requests.get(
            "https://opendart.fss.or.kr/api/list.json",
            params={
                "crtfc_key":    DART_API_KEY,
                "corp_code":    code,
                "pblntf_ty":    "A",
                "last_reprt_at": "Y",
            },
            timeout=15,
        )
        r.raise_for_status()
        items = r.json().get("list", [])
        if items:
            return {
                "latest_report": items[0].get("report_nm", ""),
                "date":          items[0].get("rcept_dt", ""),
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
                "q":        keyword,
                "language": "ko",
                "sortBy":   "publishedAt",
                "pageSize": 10,
                "apiKey":   NEWS_API_KEY,
            },
            timeout=15,
        )
        r.raise_for_status()
        articles = r.json().get("articles", [])
        return [{"title": a["title"], "date": a["publishedAt"][:10]} for a in articles]
    except Exception as e:
        print(f"  뉴스 오류: {e}")
        return []
