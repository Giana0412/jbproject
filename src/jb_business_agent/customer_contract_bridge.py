# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Customer Contract Agent packet into JB Business affiliate fit.

This module is deterministic post-processing only. It does not recollect DART
or contract data and it does not make final approval/rejection decisions. It
reads the already-created Customer Contract Agent packet and injects compact,
Auditor-readable bridge blocks into the JB Business packet so that:

- 전북은행/광주은행 can use customer-contract stability, receivables collection,
  and bad-debt signals as bank-credit/business-stability support.
- JB인베스트먼트 can use supply-contract, recurring-order, order-backlog, and
  customer-adoption signals as commercialization/revenue-conversion support.
- JB금융지주 can use the same bridge as a group-allocation supplementary signal.

The output remains a candidate/specialist hint. Auditor Step 3/4 and Chair keep
final ownership of approval, conditional approval, supplement request, or reject.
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

try:
    from .schemas import CONDITIONAL_CANDIDATE, REJECT_CANDIDATE, SUPPLEMENT_REQUEST_CANDIDATE, candidate_label_ko
except Exception:  # pragma: no cover
    CONDITIONAL_CANDIDATE = "conditional_candidate"
    SUPPLEMENT_REQUEST_CANDIDATE = "supplement_request_candidate"
    REJECT_CANDIDATE = "reject_candidate"

    def candidate_label_ko(value: str) -> str:
        return {
            CONDITIONAL_CANDIDATE: "조건부 승인 후보",
            SUPPLEMENT_REQUEST_CANDIDATE: "유보·보완요청 후보",
            REJECT_CANDIDATE: "부결 후보",
        }.get(value, value)

BRIDGE_METRIC_NAME = "customer_contract_bridge"

BANK_AFFILIATES = ("전북은행", "광주은행")
INVESTMENT_AFFILIATES = ("JB인베스트먼트",)
GROUP_AFFILIATES = ("JB금융지주",)
CAPITAL_AFFILIATES = ("JB우리캐피탈",)
CUSTOMER_CONTRACT_AGENT_KEY = "customer_contract"

METHODOLOGY_BASIS = [
    {
        "id": "IFRS8_MAJOR_CUSTOMER_10PCT",
        "title": "IFRS 8 Operating Segments - major customer disclosure threshold",
        "bridge_use": "단일 외부고객 10% 이상 공시/문맥은 고객의존도 flag로 사용하되, 확정 비율이 없으면 정성 신호로만 반영한다.",
    },
    {
        "id": "CUSTOMER_CONCENTRATION_RISK",
        "title": "Customer concentration risk and supplier firm risk/cost of capital literature",
        "bridge_use": "상위 고객 의존도는 은행 여신의 사업안정성 리스크와 투자 관점의 고객상실 리스크를 동시에 보조한다.",
    },
    {
        "id": "ORDER_BACKLOG_REVENUE_VISIBILITY",
        "title": "Order backlog as non-GAAP future revenue visibility indicator",
        "bridge_use": "수주잔고 금액, 공급계약 공시, 반복발주 문맥, 수주현황 미작성 사유를 분리하여 미래 매출 가시성 proxy로 연결한다.",
    },
    {
        "id": "IFRS15_CONTRACT_BALANCES_RPO",
        "title": "IFRS 15 contract assets, contract liabilities, and performance obligations",
        "bridge_use": "계약자산·계약부채·미이행 수행의무 문맥은 계약 기반 매출 전환 가능성의 보조근거로 사용한다.",
    },
    {
        "id": "DSO_AND_BAD_DEBT_RISK",
        "title": "DSO, receivables collection quality, allowance for doubtful accounts / expected credit loss",
        "bridge_use": "DSO 추세와 대손위험은 전북은행·광주은행의 상환가능성·회수가능성 보조 신호로 연결한다.",
    },
]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    return payload if isinstance(payload, dict) else {}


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
    result: list[str] = []
    for item in _as_list(value):
        text = str(item or "").strip()
        if text and text not in result:
            result.append(text)
    return result


def _to_float(value: Any, default: float | None = None) -> float | None:
    if value in (None, ""):
        return default
    try:
        number = float(value)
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


def infer_customer_contract_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    """Find Customer Contract Agent packet using canonical and fallback paths."""

    root = _field_dir(field)
    candidates: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "customer_contract"
        candidates.extend([
            base / "customer_contract_agent_summary.json",
            base / "customer_contract_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_customer_contract_agent_packet.json",
            base / f"{safe_name(company, company)}_customer_contract_agent_packet.json",
        ])
    for candidate in candidates:
        if candidate.exists():
            return candidate

    tokens = {str(company_dir or "").strip(), str(company or "").strip(), company_slug(company_dir), company_slug(company)}
    tokens = {t for t in tokens if t}
    if root.exists():
        for path in root.rglob("customer_contract/customer_contract_agent_summary.json"):
            if "_sector_common" in path.parts or "_global_common" in path.parts:
                continue
            try:
                packet = _read_json(path)
            except Exception:
                continue
            keys = {
                str(packet.get("company_dir") or "").strip(),
                str(packet.get("company") or packet.get("company_name") or "").strip(),
                str(packet.get("ticker") or packet.get("stock_code") or "").strip(),
            }
            if tokens & {k for k in keys if k}:
                return path
        for path in root.rglob("customer_contract/customer_contract_agent_packet.json"):
            if "_sector_common" in path.parts or "_global_common" in path.parts:
                continue
            try:
                packet = _read_json(path)
            except Exception:
                continue
            keys = {
                str(packet.get("company_dir") or "").strip(),
                str(packet.get("company") or packet.get("company_name") or "").strip(),
                str(packet.get("ticker") or packet.get("stock_code") or "").strip(),
            }
            if tokens & {k for k in keys if k}:
                return path
    return None


def _metric_by_name(packet: Mapping[str, Any], name: str) -> dict[str, Any]:
    for item in _as_list(packet.get("metric_snapshots")):
        data = _as_dict(item)
        if data.get("name") == name:
            return data
    return {}


def _metric_value(packet: Mapping[str, Any], name: str) -> Any:
    return _metric_by_name(packet, name).get("value")


def _metric_raw(packet: Mapping[str, Any], name: str) -> dict[str, Any]:
    return _as_dict(_metric_by_name(packet, name).get("raw"))


def _signal_to_score(signal: Any) -> float:
    value = _to_float(signal, 0.0) or 0.0
    return round(max(0.0, min(100.0, (value + 1.0) * 50.0)), 2)


def _label(packet: Mapping[str, Any]) -> str:
    return str(packet.get("domain_label") or "insufficient").strip().lower()


def _candidate_hint_for_bank(label: str, receivable_status: str, bad_debt_status: str, coverage: float | None, missing_critical: int) -> tuple[str, str]:
    if missing_critical > 0 or (coverage is not None and coverage < 0.8) or label == "insufficient":
        return SUPPLEMENT_REQUEST_CANDIDATE, "Customer Contract 핵심 데이터 일부 부족: 매출채권·고객계약 근거 보완 후 은행 여신 검토"
    if bad_debt_status in {"elevated", "critical"}:
        return SUPPLEMENT_REQUEST_CANDIDATE, "대손위험 상승: 은행 여신 관점에서 매출채권 회수가능성 보완 필요"
    if receivable_status == "deteriorating" or label == "caution":
        return SUPPLEMENT_REQUEST_CANDIDATE, "DSO/회수품질 악화 또는 고객계약 신호 약화: 조건·보완자료 필요"
    return CONDITIONAL_CANDIDATE, "고객계약·수주·회수가능성 보조 신호가 은행 여신 검토에 활용 가능"


def _candidate_hint_for_investment(label: str, supply_count: int, order_status: str, bad_debt_status: str, missing_critical: int) -> tuple[str, str]:
    if missing_critical > 1 or label == "insufficient":
        return SUPPLEMENT_REQUEST_CANDIDATE, "고객 채택·수주·공급계약 근거 일부 부족: 투자 검토 전 보완 필요"
    if supply_count > 0 and label in {"positive", "neutral"}:
        return CONDITIONAL_CANDIDATE, "공급계약/수주 공시가 있어 고객 채택·매출 전환 근거로 조건부 검토 가능"
    if order_status in {"recurring_orders_but_no_backlog_amount", "backlog_amount_candidate_found", "order_note_found_without_amount"} and label != "critical":
        return CONDITIONAL_CANDIDATE, "수주잔고 금액은 제한적이나 반복발주/수주 문맥이 있어 사업화 추적 근거로 활용 가능"
    if bad_debt_status in {"elevated", "critical"}:
        return SUPPLEMENT_REQUEST_CANDIDATE, "고객계약 신호보다 회수·대손 리스크가 커 투자조건 보완 필요"
    return SUPPLEMENT_REQUEST_CANDIDATE, "고객 채택·매출 전환 근거가 제한적이므로 추가 계약/IR/수주자료 확인 필요"


def build_customer_contract_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_customer_contract_packet_path(company_dir=company_dir, company=company, field=field)
    if not path:
        return {
            "status": "missing",
            "found": False,
            "source_refs": [],
            "data_gaps": ["Customer Contract Agent packet not found"],
            "required_followups": ["Run `python main.py customer-contract --company-dir <slug> --company <name>` before JB Business."],
        }

    packet = _read_json(path)
    domain_label = _label(packet)
    domain_signal = _to_float(packet.get("domain_signal"), 0.0) or 0.0
    metrics = _as_list(packet.get("metric_snapshots"))
    quality_flags = _as_dict(packet.get("quality_flags"))
    dma = _as_dict(packet.get("dma_inputs"))

    major_status = str(_metric_value(packet, "major_customer_dependency") or _as_dict(_as_dict(packet.get("domain_components")).get("major_customer")).get("status") or "insufficient")
    order_status = str(_metric_value(packet, "order_backlog_visibility") or _as_dict(_as_dict(packet.get("domain_components")).get("order_backlog_visibility")).get("status") or "insufficient")
    contract_balance_status = str(_metric_value(packet, "contract_balance_metrics") or _as_dict(_as_dict(packet.get("domain_components")).get("contract_balance")).get("status") or "insufficient")
    receivable_metric = _metric_by_name(packet, "receivable_collection_risk")
    receivable_status = str(_as_dict(_as_dict(packet.get("domain_components")).get("receivable_collection_quality")).get("status") or "insufficient")
    bad_debt_status = str(_metric_value(packet, "bad_debt_risk") or _as_dict(_as_dict(packet.get("domain_components")).get("bad_debt_risk")).get("status") or "insufficient")
    supply_count = _to_int(_metric_value(packet, "supply_contract_signal"), _to_int(quality_flags.get("supply_contract_count"), 0))

    coverage = _to_float(dma.get("data_coverage"), _to_float(packet.get("data_coverage")))
    missing_critical = _to_int(dma.get("missing_critical_count"), _to_int(packet.get("missing_critical_count"), 0))
    bank_hint, bank_hint_reason = _candidate_hint_for_bank(domain_label, receivable_status, bad_debt_status, coverage, missing_critical)
    investment_hint, investment_hint_reason = _candidate_hint_for_investment(domain_label, supply_count, order_status, bad_debt_status, missing_critical)

    source_refs = [
        {
            "source_type": "local_json",
            "source_name": "Customer Contract Agent packet/summary",
            "path": rel_project_path(path),
            "agent": "customer_contract",
            "status": packet.get("status"),
        }
    ]
    intake_files = _as_dict(packet.get("intake_files"))
    for ref in _str_list(intake_files.get("source_refs"))[:4]:
        source_refs.append({
            "source_type": "local_json",
            "source_name": "Customer Contract intake source",
            "path": ref,
            "agent": "customer_contract",
        })

    key_metrics = {
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "customer_contract_score": _signal_to_score(domain_signal),
        "latest_full_year_used": packet.get("latest_full_year_used"),
        "partial_latest_year_used_for_reference": packet.get("partial_latest_year_used_for_reference"),
        "core_signal_period": packet.get("core_signal_period") or str(packet.get("latest_full_year_used") or ""),
        "major_customer_status": major_status,
        "customer_concentration_confirmed": bool(quality_flags.get("customer_concentration_confirmed")),
        "supply_contract_count": supply_count,
        "order_visibility_status": order_status,
        "contract_balance_status": contract_balance_status,
        "receivable_collection_status": receivable_status,
        "dso_days": receivable_metric.get("value"),
        "dso_interpretation": receivable_metric.get("interpretation"),
        "bad_debt_status": bad_debt_status,
        "data_coverage": coverage,
        "missing_critical_count": missing_critical,
    }

    return {
        "status": "ready",
        "found": True,
        "agent": "customer_contract",
        "packet_status": packet.get("status"),
        "packet_path": rel_project_path(path),
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "customer_contract_score": key_metrics["customer_contract_score"],
        "bank_candidate_label_hint": bank_hint,
        "bank_candidate_label_hint_ko": candidate_label_ko(bank_hint),
        "bank_candidate_label_hint_reason": bank_hint_reason,
        "investment_candidate_label_hint": investment_hint,
        "investment_candidate_label_hint_ko": candidate_label_ko(investment_hint),
        "investment_candidate_label_hint_reason": investment_hint_reason,
        "summary": packet.get("summary"),
        "key_metrics": key_metrics,
        "source_refs": source_refs,
        "key_findings": _str_list(packet.get("key_findings")),
        "key_risks": _str_list(packet.get("key_risks")),
        "conditions": _str_list(packet.get("condition_candidates")),
        "required_followups": _str_list(packet.get("required_followups")),
        "data_gaps": _str_list(packet.get("data_gaps")),
        "quality_flags": quality_flags,
        "methodology_basis": METHODOLOGY_BASIS,
        "decision_boundary": "Customer Contract Agent는 고객계약·수주·매출채권 회수가능성 전문 신호만 제공하며 최종 승인/부결은 Auditor/Chair가 수행한다.",
    }


def _append_unique(items: list[Any], value: Any) -> None:
    if value and value not in items:
        items.append(value)


def _remove_values(items: list[Any], values: set[str]) -> list[Any]:
    return [item for item in items if str(item) not in values]


def _is_customer_contract_missing_gap(value: Any) -> bool:
    """Return True only for stale missing-summary notes about Customer Contract.

    Customer Contract bridge may append valid follow-up/risk messages that contain
    the words ``Customer Contract``. Those must be preserved. This predicate only
    removes old rules.py gap strings such as:
        - required agent 'customer_contract' summary 없음
        - supporting agent 'customer_contract' summary 없음
        - customer_contract summary 없음
    """

    text = str(value or "").strip().lower()
    if not text:
        return False
    if "customer_contract" not in text and "customer contract" not in text:
        return False
    stale_markers = (
        "summary 없음",
        "summary missing",
        "agent summary 없음",
        "required agent",
        "supporting agent",
        "missing agent",
        "missing_required",
    )
    return any(marker in text for marker in stale_markers)


def _clean_customer_contract_missing_lists(item: dict[str, Any]) -> None:
    """Mark Customer Contract as available and remove stale missing flags."""

    item["available_agent_checks"] = _str_list(item.get("available_agent_checks"))
    _append_unique(item["available_agent_checks"], CUSTOMER_CONTRACT_AGENT_KEY)

    item["missing_agent_checks"] = _remove_values(
        _as_list(item.get("missing_agent_checks")),
        {CUSTOMER_CONTRACT_AGENT_KEY},
    )

    if isinstance(item.get("data_gaps"), list):
        item["data_gaps"] = [
            gap for gap in item.get("data_gaps", [])
            if not _is_customer_contract_missing_gap(gap)
        ]

    # Some affiliate-category nested rows use slightly different field names.
    item["available_specialist_agent_summaries"] = _str_list(item.get("available_specialist_agent_summaries"))
    _append_unique(item["available_specialist_agent_summaries"], CUSTOMER_CONTRACT_AGENT_KEY)
    item["missing_required_agent_summaries"] = _remove_values(
        _as_list(item.get("missing_required_agent_summaries")),
        {CUSTOMER_CONTRACT_AGENT_KEY},
    )
    item["missing_required_count"] = len(item["missing_required_agent_summaries"])


def _cleanup_ready_customer_contract_gap_state(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    """Remove stale customer_contract missing notes after a ready bridge.

    The base JB Business rules are executed before specialist bridges, so they can
    leave old ``customer_contract summary 없음`` strings in affiliate prechecks.
    Once this bridge is ready, those notes are no longer true and must be removed
    before markdown/JSON output and before runner validation.
    """

    if bridge.get("status") != "ready":
        return

    if isinstance(payload.get("data_gaps"), list):
        payload["data_gaps"] = [
            gap for gap in payload.get("data_gaps", [])
            if not _is_customer_contract_missing_gap(gap)
        ]

    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    for affiliate, raw_item in list(precheck.items()):
        item = _as_dict(raw_item)
        if not item:
            continue
        # Clean every affiliate where the old rules mentioned customer_contract,
        # including JB우리캐피탈 where it is a supporting specialist.
        mentions_customer_contract = (
            CUSTOMER_CONTRACT_AGENT_KEY in _as_list(item.get("missing_agent_checks"))
            or any(_is_customer_contract_missing_gap(gap) for gap in _as_list(item.get("data_gaps")))
            or affiliate in BANK_AFFILIATES + CAPITAL_AFFILIATES + INVESTMENT_AFFILIATES + GROUP_AFFILIATES
        )
        if mentions_customer_contract:
            _clean_customer_contract_missing_lists(item)
            if affiliate in CAPITAL_AFFILIATES:
                item.setdefault("basis", [])
                if isinstance(item["basis"], list):
                    _append_unique(item["basis"], "Customer Contract Agent가 고객계약·수주·매출채권 회수가능성 신호를 캐피탈 상환재원 보조자료로 제공했다.")
                item.setdefault("conditions", [])
                if isinstance(item["conditions"], list):
                    for condition in _str_list(bridge.get("conditions"))[:2]:
                        _append_unique(item["conditions"], condition)
                item.setdefault("followups", [])
                if isinstance(item["followups"], list):
                    for followup in _str_list(bridge.get("required_followups"))[:2]:
                        _append_unique(item["followups"], followup)
            precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck

    acf = _as_dict(payload.get("affiliate_category_fit"))
    for category_key, category in list(acf.items()):
        item = _as_dict(category)
        if not item:
            continue
        if isinstance(item.get("data_gaps"), list):
            item["data_gaps"] = [
                gap for gap in item.get("data_gaps", [])
                if not _is_customer_contract_missing_gap(gap)
            ]
        if isinstance(item.get("required_specialist_agents"), list):
            _append_unique(item["required_specialist_agents"], CUSTOMER_CONTRACT_AGENT_KEY)
        for affiliate_item in _as_list(item.get("affiliates")):
            aff = _as_dict(affiliate_item)
            if aff:
                _clean_customer_contract_missing_lists(aff)
        acf[category_key] = item
    payload["affiliate_category_fit"] = acf


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_METRIC_NAME,
        "value": dict(bridge),
        "unit": "customer_contract_agent_bridge",
        "period": "current_run",
        "formula": "Customer Contract Agent packet -> JB Business bank/investment/group bridge",
        "source_refs": _as_list(bridge.get("source_refs")),
        "missing": bridge.get("status") != "ready",
        "interpretation": "전북은행·광주은행 사업안정성/회수가능성, JB인베스트먼트 고객채택/매출전환, JB금융지주 계열사 배분 보조 신호로 Customer Contract Agent 결과를 연결한 metric",
    }


def _update_category_fit(
    payload: dict[str, Any],
    bridge: Mapping[str, Any],
    *,
    category_key: str,
    bridge_key: str,
    affiliate_names: tuple[str, ...],
    candidate_hint_key: str,
    candidate_hint_ko_key: str,
    category_status: str,
    fit_confidence: str,
    note: str,
) -> None:
    acf = _as_dict(payload.get("affiliate_category_fit"))
    fit = _as_dict(acf.get(category_key))
    if not fit:
        return

    fit[f"customer_contract_bridge_status"] = bridge.get("status")
    fit[f"customer_contract_domain_label"] = bridge.get("domain_label")
    fit[f"customer_contract_domain_signal"] = bridge.get("domain_signal")
    fit[f"customer_contract_summary"] = bridge.get("summary")
    fit[f"customer_contract_key_metrics"] = bridge.get("key_metrics")
    fit[f"customer_contract_candidate_label_hint"] = bridge.get(candidate_hint_key)
    fit[f"customer_contract_candidate_label_hint_ko"] = bridge.get(candidate_hint_ko_key)
    fit[bridge_key] = bridge
    fit["category_status"] = category_status
    fit["fit_confidence"] = fit_confidence
    fit["category_score"] = max(int(_to_float(fit.get("category_score"), 0) or 0), int(_to_float(bridge.get("customer_contract_score"), 0) or 0))

    notes = fit.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, note)
        _append_unique(notes, "Customer Contract Agent는 최종 승인/부결이 아니라 고객계약·수주·매출채권 회수가능성 전문 신호만 제공한다.")

    required = fit.setdefault("required_specialist_agents", [])
    if isinstance(required, list):
        _append_unique(required, "customer_contract")

    for affiliate_item in _as_list(fit.get("affiliates")):
        item = _as_dict(affiliate_item)
        if item.get("affiliate") not in affiliate_names:
            continue
        item["customer_contract_agent_found"] = True
        item["customer_contract_agent_domain_label"] = bridge.get("domain_label")
        item["customer_contract_agent_domain_signal"] = bridge.get("domain_signal")
        item["customer_contract_agent_candidate_label_hint"] = bridge.get(candidate_hint_key)
        item["customer_contract_agent_candidate_label_hint_ko"] = bridge.get(candidate_hint_ko_key)
        item["available_specialist_agent_summaries"] = _str_list(item.get("available_specialist_agent_summaries"))
        _append_unique(item["available_specialist_agent_summaries"], "customer_contract")
        item["missing_required_agent_summaries"] = _remove_values(_as_list(item.get("missing_required_agent_summaries")), {"customer_contract"})
        item["missing_required_count"] = len(item["missing_required_agent_summaries"])
        item["fit_status"] = "customer_contract_connected_specialist_check_remaining" if item["missing_required_count"] else "customer_contract_connected_specialist_ready"
        item["fit_confidence"] = "medium_with_customer_contract"

    acf[category_key] = fit
    payload["affiliate_category_fit"] = acf


def _update_affiliate_policy_precheck(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    if not precheck:
        return
    affiliate_groups = {
        "bank": BANK_AFFILIATES,
        "investment": INVESTMENT_AFFILIATES,
        "group": GROUP_AFFILIATES,
    }
    for group, affiliates in affiliate_groups.items():
        for affiliate in affiliates:
            item = _as_dict(precheck.get(affiliate))
            if not item:
                continue
            item["available_agent_checks"] = _str_list(item.get("available_agent_checks"))
            _append_unique(item["available_agent_checks"], "customer_contract")
            item["missing_agent_checks"] = _remove_values(_as_list(item.get("missing_agent_checks")), {"customer_contract"})

            item.setdefault("basis", [])
            if isinstance(item["basis"], list):
                if group == "bank":
                    _append_unique(item["basis"], "Customer Contract Agent가 주요고객·수주·매출채권 회수가능성·대손위험 신호를 제공했다.")
                elif group == "investment":
                    _append_unique(item["basis"], "Customer Contract Agent가 고객채택·공급계약·반복발주·매출전환 근거를 제공했다.")
                else:
                    _append_unique(item["basis"], "Customer Contract Agent 결과를 계열사 배분 및 그룹 리스크 보조 신호로 연결했다.")
            item.setdefault("conditions", [])
            if isinstance(item["conditions"], list):
                for condition in _str_list(bridge.get("conditions"))[:3]:
                    _append_unique(item["conditions"], condition)
            item.setdefault("followups", [])
            if isinstance(item["followups"], list):
                for followup in _str_list(bridge.get("required_followups"))[:3]:
                    _append_unique(item["followups"], followup)
            item.setdefault("risk_notes", [])
            if isinstance(item["risk_notes"], list):
                for risk in _str_list(bridge.get("key_risks"))[:3]:
                    _append_unique(item["risk_notes"], risk)

            if group == "bank":
                hint = bridge.get("bank_candidate_label_hint")
            elif group == "investment":
                hint = bridge.get("investment_candidate_label_hint")
            else:
                hint = None
            if item.get("candidate_label") == SUPPLEMENT_REQUEST_CANDIDATE and hint == CONDITIONAL_CANDIDATE:
                item["candidate_label"] = CONDITIONAL_CANDIDATE
                item["korean_label"] = candidate_label_ko(CONDITIONAL_CANDIDATE)
            if hint == REJECT_CANDIDATE:
                # Conservative propagation only when specialist bridge explicitly says reject candidate.
                item["candidate_label"] = REJECT_CANDIDATE
                item["korean_label"] = candidate_label_ko(REJECT_CANDIDATE)

            precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck


def apply_customer_contract_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_customer_contract_bridge(company_dir=company_dir, company=company, field=field)
    payload["customer_contract_bridge"] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_METRIC_NAME)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"Customer Contract bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    _update_category_fit(
        payload,
        bridge,
        category_key="bank_fit",
        bridge_key="customer_contract_bridge",
        affiliate_names=BANK_AFFILIATES,
        candidate_hint_key="bank_candidate_label_hint",
        candidate_hint_ko_key="bank_candidate_label_hint_ko",
        category_status="customer_contract_connected_credit_check_required",
        fit_confidence="medium_with_customer_contract_until_finance_credit_risk_check",
        note="Customer Contract Agent packet을 읽어 은행 여신의 사업 안정성·매출채권 회수가능성 보조 신호를 연결했다.",
    )
    _update_category_fit(
        payload,
        bridge,
        category_key="investment_fit",
        bridge_key="customer_contract_bridge",
        affiliate_names=INVESTMENT_AFFILIATES,
        candidate_hint_key="investment_candidate_label_hint",
        candidate_hint_ko_key="investment_candidate_label_hint_ko",
        category_status="customer_contract_connected_commercialization_check_required",
        fit_confidence="medium_with_customer_contract_until_tech_valuation_risk_check",
        note="Customer Contract Agent packet을 읽어 JB인베스트먼트의 고객채택·수주·매출전환 보조 신호를 연결했다.",
    )

    # Group allocation is not a category fit in every packet, so expose a compact
    # handoff block at the payload level for JB금융지주 and Auditor/Chair.
    payload["group_customer_contract_bridge"] = {
        "status": bridge.get("status"),
        "domain_label": bridge.get("domain_label"),
        "domain_signal": bridge.get("domain_signal"),
        "customer_contract_score": bridge.get("customer_contract_score"),
        "summary": "JB금융지주 계열사 배분 시 고객계약·매출채권 회수가능성·대손위험을 보조 신호로 사용한다.",
        "key_metrics": bridge.get("key_metrics"),
    }
    _update_affiliate_policy_precheck(payload, bridge)
    _cleanup_ready_customer_contract_gap_state(payload, bridge)

    payload.setdefault("key_findings", [])
    _append_unique(
        payload["key_findings"],
        f"전북은행·광주은행/JB인베스트먼트/JB금융지주 판단에 Customer Contract Agent 결과를 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}."
    )
    for finding in _str_list(bridge.get("key_findings"))[:4]:
        _append_unique(payload["key_findings"], f"Customer Contract bridge: {finding}")

    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks")):
        _append_unique(payload["key_risks"], f"Customer Contract bridge: {risk}")

    payload.setdefault("condition_candidates", [])
    for condition in _str_list(bridge.get("conditions")):
        _append_unique(payload["condition_candidates"], f"Customer Contract: {condition}")

    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups")):
        _append_unique(payload["required_followups"], f"Customer Contract: {followup}")

    dma = _as_dict(payload.get("dma_inputs"))
    notes = dma.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Customer Contract Agent packet을 bank_fit, investment_fit, group allocation handoff에 post-run bridge로 연결했다.")
    bridge_inputs = dma.setdefault("specialist_bridge_inputs", {})
    if isinstance(bridge_inputs, dict):
        bridge_inputs["customer_contract"] = {
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "customer_contract_score": bridge.get("customer_contract_score"),
            "bank_candidate_label_hint": bridge.get("bank_candidate_label_hint"),
            "investment_candidate_label_hint": bridge.get("investment_candidate_label_hint"),
        }
    payload["dma_inputs"] = dma
    return payload


__all__ = [
    "build_customer_contract_bridge",
    "apply_customer_contract_bridge_to_jb_payload",
    "infer_customer_contract_packet_path",
]
