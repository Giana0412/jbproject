from __future__ import annotations

import argparse
import os
from pathlib import Path

from common.output_paths import agent_output_path

from .graph import build_chair_graph


def _chair_env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}



def _save_report(company_dir: str, report: str) -> Path:
    safe_name = "".join(
        ch for ch in company_dir if ch not in '\\/:*?"<>|'
    ).strip() or "chair"

    output_path = agent_output_path(safe_name, "chair", f"{safe_name}_chair_report.md")
    output_path.write_text(report, encoding="utf-8")
    return output_path


def run_chair(company_dir: str, company: str, *, run_intake: bool | None = None) -> int:
    # Chair cycle default: Data Intake -> Agents -> Auditor -> Report
    if run_intake is None:
        run_intake = _chair_env_bool("CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS", True)
    if _chair_env_bool("CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS", False):
        run_intake = False

    """Chair 그래프를 실행합니다."""
    print(f"{'='*60}")
    print(f" Chair Agent 실행: {company} ({company_dir})")
    print(f" Data Intake 선행 실행: {'ON' if run_intake else 'OFF'}")
    print(f"{'='*60}")

    graph = build_chair_graph()

    initial_state = {
        "company_dir": company_dir,
        "company": company,
        "run_data_intake": run_intake,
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
    parser.add_argument(
        "--run-intake",
        action="store_true",
        help="Chair 전에 Data Intake를 먼저 실행합니다. 시간이 오래 걸릴 수 있습니다.",
    )
    parser.add_argument(
        "--no-intake",
        action="store_true",
        help="이번 Chair 실행에서만 Data Intake 선행 실행을 끕니다.",
    )
    args = parser.parse_args(argv)
    run_intake = False if getattr(args, "no_intake", False) else (True if args.run_intake else None)
    return run_chair(args.company_dir, args.company, run_intake=run_intake)
