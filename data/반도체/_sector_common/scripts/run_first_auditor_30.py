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


def _set_auditor_defaults() -> None:
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("AUDITOR_PROVIDER", "gemini")
    os.environ.setdefault("AUDITOR_LLM_PROVIDER", "gemini")
    os.environ.setdefault("GEMINI_AUDITOR_MODEL", "gemini-3.1-flash-lite")
    os.environ.setdefault("AUDITOR_GEMINI_MODEL", "gemini-3.1-flash-lite")
    os.environ.setdefault("AUDITOR_LLM_MODEL", "gemini-3.1-flash-lite")


def main(argv: Sequence[str] | None = None) -> int:
    pa = argparse.ArgumentParser(description="Run JB First Auditor 4-Step for the 30-company universe.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--only", default="")
    pa.add_argument("--dry-run", action="store_true")
    pa.add_argument("--sleep-between-companies", type=float, default=None)
    pa.add_argument("--print-policy", action="store_true")
    pa.add_argument("--print-auditor-llm-config", action="store_true")
    # Accepted for pipeline compatibility; the legacy Auditor is intentionally sequential
    # to reduce Gemini rate-limit and preserve step-by-step repair traces.
    pa.add_argument("--max-workers", type=int, default=1)
    args, _ = pa.parse_known_args(argv)

    _set_auditor_defaults()

    from auditor_agent.runner import main as auditor_main

    next_args: list[str] = ["--field", args.field]
    if args.only:
        next_args += ["--only", args.only]
    if args.dry_run:
        next_args.append("--dry-run")
    if args.sleep_between_companies is not None:
        next_args += ["--sleep-between-companies", str(args.sleep_between_companies)]
    if args.print_policy:
        next_args.append("--print-policy")
    if args.print_auditor_llm_config:
        next_args.append("--print-auditor-llm-config")
    return int(auditor_main(next_args) or 0)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
