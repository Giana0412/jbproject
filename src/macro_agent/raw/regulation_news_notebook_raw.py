"""
외신 뉴스 + 규제 공고 통합 수집기
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[외신 뉴스]  GDELT + RSS  — 반도체/금리/지정학/무역
[규제 공고]  NewsAPI + GDELT + Serper.dev  — 수출규제/환경규제

필요 패키지:
    pip install requests feedparser pandas

API 키 설정 (규제 공고 수집에 필요, 없으면 해당 소스 자동 스킵):
    Windows : set NEWS_API_KEY=your_key  /  set SERPER_API_KEY=your_key
    Mac/Linux: export NEWS_API_KEY=your_key  /  export SERPER_API_KEY=your_key
    또는 아래 변수에 직접 입력
"""

import os
import re
import time
import requests
import feedparser
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
load_dotenv()

TODAY     = datetime.today()
today_str = TODAY.strftime("%Y%m%d")
SINCE_30D = (TODAY - timedelta(days=30)).strftime("%Y-%m-%d")
SINCE_90D = (TODAY - timedelta(days=90)).strftime("%Y-%m-%d")

# ── API 키 ───────────────────────────────────────────────────
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
SERPER_API_KEY = os.getenv("SERPER_API_KEY")

if not NEWS_API_KEY:
    raise ValueError("❌ NEWS_API_KEY 없음 (.env 확인)")

if not SERPER_API_KEY:
    raise ValueError("❌ SERPER_API_KEY 없음 (.env 확인)")

GDELT_URL   = "https://api.gdeltproject.org/api/v2/doc/doc"
NEWSAPI_URL = "https://newsapi.org/v2/everything"
SERPER_URL  = "https://google.serper.dev/news"


# ════════════════════════════════════════════
#  공통 유틸
# ════════════════════════════════════════════

def is_english(text: str, threshold=0.7) -> bool:
    """ASCII 비율로 영어 여부 판별"""
    if not text:
        return False
    ascii_count = sum(1 for c in text if ord(c) < 128)
    return (ascii_count / len(text)) > threshold


def clean(text, limit=250):
    """HTML 태그 및 특수문자 제거"""
    text = re.sub(r"<[^>]+>", "", text or "")
    return re.sub(r"\s+", " ", text).strip()[:limit]


def parse_date(raw):
    try:
        return pd.to_datetime(raw, utc=True).tz_localize(None)
    except Exception:
        return pd.NaT


def make_reg_row(country, reg_type, date, title, url, source):
    """규제 공고용 행 생성"""
    return {
        "country": country, "type": reg_type,
        "date": date, "title": clean(title),
        "url": url, "source": source,
    }


# ════════════════════════════════════════════
#  ① 외신 뉴스 — GDELT
# ════════════════════════════════════════════

NEWS_GDELT_QUERIES = {
    "반도체_수출규제": "semiconductor export control ban restriction chip fab",
    "반도체_공급망":   "semiconductor supply chain shortage HBM DRAM memory",
    "미중_무역":       "US China trade tariff technology restriction export ban",
    "Fed_금리":        "Federal Reserve interest rate FOMC decision monetary policy",
    "지정학_리스크":   "geopolitical risk Taiwan Korea Japan rare earth sanction",
    "원자재_에너지":   "copper oil natural gas rare earth commodity price",
}


def fetch_news_gdelt(keyword: str, label: str, max_results=10) -> pd.DataFrame:
    params = {
        "query":      f"{keyword} sourcelang:english",
        "mode":       "artlist",
        "maxrecords": max_results,
        "format":     "json",
        "sort":       "DateDesc",
        "timespan":   "30d",
    }
    try:
        r = requests.get(GDELT_URL, params=params, timeout=25)
        r.raise_for_status()
        articles = r.json().get("articles", [])

        rows = []
        for a in articles:
            title = clean(a.get("title", ""))
            if not is_english(title):
                continue
            rows.append({
                "source":   "GDELT",
                "category": label,
                "date":     a.get("seendate", "")[:8],
                "title":    title,
                "url":      a.get("url", ""),
                "domain":   a.get("domain", ""),
            })

        df = pd.DataFrame(rows)
        if not df.empty:
            df["date"] = pd.to_datetime(df["date"], format="%Y%m%d", errors="coerce")
            df = df.dropna(subset=["date"]).sort_values("date", ascending=False).reset_index(drop=True)

        print(f"  ✅ GDELT [{label}] {len(df)}건")
        return df

    except Exception as e:
        print(f"  ❌ GDELT [{label}] 오류: {e}")
        return pd.DataFrame()


# ════════════════════════════════════════════
#  ② 외신 뉴스 — RSS
# ════════════════════════════════════════════

RSS_FEEDS = {
    "반도체_공급망": [
        "https://feeds.reuters.com/reuters/technologyNews",
        "https://www.semiconductordigest.com/feed/",
        "https://feeds.feedburner.com/AnandTech",
        "https://electronicsweekly.com/news/feed",
    ],
    "미중_무역": [
        "https://feeds.reuters.com/reuters/businessNews",
        "https://feeds.bloomberg.com/markets/news.rss",
        "https://www.scmp.com/rss/4/feed",
    ],
    "Fed_금리": [
        "https://feeds.reuters.com/reuters/businessNews",
        "https://www.federalreserve.gov/feeds/press_all.xml",
        "https://feeds.wsj.com/xml/rss/3_7085.xml",
    ],
    "지정학_리스크": [
        "https://feeds.reuters.com/reuters/worldNews",
        "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
        "https://www.ft.com/?format=rss",
    ],
    "원자재_에너지": [
        "https://feeds.reuters.com/reuters/businessNews",
        "https://oilprice.com/rss/main",
        "https://www.mining.com/feed/",
    ],
}

RSS_KEYWORDS = {
    "반도체_공급망":  ["semiconductor", "chip", "DRAM", "HBM", "memory", "fab", "TSMC", "Samsung", "supply chain"],
    "미중_무역":      ["China", "tariff", "trade war", "export control", "technology ban", "US-China"],
    "Fed_금리":       ["Fed", "Federal Reserve", "interest rate", "FOMC", "rate hike", "rate cut", "monetary policy"],
    "지정학_리스크":  ["geopolitic", "Taiwan", "sanction", "export ban", "rare earth", "Korea", "Japan"],
    "원자재_에너지":  ["copper", "oil", "natural gas", "rare earth", "helium", "commodity", "WTI", "Brent"],
}


def fetch_rss(category: str) -> pd.DataFrame:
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

                if pd.notna(date) and date < pd.Timestamp(TODAY - timedelta(days=30)):
                    continue

                rows.append({
                    "source":   "RSS",
                    "category": category,
                    "date":     date,
                    "title":    title,
                    "url":      entry.get("link", ""),
                    "domain":   feed_url.split("/")[2],
                })
            time.sleep(0.5)

        except Exception as e:
            print(f"    ⚠️ RSS 피드 오류 ({feed_url[:40]}...): {e}")

    df = pd.DataFrame(rows)
    if not df.empty:
        df = (df.drop_duplicates(subset=["title"])
                .sort_values("date", ascending=False)
                .reset_index(drop=True)
                .head(10))

    print(f"  ✅ RSS  [{category}] {len(df)}건")
    return df


# ════════════════════════════════════════════════════════════
#  ③ 규제 공고 — NewsAPI
# ════════════════════════════════════════════════════════════

NEWSAPI_QUERIES = [
    ("export control semiconductor chip ban entity list BIS",           "미국", "수출규제", "NewsAPI_미국수출", "reuters.com,apnews.com,politico.com,wsj.com,ft.com"),
    ("EPA greenhouse gas emission regulation clean air chemical PFAS",  "미국", "환경규제", "NewsAPI_미국환경", "reuters.com,apnews.com,eenews.net,ft.com"),
    ("China export control ban rare earth semiconductor MOFCOM",        "중국", "수출규제", "NewsAPI_중국수출", "reuters.com,apnews.com,ft.com,nikkei.com"),
    ("China carbon emission ETS environmental regulation MEE",          "중국", "환경규제", "NewsAPI_중국환경", "reuters.com,ft.com,apnews.com"),
    ("Japan METI export control semiconductor technology restriction",   "일본", "수출규제", "NewsAPI_일본수출", "reuters.com,ft.com,apnews.com,japantimes.co.jp"),
    ("Japan carbon emission climate MOE environment regulation",        "일본", "환경규제", "NewsAPI_일본환경", "reuters.com,ft.com,japantimes.co.jp"),
    ("EU export control dual-use sanction regulation EUR-Lex",          "EU",   "수출규제", "NewsAPI_EU수출",  "reuters.com,ft.com,politico.eu,euractiv.com"),
    ("EU CBAM carbon border ETS emission regulation climate Green Deal","EU",   "환경규제", "NewsAPI_EU환경",  "reuters.com,ft.com,euractiv.com,politico.eu"),
]


def fetch_newsapi(query, country, reg_type, source_name, domains, max_results=15):
    if not NEWS_API_KEY or NEWS_API_KEY == "여기에_NewsAPI_키_입력":
        return pd.DataFrame()

    params = {
        "q": query, "language": "en", "sortBy": "publishedAt",
        "pageSize": max_results, "from": SINCE_30D,
        "domains": domains, "apiKey": NEWS_API_KEY,
    }
    try:
        r = requests.get(NEWSAPI_URL, params=params, timeout=20)
        r.raise_for_status()
        rows = [make_reg_row(country, reg_type, parse_date(a.get("publishedAt")),
                             a.get("title", ""), a.get("url", ""), source_name)
                for a in r.json().get("articles", []) if a.get("title")]
        df = pd.DataFrame(rows)
        print(f"  ✅ {source_name}: {len(df)}건")
        return df
    except Exception as e:
        print(f"  ❌ {source_name}: {e}")
        return pd.DataFrame()


# ════════════════════════════════════════════════════════════
#  ④ 규제 공고 — GDELT (국가별 고도화 쿼리)
# ════════════════════════════════════════════════════════════

REG_GDELT_QUERIES = [
    ('export control semiconductor chip ban BIS "entity list" sourcelang:english',              "미국", "수출규제", "GDELT_미국수출"),
    ('EPA greenhouse emission regulation "clean air" PFAS sourcelang:english',                  "미국", "환경규제", "GDELT_미국환경"),
    ('China "export control" OR "export ban" rare earth semiconductor MOFCOM sourcelang:english',"중국", "수출규제", "GDELT_중국수출"),
    ('China carbon ETS "emissions trading" MEE environment sourcelang:english',                  "중국", "환경규제", "GDELT_중국환경"),
    ('Japan METI "export control" semiconductor technology restriction sourcelang:english',       "일본", "수출규제", "GDELT_일본수출"),
    ('Japan MOE carbon climate "green transformation" GX sourcelang:english',                    "일본", "환경규제", "GDELT_일본환경"),
    ('EU "export control" "dual-use" sanction regulation sourcelang:english',                    "EU",   "수출규제", "GDELT_EU수출"),
    ('EU CBAM "carbon border" ETS "Green Deal" regulation sourcelang:english',                   "EU",   "환경규제", "GDELT_EU환경"),
]


def fetch_reg_gdelt(query, country, reg_type, source_name, max_results=10):
    params = {
        "query": query, "mode": "artlist", "maxrecords": max_results,
        "format": "json", "sort": "DateDesc", "timespan": "30d",
    }
    try:
        r = requests.get(GDELT_URL, params=params, timeout=25)
        r.raise_for_status()
        rows = []
        for a in r.json().get("articles", []):
            title = clean(a.get("title", ""))
            if not title or sum(1 for c in title if ord(c) < 128) / len(title) < 0.7:
                continue
            rows.append(make_reg_row(
                country, reg_type,
                pd.to_datetime(a.get("seendate", "")[:8], format="%Y%m%d", errors="coerce"),
                title, a.get("url", ""), source_name
            ))
        df = pd.DataFrame(rows)
        print(f"  ✅ {source_name}: {len(df)}건")
        return df
    except Exception as e:
        print(f"  ❌ {source_name}: {e}")
        return pd.DataFrame()


# ════════════════════════════════════════════════════════════
#  ⑤ 규제 공고 — Serper.dev
# ════════════════════════════════════════════════════════════

SERPER_QUERIES = [
    ("BIS export controls semiconductor site:bis.doc.gov OR site:federalregister.gov",              "미국", "수출규제", "Serper_미국BIS공식"),
    ("EPA regulation rule final site:epa.gov OR site:federalregister.gov",                          "미국", "환경규제", "Serper_미국EPA공식"),
    ("China export control semiconductor rare earth ban 2024 OR 2025",                              "중국", "수출규제", "Serper_중국수출"),
    ("EU export control dual-use regulation site:eur-lex.europa.eu OR site:ec.europa.eu",           "EU",   "수출규제", "Serper_EU공식"),
    ("EU CBAM carbon border adjustment mechanism site:ec.europa.eu OR site:eur-lex.europa.eu",      "EU",   "환경규제", "Serper_EU환경공식"),
    ("Japan METI export control Korea semiconductor 2024 OR 2025",                                  "일본", "수출규제", "Serper_일본수출"),
    ("Japan GX green transformation carbon neutrality regulation",                                   "일본", "환경규제", "Serper_일본환경"),
    ("China MEE environmental regulation carbon ETS 2024 OR 2025",                                  "중국", "환경규제", "Serper_중국환경"),
]


def fetch_serper(query, country, reg_type, source_name):
    if not SERPER_API_KEY or SERPER_API_KEY == "여기에_Serper_키_입력":
        return pd.DataFrame()

    try:
        r = requests.post(
            SERPER_URL,
            headers={"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"},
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


# ════════════════════════════════════════════
#  통합 실행
# ════════════════════════════════════════════

def main():
    # ─── 외신 뉴스 수집 ───────────────────────
    print("=" * 55)
    print("  [1/2] 외신 뉴스 수집")
    print("=" * 55)

    print("\n▶ GDELT 수집 중...")
    news_dfs = []
    for label, kw in NEWS_GDELT_QUERIES.items():
        df = fetch_news_gdelt(kw, label)
        if not df.empty:
            news_dfs.append(df)
        time.sleep(2)

    print("\n▶ RSS 수집 중...")
    for category in RSS_FEEDS:
        df = fetch_rss(category)
        if not df.empty:
            news_dfs.append(df)
        time.sleep(1)

    if news_dfs:
        df_news = pd.concat(news_dfs, ignore_index=True)
        df_news["_key"] = df_news["title"].str[:40].str.lower()
        df_news = (df_news.drop_duplicates(subset=["_key"])
                          .drop(columns=["_key"])
                          .sort_values(["category", "date"], ascending=[True, False])
                          .reset_index(drop=True))
        print(f"\n✅ 외신 뉴스 최종: {len(df_news)}건")
        print(df_news["category"].value_counts().to_string())

        print("\n" + "=" * 55)
        print("  최신 뉴스 미리보기 (카테고리별 Top 3)")
        print("=" * 55)
        for cat, grp in df_news.groupby("category"):
            print(f"\n  [{cat}]")
            for _, row in grp.head(3).iterrows():
                d = str(row["date"])[:10] if pd.notna(row["date"]) else "날짜미상"
                print(f"    {d} | {row['source']:5s} | {row['title'][:75]}")
                print(f"    {'':10}  → {row['url'][:70]}")
    else:
        df_news = pd.DataFrame()
        print("❌ 외신 뉴스 없음")

    # ─── 규제 공고 수집 ───────────────────────
    print("\n" + "=" * 55)
    print("  [2/2] 규제 공고 수집")
    print("=" * 55)

    print("\n▶ NewsAPI 수집 중...")
    reg_dfs = []
    for query, country, reg_type, source, domains in NEWSAPI_QUERIES:
        df = fetch_newsapi(query, country, reg_type, source, domains)
        if not df.empty:
            reg_dfs.append(df)
        time.sleep(0.5)

    print("\n▶ GDELT 규제 수집 중...")
    for query, country, reg_type, source in REG_GDELT_QUERIES:
        df = fetch_reg_gdelt(query, country, reg_type, source)
        if not df.empty:
            reg_dfs.append(df)
        time.sleep(2)

    print("\n▶ Serper.dev 수집 중...")
    for query, country, reg_type, source in SERPER_QUERIES:
        df = fetch_serper(query, country, reg_type, source)
        if not df.empty:
            reg_dfs.append(df)
        time.sleep(0.5)

    if reg_dfs:
        df_reg = pd.concat(reg_dfs, ignore_index=True)
        df_reg = df_reg[
            df_reg["date"].isna() | (df_reg["date"] >= pd.Timestamp(SINCE_90D))
        ]
        df_reg["_key"] = df_reg["title"].str[:50].str.lower().str.strip()
        df_reg = (df_reg.drop_duplicates(subset=["_key"])
                        .drop(columns=["_key"])
                        .sort_values(["country", "type", "date"], ascending=[True, True, False])
                        .reset_index(drop=True))

        print(f"\n✅ 규제 공고 최종: {len(df_reg)}건")
        print(df_reg.groupby(["country", "type"]).size().rename("건수").to_string())

        print("\n" + "=" * 55)
        print("  규제 공고 미리보기 (국가/유형별 Top 2)")
        print("=" * 55)
        for (country, reg_type), grp in df_reg.groupby(["country", "type"]):
            print(f"\n  [{country} / {reg_type}]")
            for _, row in grp.head(2).iterrows():
                d = str(row["date"])[:10] if pd.notna(row["date"]) else "날짜미상"
                print(f"    {d}  {row['title'][:68]}")
                print(f"    {'':10}({row['source']})")
    else:
        df_reg = pd.DataFrame()
        print("❌ 규제 공고 없음 — API 키를 확인하세요")

    return df_news, df_reg


if __name__ == "__main__":
    df_news, df_reg = main()