from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from .analyzer import analyze_finance
from .config import COMPANIES_DIR, WORKSPACE_DIR
from .data_loader import check_warning_stock, load_finance_data, load_stock_data, get_stock_data_range
from .prompts import build_prompt, build_extended_prompt


def load_company_profile(company_dir: str) -> dict:
    company_yaml = COMPANIES_DIR / company_dir / "company.yaml"
    if not company_yaml.exists():
        raise FileNotFoundError(f"company.yaml 파일이 없습니다: {company_yaml}")

    with open(company_yaml, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return data


def resolve_company_files(company_dir: str, profile: dict) -> tuple[Path, Path, str]:
    company_path = COMPANIES_DIR / company_dir

    company_name = profile.get("corp_name") or company_dir
    finance_file = profile.get("finance_file") or f"{company_name}_재무.csv"
    stock_file = profile.get("stock_file") or f"{company_name}_주가.csv"

    finance_path = company_path / finance_file
    stock_path = company_path / stock_file

    return finance_path, stock_path, company_name


def run_finance_agent(company_dir: str, company_name: str | None = None) -> dict:
    """재무 분석을 실행하고 표준 JSON 의견서를 반환합니다."""
    profile = load_company_profile(company_dir)
    finance_path, stock_path, yaml_company_name = resolve_company_files(company_dir, profile)

    display_name = company_name or yaml_company_name

    print(f"[{company_dir}] 재무 분석을 시작합니다...")

    warning_path = WORKSPACE_DIR / "투자경고종목.csv"

    if not finance_path.exists():
        raise FileNotFoundError(f"재무 데이터 파일을 찾을 수 없습니다: {finance_path}")

    if not stock_path.exists():
        raise FileNotFoundError(f"주식 데이터 파일을 찾을 수 없습니다: {stock_path}")

    if not warning_path.exists():
        print(f"[경고] 투자경고종목 데이터 파일을 찾을 수 없습니다: {warning_path}. 경고 검사를 생략합니다.")
        warning_info = {"warning": False, "message": None, "source_date": None}
    else:
        warning_info = check_warning_stock(str(warning_path), display_name)

    finance_result = load_finance_data(str(finance_path))
    stock_result = load_stock_data(str(stock_path))

    prompt = build_prompt(
        company_name=display_name,
        finance_result=finance_result,
        stock_result=stock_result,
        warning_info=warning_info,
    )

    # 추가 데이터 요청 시 콜백: 요청된 기간의 원 데이터를 가져와 확장 프롬프트 생성
    def get_extended_data(start_date: str, end_date: str) -> str:
        extended_data = get_stock_data_range(str(stock_path), start_date, end_date)
        return build_extended_prompt(prompt, extended_data, start_date, end_date)

    response = analyze_finance(prompt, get_extended_data=get_extended_data)
    data = response.model_dump()

    return data


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Finance Agent")
    parser.add_argument(
        "--company-dir",
        type=str,
        required=True,
        help="회사 폴더명 (예: nepes, hanmi, duksan, hansol, ltc)",
    )
    parser.add_argument(
        "--company",
        type=str,
        required=False,
        help="표시용 회사명. 비우면 company.yaml의 corp_name 사용",
    )

    args = parser.parse_args(argv)
    result = run_finance_agent(args.company_dir, args.company)

    print("\n[분석 결과]")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0