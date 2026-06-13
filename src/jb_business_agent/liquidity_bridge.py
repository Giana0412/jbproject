# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Liquidity Agent packet into JB Business asset-management fit.

This module is intentionally post-processing only.  It does not recollect
liquidity data and does not make final approval/rejection decisions.  It reads
``data/<field>/<company>/liquidity/liquidity_agent_packet.json`` and injects a
compact, Auditor-readable bridge into the JB Business Agent packet so that
JB자산운용 판단 can use the completed Liquidity Agent output even when the
JB Business intake bundle was generated before the Liquidity Agent existed.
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

BRIDGE_METRIC_NAME = "asset_management_liquidity_bridge"


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))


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


def infer_liquidity_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    root = _field_dir(field)
    candidates: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "liquidity"
        candidates.extend([
            base / "liquidity_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_liquidity_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_liquidity_packet.json",
            base / f"{safe_name(company, company)}_liquidity_agent_packet.json",
            base / "liquidity_agent_summary.json",
        ])
    for candidate in candidates:
        if candidate.exists():
            return candidate

    # Last-resort search by metadata.  This handles freshly moved folders or
    # historical zip artifacts without relying on exact path names.
    tokens = {str(company_dir or "").strip(), str(company or "").strip(), company_slug(company_dir), company_slug(company)}
    tokens = {t for t in tokens if t}
    if root.exists():
        for path in root.rglob("liquidity/liquidity_agent_packet.json"):
            try:
                payload = _read_json(path)
            except Exception:
                continue
            keys = {str(payload.get("company_dir") or "").strip(), str(payload.get("company") or "").strip(), str(payload.get("ticker") or "").strip()}
            if tokens & {k for k in keys if k}:
                return path
    return None


def _metric_by_name(packet: Mapping[str, Any], name: str) -> dict[str, Any]:
    for item in _as_list(packet.get("metric_snapshots")):
        data = _as_dict(item)
        if data.get("name") == name:
            return data
    return {}


def _metric_value(packet: Mapping[str, Any], name: str) -> dict[str, Any]:
    return _as_dict(_metric_by_name(packet, name).get("value"))


def _signal_to_score(signal: Any) -> float:
    value = _to_float(signal, 0.0) or 0.0
    return max(0.0, min(100.0, (value + 1.0) * 50.0))


def _bridge_candidate_hint(label: str, pressure_index: float | None, percentile: float | None) -> tuple[str, str]:
    label = str(label or "insufficient").lower()
    if label == "critical" or (pressure_index is not None and pressure_index >= 120):
        return REJECT_CANDIDATE, "유동성 hard constraint 후보: 편입 부적합 또는 극소 비중만 검토"
    if label in {"insufficient"}:
        return SUPPLEMENT_REQUEST_CANDIDATE, "Liquidity Agent 근거 부족: universe rank/intake 재확인 필요"
    if label == "positive" and (percentile is None or percentile >= 0.65):
        return CONDITIONAL_CANDIDATE, "유동성 조건 충족 후보: 리스크·밸류에이션과 함께 조건부 검토 가능"
    if label == "neutral" or (percentile is not None and percentile >= 0.45):
        return CONDITIONAL_CANDIDATE, "편입 가능성은 있으나 비중·리밸런싱 조건 필요"
    return SUPPLEMENT_REQUEST_CANDIDATE, "유동성/편입한도 보완 확인 후 자산운용 판단 필요"


def build_asset_management_liquidity_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_liquidity_packet_path(company_dir=company_dir, company=company, field=field)
    if not path:
        return {
            "status": "missing",
            "found": False,
            "source_refs": [],
            "data_gaps": ["Liquidity Agent packet not found"],
            "required_followups": ["Run `python main.py liquidity --company-dir <slug> --company <name> --field 반도체` before JB Business."],
        }

    packet = _read_json(path)
    depth = _metric_value(packet, "liquidity_depth")
    market = _metric_value(packet, "market_accessibility")
    spread = _metric_value(packet, "spread_cost_proxy")
    capacity = _metric_value(packet, "position_capacity")
    absorption = _metric_value(packet, "liquidity_absorption")
    literature = _metric_value(packet, "literature_liquidity")
    rank = _metric_value(packet, "universe_rank")
    quality = _as_dict(packet.get("quality_checks"))

    domain_label = str(packet.get("domain_label") or "insufficient")
    domain_signal = _to_float(packet.get("domain_signal"), 0.0) or 0.0
    percentile = _to_float(rank.get("liquidity_composite_percentile"))
    pressure = _to_float(absorption.get("pressure_index"))
    candidate_hint, candidate_hint_reason = _bridge_candidate_hint(domain_label, pressure, percentile)

    source_refs = [
        {
            "source_type": "local_json",
            "source_name": "Liquidity Agent packet",
            "path": rel_project_path(path),
            "agent": "liquidity",
            "status": packet.get("status"),
        }
    ]
    for ev in _as_list(packet.get("evidences"))[:5]:
        ev_dict = _as_dict(ev)
        if ev_dict:
            source_refs.append({
                "source_type": ev_dict.get("source_type", "local"),
                "source_name": ev_dict.get("metric") or ev_dict.get("evidence_id") or "liquidity_evidence",
                "path": ev_dict.get("source"),
                "agent": "liquidity",
            })

    conditions = _str_list(packet.get("condition_candidates"))
    followups = _str_list(packet.get("required_followups"))
    risks = _str_list(packet.get("key_risks"))
    findings = _str_list(packet.get("key_findings"))

    bridge_score = _signal_to_score(domain_signal)
    if percentile is not None:
        bridge_score = round((bridge_score + percentile * 100.0) / 2.0, 2)

    return {
        "status": "ready",
        "found": True,
        "agent": "liquidity",
        "packet_status": packet.get("status"),
        "packet_path": rel_project_path(path),
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "asset_management_liquidity_score": bridge_score,
        "candidate_label_hint": candidate_hint,
        "candidate_label_hint_ko": candidate_label_ko(candidate_hint),
        "candidate_label_hint_reason": candidate_hint_reason,
        "summary": packet.get("summary"),
        "key_metrics": {
            "adv_20d_krw": depth.get("adv_20d_krw"),
            "adv_60d_krw": depth.get("adv_60d_krw"),
            "turnover_20d": depth.get("turnover_20d"),
            "market_cap_krw": market.get("latest_market_cap_krw"),
            "market": market.get("market"),
            "ticker": market.get("ticker") or packet.get("ticker"),
            "shares_outstanding": market.get("shares_outstanding"),
            "spread_proxy_20d": spread.get("spread_proxy_20d"),
            "position_capacity_20d_krw": capacity.get("adv20_capacity_krw"),
            "position_capacity_60d_krw": capacity.get("adv60_capacity_krw"),
            "capacity_to_market_cap_20d": capacity.get("capacity_to_market_cap_20d"),
            "liquidity_absorption_pressure_index": absorption.get("pressure_index"),
            "days_to_trade_1pct_market_cap_at_adv20_limit": absorption.get("days_to_trade_1pct_market_cap_at_adv20_limit"),
            "zero_return_ratio_1y": literature.get("zero_return_ratio_1y"),
            "zero_volume_ratio_1y": literature.get("zero_volume_ratio_1y"),
            "liu_liquidity_measure_1y": literature.get("liu_liquidity_measure_1y"),
            "amihud_illiquidity_1y": literature.get("amihud_illiquidity_1y"),
            "liquidity_stress_flag": literature.get("liquidity_stress_flag"),
            "liquidity_stress_level": literature.get("liquidity_stress_level"),
            "liquidity_composite_percentile": rank.get("liquidity_composite_percentile"),
            "liquidity_composite_rank": rank.get("liquidity_composite_rank"),
        },
        "quality_checks": quality,
        "source_refs": source_refs,
        "key_findings": findings,
        "key_risks": risks,
        "conditions": conditions,
        "required_followups": followups,
        "data_gaps": _str_list(packet.get("data_gaps")),
        "decision_boundary": "Liquidity Agent는 포트폴리오 편입 가능성의 유동성 조건만 해석하며 최종 승인/부결은 Auditor/Chair가 수행한다.",
    }


def _append_unique(items: list[Any], value: Any) -> None:
    if value and value not in items:
        items.append(value)


def _remove_values(items: list[Any], values: set[str]) -> list[Any]:
    return [item for item in items if str(item) not in values]


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_METRIC_NAME,
        "value": dict(bridge),
        "unit": "liquidity_agent_bridge",
        "period": "current_run",
        "formula": "Liquidity Agent packet -> JB자산운용 asset_management_fit bridge",
        "source_refs": _as_list(bridge.get("source_refs")),
        "missing": bridge.get("status") != "ready",
        "interpretation": "JB자산운용 포트폴리오 편입 가능성 판단에 Liquidity Agent의 거래대금·편입한도·비유동성·universe rank를 연결한 metric",
    }


def apply_liquidity_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_asset_management_liquidity_bridge(company_dir=company_dir, company=company, field=field)
    payload["asset_management_liquidity_bridge"] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_METRIC_NAME)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"JB자산운용 Liquidity bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    # Update affiliate_category_fit.asset_management_fit.
    acf = _as_dict(payload.get("affiliate_category_fit"))
    asset_fit = _as_dict(acf.get("asset_management_fit"))
    if asset_fit:
        asset_fit["liquidity_agent_bridge_status"] = "ready"
        asset_fit["liquidity_agent_domain_label"] = bridge.get("domain_label")
        asset_fit["liquidity_agent_domain_signal"] = bridge.get("domain_signal")
        asset_fit["liquidity_agent_summary"] = bridge.get("summary")
        asset_fit["liquidity_agent_key_metrics"] = bridge.get("key_metrics")
        asset_fit["liquidity_agent_candidate_label_hint"] = bridge.get("candidate_label_hint")
        asset_fit["liquidity_agent_candidate_label_hint_ko"] = bridge.get("candidate_label_hint_ko")
        asset_fit["liquidity_bridge"] = bridge
        asset_fit["category_status"] = "liquidity_connected_risk_valuation_check_required"
        asset_fit["fit_confidence"] = "medium_with_liquidity_until_risk_valuation_check"
        asset_fit["category_score"] = max(int(_to_float(asset_fit.get("category_score"), 0) or 0), int(_to_float(bridge.get("asset_management_liquidity_score"), 0) or 0))
        notes = asset_fit.setdefault("notes", [])
        if isinstance(notes, list):
            _append_unique(notes, "Liquidity Agent packet을 읽어 자산운용 포트폴리오 편입 가능성의 유동성 조건을 1차 연결했다.")
            _append_unique(notes, "최종 편입 판단은 Risk/Valuation/Market과 함께 Auditor/Chair가 수행한다.")
        required = asset_fit.setdefault("required_specialist_agents", [])
        if isinstance(required, list):
            _append_unique(required, "liquidity")

        for affiliate_item in _as_list(asset_fit.get("affiliates")):
            item = _as_dict(affiliate_item)
            if item.get("affiliate") != "JB자산운용":
                continue
            item["liquidity_agent_found"] = True
            item["liquidity_agent_domain_label"] = bridge.get("domain_label")
            item["liquidity_agent_domain_signal"] = bridge.get("domain_signal")
            item["liquidity_agent_candidate_label_hint"] = bridge.get("candidate_label_hint")
            item["liquidity_agent_candidate_label_hint_ko"] = bridge.get("candidate_label_hint_ko")
            item["available_specialist_agent_summaries"] = _str_list(item.get("available_specialist_agent_summaries"))
            _append_unique(item["available_specialist_agent_summaries"], "liquidity")
            item["missing_required_agent_summaries"] = _remove_values(_as_list(item.get("missing_required_agent_summaries")), {"liquidity"})
            item["missing_required_count"] = len(item["missing_required_agent_summaries"])
            item["fit_status"] = "liquidity_connected_specialist_check_remaining" if item["missing_required_count"] else "liquidity_connected_specialist_ready"
            item["fit_confidence"] = "medium_with_liquidity"
        acf["asset_management_fit"] = asset_fit
        payload["affiliate_category_fit"] = acf

    # Update affiliate policy precheck for JB자산운용.
    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    am = _as_dict(precheck.get("JB자산운용"))
    if am:
        am["available_agent_checks"] = _str_list(am.get("available_agent_checks"))
        _append_unique(am["available_agent_checks"], "liquidity")
        am["missing_agent_checks"] = _remove_values(_as_list(am.get("missing_agent_checks")), {"liquidity"})
        for key, values in [
            ("basis", ["Liquidity Agent가 ADV, 편입한도, 스프레드 proxy, 비유동성 proxy, universe rank를 제공했다."]),
            ("conditions", _str_list(bridge.get("conditions"))),
            ("followups", _str_list(bridge.get("required_followups"))),
            ("risk_notes", _str_list(bridge.get("key_risks"))),
        ]:
            am.setdefault(key, [])
            if isinstance(am[key], list):
                for value in values:
                    _append_unique(am[key], value)
        if am.get("candidate_label") == SUPPLEMENT_REQUEST_CANDIDATE and bridge.get("candidate_label_hint") == CONDITIONAL_CANDIDATE:
            # Do not approve anything here.  Only raise from supplement to conditional
            # when the missing liquidity blocker is resolved; Risk/Valuation may still
            # keep final Auditor decision conservative.
            am["candidate_label"] = CONDITIONAL_CANDIDATE
            am["korean_label"] = candidate_label_ko(CONDITIONAL_CANDIDATE)
        if bridge.get("candidate_label_hint") == REJECT_CANDIDATE:
            am["candidate_label"] = REJECT_CANDIDATE
            am["korean_label"] = candidate_label_ko(REJECT_CANDIDATE)
        precheck["JB자산운용"] = am
        payload["affiliate_policy_precheck"] = precheck

    payload.setdefault("key_findings", [])
    _append_unique(
        payload["key_findings"],
        f"JB자산운용 자산운용 적합도에 Liquidity Agent 결과를 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}."
    )
    for finding in _str_list(bridge.get("key_findings"))[:3]:
        _append_unique(payload["key_findings"], f"Liquidity bridge: {finding}")

    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks")):
        _append_unique(payload["key_risks"], f"Liquidity bridge: {risk}")

    payload.setdefault("condition_candidates", [])
    for condition in _str_list(bridge.get("conditions")):
        _append_unique(payload["condition_candidates"], f"JB자산운용/Liquidity: {condition}")

    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups")):
        _append_unique(payload["required_followups"], f"JB자산운용/Liquidity: {followup}")

    dma = _as_dict(payload.get("dma_inputs"))
    notes = dma.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Liquidity Agent packet을 JB자산운용 asset_management_fit에 post-run bridge로 연결했다.")
    payload["dma_inputs"] = dma
    return payload


__all__ = [
    "build_asset_management_liquidity_bridge",
    "apply_liquidity_bridge_to_jb_payload",
    "infer_liquidity_packet_path",
]
