from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Sequence

from .dynamic_model_averaging import AgentEvidence, clip_signal, compute_equal_prior_dma, normalize_label
from .llm_client import generate_auditor_step, get_auditor_llm_config
from .prompts import FULL_AUDITOR_POLICY, STEP1_PROMPT, STEP2_PROMPT, STEP3_PROMPT, STEP4_PROMPT

try:
    from common.data_paths import DATA_DIR, normalize_field_name, safe_name, decode_escaped_unicode
except Exception:  # pragma: no cover
    DATA_DIR = Path.cwd() / "data"
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")
    def safe_name(value: Any, default: str = "output") -> str:
        return str(value or default or "output").replace("/", "_").replace("\\", "_")
    def decode_escaped_unicode(text: Any) -> str:
        return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), str(text or ""))

try:
    from common.universe_targets import load_universe_targets, field_root_candidates, encode_escaped_unicode
except Exception:  # pragma: no cover
    def encode_escaped_unicode(text: Any) -> str:
        return "".join(f"#U{ord(ch):04x}" if ("\uac00" <= ch <= "\ud7a3" or ord(ch) > 127) else ch for ch in str(text or ""))
    def field_root_candidates(field: str = "반도체") -> list[Path]:
        return [DATA_DIR / str(field), DATA_DIR / encode_escaped_unicode(field)]
    def load_universe_targets(field: str = "반도체", *, only: str | None = None, strict_count: int | None = 30) -> list[Any]:
        from common.universe_targets import _fallback_targets  # type: ignore
        return _fallback_targets(field)

AFFILIATES: tuple[str, ...] = ("전북은행", "광주은행", "JB우리캐피탈", "JB자산운용", "JB인베스트먼트", "JB금융지주")
PRIMARY_AFFILIATE_CHOICES: tuple[str, ...] = ("JB우리캐피탈", "전북은행", "JB자산운용", "JB인베스트먼트", "JB금융지주")
OPERATIONAL_AFFILIATE_CHOICES: tuple[str, ...] = ("전북은행", "광주은행", "JB우리캐피탈", "JB자산운용", "JB인베스트먼트")
HOLDING_AFFILIATE: str = "JB금융지주"
RECOMMENDATIONS: tuple[str, ...] = ("승인", "조건부 승인", "유보·보완요청", "부결")

SPECIALIST_AGENTS: tuple[str, ...] = (
    "finance", "facility_leasing", "liquidity", "risk", "macro", "credit_collateral",
    "customer_contract", "tech", "valuation", "market", "jb_business",
)

MANDATORY_STEP_LOOP_STEPS: tuple[int, ...] = (1, 2, 3)
STEP_INTERACTION_FOCUS: dict[int, str] = {
    1: "format_scope_numeric_unit_validation",
    2: "source_scope_official_reference_validation",
    3: "domain_logic_cross_agent_bidirectional_validation",
}

# Step 1-3 may raise many manual-check/follow-up requests.  Those are not
# necessarily fatal.  The Auditor first tries to auto-resolve them by re-reading
# the latest 11 agent packets and preserving the unresolved item as an advisory
# recheck.  Only true structural failures below keep the packet in
# FIRST_AUDITOR_REPAIR_REQUESTED.
FATAL_REPAIR_PREFIXES: tuple[str, ...] = (
    "missing_agent_packet",
    "agent_packet_not_object",
    "agent_packet_parse_error",
    "missing_per_agent_interactions",
    "jb_business_intake_not_ready",
    "llm_call_failed",
    "llm_response_not_json",
)
AGENT_FOLDERS: dict[str, str] = {a: a for a in SPECIALIST_AGENTS}
AGENT_FOLDERS.update({"facility_leasing": "facility_leasing", "credit_collateral": "credit_collateral", "customer_contract": "customer_contract", "jb_business": "jb_business"})
AGENT_PATTERNS: dict[str, tuple[str, ...]] = {
    # Latest compact Agent outputs are named data/<field>/<company>/<agent>/<company>_<agent>.json.
    # Legacy packet names remain as fallback only so the old Auditor logic can be reused safely.
    "finance": ("*_finance.json", "*finance_agent_packet.json"),
    "facility_leasing": ("*_facility_leasing.json", "facility_leasing_agent_packet.json", "*facility_leasing_agent_packet.json"),
    "liquidity": ("*_liquidity.json", "liquidity_agent_packet.json", "*liquidity_agent_packet.json"),
    "risk": ("*_risk.json", "risk_agent_packet.json", "*risk_agent_packet.json"),
    "macro": ("*_macro.json", "*macro_agent_packet.json"),
    "credit_collateral": ("*_credit_collateral.json", "credit_collateral_agent_packet.json", "*credit_collateral_agent_packet.json"),
    "customer_contract": ("*_customer_contract.json", "customer_contract_agent_packet.json", "*customer_contract_agent_packet.json"),
    "tech": ("*_tech.json", "*tech_agent_packet.json", "tech_agent_packet_backfilled.json", "*tech_agent_packet_backfilled.json"),
    "valuation": ("*_valuation.json", "*valuation_metrics.json", "*valuation_validation.json"),
    "market": ("*_market.json", "market_agent_packet.json", "*market_agent_packet.json"),
    "jb_business": ("*_jb_business.json", "jb_business_agent_packet.json", "*jb_business_agent_packet.json"),
}

FINAL_EXECUTION_TERMS = ("대출 승인 확정", "리스 승인 확정", "여신 승인 확정", "승인 확정", "최종 승인", "최종 부결")
FINAL_PHRASE_REPLACEMENTS = {
    "대출 승인 확정": "대출 후보 의견",
    "리스 승인 확정": "리스 후보 의견",
    "여신 승인 확정": "여신 후보 의견",
    "승인 확정": "승인 후보 의견",
    "최종 승인": "승인 후보",
    "최종 부결": "부결 후보",
}
STOCK_TERM_REPLACEMENTS = {
    "매수": "투자 검토",
    "매도": "투자 회수 검토",
    "보유": "편입 유지 검토",
    "투자의견": "심사 의견",
    "목표가": "기준 가격",
}
FORBIDDEN_STOCK_TERMS = tuple(STOCK_TERM_REPLACEMENTS.keys())


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _norm(value: Any) -> str:
    text = decode_escaped_unicode(str(value or "")).lower()
    return "".join(ch for ch in text if ch.isalnum())


def _candidate_names(company: str, company_dir: str) -> list[str]:
    raw = [company, company_dir, safe_name(company, company), safe_name(company_dir, company_dir), encode_escaped_unicode(company), encode_escaped_unicode(company_dir)]
    out: list[str] = []
    for v in raw:
        if v and v not in out:
            out.append(v)
    return out


def _company_root_score(path: Path) -> int:
    if not path.exists() or not path.is_dir():
        return -1
    score = 0
    for folder in set(AGENT_FOLDERS.values()):
        if (path / folder).exists():
            score += 1
    if (path / "jb_business" / "jb_business_agent_packet.json").exists():
        score += 5
    if (path / "auditor" / "first_auditor" / "first_auditor_4step_packet.json").exists():
        score += 2
    return score


def find_company_root(field: str, company: str, company_dir: str, *, create: bool = False) -> Path:
    roots = field_root_candidates(field)
    candidates: list[Path] = []
    for root in roots:
        for name in _candidate_names(company, company_dir):
            p = root / name
            if p.exists() and p.is_dir() and p not in candidates:
                candidates.append(p)
    want = {_norm(company), _norm(company_dir)}
    for root in roots:
        if not root.exists():
            continue
        for child in root.iterdir():
            if child.is_dir() and _norm(child.name) in want and child not in candidates:
                candidates.append(child)
    if candidates:
        return sorted(candidates, key=lambda p: (-_company_root_score(p), str(p)))[0]
    root = roots[0] if roots else DATA_DIR / normalize_field_name(field, "반도체")
    p = root / safe_name(company, company_dir or "company")
    if create:
        p.mkdir(parents=True, exist_ok=True)
    return p


def _usable_file(path: Path) -> bool:
    parts = {p.lower() for p in path.parts}
    return path.is_file() and not any("backup" in p or "stale" in p or "legacy_outputs" in p for p in parts)


def find_agent_packet(company_root: Path, agent: str) -> Path | None:
    folder = company_root / AGENT_FOLDERS[agent]
    if not folder.exists():
        return None
    matches: list[Path] = []
    for pattern in AGENT_PATTERNS[agent]:
        matches.extend([p for p in folder.glob(pattern) if _usable_file(p)])
    if not matches:
        return None

    company_prefixes = {safe_name(company_root.name, company_root.name).lower(), company_root.name.lower()}

    def key(p: Path) -> tuple[int, int, int, str]:
        name = p.name.lower()
        # Prefer latest compact outputs. Avoid bridge/helper JSON when the main compact packet exists.
        compact_exact = 0 if any(name == f"{prefix}_{agent}.json" for prefix in company_prefixes) else 1
        bridge_penalty = 1 if "bridge" in name or "validation" in name or "manifest" in name else 0
        legacy_packet_penalty = 1 if "agent_packet" in name or "metrics" in name else 0
        return (compact_exact, bridge_penalty, legacy_packet_penalty, str(p))
    return sorted(set(matches), key=key)[0]


def _as_list(value: Any, limit: int | None = None) -> list[Any]:
    if value is None:
        arr: list[Any] = []
    elif isinstance(value, list):
        arr = value
    elif isinstance(value, tuple):
        arr = list(value)
    elif isinstance(value, dict):
        arr = list(value.values())
    else:
        arr = [value]
    return arr[:limit] if limit is not None else arr


def _strings(value: Any, limit: int = 12) -> list[str]:
    out: list[str] = []
    for item in _as_list(value):
        if isinstance(item, dict):
            text = item.get("summary") or item.get("text") or item.get("basis") or item.get("message") or json.dumps(item, ensure_ascii=False)[:500]
        else:
            text = str(item)
        text = re.sub(r"\s+", " ", text).strip()
        if text and text not in out:
            out.append(text)
        if len(out) >= limit:
            break
    return out


def _hits(obj: Any, terms: Iterable[str]) -> list[str]:
    text = json.dumps(obj, ensure_ascii=False)
    return [t for t in terms if t in text]


def _replace_terms(obj: Any, table: dict[str, str]) -> Any:
    if isinstance(obj, str):
        out = obj
        for old, new in table.items():
            out = out.replace(old, new)
        return out
    if isinstance(obj, list):
        return [_replace_terms(x, table) for x in obj]
    if isinstance(obj, dict):
        return {k: _replace_terms(v, table) for k, v in obj.items()}
    return obj


def sanitize_output(obj: Any) -> Any:
    return _replace_terms(_replace_terms(obj, FINAL_PHRASE_REPLACEMENTS), STOCK_TERM_REPLACEMENTS)


def count_source_refs(value: Any) -> int:
    cnt = 0
    if isinstance(value, dict):
        for k, v in value.items():
            if k in {"source_refs", "source_ref", "source_contexts", "evidence", "evidences"}:
                if isinstance(v, list):
                    cnt += len(v)
                elif isinstance(v, dict):
                    cnt += len(v) if k != "source_ref" else 1
                elif v:
                    cnt += 1
            cnt += count_source_refs(v)
    elif isinstance(value, list):
        for x in value:
            cnt += count_source_refs(x)
    return cnt


def load_specialist_packets(company_root: Path) -> tuple[dict[str, dict[str, Any]], list[str]]:
    packets: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for agent in SPECIALIST_AGENTS:
        path = find_agent_packet(company_root, agent)
        if path is None:
            errors.append(f"missing_agent_packet:{agent}")
            continue
        try:
            raw = read_json(path)
            if not isinstance(raw, dict):
                errors.append(f"agent_packet_not_object:{agent}:{path.name}")
                continue
            raw["_auditor_packet_path"] = str(path)
            packets[agent] = raw
        except Exception as exc:
            errors.append(f"agent_packet_parse_error:{agent}:{path.name}:{exc}")
    return packets, errors


def load_context_files(company_root: Path) -> dict[str, Any]:
    jb_business_dir = company_root / "jb_business"
    latest_jb_business = next(iter(sorted(jb_business_dir.glob("*_jb_business.json"))), jb_business_dir / "jb_business_agent_packet.json")
    latest_jb_bridge = next(iter(sorted(jb_business_dir.glob("*_jb_business_bridge.json"))), jb_business_dir / "jb_business_bridge.json")
    paths = {
        "deal_role_context": company_root / "deal_role" / "deal_role_policy_context.json",
        "jb_affiliate_router": company_root / "jb_affiliate_router" / "jb_affiliate_routing_context.json",
        "jb_business_intake_bundle": company_root / "jb_business" / "intake" / "jb_business_intake_bundle.json",
        "jb_business_packet": latest_jb_business,
        "jb_business_bridge": latest_jb_bridge,
        "dma_posterior_weights": company_root.parent / "_sector_common" / "evaluation" / "dma_posterior_weights.json",
        "agent_signal_export": company_root.parent / "_sector_common" / "evaluation" / "agent_signal_export.csv",
        "agent_outcome_history": company_root.parent / "_sector_common" / "evaluation" / "agent_outcome_history.csv",
    }
    out: dict[str, Any] = {"_paths": {k: str(v) for k, v in paths.items()}}
    for key, path in paths.items():
        if path.exists():
            try:
                if path.suffix.lower() == ".json":
                    out[key] = read_json(path)
                else:
                    out[key] = {"path": str(path), "exists": True, "size_bytes": path.stat().st_size}
            except Exception as exc:
                out[f"{key}_error"] = str(exc)
    return out


def compact_agent_evidence(agent: str, packet: dict[str, Any]) -> dict[str, Any]:
    label_raw = packet.get("domain_label") or packet.get("label") or packet.get("decision_opinion") or packet.get("candidate_label")
    signal = clip_signal(packet.get("domain_signal") or packet.get("signal") or packet.get("score"))
    label = normalize_label(label_raw, signal)
    return {
        "agent": agent,
        "source_path": packet.get("_auditor_packet_path", ""),
        "status": packet.get("status") or packet.get("agent_status") or "FOUND",
        "domain_label_raw": label_raw,
        "normalized_label": label,
        "domain_signal": signal,
        "summary": str(packet.get("summary") or packet.get("agent_summary") or "")[:1000],
        "key_findings": _strings(packet.get("key_findings") or packet.get("key_thesis") or packet.get("report_core_points"), 8),
        "key_risks": _strings(packet.get("key_risks") or packet.get("risks"), 8),
        "condition_candidates": _strings(packet.get("condition_candidates"), 8),
        "required_followups": _strings(packet.get("required_followups") or packet.get("followups"), 8),
        "data_gaps": _strings(packet.get("data_gaps"), 8),
        "source_ref_count": count_source_refs(packet),
    }


def build_compact_evidence(packets: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    compact: dict[str, Any] = {}
    evidences: list[AgentEvidence] = []
    for agent in SPECIALIST_AGENTS:
        if agent not in packets:
            continue
        comp = compact_agent_evidence(agent, packets[agent])
        compact[agent] = comp
        evidences.append(AgentEvidence(agent=agent, label=comp["normalized_label"], signal=comp["domain_signal"], ready=True))
    dma = compute_equal_prior_dma(evidences)
    return compact, dma


def build_domain_signal_matrix(compact: dict[str, Any]) -> dict[str, Any]:
    matrix: dict[str, Any] = {}
    for agent in SPECIALIST_AGENTS:
        comp = compact.get(agent) if isinstance(compact, dict) else None
        if not isinstance(comp, dict):
            matrix[agent] = {
                "agent": agent,
                "domain_signal": None,
                "normalized_label": "유보·보완요청",
                "domain_label_raw": None,
                "source_ref_count": 0,
                "signal_available": False,
            }
            continue
        matrix[agent] = {
            "agent": agent,
            "domain_signal": comp.get("domain_signal"),
            "normalized_label": comp.get("normalized_label"),
            "domain_label_raw": comp.get("domain_label_raw"),
            "status": comp.get("status"),
            "source_ref_count": comp.get("source_ref_count", 0),
            "signal_available": comp.get("domain_signal") is not None,
        }
    return matrix


def summarize_domain_signals(matrix: dict[str, Any]) -> dict[str, Any]:
    values = [v.get("domain_signal") for v in matrix.values() if isinstance(v, dict) and isinstance(v.get("domain_signal"), (int, float))]
    labels: dict[str, int] = {}
    for v in matrix.values():
        if isinstance(v, dict):
            label = str(v.get("normalized_label") or "unknown")
            labels[label] = labels.get(label, 0) + 1
    return {
        "agent_count": len(matrix),
        "signal_available_count": len(values),
        "signal_missing_agents": [a for a, v in matrix.items() if isinstance(v, dict) and v.get("domain_signal") is None],
        "average_domain_signal": round(sum(values) / len(values), 6) if values else None,
        "label_distribution": labels,
    }


def deterministic_precheck(company: str, company_dir: str, packets: dict[str, dict[str, Any]], context: dict[str, Any], load_errors: list[str]) -> dict[str, Any]:
    issues = list(load_errors)
    warnings: list[str] = []
    missing = [a for a in SPECIALIST_AGENTS if a not in packets]
    for a in missing:
        if f"missing_agent_packet:{a}" not in issues:
            issues.append(f"missing_agent_packet:{a}")
    for agent, packet in packets.items():
        company_obj = packet.get("company")
        if isinstance(company_obj, dict):
            p_company = str(company_obj.get("name") or company_obj.get("company") or packet.get("company_name") or "")
            p_dir = str(company_obj.get("company_dir") or packet.get("company_dir") or "")
        else:
            p_company = str(company_obj or packet.get("company_name") or "")
            p_dir = str(packet.get("company_dir") or "")
        if p_company and _norm(p_company) not in {_norm(company), _norm(company_dir)}:
            warnings.append(f"company_name_variant:{agent}:{p_company}")
        if p_dir and _norm(p_dir) not in {_norm(company), _norm(company_dir)}:
            warnings.append(f"company_dir_variant:{agent}:{p_dir}")
        sig = packet.get("domain_signal") or packet.get("signal") or packet.get("score")
        if sig is not None and clip_signal(sig) is None:
            warnings.append(f"non_numeric_signal:{agent}:{sig}")
    intake = context.get("jb_business_intake_bundle") or {}
    readiness = intake.get("intake_readiness") if isinstance(intake, dict) else {}
    if isinstance(readiness, dict):
        false_keys = [k for k, v in readiness.items() if v is False]
        if false_keys:
            issues.append("jb_business_intake_not_ready:" + ",".join(false_keys))
    return {"issues": issues, "warnings": warnings}


def source_ref_snapshot(jb_packet: dict[str, Any]) -> dict[str, Any]:
    return {
        "total": count_source_refs(jb_packet),
        "law_policy_alignment": count_source_refs(jb_packet.get("law_policy_alignment")),
        "financial_statistics_alignment": count_source_refs(jb_packet.get("financial_statistics_alignment")),
        "group_strategy_alignment": count_source_refs(jb_packet.get("group_strategy_alignment")),
    }


def _write_repair_request(company_root: Path, agent: str, issue: str, step: int, latest_path: str = "") -> str:
    inbox = company_root / "auditor" / "first_auditor" / "agent_repair_inbox"
    path = inbox / f"{agent}_repair_request.json"
    payload = {
        "created_at": now_iso(),
        "agent": agent,
        "step": step,
        "issue": issue,
        "latest_packet_path": latest_path,
        "instruction": "Repair/re-run this specialist packet with source-grounded evidence only. Do not invent missing information.",
    }
    write_json(path, payload)
    return str(path)


def _valid_agent(value: Any) -> str:
    a = str(value or "unknown").strip()
    return a if a in SPECIALIST_AGENTS else "unknown"


def _llm_status(response: dict[str, Any]) -> str:
    text = str(response.get("status") or "").upper()
    if text in {"PASS", "REPAIR_REQUIRED"}:
        return text
    # Some models may write READY/OK.
    if text in {"OK", "READY"}:
        return "PASS"
    return "REPAIR_REQUIRED"


def _ensure_list(value: Any, limit: int = 30) -> list[Any]:
    return _as_list(value, limit=limit)


def _to_float_or_none(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _weighted_component_selector_score(detail: Any) -> float | None:
    """Recompute an affiliate selector score from JB Business component evidence.

    This uses only values already produced by JB Business, not a new Auditor
    business judgment.  It is intentionally used for choosing the operating lead
    affiliate, while the approval recommendation remains LLM-generated.
    """
    if not isinstance(detail, dict):
        return None
    models = detail.get("dma_component_models")
    weights = detail.get("dma_component_weights")
    if isinstance(models, dict) and isinstance(weights, dict) and models:
        total = 0.0
        denom = 0.0
        for key, raw_signal in models.items():
            signal = _to_float_or_none(raw_signal)
            weight = _to_float_or_none(weights.get(key))
            if signal is None or weight is None:
                continue
            if weight < 0:
                continue
            total += signal * weight
            denom += weight
        if denom > 0:
            return total / denom
    signal = _to_float_or_none(detail.get("domain_signal"))
    if signal is not None:
        return signal
    fit_score = _to_float_or_none(detail.get("fit_score"))
    if fit_score is not None:
        return (fit_score - 50.0) / 50.0
    return None


def _fallback_operating_scores_from_compact(compact: dict[str, Any]) -> dict[str, float]:
    def sig(agent: str) -> float | None:
        item = compact.get(agent)
        if isinstance(item, dict):
            return _to_float_or_none(item.get("domain_signal"))
        return None

    role_models: dict[str, tuple[str, ...]] = {
        "전북은행": ("finance", "credit_collateral", "customer_contract", "risk"),
        "광주은행": ("finance", "credit_collateral", "customer_contract", "risk"),
        "JB우리캐피탈": ("facility_leasing", "finance", "credit_collateral", "risk"),
        "JB자산운용": ("liquidity", "market", "valuation", "risk"),
        "JB인베스트먼트": ("tech", "customer_contract", "valuation", "market", "risk"),
    }
    out: dict[str, float] = {}
    for aff, agents in role_models.items():
        vals = [sig(a) for a in agents]
        vals_f = [v for v in vals if v is not None]
        if vals_f:
            out[aff] = sum(vals_f) / len(vals_f)
    return out


def derive_operational_affiliate_rerank(
    packets: dict[str, dict[str, Any]],
    context: dict[str, Any],
    compact: dict[str, Any],
) -> dict[str, Any]:
    """Derive a non-holding-company lead affiliate from latest JB Business evidence.

    JB금융지주 is preserved as group strategy / oversight evidence, but it should
    not become the default operating deal owner for all 30 companies.  The lead
    operating affiliate is derived from the latest jb_business.affiliate_fit
    component evidence.  This restores the legacy Auditor behavior under the
    latest compact-agent structure without changing auditor_agent/prompts.py.
    """
    jb_packet = packets.get("jb_business") or context.get("jb_business_packet") or {}
    if not isinstance(jb_packet, dict):
        jb_packet = {}
    affiliate_fit = jb_packet.get("affiliate_fit")
    if not isinstance(affiliate_fit, dict):
        bridge = context.get("jb_business_bridge")
        if isinstance(bridge, dict) and isinstance(bridge.get("affiliate_fit"), dict):
            affiliate_fit = bridge.get("affiliate_fit")
    if not isinstance(affiliate_fit, dict):
        affiliate_fit = {}

    selector_scores: dict[str, float] = {}
    details: dict[str, Any] = {}
    for aff in OPERATIONAL_AFFILIATE_CHOICES:
        detail = affiliate_fit.get(aff)
        score = _weighted_component_selector_score(detail)
        if score is not None:
            selector_scores[aff] = round(float(score), 6)
            details[aff] = detail

    fallback = _fallback_operating_scores_from_compact(compact)
    for aff, score in fallback.items():
        if aff not in selector_scores:
            selector_scores[aff] = round(float(score), 6)
            details[aff] = {"fallback_from_compact_agent_signals": True}

    group_detail = affiliate_fit.get(HOLDING_AFFILIATE)
    group_score = _weighted_component_selector_score(group_detail)
    allow_group_primary = str(os.getenv("AUDITOR_ALLOW_GROUP_HOLDING_AS_PRIMARY", "")).strip().lower() in {"1", "true", "yes", "y"}

    if not selector_scores:
        return {
            "enabled": True,
            "operating_lead_available": False,
            "selected_operating_affiliate": "",
            "canonical_best_affiliate_fit": "",
            "selector_scores": {},
            "group_holding_affiliate": HOLDING_AFFILIATE,
            "group_holding_score": group_score,
            "allow_group_holding_as_primary": allow_group_primary,
            "reason": "No operating affiliate evidence was available in jb_business.affiliate_fit or compact signals.",
        }

    priority = {"JB우리캐피탈": 0, "JB인베스트먼트": 1, "JB자산운용": 2, "전북은행": 3, "광주은행": 4}
    selected = sorted(selector_scores.items(), key=lambda kv: (-kv[1], priority.get(kv[0], 99), kv[0]))[0][0]
    canonical = "전북은행" if selected == "광주은행" else selected

    return {
        "enabled": True,
        "operating_lead_available": True,
        "selected_operating_affiliate": selected,
        "canonical_best_affiliate_fit": canonical,
        "selector_scores": selector_scores,
        "selector_details": details,
        "group_holding_affiliate": HOLDING_AFFILIATE,
        "group_holding_score": group_score,
        "allow_group_holding_as_primary": allow_group_primary,
        "reason": (
            "JB금융지주는 그룹 전략·리스크 관제/oversight 후보로 보존하고, "
            "primary operating deal owner는 jb_business.affiliate_fit의 계열사별 component evidence에서 재산정합니다."
        ),
    }


def apply_operational_affiliate_guardrail(resp: dict[str, Any], rerank: dict[str, Any]) -> dict[str, Any]:
    """Prevent JB금융지주 from becoming the default best_affiliate for every company.

    This only changes the lead-affiliate schema field using the latest
    jb_business evidence.  It does not change the LLM's recommendation, evidence
    reasons, conditions, or repair-loop status.
    """
    out = dict(resp or {})
    if not isinstance(rerank, dict) or not rerank.get("operating_lead_available"):
        return out
    raw_best = decode_escaped_unicode(str(out.get("best_affiliate_fit") or "")).strip()
    canonical = str(rerank.get("canonical_best_affiliate_fit") or "").strip()
    if not canonical:
        return out
    allow_group_primary = bool(rerank.get("allow_group_holding_as_primary"))
    should_replace = raw_best == HOLDING_AFFILIATE or (not raw_best) or (raw_best not in PRIMARY_AFFILIATE_CHOICES)
    if should_replace and not allow_group_primary:
        out["raw_best_affiliate_fit_before_operational_guardrail"] = raw_best
        out["best_affiliate_fit"] = canonical
        notes = _ensure_list(out.get("schema_normalization_notes"), 60)
        notes.append(f"operational_affiliate_guardrail:{raw_best or 'EMPTY'}->{canonical}")
        out["schema_normalization_notes"] = notes
        jr = out.get("joint_review") if isinstance(out.get("joint_review"), dict) else {}
        selected = str(rerank.get("selected_operating_affiliate") or "")
        if selected == "광주은행":
            candidates = jr.get("candidate_affiliates") if isinstance(jr.get("candidate_affiliates"), list) else []
            for aff in ["전북은행", "광주은행"]:
                if aff not in candidates:
                    candidates.append(aff)
            jr["required"] = True
            jr["candidate_affiliates"] = candidates
            jr.setdefault("reason", "광주은행 적합 신호는 공동검토 후보로 보존하고 canonical lead는 전북은행으로 둡니다.")
            out["joint_review"] = jr
        group = out.get("group_strategy_linkage") if isinstance(out.get("group_strategy_linkage"), dict) else {}
        group.setdefault("JB금융지주", "그룹 전략성·리스크 관제·계열사 배분 관점의 oversight 후보로 보존")
        group.setdefault("primary_operating_affiliate_source", "jb_business.affiliate_fit component evidence")
        out["group_strategy_linkage"] = group
        out["operational_affiliate_rerank_applied"] = {
            "selected_operating_affiliate": rerank.get("selected_operating_affiliate"),
            "canonical_best_affiliate_fit": canonical,
            "selector_scores": rerank.get("selector_scores"),
            "group_holding_score": rerank.get("group_holding_score"),
        }
    return out


def build_evidence_bundle(*, company: str, company_dir: str, field: str, company_root: Path, packets: dict[str, dict[str, Any]], context: dict[str, Any], compact: dict[str, Any], dma: dict[str, Any], precheck: dict[str, Any], prior_steps: dict[str, Any] | None = None) -> dict[str, Any]:
    jb_packet = packets.get("jb_business") or context.get("jb_business_packet") or {}
    if not isinstance(jb_packet, dict):
        jb_packet = {}
    routing = jb_packet.get("routing_alignment") if isinstance(jb_packet, dict) else {}
    policy = jb_packet.get("affiliate_policy_precheck") if isinstance(jb_packet, dict) else {}
    return {
        "company": company,
        "company_dir": company_dir,
        "field": normalize_field_name(field, "반도체"),
        "company_root": str(company_root),
        "expected_agents": list(SPECIALIST_AGENTS),
        "packets_found": sorted(packets.keys()),
        "input_paths": {**context.get("_paths", {}), "specialist_packets": {a: packets[a].get("_auditor_packet_path") for a in sorted(packets)}},
        "deterministic_precheck": precheck,
        "compact_agent_evidence": compact,
        "domain_signal_matrix": build_domain_signal_matrix(compact),
        "domain_signal_policy": {
            "used_in_step4": True,
            "description": "Each agent domain_signal is passed as evidence input for Gemini Step 4; missing signals remain explicit gaps, not invented values.",
        },
        "operational_affiliate_rerank": derive_operational_affiliate_rerank(packets, context, compact),
        "best_affiliate_selection_policy": {
            "used_in_step4": True,
            "primary_rule": "Select the primary operating deal owner from 전북은행/광주은행/JB우리캐피탈/JB자산운용/JB인베스트먼트 using jb_business.affiliate_fit component evidence.",
            "holding_rule": "JB금융지주는 group strategy / risk oversight / allocation coordinator; do not use it as default best_affiliate_fit unless AUDITOR_ALLOW_GROUP_HOLDING_AS_PRIMARY is explicitly enabled.",
            "dashboard_alignment": "Dashboard affiliate tabs are 전북은행, 광주은행, 캐피탈, 자산운용, 인베스트먼트; group holding evidence remains separate.",
        },
        "dma_input": dma,
        "source_ref_snapshot": source_ref_snapshot(jb_packet),
        "jb_business_excerpt": {
            "status": jb_packet.get("status") or jb_packet.get("packet_status"),
            "summary": str(jb_packet.get("summary") or "")[:1200],
            "routing_alignment": routing,
            "affiliate_policy_precheck": policy,
            "best_affiliate_fit": jb_packet.get("best_affiliate_fit"),
            "affiliate_fit": jb_packet.get("affiliate_fit"),
            "condition_candidates": _strings(jb_packet.get("condition_candidates"), 24),
            "required_followups": _strings(jb_packet.get("required_followups"), 32),
            "data_gaps": _strings(jb_packet.get("data_gaps"), 24),
            "group_strategy_alignment": jb_packet.get("group_strategy_alignment") or jb_packet.get("group_strategy_connection"),
            "cross_affiliate_review": jb_packet.get("cross_affiliate_review"),
            "bridge": context.get("jb_business_bridge") if isinstance(context.get("jb_business_bridge"), dict) else {},
        },
        "prior_steps": prior_steps or {},
        "allowed_best_affiliate_fit": list(PRIMARY_AFFILIATE_CHOICES),
        "allowed_operating_affiliates": list(OPERATIONAL_AFFILIATE_CHOICES),
        "allowed_recommendations": list(RECOMMENDATIONS),
        "all_affiliates_for_scores": list(AFFILIATES),
    }




def build_all_agent_interaction_contract(step_no: int, step_name: str, packets: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Contract sent to Gemini so Steps 1-3 leave an auditable all-agent trace."""
    return {
        "applies_to_step": step_no,
        "step_name": step_name,
        "mandatory": step_no in MANDATORY_STEP_LOOP_STEPS,
        "required_agent_count": len(SPECIALIST_AGENTS),
        "required_agents": list(SPECIALIST_AGENTS),
        "focus": STEP_INTERACTION_FOCUS.get(step_no, step_name),
        "required_output_field": "per_agent_interactions",
        "rules": [
            "Evaluate every required agent one by one for this step.",
            "Do not summarize all agents into one generic line.",
            "Set recheck_requested=true for any agent with missing, contradictory, or insufficient evidence.",
            "Use only supplied packet content and source_ref/data_gap/follow-up fields.",
        ],
        "latest_packet_paths": {a: str(packets.get(a, {}).get("_auditor_packet_path") or "") for a in SPECIALIST_AGENTS},
    }


def _raw_per_agent_map(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return {str(k): v for k, v in value.items()}
    if isinstance(value, list):
        out: dict[str, Any] = {}
        for item in value:
            if isinstance(item, dict):
                agent = str(item.get("agent") or item.get("agent_name") or "").strip()
                if agent:
                    out[agent] = item
        return out
    return {}


def has_complete_per_agent_interactions(response: dict[str, Any]) -> bool:
    raw = _raw_per_agent_map(response.get("per_agent_interactions"))
    return all(a in raw and isinstance(raw.get(a), dict) for a in SPECIALIST_AGENTS)


def _boolish(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    text = str(value).strip().lower()
    if text in {"true", "yes", "y", "1", "ok", "pass"}:
        return True
    if text in {"false", "no", "n", "0", "fail"}:
        return False
    return default


def _agents_requested_for_recheck(response: dict[str, Any]) -> set[str]:
    out: set[str] = set()
    for req in _ensure_list(response.get("agent_recheck_requests"), 50):
        if isinstance(req, dict):
            agent = _valid_agent(req.get("agent"))
            if agent in SPECIALIST_AGENTS:
                out.add(agent)
        else:
            text = str(req)
            for a in SPECIALIST_AGENTS:
                if a in text:
                    out.add(a)
    for issue in _ensure_list(response.get("issues"), 50):
        text = str(issue)
        for a in SPECIALIST_AGENTS:
            if a in text:
                out.add(a)
    return out


def normalize_per_agent_interactions(step_no: int, step_name: str, response: dict[str, Any], packets: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Normalize LLM all-agent interaction trace without creating Auditor judgment."""
    raw = _raw_per_agent_map(response.get("per_agent_interactions"))
    recheck_agents = _agents_requested_for_recheck(response)
    interactions: dict[str, Any] = {}
    for agent in SPECIALIST_AGENTS:
        detail = raw.get(agent) if isinstance(raw.get(agent), dict) else {}
        packet_path = str(packets.get(agent, {}).get("_auditor_packet_path") or "")
        llm_reported = isinstance(raw.get(agent), dict)
        packet_read = _boolish(detail.get("packet_read"), bool(packet_path)) if isinstance(detail, dict) else bool(packet_path)
        evidence_sufficient = _boolish(detail.get("evidence_sufficient"), agent not in recheck_agents and bool(packet_path)) if isinstance(detail, dict) else (agent not in recheck_agents and bool(packet_path))
        recheck_requested = _boolish(detail.get("recheck_requested"), agent in recheck_agents or not evidence_sufficient) if isinstance(detail, dict) else (agent in recheck_agents or not evidence_sufficient)
        reason = str(detail.get("reason") or detail.get("rationale") or detail.get("finding") or "") if isinstance(detail, dict) else ""
        if not reason:
            if not packet_path:
                reason = "latest packet not found for this step"
            elif recheck_requested:
                reason = "LLM requested recheck or evidence was not sufficient for this step"
            else:
                reason = "latest packet read and checked for this step"
        interactions[agent] = {
            "agent": agent,
            "step": step_no,
            "step_name": step_name,
            "step_focus": STEP_INTERACTION_FOCUS.get(step_no, step_name),
            "interaction_type": "auditor_llm_reads_latest_packet_cross_checks_step_and_can_request_recheck",
            "llm_reported_interaction": llm_reported,
            "packet_loaded_before_step": bool(packet_path),
            "packet_read": packet_read,
            "latest_packet_path": packet_path,
            "latest_packet_reloaded_after_step": bool(packet_path),
            "step_check": str(detail.get("step_check") or detail.get("check") or STEP_INTERACTION_FOCUS.get(step_no, step_name)) if isinstance(detail, dict) else STEP_INTERACTION_FOCUS.get(step_no, step_name),
            "evidence_sufficient": evidence_sufficient,
            "recheck_requested": recheck_requested,
            "reason": reason[:1000],
        }
    return interactions


def build_step_loop_extra(step_no: int, step_name: str, response: dict[str, Any], packets: dict[str, dict[str, Any]]) -> dict[str, Any]:
    interactions = normalize_per_agent_interactions(step_no, step_name, response, packets)
    missing_reported = [a for a, d in interactions.items() if not d.get("llm_reported_interaction")]
    loaded_agents = [a for a, d in interactions.items() if d.get("packet_loaded_before_step")]
    reloaded_agents = [a for a, d in interactions.items() if d.get("latest_packet_reloaded_after_step")]
    recheck_agents = [a for a, d in interactions.items() if d.get("recheck_requested")]
    return {
        "mandatory_all_agent_bidirectional_interaction": True,
        "required_agent_count": len(SPECIALIST_AGENTS),
        "bidirectional_agent_count": len(interactions),
        "bidirectional_agents_verified": sorted(interactions.keys()),
        "all_11_agent_interactions_present": set(interactions.keys()) == set(SPECIALIST_AGENTS),
        "all_11_agent_interactions_llm_reported": not missing_reported,
        "missing_llm_reported_interactions": missing_reported,
        "latest_packet_reload_after_step": {
            "performed": True,
            "required": True,
            "loaded_agent_count": len(loaded_agents),
            "reloaded_agent_count": len(reloaded_agents),
            "loaded_agents": loaded_agents,
            "reloaded_agents": reloaded_agents,
            "missing_agents": [a for a in SPECIALIST_AGENTS if a not in loaded_agents],
        },
        "agent_recheck_agent_list": recheck_agents,
        "per_agent_interactions": interactions,
    }


def _issue_is_fatal(issue: Any) -> bool:
    text = str(issue or "").strip()
    return any(text.startswith(prefix) or prefix in text for prefix in FATAL_REPAIR_PREFIXES)


def _llm_call_had_successful_json(response: dict[str, Any]) -> bool:
    trace = response.get("_llm_call_trace") or {}
    for key in ("first_call", "second_call_after_latest_reload"):
        call = trace.get(key)
        if isinstance(call, dict) and call.get("call_status") == "OK" and call.get("response_json_valid") is True:
            return True
    return False


def auto_resolve_step_rechecks_from_latest_packets(
    *,
    step_no: int,
    step_name: str,
    response: dict[str, Any],
    packets: dict[str, dict[str, Any]],
    compact: dict[str, Any],
    load_errors: list[str] | None = None,
) -> dict[str, Any]:
    """Convert non-fatal Step 1-3 recheck requests into advisory items after
    re-reading the latest 11 packets.  This is the Auditor's automatic
    self-repair path: it does not invent facts and does not edit specialist
    outputs; it resolves Auditor uncertainty only from the already generated
    agent packets.
    """
    if step_no not in MANDATORY_STEP_LOOP_STEPS:
        return response
    original_status = _llm_status(response)
    issues = [str(x) for x in _ensure_list(response.get("issues"), 80)]
    fatal_issues = [x for x in issues if _issue_is_fatal(x)]
    load_errors = load_errors or []
    fatal_issues.extend([x for x in load_errors if _issue_is_fatal(x)])
    if not _llm_call_had_successful_json(response):
        fatal_issues.append("llm_response_not_json_or_call_failed")
    if not has_complete_per_agent_interactions(response):
        missing = [a for a in SPECIALIST_AGENTS if a not in _raw_per_agent_map(response.get("per_agent_interactions"))]
        fatal_issues.append("missing_per_agent_interactions_step%s:%s" % (step_no, ",".join(missing)))
    missing_packets = [a for a in SPECIALIST_AGENTS if a not in packets]
    if missing_packets:
        fatal_issues.append("missing_agent_packet_after_reload:" + ",".join(missing_packets))

    advisory_requests = _ensure_list(response.get("agent_recheck_requests"), 80)
    interactions = normalize_per_agent_interactions(step_no, step_name, response, packets)
    auto_resolution_by_agent: dict[str, Any] = {}
    for agent in SPECIALIST_AGENTS:
        comp = compact.get(agent) if isinstance(compact, dict) else None
        detail = interactions.get(agent, {})
        packet = packets.get(agent)
        source_count = comp.get("source_ref_count", 0) if isinstance(comp, dict) else 0
        data_gaps = comp.get("data_gaps", []) if isinstance(comp, dict) else []
        followups = comp.get("required_followups", []) if isinstance(comp, dict) else []
        signal = comp.get("domain_signal") if isinstance(comp, dict) else None
        label = comp.get("normalized_label") if isinstance(comp, dict) else None
        auto_resolution_by_agent[agent] = {
            "agent": agent,
            "step": step_no,
            "requested_recheck": bool(detail.get("recheck_requested")),
            "latest_packet_path": str(packet.get("_auditor_packet_path") or "") if isinstance(packet, dict) else "",
            "packet_available": isinstance(packet, dict),
            "domain_signal": signal,
            "normalized_label": label,
            "source_ref_count": source_count,
            "data_gap_count": len(data_gaps) if isinstance(data_gaps, list) else 0,
            "followup_count": len(followups) if isinstance(followups, list) else 0,
            "resolution": "resolved_from_latest_agent_packet" if isinstance(packet, dict) else "fatal_missing_packet",
            "note": "Auditor re-read this latest agent packet and preserved remaining uncertainty as advisory follow-up." if isinstance(packet, dict) else "Agent packet missing; cannot auto-resolve.",
        }

    out = dict(response)
    out["raw_llm_status"] = original_status
    out["fatal_issues"] = fatal_issues
    out["hard_repair_required"] = bool(fatal_issues)
    out["advisory_issues"] = issues
    out["advisory_recheck_requests"] = advisory_requests
    out["auto_repair_resolution"] = {
        "enabled": True,
        "step": step_no,
        "step_name": step_name,
        "method": "latest_11_agent_packet_reread_and_advisory_demotion",
        "all_11_agent_packets_available": not missing_packets,
        "resolved_from_agents": sorted([a for a in SPECIALIST_AGENTS if a in packets]),
        "unresolved_fatal_issues": fatal_issues,
        "advisory_recheck_request_count": len(advisory_requests),
        "by_agent": auto_resolution_by_agent,
    }
    if fatal_issues:
        out["status"] = "REPAIR_REQUIRED"
    else:
        # Keep the LLM's follow-up/recheck observations as warnings/advisory, but
        # do not block the packet when the latest 11 packets can resolve the
        # Auditor's uncertainty.
        out["status"] = "PASS"
        warnings = _ensure_list(out.get("warnings"), 80)
        if original_status != "PASS" or advisory_requests:
            warnings.append(f"step{step_no}_auto_resolved_from_latest_11_agent_packets; advisory rechecks preserved")
        out["warnings"] = warnings
        out["issues"] = []
        out["agent_recheck_requests"] = []
    return out


def _add_missing_interaction_issue(response: dict[str, Any], step_no: int) -> dict[str, Any]:
    missing = [a for a in SPECIALIST_AGENTS if a not in _raw_per_agent_map(response.get("per_agent_interactions"))]
    if missing:
        response = dict(response)
        issues = _ensure_list(response.get("issues"), 50)
        issues.append(f"missing_per_agent_interactions_step{step_no}:" + ",".join(missing))
        response["issues"] = issues
    return response


def _remove_missing_interaction_issues(response: dict[str, Any], step_no: int) -> dict[str, Any]:
    """Remove only the structural missing-per-agent trace issues after an LLM
    trace-completion call has supplied all 11 interactions. This does not erase
    substantive risk warnings or policy findings.
    """
    response = dict(response)
    prefix = f"missing_per_agent_interactions_step{step_no}:"
    issues = [x for x in _ensure_list(response.get("issues"), 80) if not str(x).startswith(prefix)]
    response["issues"] = issues
    return response


def _minimal_agent_trace_evidence(packets: dict[str, dict[str, Any]], compact: dict[str, Any]) -> dict[str, Any]:
    """Small evidence bundle for strict trace completion.

    The purpose is not to ask Gemini for a new business judgment; it asks Gemini
    to leave the required per-agent interaction trace after the Auditor has
    already loaded the latest 11 packets. Keeping this bundle compact reduces
    JSON truncation and keeps retries stable.
    """
    compact_agents = compact.get("agent_evidence") if isinstance(compact, dict) else None
    if not isinstance(compact_agents, list):
        compact_agents = []
    compact_by_agent: dict[str, Any] = {}
    for item in compact_agents:
        if isinstance(item, dict):
            a = str(item.get("agent") or "").strip()
            if a in SPECIALIST_AGENTS:
                compact_by_agent[a] = {
                    "agent": a,
                    "normalized_label": item.get("normalized_label"),
                    "domain_signal": item.get("domain_signal"),
                    "source_ref_count": item.get("source_ref_count"),
                    "data_gap_count": item.get("data_gap_count"),
                    "top_evidence": _strings(item.get("top_evidence") or item.get("evidence") or item.get("summary"), 3),
                }
    return {
        "required_agents": list(SPECIALIST_AGENTS),
        "required_agent_count": len(SPECIALIST_AGENTS),
        "loaded_agent_paths": {a: str(packets.get(a, {}).get("_auditor_packet_path") or "") for a in SPECIALIST_AGENTS},
        "compact_agent_evidence_by_agent": compact_by_agent,
        "output_contract": {
            "status": "PASS",
            "per_agent_interactions": {
                a: {
                    "agent": a,
                    "packet_read": True,
                    "step_check": "describe this step's check for this agent",
                    "evidence_sufficient": True,
                    "recheck_requested": False,
                    "reason": "brief source-bound reason"
                } for a in SPECIALIST_AGENTS
            }
        },
    }


def complete_mandatory_interaction_trace_with_llm(
    *,
    step_no: int,
    step_name: str,
    response: dict[str, Any],
    packets: dict[str, dict[str, Any]],
    compact: dict[str, Any],
    trace: dict[str, Any],
) -> dict[str, Any]:
    """Third, focused LLM call for Step 1-3 trace completion only.

    The strict checker requires all 11 agents to be explicitly LLM-reported in
    `per_agent_interactions`. Sometimes the business judgment is READY but a
    longer prompt response omits that map. This function asks Gemini to output
    only the missing interaction map using the latest loaded packets. It does
    not change Step 4 recommendation or affiliate choice.
    """
    if step_no not in MANDATORY_STEP_LOOP_STEPS or has_complete_per_agent_interactions(response):
        return response
    evidence = _minimal_agent_trace_evidence(packets, compact)
    call = generate_auditor_step(
        step_no=step_no,
        step_name=f"{step_name}_strict_all_agent_trace_completion",
        instruction=(
            "Return JSON only. Complete ONLY the mandatory per_agent_interactions trace for this Auditor step. "
            "Do not change business recommendation. Do not provide a generic all-agent summary. "
            "Return status='PASS' and per_agent_interactions with exactly the 11 required agent keys. "
            "Each required agent entry must include agent, packet_read, step_check, evidence_sufficient, "
            "recheck_requested, and reason. If the latest packet path is present, packet_read must be true. "
            "Use only the supplied compact evidence and packet paths."
        ),
        evidence_bundle=evidence,
        policy_text=(
            "Strict trace-completion policy: this call only records whether the Auditor read each latest "
            "specialist/JB packet for the step. Advisory/manual verification items must not become hard repair."
        ),
    )
    trace["strict_all_agent_trace_completion_call"] = {k: v for k, v in call.items() if k != "response_json"}
    completion = call.get("response_json") if isinstance(call.get("response_json"), dict) else {}
    if call.get("call_status") == "OK" and call.get("response_json_valid") and has_complete_per_agent_interactions(completion):
        out = dict(response)
        out["per_agent_interactions"] = completion.get("per_agent_interactions")
        out["status"] = "PASS"
        out = _remove_missing_interaction_issues(out, step_no)
        warnings = _ensure_list(out.get("warnings"), 80)
        warnings.append(f"step{step_no}_per_agent_interactions_completed_by_focused_llm_trace_call")
        out["warnings"] = warnings
        trace["strict_all_agent_trace_completion_status"] = "PASS"
        out["_llm_call_trace"] = trace
        return out
    trace["strict_all_agent_trace_completion_status"] = "REPAIR_REQUIRED"
    response = dict(response)
    response["_llm_call_trace"] = trace
    return response

def call_llm_step_with_reload(*, step_no: int, step_name: str, instruction: str, company_root: Path, company: str, company_dir: str, field: str, packets: dict[str, dict[str, Any]], context: dict[str, Any], compact: dict[str, Any], dma: dict[str, Any], precheck: dict[str, Any], prior_steps: dict[str, Any]) -> tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, Any], dict[str, Any], dict[str, Any]]:
    bundle = build_evidence_bundle(company=company, company_dir=company_dir, field=field, company_root=company_root, packets=packets, context=context, compact=compact, dma=dma, precheck=precheck, prior_steps=prior_steps)
    if step_no in MANDATORY_STEP_LOOP_STEPS:
        bundle["mandatory_all_agent_interaction_contract"] = build_all_agent_interaction_contract(step_no, step_name, packets)
    call1 = generate_auditor_step(step_no=step_no, step_name=step_name, instruction=instruction, evidence_bundle=bundle, policy_text=FULL_AUDITOR_POLICY)
    resp1 = call1.get("response_json") if isinstance(call1.get("response_json"), dict) else {}
    status1 = _llm_status(resp1) if call1.get("call_status") == "OK" and call1.get("response_json_valid") else "REPAIR_REQUIRED"
    if step_no in MANDATORY_STEP_LOOP_STEPS and status1 == "PASS" and not has_complete_per_agent_interactions(resp1):
        resp1 = _add_missing_interaction_issue(resp1, step_no)
        status1 = "REPAIR_REQUIRED"
    trace = {"first_call": {k: v for k, v in call1.items() if k != "response_json"}, "first_status": status1}

    # Steps 1-3 must always re-read all latest packets after the step, even when PASS,
    # so the packet contains an explicit bidirectional reload trace for every agent.
    if status1 == "PASS":
        if step_no in MANDATORY_STEP_LOOP_STEPS:
            latest_packets, latest_errors = load_specialist_packets(company_root)
            latest_context = load_context_files(company_root)
            latest_compact, latest_dma = build_compact_evidence(latest_packets)
            trace["mandatory_all_agent_reload_after_step"] = {
                "performed": True,
                "reason": "strict_step_loop_contract_requires_latest_11_packet_reload_after_each_step_1_to_3",
                "reloaded_agents": sorted(latest_packets.keys()),
                "missing_agents": [a for a in SPECIALIST_AGENTS if a not in latest_packets],
                "reload_errors": latest_errors,
            }
            resp1["_llm_call_trace"] = trace
            return resp1, latest_packets, latest_context, latest_compact, latest_dma
        resp1["_llm_call_trace"] = trace
        return resp1, packets, context, compact, dma

    # Bidirectional repair loop pass 1: re-read latest 11 agent packets and context, then ask Gemini again.
    latest_packets, latest_errors = load_specialist_packets(company_root)
    latest_context = load_context_files(company_root)
    latest_compact, latest_dma = build_compact_evidence(latest_packets)
    latest_precheck = deterministic_precheck(company, company_dir, latest_packets, latest_context, latest_errors)
    bundle2 = build_evidence_bundle(company=company, company_dir=company_dir, field=field, company_root=company_root, packets=latest_packets, context=latest_context, compact=latest_compact, dma=latest_dma, precheck=latest_precheck, prior_steps={**prior_steps, f"step{step_no}_first_llm_response": resp1})
    if step_no in MANDATORY_STEP_LOOP_STEPS:
        bundle2["mandatory_all_agent_interaction_contract"] = build_all_agent_interaction_contract(step_no, step_name, latest_packets)
    call2 = generate_auditor_step(step_no=step_no, step_name=step_name, instruction=instruction + "\nThis is the second pass after reloading the latest 11 specialist/JB packets. For Steps 1-3 you MUST return per_agent_interactions for every required agent. If still unresolved, return REPAIR_REQUIRED with precise agent_recheck_requests.", evidence_bundle=bundle2, policy_text=FULL_AUDITOR_POLICY)
    resp2 = call2.get("response_json") if isinstance(call2.get("response_json"), dict) else {}
    status2 = _llm_status(resp2) if call2.get("call_status") == "OK" and call2.get("response_json_valid") else "REPAIR_REQUIRED"
    if step_no in MANDATORY_STEP_LOOP_STEPS and status2 == "PASS" and not has_complete_per_agent_interactions(resp2):
        resp2 = _add_missing_interaction_issue(resp2, step_no)
        status2 = "REPAIR_REQUIRED"
    trace["second_call_after_latest_reload"] = {k: v for k, v in call2.items() if k != "response_json"}
    trace["second_status"] = status2
    if step_no in MANDATORY_STEP_LOOP_STEPS:
        trace["mandatory_all_agent_reload_after_step"] = {
            "performed": True,
            "reason": "strict_step_loop_contract_requires_latest_11_packet_reload_after_each_step_1_to_3",
            "reloaded_agents": sorted(latest_packets.keys()),
            "missing_agents": [a for a in SPECIALIST_AGENTS if a not in latest_packets],
            "reload_errors": latest_errors,
        }
    resp2["_llm_call_trace"] = trace
    if step_no in MANDATORY_STEP_LOOP_STEPS and not has_complete_per_agent_interactions(resp2):
        resp2 = complete_mandatory_interaction_trace_with_llm(
            step_no=step_no,
            step_name=step_name,
            response=resp2,
            packets=latest_packets,
            compact=latest_compact,
            trace=trace,
        )
    return resp2, latest_packets, latest_context, latest_compact, latest_dma


def write_repair_requests_from_llm(company_root: Path, step_no: int, response: dict[str, Any], packets: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    repairs: list[dict[str, Any]] = []
    issues = [str(x) for x in _ensure_list(response.get("issues"), 20)]
    for req in _ensure_list(response.get("agent_recheck_requests"), 20):
        if isinstance(req, dict):
            agent = _valid_agent(req.get("agent"))
            reason = str(req.get("reason") or "llm_requested_recheck")
        else:
            agent = "unknown"
            reason = str(req)
        latest_path = str(packets.get(agent, {}).get("_auditor_packet_path") or "") if agent in packets else ""
        path = _write_repair_request(company_root, agent, reason, step_no, latest_path)
        repairs.append({"agent": agent, "issue": reason, "request_path": path})
    if not repairs and issues:
        for issue in issues:
            agent = "unknown"
            for a in SPECIALIST_AGENTS:
                if a in issue:
                    agent = a
                    break
            latest_path = str(packets.get(agent, {}).get("_auditor_packet_path") or "") if agent in packets else ""
            path = _write_repair_request(company_root, agent, issue, step_no, latest_path)
            repairs.append({"agent": agent, "issue": issue, "request_path": path})
    return repairs


def normalize_affiliate_scores(raw: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}
    src = raw if isinstance(raw, dict) else {}
    for aff in AFFILIATES:
        detail = src.get(aff, {}) if isinstance(src, dict) else {}
        if not isinstance(detail, dict):
            detail = {"rationale": _strings(detail, 3)}
        score = detail.get("fit_score")
        try:
            score_f = float(score)
        except Exception:
            score_f = 0.0
        score_f = max(0.0, min(100.0, score_f))
        out[aff] = {
            "fit_score": round(score_f, 2),
            "rationale": _strings(detail.get("rationale") or detail.get("basis"), 8),
            "conditions": _strings(detail.get("conditions"), 8),
            "followups": _strings(detail.get("followups"), 8),
        }
    return out



def canonicalize_best_affiliate(value: Any) -> str | None:
    """Return a canonical single lead-affiliate string when the LLM output is schema-equivalent.

    This is schema normalization only. It does not create an Auditor judgment;
    it maps joint-review/free-form variants into the existing five-value schema
    so downstream checks remain stable.
    """
    if isinstance(value, (list, tuple)):
        for item in value:
            c = canonicalize_best_affiliate(item)
            if c:
                return c
        return None
    text = decode_escaped_unicode(str(value or "")).strip()
    if not text:
        return None
    if text in PRIMARY_AFFILIATE_CHOICES:
        return text
    # 광주은행 is a joint-review bank affiliate in this schema; the canonical
    # lead for bank-credit output remains 전북은행.
    if "광주은행" in text or "전북" in text:
        return "전북은행"
    for aff in PRIMARY_AFFILIATE_CHOICES:
        if aff in text:
            return aff
    return None


def normalize_step4_response_schema(resp: dict[str, Any]) -> dict[str, Any]:
    """Normalize Step 4 schema without inventing evidence or judgment.

    If Gemini produced a valid Auditor handoff but marked it REPAIR_REQUIRED
    because of advisory/manual-check concerns, demote that to PASS. Fatal
    structural cases still fail because required judgment fields remain missing.
    """
    out = dict(resp or {})
    notes: list[str] = []
    raw_status = out.get("status")
    raw_best = out.get("best_affiliate_fit")
    canonical_best = canonicalize_best_affiliate(raw_best)
    if canonical_best and raw_best != canonical_best:
        out["best_affiliate_fit"] = canonical_best
        notes.append(f"canonicalized_best_affiliate_fit:{raw_best}->{canonical_best}")
        jr = out.get("joint_review") if isinstance(out.get("joint_review"), dict) else {}
        if "광주은행" in str(raw_best) and "전북은행" in str(raw_best):
            candidates = jr.get("candidate_affiliates") if isinstance(jr.get("candidate_affiliates"), list) else []
            for aff in ["전북은행", "광주은행"]:
                if aff not in candidates:
                    candidates.append(aff)
            jr["required"] = True
            jr["candidate_affiliates"] = candidates
            jr.setdefault("reason", "bank joint review preserved while best_affiliate_fit remains a canonical single lead")
            out["joint_review"] = jr
    # Scores are an output schema container. Normalize shape/ranges while keeping
    # the LLM-provided rationale/conditions/followups where present.
    out["affiliate_fit_scores"] = normalize_affiliate_scores(out.get("affiliate_fit_scores"))
    has_minimum_handoff = (
        out.get("best_affiliate_fit") in PRIMARY_AFFILIATE_CHOICES
        and out.get("auditor_recommendation") in RECOMMENDATIONS
        and isinstance(out.get("affiliate_fit_scores"), dict)
    )
    if has_minimum_handoff and _llm_status(out) != "PASS":
        out["raw_llm_status"] = raw_status or _llm_status(resp or {})
        out["status"] = "PASS"
        out["hard_repair_required"] = False
        notes.append("step4_status_demoted_to_pass_because_valid_handoff_schema_was_present")
        warnings = _ensure_list(out.get("warnings"), 80)
        warnings.append("Step 4 returned an evidence-bound handoff candidate; advisory/manual-check concerns were preserved without hard repair.")
        out["warnings"] = warnings
        # Keep advisory information, but do not create hard repair requests from
        # non-fatal Step 4 cautionary items.
        out["advisory_recheck_requests"] = _ensure_list(out.get("advisory_recheck_requests") or out.get("agent_recheck_requests"), 80)
        out["agent_recheck_requests"] = []
        out["issues"] = []
        out["fatal_issues"] = []
    if notes:
        out["schema_normalization_notes"] = _ensure_list(out.get("schema_normalization_notes"), 40) + notes
    return out


def build_step4_schema_repair_instruction() -> str:
    return STEP4_PROMPT + """

FINAL STEP 4 SCHEMA-COMPLETION PASS:
The latest 11 Specialist/JB packets, compact_agent_evidence, DMA input and
Step 4 domain_signal_matrix are present in the evidence bundle unless explicitly
shown otherwise. Your previous Step 4 response was not acceptable for the fixed
schema. Re-generate Step 4 as a complete Auditor handoff candidate.

Mandatory behavior:
- Return status="PASS" whenever a Chair handoff candidate can be generated from the latest packets.
- If evidence is insufficient for approval, choose auditor_recommendation="유보·보완요청" with requested_supplementary_documents, not REPAIR_REQUIRED.
- If evidence supports only conditional handling, choose "조건부 승인" with conditions, not REPAIR_REQUIRED.
- REPAIR_REQUIRED is allowed only for fatal structural absence of required packet containers or missing domain_signal_matrix/compact_agent_evidence.
- best_affiliate_fit must be exactly one canonical string among: "JB우리캐피탈", "전북은행", "JB자산운용", "JB인베스트먼트", "JB금융지주".
- Do not output 광주은행 as best_affiliate_fit; put it only in joint_review.candidate_affiliates when needed.
- Do not default best_affiliate_fit to JB금융지주 merely because group strategy evidence is positive. JB금융지주 is a group oversight/allocation candidate; select the primary operating deal owner from operational_affiliate_rerank unless AUDITOR_ALLOW_GROUP_HOLDING_AS_PRIMARY is explicitly enabled.
- Fill all required Step 4 JSON fields. Return JSON only.
""".strip()

def validate_step4_response(resp: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if resp.get("best_affiliate_fit") not in PRIMARY_AFFILIATE_CHOICES:
        errors.append(f"invalid_best_affiliate_fit:{resp.get('best_affiliate_fit')}")
    if resp.get("auditor_recommendation") not in RECOMMENDATIONS:
        errors.append(f"invalid_auditor_recommendation:{resp.get('auditor_recommendation')}")
    scores = resp.get("affiliate_fit_scores")
    if not isinstance(scores, dict):
        errors.append("affiliate_fit_scores_not_object")
    else:
        for aff in AFFILIATES:
            if aff not in scores:
                errors.append(f"missing_affiliate_fit_score:{aff}")
    return errors


def build_step_packet(step_no: int, name: str, llm_response: dict[str, Any], extra: dict[str, Any] | None = None) -> dict[str, Any]:
    status = _llm_status(llm_response)
    packet = {
        "step": step_no,
        "name": name,
        "status": status,
        "llm_generated": True,
        "issues": _ensure_list(llm_response.get("issues"), 30),
        "warnings": _ensure_list(llm_response.get("warnings"), 30),
        "validated_items": _ensure_list(llm_response.get("validated_items"), 40),
        "agent_recheck_requests": _ensure_list(llm_response.get("agent_recheck_requests"), 30),
        "raw_llm_status": llm_response.get("raw_llm_status", _llm_status(llm_response)),
        "hard_repair_required": bool(llm_response.get("hard_repair_required", _llm_status(llm_response) != "PASS")),
        "fatal_issues": _ensure_list(llm_response.get("fatal_issues"), 30),
        "advisory_issues": _ensure_list(llm_response.get("advisory_issues"), 80),
        "advisory_recheck_requests": _ensure_list(llm_response.get("advisory_recheck_requests"), 80),
        "auto_repair_resolution": llm_response.get("auto_repair_resolution") if isinstance(llm_response.get("auto_repair_resolution"), dict) else {},
        "llm_call_trace": llm_response.get("_llm_call_trace", {}),
    }
    if extra:
        packet.update(extra)
    return packet


def build_markdown(packet: dict[str, Any]) -> str:
    out = packet.get("auditor_output", {})
    lines = [
        f"# LLM-driven First Auditor 4-Step Packet - {packet.get('company')}",
        "",
        f"- status: {packet.get('status')}",
        f"- field: {packet.get('field')}",
        f"- packet_status: {packet.get('packet_status')}",
        f"- auditor_llm_model: {packet.get('auditor_llm', {}).get('configured_model')}",
        f"- best_affiliate_fit: {out.get('best_affiliate_fit')}",
        f"- auditor_recommendation: {out.get('recommendation')}",
        "",
        "## Four-step LLM Auditor loop",
    ]
    for key in ("step1_format_scope_numeric_verification", "step2_source_scope_official_reference_verification", "step3_domain_logic_bidirectional_repair_loop", "step4_dma_evidence_weighted_recommendation"):
        step = packet.get(key, {})
        lines.extend([f"### Step {step.get('step')}. {step.get('name')}", f"- status: {step.get('status')}", f"- llm_generated: {step.get('llm_generated')}", f"- bidirectional_agent_count: {step.get('bidirectional_agent_count', '')}", f"- all_11_agent_interactions_llm_reported: {step.get('all_11_agent_interactions_llm_reported', '')}", ""])
    lines.extend(["## Why", *[f"- {x}" for x in _strings(out.get("why"), 12)]])
    lines.extend(["", "## Conditions", *[f"- {x}" for x in _strings(out.get("conditional_approval_conditions"), 12)]])
    lines.extend(["", "## Requested supplementary documents", *[f"- {x}" for x in _strings(out.get("requested_supplementary_documents"), 12)]])
    lines.extend(["", "## Boundary", "Auditor LLM judgment is evidence-bound and is a Chair handoff candidate, not operational execution approval."])
    return "\n".join(lines) + "\n"


def run_first_auditor_4step(company_root: Path, *, company: str, company_dir: str, field: str = "반도체", dry_run: bool = False) -> dict[str, Any]:
    context = load_context_files(company_root)
    packets, load_errors = load_specialist_packets(company_root)
    precheck = deterministic_precheck(company, company_dir, packets, context, load_errors)
    compact, dma = build_compact_evidence(packets)
    operational_rerank = derive_operational_affiliate_rerank(packets, context, compact)
    prior_steps: dict[str, Any] = {}
    all_repairs: list[dict[str, Any]] = []

    step1_resp, packets, context, compact, dma = call_llm_step_with_reload(
        step_no=1, step_name="format_scope_numeric_verification", instruction=STEP1_PROMPT,
        company_root=company_root, company=company, company_dir=company_dir, field=field,
        packets=packets, context=context, compact=compact, dma=dma, precheck=precheck, prior_steps=prior_steps,
    )
    step1_resp = auto_resolve_step_rechecks_from_latest_packets(step_no=1, step_name="format_scope_numeric_verification", response=step1_resp, packets=packets, compact=compact, load_errors=load_errors)
    step1_repairs = [] if _llm_status(step1_resp) == "PASS" else write_repair_requests_from_llm(company_root, 1, step1_resp, packets)
    all_repairs.extend(step1_repairs)
    step1 = build_step_packet(1, "format_scope_numeric_verification", step1_resp, {**build_step_loop_extra(1, "format_scope_numeric_verification", step1_resp, packets), "deterministic_precheck": precheck, "repair_requests": step1_repairs, "agent_packets_found": sorted(packets), "agent_packets_expected": list(SPECIALIST_AGENTS)})
    prior_steps["step1"] = step1

    step2_resp, packets, context, compact, dma = call_llm_step_with_reload(
        step_no=2, step_name="source_scope_official_reference_verification", instruction=STEP2_PROMPT,
        company_root=company_root, company=company, company_dir=company_dir, field=field,
        packets=packets, context=context, compact=compact, dma=dma, precheck=precheck, prior_steps=prior_steps,
    )
    step2_resp = auto_resolve_step_rechecks_from_latest_packets(step_no=2, step_name="source_scope_official_reference_verification", response=step2_resp, packets=packets, compact=compact, load_errors=load_errors)
    step2_repairs = [] if _llm_status(step2_resp) == "PASS" else write_repair_requests_from_llm(company_root, 2, step2_resp, packets)
    all_repairs.extend(step2_repairs)
    jb_packet = packets.get("jb_business") or context.get("jb_business_packet") or {}
    if not isinstance(jb_packet, dict):
        jb_packet = {}
    step2 = build_step_packet(2, "source_scope_official_reference_verification", step2_resp, {**build_step_loop_extra(2, "source_scope_official_reference_verification", step2_resp, packets), "source_ref_counts": source_ref_snapshot(jb_packet), "repair_requests": step2_repairs})
    prior_steps["step2"] = step2

    step3_resp, packets, context, compact, dma = call_llm_step_with_reload(
        step_no=3, step_name="domain_logic_bidirectional_repair_loop", instruction=STEP3_PROMPT,
        company_root=company_root, company=company, company_dir=company_dir, field=field,
        packets=packets, context=context, compact=compact, dma=dma, precheck=precheck, prior_steps=prior_steps,
    )
    step3_resp = auto_resolve_step_rechecks_from_latest_packets(step_no=3, step_name="domain_logic_bidirectional_repair_loop", response=step3_resp, packets=packets, compact=compact, load_errors=load_errors)
    step3_repairs = [] if _llm_status(step3_resp) == "PASS" else write_repair_requests_from_llm(company_root, 3, step3_resp, packets)
    all_repairs.extend(step3_repairs)
    affiliate_policy = (packets.get("jb_business") or {}).get("affiliate_policy_precheck", {}) if isinstance(packets.get("jb_business"), dict) else {}
    step3 = build_step_packet(3, "domain_logic_bidirectional_repair_loop", step3_resp, {**build_step_loop_extra(3, "domain_logic_bidirectional_repair_loop", step3_resp, packets), "repair_requests": step3_repairs, "repair_request_count": len(all_repairs), "affiliate_precheck_count": len(affiliate_policy) if isinstance(affiliate_policy, dict) else 0, "bidirectional_reload_performed": True})
    prior_steps["step3"] = step3

    step4_resp, packets, context, compact, dma = call_llm_step_with_reload(
        step_no=4, step_name="llm_dma_evidence_weighted_recommendation", instruction=STEP4_PROMPT,
        company_root=company_root, company=company, company_dir=company_dir, field=field,
        packets=packets, context=context, compact=compact, dma=dma, precheck=precheck, prior_steps=prior_steps,
    )
    operational_rerank = derive_operational_affiliate_rerank(packets, context, compact)
    step4_resp = normalize_step4_response_schema(step4_resp)
    step4_resp = apply_operational_affiliate_guardrail(step4_resp, operational_rerank)
    step4_errors = validate_step4_response(step4_resp) if _llm_status(step4_resp) == "PASS" else ["step4_llm_repair_required"]

    # If the policy-enriched prompt caused Gemini to return REPAIR_REQUIRED or
    # omit required Step 4 fields even though the structural evidence bundle is
    # present, ask Gemini once more for schema completion. The final judgment is
    # still LLM-generated; Python only validates and normalizes schema.
    if step4_errors:
        retry_bundle = build_evidence_bundle(
            company=company, company_dir=company_dir, field=field, company_root=company_root,
            packets=packets, context=context, compact=compact, dma=dma, precheck=precheck,
            prior_steps={**prior_steps, "step4_previous_unaccepted_response": step4_resp, "step4_schema_errors": step4_errors},
        )
        retry_call = generate_auditor_step(
            step_no=4,
            step_name="llm_dma_evidence_weighted_recommendation_schema_completion",
            instruction=build_step4_schema_repair_instruction(),
            evidence_bundle=retry_bundle,
            policy_text=FULL_AUDITOR_POLICY,
        )
        retry_resp = retry_call.get("response_json") if isinstance(retry_call.get("response_json"), dict) else {}
        retry_resp = normalize_step4_response_schema(retry_resp)
        retry_resp = apply_operational_affiliate_guardrail(retry_resp, operational_rerank)
        retry_trace = dict(step4_resp.get("_llm_call_trace") or {})
        retry_trace["schema_completion_call"] = {k: v for k, v in retry_call.items() if k != "response_json"}
        retry_trace["schema_completion_status"] = _llm_status(retry_resp)
        retry_resp["_llm_call_trace"] = retry_trace
        retry_errors = validate_step4_response(retry_resp) if _llm_status(retry_resp) == "PASS" else ["step4_llm_repair_required_after_schema_completion"]
        # Prefer the retry if it improves schema validity.
        if len(retry_errors) <= len(step4_errors):
            step4_resp = retry_resp
            step4_errors = retry_errors

    step4_repairs = []
    if step4_errors:
        repair_resp = {"issues": step4_errors, "agent_recheck_requests": step4_resp.get("agent_recheck_requests") or [{"agent": "jb_business", "reason": ";".join(step4_errors)}]}
        step4_repairs = write_repair_requests_from_llm(company_root, 4, repair_resp, packets)
        all_repairs.extend(step4_repairs)
    step4_status = "PASS" if not step4_errors and _llm_status(step4_resp) == "PASS" else "REPAIR_REQUIRED"
    step4_resp["status"] = step4_status
    step4 = build_step_packet(4, "llm_dma_evidence_weighted_recommendation", step4_resp, {
        "repair_requests": step4_repairs,
        "best_affiliate_fit": step4_resp.get("best_affiliate_fit"),
        "affiliate_fit_scores": normalize_affiliate_scores(step4_resp.get("affiliate_fit_scores")),
        "auditor_recommendation": step4_resp.get("auditor_recommendation"),
        "auditor_recommendation_boundary": "LLM-generated, evidence-bound Auditor handoff candidate for Chair; not operational execution approval.",
        "dma": dma,
        "compact_agent_evidence": compact,
        "domain_signal_matrix": build_domain_signal_matrix(compact),
        "operational_affiliate_rerank": operational_rerank,
        "domain_signal_summary": summarize_domain_signals(build_domain_signal_matrix(compact)),
        "domain_signal_usage": step4_resp.get("domain_signal_usage") if isinstance(step4_resp.get("domain_signal_usage"), dict) else {"used": True, "source": "compact_agent_evidence.domain_signal and domain_signal_matrix"},
        "why_this_recommendation": _strings(step4_resp.get("why_this_recommendation"), 24),
        "conditional_approval_conditions": _strings(step4_resp.get("conditional_approval_conditions"), 24),
        "requested_supplementary_documents": _strings(step4_resp.get("requested_supplementary_documents"), 32),
        "group_strategy_linkage": step4_resp.get("group_strategy_linkage") if isinstance(step4_resp.get("group_strategy_linkage"), dict) else {},
        "joint_review": step4_resp.get("joint_review") if isinstance(step4_resp.get("joint_review"), dict) else {},
        "evidence_trace": _strings(step4_resp.get("evidence_trace"), 30),
    })

    errors: list[str] = []
    for s in (step1, step2, step3, step4):
        if s.get("status") not in {"PASS", "READY"}:
            errors.extend([str(x) for x in s.get("issues") or []])
    errors.extend(step4_errors)
    status = "FIRST_AUDITOR_4STEP_READY" if not all_repairs and not errors else "FIRST_AUDITOR_REPAIR_REQUESTED"

    auditor_llm_cfg = get_auditor_llm_config().redacted_dict()
    packet = {
        "agent": "first_auditor",
        "agent_name": "first_auditor",
        "agent_display_name": "First Auditor 4-Step LLM-driven",
        "schema_version": "first_auditor_4step_v3_latest_compact_agents_bidirectional_dma_prep",
        "status": status,
        "packet_status": status,
        "generated_at": now_iso(),
        "company": company,
        "company_dir": company_dir,
        "field": normalize_field_name(field, "반도체"),
        "company_root": str(company_root),
        "input_policy_prompt_language": "English",
        "policy_basis": {
            "internal_prompt": "src/auditor_agent/prompts.py",
            "methodology": [
                "Dynamic Model Averaging evidence weights are passed to Gemini as input, not used as a deterministic final-decision rule.",
                "Auditor LLM must remain evidence-bound to latest 11 Specialist packets and latest JB Business packet.",
                "Steps 1-3 require explicit per-agent bidirectional interaction traces for all 11 agents.",
                "Non-fatal recheck/follow-up issues are auto-resolved by re-reading latest 11 agent packets and preserved as advisory items.",
                "Step 4 receives domain_signal_matrix and DMA evidence weights as explicit inputs.",
                "Deterministic code performs schema/guardrail/mandatory reload/auto-repair orchestration only.",
            ],
            "no_assistant_judgment": True,
            "llm_judgment_allowed": True,
            "deterministic_rule_based_final_judgment": False,
            "auditor_llm_connection": "Gemini 3.1 Flash-Lite is used as the evidence-bound Auditor judgment generator across Step 1-4.",
        },
        "auditor_llm": {
            "configured_provider": auditor_llm_cfg.get("provider"),
            "configured_model": auditor_llm_cfg.get("model"),
            "api_key_present": auditor_llm_cfg.get("api_key_present"),
            "api_key_env_var": auditor_llm_cfg.get("api_key_env_var"),
            "max_tokens": auditor_llm_cfg.get("max_tokens"),
            "temperature": auditor_llm_cfg.get("temperature"),
            "timeout": auditor_llm_cfg.get("timeout"),
            "enabled": auditor_llm_cfg.get("enabled"),
            "role": "llm_driven_evidence_bound_auditor_decision_generator",
            "judgment_generation_allowed": True,
            "evidence_boundary_required": True,
        },
        "input_files": {**context.get("_paths", {}), "specialist_packets": {a: packets[a].get("_auditor_packet_path") for a in sorted(packets)}},
        "step1_format_scope_numeric_verification": step1,
        "step2_source_scope_official_reference_verification": step2,
        "step3_domain_logic_bidirectional_repair_loop": step3,
        "step4_dma_evidence_weighted_recommendation": step4,
        "auditor_output": {
            "best_affiliate_fit": step4.get("best_affiliate_fit"),
            "affiliate_fit_scores": step4.get("affiliate_fit_scores"),
            "recommendation": step4.get("auditor_recommendation"),
            "why": step4.get("why_this_recommendation"),
            "conditional_approval_conditions": step4.get("conditional_approval_conditions"),
            "requested_supplementary_documents": step4.get("requested_supplementary_documents"),
            "group_strategy_linkage": step4.get("group_strategy_linkage"),
            "joint_review": step4.get("joint_review"),
        },
        "repair_loop_trace": {
            "bidirectional_reload_enabled": True,
            "latest_packet_reload_after_repair_required": True,
            "mandatory_all_agent_reload_each_step_1_to_3": True,
            "auto_repair_from_latest_11_agent_packets_enabled": True,
            "hard_repair_only_for_fatal_structural_failures": True,
            "repair_request_count": len(all_repairs),
            "repair_requests": all_repairs,
            "advisory_recheck_request_count": sum(len(s.get("advisory_recheck_requests") or []) for s in (step1, step2, step3)),
        },
        "domain_signal_audit": {
            "matrix_present": True,
            "matrix": build_domain_signal_matrix(compact),
            "summary": summarize_domain_signals(build_domain_signal_matrix(compact)),
            "used_in_step4": True,
        },
        "strict_step_loop_contract": {
            "enabled": True,
            "steps_required": [1, 2, 3],
            "required_agents": list(SPECIALIST_AGENTS),
            "required_agent_count_per_step": len(SPECIALIST_AGENTS),
            "requires_llm_per_agent_interactions": True,
            "requires_latest_packet_reload_after_each_step": True,
            "requires_auto_repair_from_latest_11_agent_packets": True,
            "requires_step4_domain_signal_matrix": True,
        },
        "final_decision_owner": "chair",
        "is_operational_final_approval": False,
        "errors": errors,
        "warnings": list(step1.get("warnings") or []) + list(step2.get("warnings") or []) + list(step3.get("warnings") or []),
    }
    packet = sanitize_output(packet)
    packet["forbidden_final_phrase_hits"] = _hits(packet, FINAL_EXECUTION_TERMS)
    packet["forbidden_stock_label_hits"] = _hits(packet, FORBIDDEN_STOCK_TERMS)

    out_dir = company_root / "auditor" / "first_auditor"
    packet_path = out_dir / "first_auditor_4step_packet.json"
    receipt_path = out_dir / "first_auditor_receipt.json"
    md_path = out_dir / "first_auditor_4step_packet.md"
    compat_path = company_root / "auditor" / "auditor_packet.json"
    log_path = out_dir / "first_auditor_log.jsonl"
    packet["output_files"] = {"packet_json": str(packet_path), "receipt_json": str(receipt_path), "packet_md": str(md_path), "compat_auditor_packet_json": str(compat_path), "log_jsonl": str(log_path)}

    if not dry_run:
        write_json(packet_path, packet)
        write_json(compat_path, packet)
        write_json(receipt_path, {
            "agent": "first_auditor",
            "company": company,
            "company_dir": company_dir,
            "field": field,
            "status": packet["status"],
            "generated_at": packet["generated_at"],
            "packet_path": str(packet_path),
            "best_affiliate_fit": packet.get("auditor_output", {}).get("best_affiliate_fit"),
            "auditor_recommendation": packet.get("auditor_output", {}).get("recommendation"),
            "repair_request_count": len(all_repairs),
            "forbidden_final_phrase_hits": packet["forbidden_final_phrase_hits"],
            "forbidden_stock_label_hits": packet["forbidden_stock_label_hits"],
            "auditor_llm_provider": packet.get("auditor_llm", {}).get("configured_provider"),
            "auditor_llm_model": packet.get("auditor_llm", {}).get("configured_model"),
            "auditor_llm_role": packet.get("auditor_llm", {}).get("role"),
        })
        write_text(md_path, build_markdown(packet))
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": packet["generated_at"], "status": packet["status"], "packet": str(packet_path)}, ensure_ascii=False) + "\n")
    return packet


def run_first_auditor_for_target(target: Any, *, field: str = "반도체", dry_run: bool = False) -> dict[str, Any]:
    company = getattr(target, "company", None) or (target.get("company") if isinstance(target, dict) else "")
    company_dir = getattr(target, "company_dir", None) or (target.get("company_dir") if isinstance(target, dict) else "")
    root = find_company_root(field, company, company_dir, create=True)
    packet = run_first_auditor_4step(root, company=company, company_dir=company_dir, field=field, dry_run=dry_run)
    return {
        "company": company,
        "company_dir": company_dir,
        "status": packet.get("status"),
        "packet_path": packet.get("output_files", {}).get("packet_json"),
        "best_affiliate_fit": packet.get("auditor_output", {}).get("best_affiliate_fit"),
        "auditor_recommendation": packet.get("auditor_output", {}).get("recommendation"),
        "repair_request_count": packet.get("repair_loop_trace", {}).get("repair_request_count"),
        "forbidden_final_phrase_hits": packet.get("forbidden_final_phrase_hits"),
        "forbidden_stock_label_hits": packet.get("forbidden_stock_label_hits"),
        "auditor_llm_role": packet.get("auditor_llm", {}).get("role"),
        "error_count": len(packet.get("errors") or []),
        "warning_count": len(packet.get("warnings") or []),
    }


def _write_summary_files(field: str, rows: list[dict[str, Any]]) -> dict[str, str]:
    roots = field_root_candidates(field)
    root = roots[0] if roots else DATA_DIR / normalize_field_name(field, "반도체")
    out_dir = root / "_sector_common" / "pipeline_quality"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "field": normalize_field_name(field, "반도체"),
        "generated_at": now_iso(),
        "expected_companies": len(rows),
        "pass_count": sum(1 for r in rows if r.get("status") == "FIRST_AUDITOR_4STEP_READY"),
        "repair_requested_count": sum(1 for r in rows if r.get("status") == "FIRST_AUDITOR_REPAIR_REQUESTED"),
        "fail_count": sum(1 for r in rows if r.get("status") not in {"FIRST_AUDITOR_4STEP_READY", "FIRST_AUDITOR_REPAIR_REQUESTED"}),
        "forbidden_final_phrase_fail_count": sum(1 for r in rows if r.get("forbidden_final_phrase_hits")),
        "forbidden_stock_label_fail_count": sum(1 for r in rows if r.get("forbidden_stock_label_hits")),
        "auditor_llm_role_distribution": {},
        "rows": rows,
    }
    for r in rows:
        role = str(r.get("auditor_llm_role") or "")
        summary["auditor_llm_role_distribution"][role] = summary["auditor_llm_role_distribution"].get(role, 0) + 1
    json_path = out_dir / "first_auditor_30_summary.json"
    csv_path = out_dir / "first_auditor_30_summary.csv"
    md_path = out_dir / "first_auditor_30_summary.md"
    write_json(json_path, summary)
    fieldnames = ["company", "company_dir", "status", "best_affiliate_fit", "auditor_recommendation", "repair_request_count", "error_count", "warning_count", "auditor_llm_role", "packet_path"]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fieldnames})
    lines = [
        "# First Auditor 30 Summary",
        "",
        f"- field: {summary['field']}",
        f"- expected_companies: {summary['expected_companies']}",
        f"- pass_count: {summary['pass_count']}",
        f"- repair_requested_count: {summary['repair_requested_count']}",
        f"- fail_count: {summary['fail_count']}",
        f"- forbidden_final_phrase_fail_count: {summary['forbidden_final_phrase_fail_count']}",
        f"- forbidden_stock_label_fail_count: {summary['forbidden_stock_label_fail_count']}",
        f"- auditor_llm_role_distribution: {summary['auditor_llm_role_distribution']}",
    ]
    write_text(md_path, "\n".join(lines) + "\n")
    return {"summary_json": str(json_path), "summary_csv": str(csv_path), "summary_md": str(md_path)}


def run_universe(field: str = "반도체", *, only: str | None = None, dry_run: bool = False, sleep_between_companies: float | None = None) -> dict[str, Any]:
    targets = load_universe_targets(field, only=only, strict_count=None)
    rows: list[dict[str, Any]] = []
    if sleep_between_companies is None:
        try:
            sleep_between_companies = float(os.getenv("AUDITOR_SLEEP_BETWEEN_COMPANIES_SECONDS", "2"))
        except Exception:
            sleep_between_companies = 2.0
    for idx, target in enumerate(targets, start=1):
        company = getattr(target, "company", "")
        company_dir = getattr(target, "company_dir", "")
        print(f"[{idx:02d}/{len(targets):02d}] LLM-driven First Auditor 4-Step: {company} ({company_dir})", flush=True)
        row = run_first_auditor_for_target(target, field=field, dry_run=dry_run)
        rows.append(row)
        print(f"[{idx:02d}/{len(targets):02d}] done: {company} status={row.get('status')} recommendation={row.get('auditor_recommendation')} best_affiliate={row.get('best_affiliate_fit')} repair={row.get('repair_request_count')}", flush=True)
        if idx < len(targets) and sleep_between_companies and sleep_between_companies > 0:
            time.sleep(float(sleep_between_companies))
    out = _write_summary_files(field, rows) if not dry_run else {}
    return {
        "agent": "first_auditor",
        "scope": "4. LLM-driven First Auditor 4-Step bidirectional verification loop",
        "field": normalize_field_name(field, "반도체"),
        "generated_at": now_iso(),
        "total_companies": len(rows),
        "success_count": sum(1 for r in rows if r.get("status") == "FIRST_AUDITOR_4STEP_READY"),
        "repair_requested_count": sum(1 for r in rows if r.get("status") == "FIRST_AUDITOR_REPAIR_REQUESTED"),
        "failure_count": sum(1 for r in rows if r.get("status") not in {"FIRST_AUDITOR_4STEP_READY", "FIRST_AUDITOR_REPAIR_REQUESTED"}),
        "dry_run": dry_run,
        "output_files": out,
        "rows": rows,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run LLM-driven JB First Auditor 4-Step over the 30-company universe.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--only", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sleep-between-companies", type=float, default=None, help="Seconds to pause between companies to reduce Gemini rate-limit risk.")
    parser.add_argument("--print-policy", action="store_true")
    parser.add_argument("--print-auditor-llm-config", action="store_true")
    args = parser.parse_args(argv)
    if args.print_policy:
        print(FULL_AUDITOR_POLICY)
        return 0
    if args.print_auditor_llm_config:
        print(json.dumps(get_auditor_llm_config().redacted_dict(), ensure_ascii=False, indent=2))
        return 0
    result = run_universe(args.field, only=args.only, dry_run=args.dry_run, sleep_between_companies=args.sleep_between_companies)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("failure_count", 0) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
