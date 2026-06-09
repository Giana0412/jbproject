"""
crawl_tam_sam.py
TAM/SAM 수집
- 자동: KOSIS(국내 TAM), KSIA(국내 SAM)
- 수동: 글로벌 TAM/SAM → tam_global_manual.csv / sam_global_manual.csv 직접 입력

실행:
    python crawl_tam_sam.py
    python crawl_tam_sam.py --dry-run
"""

from __future__ import annotations

import argparse
import re
import time
import warnings
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
import pandas as pd

warnings.filterwarnings("ignore")  # SSL verify=False 경고 억제

ROOT = next(
    p for p in Path(__file__).resolve().parents
    if (p / "src").is_dir() and (p / "main.py").exists()
)
SECTOR_MACRO = ROOT / "data" / "반도체" / "_sector_common" / "macro"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}

# ── 글로벌 TAM 수동 CSV 템플릿 생성 ──────────────────────────
GLOBAL_TAM = [
    # 출처: WSTS/SIA 공개 보도자료 (Autumn 2025 Forecast 기준)
    {"period": "2021", "sales_usd_bil": 555.9, "source": "WSTS", "level": "TAM", "segment": "ALL_GLOBAL"},
    {"period": "2022", "sales_usd_bil": 574.1, "source": "WSTS", "level": "TAM", "segment": "ALL_GLOBAL"},
    {"period": "2023", "sales_usd_bil": 526.8, "source": "WSTS", "level": "TAM", "segment": "ALL_GLOBAL"},
    {"period": "2024", "sales_usd_bil": 611.2, "source": "WSTS", "level": "TAM", "segment": "ALL_GLOBAL"},
    {"period": "2025", "sales_usd_bil": 772.2, "source": "WSTS", "level": "TAM", "segment": "ALL_GLOBAL"},
    {"period": "2026", "sales_usd_bil": 975.5, "source": "WSTS", "level": "TAM", "segment": "ALL_GLOBAL"},  # 예측
]

# 글로벌 SAM (세그먼트별, WSTS Autumn 2025 기준)
GLOBAL_SAM = [
    # 2023 실적
    {"period": "2023", "sales_usd_bil": 167.0, "source": "WSTS", "level": "SAM", "segment": "메모리"},
    {"period": "2023", "sales_usd_bil": 182.0, "source": "WSTS", "level": "SAM", "segment": "로직"},
    {"period": "2023", "sales_usd_bil":  64.0, "source": "WSTS", "level": "SAM", "segment": "아날로그"},
    {"period": "2023", "sales_usd_bil":  30.0, "source": "WSTS", "level": "SAM", "segment": "개별소자"},
    {"period": "2023", "sales_usd_bil":  18.0, "source": "WSTS", "level": "SAM", "segment": "센서"},
    # 2024 실적
    {"period": "2024", "sales_usd_bil": 176.0, "source": "WSTS", "level": "SAM", "segment": "메모리"},
    {"period": "2024", "sales_usd_bil": 240.0, "source": "WSTS", "level": "SAM", "segment": "로직"},
    {"period": "2024", "sales_usd_bil":  69.0, "source": "WSTS", "level": "SAM", "segment": "아날로그"},
    {"period": "2024", "sales_usd_bil":  31.0, "source": "WSTS", "level": "SAM", "segment": "개별소자"},
    {"period": "2024", "sales_usd_bil":  19.0, "source": "WSTS", "level": "SAM", "segment": "센서"},
    # 2025 예측
    {"period": "2025", "sales_usd_bil": 225.0, "source": "WSTS", "level": "SAM", "segment": "메모리"},
    {"period": "2025", "sales_usd_bil": 329.0, "source": "WSTS", "level": "SAM", "segment": "로직"},
    {"period": "2025", "sales_usd_bil":  74.0, "source": "WSTS", "level": "SAM", "segment": "아날로그"},
    {"period": "2025", "sales_usd_bil":  31.0, "source": "WSTS", "level": "SAM", "segment": "개별소자"},
    {"period": "2025", "sales_usd_bil":  21.0, "source": "WSTS", "level": "SAM", "segment": "센서"},
    # 2026 예측
    {"period": "2026", "sales_usd_bil": 293.0, "source": "WSTS", "level": "SAM", "segment": "메모리"},
    {"period": "2026", "sales_usd_bil": 451.0, "source": "WSTS", "level": "SAM", "segment": "로직"},
    {"period": "2026", "sales_usd_bil":  82.0, "source": "WSTS", "level": "SAM", "segment": "아날로그"},
    {"period": "2026", "sales_usd_bil":  33.0, "source": "WSTS", "level": "SAM", "segment": "개별소자"},
    {"period": "2026", "sales_usd_bil":  22.0, "source": "WSTS", "level": "SAM", "segment": "센서"},
    # 장비 (SEMI 기준)
    {"period": "2023", "sales_usd_bil": 100.0, "source": "SEMI", "level": "SAM", "segment": "장비"},
    {"period": "2024", "sales_usd_bil": 113.0, "source": "SEMI", "level": "SAM", "segment": "장비"},
    {"period": "2025", "sales_usd_bil": 130.0, "source": "SEMI", "level": "SAM", "segment": "장비"},
    {"period": "2026", "sales_usd_bil": 150.0, "source": "SEMI", "level": "SAM", "segment": "장비"},
]


def save_manual_template(dry_run: bool = False) -> pd.DataFrame:
    """글로벌 TAM/SAM 수동 CSV 저장 (최초 1회, 이후 직접 수정)."""
    tam_df = pd.DataFrame(GLOBAL_TAM)
    sam_df = pd.DataFrame(GLOBAL_SAM)
    combined = pd.concat([tam_df, sam_df], ignore_index=True)

    tam_path = SECTOR_MACRO / "tam_global_manual.csv"
    sam_path = SECTOR_MACRO / "sam_global_manual.csv"

    if not dry_run:
        # 이미 있으면 덮어쓰지 않음 (수동 편집 보존)
        if not tam_path.exists():
            tam_df.to_csv(tam_path, index=False, encoding="utf-8-sig")
            print(f"  → 글로벌 TAM 템플릿 생성: {tam_path}")
        else:
            print(f"  → 글로벌 TAM 기존 파일 유지: {tam_path}")

        if not sam_path.exists():
            sam_df.to_csv(sam_path, index=False, encoding="utf-8-sig")
            print(f"  → 글로벌 SAM 템플릿 생성: {sam_path}")
        else:
            print(f"  → 글로벌 SAM 기존 파일 유지: {sam_path}")

    return combined


# ── KOSIS 국내 반도체 생산액 ──────────────────────────────────
def crawl_kosis_tam() -> pd.DataFrame:
    """KOSIS 반도체 생산액 (국내 TAM 참고용)."""
    print("  [TAM_KR] KOSIS 크롤링...")
    # KOSIS 공개 통계 - 광업제조업조사 전자부품/반도체
    url = "https://kosis.kr/statHtml/statHtml.do"
    params = {
        "orgId": "101",
        "tblId": "DT_1J2201",
        "vw_cd": "MT_ZTITLE",
        "list_id": "Q_5",
        "scrId": "",
        "seqNo": "",
        "lang_mode": "ko",
        "obj_var_id": "",
        "itm_id": "",
        "conn_path": "MT_ZTITLE",
    }
    # KOSIS JSON API (공개)
    api_url = (
        "https://kosis.kr/openapi/Param/statisticsParameterData.do"
        "?method=getList&apiKey=OPEN&itmId=T20&objL1=ALL"
        "&format=json&jsonVD=Y&prdSe=Y"
        "&startPrdDe=2021&endPrdDe=2026&orgId=101&tblId=DT_1J2201"
    )
    records = []
    try:
        resp = requests.get(api_url, headers=HEADERS, timeout=15, verify=True)
        data = resp.json()
        if isinstance(data, list):
            for item in data:
                records.append({
                    "period":        item.get("PRD_DE", ""),
                    "sales_usd_bil": None,  # 원화 단위 → 전처리에서 변환
                    "value_krw_bil": item.get("DT", ""),
                    "source":        "KOSIS",
                    "level":         "TAM_KR",
                    "segment":       "ALL_KR",
                })
        else:
            raise ValueError(f"Unexpected: {str(data)[:100]}")
    except Exception as e:
        print(f"    [경고] KOSIS API 실패: {e}")
        # fallback: HTML 스크래핑 시도
        try:
            resp2 = requests.get(
                "https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1J2201",
                headers=HEADERS, timeout=15
            )
            print(f"    [fallback] KOSIS HTML status: {resp2.status_code}")
        except Exception as e2:
            print(f"    [fallback] KOSIS HTML 실패: {e2}")

    return pd.DataFrame(records) if records else pd.DataFrame()


# ── KSIA 국내 세그먼트 통계 ──────────────────────────────────
def crawl_ksia_sam() -> pd.DataFrame:
    """KSIA 한국반도체산업협회 (SSL verify=False 우회)."""
    url = "https://www.ksia.or.kr/stat/stat01.asp"
    print(f"  [SAM_KR] KSIA 크롤링... {url}")
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15, verify=False)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")
        for table in soup.find_all("table"):
            for row in table.find_all("tr")[1:]:
                cols = [td.get_text(strip=True) for td in row.find_all(["td", "th"])]
                if len(cols) >= 2 and cols[0]:
                    records.append({
                        "period":        cols[0],
                        "sales_usd_bil": None,
                        "value_raw":     cols[1] if len(cols) > 1 else "",
                        "source":        "KSIA",
                        "level":         "SAM_KR",
                        "segment":       "국내반도체",
                    })
        if records:
            print(f"    → {len(records)}행 수집")
        else:
            print("    [경고] KSIA 테이블 데이터 없음")
    except Exception as e:
        print(f"    [경고] KSIA 실패: {e}")
    return pd.DataFrame(records)


# ── 수동 CSV 로드 (기존 파일 있으면 읽기) ────────────────────
def load_manual_csv(path: Path, label: str) -> pd.DataFrame:
    if path.exists():
        df = pd.read_csv(path, encoding="utf-8-sig")
        print(f"  → {label} 수동 CSV 로드: {len(df)}행")
        return df
    return pd.DataFrame()


# ── 메인 ─────────────────────────────────────────────────────
def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    print("=" * 55)
    print("TAM/SAM 수집 시작")
    print(f"출력 경로: {SECTOR_MACRO}")
    print("=" * 55)

    if args.dry_run:
        print("[DRY-RUN] 경로만 확인. 저장 없음.")
        print(f"  SECTOR_MACRO: {SECTOR_MACRO}")
        print(f"  존재 여부: {SECTOR_MACRO.exists()}")
        return 0

    SECTOR_MACRO.mkdir(parents=True, exist_ok=True)
    now = datetime.now().strftime("%Y%m%d")
    all_tam, all_sam = [], []

    # 1. 글로벌 수동 CSV (최초 템플릿 생성 or 기존 로드)
    print("\n[1] 글로벌 TAM/SAM (수동 CSV)")
    save_manual_template()
    df_global_tam = load_manual_csv(SECTOR_MACRO / "tam_global_manual.csv", "글로벌 TAM")
    df_global_sam = load_manual_csv(SECTOR_MACRO / "sam_global_manual.csv", "글로벌 SAM")
    if not df_global_tam.empty:
        all_tam.append(df_global_tam)
    if not df_global_sam.empty:
        all_sam.append(df_global_sam)

    # 2. KOSIS 국내 TAM
    print("\n[2] 국내 TAM (KOSIS)")
    df_kosis = crawl_kosis_tam()
    if not df_kosis.empty:
        all_tam.append(df_kosis)
    time.sleep(1)

    # 3. KSIA 국내 SAM
    print("\n[3] 국내 SAM (KSIA)")
    df_ksia = crawl_ksia_sam()
    if not df_ksia.empty:
        all_sam.append(df_ksia)

    # 저장
    if all_tam:
        tam = pd.concat(all_tam, ignore_index=True)
        p = SECTOR_MACRO / f"tam_raw_{now}.csv"
        tam.to_csv(p, index=False, encoding="utf-8-sig")
        print(f"\n  → TAM 저장: {p}  ({len(tam)}행)")
    else:
        print("\n  [경고] TAM 데이터 없음")

    if all_sam:
        sam = pd.concat(all_sam, ignore_index=True)
        p = SECTOR_MACRO / f"sam_raw_{now}.csv"
        sam.to_csv(p, index=False, encoding="utf-8-sig")
        print(f"  → SAM 저장: {p}  ({len(sam)}행)")
    else:
        print("  [경고] SAM 데이터 없음")

    print("\n완료")
    print("※ 글로벌 수치 업데이트: _sector_common/macro/tam_global_manual.csv 직접 편집")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())