# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Finance Agent packet into JB Business affiliate fit.

This module is deterministic post-processing only. It does not recollect DART,
stock, or warning data and it does not make final approval/rejection decisions.
It reads the already-created Finance Agent packet and injects compact,
Auditor-readable bridge blocks into the JB Business packet so that:

- 전북은행/광주은행 can use financial stability, repayment capacity, debt
  maturity, and cash-flow buffer as bank-credit screening signals.
- JB우리캐피탈 can use CAPEX, debt maturity, and repayment capacity as facility
  finance/leasing support signals.
- JB금융지주 can use the same bridge as a group-allocation financial-risk
  supplementary signal.

The output remains a specialist candidate hint. Auditor and Chair keep final
ownership of approval, conditional approval, supplement request, or reject.
"""

import json
import math
import re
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

BRIDGE_METRIC_NAME = "finance_credit_bridge"
FINANCE_AGENT_KEY = "finance"
BANK_AFFILIATES = ("전북은행", "광주은행")
CAPITAL_AFFILIATES = ("JB우리캐피탈",)
GROUP_AFFILIATES = ("JB금융지주",)

METHODOLOGY_BASIS = [
    {
        "id": "BASEL_CREDIT_RISK_MANAGEMENT",
        "title": "Basel Committee principles for credit risk management",
        "bridge_use": "건전한 신용공여·측정·모니터링 원칙에 맞춰 재무 안정성, 상환능력, 차입금 구조를 은행/캐피탈 검토 신호로 연결한다.",
    },
    {
        "id": "BEAVER_1966_FINANCIAL_RATIOS",
        "title": "Beaver 1966 financial ratios as predictors of failure",
        "bridge_use": "현금흐름·부채상환능력·유동성 비율을 부실위험 조기 신호로 사용한다.",
    },
    {
        "id": "ALTMAN_1968_Z_SCORE",
        "title": "Altman 1968 financial ratios and discriminant analysis",
        "bridge_use": "수익성, 레버리지, 유동성 축을 종합한 재무위험 해석 근거로 사용한다.",
    },
    {
        "id": "OHLSON_1980_O_SCORE",
        "title": "Ohlson 1980 probabilistic bankruptcy prediction",
        "bridge_use": "규모, 부채비율, 운전자본, 이익/현금흐름 부진 신호를 보수적으로 반영한다.",
    },
]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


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


def infer_finance_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    """Find Finance Agent packet using canonical and fallback paths."""

    root = _field_dir(field)
    candidates: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "finance"
        candidates.extend([
            base / "finance_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_finance_agent_packet.json",
            base / f"{safe_name(company, company)}_finance_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_finance.json",
            base / f"{safe_name(company, company)}_finance.json",
        ])
    for candidate in candidates:
        if candidate.exists():
            return candidate

    tokens = {str(company_dir or "").strip(), str(company or "").strip(), company_slug(company_dir), company_slug(company)}
    tokens = {t for t in tokens if t}
    if root.exists():
        for path in root.rglob("finance/*_finance_agent_packet.json"):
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


def _metric_value(packet: Mapping[str, Any], name: str) -> float | None:
    return _to_float(_metric_by_name(packet, name).get("value"))


def _evidence_value(packet: Mapping[str, Any], metric: str) -> float | None:
    for item in _as_list(packet.get("evidence")):
        data = _as_dict(item)
        if data.get("metric") == metric:
            return _to_float(data.get("value"))
    return None


def _first_value(packet: Mapping[str, Any], metric_name: str, evidence_metric: str | None = None) -> float | None:
    value = _metric_value(packet, metric_name)
    if value is not None:
        return value
    if evidence_metric:
        return _evidence_value(packet, evidence_metric)
    return None


def _signal_to_score(signal: Any) -> float:
    value = _to_float(signal, 0.0) or 0.0
    # Finance Agent domain_signal is already 0~1; expose it as 0~100 score.
    if 0.0 <= value <= 1.0:
        return round(value * 100.0, 2)
    return round(max(0.0, min(100.0, (value + 1.0) * 50.0)), 2)


def _candidate_from_finance(label: str, signal: float, *, debt_ratio: float | None, current_ratio: float | None, ocf_coverage: float | None, due_1y: float | None, fcf: float | None, ebitda_icr: float | None) -> tuple[str, str]:
    severe_count = 0
    if debt_ratio is not None and debt_ratio >= 200:
        severe_count += 1
    if current_ratio is not None and current_ratio < 80:
        severe_count += 1
    if ocf_coverage is not None and ocf_coverage < 0.2:
        severe_count += 1
    if due_1y is not None and due_1y >= 60:
        severe_count += 1
    if ebitda_icr is not None and ebitda_icr < 1.5:
        severe_count += 1
    if fcf is not None and fcf < 0:
        severe_count += 1

    if label == "critical" and severe_count >= 4:
        return REJECT_CANDIDATE, "Finance Agent 기준 레버리지·유동성·현금흐름·이자보상 중 복수 hard-risk가 확인되어 은행/캐피탈 단독 검토에는 부결 후보로 전달"
    if label in {"critical", "insufficient"} or signal < 0.35 or severe_count >= 2:
        return SUPPLEMENT_REQUEST_CANDIDATE, "재무 안정성 또는 상환재원 핵심 지표가 약해 추가 차입금 만기·담보·현금흐름 보완 후 검토 필요"
    if label == "caution" or (due_1y is not None and due_1y >= 40) or (current_ratio is not None and current_ratio < 100):
        return SUPPLEMENT_REQUEST_CANDIDATE, "상환능력은 일부 확인되나 단기지급능력·만기집중·차환조건 확인이 필요한 유보·보완요청 후보"
    return CONDITIONAL_CANDIDATE, "Finance Agent 재무 안정성·상환능력 지표가 조건부 검토 가능한 수준으로 확인됨"


def build_finance_credit_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_finance_packet_path(company_dir=company_dir, company=company, field=field)
    if not path:
        return {
            "status": "missing",
            "found": False,
            "source_refs": [],
            "data_gaps": ["Finance Agent packet not found"],
            "required_followups": ["Run `python main.py finance --company-dir <slug-or-name> --company <name>` before JB Business."],
        }

    packet = _read_json(path)
    domain_label = str(packet.get("domain_label") or "insufficient").strip().lower()
    domain_signal = _to_float(packet.get("domain_signal"), 0.0) or 0.0
    raw = _as_dict(packet.get("raw_payload"))
    dma = _as_dict(packet.get("dma_inputs"))

    debt_ratio = _first_value(packet, "financial_stability", "debt_ratio")
    current_ratio = _first_value(packet, "liquidity_buffer", "current_ratio_%")
    ocf_coverage = _first_value(packet, "repayment_capacity", "ocf_coverage")
    net_debt_to_ebitda = _first_value(packet, "leverage_to_cash_earnings", "net_debt_to_ebitda")
    ebitda_icr = _first_value(packet, "interest_coverage", "ebitda_interest_coverage")
    due_1y = _first_value(packet, "debt_maturity_structure", "debt_due_within_1y_ratio")
    fcf = _first_value(packet, "cashflow_buffer", "fcf")
    sales_growth = _first_value(packet, "growth", "sales_growth")
    operating_margin = _first_value(packet, "profitability", "operating_margin")
    rnd_intensity = _first_value(packet, "rnd_intensity", "rnd_intensity")

    candidate_hint, candidate_reason = _candidate_from_finance(
        domain_label,
        domain_signal,
        debt_ratio=debt_ratio,
        current_ratio=current_ratio,
        ocf_coverage=ocf_coverage,
        due_1y=due_1y,
        fcf=fcf,
        ebitda_icr=ebitda_icr,
    )

    source_refs = [
        {
            "source_type": "local_json",
            "source_name": "Finance Agent packet",
            "path": rel_project_path(path),
            "agent": "finance",
            "status": packet.get("status") or packet.get("domain_label"),
        }
    ]
    for ev in _as_list(packet.get("evidence"))[:8]:
        data = _as_dict(ev)
        if data.get("evidence_id"):
            source_refs.append({
                "source_type": data.get("source_type") or "financial_csv",
                "source_name": data.get("source") or "Finance evidence",
                "evidence_id": data.get("evidence_id"),
                "metric": data.get("metric"),
                "period": data.get("period"),
                "agent": "finance",
            })

    key_metrics = {
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "finance_credit_score": _signal_to_score(domain_signal),
        "annual_screening_period": raw.get("annual_screening_period") or packet.get("as_of"),
        "interim_reference_period": raw.get("interim_reference_period"),
        "finance_metric_policy": raw.get("finance_metric_policy"),
        "debt_ratio": debt_ratio,
        "current_ratio": current_ratio,
        "ocf_coverage": ocf_coverage,
        "net_debt_to_ebitda": net_debt_to_ebitda,
        "ebitda_interest_coverage": ebitda_icr,
        "debt_due_within_1y_ratio": due_1y,
        "fcf": fcf,
        "sales_growth": sales_growth,
        "operating_margin": operating_margin,
        "rnd_intensity": rnd_intensity,
        "data_coverage": dma.get("data_coverage"),
        "missing_critical_count": dma.get("missing_critical_count"),
        "domain_signal_policy": _as_dict(raw.get("domain_signal_policy")),
    }

    return {
        "status": "ready",
        "found": True,
        "agent": "finance",
        "packet_path": rel_project_path(path),
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "finance_credit_score": key_metrics["finance_credit_score"],
        "bank_candidate_label_hint": candidate_hint,
        "bank_candidate_label_hint_ko": candidate_label_ko(candidate_hint),
        "bank_candidate_label_hint_reason": candidate_reason,
        "capital_candidate_label_hint": candidate_hint,
        "capital_candidate_label_hint_ko": candidate_label_ko(candidate_hint),
        "capital_candidate_label_hint_reason": candidate_reason,
        "group_candidate_label_hint": SUPPLEMENT_REQUEST_CANDIDATE if domain_label in {"critical", "insufficient"} else CONDITIONAL_CANDIDATE,
        "group_candidate_label_hint_ko": candidate_label_ko(SUPPLEMENT_REQUEST_CANDIDATE if domain_label in {"critical", "insufficient"} else CONDITIONAL_CANDIDATE),
        "summary": packet.get("summary"),
        "key_metrics": key_metrics,
        "source_refs": source_refs,
        "key_findings": _str_list(packet.get("key_findings")),
        "key_risks": _str_list(packet.get("key_risks")),
        "conditions": _str_list(packet.get("condition_candidates")),
        "required_followups": _str_list(packet.get("required_followups")),
        "data_gaps": _str_list(packet.get("data_gaps")),
        "methodology_basis": METHODOLOGY_BASIS,
        "decision_boundary": "Finance Agent는 재무 안정성·상환능력·차입금 구조 전문 신호만 제공하며 최종 승인/부결은 Auditor/Chair가 수행한다.",
    }


def _append_unique(items: list[Any], value: Any) -> None:
    if value and value not in items:
        items.append(value)


def _remove_values(items: list[Any], values: set[str]) -> list[Any]:
    return [item for item in _as_list(items) if str(item) not in values]


def _is_finance_missing_gap(value: Any) -> bool:
    text = str(value or "").strip().lower()
    if not text:
        return False
    if "finance" not in text and "재무" not in text:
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


def _clean_finance_missing_lists(item: dict[str, Any]) -> None:
    item["available_agent_checks"] = _str_list(item.get("available_agent_checks"))
    _append_unique(item["available_agent_checks"], FINANCE_AGENT_KEY)
    item["missing_agent_checks"] = _remove_values(item.get("missing_agent_checks"), {FINANCE_AGENT_KEY})
    if isinstance(item.get("data_gaps"), list):
        item["data_gaps"] = [gap for gap in item.get("data_gaps", []) if not _is_finance_missing_gap(gap)]

    item["available_specialist_agent_summaries"] = _str_list(item.get("available_specialist_agent_summaries"))
    _append_unique(item["available_specialist_agent_summaries"], FINANCE_AGENT_KEY)
    item["missing_required_agent_summaries"] = _remove_values(item.get("missing_required_agent_summaries"), {FINANCE_AGENT_KEY})
    item["missing_required_count"] = len(item["missing_required_agent_summaries"])


def _cleanup_ready_finance_gap_state(payload: dict[str, Any]) -> None:
    if isinstance(payload.get("data_gaps"), list):
        payload["data_gaps"] = [gap for gap in payload.get("data_gaps", []) if not _is_finance_missing_gap(gap)]

    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    for affiliate, raw_item in list(precheck.items()):
        item = _as_dict(raw_item)
        if not item:
            continue
        if (
            FINANCE_AGENT_KEY in _as_list(item.get("missing_agent_checks"))
            or any(_is_finance_missing_gap(gap) for gap in _as_list(item.get("data_gaps")))
            or affiliate in BANK_AFFILIATES + CAPITAL_AFFILIATES + GROUP_AFFILIATES
        ):
            _clean_finance_missing_lists(item)
            precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck

    acf = _as_dict(payload.get("affiliate_category_fit"))
    for category_key, category in list(acf.items()):
        item = _as_dict(category)
        if not item:
            continue
        if isinstance(item.get("data_gaps"), list):
            item["data_gaps"] = [gap for gap in item.get("data_gaps", []) if not _is_finance_missing_gap(gap)]
        if isinstance(item.get("required_specialist_agents"), list):
            _append_unique(item["required_specialist_agents"], FINANCE_AGENT_KEY)
        for affiliate_item in _as_list(item.get("affiliates")):
            aff = _as_dict(affiliate_item)
            if aff:
                _clean_finance_missing_lists(aff)
        acf[category_key] = item
    payload["affiliate_category_fit"] = acf


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_METRIC_NAME,
        "value": dict(bridge),
        "unit": "finance_agent_bridge",
        "period": "current_run",
        "formula": "Finance Agent packet -> JB Business bank/capital/group bridge",
        "source_refs": _as_list(bridge.get("source_refs")),
        "missing": bridge.get("status") != "ready",
        "interpretation": "전북은행·광주은행 기업여신, JB우리캐피탈 설비금융/리스, JB금융지주 그룹 리스크 배분에 Finance Agent 결과를 연결한 metric",
    }


def _update_category_fit(payload: dict[str, Any], bridge: Mapping[str, Any], *, category_key: str, affiliate_names: tuple[str, ...], bridge_key: str, candidate_hint_key: str, candidate_hint_ko_key: str, note: str) -> None:
    acf = _as_dict(payload.get("affiliate_category_fit"))
    fit = _as_dict(acf.get(category_key))
    if not fit:
        return
    fit["finance_agent_bridge_status"] = "ready"
    fit["finance_agent_domain_label"] = bridge.get("domain_label")
    fit["finance_agent_domain_signal"] = bridge.get("domain_signal")
    fit["finance_agent_summary"] = bridge.get("summary")
    fit["finance_agent_key_metrics"] = bridge.get("key_metrics")
    fit["finance_agent_candidate_label_hint"] = bridge.get(candidate_hint_key)
    fit["finance_agent_candidate_label_hint_ko"] = bridge.get(candidate_hint_ko_key)
    fit[bridge_key] = bridge
    fit["category_status"] = "finance_connected_credit_check_required"
    fit["fit_confidence"] = "medium_with_finance_until_credit_collateral_risk_check"
    fit["category_score"] = max(int(_to_float(fit.get("category_score"), 0) or 0), int(_to_float(bridge.get("finance_credit_score"), 0) or 0))
    notes = fit.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, note)
        _append_unique(notes, "최종 계열사 배분/승인 판단은 Credit·Collateral/Risk/Customer Contract와 함께 Auditor/Chair가 수행한다.")
    required = fit.setdefault("required_specialist_agents", [])
    if isinstance(required, list):
        _append_unique(required, FINANCE_AGENT_KEY)

    for affiliate_item in _as_list(fit.get("affiliates")):
        item = _as_dict(affiliate_item)
        if item.get("affiliate") not in affiliate_names:
            continue
        item["finance_agent_found"] = True
        item["finance_agent_domain_label"] = bridge.get("domain_label")
        item["finance_agent_domain_signal"] = bridge.get("domain_signal")
        item["finance_agent_candidate_label_hint"] = bridge.get(candidate_hint_key)
        item["finance_agent_candidate_label_hint_ko"] = bridge.get(candidate_hint_ko_key)
        item["finance_bridge"] = bridge
        _clean_finance_missing_lists(item)
        item["fit_status"] = "finance_connected_specialist_check_remaining"
        if bridge.get(candidate_hint_key) == REJECT_CANDIDATE:
            item["fit_confidence"] = "low_until_finance_risk_cleared"
        elif bridge.get(candidate_hint_key) == SUPPLEMENT_REQUEST_CANDIDATE:
            item["fit_confidence"] = "medium_low_with_finance_supplement_required"
        else:
            item["fit_confidence"] = "medium_with_finance"
    acf[category_key] = fit
    payload["affiliate_category_fit"] = acf


def _update_affiliate_policy_precheck(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    for affiliate, raw_item in list(precheck.items()):
        item = _as_dict(raw_item)
        if not item:
            continue
        if affiliate in BANK_AFFILIATES:
            hint_key, hint_ko_key = "bank_candidate_label_hint", "bank_candidate_label_hint_ko"
            basis_text = "Finance Agent가 재무 안정성·상환능력·차입금 만기구조를 은행 기업여신 검토 신호로 제공했다."
            prefix = "전북은행·광주은행/Finance"
        elif affiliate in CAPITAL_AFFILIATES:
            hint_key, hint_ko_key = "capital_candidate_label_hint", "capital_candidate_label_hint_ko"
            basis_text = "Finance Agent가 CAPEX 회계금액·FCF·차입금 만기·상환능력을 JB우리캐피탈 설비금융/리스 보조 신호로 제공했다."
            prefix = "JB우리캐피탈/Finance"
        elif affiliate in GROUP_AFFILIATES:
            hint_key, hint_ko_key = "group_candidate_label_hint", "group_candidate_label_hint_ko"
            basis_text = "Finance Agent가 그룹 차원의 재무 리스크와 계열사 배분 보조 신호를 제공했다."
            prefix = "JB금융지주/Finance"
        else:
            continue

        _clean_finance_missing_lists(item)
        item.setdefault("basis", [])
        if isinstance(item["basis"], list):
            _append_unique(item["basis"], basis_text)
        item.setdefault("conditions", [])
        if isinstance(item["conditions"], list):
            for condition in _str_list(bridge.get("conditions"))[:3]:
                _append_unique(item["conditions"], condition)
        item.setdefault("followups", [])
        if isinstance(item["followups"], list):
            for followup in _str_list(bridge.get("required_followups"))[:3]:
                _append_unique(item["followups"], f"{prefix}: {followup}")
        item.setdefault("risk_notes", [])
        if isinstance(item["risk_notes"], list):
            for risk in _str_list(bridge.get("key_risks"))[:4]:
                _append_unique(item["risk_notes"], risk)

        hint = bridge.get(hint_key)
        if hint == REJECT_CANDIDATE:
            item["candidate_label"] = REJECT_CANDIDATE
            item["korean_label"] = bridge.get(hint_ko_key) or candidate_label_ko(REJECT_CANDIDATE)
        elif hint == SUPPLEMENT_REQUEST_CANDIDATE and item.get("candidate_label") != REJECT_CANDIDATE:
            item["candidate_label"] = SUPPLEMENT_REQUEST_CANDIDATE
            item["korean_label"] = bridge.get(hint_ko_key) or candidate_label_ko(SUPPLEMENT_REQUEST_CANDIDATE)
        elif hint == CONDITIONAL_CANDIDATE and item.get("candidate_label") not in {REJECT_CANDIDATE, SUPPLEMENT_REQUEST_CANDIDATE}:
            item["candidate_label"] = CONDITIONAL_CANDIDATE
            item["korean_label"] = bridge.get(hint_ko_key) or candidate_label_ko(CONDITIONAL_CANDIDATE)
        precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck


def apply_finance_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_finance_credit_bridge(company_dir=company_dir, company=company, field=field)
    payload["finance_bridge"] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_METRIC_NAME)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"Finance bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    _update_category_fit(
        payload,
        bridge,
        category_key="bank_fit",
        affiliate_names=BANK_AFFILIATES,
        bridge_key="bank_finance_bridge",
        candidate_hint_key="bank_candidate_label_hint",
        candidate_hint_ko_key="bank_candidate_label_hint_ko",
        note="Finance Agent packet을 읽어 전북은행·광주은행 기업여신의 재무 안정성·상환능력·차입금 구조를 연결했다.",
    )
    _update_category_fit(
        payload,
        bridge,
        category_key="capital_fit",
        affiliate_names=CAPITAL_AFFILIATES,
        bridge_key="capital_finance_bridge",
        candidate_hint_key="capital_candidate_label_hint",
        candidate_hint_ko_key="capital_candidate_label_hint_ko",
        note="Finance Agent packet을 읽어 JB우리캐피탈 설비금융/리스의 과거 CAPEX 집행·현금흐름·차입금 만기 부담을 연결했다.",
    )
    _update_affiliate_policy_precheck(payload, bridge)
    _cleanup_ready_finance_gap_state(payload)

    payload["group_finance_bridge"] = {
        "status": bridge.get("status"),
        "domain_label": bridge.get("domain_label"),
        "domain_signal": bridge.get("domain_signal"),
        "finance_credit_score": bridge.get("finance_credit_score"),
        "summary": "JB금융지주 계열사 배분 시 재무 안정성·상환능력·차입금 구조를 그룹 리스크 보조 신호로 사용한다.",
        "key_metrics": bridge.get("key_metrics"),
    }

    payload.setdefault("key_findings", [])
    _append_unique(
        payload["key_findings"],
        f"전북은행·광주은행/JB우리캐피탈/JB금융지주 판단에 Finance Agent 결과를 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}.",
    )
    for finding in _str_list(bridge.get("key_findings"))[:5]:
        _append_unique(payload["key_findings"], f"Finance bridge: {finding}")

    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks"))[:6]:
        _append_unique(payload["key_risks"], f"Finance bridge: {risk}")

    payload.setdefault("condition_candidates", [])
    for condition in _str_list(bridge.get("conditions"))[:4]:
        _append_unique(payload["condition_candidates"], f"Finance: {condition}")

    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups"))[:4]:
        _append_unique(payload["required_followups"], f"Finance: {followup}")

    dma = _as_dict(payload.get("dma_inputs"))
    notes = dma.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Finance Agent packet을 bank_fit, capital_fit, group allocation handoff에 post-run bridge로 연결했다.")
    bridge_inputs = dma.setdefault("specialist_bridge_inputs", {})
    if isinstance(bridge_inputs, dict):
        bridge_inputs["finance"] = {
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "finance_credit_score": bridge.get("finance_credit_score"),
            "bank_candidate_label_hint": bridge.get("bank_candidate_label_hint"),
            "capital_candidate_label_hint": bridge.get("capital_candidate_label_hint"),
            "group_candidate_label_hint": bridge.get("group_candidate_label_hint"),
            "key_metrics": bridge.get("key_metrics"),
        }
    payload["dma_inputs"] = dma
    return payload


__all__ = [
    "build_finance_credit_bridge",
    "apply_finance_bridge_to_jb_payload",
    "infer_finance_packet_path",
]
