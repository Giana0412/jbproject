from __future__ import annotations
from typing import Any

from .excel_loader import get_company_list, load_issue_frames
from .graph import build_issue_graph
from .tools import fetch_rss_articles


def run_company(company_name: str) -> dict[str, Any]:
    df_keywords, df_news = load_issue_frames()
    rss_pool = fetch_rss_articles()
    app = build_issue_graph(df_keywords, df_news)

    result = app.invoke(
        {
            "company_name": company_name,
            "rss_pool": rss_pool,
        }
    )
    return result.get("analysis", {})


def run_all_companies() -> dict[str, dict[str, Any]]:
    df_keywords, df_news = load_issue_frames()
    rss_pool = fetch_rss_articles()
    app = build_issue_graph(df_keywords, df_news)

    results: dict[str, dict[str, Any]] = {}

    for company_name in get_company_list(df_keywords, df_news):
        state = app.invoke(
            {
                "company_name": company_name,
                "rss_pool": rss_pool,
            }
        )
        results[company_name] = state.get("analysis", {})

    return results