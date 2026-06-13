# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def _run(cmd: list[str]) -> None:
    print("\n$ " + " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run Market Intake then Market Agent for canonical 30 companies")
    p.add_argument("--field", default="반도체")
    p.add_argument("--max-workers", type=int, default=3)
    p.add_argument("--skip-network", action="store_true")
    args = p.parse_args(argv)
    py = sys.executable
    intake = [py, "data/반도체/_sector_common/scripts/run_market_intake_30.py", "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.skip_network:
        intake.append("--skip-network")
    _run(intake)
    _run([py, "data/반도체/_sector_common/scripts/run_market_agent_30.py", "--field", args.field, "--max-workers", str(args.max_workers)])
    _run([py, "data/반도체/_sector_common/scripts/check_market_agent_30.py", "--field", args.field, "--require-input-manifest", "--require-market-intake"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
