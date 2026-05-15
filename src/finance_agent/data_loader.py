from datetime import timedelta
from pathlib import Path
from typing import Any

import pandas as pd


def _read_csv_any(path: str | Path) -> pd.DataFrame:
    """Read CSV robustly across utf-8-sig / utf-8 / cp949.

    Finance Intake outputs are usually utf-8-sig, but team files may vary.
    """
    p = Path(path)
    last_error: Exception | None = None

    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return pd.read_csv(p, encoding=enc)
        except Exception as exc:
            last_error = exc

    if last_error:
        raise last_error

    return pd.read_csv(p)


def _clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip().lstrip("\ufeff") for c in out.columns]
    return out


def _infer_company_name_from_path(path: str | Path) -> str:
    p = Path(path)
    stem = p.stem

    for suffix in (
        "_재무",
        "_재무데이터",
        "_financial",
        "_finance",
        "_주식",
        "_stock",
        "_price",
    ):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
            break

    if stem:
        return stem

    if p.parent.name and p.parent.name != "finance":
        return p.parent.name

    if p.parent.parent.name:
        return p.parent.parent.name

    return "unknown_company"


def _pick_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    lower_to_original = {str(c).strip().lower(): c for c in df.columns}

    for c in candidates:
        if c in df.columns:
            return c
        found = lower_to_original.get(c.lower())
        if found:
            return found

    return None


def _ensure_finance_agent_columns(df: pd.DataFrame, path: str | Path) -> pd.DataFrame:
    """Guarantee columns expected by the existing Finance Agent.

    Older finance_agent/data_loader.py assumed every finance CSV already had:
      - company
      - fs_div_used

    New finance_intake outputs such as DB하이텍_재무데이터.csv may not include them.
    This keeps the agent compatible without changing Finance Intake itself.
    """
    out = _clean_columns(df)

    if "company" not in out.columns:
        # Accept a few possible variants first.
        existing = _pick_column(out, ["회사명", "corp_name", "company_name", "name"])
        if existing:
            out["company"] = out[existing].astype(str)
        else:
            out["company"] = _infer_company_name_from_path(path)

    if "fs_div_used" not in out.columns:
        existing = _pick_column(out, ["fs_div", "fs_division", "연결구분", "재무제표구분"])
        if existing:
            out["fs_div_used"] = out[existing].astype(str)
        else:
            out["fs_div_used"] = "CFS"

    return out


def calculate_annual_stock_metrics(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"])
    df = df.sort_values("Date")
    df["year"] = df["Date"].dt.year

    results = []

    for year, group in df.groupby("year"):
        group = group.sort_values("Date")
        close = pd.to_numeric(group["Close"], errors="coerce").dropna()

        if close.empty:
            continue

        start_price = close.iloc[0]
        end_price = close.iloc[-1]

        if start_price in (0, None) or pd.isna(start_price):
            annual_return = 0.0
        else:
            annual_return = ((end_price / start_price) - 1) * 100

        cumulative_max = close.cummax()
        drawdown = ((close - cumulative_max) / cumulative_max) * 100
        annual_mdd = drawdown.min()

        results.append({
            "year": int(year),
            "annual_return_%": round(float(annual_return), 2),
            "annual_mdd_%": round(float(annual_mdd), 2),
        })

    return results


def _summarize_stock_by_year(df: pd.DataFrame) -> list[dict]:
    """연도별 주가·거래량·변동성 핵심 통계를 집계합니다."""
    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"])
    df["year"] = df["Date"].dt.year
    summaries = []

    for year, grp in df.groupby("year"):
        grp = grp.sort_values("Date")
        close = pd.to_numeric(grp["Close"], errors="coerce").dropna()

        if close.empty:
            continue

        entry: dict[str, Any] = {"year": int(year)}
        entry["close_start"] = round(float(close.iloc[0]), 2)
        entry["close_end"] = round(float(close.iloc[-1]), 2)
        entry["close_high"] = round(float(close.max()), 2)
        entry["close_low"] = round(float(close.min()), 2)

        if "Volume" in grp.columns:
            entry["volume_mean"] = round(float(pd.to_numeric(grp["Volume"], errors="coerce").mean()), 0)

        ma_col = "거래량_이동평균대비비율"
        if ma_col in grp.columns:
            entry["volume_ma_ratio_mean"] = round(float(pd.to_numeric(grp[ma_col], errors="coerce").mean()), 4)

        if "VKOSPI" in grp.columns and grp["VKOSPI"].notna().any():
            entry["vkospi_mean"] = round(float(pd.to_numeric(grp["VKOSPI"], errors="coerce").mean()), 2)

        summaries.append(entry)

    return summaries


def load_finance_data(path: str, year: int = 2023) -> dict[str, Any]:
    df = _read_csv_any(path)
    df = _ensure_finance_agent_columns(df, path)

    df = df.dropna(axis=1, how="all")
    df = df.dropna(axis=0, how="all")

    if df.empty:
        raise ValueError(f"finance csv is empty after cleaning: {path}")

    if "year" not in df.columns:
        raise KeyError(f"finance csv has no 'year' column: {path}")

    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.dropna(subset=["year"]).copy()
    df["year"] = df["year"].astype(int)
    df = df[df["year"].between(year, 2025)]

    if df.empty:
        raise ValueError(f"finance csv has no usable rows between {year} and 2025: {path}")

    meta = {
        "company_name": str(df.iloc[0].get("company") or _infer_company_name_from_path(path)),
        "classification": str(df.iloc[0].get("fs_div_used") or "CFS"),
    }

    df = df.drop(["company", "fs_div_used"], axis=1, errors="ignore")
    finance_data = df.to_dict(orient="records")

    return {
        "meta": meta,
        "finance_data": finance_data,
    }


def load_stock_data(path: str) -> dict[str, Any]:
    df = _read_csv_any(path)
    df = _clean_columns(df)

    # Accept raw Finance Intake stock CSV too.
    rename_map = {
        "날짜": "Date",
        "시가": "Open",
        "고가": "High",
        "저가": "Low",
        "종가": "Close",
        "거래량": "Volume",
    }
    for old, new in rename_map.items():
        if old in df.columns and new not in df.columns:
            df[new] = df[old]

    if "Date" not in df.columns:
        # Many yfinance exports keep date in the first unnamed column.
        unnamed = [c for c in df.columns if str(c).lower().startswith("unnamed")]
        if unnamed:
            df["Date"] = df[unnamed[0]]

    if "Date" not in df.columns:
        raise KeyError(f"stock csv has no Date/날짜 column: {path}")

    if "Close" not in df.columns:
        raise KeyError(f"stock csv has no Close/종가 column: {path}")

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"])
    df = df[df["Date"] >= "2023-01-01"].sort_values("Date")

    if df.empty:
        raise ValueError(f"stock csv has no usable rows after 2023-01-01: {path}")

    annual_metrics = calculate_annual_stock_metrics(df)
    yearly_summary = _summarize_stock_by_year(df)

    inferred_company = _infer_company_name_from_path(path)

    meta = {
        "company_name": str(df.iloc[0].get("회사명") or inferred_company),
        "ticker": str(df.iloc[0].get("종목코드") or ""),
        "market": str(df.iloc[0].get("시장") or ""),
    }

    df_clean = df.drop(["회사명", "종목코드", "시장"], axis=1, errors="ignore")

    latest_date = df_clean["Date"].max()
    month_ago = latest_date - timedelta(days=30)
    recent_df = df_clean[df_clean["Date"] >= month_ago].copy()
    recent_df["Date"] = recent_df["Date"].dt.strftime("%Y-%m-%d")
    recent_1m = recent_df.to_dict(orient="records")

    return {
        "meta": meta,
        "recent_1m": recent_1m,
        "yearly_summary": yearly_summary,
        "annual_metrics": annual_metrics,
    }


def get_stock_data_range(path: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
    """에이전트가 추가 요청한 기간의 원 데이터를 반환합니다."""
    df = _read_csv_any(path)
    df = _clean_columns(df)

    if "Date" not in df.columns and "날짜" in df.columns:
        df["Date"] = df["날짜"]

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df[(df["Date"] >= start_date) & (df["Date"] <= end_date)]
    df = df.sort_values("Date")
    df = df.drop(["회사명", "종목코드", "시장"], axis=1, errors="ignore")
    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
    return df.to_dict(orient="records")


def check_warning_stock(path: str, company_name: str) -> dict[str, Any]:
    df = _read_csv_any(path)
    df = _clean_columns(df)

    if "종목명" not in df.columns:
        return {
            "warning": False,
            "message": None,
            "source_date": None,
        }

    matched = df[df["종목명"].astype(str).str.strip() == company_name.strip()]

    if matched.empty:
        return {
            "warning": False,
            "message": None,
            "source_date": None,
        }

    latest_row = matched.iloc[0]

    return {
        "warning": True,
        "message": f"{company_name}: 투자경고종목 목록에 포함되어 있으므로 단기 과열 및 변동성 확대 가능성에 유의해야 합니다.",
        "date": str(latest_row.get("공시일")),
        "source": str(latest_row.get("출처")),
    }
