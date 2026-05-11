from .config import DEFAULT_COMPANIES
from .data_loader import load_workbook
from .sources import fetch_stock, fetch_oecd, fetch_dart_subsidy, fetch_market_news
from .preprocess import build_company_row
from .exporter import save_csv


def run_collection(companies=None):
    companies = companies or DEFAULT_COMPANIES

    print("🚀 데이터 수집 시작")

    workbook = load_workbook()

    rows = []
    oecd_data = fetch_oecd(workbook)
    news_data = fetch_market_news("반도체 업황")

    for company in companies:
        print(f"[{company}] 수집 중...")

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

    output_path = save_csv(rows, "market_dataset.csv")

    print(f"✅ CSV 저장 완료: {output_path}")

    return output_path


if __name__ == "__main__":
    run_collection()


# ---------------------------------------------------------------------
# AlphaProve unified data_intake wrapper
# ---------------------------------------------------------------------
def run_market_intake(company_dir: str, company: str | None = None, **_: object):
    import json
    from datetime import datetime
    from common.data_paths import company_agent_dir, rel_project_path

    company_name = company or company_dir
    out_dir = company_agent_dir(company_dir, "market", create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)

    status = "OK"
    error = None
    try:
        # Existing market intake expects display company names.
        result = run_collection([company_name])
    except Exception as exc:
        result = None
        status = "PARTIAL"
        error = str(exc)

    manifest = {
        "agent": "market",
        "status": status,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "company_dir": company_dir,
        "company": company_name,
        "result_type": type(result).__name__,
        "error": error,
        "principle": "market_intake 기존 수집 함수를 unified data_intake에서 호출",
    }
    path = out_dir / "market_intake_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Market Intake] manifest 저장: {path}")
    return manifest


def run_intake(company_dir: str, company: str | None = None, **kwargs: object):
    return run_market_intake(company_dir=company_dir, company=company, **kwargs)


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="Market Intake")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    args = parser.parse_args(argv)
    run_market_intake(args.company_dir, args.company)
    return 0
