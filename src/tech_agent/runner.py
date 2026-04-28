from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import COMPANIES_DIR, OUTPUT_DIR
from .extractor import collect_docs, extract_categories
from .scorer import score_report
from .utils import load_yaml, safe_filename


def build_parser():
    parser = argparse.ArgumentParser(description="기업 기술 경쟁력 분석 에이전트")
    parser.add_argument(
        "--company",
        required=True,
        help="company.yaml 경로. 예: workspace/companies/nepes/company.yaml",
    )
    parser.add_argument(
        "--template",
        default="",
        help="엑셀 템플릿 경로(optional)",
    )
    return parser


def run_tech_agent(company_dir: str, company_name: str | None = None) -> dict:
    """tech_agent 분석을 실행하고 표준 JSON 의견서를 반환합니다.

    차트/Excel/Markdown 파일은 생성하지 않습니다.
    """
    company_yaml = COMPANIES_DIR / company_dir / "company.yaml"
    if not company_yaml.exists():
        raise FileNotFoundError(f"company.yaml 파일이 없습니다: {company_yaml}")

    company_data = load_yaml(company_yaml)
    name = company_name or company_data.get("corp_name", "") or company_dir

    print(f"[tech] 회사 정보 로드: {name}")

    docs = collect_docs(company_data)
    print(f"[tech] 수집 문서 수: {len(docs)}")

    categories = extract_categories(company_data, docs)
    print(f"[tech] 추출 완료: {len(categories)}개 카테고리")

    score_result = score_report(company_data, categories)
    print(f"[tech] 총점: {score_result.get('total_score', 0)}/{score_result.get('max_score', 35)}")

    total = score_result.get("total_score", 0)
    max_score = score_result.get("max_score", 35)
    strengths = score_result.get("strengths", [])
    weaknesses = score_result.get("weaknesses", [])
    judgment = score_result.get("judgment", "")

    return {
        "agent": "tech",
        "company": name,
        "opinion": "보유",
        "summary": f"기술 경쟁력 총점: {total}/{max_score}. {judgment}",
        "key_points": strengths if isinstance(strengths, list) else [str(strengths)],
        "risks": weaknesses if isinstance(weaknesses, list) else [str(weaknesses)],
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    company_path = Path(args.company)
    if not company_path.exists():
        raise FileNotFoundError(f"company 파일이 없습니다: {company_path}")

    company = load_yaml(company_path)
    company_name = company.get("corp_name", "") or company_path.parent.name
    company_slug = safe_filename(company_path.parent.name or company_name)

    print(f"[1/4] 회사 정보 로드: {company_name}")

    print("[2/4] 문서 수집 중...")
    docs = collect_docs(company)
    print(f"      수집 문서 수: {len(docs)}")

    print("[3/4] 카테고리 추출 중...")
    categories = extract_categories(company, docs)
    print(f"      추출 완료: {len(categories)}개 카테고리")

    print("[4/4] 점수 산정 중...")
    score_result = score_report(company, categories)
    print(f"      총점: {score_result['total_score']}/{score_result['max_score']}")

    # [주석] Markdown/차트/Excel 파일 생성 로직 - Chair 통합에서는 JSON 반환
    # from .excel_writer import write_excel_report
    # from .graph import save_radar_chart
    # from .report_writer import write_report_markdown
    #
    # radar_path = OUTPUT_DIR / f"{company_slug}_radar.png"
    # report_path = OUTPUT_DIR / f"{company_slug}_report.md"
    # excel_path = OUTPUT_DIR / "tech_analysis_filled.xlsx"
    #
    # save_radar_chart(score_result, radar_path)
    # write_report_markdown(
    #     company=company,
    #     categories=categories,
    #     score_result=score_result,
    #     radar_image_name=radar_path.name,
    #     out_path=report_path,
    # )
    # write_excel_report(
    #     company=company,
    #     categories=categories,
    #     score_result=score_result,
    #     radar_path=radar_path,
    #     report_path=report_path,
    #     out_path=excel_path,
    #     template_path=template_path,
    # )

    total = score_result.get("total_score", 0)
    max_score = score_result.get("max_score", 35)
    strengths = score_result.get("strengths", [])
    weaknesses = score_result.get("weaknesses", [])
    judgment = score_result.get("judgment", "")

    result = {
        "agent": "tech",
        "company": company_name,
        "opinion": "보유",
        "summary": f"기술 경쟁력 총점: {total}/{max_score}. {judgment}",
        "key_points": strengths if isinstance(strengths, list) else [str(strengths)],
        "risks": weaknesses if isinstance(weaknesses, list) else [str(weaknesses)],
    }

    print("\n[분석 결과]")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0