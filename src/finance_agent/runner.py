from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from .data_loader import load_finance_data, load_stock_data, check_warning_stock
from .prompts import build_prompt
from .analyzer import analyze_finance
from .config import WORKSPACE_DIR, COMPANIES_DIR


def load_company_config(company_dir: str) -> dict:
    company_yaml_path = COMPANIES_DIR / company_dir / "company.yaml"
    if not company_yaml_path.exists():
        raise FileNotFoundError(f"company.yaml 파일이 없습니다: {company_yaml_path}")

    with open(company_yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def pick_existing_file(base_dir: Path, candidates: list[str]) -> Path:
    for name in candidates:
        if not name:
            continue
        path = base_dir / name
        if path.exists():
            return path

    # 다 없으면 첫 번째 후보를 기준으로 에러 메시지 출력용 반환
    first = next((x for x in candidates if x), None)
    return base_dir / (first or "")


def run_finance_agent(company_dir: str, company_name: str | None = None):
    config = load_company_config(company_dir)
    company_path = COMPANIES_DIR / company_dir

    display_name = (
        company_name
        or config.get("corp_name")
        or config.get("name_ko")
        or company_dir
    )

    finance_candidates = [
        config.get("finance_file"),
        f"{display_name}_재무.csv",
    ]
    stock_candidates = [
        config.get("stock_file"),
        f"{display_name}_주가.csv",
        f"{display_name}_주식.csv",
    ]

    finance_path = pick_existing_file(company_path, finance_candidates)
    stock_path = pick_existing_file(company_path, stock_candidates)

    warning_candidates = [
        WORKSPACE_DIR / "투자경고종목.csv",
        WORKSPACE_DIR / "data" / "투자경고종목.csv",
    ]
    warning_path = next((p for p in warning_candidates if p.exists()), warning_candidates[0])

    print(f"[{display_name}] 재무 분석을 시작합니다...")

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
        warning_info = check_warning_stock(str(warning_path), display_name)

    finance_result = load_finance_data(str(finance_path))
    stock_result = load_stock_data(str(stock_path))

    prompt = build_prompt(
        company_name=display_name,
        finance_result=finance_result,
        stock_result=stock_result,
        warning_info=warning_info,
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
        help="회사 폴더명 (예: duksan, hanmi, hansol, ltc, nepes)",
    )
    parser.add_argument(
        "--company",
        type=str,
        required=False,
        default=None,
        help="표시용 회사명. 생략하면 company.yaml의 corp_name 사용",
    )

    args = parser.parse_args(argv)
    return run_finance_agent(args.company_dir, args.company)