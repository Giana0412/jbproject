from pathlib import Path

import pandas as pd
import requests


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
LOCAL_EXCEL_PATH = DATA_DIR / "Issue_Integration.xlsx"
EXCEL_URL = "https://raw.githubusercontent.com/MuticampusFinance/IssueAgent_files/main/Issue_Integration.xlsx"


def ensure_excel_file() -> Path:
    if LOCAL_EXCEL_PATH.exists():
        return LOCAL_EXCEL_PATH

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    response = requests.get(EXCEL_URL, timeout=30)
    response.raise_for_status()
    LOCAL_EXCEL_PATH.write_bytes(response.content)

    return LOCAL_EXCEL_PATH


def load_issue_frames():
    excel_path = ensure_excel_file()
    xls = pd.ExcelFile(excel_path)

    if len(xls.sheet_names) < 2:
        raise ValueError(f"엑셀 시트가 2개 이상 필요합니다. 현재 시트: {xls.sheet_names}")

    df_keywords = pd.read_excel(excel_path, sheet_name=xls.sheet_names[0])
    df_news = pd.read_excel(excel_path, sheet_name=xls.sheet_names[1])

    return df_keywords, df_news


def load_issue_data():
    return load_issue_frames()