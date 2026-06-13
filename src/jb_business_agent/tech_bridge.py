# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge backfilled Tech/IP specialist evidence into JB Business Agent.

This module is deterministic post-processing only.  It reads the
``tech_jb_bridge_input_backfilled.json`` generated after the KIPRIS Plus
citation backfill and injects it into the JB Business packet as a specialist
input for JB인베스트먼트 and JB금융지주.

Responsibility boundary
-----------------------
- It does not read or depend on legacy ``tech_chair_summary.json``.
- It does not change Chair/Auditor output files.
- It does not make final 승인/조건부 승인/유보·보완요청/부결 decisions.
- It only adds a preliminary specialist bridge for downstream JB Business,
  Auditor, and Chair stages.
"""

import json
import math
from pathlib import Path
from typing import Any, Mapping

try:
    from common.data_paths import (
        DATA_DIR,
        KNOWN_COMPANY_DIR_TO_NAME,
        company_name,
        company_slug,
        normalize_field_name,
        safe_name,
    )
    from common.output_paths import rel_project_path
except Exception:  # pragma: no cover
    DATA_DIR = Path.cwd() / "data"
    KNOWN_COMPANY_DIR_TO_NAME: dict[str, str] = {}

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        text = str(value or default or "output").replace("/", "_").replace("\\", "_")
        return text or default

    def company_slug(value: Any, default: str | None = None) -> str:
        return safe_name(value or default or "company")

    def company_name(value: Any) -> str:
        return safe_name(value or "company")

    def rel_project_path(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(Path.cwd().resolve()))
        except Exception:
            return str(path)

from .schemas import (
    CONDITIONAL_CANDIDATE,
    REJECT_CANDIDATE,
    SUPPLEMENT_REQUEST_CANDIDATE,
    candidate_label_ko,
)

BRIDGE_KEY = "tech_bridge"
BRIDGE_METRIC_NAME = "tech_bridge"
AGENT_KEY = "tech"

INVESTMENT_AFFILIATES = ("JB인베스트먼트",)
GROUP_AFFILIATES = ("JB금융지주",)
BANK_AFFILIATES = ("전북은행", "광주은행")
CAPITAL_AFFILIATES = ("JB우리캐피탈",)
ASSET_MANAGEMENT_AFFILIATES = ("JB자산운용",)

DECISION_BOUNDARY_NOTE = (
    "Tech bridge는 최종 승인/조건부 승인/유보·보완요청/부결을 결정하지 않는다. "
    "KIPRIS Plus citation backfill 기반 Tech/IP specialist evidence를 JB인베스트먼트와 "
    "JB금융지주의 계열사 적합도 검토에 보조근거로 연결한다. 최종 판단은 JB Business/JB Agent, "
    "Auditor, Chair가 수행한다."
)

METHODOLOGY_BASIS = [
    {
        "id": "HARHOFF_SCHERER_VOPEL_PATENT_VALUE",
        "bridge_use": "특허 인용, 패밀리, 권리 이벤트를 patent value proxy로 해석하되 단일 지표로 최종 판단하지 않는다.",
    },
    {
        "id": "OECD_PATENT_QUALITY_INDICATORS",
        "bridge_use": "citation, family size, claims 등 patent quality 지표를 다차원 IP evidence로 사용한다.",
    },
    {
        "id": "TESTONI_PATENT_TEXT_ACQUISITION_TECH_RELATEDNESS",
        "bridge_use": "특허 텍스트/기술 포트폴리오 유사성은 전략투자와 M&A/회수 가능성의 보조근거로만 연결한다.",
    },
    {
        "id": "IFC_BPI_FRANCE_DEEP_TECH_FINANCING_STAGE_GATES",
        "bridge_use": "기술검증, PoC, 첫 상업계약, 초기 상업화, scale-up 근거는 Customer/Finance/Valuation과 교차확인한다.",
    },
]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    return payload if isinstance(payload, dict) else {}


def _read_json_if_exists(path: Path | None) -> dict[str, Any]:
    if not path or not Path(path).exists():
        return {}
    try:
        return _read_json(Path(path))
    except Exception:
        return {}


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _str_list(value: Any) -> list[str]:
    out: list[str] = []
    for item in _as_list(value):
        text = str(item or "").strip()
        if text and text not in out:
            out.append(text)
    return out


def _append_unique(items: list[Any], value: Any) -> None:
    if value and value not in items:
        items.append(value)


def _to_float(value: Any, default: float | None = None) -> float | None:
    if value in (None, ""):
        return default
    try:
        number = float(str(value).replace(",", ""))
    except Exception:
        return default
    if math.isnan(number) or math.isinf(number):
        return default
    return number


def _to_int(value: Any, default: int = 0) -> int:
    number = _to_float(value)
    if number is None:
        return default
    try:
        return int(number)
    except Exception:
        return default


def _clamp(value: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def _field_dir(field: str) -> Path:
    return DATA_DIR / safe_name(normalize_field_name(field or "반도체", "반도체"), "반도체")


def _folder_candidates(company_dir: str, company: str) -> list[str]:
    values = [
        company,
        company_dir,
        company_name(company),
        company_name(company_dir),
        company_slug(company),
        company_slug(company_dir),
        KNOWN_COMPANY_DIR_TO_NAME.get(company_dir, ""),
    ]
    out: list[str] = []
    for value in values:
        text = str(value or "").strip()
        if text and text not in out:
            out.append(text)
        safe = safe_name(text, text or "company")
        if safe and safe not in out:
            out.append(safe)
    return out



def infer_tech_agent_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    root = _field_dir(field)
    names = _folder_candidates(company_dir, company)
    file_names = [
        "tech_agent_packet.json",
        f"{safe_name(company_dir, company_dir)}_tech_agent_packet.json",
        f"{safe_name(company, company)}_tech_agent_packet.json",
        f"{safe_name(company_dir, company_dir)}_tech.json",
    ]
    for folder in names:
        for file_name in file_names:
            path = root / folder / "tech" / file_name
            if path.exists() and path.is_file():
                return path
    try:
        for path in sorted(root.glob("*/tech/tech_agent_packet.json")):
            if "_sector_common" in path.parts or "_global_common" in path.parts:
                continue
            payload = _read_json_if_exists(path)
            keys = {str(payload.get("company") or "").strip(), str(payload.get("company_dir") or "").strip(), path.parts[-3] if len(path.parts) >= 3 else ""}
            keys.update({safe_name(k, k) for k in list(keys) if k})
            if set(names).intersection({k for k in keys if k}):
                return path
    except Exception:
        pass
    return None


def _bridge_from_tech_agent_packet(packet: Mapping[str, Any], packet_path: Path) -> dict[str, Any]:
    metrics = _as_dict(packet.get("tech_csv_input_context")) or _as_dict(packet.get("key_metrics")) or _as_dict(packet.get("metrics"))
    domain_label = str(packet.get("domain_label") or "insufficient")
    domain_signal = _to_float(packet.get("domain_signal"), 0.0) or 0.0
    ip_score = (
        metrics.get("ip_evidence_composite_score") or metrics.get("ip_evidence_score") or
        metrics.get("bibliographic_patent_rows") or packet.get("ip_evidence_score")
    )
    return {
        "schema_version": "tech_agent_packet_to_jb_bridge_v1.0",
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "bridge_features": {
            "ip_evidence_score": ip_score,
            "ip_bridge_signal": packet.get("ip_bridge_signal") or domain_label,
            "citation_feature_status": metrics.get("citation_feature_status") or "from_tech_agent_packet",
            "citation_record_count": metrics.get("citation_rows") or metrics.get("citation_record_count"),
        },
        "affiliate_implications": {
            "primary_affiliate_implications": {
                "jb_investment": {"fit_signal": domain_label, "reason": "Tech Agent packet 기반 기술/IP 적합도 보조 신호", "required_cross_checks": ["customer_contract", "valuation", "risk"]},
                "jb_financial_holding": {"fit_signal": domain_label, "reason": "Tech Agent packet 기반 그룹 전략/기술 포트폴리오 보조 신호", "required_cross_checks": ["macro", "market", "risk"]},
            },
            "secondary_affiliate_implications": {
                "jeonbuk_bank_gwangju_bank": {"reason": "기술/IP 신호는 은행 여신에서 재무·담보·고객계약과 교차 확인한다."},
                "jb_woori_capital": {"reason": "기술/IP 신호는 설비금융에서 CAPEX·리스·담보성과 교차 확인한다."},
                "jb_asset_management": {"reason": "기술/IP 신호는 포트폴리오 편입에서 유동성·시장·밸류에이션과 교차 확인한다."},
            },
        },
        "required_cross_agent_inputs": {"customer_contract": True, "valuation": True, "risk": True},
        "decision_boundary_note": DECISION_BOUNDARY_NOTE,
        "jb_business_use": {"not_final_decision": True},
        "source_agent_packet": rel_project_path(packet_path),
    }

def infer_tech_bridge_input_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    root = _field_dir(field)
    names = _folder_candidates(company_dir, company)
    file_names = [
        "tech_jb_bridge_input_backfilled.json",
        f"{safe_name(company_dir, company_dir)}_tech_jb_bridge_input_backfilled.json",
        f"{safe_name(company, company)}_tech_jb_bridge_input_backfilled.json",
    ]
    for folder in names:
        for file_name in file_names:
            path = root / folder / "tech" / file_name
            if path.exists() and path.is_file():
                return path

    # Last resort: scan tech folders and match company metadata.
    lookup = {x for x in names if x}
    try:
        for path in sorted(root.glob("*/tech/tech_jb_bridge_input_backfilled.json")):
            if "_sector_common" in path.parts or "_global_common" in path.parts:
                continue
            payload = _read_json_if_exists(path)
            company_payload = _as_dict(payload.get("company"))
            keys = {
                str(company_payload.get("name") or "").strip(),
                str(company_payload.get("company_dir") or "").strip(),
                str(payload.get("company") or "").strip(),
                path.parts[-3] if len(path.parts) >= 3 else "",
            }
            keys.update({safe_name(k, k) for k in list(keys) if k})
            if lookup.intersection({k for k in keys if k}):
                return path
    except Exception:
        pass
    return None


def _bridge_packet_path_from_bridge(bridge_path: Path, bridge: Mapping[str, Any]) -> Path | None:
    source = str(bridge.get("source_agent_packet") or "").strip()
    candidates: list[Path] = []
    if source:
        candidates.append(Path(source))
        candidates.append(Path.cwd() / source)
        candidates.append(bridge_path.parents[2] / source if len(bridge_path.parents) >= 3 else Path(source))
    candidates.append(bridge_path.parent / "tech_agent_packet_backfilled.json")
    for path in candidates:
        try:
            if path.exists() and path.is_file():
                return path
        except Exception:
            continue
    return None


def _candidate_hint_from_fit_signal(fit_signal: str) -> str:
    signal = str(fit_signal or "").strip().lower()
    if signal in {"critical", "reject", "negative"}:
        return REJECT_CANDIDATE
    if signal in {"positive", "neutral_positive"}:
        return CONDITIONAL_CANDIDATE
    return SUPPLEMENT_REQUEST_CANDIDATE


def _candidate_hint_ko(candidate_label: str) -> str:
    return candidate_label_ko(candidate_label)


def _fit_signal(bridge: Mapping[str, Any], affiliate_key: str) -> str:
    implications = _as_dict(bridge.get("affiliate_implications"))
    primary = _as_dict(implications.get("primary_affiliate_implications"))
    item = _as_dict(primary.get(affiliate_key))
    return str(item.get("fit_signal") or "insufficient")


def _fit_reason(bridge: Mapping[str, Any], affiliate_key: str) -> str:
    implications = _as_dict(bridge.get("affiliate_implications"))
    primary = _as_dict(implications.get("primary_affiliate_implications"))
    item = _as_dict(primary.get(affiliate_key))
    return str(item.get("reason") or "")


def _required_cross_checks(bridge: Mapping[str, Any], affiliate_key: str) -> list[str]:
    implications = _as_dict(bridge.get("affiliate_implications"))
    primary = _as_dict(implications.get("primary_affiliate_implications"))
    item = _as_dict(primary.get(affiliate_key))
    return _str_list(item.get("required_cross_checks"))


def _secondary_reason(bridge: Mapping[str, Any], affiliate_key: str) -> str:
    implications = _as_dict(bridge.get("affiliate_implications"))
    secondary = _as_dict(implications.get("secondary_affiliate_implications"))
    item = _as_dict(secondary.get(affiliate_key))
    return str(item.get("reason") or "")


def _key_metrics_from_bridge(bridge: Mapping[str, Any], packet: Mapping[str, Any]) -> dict[str, Any]:
    features = _as_dict(bridge.get("bridge_features"))
    ip = _as_dict(packet.get("ip_evidence"))
    out = {
        "ip_evidence_score": features.get("ip_evidence_score", ip.get("score")),
        "ip_bridge_signal": features.get("ip_bridge_signal", ip.get("bridge_signal")),
        "citation_feature_status": features.get("citation_feature_status", ip.get("citation_feature_status")),
        "citation_record_count": features.get("citation_record_count", ip.get("citation_record_count")),
        "citation_coverage_ratio": features.get("citation_coverage_ratio", ip.get("citation_coverage_ratio")),
        "country_diversity_count": features.get("country_diversity_count", ip.get("country_diversity_count")),
        "citation_score": ip.get("citation_score"),
        "cited_application_count": ip.get("cited_application_count"),
        "avg_citation_per_patent": ip.get("avg_citation_per_patent"),
    }
    return out


def build_tech_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_tech_bridge_input_path(company_dir=company_dir, company=company, field=field)
    packet_path: Path | None = None
    if not path:
        packet_path = infer_tech_agent_packet_path(company_dir=company_dir, company=company, field=field)
        if not packet_path:
            return {
                "status": "missing",
                "found": False,
                "agent": AGENT_KEY,
                "source_refs": [],
                "data_gaps": ["tech_jb_bridge_input_backfilled.json and tech_agent_packet.json not found"],
                "required_followups": [
                    "Run Tech Agent or build tech_jb_bridge_input_backfilled.json before JB Business."
                ],
                "legacy_chair_dependency_used": False,
            }
        packet = _read_json_if_exists(packet_path)
        bridge = _bridge_from_tech_agent_packet(packet, packet_path)
        path = packet_path
    else:
        bridge = _read_json(path)
        packet_path = _bridge_packet_path_from_bridge(path, bridge)
        packet = _read_json_if_exists(packet_path) if packet_path else {}

    metrics = _key_metrics_from_bridge(bridge, packet)
    domain_label = str(bridge.get("domain_label") or packet.get("domain_label") or "insufficient")
    domain_signal = _to_float(bridge.get("domain_signal", packet.get("domain_signal")), 0.0) or 0.0
    investment_fit = _fit_signal(bridge, "jb_investment")
    holding_fit = _fit_signal(bridge, "jb_financial_holding")
    investment_hint = _candidate_hint_from_fit_signal(investment_fit)
    holding_hint = _candidate_hint_from_fit_signal(holding_fit)
    not_final = bool(_as_dict(bridge.get("jb_business_use")).get("not_final_decision", True))

    source_refs = [
        {
            "source_type": "local_json",
            "source_name": "Tech-to-JB bridge input backfilled",
            "path": rel_project_path(path),
            "agent": AGENT_KEY,
            "status": "ready",
        }
    ]
    if packet_path:
        source_refs.append(
            {
                "source_type": "local_json",
                "source_name": "Tech Agent backfilled packet",
                "path": rel_project_path(packet_path),
                "agent": AGENT_KEY,
                "status": packet.get("schema_name") or "tech_agent_backfilled_packet",
            }
        )
    for ev in _as_list(packet.get("evidences"))[:5]:
        ev_d = _as_dict(ev)
        if ev_d:
            source_refs.append(
                {
                    "source_type": ev_d.get("source_type", "tech_evidence"),
                    "source_name": ev_d.get("evidence_id") or "tech_evidence",
                    "path": ev_d.get("source_ref"),
                    "agent": AGENT_KEY,
                    "status": ev_d.get("status"),
                }
            )

    key_findings = _str_list(packet.get("key_findings"))[:5]
    key_risks = _str_list(packet.get("key_risks"))[:5]
    required_followups = _str_list(packet.get("required_followups"))
    required_followups.extend(_str_list(_as_dict(bridge.get("required_cross_agent_inputs")).keys()))

    return {
        "status": "ready" if not_final else "ready_boundary_warning",
        "found": True,
        "agent": AGENT_KEY,
        "packet_path": rel_project_path(packet_path) if packet_path else "",
        "bridge_input_path": rel_project_path(path),
        "domain_label": domain_label,
        "domain_signal": round(_clamp(domain_signal), 4),
        "tech_specialist_score": metrics.get("ip_evidence_score"),
        "ip_evidence_score": metrics.get("ip_evidence_score"),
        "ip_bridge_signal": metrics.get("ip_bridge_signal"),
        "citation_feature_status": metrics.get("citation_feature_status"),
        "citation_record_count": metrics.get("citation_record_count"),
        "citation_coverage_ratio": metrics.get("citation_coverage_ratio"),
        "country_diversity_count": metrics.get("country_diversity_count"),
        "jb_investment_fit_signal": investment_fit,
        "jb_financial_holding_fit_signal": holding_fit,
        "investment_candidate_label_hint": investment_hint,
        "investment_candidate_label_hint_ko": _candidate_hint_ko(investment_hint),
        "group_candidate_label_hint": holding_hint,
        "group_candidate_label_hint_ko": _candidate_hint_ko(holding_hint),
        "key_metrics": metrics,
        "key_findings": key_findings,
        "key_risks": key_risks,
        "conditions": _str_list(packet.get("condition_candidates"))[:5],
        "required_followups": [x for x in required_followups if x][:8],
        "data_gaps": _str_list(packet.get("data_gaps")),
        "source_refs": source_refs,
        "affiliate_implications": bridge.get("affiliate_implications"),
        "required_cross_agent_inputs": bridge.get("required_cross_agent_inputs"),
        "methodology_basis": METHODOLOGY_BASIS,
        "decision_boundary_note": bridge.get("decision_boundary_note") or DECISION_BOUNDARY_NOTE,
        "not_final_decision": not_final,
        "legacy_chair_dependency_used": False,
        "legacy_chair_summary_dependency_replaced_by": "tech_agent_packet_backfilled.json + tech_jb_bridge_input_backfilled.json",
    }


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_METRIC_NAME,
        "value": bridge.get("tech_specialist_score"),
        "unit": "score_0_100",
        "period": "latest_backfilled",
        "formula": "Tech/IP specialist bridge from tech_jb_bridge_input_backfilled.json; KIPRIS Plus citation backfill used as source evidence",
        "source_refs": bridge.get("source_refs") or [],
        "missing": bridge.get("status") != "ready",
        "interpretation": "JB인베스트먼트·JB금융지주의 기술/IP 적합도 보조 근거. 최종 판단은 아님.",
    }


def _mark_precheck_ready(item: dict[str, Any], bridge: Mapping[str, Any], affiliate_key: str) -> None:
    item.setdefault("available_agent_checks", [])
    if isinstance(item["available_agent_checks"], list):
        _append_unique(item["available_agent_checks"], AGENT_KEY)
        _append_unique(item["available_agent_checks"], "tech_backfilled_bridge")
    item["missing_agent_checks"] = [
        x for x in _as_list(item.get("missing_agent_checks")) if str(x).strip().lower() not in {"tech", "tech_agent"}
    ]
    item.setdefault("agent_basis", [])
    if isinstance(item["agent_basis"], list):
        _append_unique(
            item["agent_basis"],
            f"Tech bridge connected: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}, IP score={bridge.get('ip_evidence_score')}",
        )
    item.setdefault("basis", [])
    if isinstance(item["basis"], list):
        reason = _fit_reason(bridge, affiliate_key)
        _append_unique(item["basis"], reason or "Tech/IP specialist evidence를 계열사 적합도 보조근거로 연결했다.")
    item.setdefault("followups", [])
    if isinstance(item["followups"], list):
        for followup in _required_cross_checks(bridge, affiliate_key):
            _append_unique(item["followups"], f"Tech bridge cross-check: {followup}")
        for followup in _str_list(bridge.get("required_followups"))[:4]:
            _append_unique(item["followups"], f"Tech: {followup}")
    item.setdefault("risk_notes", [])
    if isinstance(item["risk_notes"], list):
        for risk in _str_list(bridge.get("key_risks"))[:3]:
            _append_unique(item["risk_notes"], f"Tech bridge: {risk}")
    item.setdefault("source_refs", [])
    if isinstance(item["source_refs"], list):
        for ref in _as_list(bridge.get("source_refs")):
            ref_d = _as_dict(ref)
            if ref_d and ref_d not in item["source_refs"]:
                item["source_refs"].append(ref_d)


def _update_affiliate_precheck(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    specs = [
        ("JB인베스트먼트", "jb_investment", bridge.get("investment_candidate_label_hint")),
        ("JB금융지주", "jb_financial_holding", bridge.get("group_candidate_label_hint")),
    ]
    for affiliate, affiliate_key, hint in specs:
        item = _as_dict(precheck.get(affiliate))
        if not item:
            continue
        _mark_precheck_ready(item, bridge, affiliate_key)
        if item.get("candidate_label") == SUPPLEMENT_REQUEST_CANDIDATE and hint == CONDITIONAL_CANDIDATE:
            # Conservative upgrade only: Tech can make a specialist conditional-review candidate, never a final approval.
            item["candidate_label"] = CONDITIONAL_CANDIDATE
            item["korean_label"] = candidate_label_ko(CONDITIONAL_CANDIDATE)
        if hint == REJECT_CANDIDATE:
            item["candidate_label"] = REJECT_CANDIDATE
            item["korean_label"] = candidate_label_ko(REJECT_CANDIDATE)
        item["is_final_decision"] = False
        item["final_decision_owner"] = "auditor"
        precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck


def _update_investment_category_fit(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    acf = _as_dict(payload.get("affiliate_category_fit"))
    fit = _as_dict(acf.get("investment_fit"))
    if fit:
        fit["tech_bridge_status"] = bridge.get("status")
        fit["tech_agent_domain_label"] = bridge.get("domain_label")
        fit["tech_agent_domain_signal"] = bridge.get("domain_signal")
        fit["tech_agent_bridge"] = bridge
        fit["tech_agent_key_metrics"] = bridge.get("key_metrics")
        fit["tech_investment_fit_signal"] = bridge.get("jb_investment_fit_signal")
        fit["category_status"] = "tech_ip_bridge_connected_investment_cross_check_required"
        fit["fit_confidence"] = "medium_with_backfilled_tech_until_customer_valuation_risk_check"
        notes = fit.setdefault("notes", [])
        if isinstance(notes, list):
            _append_unique(notes, "Tech Agent backfilled bridge를 읽어 JB인베스트먼트의 기술/IP·사업화 보조근거를 연결했다.")
            _append_unique(notes, "이 연결은 최종 승인/투자 판단이 아니라 Customer/Valuation/Risk와 교차검증할 specialist evidence이다.")
        for affiliate_item in _as_list(fit.get("affiliates")):
            aff = _as_dict(affiliate_item)
            if aff and aff.get("affiliate") in INVESTMENT_AFFILIATES:
                aff["tech_bridge_status"] = bridge.get("status")
                aff["tech_fit_signal"] = bridge.get("jb_investment_fit_signal")
                aff["tech_domain_label"] = bridge.get("domain_label")
                aff["tech_domain_signal"] = bridge.get("domain_signal")
                _mark_precheck_ready(aff, bridge, "jb_investment")
        acf["investment_fit"] = fit
    payload["affiliate_category_fit"] = acf


def _update_group_handoff(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    payload["group_tech_bridge"] = {
        "status": bridge.get("status"),
        "domain_label": bridge.get("domain_label"),
        "domain_signal": bridge.get("domain_signal"),
        "jb_financial_holding_fit_signal": bridge.get("jb_financial_holding_fit_signal"),
        "summary": "JB금융지주 계열사 배분 시 기술/IP·KIPRIS Plus 인용 영향력·전략투자 fit을 보조 신호로 사용한다.",
        "key_metrics": bridge.get("key_metrics"),
        "not_final_decision": True,
        "decision_boundary_note": bridge.get("decision_boundary_note") or DECISION_BOUNDARY_NOTE,
    }


def _update_secondary_notes(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    acf = _as_dict(payload.get("affiliate_category_fit"))
    secondary_map = {
        "bank_fit": "jeonbuk_bank_gwangju_bank",
        "capital_fit": "jb_woori_capital",
        "asset_management_fit": "jb_asset_management",
    }
    for key, secondary_key in secondary_map.items():
        fit = _as_dict(acf.get(key))
        if not fit:
            continue
        note = _secondary_reason(bridge, secondary_key)
        if note:
            notes = fit.setdefault("notes", [])
            if isinstance(notes, list):
                _append_unique(notes, f"Tech bridge supplementary note: {note}")
        fit["tech_bridge_supplementary_status"] = bridge.get("status")
        fit["tech_bridge_supplementary_note"] = note
        acf[key] = fit
    payload["affiliate_category_fit"] = acf


def _cleanup_tech_missing_state(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    if bridge.get("status") not in {"ready", "ready_boundary_warning"}:
        return
    remove_tokens = {
        "tech agent summary missing",
        "tech_summary_missing",
        "tech_chair_summary missing",
        "tech_chair_summary.json missing",
    }
    payload["data_gaps"] = [
        x for x in _as_list(payload.get("data_gaps"))
        if not any(token in str(x).lower() for token in remove_tokens)
    ]
    # Keep explicit followups, but append a note that legacy chair summary is no longer the tech bridge source.
    payload.setdefault("required_followups", [])
    if isinstance(payload["required_followups"], list):
        _append_unique(
            payload["required_followups"],
            "Tech bridge는 tech_chair_summary.json이 아니라 tech_jb_bridge_input_backfilled.json을 기준으로 연결되었으므로, Chair 재생성은 Auditor/Chair 최신화 후 수행한다.",
        )


def apply_tech_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_tech_bridge(company_dir=company_dir, company=company, field=field)
    payload[BRIDGE_KEY] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_METRIC_NAME)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") not in {"ready", "ready_boundary_warning"}:
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"Tech bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    _update_investment_category_fit(payload, bridge)
    _update_group_handoff(payload, bridge)
    _update_secondary_notes(payload, bridge)
    _update_affiliate_precheck(payload, bridge)
    _cleanup_tech_missing_state(payload, bridge)

    payload.setdefault("key_findings", [])
    _append_unique(
        payload["key_findings"],
        f"JB인베스트먼트/JB금융지주 판단에 Tech backfilled bridge를 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}, IP score={bridge.get('ip_evidence_score')}."
    )
    for finding in _str_list(bridge.get("key_findings"))[:4]:
        _append_unique(payload["key_findings"], f"Tech bridge: {finding}")

    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks")):
        _append_unique(payload["key_risks"], f"Tech bridge: {risk}")

    payload.setdefault("condition_candidates", [])
    for condition in _str_list(bridge.get("conditions")):
        _append_unique(payload["condition_candidates"], f"Tech: {condition}")

    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups")):
        _append_unique(payload["required_followups"], f"Tech: {followup}")

    dma = _as_dict(payload.get("dma_inputs"))
    notes = dma.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Tech Agent backfilled bridge를 investment_fit과 group allocation handoff에 post-run bridge로 연결했다.")
    bridge_inputs = dma.setdefault("specialist_bridge_inputs", {})
    if isinstance(bridge_inputs, dict):
        bridge_inputs[AGENT_KEY] = {
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "ip_evidence_score": bridge.get("ip_evidence_score"),
            "ip_bridge_signal": bridge.get("ip_bridge_signal"),
            "citation_feature_status": bridge.get("citation_feature_status"),
            "jb_investment_fit_signal": bridge.get("jb_investment_fit_signal"),
            "jb_financial_holding_fit_signal": bridge.get("jb_financial_holding_fit_signal"),
            "not_final_decision": True,
        }
    payload["dma_inputs"] = dma

    handoff = _as_dict(payload.get("auditor_step3_handoff"))
    required_inputs = handoff.setdefault("required_inputs", [])
    if isinstance(required_inputs, list):
        _append_unique(required_inputs, "tech_jb_bridge_input_backfilled")
        _append_unique(required_inputs, "tech_agent_packet_backfilled")
    use_for = handoff.setdefault("use_for", [])
    if isinstance(use_for, list):
        _append_unique(use_for, "Tech Agent backfilled bridge 기반 JB인베스트먼트 기술/IP fit 및 JB금융지주 그룹전략 보조근거 검증")
    payload["auditor_step3_handoff"] = handoff
    return payload


__all__ = [
    "build_tech_bridge",
    "apply_tech_bridge_to_jb_payload",
    "infer_tech_bridge_input_path",
]
