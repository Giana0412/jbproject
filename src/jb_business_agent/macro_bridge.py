# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Macro Agent packet into JB Business affiliate fit.

This module is deterministic post-processing only.  It does not recollect macro
series and does not make a final approval/rejection decision.  It reads the
already-created Macro Agent packet and injects compact, Auditor-readable blocks
into the JB Business packet so that:

- 전북은행/광주은행 can use rate, spread, FX and liquidity context as credit-condition support.
- JB우리캐피탈 can use funding-cost and semiconductor equipment-cycle context.
- JB자산운용 can use macro regime, risk appetite and semiconductor cycle context.
- JB인베스트먼트 can use TAM/SAM/SOM and semiconductor cycle context for marketability/exit support.
- JB금융지주 can use group-level macro exposure and joint-review context.

The output remains a specialist bridge. It never makes a final decision,
valuation, target-price, or investment-recommendation statement.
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
    from .schemas import CONDITIONAL_CANDIDATE, SUPPLEMENT_REQUEST_CANDIDATE, candidate_label_ko
except Exception:  # pragma: no cover
    CONDITIONAL_CANDIDATE = "conditional_candidate"
    SUPPLEMENT_REQUEST_CANDIDATE = "supplement_request_candidate"

    def candidate_label_ko(value: str) -> str:
        return {
            CONDITIONAL_CANDIDATE: "조건부 승인 후보",
            SUPPLEMENT_REQUEST_CANDIDATE: "유보·보완요청 후보",
        }.get(value, value)

BRIDGE_METRIC_NAME = "macro_bridge"
MACRO_AGENT_KEY = "macro"

AFFILIATE_KEYS = {
    "bank": ("전북은행", "광주은행"),
    "capital": ("JB우리캐피탈",),
    "asset_management": ("JB자산운용",),
    "investment": ("JB인베스트먼트",),
    "holding_company": ("JB금융지주",),
}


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
    if value is None or value == "":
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


def infer_macro_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    """Find Macro Agent packet using canonical and fallback paths."""
    root = _field_dir(field)
    candidates: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "macro"
        candidates.extend([
            base / f"{safe_name(company_dir, company_dir)}_macro_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_macro.json",
            base / f"{safe_name(company, company)}_macro_agent_packet.json",
            base / f"{safe_name(company, company)}_macro.json",
            base / "macro_agent_packet.json",
            base / "macro_signal_20260610.json",
        ])
    for candidate in candidates:
        if candidate.exists():
            return candidate

    tokens = {str(company_dir or "").strip(), str(company or "").strip(), company_slug(company_dir), company_slug(company)}
    tokens = {t for t in tokens if t}
    if root.exists():
        for path in root.rglob("macro/*_macro_agent_packet.json"):
            try:
                payload = _read_json(path)
            except Exception:
                continue
            keys = {
                str(payload.get("company_dir") or "").strip(),
                str(payload.get("company") or "").strip(),
                str(payload.get("company_name") or "").strip(),
                path.parts[-3] if len(path.parts) >= 3 else "",
            }
            if tokens & {k for k in keys if k}:
                return path
    return None


def _domain_score(label: str, signal: Any) -> float:
    value = _to_float(signal)
    if value is not None:
        if 0.0 <= value <= 1.0:
            return round(value, 3)
        if -1.0 <= value <= 1.0:
            return round((value + 1.0) / 2.0, 3)
    return {"positive": 0.75, "neutral": 0.55, "caution": 0.35, "critical": 0.15}.get(str(label).lower(), 0.25)


def _candidate_hint(label: str) -> tuple[str, str]:
    label = str(label or "insufficient").lower()
    if label == "positive":
        return CONDITIONAL_CANDIDATE, "외부 매크로 환경은 우호적이나 단독 승인 근거가 아니므로 조건부 검토 보조 신호"
    if label == "neutral":
        return CONDITIONAL_CANDIDATE, "매크로 환경은 중립으로, 다른 전문 Agent와 함께 조건부 검토 가능"
    if label in {"caution", "critical"}:
        return SUPPLEMENT_REQUEST_CANDIDATE, "매크로 환경 부담으로 금리·환율·업황 민감도 보완확인 필요"
    return SUPPLEMENT_REQUEST_CANDIDATE, "Macro Agent 근거 부족: market size/cycle/sensitivity 재확인 필요"


def _extract_raw_signal(packet: Mapping[str, Any]) -> dict[str, Any]:
    raw = _as_dict(packet.get("raw_payload"))
    if raw:
        return raw
    return packet if isinstance(packet, dict) else {}


def _extract_key_metrics(packet: Mapping[str, Any]) -> dict[str, Any]:
    raw = _extract_raw_signal(packet)
    details = _as_dict(raw.get("details"))
    chair = _as_dict(packet.get("macro_chair_summary"))
    return {
        "macro_signal": raw.get("signal") or packet.get("opinion"),
        "score": raw.get("score") or chair.get("score"),
        "risk_level": raw.get("risk_level"),
        "confidence": raw.get("confidence") or packet.get("confidence"),
        "coverage_ratio": raw.get("coverage_ratio") or chair.get("coverage_ratio"),
        "semicon_cycle_summary": details.get("semicon_cycle_summary"),
        "market_size_flag": details.get("market_size_flag"),
        "macro_numeric_criteria": details.get("macro_numeric_criteria") or chair.get("macro_numeric_criteria"),
        "company_macro_sensitivity": details.get("기업별_macro_민감도") or chair.get("company_macro_sensitivity"),
        "sector_impact": chair.get("sector_impact"),
        "watch_points": chair.get("watch_points"),
    }


def build_macro_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_macro_packet_path(company_dir=company_dir, company=company, field=field)
    if not path:
        return {
            "status": "missing",
            "found": False,
            "source_refs": [],
            "data_gaps": ["Macro Agent packet not found"],
            "required_followups": ["Run `python main.py macro --company-dir <slug> --company <name> --no-llm` before JB Business."],
            "not_final_decision": True,
        }

    packet = _read_json(path)
    raw = _extract_raw_signal(packet)
    chair = _as_dict(packet.get("macro_chair_summary"))
    label = str(packet.get("domain_label") or raw.get("domain_label") or "insufficient").lower()
    signal = _domain_score(label, packet.get("domain_signal") or raw.get("domain_signal") or packet.get("confidence"))
    candidate, candidate_ko = _candidate_hint(label)
    key_metrics = _extract_key_metrics(packet)
    affiliate_implications = _as_dict(packet.get("affiliate_implications")) or _as_dict(chair.get("affiliate_implications"))

    key_risks = _str_list(packet.get("risks") or chair.get("key_risks"))
    if not key_risks and label in {"caution", "critical"}:
        key_risks = ["금리·환율·반도체 업황 변동에 따른 조건 보완 필요"]

    conditions = []
    if label in {"caution", "critical", "insufficient"}:
        conditions.extend([
            "금리/환율 민감도와 차입부담 보완 확인",
            "반도체 경기 사이클 및 TAM/SAM/SOM 시장성 근거 재확인",
        ])
    else:
        conditions.append("다른 Specialist Agent 결과와 충돌 여부 확인")

    bridge = {
        "status": "ready",
        "found": True,
        "agent": "macro",
        "packet_path": rel_project_path(path),
        "domain_label": label,
        "domain_signal": signal,
        "candidate_label_hint": candidate,
        "candidate_label_hint_ko": candidate_label_ko(candidate),
        "macro_candidate_note": candidate_ko,
        "prompt_version": packet.get("prompt_version") or chair.get("prompt_version"),
        "key_metrics": key_metrics,
        "affiliate_implications": affiliate_implications,
        "key_risks": key_risks,
        "conditions": conditions,
        "required_followups": _str_list(packet.get("required_followups")) + ([] if label not in {"insufficient"} else ["Macro market_size_summary/som_intake coverage 재확인"]),
        "source_refs": [{"source_type": "macro_agent_packet", "path": rel_project_path(path)}],
        "not_final_decision": True,
        "final_decision_owner": "Auditor Step 3~4 and Chair",
    }
    return bridge


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_METRIC_NAME,
        "value": bridge.get("key_metrics"),
        "unit": "macro_environment_context",
        "period": "as_of_macro_agent_packet",
        "formula": "Macro Agent packet domain_label/domain_signal + macro_chair_summary + TAM/SAM/SOM/cycle/sensitivity blocks",
        "source_refs": bridge.get("source_refs") or [],
        "missing": bridge.get("status") != "ready",
        "interpretation": "Macro Agent 결과를 JB 계열사별 보조 외부환경 신호로 연결한다. 최종 판단이 아니다.",
    }


def _update_precheck(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    precheck = payload.get("affiliate_policy_precheck")
    if not isinstance(precheck, dict):
        return
    note = bridge.get("macro_candidate_note") or "Macro 외부환경 보조 신호"
    for group_key, affiliates in AFFILIATE_KEYS.items():
        implications = _str_list(_as_dict(bridge.get("affiliate_implications")).get(group_key))
        for affiliate in affiliates:
            item = precheck.get(affiliate)
            if not isinstance(item, dict):
                continue
            _append_unique(item.setdefault("available_agent_checks", []), "macro")
            _append_unique(item.setdefault("agent_basis", []), f"Macro bridge: {note}")
            for implication in implications:
                _append_unique(item.setdefault("basis", []), f"Macro: {implication}")
            if str(bridge.get("domain_label") or "").lower() in {"caution", "critical", "insufficient"}:
                _append_unique(item.setdefault("risk_notes", []), "Macro bridge: 금리·환율·반도체 업황/시장성 보완확인 필요")
            for condition in _str_list(bridge.get("conditions")):
                _append_unique(item.setdefault("conditions", []), f"Macro: {condition}")


def _update_category_fit(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    fit = payload.get("affiliate_category_fit")
    if not isinstance(fit, dict):
        return
    mapping = {
        "bank_fit": "bank",
        "capital_fit": "capital",
        "asset_management_fit": "asset_management",
        "investment_fit": "investment",
    }
    for fit_key, implication_key in mapping.items():
        item = fit.get(fit_key)
        if not isinstance(item, dict):
            continue
        item["macro_bridge_status"] = bridge.get("status")
        item["macro_domain_label"] = bridge.get("domain_label")
        item["macro_domain_signal"] = bridge.get("domain_signal")
        item["macro_candidate_label_hint"] = bridge.get("candidate_label_hint")
        item["macro_candidate_label_hint_ko"] = bridge.get("candidate_label_hint_ko")
        implications = _str_list(_as_dict(bridge.get("affiliate_implications")).get(implication_key))
        if implications:
            item["macro_implications"] = implications


def apply_macro_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_macro_bridge(company_dir=company_dir, company=company, field=field)
    payload["macro_bridge"] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_METRIC_NAME)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"Macro bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    _update_precheck(payload, bridge)
    _update_category_fit(payload, bridge)

    payload["group_macro_bridge"] = {
        "status": bridge.get("status"),
        "domain_label": bridge.get("domain_label"),
        "domain_signal": bridge.get("domain_signal"),
        "summary": "JB금융지주 계열사 배분 시 금리·환율·반도체 업황·TAM/SAM/SOM 시장성 신호를 그룹 외부환경 보조 근거로 사용한다.",
        "key_metrics": bridge.get("key_metrics"),
        "not_final_decision": True,
    }

    payload.setdefault("key_findings", [])
    _append_unique(
        payload["key_findings"],
        f"전 계열사 판단에 Macro Agent 결과를 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}.",
    )
    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks")):
        _append_unique(payload["key_risks"], f"Macro bridge: {risk}")
    payload.setdefault("condition_candidates", [])
    for condition in _str_list(bridge.get("conditions")):
        _append_unique(payload["condition_candidates"], f"Macro: {condition}")
    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups")):
        _append_unique(payload["required_followups"], f"Macro: {followup}")

    dma = _as_dict(payload.get("dma_inputs"))
    notes = dma.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Macro Agent packet을 bank/capital/asset_management/investment/group holding fit에 post-run bridge로 연결했다.")
    bridge_inputs = dma.setdefault("specialist_bridge_inputs", {})
    if isinstance(bridge_inputs, dict):
        bridge_inputs["macro"] = {
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "key_metrics": bridge.get("key_metrics"),
            "candidate_label_hint": bridge.get("candidate_label_hint"),
        }
    payload["dma_inputs"] = dma
    return payload


__all__ = [
    "build_macro_bridge",
    "apply_macro_bridge_to_jb_payload",
    "infer_macro_packet_path",
]
