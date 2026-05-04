from __future__ import annotations

from .config import DEFAULT_COMPANIES, NEWS_KEYWORD
from .data_loader import load_workbook
from .sources import fetch_stock, fetch_oecd, fetch_dart_subsidy, fetch_market_news
from .preprocess import build_company_row
from .exporter import save_csv


def run_collection(companies: list[str] | None = None):
    target_companies = companies or DEFAULT_COMPANIES

    workbook = load_workbook()
    oecd_data = fetch_oecd(workbook)
    news_data = fetch_market_news(NEWS_KEYWORD)

    rows = []

    for company in target_companies:
        print(f"[{company}] 데이터 수집 중...")

        stock_data = fetch_stock(company)
        dart_data = fetch_dart_subsidy(company)

        row = build_company_row(
            company=company,
            stock_data=stock_data,
            oecd_data=oecd_data,
            dart_data=dart_data,
            news_data=news_data,
            workbook=workbook,
        )

        rows.append(row)

    output_path = save_csv(rows)
    print(f"CSV 저장 완료: {output_path}")

    return output_path


if __name__ == "__main__":
    run_collection()