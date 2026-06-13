# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Sequence

PROJECT_ROOT = Path(__file__).resolve()
for parent in PROJECT_ROOT.parents:
    if (parent / "src" / "common" / "data_paths.py").exists():
        ROOT = parent
        sys.path.insert(0, str(parent / "src"))
        sys.path.insert(0, str(parent))
        break
else:
    ROOT = Path.cwd()


def _run(script_rel: str, args: list[str], *, skip_missing: bool = True) -> int:
    script = ROOT / script_rel
    if not script.exists():
        msg = f"[Pipeline] SKIP missing script: {script_rel}" if skip_missing else f"[Pipeline] MISSING script: {script_rel}"
        print(msg)
        return 0 if skip_missing else 1
    cmd = [sys.executable, str(script), *args]
    print("=" * 100)
    print("[Pipeline] RUN", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(ROOT))


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run 0/1 + Finance + Valuation + Liquidity + Market pipeline when scripts exist.")
    p.add_argument("--field", default="반도체")
    p.add_argument("--layout", default="canonical")
    p.add_argument("--compat-copy-to-jb-business", action="store_true")
    p.add_argument("--skip-network", action="store_true")
    p.add_argument("--max-workers", type=int, default=3)
    p.add_argument("--market-only", action="store_true")
    args = p.parse_args(argv)

    common = ["--field", args.field]
    if not args.market_only:
        _run("data/반도체/_sector_common/scripts/run_0_1_pipeline_30.py", ["--field", args.field, "--layout", args.layout] + (["--compat-copy-to-jb-business"] if args.compat_copy_to_jb_business else []))
        _run("data/반도체/_sector_common/scripts/run_finance_intake_30.py", common + ["--mode", "all", "--max-workers", str(args.max_workers)] + (["--skip-network"] if args.skip_network else []))
        _run("data/반도체/_sector_common/scripts/run_valuation_intake_30.py", common + ["--max-workers", str(args.max_workers)] + (["--skip-network"] if args.skip_network else []))
        _run("data/반도체/_sector_common/scripts/run_liquidity_intake_30.py", common + ["--max-workers", str(args.max_workers)] + (["--skip-network"] if args.skip_network else []))
    rc = _run("data/반도체/_sector_common/scripts/run_market_intake_30.py", common + ["--max-workers", str(args.max_workers)] + (["--skip-network"] if args.skip_network else []), skip_missing=False)
    if rc != 0:
        return rc
    return _run("data/반도체/_sector_common/scripts/check_market_intake_30.py", common, skip_missing=False)


if __name__ == "__main__":
    raise SystemExit(main())
