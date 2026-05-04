# normalizer.py

import pandas as pd


def parse_date_value(x):
    """
    ECOS 분기/월/일자 형식 처리
    이미 datetime이면 그대로 반환
    """
    if pd.isna(x):
        return pd.NaT

    if isinstance(x, (pd.Timestamp,)):
        return x

    x = str(x).strip()

    for q, m in [("Q1", "01"), ("Q2", "04"), ("Q3", "07"), ("Q4", "10")]:
        if q in x:
            return x.replace(q, "") + m + "01"

    if len(x) == 6 and x.isdigit():
        return x + "01"

    return x


def normalize_date(df):
    if df is None or df.empty:
        return df

    if "date" in df.columns:
        df["date"] = df["date"].apply(parse_date_value)
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["date"] = df["date"].dt.tz_localize(None)

    return df


def normalize_numeric(df):
    if df is None or df.empty:
        return df

    for col in df.columns:
        if col != "date" and col not in ["title", "url", "source", "domain", "category", "country", "type", "status"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def drop_invalid_dates(df):
    if df is None or df.empty:
        return df

    if "date" in df.columns:
        df = df.dropna(subset=["date"])

    return df


def sort_by_date(df, ascending=True):
    if df is None or df.empty:
        return df

    if "date" in df.columns:
        df = df.sort_values("date", ascending=ascending).reset_index(drop=True)

    return df


def normalize(df):
    """
    일반 시계열 데이터 정리용
    ECOS, FRED, yfinance, OECD, 희토류, 헬륨 수치 데이터에 사용
    """
    if df is None or df.empty:
        return df

    df = df.copy()
    df = normalize_date(df)
    df = normalize_numeric(df)
    df = drop_invalid_dates(df)
    df = sort_by_date(df, ascending=True)

    return df


def normalize_news(df):
    """
    뉴스 / 규제 데이터 정리용
    """
    if df is None or df.empty:
        return df

    df = df.copy()

    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"])

    text_cols = ["title", "url", "source", "domain", "category", "country", "type", "status"]

    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    if "title" in df.columns:
        df = df[df["title"] != ""]

    if "date" in df.columns:
        df = df.sort_values("date", ascending=False).reset_index(drop=True)

    return df


def normalize_regulation(df):
    """
    규제 공고 데이터 정리용
    """
    return normalize_news(df)


def normalize_rare_earth(df):
    """
    희토류 데이터 정리용
    """
    return normalize(df)


def normalize_helium(df):
    """
    헬륨 데이터 정리용
    """
    return normalize(df)