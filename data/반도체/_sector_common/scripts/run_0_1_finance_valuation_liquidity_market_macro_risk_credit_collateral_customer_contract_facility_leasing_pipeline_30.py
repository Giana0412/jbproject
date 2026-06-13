# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Sequence


def _root() -> Path:
    here = Path(__file__).resolve()
    for parent in [here, *here.parents]:
        if (parent / "src" / "common").exists():
            return parent
    return Path.cwd()

ROOT = _root()
SCRIPT_DIR = ROOT / "data" / "반도체" / "_sector_common" / "scripts"


def _run(args: list[str]) -> None:
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    print("\n" + "=" * 90)
    print("[pipeline]", " ".join(args))
    subprocess.run(args, cwd=str(ROOT), env=env, check=True)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run 0/1 and all intakes through Facility & Leasing.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--layout", default="canonical")
    p.add_argument("--compat-copy-to-jb-business", action="store_true")
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--max-workers", type=int, default=3)
    p.add_argument("--facility-leasing-only", action="store_true")
    args = p.parse_args(argv)
    py = sys.executable
    field = args.field
    if not args.facility_leasing_only:
        # Existing pipeline scripts may or may not be present depending on applied patches; skip missing ones safely.
        candidate_scripts = [
            "run_deal_role_30.py",
            "run_jb_affiliate_router_30.py",
            "run_finance_intake_30.py",
            "run_valuation_intake_30.py",
            "run_liquidity_intake_30.py",
            "run_market_intake_30.py",
            "run_macro_intake_30.py",
            "run_risk_intake_30.py",
            "run_credit_collateral_intake_30.py",
            "run_customer_contract_intake_30.py",
        ]
        for name in candidate_scripts:
            sp = SCRIPT_DIR / name
            if not sp.exists():
                print(f"[pipeline][skip] missing: {sp}")
                continue
            cmd = [py, str(sp), "--field", field]
            if name in {"run_deal_role_30.py", "run_jb_affiliate_router_30.py"}:
                if name == "run_jb_affiliate_router_30.py" and args.compat_copy_to_jb_business:
                    cmd.append("--compat-copy-to-jb-business")
            else:
                cmd += ["--max-workers", str(args.max_workers)]
                if args.skip_network:
                    cmd.append("--skip-network")
            _run(cmd)
    cmd = [py, str(SCRIPT_DIR / "run_facility_leasing_intake_30.py"), "--field", field, "--max-workers", str(args.max_workers)]
    if args.skip_network:
        cmd.append("--skip-network")
    _run(cmd)
    _run([py, str(SCRIPT_DIR / "check_facility_leasing_intake_30.py"), "--field", field])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
