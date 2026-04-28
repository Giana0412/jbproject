from __future__ import annotations

import argparse
import io
import json
import sys

from .runners.ecos_runner import run as run_ecos
from .runners.fred_runner import run as run_fred
from .runners.regulation_news_runner import run as run_regulation_news
from .runners.rareearth_helium_runner import run as run_rareearth_helium


RUNNER_MAP = {
    "ecos": run_ecos,
    "fred": run_fred,
    "regulation_news": run_regulation_news,
    "rareearth_helium": run_rareearth_helium,
}


def run_all_macro_tasks(company: str) -> dict:
    """4개 매크로 task를 모두 실행하고 표준 JSON 의견서를 반환합니다."""
    outputs: dict[str, str] = {}
    errors: list[str] = []

    for task_name, runner_fn in RUNNER_MAP.items():
        old_stdout = sys.stdout
        sys.stdout = buf = io.StringIO()
        try:
            runner_fn()
            outputs[task_name] = buf.getvalue().strip()
        except Exception as task_err:
            outputs[task_name] = f"실행 오류: {task_err}"
            errors.append(f"[{task_name}] {task_err}")
        finally:
            sys.stdout = old_stdout

    summary_parts = []
    for name, output in outputs.items():
        preview = output[:200].replace("\n", " ") if output else "(출력 없음)"
        summary_parts.append(f"[{name}] {preview}")

    return {
        "agent": "macro",
        "company": company,
        "opinion": "해당없음",
        "summary": "\n".join(summary_parts)[:1000],
        "key_points": [f"{k}: 완료" for k in outputs if "오류" not in outputs[k]],
        "risks": errors,
    }


def build_parser():
    parser = argparse.ArgumentParser(description="매크로 에이전트 실행기")
    parser.add_argument(
        "--task",
        required=True,
        choices=sorted(RUNNER_MAP.keys()),
        help="실행할 매크로 작업 이름",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    RUNNER_MAP[args.task]()