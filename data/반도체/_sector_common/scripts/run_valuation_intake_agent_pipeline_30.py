# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def _run(cmd: list[str]) -> None:
    print("[pipeline] " + " ".join(cmd))
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Valuation Intake then Valuation Agent for 30 companies")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--only", default="")
    parser.add_argument("--max-workers", type=int, default=3)
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args(argv)

    py = sys.executable
    intake = [py, "data/반도체/_sector_common/scripts/run_valuation_intake_30.py", "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.only:
        intake += ["--only", args.only]
    if args.skip_network:
        intake.append("--skip-network")
    _run(intake)

    agent = [py, "data/반도체/_sector_common/scripts/run_valuation_agent_30.py", "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.only:
        agent += ["--only", args.only]
    _run(agent)

    check = [py, "data/반도체/_sector_common/scripts/check_valuation_agent_30.py", "--field", args.field, "--require-input-manifest", "--require-valuation-intake"]
    if args.only:
        check += ["--only", args.only]
    _run(check)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
