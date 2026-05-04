from __future__ import annotations

from dataclasses import dataclass
import pandas as pd
import requests

from .config import MARKET_WORKBOOK_PATH, MARKET_WORKBOOK_URL


@dataclass
class WorkbookData:
    df_base: pd.DataFrame
    df_policy: pd.DataFrame
    df_growth: pd.DataFrame
    df_comp: pd.DataFrame
    df_chain: pd.DataFrame
    df_oecd_raw: pd.DataFrame


def download_workbook(force: bool = False) -> None:
    if MARKET_WORKBOOK_PATH.exists() and not force:
        return

    response = requests.get(MARKET_WORKBOOK_URL, timeout=30)
    response.raise_for_status()
    MARKET_WORKBOOK_PATH.write_bytes(response.content)


def load_workbook(force_download: bool = False) -> WorkbookData:
    download_workbook(force=force_download)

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
    chain = _get_chain_data(company, workbook)
    base = _get_base_data(company, workbook)
    competitors = _get_competitor_data(company, workbook)
    policy = _get_policy_data(workbook)
    growth = _get_growth_data(workbook)

    return {
        "chain": chain,
        "base": base,
        "competitors": competitors,
        "policy": policy,
        "growth": growth,
    }


def _get_chain_data(company: str, workbook: WorkbookData) -> dict:
    row_df = workbook.df_chain[workbook.df_chain.iloc[:, 0] == company]

    if row_df.empty:
        return {}

    row = row_df.iloc[0]

    return {
        "position": str(row.iloc[1]),
        "products": str(row.iloc[2]),
        "process": str(row.iloc[3]),
    }


def _get_base_data(company: str, workbook: WorkbookData) -> dict:
    base = {}

    for _, row in workbook.df_base.iterrows():
        label = str(row.iloc[0])
        value = str(row.get(company, ""))

        if value not in ["nan", ""]:
            base[label] = value

    return base


def _get_competitor_data(company: str, workbook: WorkbookData) -> list[dict]:
    rows = workbook.df_comp[
        workbook.df_comp.iloc[:, 0].astype(str).str.contains(company, na=False)
    ]

    competitors = []

    for _, row in rows.iterrows():
        competitors.append({
            "name": str(row.iloc[1]),
            "price": str(row.iloc[4]),
            "momentum": str(row.iloc[9]),
        })

    return competitors


def _get_policy_data(workbook: WorkbookData) -> dict:
    return {
        "policies": workbook.df_policy.iloc[:, 0].dropna().astype(str).tolist(),
        "trends": workbook.df_policy.iloc[:, 1].dropna().astype(str).tolist(),
    }


def _get_growth_data(workbook: WorkbookData) -> dict:
    rows = workbook.df_growth.dropna(how="all").iloc[1:]

    growth = {}

    for _, row in rows.iterrows():
        category = str(row.iloc[0])

        if category not in ["nan", ""]:
            growth[category] = {
                "반도체": str(row.iloc[1]),
                "배터리": str(row.iloc[2]),
                "바이오": str(row.iloc[3]),
            }

    return growth


def fallback_oecd_from_excel(workbook: WorkbookData) -> dict[str, float]:
    df = workbook.df_oecd_raw.iloc[3:].dropna(how="all")
    last_row = df.iloc[-1]

    return {
        "G20": float(last_row.iloc[1]),
        "한국": float(last_row.iloc[2]),
        "미국": float(last_row.iloc[3]),
        "중국": float(last_row.iloc[4]),
    }