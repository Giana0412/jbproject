from __future__ import annotations
from pathlib import Path
import pandas as pd
import requests
5
from .config import SETTINGS
def ensure_excel_file() -> Path:
    """로컬에 엑셀 파일이 없으면 지정한 URL에서 내려받습니다."""
    file_path = Path(SETTINGS.excel_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if file_path.exists():
        return file_path
    response = requests.get(SETTINGS.excel_url, timeout=30)
    response.raise_for_status()
    file_path.write_bytes(response.content)
    return file_path
def load_issue_frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    """이슈 키워드 시트와 뉴스 정규화 시트를 읽어옵니다."""
    excel_path = ensure_excel_file()
    df_keywords = pd.read_excel(excel_path, sheet_name="ISSUE_키워드빈도")
    df_news = pd.read_excel(excel_path, sheet_name="ISSUE_정규화")
    if "기업명" in df_keywords.columns:
        df_keywords["기업명"] = df_keywords["기업명"].astype(str).str.strip()
    if "기업명" in df_news.columns:
        df_news["기업명"] = df_news["기업명"].astype(str).str.strip()
    return df_keywords, df_news
def get_company_list(df_keywords: pd.DataFrame, df_news: pd.DataFrame) -> list[str]:
    companies: set[str] = set()
    if "기업명" in df_keywords.columns:
        companies.update(
            df_keywords["기업명"].dropna().astype(str).str.strip().tolist()
        )
    if "기업명" in df_news.columns:
        companies.update(
            df_news["기업명"].dropna().astype(str).str.strip().tolist()
        )
    return sorted(company for company in companies if company)