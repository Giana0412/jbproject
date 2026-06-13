from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

def run(cmd: list[str]):
    print("\n$ " + " ".join(cmd))
    subprocess.run(cmd, cwd=str(ROOT), check=True)

def main() -> int:
    ap = argparse.ArgumentParser(description="Run 0/1 + prior intakes + Tech Intake for 30 companies")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--max-workers", type=int, default=3)
    ap.add_argument("--tech-only", action="store_true")
    ap.add_argument("--skip-network", action="store_true")
    ns = ap.parse_args()
    py = sys.executable
    script = "data/반도체/_sector_common/scripts/run_tech_intake_30.py"
    check = "data/반도체/_sector_common/scripts/check_tech_intake_30.py"
    run([py, script, "--field", ns.field, "--max-workers", str(ns.max_workers), "--skip-network"])
    run([py, check, "--field", ns.field, "--require-csv-source"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
