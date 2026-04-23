from __future__ import annotations

import argparse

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