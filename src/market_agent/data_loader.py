from __future__ import annotations

from dataclasses import dataclass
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
    """Return market workbook candidates in compatibility-priority order.

    The project recently moved from workspace/ to data/.  Some branches use
    data/반도체/_sector_common/source_data/, while older/current local folders may
    still have data/반도체/common/data/ or data/반도체/_sector_common/data/.
    This resolver accepts all known layouts so Market Agent does not fail when
    the Excel file exists in a compatible location.
    """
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
    """Resolve the Market workbook from all supported project layouts."""
    explicit = _existing_file(destination)
    if explicit:
        return explicit

    for candidate in _candidate_workbook_paths():
        found = _existing_file(candidate)
        if found:
            return found

    recursive = _recursive_find_workbook([
        ROOT_DIR / "data",
        ROOT_DIR / "workspace",
    ])
    if recursive:
        return recursive

    # Return the preferred canonical path for a clear error / optional download.
    return Path(destination or MARKET_WORKBOOK_PATH)


def download_workbook(destination: str | Path | None = None) -> Path:
    """Return the local workbook path, downloading only when explicitly possible.

    Historical function name kept for backward compatibility with runner.py.
    """
    path = resolve_workbook_path(destination)
    if path.exists():
        return path

    url = (MARKET_WORKBOOK_URL or "").strip()
    if url:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            response = requests.get(url, timeout=int(os.getenv("REQUEST_TIMEOUT", "30") or 30))
            response.raise_for_status()
            path.write_bytes(response.content)
            if path.exists() and path.stat().st_size > 0:
                return path
        except Exception:
            # Fall through to the detailed FileNotFoundError below.
            pass

    checked = "\n".join(f"- {p}" for p in _candidate_workbook_paths())
    raise FileNotFoundError(
        "Market workbook not found.\n"
        f"Expected filename: {WORKBOOK_FILENAME}\n"
        "Checked candidate paths:\n"
        f"{checked}\n\n"
        "Recommended fix: keep one copy at either\n"
        "- data/반도체/_sector_common/source_data/Market_통합.xlsx  (new canonical)\n"
        "- data/반도체/_sector_common/data/Market_통합.xlsx         (existing sector common)\n"
        "- data/반도체/common/data/Market_통합.xlsx                 (legacy common)\n"
    )


def load_workbook() -> WorkbookData:
    workbook_path = download_workbook()
    print(f"[Market] workbook path: {workbook_path}")
    xl = pd.ExcelFile(workbook_path)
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
