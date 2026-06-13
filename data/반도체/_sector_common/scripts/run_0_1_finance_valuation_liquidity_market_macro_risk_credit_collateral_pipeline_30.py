# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Sequence


def _bootstrap() -> Path:
    here = Path(__file__).resolve()
    for parent in [here, *here.parents]:
        if (parent / "src" / "common").exists():
            src = parent / "src"
            os.environ.setdefault("PYTHONPATH", str(src))
            return parent
    return Path.cwd()

PROJECT_ROOT = _bootstrap()


def _run(cmd: list[str]) -> None:
    print("\n$ " + " ".join(cmd))
    subprocess.run(cmd, cwd=PROJECT_ROOT, check=True)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run 0/1 + Finance + Valuation + Liquidity + Market + Macro + Risk + Credit/Collateral pipeline.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--max-workers", type=int, default=3)
    p.add_argument("--credit-collateral-only", action="store_true")
    args = p.parse_args(argv)
    py = sys.executable
    script_dir = PROJECT_ROOT / "data" / "반도체" / "_sector_common" / "scripts"
    if not args.credit_collateral_only:
        candidates = [
            "run_0_1_finance_valuation_liquidity_market_macro_risk_pipeline_30.py",
            "run_0_1_finance_valuation_liquidity_market_macro_pipeline_30.py",
            "run_0_1_finance_valuation_liquidity_market_pipeline_30.py",
            "run_0_1_finance_valuation_liquidity_pipeline_30.py",
        ]
        for name in candidates:
            path = script_dir / name
            if path.exists():
                cmd = [py, str(path), "--field", args.field, "--max-workers", str(args.max_workers)]
                if args.skip_network:
                    cmd.append("--skip-network")
                _run(cmd)
                break
        else:
            print("[pipeline] upstream pipeline script 없음 → credit/collateral만 실행")
    cmd = [py, str(script_dir / "run_credit_collateral_intake_30.py"), "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.skip_network:
        cmd.append("--skip-network")
    _run(cmd)
    _run([py, str(script_dir / "check_credit_collateral_intake_30.py"), "--field", args.field])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
