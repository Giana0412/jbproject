from __future__ import annotations

"""Run post-Agent DMA preparation for JB backtest/evaluation.

This script consumes already-created compact Agent JSON outputs.  It does not
rerun the 11 Agents.  For historical backtesting, rerun Agents first with the
same data_cut_off/as_of date, then run this script.

Order:
1. audit compact Agent outputs
2. export Agent signals with explicit as_of/data_cut_off
3. build/extend outcome-history skeletons while preserving filled target_value
4. optionally fill realized target_value from post-signal data when available
5. update DMA posterior weights

Important:
- domain_signal/component_signal = Agent prediction at signal_date/data_cut_off
- target_value = realized outcome after signal_date
- if target_value is blank, posterior weights stay prior-like by design
"""

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

try:
    from common.data_paths import normalize_field_name
    from common.jb_date_cutoff import apply_date_cutoff_env, norm_date_text
except Exception:  # pragma: no cover
    def normalize_field_name(value: str, default: str = "반도체") -> str:
        return value or default
    def norm_date_text(value: str) -> str:
        return value or ""
    def apply_date_cutoff_env(date_cut_off: str = "", *, as_of_date: str = "", agent: str = "") -> str:
        return date_cut_off or as_of_date


def _escaped_unicode_folder(text: str) -> str:
    """Match ZIP-extracted folders like #Ubc18#Ub3c4#Uccb4 when needed."""
    return "".join(f"#U{ord(ch):04x}" for ch in str(text))


def _script_dir(field: str) -> Path:
    direct = ROOT / "data" / field / "_sector_common" / "scripts"
    if direct.exists():
        return direct
    escaped = ROOT / "data" / _escaped_unicode_folder(field) / "_sector_common" / "scripts"
    if escaped.exists():
        return escaped
    return direct


def _evaluation_dir(field: str) -> Path:
    direct = ROOT / "data" / field / "_sector_common" / "evaluation"
    if direct.exists() or not (ROOT / "data" / _escaped_unicode_folder(field)).exists():
        return direct
    return ROOT / "data" / _escaped_unicode_folder(field) / "_sector_common" / "evaluation"


def _cmd_to_text(cmd: Sequence[str]) -> str:
    out: list[str] = []
    for token in cmd:
        s = str(token)
        if any(ch.isspace() for ch in s):
            out.append('"' + s.replace('"', '\\"') + '"')
        else:
            out.append(s)
    return " ".join(out)


def _run(label: str, cmd: list[str], *, dry_run: bool = False, warn_only: bool = False) -> int:
    print(f"[post-agent-dma][{label}] {_cmd_to_text(cmd)}", flush=True)
    if dry_run:
        return 0
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(ROOT), env=os.environ.copy())
    elapsed = round(time.perf_counter() - t0, 3)
    rc = int(proc.returncode or 0)
    status = "PASS" if rc == 0 else ("WARN" if warn_only else "FAIL")
    print(f"[post-agent-dma][{label}] {status} rc={rc} elapsed_sec={elapsed}", flush=True)
    if warn_only and rc != 0:
        return 0
    return rc


def _missing_script(cmd: list[str]) -> str:
    for x in cmd:
        if str(x).endswith(".py") and not Path(x).exists():
            return str(x)
    return ""


def _append_if_value(cmd: list[str], name: str, value: str) -> None:
    value = str(value or "").strip()
    if value:
        cmd.extend([name, value])


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Post-Agent DMA prep: audit → signal export → outcome skeleton → realized target fill → posterior weight update."
    )
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--only", default="", help="Optional single-company filter for audit/export. Outcome skeletons/weights remain sector-level.")
    ap.add_argument("--as-of-date", default="", help="Signal date label for historical backtest snapshots, e.g. 2025-12-31 or 2026-06-13.")
    ap.add_argument("--date-cut-off", default="", help="Official backtest cutoff: last source date visible to Agents.")
    ap.add_argument("--data-cut-off", default="", help="Legacy alias for --date-cut-off.")
    ap.add_argument("--alpha", type=float, default=float(os.getenv("JB_DMA_ALPHA", "0.99") or "0.99"))
    ap.add_argument("--occam-ratio", type=float, default=float(os.getenv("JB_DMA_OCCAM_RATIO", "0.05") or "0.05"))
    ap.add_argument("--skip-audit", action="store_true")
    ap.add_argument("--audit-warn-only", action="store_true", help="Do not fail pipeline when audit reports issues; useful during debugging.")
    ap.add_argument("--fill-realized-outcomes", action="store_true", help="After building history skeletons, fill target_value where post-signal data is already available.")
    ap.add_argument("--only-ready-outcomes", action="store_true", help="When filling outcomes, do not change notes/status for rows whose outcomes are still unavailable.")
    ap.add_argument("--overwrite-realized-outcomes", action="store_true", help="Recompute target_value even if already filled. Do not use after manual edits unless intended.")
    ap.add_argument("--skip-affiliate-outcomes", action="store_true", help="Only fill agent outcome history, not affiliate outcome history.")
    ap.add_argument("--skip-update", action="store_true", help="Create export/history but skip posterior weight update.")
    ap.add_argument("--reset-history", action="store_true", help="Overwrite realized history skeleton files. Do not use after target_value has been filled manually.")
    ap.add_argument("--strict-source-cutoff", action="store_true", help="Fail if compact Agent source JSON appears newer than --data-cut-off.")
    ap.add_argument("--drop-deprecated-targets", action="store_true", help="Remove old target names not defined in the current outcome target spec while preserving valid rows.")
    ap.add_argument("--history-mode", choices=["snapshot", "up_to"], default="snapshot", help="snapshot=use only this as_of/data_cut_off; up_to=use all snapshots up to as_of.")
    ap.add_argument("--no-company-scopes", action="store_true", help="Do not write company-level DMA weight rows.")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    field = normalize_field_name(args.field, "반도체")
    scripts = _script_dir(field)
    only = args.only.strip()
    as_of_date = args.as_of_date.strip()
    date_cut_off = norm_date_text(args.date_cut_off.strip() or args.data_cut_off.strip() or as_of_date)
    data_cut_off = date_cut_off

    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    previous_pythonpath = os.environ.get("PYTHONPATH", "")
    if str(SRC) not in previous_pythonpath.split(os.pathsep):
        os.environ["PYTHONPATH"] = str(SRC) + (os.pathsep + previous_pythonpath if previous_pythonpath else "")

    if as_of_date or data_cut_off:
        apply_date_cutoff_env(data_cut_off, as_of_date=as_of_date)

    print("=" * 96)
    print(f"[post-agent-dma] started_at={datetime.now().isoformat(timespec='seconds')} field={field} only={only or 'ALL'}")
    print(f"[post-agent-dma] as_of_date={as_of_date or '-'} date_cut_off={data_cut_off or '-'}")
    print(f"[post-agent-dma] scripts_dir={scripts}")
    print("[post-agent-dma] This step consumes existing compact Agent JSON outputs. It does not rerun Agents.")
    print("[post-agent-dma] target_value가 비어 있으면 posterior는 prior/equal 상태를 유지합니다.")
    print("=" * 96)

    steps: list[tuple[str, list[str], bool]] = []

    if not args.skip_audit:
        audit_cmd = [sys.executable, str(scripts / "audit_compact_agent_outputs_30.py"), "--field", field]
        if only:
            audit_cmd += ["--only", only]
        steps.append(("audit", audit_cmd, bool(args.audit_warn_only)))

    export_cmd = [sys.executable, str(scripts / "export_jb_agent_signals_30.py"), "--field", field]
    if only:
        export_cmd += ["--only", only]
    _append_if_value(export_cmd, "--as-of-date", as_of_date)
    _append_if_value(export_cmd, "--date-cut-off", data_cut_off)
    if args.strict_source_cutoff:
        export_cmd.append("--strict-source-cutoff")
    steps.append(("signal-export", export_cmd, False))

    init_cmd = [sys.executable, str(scripts / "init_jb_dma_outcome_templates.py"), "--field", field]
    if args.reset_history:
        init_cmd.append("--reset-history")
    if args.drop_deprecated_targets:
        init_cmd.append("--drop-deprecated-targets")
    steps.append(("build-outcome-skeleton", init_cmd, False))

    if args.fill_realized_outcomes:
        fill_cmd = [sys.executable, str(scripts / "fill_jb_realized_outcomes.py"), "--field", field]
        if args.overwrite_realized_outcomes:
            fill_cmd.append("--overwrite")
        if args.only_ready_outcomes:
            fill_cmd.append("--only-ready")
        if args.skip_affiliate_outcomes:
            fill_cmd.append("--skip-affiliate")
        _append_if_value(fill_cmd, "--as-of-date", as_of_date)
        _append_if_value(fill_cmd, "--date-cut-off", data_cut_off)
        steps.append(("fill-realized-outcomes", fill_cmd, False))

    if not args.skip_update:
        steps.append((
            "dma-weight-update",
            [sys.executable, str(scripts / "update_jb_dma_weights.py"), "--field", field, "--alpha", str(args.alpha), "--occam-ratio", str(args.occam_ratio), "--history-mode", args.history_mode]
            + (["--as-of-date", as_of_date] if as_of_date else [])
            + (["--date-cut-off", data_cut_off] if data_cut_off else [])
            + (["--no-company-scopes"] if args.no_company_scopes else []),
            False,
        ))

    for label, cmd, warn_only in steps:
        missing = _missing_script(cmd)
        if missing:
            print(f"[post-agent-dma][ERROR] missing script: {missing}", file=sys.stderr)
            return 127
        rc = _run(label, cmd, dry_run=bool(args.dry_run), warn_only=warn_only)
        if rc != 0:
            print(f"[post-agent-dma][FAIL] stopped at {label} rc={rc}", file=sys.stderr)
            return rc or 1

    base = _evaluation_dir(field)
    print("=" * 96)
    print("[post-agent-dma] 완료")
    print(f"[post-agent-dma] signal_export={base / 'agent_signal_export.csv'}")
    print(f"[post-agent-dma] agent_outcome_template={base / 'agent_outcome_history_template.csv'}")
    print(f"[post-agent-dma] agent_outcome_history={base / 'agent_outcome_history.csv'}")
    print(f"[post-agent-dma] affiliate_outcome_template={base / 'affiliate_outcome_history_template.csv'}")
    print(f"[post-agent-dma] affiliate_outcome_history={base / 'affiliate_outcome_history.csv'}")
    print(f"[post-agent-dma] dma_weights_json={base / 'dma_posterior_weights.json'}")
    print(f"[post-agent-dma] dma_weights_csv={base / 'dma_posterior_weights.csv'}")
    print("=" * 96)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
