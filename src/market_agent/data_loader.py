from __future__ import annotations
from pathlib import Path
from dataclasses import dataclass
import pandas as pd
import requests
from .config import MARKET_WORKBOOK_PATH, MARKET_WORKBOOK_URL


@dataclass
class WorkbookData:
    df_base:     pd.DataFrame
    df_policy:   pd.DataFrame
    df_growth:   pd.DataFrame
    df_comp:     pd.DataFrame
    df_chain:    pd.DataFrame
    df_oecd_raw: pd.DataFrame


def download_workbook(destination=None):
    path = Path(destination or MARKET_WORKBOOK_PATH)
    if path.exists():
        return path

    raise FileNotFoundError(
        f"엑셀 파일이 없습니다: {path}\n"
        "repo 안의 data/반도체/common/data/Market_통합.xlsx 파일을 확인하세요."
    )


def load_workbook() -> WorkbookData:
    download_workbook()
    xl = pd.ExcelFile(MARKET_WORKBOOK_PATH)
    return WorkbookData(
        df_base=xl.parse("기본"),
        df_policy=xl.parse("산업정책"),
        df_growth=xl.parse("산업성장률+진입장벽"),
        df_comp=xl.parse("산업 내 경쟁구조"),
        df_chain=xl.parse("벨류체인"),
        df_oecd_raw=xl.parse("OECD 경개선행지수"),
    )


def get_static_data(company: str, workbook: WorkbookData) -> dict:
    # 밸류체인
    chain_row = workbook.df_chain[workbook.df_chain.iloc[:, 0] == company]
    chain: dict[str, str] = {}
    if not chain_row.empty:
        row = chain_row.iloc[0]
        chain = {
            "position": str(row.iloc[1]),
            "products": str(row.iloc[2]),
            "process":  str(row.iloc[3]),
        }

    # 기본지표
    base: dict[str, str] = {}
    for _, row in workbook.df_base.iterrows():
        label = str(row.iloc[0])
        val   = str(row.get(company, ""))
        if val not in ["nan", ""]:
            base[label] = val

    # 경쟁구조
    comp_rows = workbook.df_comp[
        workbook.df_comp.iloc[:, 0].astype(str).str.contains(company, na=False)
    ]
    competitors: list[dict[str, str]] = []
    for _, row in comp_rows.iterrows():
        competitors.append({
            "name":     str(row.iloc[1]),
            "price":    str(row.iloc[4]),
            "momentum": str(row.iloc[9]),
        })

    # 산업정책
    policy = {
        "policies": workbook.df_policy.iloc[:, 0].dropna().tolist(),
        "trends":   workbook.df_policy.iloc[:, 1].dropna().tolist(),
    }

    # 산업 성장 단계
    growth_rows = workbook.df_growth.dropna(how="all").iloc[1:]
    growth: dict[str, dict[str, str]] = {}
    for _, row in growth_rows.iterrows():
        if str(row.iloc[0]) not in ["nan", ""]:
            growth[str(row.iloc[0])] = {
                "반도체": str(row.iloc[1]),
                "배터리": str(row.iloc[2]),
                "바이오": str(row.iloc[3]),
            }

    return {
        "chain":       chain,
        "base":        base,
        "competitors": competitors,
        "policy":      policy,
        "growth":      growth,
    }


def fallback_oecd_from_excel(workbook: WorkbookData) -> dict[str, float]:
    df = workbook.df_oecd_raw.iloc[3:].dropna(how="all")
    last_row = df.iloc[-1]
    return {
        "G20": float(last_row.iloc[1]),
        "한국": float(last_row.iloc[2]),
        "미국": float(last_row.iloc[3]),
        "중국": float(last_row.iloc[4]),
    }
