from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def _project_root() -> Path:
    p = Path(__file__).resolve()
    for parent in [p.parent, *p.parents]:
        if (parent / "src").is_dir() and (parent / "data").is_dir():
            return parent
    return Path.cwd()

ROOT = _project_root()
SCRIPT_DIR = Path(__file__).resolve().parent


def _run(cmd: list[str], *, required: bool = True) -> int:
    print("\n$ " + " ".join(cmd))
    rc = subprocess.call(cmd, cwd=str(ROOT))
    if required and rc != 0:
        raise SystemExit(rc)
    return rc


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 0→1→Finance→Valuation 30-company pipeline.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--layout", default="canonical")
    parser.add_argument("--compat-copy-to-jb-business", action="store_true")
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--skip-deal-role", action="store_true")
    parser.add_argument("--skip-router", action="store_true")
    parser.add_argument("--skip-finance", action="store_true")
    parser.add_argument("--valuation-only", action="store_true")
    parser.add_argument("--max-workers", default="3")
    args = parser.parse_args()

    py = sys.executable
    if not args.valuation_only and not args.skip_deal_role:
        _run([py, str(SCRIPT_DIR / "run_deal_role_30.py"), "--field", args.field, "--layout", args.layout])
        _run([py, str(SCRIPT_DIR / "check_deal_role_30.py"), "--field", args.field])
    if not args.valuation_only and not args.skip_router:
        cmd = [py, str(SCRIPT_DIR / "run_jb_affiliate_router_30.py"), "--field", args.field, "--layout", args.layout]
        if args.compat_copy_to_jb_business:
            cmd.append("--compat-copy-to-jb-business")
        _run(cmd)
        check_cmd = [py, str(SCRIPT_DIR / "check_jb_affiliate_router_30.py"), "--field", args.field]
        if args.compat_copy_to_jb_business:
            check_cmd.append("--require-compat-copy")
        _run(check_cmd)
    if not args.valuation_only and not args.skip_finance:
        finance_script = SCRIPT_DIR / "run_finance_intake_30.py"
        finance_check = SCRIPT_DIR / "check_finance_intake_30.py"
        if finance_script.exists():
            cmd = [py, str(finance_script), "--field", args.field, "--mode", "all"]
            if args.skip_network:
                cmd.append("--skip-network")
            _run(cmd)
            if finance_check.exists():
                _run([py, str(finance_check), "--field", args.field])
        else:
            print("[pipeline] finance scripts not found; valuation will use whatever local finance CSVs already exist.")

    valuation_cmd = [py, str(SCRIPT_DIR / "run_valuation_intake_30.py"), "--field", args.field, "--max-workers", str(args.max_workers)]
    if args.skip_network:
        valuation_cmd.append("--skip-network")
    _run(valuation_cmd)
    _run([py, str(SCRIPT_DIR / "check_valuation_intake_30.py"), "--field", args.field])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
