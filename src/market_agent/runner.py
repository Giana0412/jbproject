from __future__ import annotations

import json

from .analyzer import build_llm
from .config import DEFAULT_COMPANIES
from .data_loader import load_workbook
from .graph import build_market_graph


def run_market_report(company: str) -> dict:
    """단일 회사 마켓 분석을 실행하고 표준 JSON 의견서를 반환합니다."""
    workbook = load_workbook()
    llm = build_llm()
    market_graph = build_market_graph(llm=llm, workbook=workbook)

    result = market_graph.invoke({
        "company": company,
        "stock_data": {},
        "oecd_data": {},
        "dart_data": {},
        "news_data": [],
        "static_data": {},
        "analysis": {},
    })
    analysis = result.get("analysis", {})

    risks = [r.get("risk", str(r)) for r in analysis.get("risks", []) if isinstance(r, dict)]
    opportunities = [
        o.get("opportunity", str(o)) for o in analysis.get("opportunities", []) if isinstance(o, dict)
    ]
    summary = analysis.get("summary", "")
    score = analysis.get("total_score")
    if score is not None:
        summary = f"마켓 점수: {score}/100. {summary}"

    return {
        "agent": "market",
        "company": company,
        "opinion": "보유",
        "summary": summary,
        "key_points": opportunities,
        "risks": risks,
    }


def run_market_reports(companies: list[str] | None = None) -> dict[str, dict]:
    """여러 회사의 마켓 분석을 실행합니다."""
    target_companies = companies or DEFAULT_COMPANIES
    reports: dict[str, dict] = {}
    for company in target_companies:
        result = run_market_report(company)
        # [주석] Markdown 변환 로직 - Chair 통합에서는 JSON 반환
        # reports[company] = to_markdown(result)
        reports[company] = result
        print(f"\n[{company}] 분석 결과:")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return reports
