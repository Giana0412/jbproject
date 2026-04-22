from __future__ import annotations
import argparse
from src.macro_agent.runners import (
    run_ecos,
    run_fred,
    run_regulation_news,
    run_rareearth_helium,
)
RUNNER_MAP = {
    "ecos": run_ecos,
    "fred": run_fred,
    "regulation_news": run_regulation_news,
    "rareearth_helium": run_rareearth_helium,
}

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run macro-agent notebook code in local Python.")
    parser.add_argument(
        "--task",
        required=True,
        choices=sorted(RUNNER_MAP.keys()),
        help="매크로 에이전트에서 실행할 세부 작업을 고르세요.",
        )
    return parser

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    RUNNER_MAP[args.task]()
    if __name__ == "__main__":
        main()