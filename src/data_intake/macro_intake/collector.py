# collector.py

import os
import time
import random
from io import StringIO

import requests
import pandas as pd
import yfinance as yf
from fredapi import Fred
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# ============================================================
# 환경 변수 / API 설정
# ============================================================

load_dotenv()

ECOS_API_KEY = os.getenv("ECOS_API_KEY")
FRED_API_KEY = os.getenv("FRED_API_KEY")

ECOS_BASE_URL = "https://ecos.bok.or.kr/api"

if not ECOS_API_KEY:
    raise ValueError("ECOS_API_KEY가 .env 파일에 없습니다.")

fred = Fred(api_key=FRED_API_KEY) if FRED_API_KEY else Fred()


# ============================================================
# 공통 세션 설정
# ============================================================

session = requests.Session()

retry = Retry(
    total=4,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
    respect_retry_after_header=True,
)

session.mount("https://", HTTPAdapter(max_retries=retry))
session.mount("http://", HTTPAdapter(max_retries=retry))


# ============================================================
# 공통 함수
# ============================================================

def merge_dfs(dfs):
    """
    여러 DataFrame을 date 기준으로 병합
    """
    result = None

    for df in dfs:
        if df is None or df.empty:
            continue

        result = df if result is None else pd.merge(result, df, on="date", how="outer")

    if result is None:
        return None

    return result.sort_values("date").reset_index(drop=True)


def to_daily_df(series, label):
    """
    yfinance/FRED Series를 일별 DataFrame으로 변환
    """
    df = series.dropna().reset_index()
    df.columns = ["date", label]

    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
    df[label] = pd.to_numeric(df[label], errors="coerce")

    df = df.dropna(subset=["date"])
    df = df.groupby("date", as_index=False)[label].mean()
    df = df.sort_values("date").reset_index(drop=True)

    print(f"  ✅ [{label}] {len(df)}행 수집")
    return df


def to_monthly_df(series, label):
    """
    FRED Series를 월별 DataFrame으로 변환
    """
    df = series.dropna().reset_index()
    df.columns = ["date", label]

    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
    df[label] = pd.to_numeric(df[label], errors="coerce")

    df = df.dropna(subset=["date"])
    df = df.groupby("date", as_index=False)[label].mean()
    df = df.sort_values("date").reset_index(drop=True)

    print(f"  ✅ [{label}] {len(df)}행 수집")
    return df


def is_english(text):
    """
    영어 제목 필터링
    """
    if not text:
        return False

    ascii_count = sum(1 for c in text if ord(c) < 128)
    return (ascii_count / len(text)) > 0.7


# ============================================================
# ECOS
# ============================================================

def show_item_codes(stat_code):
    """
    ECOS 통계표 코드의 항목코드 목록 조회
    예) show_item_codes("817Y002")
    """
    url = f"{ECOS_BASE_URL}/StatisticItemList/{ECOS_API_KEY}/json/kr/1/200/{stat_code}"

    try:
        response = session.get(url, timeout=15)
        response.raise_for_status()

        rows = response.json().get("StatisticItemList", {}).get("row", [])

        if not rows:
            print(f"⚠️ [{stat_code}] 항목 없음 또는 코드 오류")
            return pd.DataFrame()

        return pd.DataFrame(rows)

    except Exception as e:
        print(f"❌ [{stat_code}] 항목 조회 오류: {e}")
        return pd.DataFrame()


def fetch_ecos(
    stat_code,
    cycle,
    start,
    end,
    item_code1="?",
    item_code2="?",
    item_code3="?",
    item_code4="?",
    label=None,
):
    """
    ECOS API에서 통계 데이터를 수집
    """
    url = (
        f"{ECOS_BASE_URL}/StatisticSearch/{ECOS_API_KEY}/json/kr/1/10000"
        f"/{stat_code}/{cycle}/{start}/{end}"
        f"/{item_code1}/{item_code2}/{item_code3}/{item_code4}"
    )

    try:
        response = session.get(url, timeout=15)
        response.raise_for_status()

        rows = response.json().get("StatisticSearch", {}).get("row", [])

        if not rows:
            print(f"⚠️ [{label or stat_code}] 데이터 없음")
            return pd.DataFrame()

        col = label or rows[0].get("ITEM_NAME1", stat_code)

        df = pd.DataFrame(rows)[["TIME", "DATA_VALUE"]].copy()
        df.columns = ["date", col]

        df[col] = pd.to_numeric(df[col], errors="coerce")

        print(f"  ✅ [{col}] {len(df)}행 수집")
        return df

    except Exception as e:
        print(f"❌ [{label or stat_code}] ECOS 수집 오류: {e}")
        return pd.DataFrame()


# ============================================================
# yfinance
# ============================================================

def fetch_yf(ticker, label, start, end):
    """
    yfinance에서 종가 데이터를 수집
    """
    try:
        raw = yf.download(
            ticker,
            start=start,
            end=end,
            auto_adjust=True,
            progress=False,
            threads=False,
        )["Close"]

        if isinstance(raw, pd.DataFrame):
            raw = raw.squeeze()

        return to_daily_df(raw, label)

    except Exception as e:
        print(f"❌ [{label}] yfinance 오류: {e}")
        return pd.DataFrame()


# ============================================================
# FRED
# ============================================================

def fetch_fred(series_id, label, start, end):
    """
    FRED에서 경제지표를 수집
    """
    try:
        raw = fred.get_series(
            series_id,
            observation_start=start,
            observation_end=end,
        ).dropna()

        return to_monthly_df(raw, label)

    except Exception as e:
        print(f"❌ [{label}] FRED 오류: {e}")
        return pd.DataFrame()


# ============================================================
# OECD CLI
# ============================================================

def fetch_oecd_cli(country_code, label, start, end):
    """
    OECD 경기선행지수 CLI 수집
    """
    start_m = start[:7]
    end_m = end[:7]

    query = f"{country_code}.M.LI...AA...H"

    url = (
        "https://sdmx.oecd.org/public/rest/data/"
        f"OECD.SDD.STES,DSD_STES@DF_CLI/{query}"
        f"?startPeriod={start_m}"
        f"&endPeriod={end_m}"
        f"&dimensionAtObservation=AllDimensions"
        f"&format=csvfilewithlabels"
    )

    try:
        response = session.get(url, timeout=40)
        response.raise_for_status()

        df = pd.read_csv(StringIO(response.text))

        date_col = "TIME_PERIOD" if "TIME_PERIOD" in df.columns else "TIME_PERIOD:Time period"
        value_col = "OBS_VALUE" if "OBS_VALUE" in df.columns else "OBS_VALUE:Observation value"

        df = df[[date_col, value_col]].copy()
        df.columns = ["date", label]

        df["date"] = pd.to_datetime(df["date"] + "-01", errors="coerce")
        df[label] = pd.to_numeric(df[label], errors="coerce")

        df = df.dropna(subset=["date"])
        df = df.groupby("date", as_index=False)[label].mean()
        df = df.sort_values("date").reset_index(drop=True)

        print(f"  ✅ [{label}] {len(df)}행 수집")
        return df

    except Exception as e:
        print(f"❌ [{label}] OECD 오류: {e}")
        return pd.DataFrame()


# ============================================================
# GDELT 뉴스
# ============================================================

def fetch_gdelt_news(keyword, label, max_results=3):
    """
    GDELT에서 외신 뉴스 수집
    category 컬럼에 검색 키워드(label)를 기록
    """
    url = "https://api.gdeltproject.org/api/v2/doc/doc"
 
    params = {
        "query": f"{keyword} sourcelang:english",
        "mode": "artlist",
        "maxrecords": max_results,
        "format": "json",
        "sort": "DateDesc",
    }
 
    for attempt in range(4):
        try:
            response = session.get(url, params=params, timeout=30)
 
            if response.status_code == 429:
                wait = int(response.headers.get("Retry-After", 20))
                time.sleep(wait + random.uniform(1, 3))
                continue
 
            response.raise_for_status()
 
            articles = response.json().get("articles", [])
 
            rows = []
            for article in articles:
                title = article.get("title", "")
 
                if not is_english(title):
                    continue
 
                domain = article.get("domain", "")
 
                rows.append(
                    {
                        "category": label,               # 검색 키워드 (한국경제, 연준 등)
                        "date": article.get("seendate", "")[:8],
                        "title": title,
                        "url": article.get("url", ""),
                        "domain": domain,                # 출처 도메인 (nytimes.com 등)
                        "source": domain,                # schemas.py NEWS_COLUMNS 호환용
                    }
                )
 
            df = pd.DataFrame(rows)
 
            if not df.empty:
                df["date"] = pd.to_datetime(df["date"], format="%Y%m%d", errors="coerce")
                df = df.dropna(subset=["date"])
                df = df.sort_values("date", ascending=False).reset_index(drop=True)
 
            print(f"  ✅ [{label}] {len(df)}건 수집")
            return df
 
        except requests.exceptions.Timeout:
            if attempt < 3:
                time.sleep((attempt + 1) * 10)
                continue
 
            print(f"❌ [{label}] GDELT 오류: timeout")
            return pd.DataFrame()
 
        except Exception as e:
            print(f"❌ [{label}] GDELT 오류: {e}")
            return pd.DataFrame()
 
    print(f"❌ [{label}] GDELT 오류: rate limit 초과")
    return pd.DataFrame()