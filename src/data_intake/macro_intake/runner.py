# runner.py

import io
import json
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
from common.data_paths import macro_common_dir
from .worldmonitor_fallbacks import (
    fetch_semiconductor_worldmonitor_news,
    fetch_regulatory_worldmonitor_fallback,
    collect_semiconductor_supply_chain_risks,
)
from . import material_collectors
from .manual_macro_signals import build_bigtech_credit_macro_signals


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
    params = {
        "query": "helium price OR helium shortage OR helium supply sourcelang:english",
        "mode": "artlist", "maxrecords": 5, "format": "json",
        "sort": "DateDesc", "timespan": "90d",
    }
    data, err = _gdelt_get(params, timeout=30)
    if err:
        print(f"  ⚠️ GDELT 헬륨 뉴스 스킵: {err}")
        return pd.DataFrame()

    rows = []
    for a in (data or {}).get("articles", []):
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


# ============================================================
# 외신 뉴스 수집 함수
# ============================================================

GDELT_URL   = "https://api.gdeltproject.org/api/v2/doc/doc"
NEWSAPI_URL = "https://newsapi.org/v2/everything"
SERPER_URL  = "https://google.serper.dev/news"
SERPER_SEARCH_URL = "https://google.serper.dev/search"

# GDELT는 공개 API라 짧은 시간에 여러 번 호출하면 429가 자주 발생한다.
# 기본값을 보수적으로 둬서 macro intake 전체가 실패하지 않도록 한다.
_GDELT_LAST_REQUEST_TS = 0.0


def _env_float(name, default):
    try:
        return float(os.getenv(name, str(default)))
    except Exception:
        return float(default)


def _env_bool(name, default=True):
    raw = os.getenv(name)
    if raw is None:
        return bool(default)
    return str(raw).strip().lower() not in {"0", "false", "no", "off", ""}


def _valid_api_key(value):
    if value is None:
        return False
    text = str(value).strip()
    if not text:
        return False
    placeholders = {"none", "null", "na", "n/a", "your_key", "your-api-key", "여기에_실제키"}
    return text.lower() not in placeholders


def _today_stage_files(save_dir: Path, today_str: str) -> dict[str, Path | None]:
    """Return today's canonical macro output files if they exist.

    Data Intake is expensive because ECOS/FRED/OECD/GDELT/RSS/USGS are all
    external calls. This helper lets the pipeline reuse same-day outputs and
    prevents Chair runs from recollecting the same data repeatedly.
    """
    wanted = {
        "ecos_daily": f"ecos_일별_{today_str}.csv",
        "ecos_monthly": f"ecos_월별_{today_str}.csv",
        "ecos_quarterly": f"ecos_분기별_{today_str}.csv",
        "ext_daily": f"ext_일별_{today_str}.csv",
        "ext_monthly": f"ext_월별_{today_str}.csv",
        "rare_earth": f"희토류_{today_str}.csv",
        "helium": f"헬륨_{today_str}.csv",
        "supply_chain": f"반도체_공급망_리스크_{today_str}.csv",
        "news": f"뉴스_{today_str}.csv",
        "regulation": f"규제_{today_str}.csv",
    }
    out: dict[str, Path | None] = {}
    for key, name in wanted.items():
        path = save_dir / name
        out[key] = path if path.exists() and path.stat().st_size > 0 else None
    return out


def _reuse_today_outputs_if_complete(save_dir: Path, today_str: str) -> bool:
    if not _env_bool("MACRO_REUSE_TODAY_OUTPUTS", True):
        return False
    if _env_bool("MACRO_FORCE_REFRESH", False):
        return False
    files = _today_stage_files(save_dir, today_str)
    missing = [key for key, path in files.items() if path is None]
    if missing:
        return False
    print("\n♻️ Macro Intake: 오늘 날짜 산출물이 이미 모두 있어 재수집을 생략합니다.")
    print("   강제 재수집이 필요하면 PowerShell에서 $env:MACRO_FORCE_REFRESH='1' 설정 후 재실행하세요.")
    for key, path in files.items():
        if path is not None:
            print(f"  - {key}: {path.name} ({path.stat().st_size / 1024:.1f} KB)")
    return True


def _write_run_summary(save_dir: Path, today_str: str) -> None:
    files = sorted(save_dir.glob(f"*_{today_str}.csv"))
    rows = []
    for path in files:
        rows.append({
            "file": path.name,
            "size_kb": round(path.stat().st_size / 1024, 2),
            "modified_at": datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        })
    if rows:
        pd.DataFrame(rows).to_csv(save_dir / f"macro_run_summary_{today_str}.csv", index=False, encoding="utf-8-sig")
    payload = {
        "date": today_str,
        "save_dir": str(save_dir),
        "file_count": len(rows),
        "files": rows,
        "notes": [
            "GDELT/Serper/NewsAPI failures are non-fatal because RSS, Google News RSS, official fallback, USGS, FRED and PortWatch layers are merged.",
            "SMM login-protected prices are not bypassed. Use SMM_COOKIE or SMM_BEARER_TOKEN only with legitimate access.",
            "Set MACRO_FORCE_REFRESH=1 to force full recollection; otherwise same-day outputs are reused to avoid bottlenecks.",
        ],
    }
    summary_json = save_dir / f"macro_run_summary_{today_str}.json"
    summary_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    # Dashboard/agent loaders can now use stable latest pointers without guessing today's filename.
    (save_dir / "macro_run_summary_latest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if rows:
        pd.DataFrame(rows).to_csv(save_dir / "macro_run_summary_latest.csv", index=False, encoding="utf-8-sig")


def _gdelt_get(params, *, timeout=35):
    global _GDELT_LAST_REQUEST_TS

    if not _env_bool("MACRO_ENABLE_GDELT", True):
        return None, "disabled"

    min_interval = _env_float("MACRO_GDELT_MIN_INTERVAL_SEC", 15)
    elapsed = time.time() - _GDELT_LAST_REQUEST_TS
    if elapsed < min_interval:
        time.sleep(min_interval - elapsed + random.uniform(0.3, 1.2))

    try:
        response = requests.get(GDELT_URL, params=params, timeout=timeout)
        _GDELT_LAST_REQUEST_TS = time.time()

        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            wait = float(retry_after) if retry_after and str(retry_after).isdigit() else max(min_interval * 2, 30)
            return None, f"rate_limited_429_wait_{int(wait)}s"

        if not response.text.strip():
            return None, "empty_response"

        response.raise_for_status()

        try:
            return response.json(), None
        except Exception as exc:
            preview = response.text[:160].replace("\n", " ")
            return None, f"json_parse_error: {exc}; preview={preview}"

    except requests.exceptions.Timeout:
        return None, "timeout"
    except Exception as exc:
        return None, str(exc)

NEWS_GDELT_QUERIES = {
    "반도체_수출규제": "semiconductor export control advanced chips entity list",
    "반도체_공급망":   "semiconductor supply chain HBM DRAM memory advanced packaging",
    "AI_데이터센터":   "artificial intelligence datacenter GPU HBM power demand semiconductor",
    "미중_무역":       "United States China trade tariff export controls semiconductors",
    "Fed_금리":        "Federal Reserve interest rates FOMC policy",
    "지정학_리스크":   "Taiwan Korea Japan sanctions geopolitical risk semiconductor",
    "원자재_에너지":   "copper oil rare earth helium commodity prices semiconductor",
}

RSS_FEEDS = {
    "반도체_공급망": [
        "https://feeds.reuters.com/reuters/technologyNews",
        "https://www.semiconductordigest.com/feed/",
        "https://www.tomshardware.com/feeds/all",
        "https://www.semianalysis.com/feed",
    ],
    "AI_데이터센터": [
        "https://www.tomshardware.com/feeds/all",
        "https://www.semianalysis.com/feed",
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
    "반도체_공급망":  ["semiconductor", "chip", "DRAM", "HBM", "memory", "supply chain", "packaging", "foundry"],
    "AI_데이터센터":  ["AI", "GPU", "datacenter", "data center", "HBM", "semiconductor", "chip"],
    "미중_무역":      ["China", "tariff", "trade war", "export control", "United States", "US-China"],
    "Fed_금리":       ["Fed", "Federal Reserve", "interest rate", "FOMC", "rate hike", "rate cut"],
    "지정학_리스크":  ["geopolitic", "Taiwan", "sanction", "export ban", "Korea", "Japan"],
    "원자재_에너지":  ["copper", "oil", "natural gas", "rare earth", "helium", "gallium", "germanium", "commodity"],
}


def fetch_news_gdelt_ext(keyword, label, retries=None):
    if retries is None:
        retries = 1 if _env_bool("MACRO_GDELT_RETRY_ON_429", False) else 0
    params = {
        "query": f"{keyword} sourcelang:english",
        "mode": "artlist", "maxrecords": int(os.getenv("MACRO_GDELT_MAXRECORDS", "5")),
        "format": "json", "sort": "DateDesc", "timespan": "30d",
    }
    for attempt in range(retries + 1):
        data, err = _gdelt_get(params, timeout=35)
        if err:
            if "rate_limited_429" in err and attempt < retries:
                wait = _env_float("MACRO_GDELT_429_SLEEP_SEC", 35)
                print(f"  ⏳ GDELT [{label}] 429 회피 대기 {int(wait)}초")
                time.sleep(wait + random.uniform(1, 3))
                continue
            print(f"  ⚠️ GDELT [{label}] 스킵: {err}")
            return pd.DataFrame()

        rows = []
        for a in (data or {}).get("articles", []):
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
    ("export controls semiconductor advanced chips BIS entity list sourcelang:english",       "미국", "수출규제", "GDELT_미국수출"),
    ("United States EPA greenhouse gas PFAS chemical regulation semiconductor sourcelang:english", "미국", "환경규제", "GDELT_미국환경"),
    ("China export controls gallium germanium rare earth semiconductor MOFCOM sourcelang:english", "중국", "수출규제", "GDELT_중국수출"),
    ("China carbon emissions trading environmental regulation MEE sourcelang:english",        "중국", "환경규제", "GDELT_중국환경"),
    ("Japan METI export controls semiconductor technology restrictions sourcelang:english",    "일본", "수출규제", "GDELT_일본수출"),
    ("Japan carbon climate green transformation environmental regulation sourcelang:english",  "일본", "환경규제", "GDELT_일본환경"),
    ("European Union dual use export control sanctions semiconductor regulation sourcelang:english", "EU", "수출규제", "GDELT_EU수출"),
    ("European Union CBAM carbon border adjustment ETS Green Deal regulation sourcelang:english",    "EU", "환경규제", "GDELT_EU환경"),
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
    if not _env_bool("MACRO_ENABLE_NEWSAPI", True):
        print(f"  ⚠️ {source_name}: NewsAPI 비활성화 → skip")
        return pd.DataFrame()
    if not _valid_api_key(news_api_key):
        print(f"  ⚠️ {source_name}: NEWS_API_KEY 없음/미설정 → skip")
        return pd.DataFrame()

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


def fetch_reg_gdelt(query, country, reg_type, source_name, retries=None):
    if retries is None:
        retries = 1 if _env_bool("MACRO_GDELT_RETRY_ON_429", False) else 0
    # REG_GDELT_QUERIES already includes sourcelang filters.
    params = {
        "query": query, "mode": "artlist", "maxrecords": int(os.getenv("MACRO_GDELT_MAXRECORDS", "5")),
        "format": "json", "sort": "DateDesc", "timespan": "30d",
    }
    for attempt in range(retries + 1):
        data, err = _gdelt_get(params, timeout=35)
        if err:
            if "rate_limited_429" in err and attempt < retries:
                wait = _env_float("MACRO_GDELT_429_SLEEP_SEC", 35)
                print(f"  ⏳ {source_name}: 429 회피 대기 {int(wait)}초")
                time.sleep(wait + random.uniform(1, 3))
                continue
            print(f"  ⚠️ {source_name}: GDELT 스킵: {err}")
            return pd.DataFrame()

        rows = []
        for a in (data or {}).get("articles", []):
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
    return pd.DataFrame()

def fetch_serper_reg(query, country, reg_type, source_name, serper_api_key):
    if not _env_bool("MACRO_ENABLE_SERPER", True):
        print(f"  ⚠️ {source_name}: Serper 비활성화 → skip")
        return pd.DataFrame()

    if not _valid_api_key(serper_api_key):
        print(f"  ⚠️ {source_name}: SERPER_API_KEY 없음/미설정 → skip")
        return pd.DataFrame()

    headers = {
        "X-API-KEY": str(serper_api_key).strip(),
        "Content-Type": "application/json",
    }

    # Serper news endpoint is sensitive to very complex Google syntax.
    # Try original query first, then a simplified query, then general search endpoint.
    simplified_query = re.sub(r"\s+OR\s+", " ", query, flags=re.I)
    simplified_query = re.sub(r"site:[^\s]+", "", simplified_query).strip() or query

    attempts = [
        (SERPER_URL, query, "news-original"),
        (SERPER_URL, simplified_query, "news-simplified"),
        (SERPER_SEARCH_URL, simplified_query, "search-fallback"),
    ]

    last_error = ""
    for endpoint, q, mode in attempts:
        try:
            r = requests.post(
                endpoint,
                headers=headers,
                json={"q": q, "gl": "us", "hl": "en", "num": 10, "tbs": "qdr:m"},
                timeout=25,
            )
            if r.status_code == 400:
                last_error = (r.text or "400 Bad Request")[:220].replace("\n", " ")
                continue
            if r.status_code in {401, 403}:
                print(f"  ⚠️ {source_name}: Serper 인증/권한 오류 {r.status_code} → API 키 확인")
                return pd.DataFrame()
            r.raise_for_status()
            payload = r.json()

            items = payload.get("news") or payload.get("organic") or []
            rows = []
            for item in items:
                title = item.get("title", "")
                link = item.get("link") or item.get("url") or ""
                date_raw = item.get("date") or item.get("publishedDate") or item.get("snippetDate")
                rows.append(make_reg_row(country, reg_type, parse_date(date_raw), title, link, source_name))
            df = pd.DataFrame([row for row in rows if row.get("title")])
            print(f"  ✅ {source_name}: {len(df)}건 ({mode})")
            return df
        except Exception as e:
            last_error = str(e)
            continue

    print(f"  ⚠️ {source_name}: Serper 스킵: {last_error}")
    return pd.DataFrame()


# ============================================================
# 메인 실행
# ============================================================

def run():
    from dotenv import load_dotenv
    load_dotenv()

    NEWS_API_KEY   = os.getenv("NEWS_API_KEY")
    SERPER_API_KEY = os.getenv("SERPER_API_KEY")

    # Use Korea Standard Time by default so file names reflect the user's local execution date.
    tz_hours = int(os.getenv("MACRO_INTAKE_TZ_HOURS", "9"))
    TODAY = datetime.now(timezone(timedelta(hours=tz_hours))).replace(tzinfo=None)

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

    # Macro 원천 데이터는 전역 공통 경로 하나로 통일한다.
    # Canonical: data/_global_common/macro
    SAVE_DIR = macro_common_dir(create=True)

    today_str = TODAY.strftime("%Y%m%d")

    if _reuse_today_outputs_if_complete(SAVE_DIR, today_str):
        _write_run_summary(SAVE_DIR, today_str)
        return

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

    df_re_fred = material_collectors.fetch_rare_earth_fred(TODAY)
    df_re_smm  = material_collectors.fetch_all_smm(TODAY)
    df_re_usgs = material_collectors.fetch_usgs_rare_earth(TODAY)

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

    df_he_usgs = material_collectors.fetch_usgs_helium(TODAY)
    df_he_blm  = material_collectors.fetch_blm_helium(TODAY)
    df_he_news = material_collectors.fetch_helium_news(TODAY)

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
    # 3-1. WorldMonitor 참고형 반도체 공급망/소재/항만 리스크 보강
    # ============================================================
    print("\n🧭 반도체 공급망/소재/항만 리스크 보강 수집 시작")
    df_supply_risk = collect_semiconductor_supply_chain_risks(TODAY)
    for file in SAVE_DIR.glob("반도체_공급망_리스크_*.csv"):
        file.unlink()
    if df_supply_risk is not None and not df_supply_risk.empty:
        fname = SAVE_DIR / f"반도체_공급망_리스크_{today_str}.csv"
        df_supply_risk.to_csv(fname, index=False, encoding="utf-8-sig")
        print(f"✅ 저장 완료: {fname} ({len(df_supply_risk)}건)")
    else:
        print("⚠️ 반도체 공급망/소재/항만 리스크 보강 데이터 없음")

    # ============================================================
    # 3-2. 업로드 리서치 기반 AI/크레딧 스프레드 리스크 보강
    # ============================================================
    print("\n🏦 AI/빅테크 크레딧 스프레드 리스크 보강 저장")
    df_bigtech_credit = build_bigtech_credit_macro_signals(TODAY)
    for file in SAVE_DIR.glob("AI_크레딧_리스크_*.csv"):
        file.unlink()
    if df_bigtech_credit is not None and not df_bigtech_credit.empty:
        fname = SAVE_DIR / f"AI_크레딧_리스크_{today_str}.csv"
        df_bigtech_credit.to_csv(fname, index=False, encoding="utf-8-sig")
        print(f"✅ 저장 완료: {fname} ({len(df_bigtech_credit)}건)")
    else:
        print("⚠️ AI/빅테크 크레딧 스프레드 리스크 보강 데이터 없음")

    # ============================================================
    # 4. 외신 뉴스
    # ============================================================
    print("\n📰 외신 뉴스 수집 시작")

    news_dfs = []
    for label, kw in NEWS_GDELT_QUERIES.items():
        df = fetch_news_gdelt_ext(kw, label)
        if not df.empty:
            news_dfs.append(df)
        time.sleep(_env_float("MACRO_GDELT_LOOP_SLEEP_SEC", 2))

    for category in RSS_FEEDS:
        df = fetch_rss(category, TODAY)
        if not df.empty:
            news_dfs.append(df)
        time.sleep(1)

    # GDELT/Reuters RSS가 막히거나 부족할 때 WorldMonitor 참고형 Google News/RSS fallback 추가
    df_wm_news = fetch_semiconductor_worldmonitor_news(TODAY)
    for file in SAVE_DIR.glob("반도체_뉴스_fallback_*.csv"):
        file.unlink()
    if df_wm_news is not None and not df_wm_news.empty:
        wm_news_path = SAVE_DIR / f"반도체_뉴스_fallback_{today_str}.csv"
        df_wm_news.to_csv(wm_news_path, index=False, encoding="utf-8-sig")
        print(f"✅ 보조 저장 완료: {wm_news_path} ({len(df_wm_news)}건)")
        news_dfs.append(df_wm_news)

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

    if _env_bool("MACRO_GDELT_PRE_WAIT", False):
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
        time.sleep(_env_float("MACRO_GDELT_LOOP_SLEEP_SEC", 2))

    print("\n▶ Serper 수집 중...")
    for query, country, reg_type, source in SERPER_QUERIES:
        df = fetch_serper_reg(query, country, reg_type, source, SERPER_API_KEY)
        if not df.empty:
            reg_dfs.append(df)
        time.sleep(0.5)

    print("\n▶ WorldMonitor 참고형 공식/RSS 규제 fallback 수집 중...")
    df_wm_reg = fetch_regulatory_worldmonitor_fallback(TODAY)
    for file in SAVE_DIR.glob("규제_fallback_*.csv"):
        file.unlink()
    if df_wm_reg is not None and not df_wm_reg.empty:
        wm_reg_path = SAVE_DIR / f"규제_fallback_{today_str}.csv"
        df_wm_reg.to_csv(wm_reg_path, index=False, encoding="utf-8-sig")
        print(f"✅ 보조 저장 완료: {wm_reg_path} ({len(df_wm_reg)}건)")
        reg_dfs.append(df_wm_reg)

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


# ---------------------------------------------------------------------
# AlphaProve unified data_intake wrapper
# ---------------------------------------------------------------------
def run_macro_intake(company_dir: str | None = None, company: str | None = None, **_: object):
    import json
    from datetime import datetime
    from common.data_paths import company_agent_dir

    out_dir = company_agent_dir(company_dir or "global", "macro", create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)
    status = "OK"
    error = None
    try:
        result = run()
    except Exception as exc:
        result = None
        status = "PARTIAL"
        error = str(exc)

    manifest = {
        "agent": "macro",
        "status": status,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "company_dir": company_dir,
        "company": company,
        "result_type": type(result).__name__,
        "error": error,
        "principle": "macro_intake 기존 run()을 unified data_intake에서 호출",
    }
    path = out_dir / "macro_intake_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Macro Intake] manifest 저장: {path}")
    return manifest


def run_intake(company_dir: str | None = None, company: str | None = None, **kwargs: object):
    return run_macro_intake(company_dir=company_dir, company=company, **kwargs)
