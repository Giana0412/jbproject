from __future__ import annotations

from .formatter import build_issue_markdown, build_issue_prompt
from .llm import call_issue_llm


def _build_company_context(related_rows: list[dict]) -> str:
    if not related_rows:
        return "관련 내부 키워드 정보가 없습니다."

    lines = []
    for row in related_rows[:15]:
        keyword = row.get("키워드") or row.get("keyword") or ""
        category = row.get("카테고리") or row.get("category") or ""
        desc = row.get("설명") or row.get("description") or ""
        line = f"- 키워드: {keyword}"
        if category:
            line += f" / 카테고리: {category}"
        if desc:
            line += f" / 설명: {desc}"
        lines.append(line)

    return "\n".join(lines)


def _build_news_context(news_items: list[dict], rss_items: list[dict]) -> str:
    merged = []

    for item in news_items[:10]:
        title = item.get("title", "")
        summary = item.get("summary", "")
        merged.append(f"- 뉴스: {title} | {summary}")

    for item in rss_items[:10]:
        title = item.get("title", "")
        summary = item.get("summary", "")
        merged.append(f"- RSS: {title} | {summary}")

    if not merged:
        return "최근 수집된 뉴스/RSS 정보가 없습니다."

    return "\n".join(merged)


def run_collect_node(state: dict) -> dict:
    related_rows = state.get("related_rows", [])
    news_items = state.get("news_items", [])
    rss_items = state.get("rss_items", [])

    state["company_context"] = _build_company_context(related_rows)
    state["news_context"] = _build_news_context(news_items, rss_items)
    return state


def run_generate_node(state: dict) -> dict:
    company_name = state.get("company_name", "알 수 없는 기업")
    company_context = state.get("company_context", "")
    news_context = state.get("news_context", "")
    related_rows = state.get("related_rows", [])

    prompt = build_issue_prompt(
        company_name=company_name,
        company_context=company_context,
        news_context=news_context,
    )
    analysis_text = call_issue_llm(prompt)
    markdown_report = build_issue_markdown(
        company_name=company_name,
        analysis_text=analysis_text,
        related_rows=related_rows,
    )

    state["analysis_text"] = analysis_text
    state["markdown_report"] = markdown_report
    return state