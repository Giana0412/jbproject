from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _set_chair_defaults() -> None:
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("CHAIR_LLM_PROVIDER", "nvidia")
    os.environ.setdefault("CHAIR_LLM_BASE_URL", "https://integrate.api.nvidia.com/v1")
    os.environ.setdefault("CHAIR_LLM_MODEL", "deepseek-ai/deepseek-v4-pro")


def main(argv: Sequence[str] | None = None) -> int:
    pa = argparse.ArgumentParser(description="Run Chair Agent for the 30-company universe.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--only", default="")
    pa.add_argument("--dry-run", action="store_true")
    pa.add_argument("--sleep-between-companies", type=float, default=0.0)
    pa.add_argument("--print-chair-llm-config", action="store_true")
    pa.add_argument("--max-workers", type=int, default=1)  # accepted for pipeline compatibility; Chair is sequential by design
    args, _ = pa.parse_known_args(argv)
    _set_chair_defaults()
    from chair_agent.runner import main as chair_main
    next_args = ["--field", args.field]
    if args.only: next_args += ["--only", args.only]
    if args.dry_run: next_args.append("--dry-run")
    if args.sleep_between_companies: next_args += ["--sleep-between-companies", str(args.sleep_between_companies)]
    if args.print_chair_llm_config: next_args.append("--print-chair-llm-config")
    return int(chair_main(next_args) or 0)

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
