from __future__ import annotations

from pprint import pprint

from .collector import fetch_news_for_company, fetch_rss_articles
from .config import SETTINGS
from .excel_loader import load_excel
from .preprocessor import (
    build_company_context,
    build_news_context,
    filter_company_keywords,
    filter_company_rss,
)
from .schema import PipelineOutput, RawStats


def collect_and_preprocess(company_name: str | None = None) -> PipelineOutput:
    company = company_name or SETTINGS.default_company

    df_keywords, df_news = load_excel()

    related_rows = filter_company_keywords(df_keywords, company)

    news_items = fetch_news_for_company(company)

    rss_articles = fetch_rss_articles()
    rss_items = filter_company_rss(company, rss_articles)

    company_context = build_company_context(related_rows)
    news_context = build_news_context(news_items, rss_items)

    return PipelineOutput(
        company_name=company,
        related_rows=related_rows,
        news_items=news_items,
        rss_items=rss_items,
        company_context=company_context,
        news_context=news_context,
        raw=RawStats(
            keyword_rows=len(related_rows),
            news_count=len(news_items),
            rss_count=len(rss_items),
            df_news_rows=0 if df_news is None else len(df_news),
        ),
    )


if __name__ == "__main__":
    result = collect_and_preprocess()
    pprint(result.model_dump())