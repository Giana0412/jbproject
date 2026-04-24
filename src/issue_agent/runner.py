from __future__ import annotations

from pathlib import Path

from .config import SETTINGS
from .excel_loader import load_issue_data
from .graph import build_issue_graph
from .tools import fetch_news_for_company, filter_rss_for_company, fetch_rss_articles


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
    rss_articles = fetch_rss_articles()
    rss_items = filter_rss_for_company(company_name, rss_articles)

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


def _save_report(company_name: str, report: str) -> Path:
    output_dir = Path("workspace") / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_company_name = "".join(
        ch for ch in company_name if ch not in '\\/:*?"<>|'
    ).strip() or "issue_report"

    output_path = output_dir / f"{safe_company_name}_issue_report.md"
    output_path.write_text(report, encoding="utf-8")
    return output_path


def run_issue_agent() -> int:
    company_name = SETTINGS.default_company
    result = run_company(company_name)
    report = result.get("markdown_report", "")

    if report:
        output_path = _save_report(company_name, report)
        print(report)
        print(f"\n[저장 완료] {output_path}")
    else:
        print(f"[완료] {company_name} 이슈 리포트 생성")
        print("[경고] markdown_report가 비어 있어 파일 저장은 생략했습니다.")

    return 0