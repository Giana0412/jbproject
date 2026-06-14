from __future__ import annotations

"""Run sequential JB DMA backtests from 2025-01 to 2025-10.

This runner reruns all 11 compact Agents for each month-end date_cut_off, then
exports signals, builds outcome history, fills realized target_value where the
future outcome window is already available, and updates DMA posterior weights.
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.data_paths import normalize_field_name
from common.jb_date_cutoff import apply_date_cutoff_env, month_end_dates, norm_date_text


def _escaped_unicode_folder(text: str) -> str:
    return "".join(f"#U{ord(ch):04x}" for ch in str(text))


def _script_dir(field: str) -> Path:
    direct = ROOT / "data" / field / "_sector_common" / "scripts"
    if direct.exists():
        return direct
    escaped = ROOT / "data" / _escaped_unicode_folder(field) / "_sector_common" / "scripts"
    if escaped.exists():
        return escaped
    return direct


def _run(label: str, cmd: list[str], *, warn_only: bool = False, dry_run: bool = False) -> int:
    print(f"[monthly-backtest][{label}] " + " ".join(str(x) for x in cmd), flush=True)
    if dry_run:
        return 0
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(ROOT), env=os.environ.copy())
    rc = int(proc.returncode or 0)
    elapsed = round(time.perf_counter() - t0, 3)
    status = "PASS" if rc == 0 else ("WARN" if warn_only else "FAIL")
    print(f"[monthly-backtest][{label}] {status} rc={rc} elapsed_sec={elapsed}", flush=True)
    if warn_only and rc:
        return 0
    return rc


def main(argv: Sequence[str] | None = None) -> int:
    pa = argparse.ArgumentParser(description="Run 2025-01~2025-10 sequential date_cut_off backtests for 30 companies × 11 Agents.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--start", default="2025-01-31")
    pa.add_argument("--end", default="2025-10-31")
    pa.add_argument("--only", default="", help="Optional one-company debug run.")
    pa.add_argument("--max-workers", type=int, default=1)
    pa.add_argument("--alpha", type=float, default=float(os.getenv("JB_DMA_ALPHA", "0.99") or "0.99"))
    pa.add_argument("--occam-ratio", type=float, default=float(os.getenv("JB_DMA_OCCAM_RATIO", "0.05") or "0.05"))
    pa.add_argument("--skip-agent-rerun", action="store_true", help="Use existing compact JSONs; not recommended for true backtest.")
    pa.add_argument("--strict-source-cutoff", action="store_true", help="Fail signal export if compact JSON declares a post-cutoff source date.")
    pa.add_argument("--audit-warn-only", action="store_true")
    pa.add_argument("--dry-run", action="store_true")
    args = pa.parse_args(argv)

    field = normalize_field_name(args.field, "반도체")
    scripts = _script_dir(field)
    months = month_end_dates(args.start, args.end)
    if not months:
        print("[monthly-backtest][ERROR] no month-end dates produced", file=sys.stderr)
        return 2

    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    previous_pythonpath = os.environ.get("PYTHONPATH", "")
    if str(SRC) not in previous_pythonpath.split(os.pathsep):
        os.environ["PYTHONPATH"] = str(SRC) + (os.pathsep + previous_pythonpath if previous_pythonpath else "")

    print("=" * 100)
    print(f"[monthly-backtest] field={field} months={months[0]}..{months[-1]} count={len(months)} only={args.only or 'ALL'}")
    print("[monthly-backtest] date_cut_off rule: every Agent can only see source rows with date <= month-end cutoff.")
    print("=" * 100)

    for dt in months:
        dt = norm_date_text(dt)
        apply_date_cutoff_env(dt, as_of_date=dt)
        print("=" * 100)
        print(f"[monthly-backtest] SNAPSHOT as_of_date={dt} date_cut_off={dt}")
        print("=" * 100)

        if not args.skip_agent_rerun:
            agent_cmd = [sys.executable, str(scripts / "run_jb_agents_compact_30.py"), "--field", field, "--max-workers", str(args.max_workers), "--as-of-date", dt, "--date-cut-off", dt, "--skip-post-agent-dma-prep"]
            if args.only:
                agent_cmd += ["--only", args.only]
            rc = _run(f"agents-{dt}", agent_cmd, warn_only=False, dry_run=args.dry_run)
            if rc:
                return rc

        post_cmd = [sys.executable, str(scripts / "run_post_agent_dma_prep.py"), "--field", field, "--as-of-date", dt, "--date-cut-off", dt, "--fill-realized-outcomes", "--only-ready-outcomes", "--history-mode", "snapshot", "--alpha", str(args.alpha), "--occam-ratio", str(args.occam_ratio)]
        if args.only:
            post_cmd += ["--only", args.only]
        if args.strict_source_cutoff:
            post_cmd += ["--strict-source-cutoff"]
        if args.audit_warn_only:
            post_cmd += ["--audit-warn-only"]
        rc = _run(f"post-dma-{dt}", post_cmd, warn_only=False, dry_run=args.dry_run)
        if rc:
            return rc

    verify_cmd = [sys.executable, str(scripts / "verify_jb_dma_backtest_months.py"), "--field", field, "--start", args.start, "--end", args.end]
    if args.only:
        verify_cmd += ["--only", args.only]
    return _run("verify", verify_cmd, warn_only=True, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
