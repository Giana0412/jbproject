# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]

def _run(cmd):
    print("[pipeline] " + " ".join(cmd))
    subprocess.check_call(cmd, cwd=str(ROOT))

def main(argv=None):
    p=argparse.ArgumentParser(description="Run Finance Intake then Finance Agent")
    p.add_argument("--field", default="반도체")
    p.add_argument("--max-workers", type=int, default=3)
    p.add_argument("--skip-intake", action="store_true")
    args=p.parse_args(argv)
    py=sys.executable
    if not args.skip_intake:
        _run([py, "data/반도체/_sector_common/scripts/run_finance_intake_30.py", "--field", args.field, "--max-workers", str(args.max_workers)])
    _run([py, "data/반도체/_sector_common/scripts/run_finance_agent_30.py", "--field", args.field, "--max-workers", str(args.max_workers)])
    _run([py, "data/반도체/_sector_common/scripts/check_finance_agent_30.py", "--field", args.field, "--require-input-manifest"])
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
