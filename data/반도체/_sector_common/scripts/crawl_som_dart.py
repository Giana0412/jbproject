"""
crawl_som_dart.py
DART API로 30개 기업 분기 매출(SOM) 수집
universe_30_semiconductor_20260514.csv 를 단일 소스로 사용

출력:
  _sector_common/macro/som_raw_YYYYMMDD.csv     ← 전체 통합
  <회사폴더>/macro/intake/som_intake_YYYYMMDD.csv ← 기업별 개별

실행:
    python crawl_som_dart.py                      # .env의 DART_API_KEY 자동 사용
    python crawl_som_dart.py --only dbhitek hanmi # 특정 기업만
    python crawl_som_dart.py --dry-run            # 경로 확인만
"""

from __future__ import annotations

import argparse
import csv
import os
import time
from datetime import datetime
from pathlib import Path

import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

# ── 경로 설정 ────────────────────────────────────────────────
ROOT = next(
    p for p in Path(__file__).resolve().parents
    if (p / "src").is_dir() and (p / "main.py").exists()
)
DATA_SEMI = ROOT / "data" / "반도체"
SECTOR_MACRO = DATA_SEMI / "_sector_common" / "macro"
UNIVERSE_CSV = DATA_SEMI / "_sector_common" / "universe" / "universe_30_semiconductor_20260514.csv"

DART_BASE = "https://opendart.fss.or.kr/api"

# 수집 기간
START_YEAR = 2021
END_YEAR   = 2026

# 분기 보고서 코드
REPORT_CODES = {
    "Q1": "11013",  # 1분기
    "Q2": "11012",  # 반기
    "Q3": "11014",  # 3분기
    "Q4": "11011",  # 사업(연간)
}

# 원화 → USD 연도별 환율
KRW_USD = {2021: 1144, 2022: 1292, 2023: 1305, 2024: 1370, 2025: 1380, 2026: 1380}


# ── Universe 로드 ─────────────────────────────────────────────

def load_universe() -> list[dict]:
    """universe CSV → 기업 목록 반환."""
    if not UNIVERSE_CSV.exists():
        raise FileNotFoundError(f"Universe CSV 없음: {UNIVERSE_CSV}")
    with UNIVERSE_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("include_in_evaluation", "1") == "1"]
    return rows


def get_company_folder(row: dict) -> Path | None:
    """
    실제 폴더명(한글 company_name)으로 경로 반환.
    폴더가 없으면 None.
    """
    folder = DATA_SEMI / row["company_name"]
    return folder if folder.exists() else None


# ── DART API ──────────────────────────────────────────────────
import io
import xml.etree.ElementTree as ET
import zipfile

_CORP_MAP: dict[str, str] = {}  # stock_code → corp_code 캐시


def build_corp_map(dart_key: str) -> dict[str, str]:
    """DART 전체 기업코드 ZIP 다운로드 → stock_code: corp_code 딕셔너리 반환."""
    global _CORP_MAP
    if _CORP_MAP:
        return _CORP_MAP
    print("  [DART] 기업코드 ZIP 다운로드...")
    url = f"{DART_BASE}/corpCode.xml"
    try:
        resp = requests.get(url, params={"crtfc_key": dart_key}, timeout=30)
        zf = zipfile.ZipFile(io.BytesIO(resp.content))
        xml_data = zf.read(zf.namelist()[0])
        root = ET.fromstring(xml_data)
        for item in root.findall("list"):
            corp_code  = item.findtext("corp_code", "").strip()
            stock_code = item.findtext("stock_code", "").strip()
            if stock_code:
                _CORP_MAP[stock_code.zfill(6)] = corp_code
        print(f"  [DART] 기업코드 {len(_CORP_MAP)}개 로드 완료")
    except Exception as e:
        print(f"  [오류] 기업코드 ZIP 로드 실패: {e}")
    return _CORP_MAP


def get_corp_code(stock_code: str, dart_key: str) -> str:
    """종목코드 → DART corp_code 변환 (ZIP 캐시 사용)."""
    corp_map = build_corp_map(dart_key)
    return corp_map.get(stock_code.zfill(6), "")


def get_financials(corp_code: str, year: int, reprt_code: str, dart_key: str) -> list:
    """단일기업 재무제표 조회. 연결 → 개별 순으로 시도."""
    url = f"{DART_BASE}/fnlttSinglAcntAll.json"
    for fs_div in ["CFS", "OFS"]:
        params = {
            "crtfc_key": dart_key,
            "corp_code":  corp_code,
            "bsns_year":  str(year),
            "reprt_code": reprt_code,
            "fs_div":     fs_div,
        }
        try:
            data = requests.get(url, params=params, timeout=15).json()
            if data.get("status") == "000":
                return data.get("list", [])
        except Exception as e:
            print(f"      [오류] {corp_code} {year} {reprt_code} {fs_div}: {e}")
    return []


def extract_revenue(items: list) -> dict:
    """재무제표에서 매출액/영업이익/순이익 추출 (단위: 원)."""
    targets = {
        "revenue":         ["ifrs-full_Revenue", "dart_Revenue"],
        "operating_income":["ifrs-full_ProfitLossFromOperatingActivities",
                            "dart_OperatingIncomeLoss"],
        "net_income":      ["ifrs-full_ProfitLoss"],
    }
    result: dict = {}
    for key, account_ids in targets.items():
        for item in items:
            if item.get("account_id") in account_ids and item.get("sj_div") == "IS":
                raw = item.get("thstrm_amount", "").replace(",", "").replace(" ", "")
                try:
                    result[key] = int(raw)
                except ValueError:
                    result[key] = None
                break
        result.setdefault(key, None)
    return result


# ── 수집 루프 ─────────────────────────────────────────────────

def crawl_company(row: dict, dart_key: str) -> list[dict]:
    """기업 1개 × 전 분기 수집."""
    name      = row["company_name"]
    slug      = row["company_dir"]
    code      = row["stock_code"].zfill(6)
    peer_grp  = row.get("peer_group", "")
    records   = []

    print(f"  [{name}] corp_code 조회...")
    corp_code = get_corp_code(code, dart_key)
    if not corp_code:
        print(f"    → corp_code 없음, 스킵")
        return []
    time.sleep(0.3)

    for year in range(START_YEAR, END_YEAR + 1):
        for quarter, reprt_code in REPORT_CODES.items():
            # 2021년 Q1, Q2(반기)만 제외 (5월 이후 시작)
            if year == 2021 and quarter in ["Q1"]:
                continue
            # 2026년은 Q1까지만
            if year == 2026 and quarter not in ["Q1"]:
                continue

            items      = get_financials(corp_code, year, reprt_code, dart_key)
            financials = extract_revenue(items)
            krw_rate   = KRW_USD.get(year, 1380)

            rev_krw = financials["revenue"]
            rev_usd = round(rev_krw / 1_000_000 / krw_rate, 3) if rev_krw else None

            records.append({
                "company_name":    name,
                "company_dir":     slug,
                "stock_code":      code,
                "corp_code":       corp_code,
                "peer_group":      peer_grp,
                "year":            year,
                "quarter":         quarter,
                "period":          f"{year}{quarter}",
                "revenue_krw_mil": round(rev_krw / 1_000_000, 1) if rev_krw else None,
                "revenue_usd_mil": rev_usd,
                "op_income_krw_mil": (
                    round(financials["operating_income"] / 1_000_000, 1)
                    if financials["operating_income"] else None
                ),
                "net_income_krw_mil": (
                    round(financials["net_income"] / 1_000_000, 1)
                    if financials["net_income"] else None
                ),
                "krw_usd_rate":    krw_rate,
                "source":          "DART",
                "level":           "SOM",
            })
            time.sleep(0.5)

    return records


def save_company_file(records: list[dict], folder: Path, now: str) -> None:
    """기업별 macro/intake/ 에 개별 CSV 저장."""
    intake_dir = folder / "macro" / "intake"
    intake_dir.mkdir(parents=True, exist_ok=True)
    path = intake_dir / f"som_intake_{now}.csv"
    pd.DataFrame(records).to_csv(path, index=False, encoding="utf-8-sig")
    print(f"    → 저장: {path}")


# ── 메인 ─────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dart-key", default="", help="DART API 키 (미입력시 .env의 DART_API_KEY 사용)")
    parser.add_argument("--only", nargs="*", help="특정 slug만 실행 (예: dbhitek hanmi)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    # .env 또는 인자에서 키 로드
    dart_key = args.dart_key or os.environ.get("DART_API_KEY", "")

    print("=" * 55)
    print("SOM 크롤링 시작 (DART API)")
    print(f"Universe: {UNIVERSE_CSV}")
    print(f"DART_API_KEY: {'설정됨' if dart_key else '없음'}")
    print("=" * 55)

    if args.dry_run:
        rows = load_universe()
        print(f"[DRY-RUN] {len(rows)}개 기업 감지. 저장 없음.")
        for r in rows:
            folder = get_company_folder(r)
            status = "OK" if folder else "폴더없음"
            print(f"  {r['company_name']:15s} | {r['company_dir']:20s} | {status}")
        return 0

    if not dart_key:
        print("[오류] DART API 키가 없습니다.")
        print("  → .env 파일에 DART_API_KEY=your_key 추가")
        print("  → 또는 --dart-key YOUR_KEY 인자로 전달")
        print("  → 키 발급: https://opendart.fss.or.kr")
        return 1

    rows = load_universe()
    if args.only:
        rows = [r for r in rows if r["company_dir"] in args.only]
        print(f"  필터링: {[r['company_name'] for r in rows]}")

    SECTOR_MACRO.mkdir(parents=True, exist_ok=True)
    now = datetime.now().strftime("%Y%m%d")
    all_records: list[dict] = []

    for row in rows:
        print(f"\n[{row['company_name']}]")
        folder = get_company_folder(row)
        if not folder:
            print(f"  [경고] 폴더 없음: {DATA_SEMI / row['company_name']} → 스킵")
            continue

        records = crawl_company(row, dart_key)
        if records:
            all_records.extend(records)
            save_company_file(records, folder, now)

    # 전체 통합 CSV
    if all_records:
        som_path = SECTOR_MACRO / f"som_raw_{now}.csv"
        pd.DataFrame(all_records).to_csv(som_path, index=False, encoding="utf-8-sig")
        print(f"\n[완료] 전체 저장: {som_path}  ({len(all_records)}행)")
    else:
        print("\n[경고] 수집된 SOM 데이터 없음")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())