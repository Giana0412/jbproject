from __future__ import annotations

from .excel_loader import load_issue_data
from .graph import build_issue_graph
from .tools import fetch_news_for_company, filter_rss_for_company


def run_company(company_name: str) -> dict:
    df_keywords, df_news = load_issue_data()

    related_rows = []
    if not df_keywords.empty and "기업명" in df_keywords.columns:
        related_rows = (
            df_keywords[df_keywords["기업명"] == company_name]
            .fillna("")
            .to_dict(orient="records")
        )

    news_items = fetch_news_for_company(company_name)
    rss_items = filter_rss_for_company(company_name, df_news)

    initial_state = {
        "company_name": company_name,
        "related_rows": related_rows,
        "news_items": news_items,
        "rss_items": rss_items,
    }

    graph = build_issue_graph()
    result = graph.invoke(initial_state)
    return result


def run_all_companies() -> list[dict]:
    df_keywords, _ = load_issue_data()

    if df_keywords.empty or "기업명" not in df_keywords.columns:
        return []

    companies = sorted(
        {
            str(name).strip()
            for name in df_keywords["기업명"].dropna().tolist()
            if str(name).strip()
        }
    )

    results = []
    for company_name in companies:
        results.append(run_company(company_name))
    return results


def run_issue_agent(company_name: str = "삼성전자") -> int:
    result = run_company(company_name)

    report = result.get("markdown_report", "")
    if report:
        print(report)
    else:
        print(f"[완료] {company_name} 이슈 리포트 생성")

    return 0