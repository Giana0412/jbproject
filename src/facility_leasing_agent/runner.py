
# -*- coding: utf-8 -*-
from __future__ import annotations

"""Facility & Leasing Agent runner for latest DMA-JB layout.

Restores the legacy facility_leasing_agent source code path while using the
latest facility_leasing_intake_manifest.json and manifest["output_files"].
No stale legacy result packets are restored.
"""

import argparse
import csv
import json
import math
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    from common.data_paths import company_agent_dir, rel_project_path, normalize_field_name
except Exception:  # pragma: no cover
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")
    def company_agent_dir(company_dir: str, agent_name: str, *, create: bool = True) -> Path:
        p = Path.cwd() / "data" / "반도체" / str(company_dir) / agent_name
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p
    def rel_project_path(path: Path | str) -> str:
        try:
            return str(Path(path).resolve().relative_to(Path.cwd().resolve())).replace('\\','/')
        except Exception:
            return str(path).replace('\\','/')

try:
    from .prompts import (
        FACILITY_LEASING_METHODOLOGY_REFERENCES,
        FACILITY_LEASING_SUMMARY_JSON_SCHEMA,
        FACILITY_LEASING_SYSTEM_PROMPT_KO,
    )
except Exception:  # pragma: no cover
    FACILITY_LEASING_METHODOLOGY_REFERENCES = []
    FACILITY_LEASING_SUMMARY_JSON_SCHEMA = {}
    FACILITY_LEASING_SYSTEM_PROMPT_KO = ""

AGENT_NAME = "facility_leasing"
DISPLAY_NAME = "Facility & Leasing Agent"
DEFAULT_FIELD = "반도체"
DECISION_SCOPE = "facility_leasing_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair"
BRIDGE_VERSION = "facility_leasing_agent_manifest_output_files_bridge_v1.0"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _root() -> Path:
    return Path.cwd()


def _read_text(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "cp949", "euc-kr"):
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_text(errors="replace")


def _read_json(path: Path) -> Any:
    return json.loads(_read_text(path))


def _read_csv_rows(path: Path | None, limit: int | None = None) -> list[dict[str, Any]]:
    if not path or not path.exists() or not path.is_file():
        return []
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            with path.open("r", encoding=enc, newline="") as f:
                rows = [dict(r) for r in csv.DictReader(f)]
            return rows[:limit] if limit else rows
        except UnicodeDecodeError:
            continue
        except Exception:
            return []
    return []


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def _write_md(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _rel(path: Path | str | None) -> str:
    if not path:
        return ""
    try:
        return rel_project_path(Path(path))
    except Exception:
        try:
            return str(Path(path).resolve().relative_to(_root().resolve())).replace("\\", "/")
        except Exception:
            return str(path).replace("\\", "/")


def _resolve_path(value: Any, base_dir: Path | None = None) -> Path | None:
    if value in (None, ""):
        return None
    text = str(value).strip().strip('"').strip("'").replace("\\", "/")
    if not text:
        return None
    marker = "/data/"
    if marker in text and not Path(text).exists():
        text = "data/" + text.split(marker, 1)[1]
    p = Path(text)
    if p.is_absolute():
        return p
    candidates: list[Path] = [_root() / p]
    if base_dir is not None:
        candidates += [base_dir / p, base_dir.parent / p]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


def _to_float(v: Any) -> float | None:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        f = float(v)
    else:
        s = str(v).strip().replace(",", "").replace("%", "")
        if not s or s.lower() in {"nan", "none", "null", "no_official_value", "no_value"}:
            return None
        try:
            f = float(s)
        except Exception:
            return None
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def _safe_int(v: Any) -> int:
    f = _to_float(v)
    return int(f) if f is not None else 0


def _company_agent_candidates(company_dir: str, company: str, field: str) -> list[Path]:
    field = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    root = _root() / "data" / field
    out: list[Path] = []
    for key in [company_dir, company]:
        if key:
            try:
                out.append(company_agent_dir(key, AGENT_NAME, create=False))
            except Exception:
                pass
            out.append(root / key / AGENT_NAME)
    try:
        if root.exists():
            for child in root.iterdir():
                if child.is_dir() and child.name in {company, company_dir}:
                    out.append(child / AGENT_NAME)
    except Exception:
        pass
    seen: set[str] = set(); uniq: list[Path] = []
    for p in out:
        k = str(p)
        if k not in seen:
            seen.add(k); uniq.append(p)
    return uniq


def _find_intake_manifest(company_dir: str, company: str, field: str) -> Path | None:
    candidates: list[Path] = []
    for base in _company_agent_candidates(company_dir, company, field):
        candidates.append(base / "intake" / "facility_leasing_intake_manifest.json")
        candidates.extend(base.glob("intake/*manifest.json"))
    root = _root() / "data" / normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    if root.exists():
        candidates.extend(root.glob("*/facility_leasing/intake/facility_leasing_intake_manifest.json"))
    seen: set[str] = set()
    for p in candidates:
        if str(p) in seen or not p.exists():
            continue
        seen.add(str(p))
        try:
            obj = _read_json(p)
            if not isinstance(obj, dict):
                continue
            vals = {str(obj.get("company_dir", "")).lower(), str(obj.get("company", "")).lower(), str(obj.get("stock_code", "")).lower()}
            wanted = {str(company_dir or "").lower(), str(company or "").lower()}
            if vals & wanted or p.parent.parent.parent.name in {company, company_dir}:
                return p
        except Exception:
            continue
    return None


def _discover_all_manifests(company_dir: str, company: str, field: str) -> list[Path]:
    roots: list[Path] = []
    field_root = _root() / "data" / normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    for x in [field_root / company, field_root / company_dir]:
        if x.exists():
            roots.append(x)
    for key in [company_dir, company]:
        if key:
            try:
                p = company_agent_dir(key, AGENT_NAME, create=False)
                if p.parent.exists():
                    roots.append(p.parent)
            except Exception:
                pass
    out: list[Path] = []
    seen: set[str] = set()
    for r in roots:
        for p in r.rglob("*manifest.json"):
            if p.is_file() and str(p) not in seen and not p.name.endswith("_agent_manifest.json"):
                out.append(p); seen.add(str(p))
    return sorted(out, key=lambda p: str(p))


def _json_preview(obj: Any, max_items: int = 3) -> dict[str, Any]:
    if isinstance(obj, dict):
        return {"json_type": "object", "top_level_keys": list(obj.keys())[:80], "key_count": len(obj)}
    if isinstance(obj, list):
        sample = obj[:max_items]
        keys: list[str] = []
        if sample and isinstance(sample[0], dict):
            keys = list(sample[0].keys())[:80]
        return {"json_type": "array", "row_count": len(obj), "sample_item_keys": keys, "sample_items": sample}
    return {"json_type": type(obj).__name__, "preview": str(obj)[:500]}


def _collect_manifest_context(company_dir: str, company: str, field: str, focus_manifest: Path | None) -> dict[str, Any]:
    manifests = _discover_all_manifests(company_dir, company, field)
    entries: list[dict[str, Any]] = []
    referenced_files: dict[str, str] = {}
    for mp in manifests:
        try:
            obj = _read_json(mp)
        except Exception as e:
            entries.append({"path": _rel(mp), "error": str(e)[:300]})
            continue
        output_files = obj.get("output_files") if isinstance(obj, dict) else None
        if not isinstance(output_files, dict):
            output_files = obj.get("outputs") if isinstance(obj, dict) and isinstance(obj.get("outputs"), dict) else {}
        file_previews: dict[str, Any] = {}
        for key, val in (output_files or {}).items():
            p = _resolve_path(val, mp.parent)
            if not p:
                continue
            referenced_files[key] = _rel(p)
            if p.exists() and p.is_file():
                try:
                    if p.suffix.lower() == ".json":
                        file_previews[key] = {"path": _rel(p), **_json_preview(_read_json(p))}
                    elif p.suffix.lower() == ".csv":
                        rows = _read_csv_rows(p, limit=5)
                        file_previews[key] = {"path": _rel(p), "csv_preview_rows": rows, "preview_row_count": len(rows)}
                    elif p.suffix.lower() in {".md", ".txt"}:
                        file_previews[key] = {"path": _rel(p), "text_preview": _read_text(p)[:1200]}
                    else:
                        file_previews[key] = {"path": _rel(p), "suffix": p.suffix}
                except Exception as e:
                    file_previews[key] = {"path": _rel(p), "error": str(e)[:300]}
        entries.append({
            "path": _rel(mp),
            "agent_or_intake": str(obj.get("agent") or obj.get("intake") or obj.get("agent_name") or mp.parent.parent.name) if isinstance(obj, dict) else mp.parent.parent.name,
            "status": obj.get("status") if isinstance(obj, dict) else None,
            "output_files": {k: _rel(_resolve_path(v, mp.parent)) for k, v in (output_files or {}).items()},
            "file_previews": file_previews,
        })
    return {
        "bridge_version": BRIDGE_VERSION,
        "input_manifest_count": len(manifests),
        "facility_leasing_intake_manifest": _rel(focus_manifest) if focus_manifest else None,
        "intake_manifest_found": bool(focus_manifest),
        "referenced_files": referenced_files,
        "intake_manifests": entries,
    }


def _fallback_files(out_dir: Path) -> dict[str, Path | None]:
    intake = out_dir / "intake"
    return {
        "manifest_json": intake / "facility_leasing_intake_manifest.json",
        "raw_json": intake / "facility_leasing_raw.json",
        "source_events_csv": intake / "facility_leasing_source_events.csv",
        "capex_metrics_csv": intake / "facility_leasing_capex_metrics.csv",
        "asset_lease_metrics_csv": intake / "facility_leasing_asset_lease_metrics.csv",
        "source_map_json": intake / "facility_leasing_source_map.json",
    }


def _resolve_intake_files(manifest_path: Path | None, out_dir: Path) -> dict[str, Path | None]:
    files = _fallback_files(out_dir)
    if manifest_path and manifest_path.exists():
        try:
            m = _read_json(manifest_path)
            output_files = m.get("output_files") if isinstance(m, dict) else {}
            if not isinstance(output_files, dict):
                output_files = {}
            aliases = {
                "manifest_json": ["manifest_json"],
                "raw_json": ["raw_json", "facility_leasing_raw_json"],
                "source_events_csv": ["source_events_csv", "events_csv"],
                "capex_metrics_csv": ["capex_metrics_csv", "capex_csv"],
                "asset_lease_metrics_csv": ["asset_lease_metrics_csv", "asset_metrics_csv", "assets_csv"],
                "source_map_json": ["source_map_json"],
            }
            for canonical, keys in aliases.items():
                for key in keys:
                    if key in output_files:
                        files[canonical] = _resolve_path(output_files[key], manifest_path.parent)
                        break
        except Exception:
            pass
    for key, p in list(files.items()):
        if p and not p.exists():
            files[key] = None
    return files


def _mean(values: Sequence[float]) -> float | None:
    vals = [v for v in values if v is not None and not math.isnan(v)]
    return sum(vals) / len(vals) if vals else None


def _latest_by_year(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    best = None; best_year = -10**9
    for r in rows:
        y = _safe_int(r.get("year"))
        if y >= best_year:
            best_year = y; best = r
    return best


def _derive_metrics(capex_rows: list[dict[str, Any]], asset_rows: list[dict[str, Any]], event_rows: list[dict[str, Any]], raw: Any) -> dict[str, Any]:
    capex_found = [r for r in capex_rows if str(r.get("source_status", "")).upper() == "FOUND" or _to_float(r.get("capex_amount")) is not None]
    asset_found = [r for r in asset_rows if str(r.get("source_status", "")).upper() == "FOUND" or _to_float(r.get("thstrm_amount")) is not None]
    event_found = [r for r in event_rows if str(r.get("source_status", "")).upper() == "FOUND"]
    latest_capex = _latest_by_year(capex_found) or {}
    latest_assets = _latest_by_year(asset_found) or {}
    capex_amounts = [_to_float(r.get("capex_amount")) for r in capex_found]
    capex_to_revenue = [_to_float(r.get("capex_to_revenue_pct")) for r in capex_found]
    capex_to_ppe = [_to_float(r.get("capex_to_ppe_pct")) for r in capex_found]
    years = sorted({_safe_int(r.get("year")) for r in capex_found if _safe_int(r.get("year"))})
    asset_metric_counts: dict[str, int] = {}
    latest_asset_values: dict[str, Any] = {}
    for r in asset_found:
        metric = str(r.get("metric") or "unknown")
        asset_metric_counts[metric] = asset_metric_counts.get(metric, 0) + 1
        latest_asset_values[metric] = _to_float(r.get("thstrm_amount"))
    categories: dict[str, int] = {}
    for r in event_found:
        cat = str(r.get("category") or "unknown")
        categories[cat] = categories.get(cat, 0) + 1
    raw_norm = raw if isinstance(raw, dict) else {}
    collection_errors = raw_norm.get("collection_errors") if isinstance(raw_norm.get("collection_errors"), list) else []
    facility_disclosures = raw_norm.get("facility_disclosures") if isinstance(raw_norm.get("facility_disclosures"), list) else []
    lease_notes = raw_norm.get("lease_notes") if isinstance(raw_norm.get("lease_notes"), dict) else {}
    property_asset_notes = raw_norm.get("property_asset_notes") if isinstance(raw_norm.get("property_asset_notes"), dict) else {}
    return {
        "source_event_rows": len(event_rows),
        "source_event_found_rows": len(event_found),
        "capex_metric_rows": len(capex_rows),
        "capex_found_rows": len(capex_found),
        "asset_lease_metric_rows": len(asset_rows),
        "asset_lease_found_rows": len(asset_found),
        "capex_years": years,
        "latest_capex_year": _safe_int(latest_capex.get("year")) if latest_capex else None,
        "latest_capex_amount": _to_float(latest_capex.get("capex_amount")) if latest_capex else None,
        "latest_revenue_amount": _to_float(latest_capex.get("revenue_amount")) if latest_capex else None,
        "latest_ppe_amount": _to_float(latest_capex.get("ppe_amount")) if latest_capex else None,
        "latest_capex_to_revenue_pct": _to_float(latest_capex.get("capex_to_revenue_pct")) if latest_capex else None,
        "latest_capex_to_ppe_pct": _to_float(latest_capex.get("capex_to_ppe_pct")) if latest_capex else None,
        "avg_capex_amount": _mean([v for v in capex_amounts if v is not None]),
        "avg_capex_to_revenue_pct": _mean([v for v in capex_to_revenue if v is not None]),
        "avg_capex_to_ppe_pct": _mean([v for v in capex_to_ppe if v is not None]),
        "asset_metric_counts": asset_metric_counts,
        "latest_asset_values_by_metric": latest_asset_values,
        "event_category_counts": categories,
        "facility_disclosure_count": len(facility_disclosures),
        "lease_note_year_count": len([k for k, v in lease_notes.items() if v]),
        "property_asset_note_year_count": len([k for k, v in property_asset_notes.items() if v]),
        "collection_error_count": len(collection_errors),
        "external_price_reference_status": raw_norm.get("external_price_reference_status") or "UNKNOWN_OR_NOT_PROVIDED",
    }


def _score_label(metrics: dict[str, Any]) -> tuple[str, float, list[str], list[str], list[str]]:
    found = metrics.get("source_event_found_rows", 0) + metrics.get("capex_found_rows", 0) + metrics.get("asset_lease_found_rows", 0)
    latest_capex_ratio = metrics.get("latest_capex_to_revenue_pct")
    latest_ppe = metrics.get("latest_ppe_amount")
    lease_years = metrics.get("lease_note_year_count", 0)
    property_years = metrics.get("property_asset_note_year_count", 0)
    errors = metrics.get("collection_error_count", 0)
    score = 0.0
    if metrics.get("capex_found_rows", 0) >= 3: score += 0.18
    elif metrics.get("capex_found_rows", 0) > 0: score += 0.08
    if metrics.get("asset_lease_found_rows", 0) >= 5: score += 0.15
    elif metrics.get("asset_lease_found_rows", 0) > 0: score += 0.07
    if metrics.get("source_event_found_rows", 0) >= 3: score += 0.13
    elif metrics.get("source_event_found_rows", 0) > 0: score += 0.05
    if latest_capex_ratio is not None:
        if latest_capex_ratio >= 8: score += 0.14
        elif latest_capex_ratio >= 3: score += 0.08
        elif latest_capex_ratio > 0: score += 0.03
    if latest_ppe is not None and latest_ppe > 0: score += 0.10
    if lease_years > 0: score += 0.06
    if property_years > 0: score += 0.06
    if errors: score -= min(0.12, errors * 0.03)
    score = max(-0.2, min(0.65, score))
    if found == 0:
        label = "insufficient"; score = -0.10
    elif score >= 0.42:
        label = "positive"
    elif score >= 0.18:
        label = "neutral"
    else:
        label = "caution"
    findings = []
    risks = []
    followups = []
    if metrics.get("capex_found_rows", 0):
        findings.append(f"CAPEX metrics found for {metrics.get('capex_found_rows')} rows; latest_capex_to_revenue_pct={metrics.get('latest_capex_to_revenue_pct')}.")
    else:
        risks.append("CAPEX 현금흐름/유형자산 취득 계정이 충분히 확인되지 않았습니다.")
        followups.append("최근 사업보고서 주석과 현금흐름표에서 설비투자 목적·금액·일정을 확인해야 합니다.")
    if metrics.get("asset_lease_found_rows", 0):
        findings.append(f"PPE/lease asset metrics found for {metrics.get('asset_lease_found_rows')} rows.")
    else:
        risks.append("유형자산·사용권자산·리스부채 관련 정량 행이 부족합니다.")
    if metrics.get("source_event_found_rows", 0):
        findings.append(f"Facility note evidence events found: {metrics.get('source_event_found_rows')} rows.")
    if str(metrics.get("external_price_reference_status", "")).upper().find("G2B") >= 0:
        risks.append("외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다.")
    if label in {"caution", "insufficient"}:
        followups.append("대상 설비 목록, 담보권 설정 가능성, 보험·소유권·처분 가능성 증빙을 보완해야 합니다.")
    return label, round(score, 4), findings, risks, followups


def _metric(name: str, value: Any, unit: str, period: str, formula: str, source_refs: list[str], interpretation: str) -> dict[str, Any]:
    missing = value is None or value == ""
    return {"name": name, "value": value, "unit": unit, "period": period, "formula": formula, "source_refs": source_refs, "missing": missing, "interpretation": interpretation}


def _make_md(packet: dict[str, Any]) -> str:
    lines = [f"# Facility & Leasing Agent Packet - {packet.get('company','')}", ""]
    for k in ["status", "company_dir", "stock_code", "domain_label", "domain_signal"]:
        lines.append(f"- {k}: `{packet.get(k)}`")
    lines += ["", "## Summary", str(packet.get("summary", "")), "", "## Key findings"]
    lines += [f"- {x}" for x in packet.get("key_findings", [])] or ["- 확인된 핵심 finding이 부족합니다."]
    lines += ["", "## Key risks"]
    lines += [f"- {x}" for x in packet.get("key_risks", [])] or ["- 별도 risk 없음"]
    lines += ["", "## Required follow-ups"]
    lines += [f"- {x}" for x in packet.get("required_followups", [])] or ["- 없음"]
    lines += ["", "## Metric snapshots", "| metric | value | unit | period |", "|---|---:|---|---|"]
    for m in packet.get("metric_snapshots", []):
        lines.append(f"| {m.get('name')} | {'' if m.get('value') is None else m.get('value')} | {m.get('unit','')} | {m.get('period','')} |")
    return "\n".join(lines) + "\n"


def run_facility_leasing_agent(*, company_dir: str, company: str, stock_code: str | None = None, field: str = DEFAULT_FIELD, strict: bool = False, **_: Any) -> dict[str, Any]:
    print(f"[Facility & Leasing Agent] 시작: {company} / {company_dir}")
    field = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    out_dir = company_agent_dir(company_dir or company, AGENT_NAME, create=True)
    manifest_path = _find_intake_manifest(company_dir, company, field)
    if strict and not manifest_path:
        raise FileNotFoundError(f"facility_leasing_intake_manifest.json not found for {company}")
    files = _resolve_intake_files(manifest_path, out_dir)
    print(f"[Facility & Leasing Agent] input manifests: {len(_discover_all_manifests(company_dir, company, field))}")
    print("[Facility & Leasing Agent] facility_csv_inputs: " + ", ".join(f"{k}={v}" for k, v in files.items() if k.endswith('_csv') and v))
    capex_rows = _read_csv_rows(files.get("capex_metrics_csv"))
    asset_rows = _read_csv_rows(files.get("asset_lease_metrics_csv"))
    event_rows = _read_csv_rows(files.get("source_events_csv"))
    raw = {}
    if files.get("raw_json") and files["raw_json"].exists():
        try: raw = _read_json(files["raw_json"])
        except Exception: raw = {}
    source_map = None
    if files.get("source_map_json") and files["source_map_json"].exists():
        try: source_map = _read_json(files["source_map_json"])
        except Exception: source_map = None
    metrics = _derive_metrics(capex_rows, asset_rows, event_rows, raw)
    label, signal, findings, risks, followups = _score_label(metrics)
    status = "READY_WITH_FACILITY_LEASING_INTAKE" if manifest_path and (capex_rows or asset_rows or event_rows) else "READY_WITH_FACILITY_LEASING_INTAKE_LIMITED"
    source_refs = [v for v in [_rel(files.get("capex_metrics_csv")), _rel(files.get("asset_lease_metrics_csv")), _rel(files.get("source_events_csv")), _rel(files.get("raw_json"))] if v]
    packet = {
        "agent": "facility_leasing_agent",
        "status": status,
        "agent_version": "facility_leasing_agent_latest_manifest_bridge_v1.0",
        "created_at": _now(),
        "company": company,
        "company_dir": company_dir,
        "stock_code": stock_code or "",
        "field": field,
        "domain_label": label,
        "domain_signal": signal,
        "summary": f"{company} Facility & Leasing Agent는 최신 Facility Leasing Intake manifest와 output_files CSV/JSON을 읽어 CAPEX, PPE/유형자산, 사용권자산·리스부채, 설비주석 evidence를 평가했습니다. domain_label={label}, domain_signal={signal}입니다.",
        "metric_snapshots": [
            _metric("source_event_found_rows", metrics.get("source_event_found_rows"), "rows", "2021~latest", "count(source_events where source_status=FOUND)", source_refs, "DART 설비/생산능력/리스 주석 evidence 행 수"),
            _metric("capex_found_rows", metrics.get("capex_found_rows"), "rows", "2021~latest", "count(capex_metrics where capex_amount is not null)", source_refs, "CAPEX 계정 확인 행 수"),
            _metric("latest_capex_amount", metrics.get("latest_capex_amount"), "KRW", str(metrics.get("latest_capex_year") or "latest"), "latest facility_leasing_capex_metrics.capex_amount", source_refs, "최근 CAPEX 금액"),
            _metric("latest_capex_to_revenue_pct", metrics.get("latest_capex_to_revenue_pct"), "%", str(metrics.get("latest_capex_year") or "latest"), "latest capex_amount / revenue_amount * 100", source_refs, "매출 대비 설비투자 강도"),
            _metric("latest_ppe_amount", metrics.get("latest_ppe_amount"), "KRW", str(metrics.get("latest_capex_year") or "latest"), "latest PPE account amount", source_refs, "유형자산 규모 proxy"),
            _metric("lease_note_year_count", metrics.get("lease_note_year_count"), "years", "2021~latest", "count(raw.lease_notes with content)", source_refs, "리스 주석 확인 연도 수"),
        ],
        "key_findings": findings,
        "key_risks": risks,
        "condition_candidates": [],
        "required_followups": followups,
        "data_gaps": [x for x in risks if "부족" in x or "제외" in x],
        "dma_inputs": {
            "data_coverage": round(min(1.0, (metrics.get("capex_found_rows", 0) + metrics.get("asset_lease_found_rows", 0) + metrics.get("source_event_found_rows", 0)) / 20.0), 4),
            "source_authority_score": 0.9 if manifest_path else 0.4,
            "recency_score": 0.8 if metrics.get("latest_capex_year") and metrics.get("latest_capex_year") >= 2024 else 0.5,
            "conflict_count": 0,
            "missing_critical_count": int(metrics.get("capex_found_rows", 0) == 0) + int(metrics.get("asset_lease_found_rows", 0) == 0),
        },
        "facility_leasing_csv_input_context": {
            "csv_enrichment_version": "facility_leasing_agent_csv_input_bridge_v1.0",
            "csv_input_files": {k: _rel(v) for k, v in files.items() if v},
            "mapped_values": metrics,
            "source_map_preview": _json_preview(source_map) if source_map is not None else None,
            "sample_rows": {
                "capex_metrics": capex_rows[:5],
                "asset_lease_metrics": asset_rows[:5],
                "source_events": event_rows[:5],
            },
        },
        "agent_input_manifest_context": _collect_manifest_context(company_dir, company, field, manifest_path),
        "methodology_references": FACILITY_LEASING_METHODOLOGY_REFERENCES,
        "prompt_contract": {
            "system_prompt_available": bool(FACILITY_LEASING_SYSTEM_PROMPT_KO),
            "summary_schema_keys": list(FACILITY_LEASING_SUMMARY_JSON_SCHEMA.keys()) if isinstance(FACILITY_LEASING_SUMMARY_JSON_SCHEMA, dict) else [],
        },
        "decision_label_scope": DECISION_SCOPE,
        "responsibility_boundary": "Specialist Agent는 최종 승인/조건부 승인/유보/부결을 결정하지 않고 Auditor/Chair용 domain signal만 생성한다.",
    }
    packet_path = out_dir / "facility_leasing_agent_packet.json"
    summary_path = out_dir / "facility_leasing_agent_summary.json"
    manifest_out = out_dir / "facility_leasing_agent_manifest.json"
    md_path = out_dir / "facility_leasing_agent_packet.md"
    alias_json = out_dir / f"{company_dir}_facility_leasing_agent_packet.json"
    alias_md = out_dir / f"{company_dir}_facility_leasing_agent_packet.md"
    summary = {k: packet[k] for k in ["agent", "status", "created_at", "company", "company_dir", "stock_code", "field", "domain_label", "domain_signal", "summary", "decision_label_scope"]}
    summary["metric_snapshot_count"] = len(packet["metric_snapshots"])
    manifest = {
        "agent": "facility_leasing_agent",
        "status": status,
        "created_at": _now(),
        "company": company,
        "company_dir": company_dir,
        "stock_code": stock_code or "",
        "field": field,
        "input_manifest": _rel(manifest_path) if manifest_path else None,
        "input_files": {k: _rel(v) for k, v in files.items() if v},
        "output_files": {
            "packet_json": _rel(packet_path),
            "summary_json": _rel(summary_path),
            "manifest_json": _rel(manifest_out),
            "packet_md": _rel(md_path),
            "company_dir_packet_json": _rel(alias_json),
        },
        "domain_label": label,
        "domain_signal": signal,
        "decision_label_scope": DECISION_SCOPE,
        "agent_input_manifest_context": packet["agent_input_manifest_context"],
    }
    _write_json(packet_path, packet); _write_json(alias_json, packet); _write_json(summary_path, summary); _write_json(manifest_out, manifest)
    md = _make_md(packet)
    _write_md(md_path, md); _write_md(alias_md, md)
    print(f"[Facility & Leasing Agent] manifest 저장: {manifest_out}")
    print(f"[Facility & Leasing Agent] status: {status}")
    return packet


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run Facility & Leasing Agent for one company")
    p.add_argument("--company-dir", required=True)
    p.add_argument("--company", required=True)
    p.add_argument("--stock-code", default="")
    p.add_argument("--field", default=DEFAULT_FIELD)
    p.add_argument("--strict", action="store_true")
    args = p.parse_args(argv)
    packet = run_facility_leasing_agent(company_dir=args.company_dir, company=args.company, stock_code=args.stock_code, field=args.field, strict=args.strict)
    print(json.dumps({"status": packet.get("status"), "domain_label": packet.get("domain_label"), "domain_signal": packet.get("domain_signal")}, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
