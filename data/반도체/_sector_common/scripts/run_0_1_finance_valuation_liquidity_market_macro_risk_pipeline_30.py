# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
PROJECT_ROOT = SCRIPT_PATH.parents[4]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("PYTHONPATH", str(SRC_DIR))
try:
    from common.stdio import configure_utf8_stdio
    configure_utf8_stdio()
except Exception:
    pass

def load_dotenv() -> None:
    for path in [PROJECT_ROOT / ".env", Path.cwd() / ".env"]:
        try:
            if not path.exists():
                continue
            for raw in path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
        except Exception:
            continue
load_dotenv()

import subprocess
from common.data_paths import normalize_field_name

def run(cmd: list[str]) -> None:
    print("\n$ " + " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=PROJECT_ROOT)

def main() -> int:
    ap=argparse.ArgumentParser(description="Run 0/1 and available intake pipeline through Risk Intake.")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--layout", default="canonical")
    ap.add_argument("--compat-copy-to-jb-business", action="store_true")
    ap.add_argument("--skip-network", action="store_true")
    ap.add_argument("--risk-only", action="store_true")
    ap.add_argument("--max-workers", type=int, default=3)
    args=ap.parse_args()
    field=normalize_field_name(args.field)
    py=sys.executable
    if not args.risk_only:
        # Run only scripts that exist in the current local checkout.
        candidates=[
            [py, "data/반도체/_sector_common/scripts/run_deal_role_30.py", "--field", field],
            [py, "data/반도체/_sector_common/scripts/run_jb_affiliate_router_30.py", "--field", field, "--layout", args.layout],
            [py, "data/반도체/_sector_common/scripts/run_finance_intake_30.py", "--field", field, "--mode", "all"],
            [py, "data/반도체/_sector_common/scripts/run_valuation_intake_30.py", "--field", field],
            [py, "data/반도체/_sector_common/scripts/run_liquidity_intake_30.py", "--field", field],
            [py, "data/반도체/_sector_common/scripts/run_market_intake_30.py", "--field", field],
            [py, "data/반도체/_sector_common/scripts/run_macro_intake_30.py", "--field", field],
        ]
        for cmd in candidates:
            script=PROJECT_ROOT/cmd[1]
            if not script.exists():
                print(f"[pipeline] skip missing script: {script}")
                continue
            if "run_jb_affiliate_router_30.py" in cmd[1] and args.compat_copy_to_jb_business:
                cmd.append("--compat-copy-to-jb-business")
            if args.skip_network and any(x in cmd[1] for x in ["finance", "valuation", "liquidity", "market", "macro"]):
                cmd.append("--skip-network")
            if any(x in cmd[1] for x in ["valuation", "liquidity", "market", "macro"]):
                cmd += ["--max-workers", str(args.max_workers)]
            run(cmd)
    risk_cmd=[py, "data/반도체/_sector_common/scripts/run_risk_intake_30.py", "--field", field, "--max-workers", str(args.max_workers)]
    if args.skip_network:
        risk_cmd.append("--skip-network")
    run(risk_cmd)
    run([py, "data/반도체/_sector_common/scripts/check_risk_intake_30.py", "--field", field])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
