from __future__ import annotations

"""
JB Future Deal Screening AI 0→5 pipeline runner.

Purpose
-------
Runs only the deterministic/front-half project flow, in this exact order:

0. Deal Role & Business Opportunity Lens
1. JB Affiliate Router
2. Intake 11개
   - first: 10 specialist intakes
   - last : jb_business_intake
3. Specialist Agent 11개
   - first: 10 specialist agents
   - last : jb_business_agent
3c. Post-Agent DMA preparation
   - audit compact Agent outputs
   - export Agent signals
   - create outcome templates
   - update DMA posterior weights when realized history exists
4. First Auditor 4-Step bidirectional verification loop
5. Chair Agent final committee memo and dashboard handoff

Chair is optional through --with-chair or --end-at 5. Auditor is optional through --with-auditor/--with-chair or --end-at 4/5.
It is designed to be called through the existing CLI mapping:

    python main.py pipeline --field 반도체 --max-workers 3

or directly:

    python -m pipeline_runner --field 반도체 --max-workers 3

Design rules
------------
- Do not skip specialist intakes.
- Do not run jb_business_intake until the 10 upstream specialist intakes finish.
- Do not run jb_business_agent until the 10 upstream specialist agents finish.
- Treat any non-zero subprocess exit code as a hard failure unless
  --continue-on-error is explicitly supplied.
- Run First Auditor when the phase range includes 4-first-auditor, --with-auditor, or --with-chair is supplied.
- Run Chair when the phase range includes 5-chair or --with-chair is supplied.
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field as dataclass_field
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence

try:
    from common.stdio import configure_utf8_stdio
except Exception:  # pragma: no cover - runner must still work in reduced envs
    def configure_utf8_stdio() -> None:
        return None

configure_utf8_stdio()

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIELD = "반도체"


@dataclass(frozen=True)
class PipelineStep:
    phase: str
    name: str
    script: str
    check_script: str | None = None
    max_workers_kind: str | None = None  # None | "intake" | "agent" | "general"
    supports_only: bool = True
    check_supports_only: bool = True
    supports_skip_network: bool = False
    run_extra_args: tuple[str, ...] = dataclass_field(default_factory=tuple)
    check_extra_args: tuple[str, ...] = dataclass_field(default_factory=tuple)


SPECIALIST_INTAKE_STEPS: tuple[PipelineStep, ...] = (
    PipelineStep(
        phase="2a-specialist-intakes",
        name="finance_intake",
        script="run_finance_intake_30.py",
        check_script="check_finance_intake_30.py",
        supports_skip_network=True,
        check_extra_args=("--require-router",),
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="valuation_intake",
        script="run_valuation_intake_30.py",
        check_script="check_valuation_intake_30.py",
        max_workers_kind="intake",
        supports_skip_network=True,
        check_supports_only=False,
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="liquidity_intake",
        script="run_liquidity_intake_30.py",
        check_script="check_liquidity_intake_30.py",
        max_workers_kind="intake",
        supports_skip_network=True,
        check_supports_only=False,
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="market_intake",
        script="run_market_intake_30.py",
        check_script="check_market_intake_30.py",
        max_workers_kind="intake",
        supports_skip_network=True,
        check_supports_only=False,
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="macro_intake",
        script="run_macro_intake_30.py",
        check_script="check_macro_intake_30.py",
        max_workers_kind="intake",
        # The runner supports --only, but the current checker validates the full universe.
        check_supports_only=False,
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="risk_intake",
        script="run_risk_intake_30.py",
        check_script="check_risk_intake_30.py",
        max_workers_kind="intake",
        supports_skip_network=True,
        # The runner accepts repeated --only; the current checker validates the full universe.
        check_supports_only=False,
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="credit_collateral_intake",
        script="run_credit_collateral_intake_30.py",
        check_script="check_credit_collateral_intake_30.py",
        max_workers_kind="intake",
        supports_skip_network=True,
        check_supports_only=False,
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="customer_contract_intake",
        script="run_customer_contract_intake_30.py",
        check_script="check_customer_contract_intake_30.py",
        max_workers_kind="intake",
        supports_skip_network=True,
        check_supports_only=False,
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="facility_leasing_intake",
        script="run_facility_leasing_intake_30.py",
        check_script="check_facility_leasing_intake_30.py",
        max_workers_kind="intake",
        supports_skip_network=True,
        check_supports_only=False,
    ),
    PipelineStep(
        phase="2a-specialist-intakes",
        name="tech_intake",
        script="run_tech_intake_30.py",
        check_script="check_tech_intake_30.py",
        max_workers_kind="intake",
        supports_skip_network=True,
        check_supports_only=False,
        check_extra_args=("--require-csv-source",),
    ),
)

SPECIALIST_AGENT_STEPS: tuple[PipelineStep, ...] = (
    PipelineStep(
        phase="3a-specialist-agents",
        name="finance_agent",
        script="run_finance_agent_30.py",
        check_script="check_finance_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest",),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="valuation_agent",
        script="run_valuation_agent_30.py",
        check_script="check_valuation_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-valuation-intake"),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="liquidity_agent",
        script="run_liquidity_agent_30.py",
        check_script="check_liquidity_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-liquidity-intake"),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="market_agent",
        script="run_market_agent_30.py",
        check_script="check_market_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-market-intake"),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="macro_agent",
        script="run_macro_agent_30.py",
        check_script="check_macro_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-macro-intake"),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="risk_agent",
        script="run_risk_agent_30.py",
        check_script="check_risk_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-risk-intake"),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="credit_collateral_agent",
        script="run_credit_collateral_agent_30.py",
        check_script="check_credit_collateral_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-credit-collateral-intake"),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="customer_contract_agent",
        script="run_customer_contract_agent_30.py",
        check_script="check_customer_contract_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-customer-contract-intake"),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="facility_leasing_agent",
        script="run_facility_leasing_agent_30.py",
        check_script="check_facility_leasing_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-facility-leasing-intake"),
    ),
    PipelineStep(
        phase="3a-specialist-agents",
        name="tech_agent",
        script="run_tech_agent_30.py",
        check_script="check_tech_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        check_extra_args=("--require-input-manifest", "--require-tech-intake"),
    ),
)

PIPELINE_STEPS: tuple[PipelineStep, ...] = (
    PipelineStep(
        phase="0-deal-role",
        name="deal_role",
        script="run_deal_role_30.py",
        check_script="check_deal_role_30.py",
        supports_only=False,
        check_supports_only=False,
    ),
    PipelineStep(
        phase="1-jb-affiliate-router",
        name="jb_affiliate_router",
        script="run_jb_affiliate_router_30.py",
        check_script="check_jb_affiliate_router_30.py",
        supports_only=False,
        check_supports_only=False,
        run_extra_args=("--compat-copy-to-jb-business",),
    ),
    *SPECIALIST_INTAKE_STEPS,
    PipelineStep(
        phase="2b-jb-business-intake",
        name="jb_business_intake",
        script="run_jb_business_intake_30.py",
        check_script="check_jb_business_intake_30.py",
        max_workers_kind="intake",
        check_extra_args=("--require-router",),
    ),
    *SPECIALIST_AGENT_STEPS,
    PipelineStep(
        phase="3b-jb-business-agent",
        name="jb_business_agent",
        script="run_jb_business_agent_30.py",
        check_script="check_jb_business_agent_30.py",
        max_workers_kind="agent",
        check_supports_only=False,
        # Compact JB Business runner does not expose --strict.
        # Strict bridge validation belongs in the checker/Auditor stage, not in this runner CLI.
        run_extra_args=(),
    ),
    PipelineStep(
        phase="3c-post-agent-dma-prep",
        name="post_agent_dma_prep",
        script="run_post_agent_dma_prep.py",
        check_script=None,
        max_workers_kind=None,
        supports_only=True,
        check_supports_only=True,
    ),
    PipelineStep(
        phase="4-first-auditor",
        name="first_auditor",
        script="run_first_auditor_30.py",
        check_script="check_first_auditor_30.py",
        max_workers_kind=None,
        supports_only=True,
        check_supports_only=True,
    ),
    PipelineStep(
        phase="5-chair",
        name="chair",
        script="run_chair_30.py",
        check_script="check_chair_30.py",
        max_workers_kind=None,
        supports_only=True,
        check_supports_only=True,
    ),
)

STEP_BY_NAME = {step.name: step for step in PIPELINE_STEPS}
PHASE_ORDER = list(dict.fromkeys(step.phase for step in PIPELINE_STEPS))
STAGE_ALIASES = {
    "0": "0-deal-role",
    "1": "1-jb-affiliate-router",
    "2": "2a-specialist-intakes",
    "intakes": "2a-specialist-intakes",
    "2a": "2a-specialist-intakes",
    "2b": "2b-jb-business-intake",
    "3": "3a-specialist-agents",
    "agents": "3a-specialist-agents",
    "3a": "3a-specialist-agents",
    "3b": "3b-jb-business-agent",
    "3c": "3c-post-agent-dma-prep",
    "dma-prep": "3c-post-agent-dma-prep",
    "post-agent-dma": "3c-post-agent-dma-prep",
    "4": "4-first-auditor",
    "auditor": "4-first-auditor",
    "first-auditor": "4-first-auditor",
    "5": "5-chair",
    "chair": "5-chair",
}


def _script_dir(field_name: str) -> Path:
    return PROJECT_ROOT / "data" / field_name / "_sector_common" / "scripts"


def _fallback_script_paths(field_name: str, script: str) -> list[Path]:
    return [
        PROJECT_ROOT / "data" / field_name / "_sector_common" / "scripts" / script,
        PROJECT_ROOT / "data" / field_name / "scripts" / script,
        PROJECT_ROOT / "scripts" / script,
    ]


def _resolve_script(field_name: str, script: str) -> Path:
    candidates = _fallback_script_paths(field_name, script)
    for path in candidates:
        if path.exists():
            return path
    joined = "\n  - ".join(str(p) for p in candidates)
    raise FileNotFoundError(f"script not found: {script}\n  - {joined}")


def _normalize_stage(value: str | None, default: str) -> str:
    if not value:
        return default
    raw = value.strip()
    return STAGE_ALIASES.get(raw, raw)


def _selected_steps(start_at: str, end_at: str, only_steps: str | None) -> list[PipelineStep]:
    if only_steps:
        selected: list[PipelineStep] = []
        for name in [x.strip() for x in only_steps.replace(";", ",").split(",") if x.strip()]:
            if name not in STEP_BY_NAME:
                raise ValueError(f"unknown step in --steps: {name}. Available: {', '.join(STEP_BY_NAME)}")
            selected.append(STEP_BY_NAME[name])
        return selected

    start = _normalize_stage(start_at, PHASE_ORDER[0])
    end = _normalize_stage(end_at, PHASE_ORDER[-1])
    if start not in PHASE_ORDER:
        raise ValueError(f"unknown --start-at phase: {start}. Available: {', '.join(PHASE_ORDER)}")
    if end not in PHASE_ORDER:
        raise ValueError(f"unknown --end-at phase: {end}. Available: {', '.join(PHASE_ORDER)}")
    start_idx = PHASE_ORDER.index(start)
    end_idx = PHASE_ORDER.index(end)
    if start_idx > end_idx:
        raise ValueError(f"--start-at must be before --end-at: {start} > {end}")
    allowed = set(PHASE_ORDER[start_idx : end_idx + 1])
    return [step for step in PIPELINE_STEPS if step.phase in allowed]


def _append_workers(args: list[str], step: PipelineStep, intake_workers: int, agent_workers: int, max_workers: int) -> None:
    if step.max_workers_kind is None:
        return
    workers = max_workers
    if step.max_workers_kind == "intake":
        workers = intake_workers
    elif step.max_workers_kind == "agent":
        workers = agent_workers
    args.extend(["--max-workers", str(max(1, workers))])


def _build_args(
    *,
    step: PipelineStep,
    field_name: str,
    only: str | None,
    intake_workers: int,
    agent_workers: int,
    max_workers: int,
    skip_network: bool,
    is_check: bool,
) -> tuple[list[str], str | None]:
    args = ["--field", field_name]
    skip_reason: str | None = None

    if only:
        if is_check and not step.check_supports_only:
            skip_reason = f"check script for {step.name} does not support --only safely"
        elif (not is_check) and not step.supports_only:
            # Deal Role / Router are universe-level. Running them for all 30 keeps upstream context complete.
            pass
        else:
            args.extend(["--only", only])

    if not is_check:
        _append_workers(args, step, intake_workers, agent_workers, max_workers)
        if skip_network and step.supports_skip_network:
            args.append("--skip-network")
        args.extend(step.run_extra_args)
    else:
        args.extend(step.check_extra_args)

    return args, skip_reason


def _format_cmd(cmd: Sequence[str]) -> str:
    rendered: list[str] = []
    for token in cmd:
        if any(ch.isspace() for ch in token) or any(ch in token for ch in ['"', "'"]):
            rendered.append('"' + token.replace('"', '\\"') + '"')
        else:
            rendered.append(token)
    return " ".join(rendered)


def _run_subprocess(cmd: list[str], dry_run: bool) -> int:
    print("[jb-0-3] " + _format_cmd(cmd), flush=True)
    if dry_run:
        return 0
    completed = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    return int(completed.returncode or 0)


def _intake_name_from_step(step: PipelineStep) -> str | None:
    if not step.name.endswith("_intake"):
        return None
    return step.name[: -len("_intake")]


def _run_intake_backfill(
    *,
    field_name: str,
    step: PipelineStep,
    only: str | None,
    legacy_zip: str,
    strict: bool,
    backup: bool,
    include_large_tech_raw: bool,
    no_copy_missing_files: bool,
    no_append_legacy_rows: bool,
    dry_run: bool,
) -> tuple[int, str, float]:
    intake_name = _intake_name_from_step(step)
    if not intake_name:
        return 0, "", 0.0
    script_path = _resolve_script(field_name, "backfill_intake_gaps_from_legacy.py")
    args = ["--field", field_name, "--intakes", intake_name]
    if only and step.supports_only:
        args.extend(["--only", only])
    if legacy_zip:
        args.extend(["--legacy-zip", legacy_zip])
    if strict:
        args.append("--strict")
    if backup:
        args.append("--backup")
    if include_large_tech_raw:
        args.append("--include-large-tech-raw")
    if no_copy_missing_files:
        args.append("--no-copy-missing-files")
    if no_append_legacy_rows:
        args.append("--no-append-legacy-rows")
    if dry_run:
        args.append("--dry-run")
    cmd = [sys.executable, str(script_path), *args]
    t0 = time.perf_counter()
    rc = _run_subprocess(cmd, dry_run=False)
    elapsed = round(time.perf_counter() - t0, 3)
    script_display = str(script_path.relative_to(PROJECT_ROOT) if script_path.is_relative_to(PROJECT_ROOT) else script_path)
    return rc, script_display, elapsed


def _write_summary(
    field_name: str,
    rows: list[dict[str, object]],
    started_perf: float,
    status: str,
    started_wall: datetime | None = None,
) -> Path:
    out_dir = PROJECT_ROOT / "data" / field_name / "_sector_common" / "pipeline"
    out_dir.mkdir(parents=True, exist_ok=True)
    finished_wall = datetime.now()
    payload = {
        "pipeline": "jb_0_to_4_pipeline",
        "status": status,
        "started_at": (started_wall or finished_wall).isoformat(timespec="seconds"),
        "finished_at": finished_wall.isoformat(timespec="seconds"),
        "elapsed_sec": round(time.perf_counter() - started_perf, 3),
        "rows": rows,
    }
    json_path = out_dir / "jb_0_to_4_pipeline_run_summary.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    csv_path = out_dir / "jb_0_to_4_pipeline_run_summary.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["kind", "phase", "step", "script", "returncode", "status", "elapsed_sec", "skip_reason"],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in writer.fieldnames})
    return json_path


def _print_plan(steps: Iterable[PipelineStep]) -> None:
    print("=" * 92)
    print("JB Future Deal Screening AI 0→4 Pipeline Plan")
    print("0. Deal Role → 1. JB Affiliate Router → 2. 10 Intakes → JB Business Intake → 3. 10 Agents → JB Business Agent → 3c. DMA prep → 4. First Auditor")
    print("First Auditor runs when phase range includes 4 or --with-auditor/--with-chair is supplied; Chair runs when phase range includes 5 or --with-chair is supplied.")
    print("Optional: --backfill-intake-gaps runs embedded legacy-intake-cache missing-value backfill after each Intake and before its check.")
    print("=" * 92)
    last_phase = None
    for idx, step in enumerate(steps, start=1):
        if step.phase != last_phase:
            print(f"\n[{step.phase}]")
            last_phase = step.phase
        print(f"  {idx:02d}. {step.name}  ({step.script})")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run JB 0→4 pipeline: Deal Role → Router → 11 Intakes → 11 Specialist Agents → optional First Auditor. Chair excluded."
    )
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--only", default="", help="Optional company/company_dir/ticker filter for stages that support it.")
    parser.add_argument("--max-workers", type=int, default=int(os.getenv("JB_PIPELINE_MAX_WORKERS", "3") or "3"))
    parser.add_argument("--intake-workers", type=int, default=0, help="Override intake max-workers. Default: --max-workers")
    parser.add_argument("--agent-workers", type=int, default=0, help="Override agent max-workers. Default: --max-workers")
    parser.add_argument("--skip-network", action="store_true", help="Pass --skip-network to intake steps that support it.")
    parser.add_argument("--backfill-intake-gaps", action="store_true", help="After each intake run, fill missing current intake values/files from the embedded legacy intake cache before running the check.")
    parser.add_argument("--legacy-zip", default="", help="Optional external legacy project ZIP. If omitted, the embedded intake cache in data/<field>/_sector_common/intake_backfill_cache is used.")
    parser.add_argument("--backfill-strict", action="store_true", help="Fail the pipeline if the legacy backfill script cannot find the ZIP or encounters merge errors.")
    parser.add_argument("--backfill-backup", action="store_true", help="Create _legacy_backfill_backup files before modifying existing intake CSV/JSON files.")
    parser.add_argument("--include-large-tech-raw", action="store_true", help="Allow missing large top-level KIPRIS raw Tech CSVs to be copied from the legacy ZIP.")
    parser.add_argument("--backfill-no-copy-missing-files", action="store_true", help="Do not copy missing legacy intake files; only merge existing current files.")
    parser.add_argument("--backfill-no-append-legacy-rows", action="store_true", help="Do not append legacy CSV rows absent from current CSVs during backfill.")
    parser.add_argument("--agent-only", action="store_true", help="Shortcut: reuse existing Intake and run only 3a specialist agents through 3b JB Business Agent and 3c post-Agent DMA prep.")
    parser.add_argument("--with-auditor", action="store_true", help="Extend the selected range through 4-first-auditor after post-Agent DMA prep.")
    parser.add_argument("--with-chair", action="store_true", help="Extend the selected range through 5-chair. This includes First Auditor before Chair.")
    parser.add_argument("--post-agent-audit-warn-only", action="store_true", help="Do not fail 3c post-Agent DMA prep when compact output audit reports non-fatal quality issues.")
    parser.add_argument("--compact-agent-output", action="store_true", default=os.getenv("JB_AGENT_COMPACT_OUTPUT_ONLY", "1") == "1", help="Set JB_AGENT_COMPACT_OUTPUT_ONLY=1 for compact one-file Agent output mode.")
    parser.add_argument("--start-at", default=os.getenv("JB_PIPELINE_START_AT", "0"), help=f"Start phase. Available: {', '.join(PHASE_ORDER)}")
    parser.add_argument("--end-at", default="3c", help=f"End phase. Available: {', '.join(PHASE_ORDER)}")
    parser.add_argument("--steps", default="", help="Comma-separated exact step names to run instead of phase range.")
    parser.add_argument("--no-check", action="store_true", help="Do not run check scripts after each step.")
    parser.add_argument("--continue-on-error", action="store_true", help="Continue after a failed run/check and report failures at the end.")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing them.")
    parser.add_argument("--plan", action="store_true", help="Print the pipeline plan and exit.")
    args = parser.parse_args(argv)

    if getattr(args, "agent_only", False):
        args.start_at = "3a"
        args.end_at = "3c"
    if getattr(args, "with_chair", False):
        # Chair depends on First Auditor, so extending to 5 includes 4 and 5.
        if not getattr(args, "steps", ""):
            args.end_at = "5"
    elif getattr(args, "with_auditor", False):
        # Keep user-specified start-at, but extend to Auditor unless an exact --steps selection is supplied.
        if not getattr(args, "steps", ""):
            args.end_at = "4"
    if getattr(args, "compact_agent_output", False):
        os.environ["JB_AGENT_COMPACT_OUTPUT_ONLY"] = "1"

    field_name = args.field
    only = args.only.strip() or None
    max_workers = max(1, int(args.max_workers or 1))
    intake_workers = max(1, int(args.intake_workers or max_workers))
    agent_workers = max(1, int(args.agent_workers or max_workers))

    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("PARALLEL_LLM_PROVIDER", "gemini")
    os.environ.setdefault("AUDITOR_PROVIDER", "gemini")
    os.environ.setdefault("AUDITOR_LLM_PROVIDER", "gemini")
    os.environ.setdefault("GEMINI_AUDITOR_MODEL", "gemini-3.1-flash-lite")
    os.environ.setdefault("AUDITOR_GEMINI_MODEL", "gemini-3.1-flash-lite")
    os.environ.setdefault("AUDITOR_LLM_MODEL", "gemini-3.1-flash-lite")
    os.environ.setdefault("CHAIR_LLM_PROVIDER", "nvidia")
    os.environ.setdefault("CHAIR_LLM_BASE_URL", "https://integrate.api.nvidia.com/v1")
    os.environ.setdefault("CHAIR_LLM_MODEL", "deepseek-ai/deepseek-v4-pro")
    os.environ.setdefault("JB_BUSINESS_STRICT_ACTUAL_BRIDGE", "1")
    src_dir = PROJECT_ROOT / "src"
    previous_pythonpath = os.environ.get("PYTHONPATH", "")
    if str(src_dir) not in previous_pythonpath.split(os.pathsep):
        os.environ["PYTHONPATH"] = str(src_dir) + (os.pathsep + previous_pythonpath if previous_pythonpath else "")

    try:
        steps = _selected_steps(args.start_at, args.end_at, args.steps or None)
    except ValueError as exc:
        print(f"[jb-0-3][ERROR] {exc}", file=sys.stderr)
        return 2

    _print_plan(steps)
    if args.plan:
        return 0

    if only:
        print("\n[jb-0-3] --only was supplied.")
        print("[jb-0-3] Note: deal_role and jb_affiliate_router are universe-level scripts, so they run all 30 if selected.")

    if args.backfill_intake_gaps:
        print("\n[jb-0-3] Intake legacy backfill is enabled.")
        print("[jb-0-3] Backfill runs after each intake and before its check; non-empty latest values are never overwritten.")
        if args.legacy_zip:
            print(f"[jb-0-3] legacy_zip={args.legacy_zip}")
        else:
            print("[jb-0-3] legacy source auto-detect mode: embedded intake cache first, then project root / legacy folder / Downloads.")

    rows: list[dict[str, object]] = []
    failures = 0
    started_at = time.perf_counter()
    started_wall = datetime.now()

    for step in steps:
        run_path: Path
        try:
            run_path = _resolve_script(field_name, step.script)
        except FileNotFoundError as exc:
            failures += 1
            row = {
                "kind": "run",
                "phase": step.phase,
                "step": step.name,
                "script": step.script,
                "returncode": 127,
                "status": "missing_script",
                "elapsed_sec": 0.0,
                "skip_reason": str(exc),
            }
            rows.append(row)
            print(f"[jb-0-3][ERROR] {exc}", file=sys.stderr)
            if not args.continue_on_error:
                summary_path = _write_summary(field_name, rows, started_at, "FAILED", started_wall)
                print(f"[jb-0-3] summary: {summary_path}")
                return 127
            continue

        run_args, _ = _build_args(
            step=step,
            field_name=field_name,
            only=only,
            intake_workers=intake_workers,
            agent_workers=agent_workers,
            max_workers=max_workers,
            skip_network=args.skip_network,
            is_check=False,
        )
        if step.name == "post_agent_dma_prep" and args.post_agent_audit_warn_only:
            run_args.append("--audit-warn-only")
        cmd = [sys.executable, str(run_path), *run_args]
        t0 = time.perf_counter()
        rc = _run_subprocess(cmd, args.dry_run)
        elapsed = round(time.perf_counter() - t0, 3)
        rows.append(
            {
                "kind": "run",
                "phase": step.phase,
                "step": step.name,
                "script": str(run_path.relative_to(PROJECT_ROOT) if run_path.is_relative_to(PROJECT_ROOT) else run_path),
                "returncode": rc,
                "status": "pass" if rc == 0 else "fail",
                "elapsed_sec": elapsed,
                "skip_reason": "",
            }
        )
        if rc != 0:
            failures += 1
            print(f"[jb-0-3][FAIL] run step failed: {step.name} rc={rc}", file=sys.stderr)
            if not args.continue_on_error:
                summary_path = _write_summary(field_name, rows, started_at, "FAILED", started_wall)
                print(f"[jb-0-3] summary: {summary_path}")
                return rc or 1

        if args.backfill_intake_gaps and _intake_name_from_step(step):
            try:
                backfill_rc, backfill_script, backfill_elapsed = _run_intake_backfill(
                    field_name=field_name,
                    step=step,
                    only=only,
                    legacy_zip=args.legacy_zip.strip(),
                    strict=bool(args.backfill_strict),
                    backup=bool(args.backfill_backup),
                    include_large_tech_raw=bool(args.include_large_tech_raw),
                    no_copy_missing_files=bool(args.backfill_no_copy_missing_files),
                    no_append_legacy_rows=bool(args.backfill_no_append_legacy_rows),
                    dry_run=bool(args.dry_run),
                )
            except FileNotFoundError as exc:
                backfill_rc, backfill_script, backfill_elapsed = 127, "backfill_intake_gaps_from_legacy.py", 0.0
                print(f"[jb-0-3][ERROR] {exc}", file=sys.stderr)
            rows.append(
                {
                    "kind": "backfill",
                    "phase": step.phase,
                    "step": step.name,
                    "script": backfill_script,
                    "returncode": backfill_rc,
                    "status": "pass" if backfill_rc == 0 else "fail",
                    "elapsed_sec": backfill_elapsed,
                    "skip_reason": "",
                }
            )
            if backfill_rc != 0:
                failures += 1
                print(f"[jb-0-3][FAIL] intake backfill failed: {step.name} rc={backfill_rc}", file=sys.stderr)
                if not args.continue_on_error:
                    summary_path = _write_summary(field_name, rows, started_at, "FAILED", started_wall)
                    print(f"[jb-0-3] summary: {summary_path}")
                    return backfill_rc or 1

        if args.no_check or not step.check_script:
            continue

        check_args, skip_reason = _build_args(
            step=step,
            field_name=field_name,
            only=only,
            intake_workers=intake_workers,
            agent_workers=agent_workers,
            max_workers=max_workers,
            skip_network=args.skip_network,
            is_check=True,
        )
        if skip_reason:
            rows.append(
                {
                    "kind": "check",
                    "phase": step.phase,
                    "step": step.name,
                    "script": step.check_script,
                    "returncode": 0,
                    "status": "skipped",
                    "elapsed_sec": 0.0,
                    "skip_reason": skip_reason,
                }
            )
            print(f"[jb-0-3][CHECK-SKIP] {step.name}: {skip_reason}")
            continue

        try:
            check_path = _resolve_script(field_name, step.check_script)
        except FileNotFoundError as exc:
            failures += 1
            rows.append(
                {
                    "kind": "check",
                    "phase": step.phase,
                    "step": step.name,
                    "script": step.check_script,
                    "returncode": 127,
                    "status": "missing_script",
                    "elapsed_sec": 0.0,
                    "skip_reason": str(exc),
                }
            )
            print(f"[jb-0-3][ERROR] {exc}", file=sys.stderr)
            if not args.continue_on_error:
                summary_path = _write_summary(field_name, rows, started_at, "FAILED", started_wall)
                print(f"[jb-0-3] summary: {summary_path}")
                return 127
            continue

        check_cmd = [sys.executable, str(check_path), *check_args]
        t1 = time.perf_counter()
        check_rc = _run_subprocess(check_cmd, args.dry_run)
        check_elapsed = round(time.perf_counter() - t1, 3)
        rows.append(
            {
                "kind": "check",
                "phase": step.phase,
                "step": step.name,
                "script": str(check_path.relative_to(PROJECT_ROOT) if check_path.is_relative_to(PROJECT_ROOT) else check_path),
                "returncode": check_rc,
                "status": "pass" if check_rc == 0 else "fail",
                "elapsed_sec": check_elapsed,
                "skip_reason": "",
            }
        )
        if check_rc != 0:
            failures += 1
            print(f"[jb-0-3][FAIL] check step failed: {step.name} rc={check_rc}", file=sys.stderr)
            if not args.continue_on_error:
                summary_path = _write_summary(field_name, rows, started_at, "FAILED", started_wall)
                print(f"[jb-0-3] summary: {summary_path}")
                return check_rc or 1

    status = "PASS" if failures == 0 else "FAILED"
    summary_path = _write_summary(field_name, rows, started_at, status, started_wall)
    print("=" * 92)
    print(f"[jb-0-3] 완료 status={status} failures={failures} dry_run={args.dry_run}")
    print(f"[jb-0-3] summary: {summary_path}")
    print("=" * 92)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
