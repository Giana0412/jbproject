from __future__ import annotations
from .analyzer import build_llm
from .config import DEFAULT_COMPANIES
from .data_loader import load_workbook
from .formatter import to_markdown
from .graph import build_market_graph


def run_market_reports(companies: list[str] | None = None) -> dict[str, str]:
    target_companies = companies or DEFAULT_COMPANIES
    workbook = load_workbook()
    llm = build_llm()
    market_graph = build_market_graph(llm=llm, workbook=workbook)

    reports: dict[str, str] = {}
    for company in target_companies:
        result = market_graph.invoke({
            "company":     company,
            "stock_data":  {},
            "oecd_data":   {},
            "dart_data":   {},
            "news_data":   [],
            "static_data": {},
            "analysis":    {},
        })
        reports[company] = to_markdown(result["analysis"])
    return reports
