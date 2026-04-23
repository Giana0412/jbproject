"""
희토류 + 헬륨 가격 수집 스크립트
VS Code / 로컬 환경용

필요 패키지 설치:
    pip install requests pandas beautifulsoup4 pdfplumber lxml tenacity
"""

import io
import re
import time
import requests
import pandas as pd
import pdfplumber
from pathlib import Path
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential
from datetime import datetime, timezone

TODAY = datetime.now(timezone.utc)
today_str = TODAY.strftime("%Y%m%d")

# CSV 저장 경로 (스크립트와 같은 폴더에 저장됨)
OUTPUT_DIR = Path(__file__).resolve().parents[3] / "data"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

session = requests.Session()
session.headers.update(HEADERS)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
def safe_get(url, **kwargs):
    r = session.get(url, timeout=40, **kwargs)
    r.raise_for_status()
    return r


def safe_float(x):
    if x is None:
        return None
    x = str(x).replace(",", "")
    m = re.search(r"-?\d+(?:\.\d+)?", x)
    return float(m.group()) if m else None


# ============================================================
# 1. FRED - 희토류 수입가격지수 (IP28)
# ============================================================

def fetch_rare_earth_fred():
    print("\n[FRED 희토류]")
    series_id = "IP28"
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"

    try:
        r = session.get(url, timeout=(5, 20))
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

    except requests.exceptions.Timeout:
        print("  ⚠️ FRED [IP28]: timeout → skip")
        return pd.DataFrame(columns=["date", "희토류수입가격지수"])

    except Exception as e:
        print(f"  ⚠️ FRED [IP28]: {type(e).__name__} → skip")
        return pd.DataFrame(columns=["date", "희토류수입가격지수"])


# ============================================================
# 2. SMM - 네오디뮴 가격
# ============================================================

SMM_PAGES = {
    "네오디뮴_Nd_USD_t": {
        "url": "https://www.metal.com/Rare-Earth-Metals/201102250470",
        "min_valid": 5000,
        "max_valid": 500000,
    },
}


def extract_latest_price_from_smm(html, min_valid=None, max_valid=None):
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text(" ", strip=True)

    blocked_signals = [
        "Sign in to view",
        "Sign In",
        "No data yet",
        "view historical trend",
    ]
    if any(sig.lower() in text.lower() for sig in blocked_signals):
        return None, "login_required"

    candidates = []
    for el in soup.select('[class*="price"], [class*="Price"]'):
        val = safe_float(el.get_text(" ", strip=True))
        if val is not None:
            candidates.append(val)

    if min_valid is not None:
        candidates = [x for x in candidates if x >= min_valid]
    if max_valid is not None:
        candidates = [x for x in candidates if x <= max_valid]

    if not candidates:
        return None, "no_valid_public_price"

    return min(candidates), "ok"


def fetch_smm_price(label, meta):
    url = meta["url"]
    min_valid = meta.get("min_valid")
    max_valid = meta.get("max_valid")

    try:
        r = session.get(url, timeout=(5, 25))
        r.raise_for_status()

        price, status = extract_latest_price_from_smm(
            r.text, min_valid=min_valid, max_valid=max_valid
        )

        if status == "login_required":
            print(f"  ⚠️ SMM [{label}]: 로그인 필요 → skip")
            return pd.DataFrame()

        if price is None:
            print(f"  ⚠️ SMM [{label}]: 공개 가격 없음 → skip")
            return pd.DataFrame()

        df = pd.DataFrame([{"date": pd.Timestamp(TODAY.date()), label: price}])
        print(f"  ✅ SMM [{label}]: {price}")
        return df

    except Exception as e:
        print(f"  ⚠️ SMM [{label}]: {e}")
        return pd.DataFrame()


def fetch_all_smm():
    print("\n[SMM 스크래핑]")
    dfs = []
    for label, meta in SMM_PAGES.items():
        df = fetch_smm_price(label, meta)
        if not df.empty:
            dfs.append(df)
        time.sleep(1.2)

    if dfs:
        result = dfs[0]
        for df in dfs[1:]:
            result = pd.merge(result, df, on="date", how="outer")
        return result.sort_values("date").reset_index(drop=True)

    return pd.DataFrame()


# ============================================================
# 3. USGS 희토류
# ============================================================

USGS_RE_URL = "https://pubs.usgs.gov/periodicals/mcs2024/mcs2024-rare-earths.pdf"

USGS_RE_MANUAL = {
    "date": pd.to_datetime(["2019-01-01", "2020-01-01", "2021-01-01", "2022-01-01", "2023-01-01"]),
    "희토류_미국수입_천톤": [1.67, 2.13, 1.87, 1.88, 2.00],
    "네오디뮴산화물_USD_kg_참고": [55, 50, 105, 105, 60],
}


def fetch_usgs_rare_earth():
    print("\n[USGS 희토류 통계]")
    try:
        r = safe_get(USGS_RE_URL)
        r.raise_for_status()
        with pdfplumber.open(io.BytesIO(r.content)) as pdf:
            _ = pdf.pages[0].extract_text()
        print("  ✅ USGS PDF 접근 성공 → 수동 구조화 테이블 사용")
        return pd.DataFrame(USGS_RE_MANUAL)
    except Exception as e:
        print(f"  ⚠️ USGS 접근 실패 → 수동 데이터 사용: {e}")
        return pd.DataFrame(USGS_RE_MANUAL)


# ============================================================
# 4. USGS 헬륨
# ============================================================

USGS_HELIUM_MANUAL = {
    "date": pd.to_datetime(["2018-01-01", "2019-01-01", "2020-01-01",
                            "2021-01-01", "2022-01-01", "2023-01-01"]),
    "헬륨_BLM입찰가_USD_Mcf": [280, 292, 294, 283, 259, 261],
    "헬륨_시장추정가_USD_리터": [0.030, 0.032, 0.031, 0.040, 0.065, 0.055],
    "헬륨_미국생산_백만m3": [74, 67, 67, 71, 71, 72],
}

USGS_HELIUM_URL = "https://pubs.usgs.gov/periodicals/mcs2024/mcs2024-helium.pdf"


def fetch_usgs_helium():
    print("\n[USGS 헬륨 통계]")
    try:
        r = safe_get(USGS_HELIUM_URL)
        with pdfplumber.open(io.BytesIO(r.content)) as pdf:
            _ = pdf.pages[0].extract_text()
        print("  ✅ USGS 헬륨 PDF 접근 성공 → 수동 구조화 테이블 사용")
        return pd.DataFrame(USGS_HELIUM_MANUAL), "pdf_ok"
    except Exception as e:
        print(f"  ⚠️ USGS 헬륨 PDF 접근 실패 → 수동 데이터 사용: {e}")
        return pd.DataFrame(USGS_HELIUM_MANUAL), ""


# ============================================================
# 5. BLM 헬륨 페이지 체크
# ============================================================

BLM_HELIUM_URL = "https://www.blm.gov/programs/energy-and-minerals/helium"


def fetch_blm_helium():
    print("\n[BLM 헬륨 페이지 체크]")
    try:
        r = safe_get(BLM_HELIUM_URL)
        soup = BeautifulSoup(r.text, "lxml")
        title = soup.title.get_text(strip=True) if soup.title else "BLM Helium"
        df = pd.DataFrame([{
            "date": pd.Timestamp(TODAY.date()),
            "source": "BLM",
            "status": "page_alive",
            "title": title,
            "url": BLM_HELIUM_URL,
        }])
        print("  ✅ BLM 페이지 접근 성공")
        return df
    except Exception as e:
        print(f"  ❌ BLM: {e}")
        return pd.DataFrame()


# ============================================================
# 6. GDELT 헬륨 뉴스
# ============================================================

def fetch_helium_news():
    print("\n[헬륨 뉴스 동향 - GDELT]")
    url_doc = "https://api.gdeltproject.org/api/v2/doc/doc"
    params_doc = {
        "query": "helium price OR helium shortage OR helium supply sourcelang:english",
        "mode": "artlist",
        "maxrecords": 10,
        "format": "json",
        "sort": "DateDesc",
        "timespan": "90d",
    }

    try:
        r = safe_get(url_doc, params=params_doc)
        data = r.json()
        articles = data.get("articles", [])

        rows = []
        for a in articles:
            date_raw = a.get("seendate", "")[:8]
            rows.append({
                "date": pd.to_datetime(date_raw, format="%Y%m%d", errors="coerce"),
                "title": a.get("title", "")[:150],
                "url": a.get("url", ""),
                "domain": a.get("domain", ""),
            })

        df = pd.DataFrame(rows)
        print(f"  ✅ GDELT doc API: {len(df)}건")
        return df

    except Exception as e:
        print(f"  ⚠️ GDELT doc API 실패: {e}")

    # fallback: summary API
    try:
        url_summary = "https://api.gdeltproject.org/api/v2/summary/summary"
        params_summary = {"query": "helium", "format": "json", "timespan": "7d"}
        r = safe_get(url_summary, params=params_summary)
        df = pd.DataFrame([{
            "date": pd.Timestamp(TODAY.date()),
            "title": "GDELT summary fallback success",
            "url": r.url,
            "domain": "GDELT",
        }])
        print("  ✅ GDELT summary fallback 성공")
        return df

    except Exception as e:
        print(f"  ❌ GDELT summary fallback 실패: {e}")
        return pd.DataFrame()


# ============================================================
# CSV 저장 함수 (Colab files.download 대체)
# ============================================================

def save_csv(df, filename):
    """DataFrame을 스크립트와 같은 폴더에 CSV로 저장합니다."""
    path = OUTPUT_DIR / filename
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"✅ 저장 완료: {path}")


# ============================================================
# 전체 실행
# ============================================================

def main():
    print("=" * 55)
    print("  희토류 + 헬륨 가격 수집 시작")
    print("=" * 55)

    print("\n▶ 희토류 수집")
    df_re_fred = fetch_rare_earth_fred()
    df_re_smm = fetch_all_smm()
    df_re_usgs = fetch_usgs_rare_earth()

    print("\n▶ 헬륨 수집")
    df_he_usgs, usgs_text = fetch_usgs_helium()
    df_he_blm = fetch_blm_helium()
    df_he_news = fetch_helium_news()

    print("\n미리보기")
    print("FRED:\n", df_re_fred.head())
    print("SMM:\n", df_re_smm.head())
    print("USGS rare earth:\n", df_re_usgs.head())
    print("USGS helium:\n", df_he_usgs.head())
    print("BLM:\n", df_he_blm.head())
    print("NEWS:\n", df_he_news.head())

    # =========================
    # 희토류 데이터 통합 & 저장
    # =========================
    rare_frames = []
    if not df_re_fred.empty:
        tmp = df_re_fred.copy(); tmp["source"] = "FRED"; rare_frames.append(tmp)
    if not df_re_smm.empty:
        tmp = df_re_smm.copy(); tmp["source"] = "SMM"; rare_frames.append(tmp)
    if not df_re_usgs.empty:
        tmp = df_re_usgs.copy(); tmp["source"] = "USGS"; rare_frames.append(tmp)

    if rare_frames:
        df_rare_all = pd.concat(rare_frames, ignore_index=True, sort=False)
        save_csv(df_rare_all, f"희토류_{today_str}.csv")
    else:
        print("⚠️ 희토류 데이터 없음")

    # =========================
    # 헬륨 데이터 통합 & 저장
    # =========================
    helium_frames = []
    if not df_he_usgs.empty:
        tmp = df_he_usgs.copy(); tmp["source"] = "USGS"; helium_frames.append(tmp)
    if not df_he_blm.empty:
        tmp = df_he_blm.copy(); tmp["source"] = "BLM"; helium_frames.append(tmp)
    if not df_he_news.empty:
        tmp = df_he_news.copy(); tmp["source"] = "GDELT"; helium_frames.append(tmp)

    if helium_frames:
        df_helium_all = pd.concat(helium_frames, ignore_index=True, sort=False)
        save_csv(df_helium_all, f"헬륨_{today_str}.csv")
    else:
        print("⚠️ 헬륨 데이터 없음")


if __name__ == "__main__":
    main()