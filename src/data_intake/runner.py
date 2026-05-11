from __future__ import annotations

import argparse
import importlib
import json
import traceback
from datetime import datetime
from typing import Any, Sequence

from common.data_paths import company_agent_dir
from data_intake.tech_intake.runner import run_tech_intake

DEFAULT_AGENTS = ["macro", "market", "issue", "finance", "tech", "valuation"]


def _split_agents(value: str | None) -> list[str]:
    if not value:
        return DEFAULT_AGENTS[:]
    items: list[str] = []
    for chunk in value.replace(";", ",").split(","):
        item = chunk.strip().lower()
        if item:
            items.append(item)
    return items or DEFAULT_AGENTS[:]


def _call_optional_intake(agent: str, *, company_dir: str, company: str, continue_on_error: bool) -> dict[str, Any]:
    started = datetime.now()
    module_names = [
        f"data_intake.{agent}_intake.runner",
        f"data_intake.{agent}.runner",
    ]
    errors: list[str] = []

    for module_name in module_names:
        try:
            mod = importlib.import_module(module_name)
        except Exception as exc:
            errors.append(f"{module_name}: import failed: {exc}")
            continue

        for fn_name in (f"run_{agent}_intake", "run_intake", "run", "main"):
            fn = getattr(mod, fn_name, None)
            if not callable(fn):
                continue
            try:
                if fn_name == "main":
                    try:
                        fn(["--company-dir", company_dir, "--company", company])
                    except TypeError:
                        fn()
                else:
                    try:
                        fn(company_dir=company_dir, company=company)
                    except TypeError:
                        try:
                            fn(company, company_dir=company_dir)
                        except TypeError:
                            fn()
                return {
                    "agent": agent,
                    "status": "DONE",
                    "module": module_name,
                    "function": fn_name,
                    "started_at": started.isoformat(timespec="seconds"),
                    "ended_at": datetime.now().isoformat(timespec="seconds"),
                }
            except Exception as exc:
                tb = traceback.format_exc()
                errors.append(f"{module_name}.{fn_name}: {exc}\n{tb}")
                print(f"[Data Intake] {agent} intake error in {module_name}.{fn_name}: {exc}")
                print(tb)
                if not continue_on_error:
                    raise

    return {
        "agent": agent,
        "status": "SKIPPED_NO_INTAKE_RUNNER",
        "started_at": started.isoformat(timespec="seconds"),
        "ended_at": datetime.now().isoformat(timespec="seconds"),
        "errors": errors[-5:],
    }


def run_data_intake(
    *,
    company_dir: str,
    company: str,
    agents: list[str] | None = None,
    continue_on_error: bool = True,
    field: str = "반도체",
    tech_max_patents: int | None = None,
    tech_sleep_sec: float | None = None,
    tech_timeout: int | None = None,
    tech_force_fetch: bool = False,
    tech_skip_network: bool = False,
    tech_skip_agent: bool = False,
) -> dict[str, Any]:
    selected = agents or DEFAULT_AGENTS[:]
    print("=" * 88)
    print(f"Data Intake 실행: {company} / {company_dir}")
    print(f"대상 intake: {selected}")
    print("=" * 88)

    records: list[dict[str, Any]] = []
    for agent in selected:
        if agent == "valuation":
            print("\n[Data Intake] valuation intake 시작")
            try:
                from data_intake.valuation_intake.runner import run_valuation_intake

                records.append(
                    run_valuation_intake(
                        company_dir=company_dir,
                        company=company,
                        field=field,
                        skip_network=tech_skip_network,
                        force_fetch=tech_force_fetch,
                        continue_on_error=continue_on_error,
                    )
                )
            except Exception as exc:
                tb = traceback.format_exc()
                print(f"[Data Intake] valuation intake error: {exc}")
                print(tb)
                if not continue_on_error:
                    raise
                records.append({"agent": "valuation", "status": "FAILED_EXCEPTION", "error": str(exc), "traceback": tb})
            print("[Data Intake] valuation intake 완료")
        elif agent == "tech":
            print("\n[Data Intake] tech intake 시작")
            try:
                records.append(
                    run_tech_intake(
                        company_dir=company_dir,
                        company=company,
                        field=field,
                        max_patents=tech_max_patents,
                        sleep_sec=tech_sleep_sec,
                        timeout=tech_timeout,
                        force_fetch=tech_force_fetch,
                        skip_network=tech_skip_network,
                        skip_agent=tech_skip_agent,
                        continue_on_error=continue_on_error,
                    )
                )
            except Exception as exc:
                tb = traceback.format_exc()
                print(f"[Data Intake] tech intake error: {exc}")
                print(tb)
                if not continue_on_error:
                    raise
                records.append(
                    {
                        "agent": "tech",
                        "status": "FAILED_EXCEPTION",
                        "error": str(exc),
                        "traceback": tb,
                    }
                )
            print("[Data Intake] tech intake 완료")
        else:
            print(f"\n[Data Intake] {agent} intake 시작")
            records.append(_call_optional_intake(agent, company_dir=company_dir, company=company, continue_on_error=continue_on_error))
            print(f"[Data Intake] {agent} intake 완료")

    status = "OK"
    if any(str(r.get("status", "")).startswith("FAILED") or str(r.get("status", "")).startswith("WARN") for r in records):
        status = "PARTIAL"

    manifest = {
        "pipeline": "data_intake",
        "status": status,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "company_dir": company_dir,
        "company": company,
        "agents": records,
    }
    intake_dir = company_agent_dir(company_dir, "intake", create=True)
    path = intake_dir / "data_intake_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[Data Intake] manifest 저장: {path}")
    print(f"[Data Intake] status: {status}")
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run AlphaProve Data Intake before specialist agents.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--agents", default=",".join(DEFAULT_AGENTS))
    parser.add_argument("--stop-on-error", action="store_true")

    parser.add_argument("--tech-max-patents", type=int, default=None)
    parser.add_argument("--tech-sleep-sec", type=float, default=None)
    parser.add_argument("--tech-timeout", type=int, default=None)
    parser.add_argument("--tech-force-fetch", action="store_true")
    parser.add_argument("--tech-skip-network", action="store_true")
    parser.add_argument("--tech-skip-agent", action="store_true")

    # Compatibility aliases from earlier patches.
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--skip-agent", action="store_true")
    parser.add_argument("--force-fetch", action="store_true")

    args = parser.parse_args(argv)
    run_data_intake(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        agents=_split_agents(args.agents),
        continue_on_error=not args.stop_on_error,
        tech_max_patents=args.tech_max_patents,
        tech_sleep_sec=args.tech_sleep_sec,
        tech_timeout=args.tech_timeout,
        tech_force_fetch=args.tech_force_fetch or args.force_fetch,
        tech_skip_network=args.tech_skip_network or args.skip_network,
        tech_skip_agent=args.tech_skip_agent or args.skip_agent,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
