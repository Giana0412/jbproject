from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from data_intake.valuation_intake.runner import run_valuation_intake
from valuation_agent.runner import run_valuation

COMPANIES = [
    ("nepes", "네패스"),
    ("hanmi", "한미반도체"),
    ("hansol", "한솔케미칼"),
    ("duksan", "덕산테코피아"),
    ("ltc", "엘티씨"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Valuation Intake + Valuation Agent for 5 semiconductor companies.")
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--years", type=int, default=5)
    args = parser.parse_args()
    for slug, name in COMPANIES:
        print("=" * 88)
        print(f"[Valuation Batch] {name} / {slug}")
        print("=" * 88)
        run_valuation_intake(company_dir=slug, company=name, years=args.years, skip_network=args.skip_network)
        run_valuation(company_dir=slug, company=name, years=args.years, skip_network=args.skip_network)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
