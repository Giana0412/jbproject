import argparse
import json
from .data_loader import load_finance_data, load_stock_data, check_warning_stock
from .prompts import build_prompt
from .analyzer import analyze_finance
from .config import WORKSPACE_DIR, COMPANIES_DIR

def run_finance_agent(company_dir: str, company_name: str):
    print(f"[{company_name}] 재무 분석을 시작합니다...")
    
    company_path = COMPANIES_DIR / company_dir
    
    finance_path = company_path  / f"{company_name}_재무.csv"
    stock_path = company_path  / f"{company_name}_주식.csv"
    warning_path = WORKSPACE_DIR / "투자경고종목.csv"
    
    # Check if files exist
    if not finance_path.exists():
        print(f"[오류] 재무 데이터 파일을 찾을 수 없습니다: {finance_path}")
        return 1
    if not stock_path.exists():
        print(f"[오류] 주식 데이터 파일을 찾을 수 없습니다: {stock_path}")
        return 1
    if not warning_path.exists():
        print(f"[경고] 투자경고종목 데이터 파일을 찾을 수 없습니다: {warning_path}. 경고 검사를 생략합니다.")
        warning_info = {"warning": False, "message": None, "source_date": None}
    else:
        warning_info = check_warning_stock(str(warning_path), company_name)
    
    finance_result = load_finance_data(str(finance_path))
    stock_result = load_stock_data(str(stock_path))
    
    prompt = build_prompt(
        company_name=company_name,
        finance_result=finance_result,
        stock_result=stock_result,
        warning_info=warning_info
    )
    
    response = analyze_finance(prompt)
    
    print("\n[분석 결과]")
    print(json.dumps(response.model_dump(), ensure_ascii=False, indent=2))
    return 0

def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Finance Agent")
    parser.add_argument(
        "--company-dir",
        type=str,
        required=True,
        help="회사 폴더명 (예: duksan, hanmi, hansol)"
    )
    parser.add_argument(
        "--company",
        type=str,
        required=True,
        help="분석할 기업명 (예: 덕산데코피아)"
    )
    
    args = parser.parse_args(argv)
    
    return run_finance_agent(args.company_dir, args.company)
