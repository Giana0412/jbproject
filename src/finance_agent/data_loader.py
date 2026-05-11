import pandas as pd
from datetime import timedelta
from typing import Dict, Any, List


def calculate_annual_stock_metrics(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date")
    df["year"] = df["Date"].dt.year

    results = []

    for year, group in df.groupby("year"):
        group = group.sort_values("Date")

        start_price = group.iloc[0]["Close"]
        end_price = group.iloc[-1]["Close"]

        annual_return = ((end_price / start_price) - 1) * 100

        cumulative_max = group["Close"].cummax()
        drawdown = ((group["Close"] - cumulative_max) / cumulative_max) * 100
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
    df["Date"] = pd.to_datetime(df["Date"])
    df["year"] = df["Date"].dt.year
    summaries = []

    for year, grp in df.groupby("year"):
        grp = grp.sort_values("Date")
        entry: Dict[str, Any] = {"year": int(year)}

        # 종가 통계
        entry["close_start"] = round(float(grp.iloc[0]["Close"]), 2)
        entry["close_end"] = round(float(grp.iloc[-1]["Close"]), 2)
        entry["close_high"] = round(float(grp["Close"].max()), 2)
        entry["close_low"] = round(float(grp["Close"].min()), 2)

        # 거래량 통계
        if "Volume" in grp.columns:
            entry["volume_mean"] = round(float(grp["Volume"].mean()), 0)

        # 거래량 이동평균 대비 비율
        ma_col = "거래량_이동평균대비비율"
        if ma_col in grp.columns:
            entry["volume_ma_ratio_mean"] = round(float(grp[ma_col].mean()), 4)

        # VKOSPI 통계
        if "VKOSPI" in grp.columns and grp["VKOSPI"].notna().any():
            entry["vkospi_mean"] = round(float(grp["VKOSPI"].mean()), 2)

        summaries.append(entry)

    return summaries


def load_finance_data(path: str, year=2023) -> Dict[str, Any]:
    df = pd.read_csv(path)

    df = df.dropna(axis=1, how="all")
    df = df.dropna(axis=0, how="all")

    df["year"] = df["year"].astype(int)
    df = df[df["year"].between(year, 2025)]

    meta = {
        "company_name": df.iloc[0]['company'],
        "classification": df.iloc[0]['fs_div_used']
    }

    df = df.drop(['company', 'fs_div_used'], axis=1)
    finance_data = df.to_dict(orient='records')

    return {
        "meta": meta,
        "finance_data": finance_data
    }

def load_stock_data(path: str) -> Dict[str, Any]:
    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df[df["Date"] >= "2023-01-01"].sort_values("Date")

    annual_metrics = calculate_annual_stock_metrics(df)
    yearly_summary = _summarize_stock_by_year(df)

    meta = {
        "company_name": df.iloc[0]["회사명"],
        "ticker": str(df.iloc[0]["종목코드"]),
        "market": df.iloc[0]["시장"],
    }

    # 메타 컬럼 제거 후 원 데이터 준비
    df_clean = df.drop(["회사명", "종목코드", "시장"], axis=1)

    # 최근 n개월 원 데이터
    latest_date = df_clean["Date"].max()
    month_ago = latest_date - timedelta(days=30)
    recent_df = df_clean[df_clean["Date"] >= month_ago].copy()
    recent_df["Date"] = recent_df["Date"].dt.strftime("%Y-%m-%d")
    recent_1m = recent_df.to_dict(orient="records")

    return {
        "meta": meta,
        "recent_1m": recent_1m  ,
        "yearly_summary": yearly_summary,
        "annual_metrics": annual_metrics,
    }


def get_stock_data_range(path: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """에이전트가 추가 요청한 기간의 원 데이터를 반환합니다."""
    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df[(df["Date"] >= start_date) & (df["Date"] <= end_date)]
    df = df.sort_values("Date")
    df = df.drop(["회사명", "종목코드", "시장"], axis=1, errors="ignore")
    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
    return df.to_dict(orient="records")


def check_warning_stock(path: str, company_name: str) -> Dict[str, Any]:
    df = pd.read_csv(path)
    matched = df[df['종목명'].str.strip() == company_name.strip()]

    if matched.empty:
        return {
            "warning": False,
            "message": None,
            "source_date": None
        }

    latest_row = matched.iloc[0]

    return {
        "warning": True,
        "message": f"{company_name}: 투자경고종목 목록에 포함되어 있으므로 단기 과열 및 변동성 확대 가능성에 유의해야 합니다.",
        "date": str(latest_row.get("공시일")),
        "source": str(latest_row.get("출처"))
    }
