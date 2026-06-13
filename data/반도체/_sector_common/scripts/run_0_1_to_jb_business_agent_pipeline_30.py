# -*- coding: utf-8 -*-
from __future__ import annotations

"""Optional latest pipeline tail runner ending at JB Business Agent.

This script intentionally only chains already-created 0/1 and intake outputs
when their scripts exist. Missing earlier scripts are skipped with warnings so
JB Business Agent can still run using its compatibility bundle.
"""

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]


def _run(script: str, args: list[str]) -> int:
    path = PROJECT_ROOT / script
    if not path.exists():
        print(f"[pipeline][SKIP] missing: {script}", flush=True)
        return 0
    cmd = [sys.executable, str(path), *args]
    print("[pipeline] " + " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(PROJECT_ROOT))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--max-workers", type=int, default=3)
    parser.add_argument("--refresh-intake", action="store_true")
    parser.add_argument("--jb-business-only", action="store_true")
    args = parser.parse_args()
    base_args = ["--field", args.field]
    if not args.jb_business_only:
        for script in [
            "data/반도체/_sector_common/scripts/run_deal_role_30.py",
            "data/반도체/_sector_common/scripts/run_jb_affiliate_router_30.py",
        ]:
            code = _run(script, base_args)
            if code != 0: return code
    jb_args = ["--field", args.field, "--max-workers", str(args.max_workers)]
    if args.refresh_intake:
        jb_args.append("--refresh-intake")
    return _run("data/반도체/_sector_common/scripts/run_jb_business_agent_30.py", jb_args)

if __name__ == "__main__":
    raise SystemExit(main())
