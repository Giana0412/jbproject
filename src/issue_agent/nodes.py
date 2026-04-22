from __future__ import annotations
import json
import re
8
from typing import Any, Callable
import pandas as pd
from .state import IssueAgentState
from .tools import fetch_news_for_company, filter_rss_for_company
def clean_json(raw_text: str) -> dict[str, Any]:
    """LLM 응답에서 코드펜스나 앞뒤 설명을 제거하고 JSON으로 변환합니다."""
    text = raw_text.strip()
    text = re.sub(r"^```json\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]
    return json.loads(text)
def make_prepare_node(
    df_keywords: pd.DataFrame,
    df_news: pd.DataFrame,
) -> Callable[[IssueAgentState], IssueAgentState]:
    def prepare_node(state: IssueAgentState) -> IssueAgentState:
        company_name = state["company_name"]
        keyword_rows = (
            df_keywords[df_keywords["기업명"] == company_name].fillna("").to_dict("records")
            if "기업명" in df_keywords.columns
            else []
        )
        news_rows = (
            df_news[df_news["기업명"] == company_name].fillna("").to_dict("records")
            if "기업명" in df_news.columns
            else []
        )
        rss_rows = filter_rss_for_company(company_name, state.get("rss_pool", []))
        live_news = fetch_news_for_company(company_name)
        return {
            **state,
            "keyword_data": keyword_rows,
            "news_data": news_rows + live_news,
            "rss_data": rss_rows,
        }
    return prepare_node
def make_analyze_node(issue_chain) -> Callable[[IssueAgentState], IssueAgentState]:
    def analyze_node(state: IssueAgentState) -> IssueAgentState:
        raw_result = issue_chain.invoke(
            {
                "company_name": state["company_name"],
                "keyword_data": state.get("keyword_data", []),
                "news_data": state.get("news_data", []),
                "rss_data": state.get("rss_data", []),
            }
        )
        return {**state, "analysis": clean_json(raw_result)}
    return analyze_node