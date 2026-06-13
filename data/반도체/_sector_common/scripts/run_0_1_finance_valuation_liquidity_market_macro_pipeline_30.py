# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve()
PROJECT = next((p for p in ROOT.parents if (p / "src").exists()), Path.cwd())

def run(cmd: list[str]) -> None:
    print("\n" + "="*80)
    print("[pipeline] " + " ".join(cmd))
    print("="*80)
    subprocess.run(cmd, cwd=str(PROJECT), check=True)

def main() -> int:
    p=argparse.ArgumentParser(description="Run macro legacy restore/check after existing 0-1/finance/valuation/liquidity/market stages.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--max-workers", default="3")
    p.add_argument("--refresh-global", action="store_true")
    args=p.parse_args()
    script = PROJECT / "data" / args.field / "_sector_common" / "scripts" / "run_macro_intake_30.py"
    check = PROJECT / "data" / args.field / "_sector_common" / "scripts" / "check_macro_intake_30.py"
    cmd=[sys.executable, str(script), "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.refresh_global:
        cmd.append("--refresh-global")
    run(cmd)
    run([sys.executable, str(check), "--field", args.field])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
