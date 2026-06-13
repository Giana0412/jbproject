# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT_DIR = Path(__file__).resolve().parent


def run(cmd: list[str]) -> None:
    print("[pipeline]", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--max-workers", type=int, default=3)
    ap.add_argument("--skip-network", action="store_true")
    args = ap.parse_args()
    py = sys.executable
    intake = SCRIPT_DIR / "run_liquidity_intake_30.py"
    agent = SCRIPT_DIR / "run_liquidity_agent_30.py"
    check = SCRIPT_DIR / "check_liquidity_agent_30.py"
    intake_cmd = [py, str(intake), "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.skip_network:
        intake_cmd.append("--skip-network")
    run(intake_cmd)
    run([py, str(agent), "--field", args.field, "--max-workers", str(args.max_workers)])
    run([py, str(check), "--field", args.field, "--require-input-manifest", "--require-liquidity-intake"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
