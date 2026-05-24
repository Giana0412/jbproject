from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import os
import re
from typing import Iterable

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


ROOT_DIR = Path(__file__).resolve().parents[2]
WORKBOOK_FILENAME = "Market_통합.xlsx"


def _decode_escaped_unicode(text: object) -> str:
    """Decode zip-extracted names like '#Ud1b5#Ud569' into Korean."""
    s = str(text or "")
    return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)


def _same_workbook_name(path: Path) -> bool:
    return _decode_escaped_unicode(path.name) == WORKBOOK_FILENAME


def _existing_file(path: Path | str | None) -> Path | None:
    if not path:
        return None

    p = Path(path)
    try:
        if p.exists() and p.is_file():
            return p
    except Exception:
        return None

    return None


def _candidate_workbook_paths() -> list[Path]:
    
    env_path = os.getenv("MARKET_WORKBOOK_PATH", "").strip()
    candidates: list[Path] = []

    if env_path:
        candidates.append(Path(env_path))

    # Path calculated by src/market_agent/config.py / common.data_paths.field_data_file
    candidates.append(Path(MARKET_WORKBOOK_PATH))

    # Canonical and legacy field-level locations.
    candidates.extend([
        ROOT_DIR / "data" / "반도체" / "_sector_common" / "source_data" / WORKBOOK_FILENAME,
        ROOT_DIR / "data" / "반도체" / "_sector_common" / "data" / WORKBOOK_FILENAME,
        ROOT_DIR / "data" / "반도체" / "common" / "data" / WORKBOOK_FILENAME,
        ROOT_DIR / "data" / "반도체" / "source_data" / WORKBOOK_FILENAME,
        ROOT_DIR / "data" / "반도체" / "data" / WORKBOOK_FILENAME,
        ROOT_DIR / "data" / WORKBOOK_FILENAME,
        ROOT_DIR / "workspace" / "data" / WORKBOOK_FILENAME,
        ROOT_DIR / "workspace" / WORKBOOK_FILENAME,
    ])

    # Deduplicate while preserving order.
    seen: set[str] = set()
    unique: list[Path] = []
    for p in candidates:
        key = str(p).replace("\\", "/")
        if key not in seen:
            seen.add(key)
            unique.append(p)

    return unique


def _recursive_find_workbook(search_roots: Iterable[Path]) -> Path | None:
    """Find Market_통합.xlsx even if Korean filenames were zip-escaped."""
    for root in search_roots:
        if not root.exists() or not root.is_dir():
            continue

        try:
            for path in root.rglob("*.xlsx"):
                if _same_workbook_name(path):
                    return path
        except Exception:
            continue

    return None


def resolve_workbook_path(destination: str | Path | None = None) -> Path:
    # 1) 명시적 destination
    if destination:
        explicit = _existing_file(destination)
        if explicit:
            return explicit

    # 2) 새 경로: data/market_excel/market_final_*.xlsx 중 최신 파일
    project_root = Path(__file__).resolve().parents[2]
    market_excel_dir = project_root / "data" / "market_excel"
    if market_excel_dir.exists():
        files = list(market_excel_dir.glob("market_final_*.xlsx"))
        if files:
            latest = max(files, key=lambda f: f.stat().st_mtime)
            print(f"[Market Agent] Using market_excel file: {latest.name}")
            return latest

    # 3) 기존 후보 경로 순회
    for candidate in _candidate_workbook_paths():
        found = _existing_file(candidate)
        if found:
            return found

    # 4) 재귀 검색
    recursive = _recursive_find_workbook([
        ROOT_DIR / "data",
        ROOT_DIR / "workspace",
    ])
    if recursive:
        return recursive

    # 5) 최종 fallback
    return Path(destination or MARKET_WORKBOOK_PATH)


def download_workbook(destination: str | Path | None = None) -> Path:
   
    path = resolve_workbook_path(destination)

    if path.exists() and path.is_file():
        return path

    raise FileNotFoundError(
        "Local Market workbook not found. "
        "If MARKET_WORKBOOK_URL is set, load_workbook() will read it in memory."
    )


def _get_workbook_url() -> str:
    
    url = os.getenv("MARKET_WORKBOOK_URL", "") or MARKET_WORKBOOK_URL or ""
    return url.strip().strip('"').strip("'")


def _load_excel_from_url() -> pd.ExcelFile:
    
    url = _get_workbook_url()

    if not url:
        checked = "\n".join(f"- {p}" for p in _candidate_workbook_paths())
        raise FileNotFoundError(
            "Market workbook not found and MARKET_WORKBOOK_URL is empty.\n"
            f"Expected filename: {WORKBOOK_FILENAME}\n"
            "Checked candidate paths:\n"
            f"{checked}\n\n"
            "Set MARKET_WORKBOOK_URL in .env with a raw xlsx URL."
        )

    response = requests.get(
        url,
        timeout=int(os.getenv("REQUEST_TIMEOUT", "30") or 30),
        headers={
            "User-Agent": "AlphaProve-MarketAgent/1.0",
            "Accept": (
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,"
                "application/octet-stream,*/*"
            ),
        },
    )
    response.raise_for_status()

    content = response.content or b""

    # xlsx is a zip container, so it usually starts with PK.
    if len(content) < 1024 or content[:2] != b"PK":
        raise ValueError(
            "MARKET_WORKBOOK_URL response is not a valid xlsx file. "
            "Use GitHub raw URL, not blob URL."
        )

    print("[Market] local workbook 없음 → MARKET_WORKBOOK_URL 원천을 메모리에서 직접 로딩")
    print("[Market] workbook source: remote_market_workbook_in_memory")

    return pd.ExcelFile(BytesIO(content))


def load_workbook() -> WorkbookData:

    workbook_path = resolve_workbook_path()

    if workbook_path.exists() and workbook_path.is_file():
        print(f"[Market] workbook path: {workbook_path}")
        xl = pd.ExcelFile(workbook_path)
    else:
        xl = _load_excel_from_url()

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
            "process": str(row.iloc[3]),
        }

    # 기본지표
    base: dict[str, str] = {}
    for _, row in workbook.df_base.iterrows():
        label = str(row.iloc[0])
        val = str(row.get(company, ""))

        if val not in ["nan", ""]:
            base[label] = val

    # 경쟁구조
    comp_rows = workbook.df_comp[
        workbook.df_comp.iloc[:, 0].astype(str).str.contains(company, na=False)
    ]

    competitors: list[dict[str, str]] = []
    for _, row in comp_rows.iterrows():
        competitors.append({
            "name": str(row.iloc[1]),
            "price": str(row.iloc[4]),
            "momentum": str(row.iloc[9]),
        })

    # 산업정책
    policy = {
        "policies": workbook.df_policy.iloc[:, 0].dropna().tolist(),
        "trends": workbook.df_policy.iloc[:, 1].dropna().tolist(),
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
        "chain": chain,
        "base": base,
        "competitors": competitors,
        "policy": policy,
        "growth": growth,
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
def filter_by_cutoff(df: "pd.DataFrame", as_of_date: str, date_col: str = "date") -> "pd.DataFrame":
    import os
    import pandas as pd
    cutoff_str = as_of_date or os.getenv("MARKET_AS_OF_DATE", "")
    if not cutoff_str:
        return df
    cutoff = pd.to_datetime(cutoff_str)
    if date_col not in df.columns:
        return df
    return df[pd.to_datetime(df[date_col], errors="coerce") <= cutoff].copy()
