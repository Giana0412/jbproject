from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def _find_project_root(start: Path) -> Path:
    for parent in [start, *start.parents]:
        if (parent / "src").is_dir() and (parent / "data").is_dir():
            return parent
    raise RuntimeError(f"Project root not found from {start}")

ROOT = _find_project_root(Path(__file__).resolve())
SCRIPT_DIR = Path(__file__).resolve().parent


def _run(cmd: list[str]) -> dict:
    proc = subprocess.run(cmd, cwd=str(ROOT), text=True, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(proc.stdout)
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
    try:
        return json.loads(proc.stdout)
    except Exception:
        return {"raw_stdout": proc.stdout}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 0. Deal Role then 1. JB Affiliate Router for 30 companies.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--layout", choices=["existing", "canonical", "escaped"], default="canonical")
    parser.add_argument("--compat-copy-to-jb-business", action="store_true")
    args = parser.parse_args()

    py = sys.executable
    print("=== 0. Deal Role 30 ===")
    _run([py, str(SCRIPT_DIR / "run_deal_role_30.py"), "--field", args.field, "--layout", args.layout])
    print("=== 0. Deal Role Check ===")
    _run([py, str(SCRIPT_DIR / "check_deal_role_30.py"), "--field", args.field])
    print("=== 1. JB Affiliate Router 30 ===")
    cmd = [py, str(SCRIPT_DIR / "run_jb_affiliate_router_30.py"), "--field", args.field, "--layout", args.layout]
    if args.compat_copy_to_jb_business:
        cmd.append("--compat-copy-to-jb-business")
    _run(cmd)
    print("=== 1. JB Affiliate Router Check ===")
    check_cmd = [py, str(SCRIPT_DIR / "check_jb_affiliate_router_30.py"), "--field", args.field]
    if args.compat_copy_to_jb_business:
        check_cmd.append("--require-compat-copy")
    _run(check_cmd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
