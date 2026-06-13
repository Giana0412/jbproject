# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def run(cmd: list[str]) -> None:
    print("\n$ " + " ".join(cmd))
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--max-workers", type=int, default=3)
    ap.add_argument("--skip-network", action="store_true")
    args = ap.parse_args()

    py = sys.executable
    risk_intake = ROOT / "data/반도체/_sector_common/scripts/run_risk_intake_30.py"
    if risk_intake.exists():
        cmd = [py, str(risk_intake), "--field", args.field, "--max-workers", str(args.max_workers)]
        if args.skip_network:
            cmd.append("--skip-network")
        run(cmd)
    else:
        print("[Risk Pipeline] run_risk_intake_30.py 없음 → intake 단계 건너뜀")
    run([py, str(ROOT / "data/반도체/_sector_common/scripts/run_risk_agent_30.py"), "--field", args.field, "--max-workers", str(args.max_workers)])
    run([py, str(ROOT / "data/반도체/_sector_common/scripts/check_risk_agent_30.py"), "--field", args.field, "--require-input-manifest"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
