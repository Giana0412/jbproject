from __future__ import annotations

import argparse
from pathlib import Path

from .graph import build_chair_graph


def _save_report(company_dir: str, report: str) -> Path:
    output_dir = Path("workspace") / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(
        ch for ch in company_dir if ch not in '\\/:*?"<>|'
    ).strip() or "chair"

    output_path = output_dir / f"{safe_name}_chair_report.md"
    output_path.write_text(report, encoding="utf-8")
    return output_path


def run_chair(company_dir: str, company: str) -> int:
    """Chair 그래프를 실행합니다."""
    print(f"{'='*60}")
    print(f" Chair Agent 실행: {company} ({company_dir})")
    print(f"{'='*60}")

    graph = build_chair_graph()

    initial_state = {
        "company_dir": company_dir,
        "company": company,
        "opinions": [],
    }

    result = graph.invoke(initial_state)

    report = result.get("chair_report", "")
    if not report:
        print("[오류] 최종 보고서가 생성되지 않았습니다.")
        return 1

    output_path = _save_report(company_dir, report)
    print(f"\n{'='*60}")
    print(f" 최종 보고서 저장 완료: {output_path}")
    print(f"{'='*60}")
    print(f"\n{report}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chair Agent - 종합 투자 보고서 생성")
    parser.add_argument(
        "--company-dir",
        type=str,
        required=True,
        help="회사 폴더명 (예: hanmi, nepes, duksan)",
    )
    parser.add_argument(
        "--company",
        type=str,
        required=True,
        help="회사명 (예: 한미반도체)",
    )
    args = parser.parse_args(argv)
    return run_chair(args.company_dir, args.company)
