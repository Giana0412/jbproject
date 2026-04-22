from __future__ import annotations

import argparse
import sys
from pathlib import Path

# root/src import 가능하게
ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tech_agent.config import OUTPUT_DIR
from tech_agent.excel_writer import write_excel_report
from tech_agent.extractor import collect_docs, extract_categories
from tech_agent.graph import save_radar_chart
from tech_agent.report_writer import write_report_markdown
from tech_agent.scorer import score_report
from tech_agent.utils import load_yaml, safe_filename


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


def main():
    parser = build_parser()
    args = parser.parse_args()

    company_path = Path(args.company)
    if not company_path.exists():
        raise FileNotFoundError(f"company 파일이 없습니다: {company_path}")

    company = load_yaml(company_path)
    company_name = company.get("corp_name", "") or company_path.parent.name
    company_slug = safe_filename(company_path.parent.name or company_name)

    print(f"[1/6] 회사 정보 로드: {company_name}")

    print("[2/6] 문서 수집 중...")
    docs = collect_docs(company)
    print(f"      수집 문서 수: {len(docs)}")

    print("[3/6] 카테고리 추출 중...")
    categories = extract_categories(company, docs)
    print(f"      추출 완료: {len(categories)}개 카테고리")

    print("[4/6] 점수 산정 중...")
    score_result = score_report(company, categories)
    print(f"      총점: {score_result['total_score']}/{score_result['max_score']}")

    print("[5/6] 그래프/리포트 생성 중...")
    radar_path = OUTPUT_DIR / f"{company_slug}_radar.png"
    report_path = OUTPUT_DIR / f"{company_slug}_report.md"
    excel_path = OUTPUT_DIR / "tech_analysis_filled.xlsx"

    save_radar_chart(score_result, radar_path)
    write_report_markdown(
        company=company,
        categories=categories,
        score_result=score_result,
        radar_image_name=radar_path.name,
        out_path=report_path,
    )

    print("[6/6] 엑셀 반영 중...")
    template_path = Path(args.template) if args.template else None
    write_excel_report(
        company=company,
        categories=categories,
        score_result=score_result,
        radar_path=radar_path,
        report_path=report_path,
        out_path=excel_path,
        template_path=template_path,
    )

    print("\n완료")
    print(f"- Radar : {radar_path}")
    print(f"- Report: {report_path}")
    print(f"- Excel : {excel_path}")


if __name__ == "__main__":
    main()