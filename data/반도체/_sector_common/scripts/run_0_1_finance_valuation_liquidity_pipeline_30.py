# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

# Allow execution without manually setting PYTHONPATH=src.
PROJECT_ROOT = Path(__file__).resolve()
for parent in PROJECT_ROOT.parents:
    if (parent / "src" / "common" / "data_paths.py").exists():
        sys.path.insert(0, str(parent / "src"))
        sys.path.insert(0, str(parent))
        break

import subprocess


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run existing 0/1/Finance/Valuation steps optionally, then Liquidity Intake 30.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--max-workers", type=int, default=3)
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--liquidity-only", action="store_true")
    p.add_argument("--start-date", default="20210101")
    p.add_argument("--end-date", default=None)
    args = p.parse_args(argv)
    here = Path(__file__).resolve().parent
    py = sys.executable
    field = args.field
    if not args.liquidity_only:
        # Run previous pipeline only if it exists in the user's checkout.
        prev = here / "run_0_1_finance_valuation_pipeline_30.py"
        if prev.exists():
            cmd = [py, str(prev), "--field", field, "--max-workers", str(args.max_workers)]
            if args.skip_network:
                cmd.append("--skip-network")
            print(f"[pipeline] 이전 단계 실행: {' '.join(cmd)}")
            subprocess.run(cmd, check=True)
        else:
            print("[pipeline] 이전 단계 스크립트 없음: liquidity만 실행")
    cmd = [py, str(here / "run_liquidity_intake_30.py"), "--field", field, "--max-workers", str(args.max_workers), "--start-date", args.start_date]
    if args.end_date:
        cmd.extend(["--end-date", args.end_date])
    if args.skip_network:
        cmd.append("--skip-network")
    print(f"[pipeline] Liquidity Intake 실행: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
    subprocess.run([py, str(here / "check_liquidity_intake_30.py"), "--field", field], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
