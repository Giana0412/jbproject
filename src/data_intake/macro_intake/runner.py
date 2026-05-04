# runner.py

import io
import os
import re
import time
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser
import pandas as pd
import pdfplumber
import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from .collector import (
    fetch_ecos, show_item_codes, merge_dfs,
    fetch_yf, fetch_fred, fetch_oecd_cli, fetch_gdelt_news,
)
from .normalizer import normalize, normalize_news, normalize_rare_earth, normalize_helium
from .validator import validate_dataset


# ============================================================
# 공통 유틸
# ============================================================

def is_english(text, threshold=0.7):
    if not text:
        return False
    ascii_count = sum(1 for c in text if ord(c) < 128)
    return (ascii_count / len(text)) > threshold


def clean(text, limit=250):
    text = re.sub(r"<[^>]+>", "", text or "")
    return re.sub(r"\s+", " ", text).strip()[:limit]


def parse_date(raw):
    try:
        return pd.to_datetime(raw, utc=True).tz_localize(None)
    except Exception:
        return pd.NaT


def make_reg_row(country, reg_type, date, title, url, source):
    return {
        "country": country, "type": reg_type,
        "date": date, "title": clean(title),
        "url": url, "source": source,
    }


# ============================================================
# 희토류 수집 함수
# ============================================================

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

re_session = requests.Session()
re_session.headers.update(HEADERS)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
def safe_get(url, **kwargs):
    r = re_session.get(url, timeout=40, **kwargs)
    r.raise_for_status()
    return r


def safe_float(x):
    if x is None:
        return None
    x = str(x).replace(",", "")
    m = re.search(r"-?\d+(?:\.\d+)?", x)
    return float(m.group()) if m else None


def fetch_rare_earth_fred():
    print("  [FRED 희토류]")
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=IP28"
    try:
        r = re_session.get(url, timeout=(5, 20))
        r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text))
        if df.empty or df.shape[1] < 2:
            print("  ⚠️ FRED [IP28]: 빈 응답")
            return pd.DataFrame(columns=["date", "희토류수입가격지수"])
        df.columns = ["date", "희토류수입가격지수"]
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["희토류수입가격지수"] = pd.to_numeric(df["희토류수입가격지수"], errors="coerce")
        df = df.dropna().sort_values("date").reset_index(drop=True)
        print(f"  ✅ FRED [IP28]: {len(df)}행")
        return df
    except Exception as e:
        print(f"  ⚠️ FRED [IP28]: {type(e).__name__} → skip")
        return pd.DataFrame(columns=["date", "희토류수입가격지수"])


SMM_PAGES = {
    "네오디뮴_Nd_USD_t": {
        "url": "https://www.metal.com/Rare-Earth-Metals/201102250470",
        "min_valid": 5000,
        "max_valid": 500000,
    },
}


def fetch_all_smm(today):
    print("  [SMM 스크래핑]")
    dfs = []
    for label, meta in SMM_PAGES.items():
        try:
            r = re_session.get(meta["url"], timeout=(5, 25))
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "lxml")
            text = soup.get_text(" ", strip=True)
            if any(s.lower() in text.lower() for s in ["Sign in to view", "No data yet"]):
                print(f"  ⚠️ SMM [{label}]: 로그인 필요 → skip")
                continue
            candidates = []
            for el in soup.select('[class*="price"], [class*="Price"]'):
                val = safe_float(el.get_text(" ", strip=True))
                if val and meta.get("min_valid", 0) <= val <= meta.get("max_valid", 9e9):
                    candidates.append(val)
            if not candidates:
                print(f"  ⚠️ SMM [{label}]: 공개 가격 없음 → skip")
                continue
            price = min(candidates)
            dfs.append(pd.DataFrame([{"date": pd.Timestamp(today.date()), label: price}]))
            print(f"  ✅ SMM [{label}]: {price}")
        except Exception as e:
            print(f"  ⚠️ SMM [{label}]: {e}")
        time.sleep(1.2)

    if dfs:
        result = dfs[0]
        for df in dfs[1:]:
            result = pd.merge(result, df, on="date", how="outer")
        return result.sort_values("date").reset_index(drop=True)
    return pd.DataFrame()


USGS_RE_MANUAL = {
    "date": pd.to_datetime(["2019-01-01", "2020-01-01", "2021-01-01", "2022-01-01", "2023-01-01"]),
    "희토류_미국수입_천톤": [1.67, 2.13, 1.87, 1.88, 2.00],
    "네오디뮴산화물_USD_kg_참고": [55, 50, 105, 105, 60],
}


def fetch_usgs_rare_earth():
    print("  [USGS 희토류]")
    try:
        r = safe_get("https://pubs.usgs.gov/periodicals/mcs2024/mcs2024-rare-earths.pdf")
        with pdfplumber.open(io.BytesIO(r.content)) as pdf:
            pdf.pages[0].extract_text()
        print("  ✅ USGS 희토류 PDF 접근 성공 → 수동 테이블 사용")
    except Exception as e:
        print(f"  ⚠️ USGS 희토류 접근 실패 → 수동 데이터 사용: {e}")
    return pd.DataFrame(USGS_RE_MANUAL)


# ============================================================
# 헬륨 수집 함수
# ============================================================

USGS_HELIUM_MANUAL = {
    "date": pd.to_datetime(["2018-01-01", "2019-01-01", "2020-01-01",
                            "2021-01-01", "2022-01-01", "2023-01-01"]),
    "헬륨_BLM입찰가_USD_Mcf": [280, 292, 294, 283, 259, 261],
    "헬륨_시장추정가_USD_리터": [0.030, 0.032, 0.031, 0.040, 0.065, 0.055],
    "헬륨_미국생산_백만m3": [74, 67, 67, 71, 71, 72],
}


def fetch_usgs_helium():
    print("  [USGS 헬륨]")
    try:
        r = safe_get("https://pubs.usgs.gov/periodicals/mcs2024/mcs2024-helium.pdf")
        with pdfplumber.open(io.BytesIO(r.content)) as pdf:
            pdf.pages[0].extract_text()
        print("  ✅ USGS 헬륨 PDF 접근 성공 → 수동 테이블 사용")
    except Exception as e:
        print(f"  ⚠️ USGS 헬륨 접근 실패 → 수동 데이터 사용: {e}")
    return pd.DataFrame(USGS_HELIUM_MANUAL)


def fetch_blm_helium(today):
    print("  [BLM 헬륨]")
    url = "https://www.blm.gov/programs/energy-and-minerals/helium"
    try:
        r = safe_get(url)
        soup = BeautifulSoup(r.text, "lxml")
        title = soup.title.get_text(strip=True) if soup.title else "BLM Helium"
        df = pd.DataFrame([{
            "date": pd.Timestamp(today.date()),
            "source": "BLM", "status": "page_alive",
            "title": title, "url": url,
        }])
        print("  ✅ BLM 페이지 접근 성공")
        return df
    except Exception as e:
        print(f"  ❌ BLM: {e}")
        return pd.DataFrame()


def fetch_helium_news():
    print("  [GDELT 헬륨 뉴스]")
    url = "https://api.gdeltproject.org/api/v2/doc/doc"
    params = {
        "query": "helium price OR helium shortage OR helium supply sourcelang:english",
        "mode": "artlist", "maxrecords": 10, "format": "json",
        "sort": "DateDesc", "timespan": "90d",
    }
    try:
        r = safe_get(url, params=params)
        rows = []
        for a in r.json().get("articles", []):
            date_raw = a.get("seendate", "")[:8]
            rows.append({
                "date": pd.to_datetime(date_raw, format="%Y%m%d", errors="coerce"),
                "title": a.get("title", "")[:150],
                "url": a.get("url", ""),
                "domain": a.get("domain", ""),
            })
        df = pd.DataFrame(rows)
        print(f"  ✅ GDELT 헬륨 뉴스: {len(df)}건")
        return df
    except Exception as e:
        print(f"  ⚠️ GDELT 헬륨 뉴스 실패: {e}")
        return pd.DataFrame()


# ============================================================
# 외신 뉴스 수집 함수
# ============================================================

GDELT_URL   = "https://api.gdeltproject.org/api/v2/doc/doc"
NEWSAPI_URL = "https://newsapi.org/v2/everything"
SERPER_URL  = "https://google.serper.dev/news"

NEWS_GDELT_QUERIES = {
    "반도체_수출규제": "semiconductor export control chip ban",
    "반도체_공급망":   "semiconductor supply chain HBM DRAM memory",
    "미중_무역":       "US China trade tariff export ban",
    "Fed_금리":        "Federal Reserve interest rate FOMC",
    "지정학_리스크":   "Taiwan Korea Japan sanction geopolitical",
    "원자재_에너지":   "copper oil rare earth commodity price",
}

RSS_FEEDS = {
    "반도체_공급망": [
        "https://feeds.reuters.com/reuters/technologyNews",
        "https://www.semiconductordigest.com/feed/",
    ],
    "미중_무역": [
        "https://feeds.reuters.com/reuters/businessNews",
        "https://www.scmp.com/rss/4/feed",
    ],
    "Fed_금리": [
        "https://feeds.reuters.com/reuters/businessNews",
        "https://www.federalreserve.gov/feeds/press_all.xml",
    ],
    "지정학_리스크": [
        "https://feeds.reuters.com/reuters/worldNews",
        "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    ],
    "원자재_에너지": [
        "https://feeds.reuters.com/reuters/businessNews",
        "https://oilprice.com/rss/main",
    ],
}

RSS_KEYWORDS = {
    "반도체_공급망":  ["semiconductor", "chip", "DRAM", "HBM", "memory", "supply chain"],
    "미중_무역":      ["China", "tariff", "trade war", "export control", "US-China"],
    "Fed_금리":       ["Fed", "Federal Reserve", "interest rate", "FOMC", "rate hike", "rate cut"],
    "지정학_리스크":  ["geopolitic", "Taiwan", "sanction", "export ban", "Korea", "Japan"],
    "원자재_에너지":  ["copper", "oil", "natural gas", "rare earth", "helium", "commodity"],
}


def fetch_news_gdelt_ext(keyword, label, retries=2):
    params = {
        "query": f"{keyword} sourcelang:english",
        "mode": "artlist", "maxrecords": 10,
        "format": "json", "sort": "DateDesc", "timespan": "30d",
    }
    for attempt in range(retries + 1):
        try:
            r = requests.get(GDELT_URL, params=params, timeout=35)
            r.raise_for_status()
            if not r.text.strip():
                print(f"  ⚠️ GDELT [{label}] 빈 응답 — 스킵")
                return pd.DataFrame()
            rows = []
            for a in r.json().get("articles", []):
                title = clean(a.get("title", ""))
                if not is_english(title):
                    continue
                rows.append({
                    "source": "GDELT", "category": label,
                    "date": a.get("seendate", "")[:8],
                    "title": title, "url": a.get("url", ""),
                    "domain": a.get("domain", ""),
                })
            df = pd.DataFrame(rows)
            if not df.empty:
                df["date"] = pd.to_datetime(df["date"], format="%Y%m%d", errors="coerce")
                df = df.dropna(subset=["date"]).sort_values("date", ascending=False).reset_index(drop=True)
            print(f"  ✅ GDELT [{label}] {len(df)}건")
            return df
        except requests.exceptions.Timeout:
            if attempt < retries:
                wait = (attempt + 1) * 6
                print(f"  ⏳ GDELT [{label}] 타임아웃, {wait}초 후 재시도")
                time.sleep(wait)
            else:
                print(f"  ❌ GDELT [{label}] 최종 타임아웃 — 스킵")
                return pd.DataFrame()
        except Exception as e:
            print(f"  ❌ GDELT [{label}] 오류: {e}")
            return pd.DataFrame()
    return pd.DataFrame()


def fetch_rss(category, today):
    feeds    = RSS_FEEDS.get(category, [])
    keywords = [kw.lower() for kw in RSS_KEYWORDS.get(category, [])]
    rows = []
    for feed_url in feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:30]:
                title    = clean(entry.get("title", ""))
                summary  = clean(entry.get("summary", ""))
                combined = (title + " " + summary).lower()
                if not is_english(title):
                    continue
                if not any(kw in combined for kw in keywords):
                    continue
                published = entry.get("published", "") or entry.get("updated", "")
                try:
                    date = pd.to_datetime(published, utc=True).tz_localize(None)
                except Exception:
                    date = pd.NaT
                if pd.notna(date) and date < pd.Timestamp(today - timedelta(days=30)):
                    continue
                rows.append({
                    "source": "RSS", "category": category,
                    "date": date, "title": title,
                    "url": entry.get("link", ""),
                    "domain": feed_url.split("/")[2],
                })
            time.sleep(0.5)
        except Exception as e:
            print(f"  ⚠️ RSS 피드 오류 ({feed_url[:40]}...): {e}")

    df = pd.DataFrame(rows)
    if not df.empty:
        df = (df.drop_duplicates(subset=["title"])
                .sort_values("date", ascending=False)
                .reset_index(drop=True)
                .head(10))
    print(f"  ✅ RSS [{category}] {len(df)}건")
    return df


# ============================================================
# 규제 수집 함수
# ============================================================

NEWSAPI_QUERIES = [
    ("export control semiconductor chip ban entity list BIS",          "미국", "수출규제", "NewsAPI_미국수출"),
    ("EPA greenhouse gas emission regulation clean air chemical PFAS", "미국", "환경규제", "NewsAPI_미국환경"),
    ("China export control ban rare earth semiconductor MOFCOM",       "중국", "수출규제", "NewsAPI_중국수출"),
    ("China carbon emission ETS environmental regulation MEE",         "중국", "환경규제", "NewsAPI_중국환경"),
    ("Japan METI export control semiconductor technology restriction",  "일본", "수출규제", "NewsAPI_일본수출"),
    ("Japan carbon emission climate MOE environment regulation",       "일본", "환경규제", "NewsAPI_일본환경"),
    ("EU export control dual-use sanction regulation EUR-Lex",         "EU",   "수출규제", "NewsAPI_EU수출"),
    ("EU CBAM carbon border ETS emission regulation Green Deal",       "EU",   "환경규제", "NewsAPI_EU환경"),
]

REG_GDELT_QUERIES = [
    ("export control semiconductor chip ban BIS entity list sourcelang:english",     "미국", "수출규제", "GDELT_미국수출"),
    ("EPA greenhouse emission regulation clean air PFAS sourcelang:english",         "미국", "환경규제", "GDELT_미국환경"),
    ("China export control ban rare earth semiconductor MOFCOM sourcelang:english",  "중국", "수출규제", "GDELT_중국수출"),
    ("China carbon ETS emissions trading MEE environment sourcelang:english",        "중국", "환경규제", "GDELT_중국환경"),
    ("Japan METI export control semiconductor technology sourcelang:english",        "일본", "수출규제", "GDELT_일본수출"),
    ("Japan carbon climate green transformation GX sourcelang:english",              "일본", "환경규제", "GDELT_일본환경"),
    ("EU export control dual-use sanction regulation sourcelang:english",            "EU",   "수출규제", "GDELT_EU수출"),
    ("EU CBAM carbon border ETS Green Deal regulation sourcelang:english",           "EU",   "환경규제", "GDELT_EU환경"),
]

SERPER_QUERIES = [
    ("BIS export controls semiconductor site:bis.doc.gov OR site:federalregister.gov",         "미국", "수출규제", "Serper_미국BIS"),
    ("EPA regulation rule final site:epa.gov OR site:federalregister.gov",                     "미국", "환경규제", "Serper_미국EPA"),
    ("China export control semiconductor rare earth ban 2024 OR 2025",                         "중국", "수출규제", "Serper_중국수출"),
    ("EU export control dual-use regulation site:eur-lex.europa.eu OR site:ec.europa.eu",      "EU",   "수출규제", "Serper_EU수출"),
    ("EU CBAM carbon border adjustment mechanism site:ec.europa.eu OR site:eur-lex.europa.eu", "EU",   "환경규제", "Serper_EU환경"),
    ("Japan METI export control Korea semiconductor 2024 OR 2025",                             "일본", "수출규제", "Serper_일본수출"),
    ("Japan GX green transformation carbon neutrality regulation",                              "일본", "환경규제", "Serper_일본환경"),
    ("China MEE environmental regulation carbon ETS 2024 OR 2025",                             "중국", "환경규제", "Serper_중국환경"),
]


def fetch_newsapi_reg(query, country, reg_type, source_name, news_api_key):
    params = {
        "q": query, "language": "en", "sortBy": "publishedAt",
        "pageSize": 15, "apiKey": news_api_key,
    }
    try:
        r = requests.get(NEWSAPI_URL, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
        if data.get("status") != "ok":
            print(f"  ⚠️ {source_name}: {data.get('message', '')}")
            return pd.DataFrame()
        rows = [make_reg_row(country, reg_type, parse_date(a.get("publishedAt")),
                             a.get("title", ""), a.get("url", ""), source_name)
                for a in data.get("articles", []) if a.get("title")]
        df = pd.DataFrame(rows)
        print(f"  ✅ {source_name}: {len(df)}건")
        return df
    except Exception as e:
        print(f"  ❌ {source_name}: {e}")
        return pd.DataFrame()


def fetch_reg_gdelt(query, country, reg_type, source_name, retries=2):
    params = {
        "query": query, "mode": "artlist", "maxrecords": 10,
        "format": "json", "sort": "DateDesc", "timespan": "30d",
    }
    for attempt in range(retries + 1):
        try:
            r = requests.get(GDELT_URL, params=params, timeout=35)
            r.raise_for_status()
            if not r.text.strip():
                print(f"  ⚠️ {source_name}: 빈 응답 — 스킵")
                return pd.DataFrame()
            rows = []
            for a in r.json().get("articles", []):
                title = clean(a.get("title", ""))
                if not title or not is_english(title):
                    continue
                rows.append(make_reg_row(
                    country, reg_type,
                    pd.to_datetime(a.get("seendate", "")[:8], format="%Y%m%d", errors="coerce"),
                    title, a.get("url", ""), source_name,
                ))
            df = pd.DataFrame(rows)
            print(f"  ✅ {source_name}: {len(df)}건")
            return df
        except requests.exceptions.Timeout:
            if attempt < retries:
                wait = (attempt + 1) * 6
                print(f"  ⏳ {source_name}: {wait}초 후 재시도")
                time.sleep(wait)
            else:
                print(f"  ❌ {source_name}: 최종 타임아웃 — 스킵")
                return pd.DataFrame()
        except Exception as e:
            print(f"  ❌ {source_name}: {e}")
            return pd.DataFrame()
    return pd.DataFrame()


def fetch_serper_reg(query, country, reg_type, source_name, serper_api_key):
    try:
        r = requests.post(
            SERPER_URL,
            headers={"X-API-KEY": serper_api_key, "Content-Type": "application/json"},
            json={"q": query, "gl": "us", "hl": "en", "num": 10},
            timeout=20,
        )
        r.raise_for_status()
        rows = [make_reg_row(country, reg_type, parse_date(item.get("date")),
                             item.get("title", ""), item.get("link", ""), source_name)
                for item in r.json().get("news", []) if item.get("title")]
        df = pd.DataFrame(rows)
        print(f"  ✅ {source_name}: {len(df)}건")
        return df
    except Exception as e:
        print(f"  ❌ {source_name}: {e}")
        return pd.DataFrame()


# ============================================================
# 메인 실행
# ============================================================

def run():
    from dotenv import load_dotenv
    load_dotenv()

    NEWS_API_KEY   = os.getenv("NEWS_API_KEY")
    SERPER_API_KEY = os.getenv("SERPER_API_KEY")

    TODAY = datetime.today()

    D_START  = (TODAY - timedelta(days=365 * 3)).strftime("%Y%m%d")
    D_END    = TODAY.strftime("%Y%m%d")
    M_START  = (TODAY - timedelta(days=365 * 5)).strftime("%Y%m")
    M_END    = TODAY.strftime("%Y%m")
    FRED_START = (TODAY - timedelta(days=365 * 5)).strftime("%Y-%m-%d")
    FRED_END   = TODAY.strftime("%Y-%m-%d")
    Q_START  = f"{TODAY.year - 7}Q1"
    Q_END    = f"{TODAY.year}Q4"
    YF_START = (TODAY - timedelta(days=365 * 3)).strftime("%Y-%m-%d")
    YF_END   = TODAY.strftime("%Y-%m-%d")

    # src/data_intake/runner.py → parents[2] = team-a
    BASE_DIR = Path(__file__).resolve().parents[2]
    SAVE_DIR = BASE_DIR / "data" / "macro_data"
    SAVE_DIR.mkdir(parents=True, exist_ok=True)

    today_str = TODAY.strftime("%Y%m%d")

    # ============================================================
    # 1. ECOS
    # ============================================================
    print("\n📊 ECOS 데이터 수집 시작")

    show_item_codes("817Y002")

    daily_list = [
        normalize(fetch_ecos("817Y002", "D", D_START, D_END, "010210000", label="국고채_10년")),
        normalize(fetch_ecos("817Y002", "D", D_START, D_END, "010200000", label="국고채_3년")),
        normalize(fetch_ecos("817Y002", "D", D_START, D_END, "010101000", label="콜금리")),
        normalize(fetch_ecos("817Y002", "D", D_START, D_END, "010502000", label="CD금리_91일")),
        normalize(fetch_ecos("817Y002", "D", D_START, D_END, "010300000", label="회사채_AA-")),
        normalize(fetch_ecos("817Y002", "D", D_START, D_END, "010320000", label="회사채_BBB-")),
        normalize(fetch_ecos("731Y001", "D", D_START, D_END, "0000001",   label="원달러")),
        normalize(fetch_ecos("731Y001", "D", D_START, D_END, "0000003",   label="원유로")),
        normalize(fetch_ecos("731Y001", "D", D_START, D_END, "0000002",   label="원엔_100")),
        normalize(fetch_ecos("731Y001", "D", D_START, D_END, "0000053",   label="원위안")),
    ]

    df_daily = merge_dfs([df for df in daily_list if df is not None and not df.empty])
    if df_daily is not None:
        df_daily = normalize(df_daily)
        if "국고채_3년" in df_daily.columns:
            if "회사채_AA-" in df_daily.columns:
                df_daily["신용스프레드_AA-"] = df_daily["회사채_AA-"] - df_daily["국고채_3년"]
            if "회사채_BBB-" in df_daily.columns:
                df_daily["신용스프레드_BBB-"] = df_daily["회사채_BBB-"] - df_daily["국고채_3년"]
        print("📊 ECOS 일별 완료")

    time.sleep(0.3)

    monthly_list = [
        normalize(fetch_ecos("722Y001", "M", M_START, M_END, "0101000",     label="한국_기준금리")),
        normalize(fetch_ecos("901Y027", "M", M_START, M_END, "I61BC",       label="실업률")),
        normalize(fetch_ecos("901Y027", "M", M_START, M_END, "I61E",        label="고용률_15세이상")),
        normalize(fetch_ecos("512Y013", "M", M_START, M_END, "99988", "AA", label="BSI_전산업_실적")),
        normalize(fetch_ecos("512Y014", "M", M_START, M_END, "99988", "BA", label="BSI_전산업_전망")),
        normalize(fetch_ecos("901Y009", "M", M_START, M_END, "0",           label="CPI_전년비")),
        normalize(fetch_ecos("732Y001", "M", M_START, M_END, "99",          label="외환보유액_백만달러")),
    ]

    df_monthly = merge_dfs([df for df in monthly_list if df is not None and not df.empty])
    if df_monthly is not None:
        df_monthly = normalize(df_monthly)

    quarterly_list = [
        normalize(fetch_ecos("200Y102", "Q", Q_START, Q_END, "10111", label="GDP성장률_전기비")),
        normalize(fetch_ecos("200Y102", "Q", Q_START, Q_END, "10211", label="GDP성장률_전년비")),
    ]

    df_quarterly = merge_dfs([df for df in quarterly_list if df is not None and not df.empty])
    if df_quarterly is not None:
        df_quarterly = normalize(df_quarterly)

    validate_dataset(df_daily,     "ecos_daily")
    validate_dataset(df_monthly,   "ecos_monthly")
    validate_dataset(df_quarterly, "ecos_quarterly")

    for file in SAVE_DIR.glob("ecos_*.csv"):
        file.unlink()
    for name, df in [("일별", df_daily), ("월별", df_monthly), ("분기별", df_quarterly)]:
        if df is not None and not df.empty:
            fname = SAVE_DIR / f"ecos_{name}_{today_str}.csv"
            df.to_csv(fname, index=False, encoding="utf-8-sig")
            print(f"✅ 저장 완료: {fname}")

    print("🎉 ECOS 완료")

    # ============================================================
    # 2. 외부 거시지표 (FRED + yfinance + OECD)
    # ============================================================
    print("\n📊 외부 거시지표 수집 시작")

    ext_daily_list = [
        fetch_yf("^TNX",     "미국_국채_10년",  YF_START, YF_END),
        fetch_yf("^IRX",     "미국_국채_13주",  YF_START, YF_END),
        fetch_yf("DX-Y.NYB", "달러인덱스_DXY",  YF_START, YF_END),
        fetch_yf("CL=F",     "유가_WTI",        YF_START, YF_END),
        fetch_yf("BZ=F",     "유가_Brent",      YF_START, YF_END),
        fetch_yf("NG=F",     "천연가스",        YF_START, YF_END),
        fetch_yf("HG=F",     "구리",            YF_START, YF_END),
    ]

    df_ext_daily = merge_dfs([normalize(df) for df in ext_daily_list if df is not None and not df.empty])
    if df_ext_daily is not None:
        df_ext_daily = normalize(df_ext_daily)
        print("📊 외부 일별 완료")

    time.sleep(0.3)

    ext_monthly_list = [
        fetch_fred("FEDFUNDS",        "미국_기준금리_FFR",     FRED_START, FRED_END),
        fetch_fred("EFFR",            "미국_콜금리_EFFR",      FRED_START, FRED_END),
        fetch_fred("DTB3",            "미국_단기금리_3M",      FRED_START, FRED_END),
        fetch_fred("SOFR",            "미국_SOFR",             FRED_START, FRED_END),
        fetch_fred("BAMLC0A1CAAAEY",  "미국_회사채_AAA",       FRED_START, FRED_END),  # ✅ 수정
        fetch_fred("BAMLC0A4CBBBEY",  "미국_회사채_BBB",       FRED_START, FRED_END),  # ✅ 수정
        fetch_fred("BAMLH0A0HYM2",    "미국_하이일드_스프레드", FRED_START, FRED_END),
        fetch_fred("BAMLC0A0CM",      "미국_IG_스프레드",      FRED_START, FRED_END),
        fetch_fred("UNRATE",          "미국_실업률",           FRED_START, FRED_END),
        fetch_fred("EMRATIO",         "미국_고용률",           FRED_START, FRED_END),
        fetch_fred("BSCICP03USM665S", "미국_기업심리_BSI대용", FRED_START, FRED_END),
        fetch_oecd_cli("KOR", "OECD_CLI_한국", M_START + "01", M_END + "01"),
        fetch_oecd_cli("USA", "OECD_CLI_미국", M_START + "01", M_END + "01"),
        fetch_oecd_cli("G20", "G20_CLI",       M_START + "01", M_END + "01"),
    ]

    df_ext_monthly = merge_dfs([normalize(df) for df in ext_monthly_list if df is not None and not df.empty])
    if df_ext_monthly is not None:
        df_ext_monthly = normalize(df_ext_monthly)
        print("📊 외부 월별 완료")

    if df_ext_daily is not None:
        validate_dataset(df_ext_daily, "ext_daily")
    if df_ext_monthly is not None and not df_ext_monthly.empty:
        validate_dataset(df_ext_monthly, "ext_monthly")
    else:
        print("⚠️ ext_monthly 데이터 없음 → 검증 생략")

    for file in SAVE_DIR.glob("ext_*.csv"):
        file.unlink()
    for name, df in [("일별", df_ext_daily), ("월별", df_ext_monthly)]:
        if df is not None and not df.empty:
            fname = SAVE_DIR / f"ext_{name}_{today_str}.csv"
            df.to_csv(fname, index=False, encoding="utf-8-sig")
            print(f"✅ 저장 완료: {fname}")

    print("🎉 외부 거시지표 완료")

    # ============================================================
    # 3. 희토류 + 헬륨
    # ============================================================
    print("\n🪨 희토류 + 헬륨 수집 시작")

    df_re_fred = fetch_rare_earth_fred()
    df_re_smm  = fetch_all_smm(TODAY)
    df_re_usgs = fetch_usgs_rare_earth()

    rare_frames = []
    for df, src in [(df_re_fred, "FRED"), (df_re_smm, "SMM"), (df_re_usgs, "USGS")]:
        if df is not None and not df.empty:
            tmp = normalize_rare_earth(df.copy())
            tmp["source"] = src
            rare_frames.append(tmp)

    for file in SAVE_DIR.glob("희토류_*.csv"):
        file.unlink()
    if rare_frames:
        df_rare_all = pd.concat(rare_frames, ignore_index=True, sort=False)
        fname = SAVE_DIR / f"희토류_{today_str}.csv"
        df_rare_all.to_csv(fname, index=False, encoding="utf-8-sig")
        print(f"✅ 저장 완료: {fname}")
    else:
        print("⚠️ 희토류 데이터 없음")

    df_he_usgs = fetch_usgs_helium()
    df_he_blm  = fetch_blm_helium(TODAY)
    df_he_news = fetch_helium_news()

    helium_frames = []
    for df, src in [(df_he_usgs, "USGS"), (df_he_blm, "BLM"), (df_he_news, "GDELT")]:
        if df is not None and not df.empty:
            tmp = normalize_helium(df.copy())
            tmp["source"] = src
            helium_frames.append(tmp)

    for file in SAVE_DIR.glob("헬륨_*.csv"):
        file.unlink()
    if helium_frames:
        df_helium_all = pd.concat(helium_frames, ignore_index=True, sort=False)
        fname = SAVE_DIR / f"헬륨_{today_str}.csv"
        df_helium_all.to_csv(fname, index=False, encoding="utf-8-sig")
        print(f"✅ 저장 완료: {fname}")
    else:
        print("⚠️ 헬륨 데이터 없음")

    print("🎉 희토류 + 헬륨 완료")

    # ============================================================
    # 4. 외신 뉴스
    # ============================================================
    print("\n📰 외신 뉴스 수집 시작")

    news_dfs = []
    for label, kw in NEWS_GDELT_QUERIES.items():
        df = fetch_news_gdelt_ext(kw, label)
        if not df.empty:
            news_dfs.append(df)
        time.sleep(6)

    for category in RSS_FEEDS:
        df = fetch_rss(category, TODAY)
        if not df.empty:
            news_dfs.append(df)
        time.sleep(1)

    for file in SAVE_DIR.glob("뉴스_*.csv"):
        file.unlink()
    if news_dfs:
        df_news = pd.concat(news_dfs, ignore_index=True)
        df_news["_key"] = df_news["title"].str[:40].str.lower()
        df_news = (df_news.drop_duplicates(subset=["_key"])
                          .drop(columns=["_key"])
                          .sort_values(["category", "date"], ascending=[True, False])
                          .reset_index(drop=True))
        fname = SAVE_DIR / f"뉴스_{today_str}.csv"
        df_news.to_csv(fname, index=False, encoding="utf-8-sig")
        print(f"✅ 저장 완료: {fname} ({len(df_news)}건)")
    else:
        print("⚠️ 외신 뉴스 없음")

    print("🎉 외신 뉴스 완료")

    # ============================================================
    # 5. 규제 공고
    # ============================================================
    print("\n⚖️ 규제 공고 수집 시작")

    print("⏳ GDELT rate limit 회피 대기 (10초)...")
    time.sleep(10)

    reg_dfs = []

    print("\n▶ NewsAPI 수집 중...")
    for query, country, reg_type, source in NEWSAPI_QUERIES:
        df = fetch_newsapi_reg(query, country, reg_type, source, NEWS_API_KEY)
        if not df.empty:
            reg_dfs.append(df)
        time.sleep(0.5)

    print("\n▶ GDELT 규제 수집 중...")
    for query, country, reg_type, source in REG_GDELT_QUERIES:
        df = fetch_reg_gdelt(query, country, reg_type, source)
        if not df.empty:
            reg_dfs.append(df)
        time.sleep(6)

    print("\n▶ Serper 수집 중...")
    for query, country, reg_type, source in SERPER_QUERIES:
        df = fetch_serper_reg(query, country, reg_type, source, SERPER_API_KEY)
        if not df.empty:
            reg_dfs.append(df)
        time.sleep(0.5)

    since_180d = (TODAY - timedelta(days=180)).strftime("%Y-%m-%d")

    for file in SAVE_DIR.glob("규제_*.csv"):
        file.unlink()
    if reg_dfs:
        df_reg = pd.concat(reg_dfs, ignore_index=True)
        df_reg = df_reg[
            df_reg["date"].isna() | (df_reg["date"] >= pd.Timestamp(since_180d))
        ]
        df_reg["_key"] = df_reg["title"].str[:60].str.lower().str.strip()
        df_reg = (df_reg.drop_duplicates(subset=["_key"])
                        .drop(columns=["_key"])
                        .sort_values(["country", "type", "date"], ascending=[True, True, False])
                        .reset_index(drop=True))
        fname = SAVE_DIR / f"규제_{today_str}.csv"
        df_reg.to_csv(fname, index=False, encoding="utf-8-sig")
        print(f"✅ 저장 완료: {fname} ({len(df_reg)}건)")
    else:
        print("⚠️ 규제 데이터 없음")

    print("🎉 규제 공고 완료")

    # ============================================================
    # 완료 요약
    # ============================================================
    print(f"\n{'='*50}")
    print(f"🏁 전체 데이터 수집 완료")
    print(f"📁 저장 위치: {SAVE_DIR}")
    print(f"{'='*50}")
    for f in sorted(SAVE_DIR.glob(f"*_{today_str}.csv")):
        size_kb = f.stat().st_size / 1024
        print(f"  {f.name} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    run()