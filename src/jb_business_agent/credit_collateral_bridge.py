# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Credit & Collateral Agent packet into JB Business.

This module is post-processing only. It does not recollect data and does not
make final approval/rejection decisions. It reads
``data/<field>/<company>/credit_collateral/credit_collateral_agent_packet.json``
and injects a compact, Auditor-readable bridge into the JB Business packet.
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

BRIDGE_KEY = "credit_collateral_bridge"
AGENT_KEY = "credit_collateral"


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


def infer_credit_collateral_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    root = _field_dir(field)
    candidates: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "credit_collateral"
        candidates.extend([
            base / "credit_collateral_agent_packet.json",
            base / f"{safe_name(company, company)}_credit_collateral_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_credit_collateral_agent_packet.json",
        ])
    for candidate in candidates:
        if candidate.exists():
            return candidate

    tokens = {str(company_dir or "").strip(), str(company or "").strip(), company_slug(company_dir), company_slug(company)}
    tokens = {t for t in tokens if t}
    if root.exists():
        for path in root.rglob("credit_collateral/credit_collateral_agent_packet.json"):
            try:
                payload = _read_json(path)
            except Exception:
                continue
            keys = {str(payload.get("company_dir") or "").strip(), str(payload.get("company") or "").strip(), str(payload.get("company_name") or "").strip()}
            if tokens & {k for k in keys if k}:
                return path
    return None


def _metrics(packet: Mapping[str, Any]) -> dict[str, Any]:
    metrics = _as_dict(packet.get("metrics"))
    if metrics:
        return metrics
    out: dict[str, Any] = {}
    for item in _as_list(packet.get("metric_snapshots")):
        d = _as_dict(item)
        name = d.get("name")
        if name:
            out[str(name)] = d.get("value")
    return out


def _bridge_score(packet: Mapping[str, Any], metrics: Mapping[str, Any]) -> float:
    label = str(packet.get("domain_label") or "insufficient").lower()
    signal = _to_float(packet.get("domain_signal"), None)
    if signal is not None:
        return round(max(0.0, min(100.0, (signal + 1.0) * 50.0)), 2)
    quality = _to_float(metrics.get("evidence_quality_score"), 50.0) or 50.0
    if label == "positive":
        return max(60.0, quality)
    if label == "neutral":
        return max(45.0, quality)
    if label == "caution":
        return min(60.0, quality)
    if label == "critical":
        return min(35.0, quality)
    return min(45.0, quality)


def _candidate_hints(label: str, score: float) -> dict[str, Any]:
    label_l = str(label or "insufficient").lower()
    if label_l == "critical" or score < 30:
        bank = capital = group = "supplement_request_candidate"
    elif label_l in {"caution", "insufficient"} or score < 55:
        bank = capital = group = "supplement_request_candidate"
    else:
        bank = capital = "conditional_candidate"
        group = "conditional_candidate"
    return {
        "bank_candidate_label_hint": bank,
        "capital_candidate_label_hint": capital,
        "group_candidate_label_hint": group,
    }


def build_credit_collateral_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_credit_collateral_packet_path(company_dir=company_dir, company=company, field=field)
    if not path:
        return {
            "status": "missing",
            "found": False,
            "source_refs": [],
            "data_gaps": ["Credit & Collateral Agent packet not found"],
            "required_followups": ["Run `python main.py credit-collateral --company-dir <dir> --company <name>` before JB Business."],
        }

    packet = _read_json(path)
    metrics = _metrics(packet)
    label = str(packet.get("domain_label") or "insufficient")
    signal = _to_float(packet.get("domain_signal"), 0.0) or 0.0
    score = _bridge_score(packet, metrics)
    hints = _candidate_hints(label, score)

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
        "credit_collateral_score": score,
        **hints,
        "summary": packet.get("summary"),
        "key_metrics": {
            "domain_label": label,
            "domain_signal": signal,
            "credit_collateral_score": score,
            "evidence_quality_score": metrics.get("evidence_quality_score"),
            "quality_check_label": metrics.get("quality_check_label"),
            "quality_check_score": metrics.get("quality_check_score"),
            "data_coverage": metrics.get("data_coverage"),
            "guarantee_amount_candidate_years": metrics.get("guarantee_amount_candidate_years"),
            "related_party_evidence_years": metrics.get("related_party_evidence_years"),
            "missing_critical_count": metrics.get("missing_critical_count"),
            "conflict_count": metrics.get("conflict_count"),
        },
        "key_findings": _str_list(packet.get("key_findings"))[:5],
        "key_risks": _str_list(packet.get("key_risks"))[:5],
        "conditions": _str_list(packet.get("condition_candidates"))[:8],
        "required_followups": _str_list(packet.get("required_followups"))[:8],
        "source_refs": [{
            "source_type": "local_json",
            "source_name": "Credit & Collateral Agent packet",
            "path": rel_project_path(path),
            "agent": AGENT_KEY,
            "status": packet.get("status"),
        }],
    }


def _is_stale_gap(value: Any) -> bool:
    text = str(value or "").lower()
    return ("credit_collateral" in text or "credit collateral" in text) and any(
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
        ("basis", ["Credit & Collateral Agent가 담보·보증·질권·우발부채·특수관계자 신용보강 evidence를 제공했다."]),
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
            "credit_collateral_score": bridge.get("credit_collateral_score"),
            "key_metrics": bridge.get("key_metrics"),
        },
        "unit": "bridge_status_and_score",
        "period": "latest_agent_packet",
        "formula": "read credit_collateral_agent_packet and map collateral/guarantee/contingent-liability evidence into JB affiliate precheck",
        "source_refs": bridge.get("source_refs") or [],
        "missing": bridge.get("status") != "ready",
        "interpretation": "은행·캐피탈·금융지주 판단에 필요한 담보·보증·우발부채 신용보강 bridge",
    }


def apply_credit_collateral_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_credit_collateral_bridge(company_dir=company_dir, company=company, field=field)
    payload[BRIDGE_KEY] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_KEY)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"Credit & Collateral bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    for affiliate in ["전북은행", "광주은행", "JB우리캐피탈", "JB금융지주"]:
        item = _as_dict(precheck.get(affiliate))
        if item:
            _mark_item_ready(item, bridge)
            precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck

    acf = _as_dict(payload.get("affiliate_category_fit"))
    for key in ["bank_fit", "capital_fit"]:
        fit = _as_dict(acf.get(key))
        if fit:
            fit["credit_collateral_agent_bridge_status"] = "ready"
            fit["credit_collateral_agent_domain_label"] = bridge.get("domain_label")
            fit["credit_collateral_agent_domain_signal"] = bridge.get("domain_signal")
            fit["credit_collateral_agent_key_metrics"] = bridge.get("key_metrics")
            fit[BRIDGE_KEY] = bridge
            notes = fit.setdefault("notes", [])
            if isinstance(notes, list):
                _append_unique(notes, "Credit & Collateral Agent packet을 읽어 담보·보증·우발부채 신용보강 조건을 연결했다.")
            for aff in _as_list(fit.get("affiliates")):
                aff_d = _as_dict(aff)
                if aff_d:
                    _mark_item_ready(aff_d, bridge)
            acf[key] = fit
    payload["affiliate_category_fit"] = acf

    payload["group_credit_collateral_bridge"] = bridge
    dma = _as_dict(payload.setdefault("dma_inputs", {}))
    sbi = _as_dict(dma.setdefault("specialist_bridge_inputs", {}))
    sbi[AGENT_KEY] = {
        "domain_label": bridge.get("domain_label"),
        "domain_signal": bridge.get("domain_signal"),
        "credit_collateral_score": bridge.get("credit_collateral_score"),
        "key_metrics": bridge.get("key_metrics"),
    }
    dma["specialist_bridge_inputs"] = sbi
    payload["dma_inputs"] = dma

    payload.setdefault("key_findings", [])
    _append_unique(payload["key_findings"], f"Credit & Collateral Agent 결과를 JB Business에 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}.")
    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks")):
        _append_unique(payload["key_risks"], f"Credit & Collateral bridge: {risk}")
    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups")):
        _append_unique(payload["required_followups"], followup)
    return payload


__all__ = ["build_credit_collateral_bridge", "apply_credit_collateral_bridge_to_jb_payload"]
