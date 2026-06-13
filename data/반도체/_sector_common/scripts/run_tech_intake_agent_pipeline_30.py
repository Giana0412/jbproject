# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def run(cmd: list[str]) -> None:
    print("\n$ " + " ".join(cmd))
    p = subprocess.run(cmd, cwd=str(ROOT))
    if p.returncode != 0:
        raise SystemExit(p.returncode)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Tech Intake then Tech Agent for 30-company universe")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--only", default="")
    ap.add_argument("--max-workers", type=int, default=1)
    ap.add_argument("--skip-network", action="store_true")
    args = ap.parse_args()
    py = sys.executable
    intake = [py, "data/반도체/_sector_common/scripts/run_tech_intake_30.py", "--field", args.field, "--max-workers", str(args.max_workers), "--skip-network"]
    agent = [py, "data/반도체/_sector_common/scripts/run_tech_agent_30.py", "--field", args.field, "--max-workers", str(args.max_workers)]
    check = [py, "data/반도체/_sector_common/scripts/check_tech_agent_30.py", "--field", args.field, "--require-input-manifest", "--require-tech-intake"]
    if args.only:
        intake.extend(["--only", args.only]); agent.extend(["--only", args.only]); check.extend(["--only", args.only])
    run(intake); run(agent); run(check)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
