from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.jb_compact_agent_runtime import run_all_compact_agents
from common.jb_date_cutoff import apply_date_cutoff_env, norm_date_text


def _run_post_agent_dma_prep(args: argparse.Namespace) -> int:
    script = ROOT / "data" / args.field / "_sector_common" / "scripts" / "run_post_agent_dma_prep.py"
    if not script.exists():
        print(f"[compact-agents][WARN] post-Agent DMA prep script not found: {script}", file=sys.stderr)
        return 0 if args.post_dma_warn_only else 127
    cmd = [sys.executable, str(script), "--field", args.field, "--alpha", str(args.alpha), "--occam-ratio", str(args.occam_ratio)]
    if args.as_of_date:
        cmd += ["--as-of-date", args.as_of_date]
    if args.date_cut_off:
        cmd += ["--date-cut-off", args.date_cut_off]
    if args.only:
        cmd += ["--only", args.only]
    if args.skip_post_audit:
        cmd.append("--skip-audit")
    if args.post_dma_warn_only:
        cmd.append("--audit-warn-only")
    print("[compact-agents] post-Agent DMA prep 자동 실행", flush=True)
    proc = subprocess.run(cmd, cwd=str(ROOT), env=os.environ.copy())
    return int(proc.returncode or 0)


def main(argv: Sequence[str] | None = None) -> int:
    pa = argparse.ArgumentParser(description="Run 30-company compact Agents and automatically prepare DMA/Auditor handoff files.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--only", default="")
    pa.add_argument("--max-workers", type=int, default=1)
    pa.add_argument("--as-of-date", default="", help="Signal/as_of date for historical backtest.")
    pa.add_argument("--date-cut-off", default="", help="Official cutoff: last source date visible to Agents.")
    pa.add_argument("--data-cut-off", default="", help="Legacy alias for --date-cut-off.")
    pa.add_argument("--skip-post-agent-dma-prep", action="store_true", help="Run Agents only; do not audit/export/init/update DMA prep files.")
    pa.add_argument("--skip-post-audit", action="store_true", help="Skip compact output audit in the post-Agent DMA prep step.")
    pa.add_argument("--post-dma-warn-only", action="store_true", help="Do not fail this runner if post-Agent DMA prep/audit fails.")
    pa.add_argument("--alpha", type=float, default=float(os.getenv("JB_DMA_ALPHA", "0.99") or "0.99"))
    pa.add_argument("--occam-ratio", type=float, default=float(os.getenv("JB_DMA_OCCAM_RATIO", "0.05") or "0.05"))
    args, _ = pa.parse_known_args(argv)
    args.date_cut_off = norm_date_text(args.date_cut_off or args.data_cut_off or args.as_of_date)
    if args.date_cut_off or args.as_of_date:
        apply_date_cutoff_env(args.date_cut_off, as_of_date=args.as_of_date)
        print(f"[compact-agents] as_of_date={args.as_of_date or args.date_cut_off} date_cut_off={args.date_cut_off}")

    agent_args = ["--field", args.field, "--only", args.only, "--max-workers", str(args.max_workers)]
    if args.as_of_date:
        agent_args += ["--as-of-date", args.as_of_date]
    if args.date_cut_off:
        agent_args += ["--date-cut-off", args.date_cut_off]
    rc = run_all_compact_agents(agent_args)
    if rc != 0:
        return rc
    if args.skip_post_agent_dma_prep:
        print("[compact-agents] post-Agent DMA prep skipped by --skip-post-agent-dma-prep")
        return 0
    post_rc = _run_post_agent_dma_prep(args)
    if post_rc != 0 and args.post_dma_warn_only:
        print(f"[compact-agents][WARN] post-Agent DMA prep rc={post_rc}; continuing due to --post-dma-warn-only")
        return 0
    return post_rc


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
