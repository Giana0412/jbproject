from __future__ import annotations

"""Run history-only Google Sheets replay for daily/monthly evaluation.

Workflow:
1) archive objective as-of-date agent snapshots to Google Sheets;
2) run Chair with ALPHAPROVE_USE_AGENT_HISTORY=1, so agents are loaded from Sheets;
3) store Auditor/Chair results back to Sheets only;
4) export the wide signal_df CSV under history_sheets_exports/daily or monthly.
"""

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from archive_history_snapshots_to_google_sheets import AGENTS, _read_universe, archive_snapshots  # noqa: E402
from export_history_sheets_signal_dataset import export_signal_dataset  # noqa: E402


def _set_history_env(*, field: str, as_of_date: str, frequency: str, run_id: str) -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env["ALPHAPROVE_HISTORY_BACKEND"] = "sheets"
    env["ALPHAPROVE_SHEETS_DB_ONLY"] = "1"
    env["ALPHAPROVE_HISTORY_LOCAL_WRITE_DISABLED"] = "1"
    env["ALPHAPROVE_USE_AGENT_HISTORY"] = "1"
    env["ALPHAPROVE_HISTORY_STRICT"] = "1"
    env["ALPHAPROVE_AS_OF_DATE"] = as_of_date
    env["ALPHAPROVE_HISTORY_AS_OF_DATE"] = as_of_date
    env["ALPHAPROVE_FIELD"] = field
    env["ALPHAPROVE_HISTORY_FREQUENCY"] = frequency
    env["ALPHAPROVE_HISTORY_RUN_ID"] = run_id
    env["CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS"] = "1"
    env["CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS"] = "0"
    # DMA reads ALPHAPROVE_DMA_HISTORY_CSV if the user set it.  We do not set a
    # local path here so the caller remains in control of the realized history file.
    return env


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Google Sheets only daily/monthly history replay pipeline.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--as-of-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--frequency", choices=["daily", "monthly"], default="daily")
    parser.add_argument("--universe-csv")
    parser.add_argument("--default-five", action="store_true")
    parser.add_argument("--agents", default=",".join(AGENTS))
    parser.add_argument("--continue-on-error", action="store_true")
    parser.add_argument("--run-id")
    parser.add_argument("--skip-archive", action="store_true", help="이미 Sheets snapshot이 있을 때 Chair replay만 실행")
    args = parser.parse_args(argv)

    companies = _read_universe(Path(args.universe_csv) if args.universe_csv else None, default_five=args.default_five)
    agents = [a.strip().lower() for a in args.agents.replace(";", ",").split(",") if a.strip()]
    run_id = args.run_id or f"history_{args.frequency}_{args.as_of_date.replace('-', '')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    if not args.skip_archive:
        archive_snapshots(
            field=args.field,
            as_of_date=args.as_of_date,
            frequency=args.frequency,
            companies=companies,
            agents=agents,
            overwrite=True,
        )

    env = _set_history_env(field=args.field, as_of_date=args.as_of_date, frequency=args.frequency, run_id=run_id)
    failed: list[tuple[str, str, int]] = []
    for idx, item in enumerate(companies, 1):
        company_dir = item["company_dir"]
        company = item["company"]
        print("=" * 80)
        print(f"[{idx}/{len(companies)}] Chair history replay: {company}/{company_dir} run_id={run_id}")
        cmd = [sys.executable, "main.py", "chair", "--company-dir", company_dir, "--company", company, "--no-intake"]
        proc = subprocess.run(cmd, cwd=str(PROJECT_ROOT), env=env)
        if proc.returncode != 0:
            failed.append((company_dir, company, proc.returncode))
            if not args.continue_on_error:
                raise SystemExit(proc.returncode)

    export_signal_dataset(
        field=args.field,
        as_of_date=args.as_of_date,
        frequency=args.frequency,
        run_id=run_id,
        universe_csv=args.universe_csv,
    )

    if failed:
        print(f"[DONE WITH FAILURES] {len(failed)} failed")
        for slug, name, code in failed:
            print(f"- {slug} / {name}: exit={code}")
        return 1
    print("[ALL DONE] history Google Sheets replay complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
