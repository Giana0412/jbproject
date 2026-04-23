import pandas as pd
from typing import Dict, Any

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
    df = df[df['Date'] >= "2023-01-01"]

    meta = {
        "company_name": df.iloc[0]['회사명'],
        "ticker": str(df.iloc[0]['종목코드']),
        "market": df.iloc[0]['시장']
    }

    df = df.drop(['회사명', '종목코드', '시장'], axis=1)
    stock_data = df.to_dict(orient="records")

    return {
        "meta": meta,
        "stock_data": stock_data
    }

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
