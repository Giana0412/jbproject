"""
preprocess_market_size.py
TAM/SAM/SOM raw CSV 정제 + 통합 요약 생성

입력:  _sector_common/macro/tam_raw_*.csv
       _sector_common/macro/sam_raw_*.csv
       _sector_common/macro/som_raw_*.csv
출력:  _sector_common/macro/market_size_summary_YYYYMMDD.csv
       _sector_common/macro/market_size_summary_YYYYMMDD.json

실행:
    python preprocess_market_size.py
    python preprocess_market_size.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

# ── 경로 설정 ────────────────────────────────────────────────
ROOT = next(
    p for p in Path(__file__).resolve().parents
    if (p / "src").is_dir() and (p / "main.py").exists()
)
SECTOR_MACRO = ROOT / "data" / "반도체" / "_sector_common" / "macro"

KRW_USD = {2021: 1144, 2022: 1292, 2023: 1305, 2024: 1370, 2025: 1380, 2026: 1380}


# ── 유틸 ─────────────────────────────────────────────────────

def latest_csv(pattern: str) -> Path | None:
    """glob 패턴으로 가장 최신 파일 반환."""
    files = sorted(SECTOR_MACRO.glob(pattern))
    return files[-1] if files else None


def clean_numeric(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
              .str.replace(",", "", regex=False)
              .str.replace(" ", "", regex=False)
              .str.extract(r"(-?[\d.]+)")[0]
              .astype(float)
    )


def parse_year(period: str) -> int:
    m = re.search(r"(202[0-9])", str(period))
    return int(m.group(1)) if m else 0


def parse_quarter(period: str) -> str:
    m = re.search(r"Q([1-4])", str(period), re.I)
    return f"Q{m.group(1)}" if m else "Annual"


# ── TAM 전처리 ────────────────────────────────────────────────

def process_tam() -> pd.DataFrame:
    path = latest_csv("tam_raw_*.csv")
    if not path:
        print("  [TAM] raw 파일 없음")
        return pd.DataFrame()
    print(f"  [TAM] {path.name} 로드")

    df = pd.read_csv(path, encoding="utf-8-sig")
    # 컬럼명 호환: sales_usd_bil(billion) → sales_usd_mil(million) 변환
    if "sales_usd_bil" in df.columns and "sales_usd_mil" not in df.columns:
        df["sales_usd_mil"] = pd.to_numeric(df["sales_usd_bil"], errors="coerce") * 1000
    df["sales_usd_mil"] = clean_numeric(df["sales_usd_mil"])
    df["year"]    = df["period"].apply(parse_year)
    df["quarter"] = df["period"].apply(parse_quarter)
    df = df[df["year"].between(2021, 2026)].dropna(subset=["sales_usd_mil"])

    annual = (
        df[df["quarter"] == "Annual"]
        .groupby(["year", "source"], as_index=False)["sales_usd_mil"]
        .mean()
    )
    if annual.empty:
        annual = (
            df.groupby(["year", "source"], as_index=False)["sales_usd_mil"]
            .sum()
        )
    annual = annual.rename(columns={"sales_usd_mil": "TAM_usd_mil"})
    print(f"    -> {len(annual)}행")
    return annual


# -- SAM 전처리 --

def process_sam() -> pd.DataFrame:
    path = latest_csv("sam_raw_*.csv")
    if not path:
        print("  [SAM] raw 파일 없음")
        return pd.DataFrame()
    print(f"  [SAM] {path.name} 로드")

    df = pd.read_csv(path, encoding="utf-8-sig")
    if "sales_usd_bil" in df.columns and "sales_usd_mil" not in df.columns:
        df["sales_usd_mil"] = pd.to_numeric(df["sales_usd_bil"], errors="coerce") * 1000
    df["sales_usd_mil"] = clean_numeric(df["sales_usd_mil"])
    df["year"] = df["period"].apply(parse_year)
    df = df[df["year"].between(2021, 2026)].dropna(subset=["sales_usd_mil"])
    df = df.rename(columns={"sales_usd_mil": "SAM_usd_mil"})
    print(f"    -> {len(df)}행")
    return df


# ── SOM 전처리 ────────────────────────────────────────────────

def process_som() -> pd.DataFrame:
    path = latest_csv("som_raw_*.csv")
    if not path:
        print("  [SOM] raw 파일 없음")
        return pd.DataFrame()
    print(f"  [SOM] {path.name} 로드")

    df = pd.read_csv(path, encoding="utf-8-sig")
    df["revenue_usd_mil"] = pd.to_numeric(df["revenue_usd_mil"], errors="coerce")
    df = df[df["year"].between(2021, 2026)].dropna(subset=["revenue_usd_mil"])

    # 기업 × 연도 연간 합산
    annual = (
        df.groupby(["company_name", "company_dir", "peer_group", "year"], as_index=False)
          ["revenue_usd_mil"].sum()
          .rename(columns={"revenue_usd_mil": "SOM_usd_mil"})
    )
    print(f"    → {len(annual)}행 (기업×연도)")
    return annual


# ── 통합 요약 ─────────────────────────────────────────────────

def build_summary(df_tam: pd.DataFrame, df_sam: pd.DataFrame, df_som: pd.DataFrame) -> pd.DataFrame:
    """SOM × TAM 병합 → 점유율 계산."""
    if df_som.empty:
        return pd.DataFrame()

    result = df_som.copy()

    if not df_tam.empty:
        tam_yr = (
            df_tam.groupby("year")["TAM_usd_mil"].mean().reset_index()
        )
        result = result.merge(tam_yr, on="year", how="left")
        result["SOM_share_pct"] = (
            result["SOM_usd_mil"] / result["TAM_usd_mil"] * 100
        ).round(4)
    else:
        result["TAM_usd_mil"]   = np.nan
        result["SOM_share_pct"] = np.nan

    # peer_group 기준 SAM 매핑
    if not df_sam.empty:
        sam_grp = (
            df_sam.groupby(["year", "segment"])["SAM_usd_mil"].mean().reset_index()
        )
        # peer_group → SAM 세그먼트 매핑
        # universe CSV의 peer_group 값: 파운드리/제조, 팹리스/설계, 장비, 소재, 소재/부품 등
        seg_map = {
            "장비":           "장비",
            "소재":           "로직",      # 소재·부품은 로직/전체에 귀속
            "팹리스":         "로직",      # 팹리스 → 로직 SAM
            "설계":           "로직",
            "디자인":         "로직",
            "파운드리":       "로직",      # 파운드리 → 로직 SAM
            "제조":           "로직",
            "후공정":         "로직",      # OSAT → 로직 SAM
            "패키징":         "로직",
            "테스트":         "로직",
            "소켓":           "로직",
            "MCU":            "로직",
            "차량용":         "로직",
            "메모리":         "메모리",
        }
        def map_seg(pg: str) -> str:
            pg_str = str(pg)
            for k, v in seg_map.items():
                if k in pg_str:
                    return v
            return "로직"  # 기본값: 로직

        result["_sam_seg"] = result["peer_group"].apply(map_seg)
        sam_pivot = sam_grp.rename(columns={"segment": "_sam_seg"})
        result = result.merge(sam_pivot, on=["year", "_sam_seg"], how="left")
        result = result.drop(columns=["_sam_seg"])
    else:
        result["SAM_usd_mil"] = np.nan

    return result


# ── 메인 ─────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    print("=" * 55)
    print("전처리 시작")
    print(f"입력 경로: {SECTOR_MACRO}")
    print("=" * 55)

    if args.dry_run:
        for pat in ["tam_raw_*.csv", "sam_raw_*.csv", "som_raw_*.csv"]:
            f = latest_csv(pat)
            print(f"  {pat:25s} → {f.name if f else '없음'}")
        return 0

    print("\n[1] TAM")
    df_tam = process_tam()
    print("\n[2] SAM")
    df_sam = process_sam()
    print("\n[3] SOM")
    df_som = process_som()

    print("\n[4] 통합 요약 생성")
    summary = build_summary(df_tam, df_sam, df_som)

    now = datetime.now().strftime("%Y%m%d")

    if not summary.empty:
        csv_path  = SECTOR_MACRO / f"market_size_summary_{now}.csv"
        json_path = SECTOR_MACRO / f"market_size_summary_{now}.json"
        summary.to_csv(csv_path, index=False, encoding="utf-8-sig")
        summary.to_json(json_path, orient="records", force_ascii=False, indent=2)
        print(f"  → CSV : {csv_path}")
        print(f"  → JSON: {json_path}")
        print(f"\n[미리보기]")
        print(summary.head(10).to_string(index=False))
    else:
        print("  [경고] 통합 데이터 없음. TAM/SAM/SOM 수집 먼저 실행하세요.")

    # TAM/SAM 단독 저장
    if not df_tam.empty:
        df_tam.to_csv(SECTOR_MACRO / f"tam_processed_{now}.csv",
                      index=False, encoding="utf-8-sig")
    if not df_sam.empty:
        df_sam.to_csv(SECTOR_MACRO / f"sam_processed_{now}.csv",
                      index=False, encoding="utf-8-sig")

    print("\n완료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())