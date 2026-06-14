from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from common.data_paths import (
    KNOWN_COMPANY_DIRS,
    company_name,
    company_slug,
    decode_escaped_unicode,
    normalize_field_name,
    rel_project_path,
)
from common.jb_agent_signal_formulas import (
    build_jb_business_outputs,
    build_specialist_output,
    collect_sources,
    extract_label,
    extract_signal,
    sanitize_no_null,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FIELD = "반도체"
UPSTREAM_AGENTS_FOR_JB = [
    "finance", "valuation", "liquidity", "market", "macro", "risk",
    "credit_collateral", "customer_contract", "facility_leasing", "tech",
]
ALL_COMPACT_AGENTS = UPSTREAM_AGENTS_FOR_JB + ["jb_business"]


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cleaned = sanitize_no_null(payload)
    path.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_json(path: Path) -> Any:
    for enc in ("utf-8", "utf-8-sig", "cp949", "euc-kr"):
        try:
            return json.loads(path.read_text(encoding=enc))
        except Exception:
            continue
    return None


def _safe_name(value: Any) -> str:
    text = decode_escaped_unicode(str(value or "")).strip().strip('"').strip("'")
    text = re.sub(r'[\\/:*?"<>|]+', "_", text)
    return text or "company"


def company_root(field: str, company: str) -> Path:
    field = normalize_field_name(field, DEFAULT_FIELD)
    display = company_name(company)
    candidates = [PROJECT_ROOT / "data" / field / display]
    slug = company_slug(company, default=display)
    candidates.append(PROJECT_ROOT / "data" / field / slug)
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


def compact_output_path(field: str, company: str, agent: str) -> Path:
    display = company_name(company)
    return company_root(field, company) / agent / f"{display}_{agent}.json"


def jb_bridge_output_path(field: str, company: str) -> Path:
    display = company_name(company)
    return company_root(field, company) / "jb_business" / f"{display}_jb_business_bridge.json"


def _find_ticker(root: Path, company: str) -> str:
    # Prefer compact or intake JSON ticker. Keep empty string if unavailable.
    for p in list(root.rglob("*.json"))[:300]:
        name = p.name.lower()
        if "agent_packet" in name or p.stat().st_size > 5_000_000:
            continue
        obj = _read_json(p)
        if isinstance(obj, dict):
            comp = obj.get("company") if isinstance(obj.get("company"), dict) else {}
            for key in ("ticker", "stock_code", "종목코드"):
                val = comp.get(key) or obj.get(key)
                if val not in (None, "", "확인 필요"):
                    return str(val).strip()
    return ""


def run_one_agent(agent: str, company: str, field: str = DEFAULT_FIELD) -> Path:
    field = normalize_field_name(field, DEFAULT_FIELD)
    display = company_name(company)
    root = company_root(field, company)
    ticker = _find_ticker(root, display)

    if agent == "jb_business":
        jb_sources = collect_sources(root / "jb_business")
        upstream: dict[str, dict[str, Any]] = {}
        for a in UPSTREAM_AGENTS_FOR_JB:
            p = compact_output_path(field, display, a)
            obj = _read_json(p) if p.exists() else None
            upstream[a] = {
                "exists": isinstance(obj, dict),
                "path": rel_project_path(p) if p.exists() else rel_project_path(p),
                "json": obj if isinstance(obj, dict) else {},
                "domain_label": extract_label(obj) if isinstance(obj, dict) else "insufficient",
                "domain_signal": extract_signal(obj) if isinstance(obj, dict) else 0.0,
            }
        output, bridge = build_jb_business_outputs(display, ticker, field, jb_sources, upstream)
        out_path = compact_output_path(field, display, "jb_business")
        bridge_path = jb_bridge_output_path(field, display)
        _write_json(out_path, output)
        _write_json(bridge_path, bridge)
        print(f"[jb_business] compact output 저장: {out_path}")
        print(f"[jb_business] bridge output 저장: {bridge_path}")
        return out_path

    agent_dir = root / agent
    sources = collect_sources(agent_dir)
    output = build_specialist_output(agent, display, ticker, field, sources)
    out_path = compact_output_path(field, display, agent)
    _write_json(out_path, output)
    print(f"[{agent}] compact output 저장: {out_path}")
    return out_path


def check_one_agent(agent: str, company: str, field: str = DEFAULT_FIELD) -> tuple[bool, str]:
    p = compact_output_path(field, company, agent)
    if not p.exists():
        return False, f"missing compact output: {p}"
    obj = _read_json(p)
    if not isinstance(obj, dict):
        return False, f"invalid json: {p}"
    forbidden = [k for k in ("schema_version", "runtime") if k in obj]
    if forbidden:
        return False, f"forbidden keys remain: {forbidden}"
    if obj.get("agent") != agent:
        return False, f"agent mismatch: {obj.get('agent')} != {agent}"
    if not isinstance(obj.get("domain_signal"), (int, float)):
        return False, "domain_signal must be numeric"
    if obj.get("domain_label") not in {"positive", "neutral", "caution", "critical", "insufficient"}:
        return False, f"invalid domain_label: {obj.get('domain_label')}"
    text = json.dumps(obj, ensure_ascii=False)
    if "null" in text:
        return False, "JSON contains null"
    forbidden_text = ["schema_version", "runtime", "method_references", "references", "paper_basis", "domain_signal_meaning", "formula_catalog_file", "N/A", "numeric_or_mentions", "KRW_or_ratio", "count_or_ratio"]
    for bad in forbidden_text:
        if bad in text:
            return False, f"forbidden placeholder/reference remains: {bad}"
    bad_phrase_bits = ["방향 신호 산정", "관찰치", "data/", "원천 텍스트", "DMA 평균", "domain_signal "]
    for section in ("key_findings", "key_risks"):
        for line in obj.get(section, []) if isinstance(obj.get(section), list) else []:
            if any(bit in str(line) for bit in bad_phrase_bits):
                return False, f"non-interpretive phrase remains in {section}: {line}"
    for m in obj.get("metric_snapshots", []) if isinstance(obj.get("metric_snapshots"), list) else []:
        unit = str(m.get("unit", "")).strip()
        if unit in {"", "ratio", "numeric_or_mentions", "KRW_or_ratio", "count_or_ratio"}:
            return False, f"bad or missing unit: {m.get('name')} unit={unit}"
    if agent == "jb_business":
        bp = jb_bridge_output_path(field, company)
        if not bp.exists():
            return False, f"missing JB bridge output: {bp}"
    return True, str(p)


def companies_from_args(only: str | None) -> list[str]:
    return [company_name(only)] if only else [company_name(x) for x in KNOWN_COMPANY_DIRS]


def run_agent_30_main(agent: str, argv: list[str] | None = None) -> int:
    pa = argparse.ArgumentParser()
    pa.add_argument("--field", default=DEFAULT_FIELD)
    pa.add_argument("--only", default="")
    pa.add_argument("--max-workers", type=int, default=1)
    # Backward-compatible ignored flags: prevent pipeline argument mismatch.
    pa.add_argument("--strict", action="store_true")
    pa.add_argument("--compact-agent-output", action="store_true")
    args, _ = pa.parse_known_args(argv)
    comps = companies_from_args(args.only.strip() or None)
    fails = 0
    for c in comps:
        try:
            run_one_agent(agent, c, args.field)
        except Exception as exc:
            fails += 1
            print(f"[{agent}][FAIL] {c}: {exc}", file=sys.stderr)
    print(f"[{agent}] 완료: pass_count={len(comps)-fails} fail_count={fails}")
    return 0 if fails == 0 else 1


def check_agent_30_main(agent: str, argv: list[str] | None = None) -> int:
    pa = argparse.ArgumentParser()
    pa.add_argument("--field", default=DEFAULT_FIELD)
    pa.add_argument("--only", default="")
    pa.add_argument("--require-input-manifest", action="store_true")
    for flag in ["valuation", "liquidity", "market", "macro", "risk", "credit-collateral", "customer-contract", "facility-leasing", "tech"]:
        pa.add_argument(f"--require-{flag}-intake", action="store_true")
    args, _ = pa.parse_known_args(argv)
    comps = companies_from_args(args.only.strip() or None)
    fails = 0
    for c in comps:
        ok, msg = check_one_agent(agent, c, args.field)
        print(f"[{agent}][CHECK] {c}: {'PASS' if ok else 'FAIL'} {msg}")
        fails += 0 if ok else 1
    print(f"[{agent} check] 완료: pass_count={len(comps)-fails} fail_count={fails}")
    return 0 if fails == 0 else 1


def run_all_compact_agents(argv: list[str] | None = None) -> int:
    pa = argparse.ArgumentParser()
    pa.add_argument("--field", default=DEFAULT_FIELD)
    pa.add_argument("--only", default="")
    pa.add_argument("--max-workers", type=int, default=1)
    args, _ = pa.parse_known_args(argv)
    rc = 0
    for agent in ALL_COMPACT_AGENTS:
        step_rc = run_agent_30_main(agent, ["--field", args.field, "--only", args.only, "--max-workers", str(args.max_workers)])
        rc = rc or step_rc
    return rc


# =============================================================================
# JB-DMA v5 date_cut_off CLI overrides
# =============================================================================
# run_*_agent_30.py imports run_agent_30_main from this module.  The definitions
# below override the earlier versions and add --date-cut-off for all 11 agents.

from common.jb_date_cutoff import apply_date_cutoff_env as _v5_apply_date_cutoff_env


def _v5_add_date_cutoff_args(pa: argparse.ArgumentParser) -> None:
    pa.add_argument("--as-of-date", default="", help="Signal/as_of date for historical backtest.")
    pa.add_argument("--date-cut-off", default="", help="Official backtest cutoff: last source date visible to Agent.")
    pa.add_argument("--data-cut-off", default="", help="Legacy alias for --date-cut-off.")


def run_agent_30_main(agent: str, argv: list[str] | None = None) -> int:  # type: ignore[override]
    pa = argparse.ArgumentParser()
    pa.add_argument("--field", default=DEFAULT_FIELD)
    pa.add_argument("--only", default="")
    pa.add_argument("--max-workers", type=int, default=1)
    _v5_add_date_cutoff_args(pa)
    pa.add_argument("--strict", action="store_true")
    pa.add_argument("--compact-agent-output", action="store_true")
    args, _ = pa.parse_known_args(argv)
    date_cut_off = (args.date_cut_off or args.data_cut_off or args.as_of_date or "").strip()
    if date_cut_off or args.as_of_date:
        _v5_apply_date_cutoff_env(date_cut_off, as_of_date=args.as_of_date, agent=agent)
        print(f"[{agent}] date_cut_off={date_cut_off or args.as_of_date} as_of_date={args.as_of_date or date_cut_off}")
    comps = companies_from_args(args.only.strip() or None)
    fails = 0
    for c in comps:
        try:
            run_one_agent(agent, c, args.field)
        except Exception as exc:
            fails += 1
            print(f"[{agent}][FAIL] {c}: {exc}", file=sys.stderr)
    print(f"[{agent}] 완료: pass_count={len(comps)-fails} fail_count={fails}")
    return 0 if fails == 0 else 1


def run_all_compact_agents(argv: list[str] | None = None) -> int:  # type: ignore[override]
    pa = argparse.ArgumentParser()
    pa.add_argument("--field", default=DEFAULT_FIELD)
    pa.add_argument("--only", default="")
    pa.add_argument("--max-workers", type=int, default=1)
    _v5_add_date_cutoff_args(pa)
    args, _ = pa.parse_known_args(argv)
    date_cut_off = (args.date_cut_off or args.data_cut_off or args.as_of_date or "").strip()
    if date_cut_off or args.as_of_date:
        _v5_apply_date_cutoff_env(date_cut_off, as_of_date=args.as_of_date)
        print(f"[compact-agents] date_cut_off={date_cut_off or args.as_of_date} as_of_date={args.as_of_date or date_cut_off}")
    rc = 0
    for agent in ALL_COMPACT_AGENTS:
        step_args = ["--field", args.field, "--only", args.only, "--max-workers", str(args.max_workers)]
        if args.as_of_date:
            step_args += ["--as-of-date", args.as_of_date]
        if date_cut_off:
            step_args += ["--date-cut-off", date_cut_off]
        step_rc = run_agent_30_main(agent, step_args)
        rc = rc or step_rc
    return rc
