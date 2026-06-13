# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Facility & Leasing Agent packet into JB Business.

Post-processing only: reads
``data/<field>/<company>/facility_leasing/facility_leasing_agent_packet.json``
and maps 설비금융·리스 회수가능성 evidence into JB우리캐피탈 and group checks.
"""

import json
import math
from pathlib import Path
from typing import Any, Mapping

try:
    from common.data_paths import DATA_DIR, KNOWN_COMPANY_DIR_TO_NAME, company_name, company_slug, normalize_field_name, safe_name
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

BRIDGE_KEY = "facility_leasing_bridge"
AGENT_KEY = "facility_leasing"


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
    out: list[str] = []
    for item in _as_list(value):
        text = str(item or "").strip()
        if text and text not in out:
            out.append(text)
    return out


def _append_unique(items: list[Any], value: Any) -> None:
    if value and value not in items:
        items.append(value)


def _remove_values(items: Any, values: set[str]) -> list[Any]:
    return [item for item in _as_list(items) if str(item) not in values]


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
    values = [company, company_dir, company_name(company), company_name(company_dir), company_slug(company), company_slug(company_dir), KNOWN_COMPANY_DIR_TO_NAME.get(company_dir, "")]
    out: list[str] = []
    for value in values:
        text = str(value or "").strip()
        if text and text not in out:
            out.append(text)
        safe = safe_name(text, text or "company")
        if safe and safe not in out:
            out.append(safe)
    return out


def infer_facility_leasing_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    root = _field_dir(field)
    candidates: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "facility_leasing"
        candidates.extend([
            base / "facility_leasing_agent_packet.json",
            base / f"{safe_name(company, company)}_facility_leasing_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_facility_leasing_agent_packet.json",
        ])
    for candidate in candidates:
        if candidate.exists():
            return candidate

    tokens = {str(company_dir or "").strip(), str(company or "").strip(), company_slug(company_dir), company_slug(company)}
    tokens = {t for t in tokens if t}
    if root.exists():
        for path in root.rglob("facility_leasing/facility_leasing_agent_packet.json"):
            try:
                payload = _read_json(path)
            except Exception:
                continue
            keys = {str(payload.get("company_dir") or "").strip(), str(payload.get("company") or "").strip(), str(payload.get("company_name") or "").strip()}
            if tokens & {k for k in keys if k}:
                return path
    return None


def _metric_value(packet: Mapping[str, Any], name: str) -> Any:
    for item in _as_list(packet.get("metric_snapshots")):
        d = _as_dict(item)
        if d.get("name") == name:
            return d.get("value")
    return None


def build_facility_leasing_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_facility_leasing_packet_path(company_dir=company_dir, company=company, field=field)
    if not path:
        return {
            "status": "missing",
            "found": False,
            "source_refs": [],
            "data_gaps": ["Facility & Leasing Agent packet not found"],
            "required_followups": ["Run `python main.py facility-leasing --company-dir <dir> --company <name>` before JB Business."],
        }
    packet = _read_json(path)
    label = str(packet.get("domain_label") or "insufficient")
    signal = _to_float(packet.get("domain_signal"), 0.0) or 0.0
    score = _to_float(_metric_value(packet, "lease_recoverability_rule_score"), None)
    pct = _to_float(_metric_value(packet, "lease_recoverability_percentile"), None)
    if score is None:
        score = round(max(0.0, min(100.0, (signal + 1.0) * 50.0)), 2)

    return {
        "status": "ready",
        "found": True,
        "agent": AGENT_KEY,
        "packet_path": rel_project_path(path),
        "packet_status": packet.get("status"),
        "company": packet.get("company") or company,
        "company_dir": packet.get("company_dir") or company_dir,
        "domain_label": label,
        "domain_signal": signal,
        "facility_leasing_score": score,
        "lease_recoverability_percentile": pct,
        "capital_candidate_label_hint": "conditional_candidate" if label in {"positive", "neutral"} and (score or 0) >= 55 else "supplement_request_candidate",
        "group_candidate_label_hint": "conditional_candidate" if label in {"positive", "neutral"} and (score or 0) >= 55 else "supplement_request_candidate",
        "summary": packet.get("summary"),
        "key_metrics": {
            "domain_label": label,
            "domain_signal": signal,
            "facility_leasing_score": score,
            "lease_recoverability_percentile": pct,
            "equipment_generality_score": _metric_value(packet, "equipment_generality_score"),
            "data_coverage": _as_dict(packet.get("dma_inputs")).get("data_coverage"),
            "missing_critical_count": _as_dict(packet.get("dma_inputs")).get("missing_critical_count"),
        },
        "key_findings": _str_list(packet.get("key_findings"))[:5],
        "key_risks": _str_list(packet.get("key_risks"))[:5],
        "conditions": _str_list(packet.get("condition_candidates"))[:8],
        "required_followups": _str_list(packet.get("required_followups"))[:8],
        "source_refs": [{
            "source_type": "local_json",
            "source_name": "Facility & Leasing Agent packet",
            "path": rel_project_path(path),
            "agent": AGENT_KEY,
            "status": packet.get("status"),
        }],
    }


def _is_stale_gap(value: Any) -> bool:
    text = str(value or "").lower()
    return ("facility_leasing" in text or "facility leasing" in text) and any(
        marker in text for marker in ["summary 없음", "summary missing", "required agent", "supporting agent", "missing agent"]
    )


def _mark_item_ready(item: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    item["available_agent_checks"] = _str_list(item.get("available_agent_checks"))
    _append_unique(item["available_agent_checks"], AGENT_KEY)
    item["missing_agent_checks"] = _remove_values(item.get("missing_agent_checks"), {AGENT_KEY})
    if isinstance(item.get("data_gaps"), list):
        item["data_gaps"] = [x for x in item.get("data_gaps", []) if not _is_stale_gap(x)]
    item["available_specialist_agent_summaries"] = _str_list(item.get("available_specialist_agent_summaries"))
    _append_unique(item["available_specialist_agent_summaries"], AGENT_KEY)
    item["missing_required_agent_summaries"] = _remove_values(item.get("missing_required_agent_summaries"), {AGENT_KEY})
    item["missing_required_count"] = len(item.get("missing_required_agent_summaries") or [])

    for key, values in [
        ("basis", ["Facility & Leasing Agent가 설비금융·리스 회수가능성·장비 범용성·CAPEX/리스 evidence를 제공했다."]),
        ("conditions", bridge.get("conditions")),
        ("followups", bridge.get("required_followups")),
        ("risk_notes", bridge.get("key_risks")),
    ]:
        item.setdefault(key, [])
        if isinstance(item[key], list):
            for value in _str_list(values):
                _append_unique(item[key], value)


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_KEY,
        "value": {
            "status": bridge.get("status"),
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "facility_leasing_score": bridge.get("facility_leasing_score"),
            "key_metrics": bridge.get("key_metrics"),
        },
        "unit": "bridge_status_and_score",
        "period": "latest_agent_packet",
        "formula": "read facility_leasing_agent_packet and map facility/leasing recoverability evidence into JB affiliate precheck",
        "source_refs": bridge.get("source_refs") or [],
        "missing": bridge.get("status") != "ready",
        "interpretation": "JB우리캐피탈 설비금융·리스 회수가능성 bridge",
    }


def apply_facility_leasing_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_facility_leasing_bridge(company_dir=company_dir, company=company, field=field)
    payload[BRIDGE_KEY] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_KEY)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"Facility & Leasing bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    for affiliate in ["JB우리캐피탈", "JB금융지주"]:
        item = _as_dict(precheck.get(affiliate))
        if item:
            _mark_item_ready(item, bridge)
            precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck

    acf = _as_dict(payload.get("affiliate_category_fit"))
    fit = _as_dict(acf.get("capital_fit"))
    if fit:
        fit["facility_leasing_agent_bridge_status"] = "ready"
        fit["facility_leasing_agent_domain_label"] = bridge.get("domain_label")
        fit["facility_leasing_agent_domain_signal"] = bridge.get("domain_signal")
        fit["facility_leasing_agent_key_metrics"] = bridge.get("key_metrics")
        fit[BRIDGE_KEY] = bridge
        notes = fit.setdefault("notes", [])
        if isinstance(notes, list):
            _append_unique(notes, "Facility & Leasing Agent packet을 읽어 JB우리캐피탈 설비금융·리스 회수가능성 조건을 연결했다.")
        for aff in _as_list(fit.get("affiliates")):
            aff_d = _as_dict(aff)
            if aff_d:
                _mark_item_ready(aff_d, bridge)
        acf["capital_fit"] = fit
    payload["affiliate_category_fit"] = acf

    payload["group_facility_leasing_bridge"] = bridge
    dma = _as_dict(payload.setdefault("dma_inputs", {}))
    sbi = _as_dict(dma.setdefault("specialist_bridge_inputs", {}))
    sbi[AGENT_KEY] = {
        "domain_label": bridge.get("domain_label"),
        "domain_signal": bridge.get("domain_signal"),
        "facility_leasing_score": bridge.get("facility_leasing_score"),
        "key_metrics": bridge.get("key_metrics"),
    }
    dma["specialist_bridge_inputs"] = sbi
    payload["dma_inputs"] = dma

    payload.setdefault("key_findings", [])
    _append_unique(payload["key_findings"], f"Facility & Leasing Agent 결과를 JB Business에 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}.")
    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks")):
        _append_unique(payload["key_risks"], f"Facility & Leasing bridge: {risk}")
    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups")):
        _append_unique(payload["required_followups"], followup)
    return payload


__all__ = ["build_facility_leasing_bridge", "apply_facility_leasing_bridge_to_jb_payload"]
