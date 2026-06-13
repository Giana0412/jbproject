# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def run(cmd: list[str]) -> None:
    print("\n$ " + " ".join(cmd))
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Credit & Collateral Intake then Agent for 30 companies.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--only", default=None)
    parser.add_argument("--max-workers", type=int, default=3)
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args()
    py = sys.executable
    intake = [py, "data/반도체/_sector_common/scripts/run_credit_collateral_intake_30.py", "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.only:
        intake += ["--only", args.only]
    if args.skip_network:
        intake += ["--skip-network"]
    run(intake)
    agent = [py, "data/반도체/_sector_common/scripts/run_credit_collateral_agent_30.py", "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.only:
        agent += ["--only", args.only]
    run(agent)
    check = [py, "data/반도체/_sector_common/scripts/check_credit_collateral_agent_30.py", "--field", args.field, "--require-input-manifest", "--require-credit-collateral-intake"]
    if args.only:
        check += ["--only", args.only]
    run(check)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
