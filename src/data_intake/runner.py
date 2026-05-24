from __future__ import annotations

import argparse
import importlib
import json
import traceback
from datetime import datetime
from typing import Any, Sequence

from common.data_paths import company_agent_dir, normalize_field_name
from data_intake.tech_intake.runner import run_tech_intake

# -----------------------------------------------------------------------------
# AlphaProve unified Data Intake policy
# -----------------------------------------------------------------------------
# Finance / Macro / Tech / Valuation have explicit intake or pre-agent refresh
# layers. Market and Issue do not need a separate data_intake stage in the current
# team design:
#   - market_agent loads its own workbook through src/market_agent/data_loader.py
#     and then runs the agent directly.
#   - issue_agent loads optional Issue_Integration.xlsx if present, then falls
#     back to news/RSS/empty keyword data without requiring issue_intake.
#
# Therefore market/issue are intentionally excluded from DEFAULT_AGENTS and are
# treated as DIRECT_AGENT_ONLY when someone still passes them in --agents. Chair
# will run them through its normal market/issue nodes, not through data_intake.
# -----------------------------------------------------------------------------
DEFAULT_AGENTS = ["macro", "finance", "tech", "valuation"]
DIRECT_AGENT_ONLY_AGENTS = {"market", "issue"}
LEGACY_KNOWN_AGENTS = ["macro", "market", "issue", "finance", "tech", "valuation"]


def _split_agents(value: str | None) -> list[str]:
    if not value:
        return DEFAULT_AGENTS[:]
    items: list[str] = []
    for chunk in value.replace(";", ",").split(","):
        item = chunk.strip().lower().replace("_agent", "").replace("-agent", "")
        if item:
            items.append(item)
    return items or DEFAULT_AGENTS[:]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _direct_agent_only_record(agent: str) -> dict[str, Any]:
    message = (
        f"{agent}_agent는 별도 data_intake 단계 없이 직접 실행하는 구조입니다. "
        f"Chair 실행 시 {agent} 노드에서 python main.py {agent} 형태로 직접 실행됩니다."
    )
    return {
        "agent": agent,
        "status": "SKIPPED_DIRECT_AGENT_ONLY",
        "started_at": _now(),
        "ended_at": _now(),
        "reason": message,
        "direct_run_command_example": f'python main.py {agent} --company-dir <slug> --company "<회사명>"',
    }



def _network_skipped_record(agent: str, *, company_dir: str, company: str, field: str) -> dict[str, Any]:
    started = _now()
    return {
        "agent": agent,
        "status": "SKIPPED_NETWORK_DISABLED",
        "started_at": started,
        "ended_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "reason": f"data_intake가 --skip-network로 실행되어 {agent}_intake 네트워크 수집을 생략했습니다.",
    }



_COMPANY_STOCK_CODE = {
    "nepes": "033640",
    "hanmi": "042700",
    "hansol": "014680",
    "duksan": "317330",
    "ltc": "170920",
}


def _resolve_stock_code(company_dir: str, company: str | None = None) -> str | None:
    """Resolve stock code for finance_intake from slug/name/company.yaml."""
    raw_values = [str(company_dir or "").strip(), str(company or "").strip()]
    for raw in raw_values:
        key = raw.lower()
        if key in _COMPANY_STOCK_CODE:
            return _COMPANY_STOCK_CODE[key]
        if raw.isdigit() and len(raw) == 6:
            return raw

    try:
        from common.data_paths import company_config_path, company_slug
        try:
            slug = company_slug(company_dir or company or "")
        except Exception:
            slug = str(company_dir or "").strip().lower()
        if slug in _COMPANY_STOCK_CODE:
            return _COMPANY_STOCK_CODE[slug]
        cfg_path = company_config_path(slug, create_parent=False)
        if cfg_path.exists():
            try:
                import yaml  # type: ignore
                cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
            except UnicodeDecodeError:
                import yaml  # type: ignore
                cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8-sig")) or {}
            except Exception:
                cfg = {}
            stock_code = str(cfg.get("stock_code") or "").strip()
            if stock_code:
                return stock_code.zfill(6) if stock_code.isdigit() else stock_code
    except Exception:
        pass

    return None


def _run_finance_intake(
    *,
    company_dir: str,
    company: str,
    field: str,
    skip_network: bool,
    force_fetch: bool,
    continue_on_error: bool,
    mode: str = "all",
    years: list[int] | None = None,
) -> dict[str, Any]:
    """Run finance_intake with the CLI-required --mode/--stock arguments filled.

    finance_intake is network-heavy because it can collect DART financials,
    stock prices, KIND warnings and VKOSPI. When unified data_intake is called
    with --skip-network, this wrapper records a clear skipped manifest instead
    of invoking finance_intake without --mode and aborting argparse.
    """
    started = datetime.now()
    stock_code = _resolve_stock_code(company_dir, company)
    out_dir = company_agent_dir(company_dir, "finance", create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)

    if skip_network:
        record = {
            "agent": "finance",
            "status": "SKIPPED_NETWORK_DISABLED",
            "started_at": started.isoformat(timespec="seconds"),
            "ended_at": datetime.now().isoformat(timespec="seconds"),
            "company_dir": company_dir,
            "company": company,
            "field": field,
            "stock_code": stock_code,
            "reason": "data_intake가 --skip-network로 실행되어 DART/주가/KIND 기반 finance_intake를 호출하지 않았습니다. 기존 finance 산출물이 있으면 finance_agent가 직접 읽습니다.",
            "direct_command_example": f'python -m data_intake.finance_intake.runner --mode all --stock {stock_code or "종목코드"} --sector {field}',
        }
        path = out_dir / "finance_intake_manifest.json"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[Finance Intake] skip-network로 생략: {path}")
        return record

    if not stock_code:
        record = {
            "agent": "finance",
            "status": "FAILED_NO_STOCK_CODE",
            "started_at": started.isoformat(timespec="seconds"),
            "ended_at": datetime.now().isoformat(timespec="seconds"),
            "company_dir": company_dir,
            "company": company,
            "field": field,
            "error": "company.yaml 또는 기본 매핑에서 stock_code를 찾지 못했습니다.",
        }
        path = out_dir / "finance_intake_manifest.json"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        if not continue_on_error:
            raise ValueError(record["error"])
        return record

    try:
        from data_intake.finance_intake.runner import run_finance_intake

        return run_finance_intake(
            company_dir=company_dir,
            company=company,
            field=field,
            stock_code=stock_code,
            mode=mode,
            years=years or [2023, 2024, 2025],
            force_fetch=force_fetch,
            skip_network=False,
            continue_on_error=continue_on_error,
        )
    except Exception as exc:
        tb = traceback.format_exc()
        print(f"[Data Intake] finance intake error: {exc}")
        print(tb)
        if not continue_on_error:
            raise
        record = {
            "agent": "finance",
            "status": "FAILED_EXCEPTION",
            "started_at": started.isoformat(timespec="seconds"),
            "ended_at": datetime.now().isoformat(timespec="seconds"),
            "company_dir": company_dir,
            "company": company,
            "field": field,
            "stock_code": stock_code,
            "error": str(exc),
            "traceback": tb,
        }
        path = out_dir / "finance_intake_manifest.json"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        return record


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
    tech_kipris_plus_components: str | None = None,
    finance_mode: str = "all",
    finance_years: list[int] | None = None,
) -> dict[str, Any]:
    field = normalize_field_name(field)
    selected = agents or DEFAULT_AGENTS[:]
    selected = [str(a).strip().lower() for a in selected if str(a).strip()]

    print("=" * 88)
    print(f"Data Intake 실행: {company} / {company_dir}")
    print(f"대상 intake: {selected}")
    print(f"direct-agent-only: {sorted(DIRECT_AGENT_ONLY_AGENTS)}")
    print("=" * 88)

    records: list[dict[str, Any]] = []
    for agent in selected:
        if agent in DIRECT_AGENT_ONLY_AGENTS:
            print(f"\n[Data Intake] {agent} intake 생략 → {agent}_agent 직접 실행 대상")
            records.append(_direct_agent_only_record(agent))
            print(f"[Data Intake] {agent} intake 생략 완료")
            continue

        if agent == "macro" and tech_skip_network:
            print("\n[Data Intake] macro intake 생략 → --skip-network")
            records.append(_network_skipped_record("macro", company_dir=company_dir, company=company, field=field))
            print("[Data Intake] macro intake 생략 완료")
            continue

        if agent == "finance":
            print("\n[Data Intake] finance intake 시작")
            records.append(
                _run_finance_intake(
                    company_dir=company_dir,
                    company=company,
                    field=field,
                    skip_network=tech_skip_network,
                    force_fetch=tech_force_fetch,
                    continue_on_error=continue_on_error,
                    mode=finance_mode,
                    years=finance_years,
                )
            )
            print("[Data Intake] finance intake 완료")
        elif agent == "valuation":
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
                        kipris_plus_components=tech_kipris_plus_components,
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
        "field": field,
        "default_agents": DEFAULT_AGENTS,
        "direct_agent_only_agents": sorted(DIRECT_AGENT_ONLY_AGENTS),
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
    parser.add_argument(
        "--agents",
        default=",".join(DEFAULT_AGENTS),
        help=(
            "Comma-separated intake agents. Default excludes market/issue because "
            "those agents run directly without a separate data_intake stage. "
            f"Known legacy agents: {','.join(LEGACY_KNOWN_AGENTS)}"
        ),
    )
    parser.add_argument("--stop-on-error", action="store_true")
    parser.add_argument("--finance-mode", choices=["warning", "financial", "stock", "vkospi", "all"], default="all")
    parser.add_argument("--finance-years", type=int, nargs="+", default=[2023, 2024, 2025])

    parser.add_argument("--tech-max-patents", type=int, default=None)
    parser.add_argument("--tech-sleep-sec", type=float, default=None)
    parser.add_argument("--tech-timeout", type=int, default=None)
    parser.add_argument("--tech-force-fetch", action="store_true")
    parser.add_argument("--tech-skip-network", action="store_true")
    parser.add_argument("--tech-skip-agent", action="store_true")
    parser.add_argument(
        "--tech-kipris-plus-components",
        default=None,
        help="Tech KIPRIS Plus collectors: bibliographic,claims,citation,family or all",
    )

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
        tech_kipris_plus_components=args.tech_kipris_plus_components,
        finance_mode=args.finance_mode,
        finance_years=args.finance_years,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
