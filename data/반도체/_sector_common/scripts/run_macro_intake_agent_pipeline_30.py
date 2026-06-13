from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT_DIR = Path(__file__).resolve().parent

def run(cmd: list[str]) -> None:
    print("\n$ " + " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--max-workers", type=int, default=3)
    ap.add_argument("--no-llm", action="store_true")
    args = ap.parse_args()
    py = sys.executable
    intake = SCRIPT_DIR / "run_macro_intake_30.py"
    if intake.exists():
        run([py, str(intake), "--field", args.field, "--max-workers", str(args.max_workers)])
    else:
        print("[pipeline] run_macro_intake_30.py 없음 → 기존 macro intake 산출물을 사용합니다.")
    cmd = [py, str(SCRIPT_DIR / "run_macro_agent_30.py"), "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.no_llm:
        cmd.append("--no-llm")
    run(cmd)
    run([py, str(SCRIPT_DIR / "check_macro_agent_30.py"), "--field", args.field, "--require-input-manifest"])

if __name__ == "__main__":
    main()
