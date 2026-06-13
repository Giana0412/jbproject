from __future__ import annotations

"""Run post-Agent DMA preparation automatically.

This script runs after the 30 companies x 11 compact Agent JSONs are generated
and before Auditor.  It does not rerun Agents.

Correct order:
1. audit compact Agent outputs
2. export current Agent signals to data/<field>/_sector_common/evaluation/agent_signal_export.csv
3. build outcome-history skeletons from that signal export without overwriting filled target_value rows
4. update DMA weights.  If target_value is still blank, weights stay prior-like by design.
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
except Exception:  # pragma: no cover
    def normalize_field_name(value: str, default: str = "반도체") -> str:
        return value or default


def _script_dir(field: str) -> Path:
    return ROOT / "data" / field / "_sector_common" / "scripts"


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


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Post-Agent DMA prep: audit → signal export → outcome skeleton → posterior weight update.")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--only", default="", help="Optional single-company filter for audit/export. Outcome skeletons/weight update remain sector-level.")
    ap.add_argument("--alpha", type=float, default=float(os.getenv("JB_DMA_ALPHA", "0.99") or "0.99"))
    ap.add_argument("--occam-ratio", type=float, default=float(os.getenv("JB_DMA_OCCAM_RATIO", "0.05") or "0.05"))
    ap.add_argument("--skip-audit", action="store_true")
    ap.add_argument("--audit-warn-only", action="store_true", help="Do not fail pipeline when audit reports issues; debugging only.")
    ap.add_argument("--skip-update", action="store_true", help="Create export/templates but skip posterior weight update.")
    ap.add_argument("--reset-history", action="store_true", help="Overwrite realized history skeleton files. Do not use after target_value has been filled.")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    field = normalize_field_name(args.field, "반도체")
    scripts = _script_dir(field)
    only = args.only.strip()

    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    previous_pythonpath = os.environ.get("PYTHONPATH", "")
    if str(SRC) not in previous_pythonpath.split(os.pathsep):
        os.environ["PYTHONPATH"] = str(SRC) + (os.pathsep + previous_pythonpath if previous_pythonpath else "")

    print("=" * 92)
    print(f"[post-agent-dma] started_at={datetime.now().isoformat(timespec='seconds')} field={field} only={only or 'ALL'}")
    print("[post-agent-dma] This step consumes existing compact Agent JSON outputs. It does not rerun Agents.")
    print("[post-agent-dma] target_value가 비어 있으면 posterior는 prior 상태를 유지합니다.")
    print("=" * 92)

    steps: list[tuple[str, list[str], bool]] = []
    if not args.skip_audit:
        audit_cmd = [sys.executable, str(scripts / "audit_compact_agent_outputs_30.py"), "--field", field]
        if only:
            audit_cmd += ["--only", only]
        steps.append(("audit", audit_cmd, bool(args.audit_warn_only)))

    export_cmd = [sys.executable, str(scripts / "export_jb_agent_signals_30.py"), "--field", field]
    if only:
        export_cmd += ["--only", only]
    steps.append(("signal-export", export_cmd, False))

    init_cmd = [sys.executable, str(scripts / "init_jb_dma_outcome_templates.py"), "--field", field]
    if args.reset_history:
        init_cmd.append("--reset-history")
    steps.append(("build-outcome-skeleton", init_cmd, False))

    if not args.skip_update:
        steps.append((
            "dma-weight-update",
            [sys.executable, str(scripts / "update_jb_dma_weights.py"), "--field", field, "--alpha", str(args.alpha), "--occam-ratio", str(args.occam_ratio)],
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

    base = ROOT / "data" / field / "_sector_common" / "evaluation"
    print("=" * 92)
    print("[post-agent-dma] 완료")
    print(f"[post-agent-dma] signal_export={base / 'agent_signal_export.csv'}")
    print(f"[post-agent-dma] agent_outcome_template={base / 'agent_outcome_history_template.csv'}")
    print(f"[post-agent-dma] agent_outcome_history={base / 'agent_outcome_history.csv'}")
    print(f"[post-agent-dma] affiliate_outcome_template={base / 'affiliate_outcome_history_template.csv'}")
    print(f"[post-agent-dma] affiliate_outcome_history={base / 'affiliate_outcome_history.csv'}")
    print(f"[post-agent-dma] dma_weights={base / 'dma_posterior_weights.json'}")
    print("=" * 92)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
