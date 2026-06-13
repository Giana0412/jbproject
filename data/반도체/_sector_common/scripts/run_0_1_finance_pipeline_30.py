# -*- coding: utf-8 -*-
"""Run 0. Deal Role → 1. JB Affiliate Router → 2. Finance Intake for 30 companies."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[4]
SCRIPT_DIR = Path(__file__).resolve().parent


def _run(cmd: list[str]) -> None:
    print("\n$ " + " ".join(cmd))
    subprocess.run(cmd, cwd=str(ROOT_DIR), check=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run 0→1→Finance Intake 30 pipeline")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--layout", default="canonical")
    parser.add_argument("--mode", choices=["warning", "financial", "stock", "vkospi", "all"], default="all")
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--compat-copy-to-jb-business", action="store_true")
    args = parser.parse_args(argv)

    py = sys.executable
    _run([py, str(SCRIPT_DIR / "run_deal_role_30.py"), "--field", args.field, "--layout", args.layout])
    router_cmd = [py, str(SCRIPT_DIR / "run_jb_affiliate_router_30.py"), "--field", args.field, "--layout", args.layout]
    if args.compat_copy_to_jb_business:
        router_cmd.append("--compat-copy-to-jb-business")
    _run(router_cmd)
    finance_cmd = [py, str(SCRIPT_DIR / "run_finance_intake_30.py"), "--field", args.field, "--mode", args.mode]
    if args.skip_network:
        finance_cmd.append("--skip-network")
    _run(finance_cmd)
    _run([py, str(SCRIPT_DIR / "check_finance_intake_30.py"), "--field", args.field])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
