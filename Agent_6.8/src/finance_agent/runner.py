from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml

from common.grounded_output import finalize_agent_output

from .analyzer import analyze_finance
from .config import COMPANIES_DIR, WORKSPACE_DIR
from .data_loader import check_warning_stock, load_finance_data, load_stock_data
from .prompts import build_prompt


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


def _as_dict(value: Any) -> dict:
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if isinstance(value, dict):
        return value
    return {}


def _build_finance_evidence(
    data: dict,
    finance_path: Path,
    stock_path: Path,
    warning_info: dict,
) -> list[dict]:
    evidence_rows: list[dict] = []

    raw_evidence = data.get("evidence") or data.get("evidences") or []

    if isinstance(raw_evidence, list):
        for i, item in enumerate(raw_evidence, start=1):
            if not isinstance(item, dict):
                continue

            category = item.get("category") or item.get("source_type") or "financial"
            metric = item.get("metric")
            value = item.get("value")
            rationale = item.get("rationale") or item.get("snippet") or ""

            is_price = str(category).lower() == "price" or str(metric).lower() in {
                "기간mdd_%",
                "mdd",
                "current_price",
                "return",
                "volatility",
            }

            source = stock_path.name if is_price else finance_path.name
            source_type = "price" if is_price else "financial"

            evidence_rows.append(
                {
                    "evidence_id": item.get("evidence_id") or f"finance.ev.{i:03d}",
                    "source_type": source_type,
                    "source": source,
                    "metric": metric,
                    "value": value,
                    "unit": item.get("unit"),
                    "period": item.get("period"),
                    "snippet": rationale or f"{metric} 값은 {value}입니다.",
                }
            )

    if warning_info:
        evidence_rows.append(
            {
                "evidence_id": f"finance.ev.{len(evidence_rows) + 1:03d}",
                "source_type": "warning_stock",
                "source": "투자경고종목.csv",
                "metric": "warning_stock",
                "value": warning_info.get("warning"),
                "unit": None,
                "period": warning_info.get("source_date"),
                "snippet": warning_info.get("message") or "투자경고종목 파일 기준 경고 여부를 확인했습니다.",
            }
        )

    return evidence_rows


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

    response = analyze_finance(prompt)
    data = _as_dict(response)

    data["agent"] = "finance"
    data["company_name"] = display_name
    data["company"] = display_name
    data["evidence"] = _build_finance_evidence(
        data=data,
        finance_path=finance_path,
        stock_path=stock_path,
        warning_info=warning_info,
    )
    data["raw_payload"] = {
        "finance_file": finance_path.name,
        "stock_file": stock_path.name,
        "warning_file": warning_path.name,
    }

    packet = finalize_agent_output(
        data,
        agent_name="finance",
        company_name=display_name,
    )

    return packet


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