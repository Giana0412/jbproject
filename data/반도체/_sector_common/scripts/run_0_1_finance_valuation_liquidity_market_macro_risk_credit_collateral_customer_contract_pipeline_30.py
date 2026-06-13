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
            if str(src) not in sys.path:
                sys.path.insert(0, str(src))
            return parent
    cwd = Path.cwd()
    src = cwd / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    return cwd

PROJECT_ROOT = _bootstrap()
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ["PYTHONPATH"] = str(PROJECT_ROOT / "src")


def _run(args: list[str], *, optional: bool = False) -> None:
    script = PROJECT_ROOT / args[0]
    if not script.exists():
        msg = f"[pipeline] 스크립트 없음: {script}"
        if optional:
            print(msg + " → 생략")
            return
        raise FileNotFoundError(msg)
    cmd = [sys.executable, str(script), *args[1:]]
    print("\n" + "=" * 80)
    print("[pipeline]", " ".join(cmd))
    subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=True)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run 0/1→Finance→Valuation→Liquidity→Market→Macro→Risk→CreditCollateral→CustomerContract pipeline for 30 companies.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--layout", default="canonical")
    p.add_argument("--compat-copy-to-jb-business", action="store_true")
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--customer-contract-only", action="store_true")
    p.add_argument("--skip-deal-role", action="store_true")
    p.add_argument("--skip-router", action="store_true")
    p.add_argument("--skip-finance", action="store_true")
    p.add_argument("--skip-valuation", action="store_true")
    p.add_argument("--skip-liquidity", action="store_true")
    p.add_argument("--skip-market", action="store_true")
    p.add_argument("--skip-macro", action="store_true")
    p.add_argument("--skip-risk", action="store_true")
    p.add_argument("--skip-credit-collateral", action="store_true")
    p.add_argument("--max-workers", type=int, default=3)
    args = p.parse_args(argv)
    field_arg = ["--field", args.field]
    mw_arg = ["--max-workers", str(max(1, args.max_workers))]
    skip_net = ["--skip-network"] if args.skip_network else []

    if not args.customer_contract_only:
        if not args.skip_deal_role:
            _run(["data/반도체/_sector_common/scripts/run_deal_role_30.py", *field_arg, "--layout", args.layout], optional=True)
        if not args.skip_router:
            router_args = ["data/반도체/_sector_common/scripts/run_jb_affiliate_router_30.py", *field_arg, "--layout", args.layout]
            if args.compat_copy_to_jb_business:
                router_args.append("--compat-copy-to-jb-business")
            _run(router_args, optional=True)
        optional_steps = [
            (args.skip_finance, "run_finance_intake_30.py"),
            (args.skip_valuation, "run_valuation_intake_30.py"),
            (args.skip_liquidity, "run_liquidity_intake_30.py"),
            (args.skip_market, "run_market_intake_30.py"),
            (args.skip_macro, "run_macro_intake_30.py"),
            (args.skip_risk, "run_risk_intake_30.py"),
            (args.skip_credit_collateral, "run_credit_collateral_intake_30.py"),
        ]
        for should_skip, script_name in optional_steps:
            if not should_skip:
                _run([f"data/반도체/_sector_common/scripts/{script_name}", *field_arg, *skip_net, *mw_arg], optional=True)

    _run(["data/반도체/_sector_common/scripts/run_customer_contract_intake_30.py", *field_arg, *skip_net, *mw_arg])
    _run(["data/반도체/_sector_common/scripts/check_customer_contract_intake_30.py", *field_arg])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
