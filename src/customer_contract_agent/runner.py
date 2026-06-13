# -*- coding: utf-8 -*-
from __future__ import annotations

"""Customer Contract Agent runner for latest DMA-JB layout.

This module restores the legacy customer_contract_agent code path without
restoring stale company outputs. It reads customer_contract_intake_manifest.json
and files referenced by manifest["output_files"] so the Agent can use both the
manifest metadata and concrete CSV/JSON evidence produced by the latest Intake.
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
            return str(Path(path).resolve().relative_to(Path.cwd().resolve())).replace('\\', '/')
        except Exception:
            return str(path).replace('\\', '/')

try:
    from .prompts import (
        CUSTOMER_CONTRACT_METHODOLOGY_REFERENCES,
        CUSTOMER_CONTRACT_SUMMARY_JSON_SCHEMA,
        CUSTOMER_CONTRACT_SYSTEM_PROMPT_KO,
    )
except Exception:  # pragma: no cover
    CUSTOMER_CONTRACT_METHODOLOGY_REFERENCES = []
    CUSTOMER_CONTRACT_SUMMARY_JSON_SCHEMA = {}
    CUSTOMER_CONTRACT_SYSTEM_PROMPT_KO = ""

AGENT_NAME = "customer_contract"
DISPLAY_NAME = "Customer Contract Agent"
DEFAULT_FIELD = "반도체"
DECISION_SCOPE = "customer_contract_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair"
BRIDGE_VERSION = "customer_contract_agent_manifest_output_files_bridge_v1.0"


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
    # If a Windows absolute path includes /data/, prefer project-relative part.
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
                if not child.is_dir():
                    continue
                if child.name in {company, company_dir}:
                    out.append(child / AGENT_NAME)
    except Exception:
        pass
    uniq: list[Path] = []
    seen: set[str] = set()
    for p in out:
        k = str(p)
        if k not in seen:
            seen.add(k)
            uniq.append(p)
    return uniq


def _find_intake_manifest(company_dir: str, company: str, field: str) -> Path | None:
    candidates: list[Path] = []
    for base in _company_agent_candidates(company_dir, company, field):
        candidates.append(base / "intake" / "customer_contract_intake_manifest.json")
        candidates.extend(base.glob("intake/*manifest.json"))
    # constrained last resort, under customer_contract/intake only
    root = _root() / "data" / normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    if root.exists():
        candidates.extend(root.glob("*/customer_contract/intake/customer_contract_intake_manifest.json"))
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
                out.append(p)
                seen.add(str(p))
    return sorted(out, key=lambda p: str(p))


def _json_preview(obj: Any, max_items: int = 3) -> dict[str, Any]:
    if isinstance(obj, dict):
        return {"json_type": "object", "top_level_keys": list(obj.keys())[:60], "key_count": len(obj)}
    if isinstance(obj, list):
        sample = obj[:max_items]
        keys: list[str] = []
        if sample and isinstance(sample[0], dict):
            keys = list(sample[0].keys())[:60]
        return {"json_type": "array", "row_count": len(obj), "sample_item_keys": keys, "sample_items": sample}
    return {"json_type": type(obj).__name__, "preview": str(obj)[:500]}


def _csv_profile(path: Path, max_preview_rows: int = 5) -> dict[str, Any]:
    rows = _read_csv_rows(path)
    columns = list(rows[0].keys()) if rows else []
    return {"path": _rel(path), "exists": path.exists(), "row_count": len(rows), "columns": columns, "preview_rows": rows[:max_preview_rows]}


def _load_manifest_context(manifest_path: Path) -> dict[str, Any]:
    manifest = _read_json(manifest_path)
    if not isinstance(manifest, dict):
        manifest = {"_non_object_manifest": manifest}
    output_files = manifest.get("output_files")
    if not isinstance(output_files, dict):
        output_files = {"manifest_json": _rel(manifest_path)}
        for p in sorted(manifest_path.parent.glob("*")):
            if p.suffix.lower() in {".json", ".csv", ".md", ".txt", ".xlsx"} and p.name != manifest_path.name:
                output_files[p.stem] = _rel(p)
    resolved: dict[str, str] = {}
    previews: dict[str, Any] = {}
    for key, value in output_files.items():
        p = _resolve_path(value, manifest_path.parent)
        if not p:
            continue
        resolved[str(key)] = _rel(p)
        if not p.exists() or not p.is_file():
            previews[str(key)] = {"path": _rel(p), "exists": False}
            continue
        try:
            if p.suffix.lower() == ".json":
                previews[str(key)] = {"path": _rel(p), **_json_preview(_read_json(p))}
            elif p.suffix.lower() == ".csv":
                previews[str(key)] = _csv_profile(p)
            elif p.suffix.lower() in {".md", ".txt"}:
                body = _read_text(p)
                previews[str(key)] = {"path": _rel(p), "char_count": len(body), "snippet": body[:1400]}
            else:
                previews[str(key)] = {"path": _rel(p), "exists": True, "kind": p.suffix.lower().lstrip('.'), "size_bytes": p.stat().st_size}
        except Exception as exc:
            previews[str(key)] = {"path": _rel(p), "error": str(exc)[:300]}
    return {"manifest": manifest, "output_files_resolved": resolved, "output_file_previews": previews}


def _to_float(v: Any) -> float | None:
    if v in (None, "", "NaN", "nan", "NO_OFFICIAL_VALUE"):
        return None
    try:
        f = float(str(v).replace(",", "").replace("%", "").strip())
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except Exception:
        return None


def _truthy(v: Any) -> bool:
    return str(v or "").strip().lower() in {"y", "yes", "true", "1", "found", "available", "확인", "확인됨"}


def _first_path(resolved: Mapping[str, str], *keys: str) -> Path | None:
    for k in keys:
        if k in resolved:
            p = _resolve_path(resolved.get(k))
            if p:
                return p
    return None


def _derive_metrics(manifest: dict[str, Any], resolved: dict[str, str]) -> dict[str, Any]:
    counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
    status = str(manifest.get("status") or "")
    collection_mode = str(manifest.get("collection_mode") or "")
    normalized_path = _first_path(resolved, "normalized_json", "customer_contract_normalized")
    raw_path = _first_path(resolved, "raw_json", "customer_contract_raw")
    yearly_path = _first_path(resolved, "yearly_metrics_csv", "customer_contract_yearly_metrics")
    receivable_path = _first_path(resolved, "receivable_metrics_csv", "customer_contract_receivable_metrics")
    supply_path = _first_path(resolved, "supply_contracts_csv", "customer_contract_supply_contracts")
    snippets_path = _first_path(resolved, "snippets_csv", "customer_contract_snippets")
    events_path = _first_path(resolved, "source_events_csv", "customer_contract_source_events")

    yearly_rows = _read_csv_rows(yearly_path) if yearly_path else []
    receivable_rows = _read_csv_rows(receivable_path) if receivable_path else []
    supply_rows = _read_csv_rows(supply_path) if supply_path else []
    snippets_rows = _read_csv_rows(snippets_path) if snippets_path else []
    events_rows = _read_csv_rows(events_path) if events_path else []

    normalized_obj: Any = {}
    if normalized_path and normalized_path.exists():
        try:
            normalized_obj = _read_json(normalized_path)
        except Exception:
            normalized_obj = {}
    raw_obj: Any = {}
    if raw_path and raw_path.exists():
        try:
            raw_obj = _read_json(raw_path)
        except Exception:
            raw_obj = {}

    metrics: dict[str, Any] = {
        "collection_status": status,
        "collection_mode": collection_mode,
        "yearly_metric_rows": counts.get("yearly_metric_rows", len(yearly_rows)),
        "receivable_metric_rows": counts.get("receivable_metric_rows", len(receivable_rows)),
        "supply_contract_rows": counts.get("supply_contract_rows", len(supply_rows)),
        "snippet_rows": counts.get("snippet_rows", len(snippets_rows)),
        "source_event_rows": counts.get("source_event_rows", len(events_rows)),
        "csv_yearly_rows": len(yearly_rows),
        "csv_receivable_rows": len(receivable_rows),
        "csv_supply_contract_rows": len(supply_rows),
        "csv_snippet_rows": len(snippets_rows),
        "csv_source_event_rows": len(events_rows),
    }

    # Placeholder rows like NO_ROWS should not be treated as real evidence.
    def real_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [r for r in rows if str(r.get("status") or "").upper() != "NO_ROWS"]

    r_yearly = real_rows(yearly_rows)
    r_recv = real_rows(receivable_rows)
    r_supply = real_rows(supply_rows)
    r_snip = real_rows(snippets_rows)
    r_events = real_rows(events_rows)
    metrics.update({
        "real_yearly_rows": len(r_yearly),
        "real_receivable_rows": len(r_recv),
        "real_supply_contract_rows": len(r_supply),
        "real_snippet_rows": len(r_snip),
        "real_source_event_rows": len(r_events),
    })

    # Customer / contract signal counts from CSVs and normalized json.
    supply_amount_values: list[float] = []
    for r in r_supply:
        for key in ("contract_amount", "contract_amount_krw", "amount", "supply_amount", "numeric_value"):
            f = _to_float(r.get(key))
            if f is not None:
                supply_amount_values.append(f)
                break
    metrics["supply_contract_numeric_count"] = len(supply_amount_values)
    metrics["supply_contract_numeric_sum"] = sum(supply_amount_values) if supply_amount_values else None

    receivable_values: list[float] = []
    allowance_values: list[float] = []
    dso_values: list[float] = []
    for r in r_recv:
        for key in ("trade_receivables", "receivables", "ar_amount", "매출채권"):
            f = _to_float(r.get(key))
            if f is not None:
                receivable_values.append(f)
                break
        for key in ("bad_debt_allowance", "loss_allowance", "allowance", "대손충당금"):
            f = _to_float(r.get(key))
            if f is not None:
                allowance_values.append(f)
                break
        for key in ("dso", "dso_proxy", "dso_average_ar_days", "dso_ending_ar_days_proxy"):
            f = _to_float(r.get(key))
            if f is not None:
                dso_values.append(f)
                break
    metrics["receivable_numeric_count"] = len(receivable_values)
    metrics["allowance_numeric_count"] = len(allowance_values)
    metrics["dso_numeric_count"] = len(dso_values)
    if receivable_values:
        metrics["latest_receivable_value"] = receivable_values[-1]
    if allowance_values and receivable_values and receivable_values[-1] not in (0, None):
        metrics["allowance_to_receivable_ratio_proxy"] = allowance_values[-1] / receivable_values[-1]
    if dso_values:
        metrics["latest_dso_proxy"] = dso_values[-1]

    keyword_hits: dict[str, int] = {"major_customer": 0, "backlog": 0, "receivable": 0, "contract_asset_liability": 0, "bad_debt": 0}
    all_rows = r_yearly + r_recv + r_supply + r_snip + r_events
    for r in all_rows:
        text = " ".join(str(x or "") for x in r.values()).lower()
        if any(k in text for k in ["major customer", "주요 고객", "주요고객", "10%", "customer"]):
            keyword_hits["major_customer"] += 1
        if any(k in text for k in ["수주", "backlog", "order", "supply contract", "공급계약", "단일판매"]):
            keyword_hits["backlog"] += 1
        if any(k in text for k in ["매출채권", "receivable", "대손", "allowance", "손실충당금"]):
            keyword_hits["receivable"] += 1
        if any(k in text for k in ["계약자산", "계약부채", "contract asset", "contract liability", "ifrs15", "미이행"]):
            keyword_hits["contract_asset_liability"] += 1
        if any(k in text for k in ["대손", "bad debt", "손실충당", "expected credit loss", "연체"]):
            keyword_hits["bad_debt"] += 1
    metrics["keyword_hits"] = keyword_hits

    # Pull some normalized/raw hints when present.
    if isinstance(normalized_obj, dict):
        metrics["normalized_top_keys"] = list(normalized_obj.keys())[:30]
        for key in ["coverage_ratio", "data_coverage", "customer_contract_score", "domain_signal_preview"]:
            if key in normalized_obj:
                metrics[f"normalized_{key}"] = normalized_obj.get(key)
    if isinstance(raw_obj, dict):
        metrics["raw_top_keys"] = list(raw_obj.keys())[:30]
        summary = raw_obj.get("summary") if isinstance(raw_obj.get("summary"), dict) else {}
        for key, value in summary.items():
            if key not in metrics:
                metrics[f"raw_summary_{key}"] = value

    # coverage proxy from actual files.
    real_evidence_groups = sum(1 for v in [r_yearly, r_recv, r_supply, r_snip, r_events] if v)
    metrics["evidence_group_count"] = real_evidence_groups
    metrics["coverage_ratio_proxy"] = round(real_evidence_groups / 5.0, 4)
    return metrics


def _score_label(metrics: dict[str, Any]) -> tuple[str, float, str]:
    status = str(metrics.get("collection_status") or "")
    if "SKIPPED_NETWORK" in status or "skip_network" in str(metrics.get("collection_mode") or "").lower():
        return "insufficient", -0.10, "network_skipped_or_placeholder"
    score = 0.0
    real_groups = int(metrics.get("evidence_group_count") or 0)
    if real_groups <= 0:
        return "insufficient", -0.15, "no_real_customer_contract_evidence_rows"
    score += min(0.25, real_groups * 0.05)
    kh = metrics.get("keyword_hits") if isinstance(metrics.get("keyword_hits"), dict) else {}
    if int(metrics.get("real_supply_contract_rows") or 0) > 0 or kh.get("backlog", 0) > 0:
        score += 0.18
    if kh.get("major_customer", 0) > 0:
        # customer concentration is useful but can be risk if high; keep neutral/slightly positive as evidence availability.
        score += 0.08
    if int(metrics.get("real_receivable_rows") or 0) > 0 or kh.get("receivable", 0) > 0:
        score += 0.10
    ratio = _to_float(metrics.get("allowance_to_receivable_ratio_proxy"))
    if ratio is not None:
        if ratio > 0.05:
            score -= 0.22
        elif ratio > 0.03:
            score -= 0.12
        elif ratio < 0.01:
            score += 0.08
    dso = _to_float(metrics.get("latest_dso_proxy"))
    if dso is not None:
        if dso > 150:
            score -= 0.20
        elif dso > 100:
            score -= 0.10
        elif dso < 80:
            score += 0.06
    if kh.get("bad_debt", 0) > 0 and ratio is None:
        score -= 0.05
    score = max(-1.0, min(1.0, round(score, 4)))
    if score >= 0.35:
        return "positive", score, "customer_contract_and_receivable_evidence_available"
    if score >= 0.05:
        return "neutral", score, "some_customer_contract_evidence_available"
    if score <= -0.25:
        return "caution", score, "receivable_or_bad_debt_risk_requires_review"
    return "neutral", score, "limited_but_usable_customer_contract_evidence"


def _evidence_from_csvs(paths: dict[str, Path | None], limit: int = 40) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    idx = 0
    for source_name, path in paths.items():
        if not path or not path.exists() or path.suffix.lower() != ".csv":
            continue
        for r in _read_csv_rows(path, limit=limit):
            if str(r.get("status") or "").upper() == "NO_ROWS":
                continue
            idx += 1
            text = " | ".join(f"{k}={v}" for k, v in list(r.items())[:18])
            out.append({
                "evidence_id": f"customer_contract.{source_name}.{idx}",
                "source_type": f"{source_name}_csv",
                "source_file": _rel(path),
                "snippet": text[:1200],
            })
            if len(out) >= limit:
                return out
    return out


def _make_md(packet: dict[str, Any]) -> str:
    lines = [
        f"# Customer Contract Agent Packet - {packet.get('company','')}",
        "",
        f"- status: {packet.get('status')}",
        f"- domain_label: {packet.get('domain_label')}",
        f"- domain_signal: {packet.get('domain_signal')}",
        f"- decision_label_scope: {packet.get('decision_label_scope')}",
        "",
        "## Summary",
        str(packet.get("summary") or ""),
        "",
        "## CSV input context",
    ]
    ctx = packet.get("customer_contract_csv_input_context") or {}
    for k, v in (ctx.get("csv_input_files") or {}).items():
        lines.append(f"- {k}: `{v}`")
    lines += ["", "## Key findings"]
    for x in packet.get("key_findings") or []:
        lines.append(f"- {x}")
    lines += ["", "## Required followups"]
    for x in packet.get("required_followups") or []:
        lines.append(f"- {x}")
    return "\n".join(lines) + "\n"


def run_customer_contract_agent(*, company_dir: str, company: str, field: str = DEFAULT_FIELD, **_: Any) -> dict[str, Any]:
    os.environ.setdefault("PARALLEL_LLM_PROVIDER", "gemini")
    field = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    print(f"[{DISPLAY_NAME}] 시작: {company} / {company_dir}")

    manifest_path = _find_intake_manifest(company_dir, company, field)
    all_manifests = _discover_all_manifests(company_dir, company, field)
    manifest_ctxs: list[dict[str, Any]] = []
    for mp in all_manifests:
        try:
            obj = _read_json(mp)
            of = obj.get("output_files") if isinstance(obj, dict) else None
            manifest_ctxs.append({
                "path": _rel(mp),
                "name": mp.name,
                "status": obj.get("status") if isinstance(obj, dict) else "NON_OBJECT_MANIFEST",
                "output_file_keys": list(of.keys()) if isinstance(of, dict) else [],
            })
        except Exception as exc:
            manifest_ctxs.append({"path": _rel(mp), "name": mp.name, "error": str(exc)[:240]})

    if manifest_path is None:
        manifest: dict[str, Any] = {
            "status": "MISSING_CUSTOMER_CONTRACT_INTAKE_MANIFEST",
            "company_dir": company_dir,
            "company": company,
            "field": field,
            "output_files": {},
        }
        resolved: dict[str, str] = {}
        previews: dict[str, Any] = {}
    else:
        ctx = _load_manifest_context(manifest_path)
        manifest = ctx["manifest"]
        resolved = ctx["output_files_resolved"]
        previews = ctx["output_file_previews"]

    metrics = _derive_metrics(manifest, resolved)
    label, signal, scoring_reason = _score_label(metrics)
    normalized_path = _first_path(resolved, "normalized_json", "customer_contract_normalized")
    raw_path = _first_path(resolved, "raw_json", "customer_contract_raw")
    source_map_path = _first_path(resolved, "source_map_json", "customer_contract_source_map")
    yearly_path = _first_path(resolved, "yearly_metrics_csv", "customer_contract_yearly_metrics")
    receivable_path = _first_path(resolved, "receivable_metrics_csv", "customer_contract_receivable_metrics")
    supply_path = _first_path(resolved, "supply_contracts_csv", "customer_contract_supply_contracts")
    snippets_path = _first_path(resolved, "snippets_csv", "customer_contract_snippets")
    events_path = _first_path(resolved, "source_events_csv", "customer_contract_source_events")

    evidence_paths = {
        "yearly_metrics": yearly_path,
        "receivable_metrics": receivable_path,
        "supply_contracts": supply_path,
        "snippets": snippets_path,
        "source_events": events_path,
    }
    evidences = _evidence_from_csvs(evidence_paths)
    if manifest_path is None:
        status = "CUSTOMER_CONTRACT_INTAKE_MANIFEST_MISSING"
    elif label == "insufficient":
        status = "READY_WITH_CUSTOMER_CONTRACT_INTAKE_LIMITED"
    else:
        status = "READY_WITH_CUSTOMER_CONTRACT_INTAKE"

    condition_candidates: list[str] = []
    if label == "insufficient":
        condition_candidates.append("주요 고객·수주잔고·매출채권·대손충당금 관련 원천 DART/공시 수집 보강")
    if int(metrics.get("real_supply_contract_rows") or 0) > 0:
        condition_candidates.append("공급계약/수주 공시의 계약기간·상대방·계약금액·해지조건 확인")
    else:
        condition_candidates.append("공급계약 공시 부재 시 반복발주/주요 고객처 문맥의 지속성 확인")
    if int(metrics.get("real_receivable_rows") or 0) > 0:
        condition_candidates.append("매출채권 회수기간·연령분석·대손충당금 추이 확인")

    packet: dict[str, Any] = {
        "agent": AGENT_NAME,
        "agent_name": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "company_dir": company_dir,
        "company": company,
        "company_name": company,
        "field": field,
        "stock_code": manifest.get("stock_code", "") if isinstance(manifest, dict) else "",
        "corp_code": manifest.get("corp_code", "") if isinstance(manifest, dict) else "",
        "created_at": _now(),
        "status": status,
        "domain_label": label,
        "domain_signal": signal,
        "decision_label_scope": DECISION_SCOPE,
        "summary": (
            f"{company} Customer Contract Agent는 customer_contract_intake_manifest.json과 output_files의 "
            f"yearly/receivable/supply/snippet/source CSV 및 raw/normalized/source_map JSON을 읽어 고객계약·수주잔고·매출채권 회수가능성 신호를 평가했습니다. "
            f"domain_label={label}, domain_signal={signal:.4f}, reason={scoring_reason}. "
            "이는 최종 승인/조건부 승인/유보/부결이 아니라 Auditor/Chair에 전달되는 Customer Contract 도메인 신호입니다."
        ),
        "agent_input_manifest_context": {
            "bridge_version": BRIDGE_VERSION,
            "input_manifest_count": len(manifest_ctxs),
            "customer_contract_intake_manifest": _rel(manifest_path) if manifest_path else "",
            "manifests": manifest_ctxs,
        },
        "customer_contract_csv_input_context": {
            "csv_enrichment_version": "customer_contract_agent_csv_input_bridge_v1.0",
            "csv_input_files": {
                "yearly_metrics_csv": _rel(yearly_path) if yearly_path else "",
                "receivable_metrics_csv": _rel(receivable_path) if receivable_path else "",
                "supply_contracts_csv": _rel(supply_path) if supply_path else "",
                "snippets_csv": _rel(snippets_path) if snippets_path else "",
                "source_events_csv": _rel(events_path) if events_path else "",
                "normalized_json": _rel(normalized_path) if normalized_path else "",
                "raw_json": _rel(raw_path) if raw_path else "",
                "source_map_json": _rel(source_map_path) if source_map_path else "",
            },
            "mapped_values": {
                "real_yearly_rows": metrics.get("real_yearly_rows"),
                "real_receivable_rows": metrics.get("real_receivable_rows"),
                "real_supply_contract_rows": metrics.get("real_supply_contract_rows"),
                "real_snippet_rows": metrics.get("real_snippet_rows"),
                "real_source_event_rows": metrics.get("real_source_event_rows"),
                "latest_dso_proxy": metrics.get("latest_dso_proxy"),
                "allowance_to_receivable_ratio_proxy": metrics.get("allowance_to_receivable_ratio_proxy"),
                "coverage_ratio_proxy": metrics.get("coverage_ratio_proxy"),
            },
        },
        "metric_snapshots": [
            {
                "name": "customer_contract_evidence_group_count",
                "value": metrics.get("evidence_group_count"),
                "unit": "groups",
                "source_refs": ["customer_contract_intake_manifest", "output_files CSV"],
                "missing": False,
                "interpretation": "yearly/receivable/supply/snippet/source_event CSV 중 실제 evidence가 있는 그룹 수",
            },
            {
                "name": "supply_contract_rows",
                "value": metrics.get("real_supply_contract_rows"),
                "unit": "rows",
                "source_refs": ["supply_contracts_csv"],
                "missing": False,
                "interpretation": "단일판매·공급계약/수주 공시 후보 행 수",
            },
            {
                "name": "receivable_rows",
                "value": metrics.get("real_receivable_rows"),
                "unit": "rows",
                "source_refs": ["receivable_metrics_csv"],
                "missing": False,
                "interpretation": "매출채권·대손충당금·DSO proxy 근거 행 수",
            },
        ],
        "domain_components": {
            "major_customer_disclosure": {"status": "detected" if (metrics.get("keyword_hits") or {}).get("major_customer", 0) else "not_confirmed", "signal": 0.08 if (metrics.get("keyword_hits") or {}).get("major_customer", 0) else 0.0},
            "supply_contract_signal": {"count": metrics.get("real_supply_contract_rows"), "signal": 0.18 if int(metrics.get("real_supply_contract_rows") or 0) > 0 else 0.0},
            "receivable_collection_quality": {"rows": metrics.get("real_receivable_rows"), "latest_dso_proxy": metrics.get("latest_dso_proxy"), "allowance_ratio_proxy": metrics.get("allowance_to_receivable_ratio_proxy")},
            "evidence_coverage": {"coverage_ratio_proxy": metrics.get("coverage_ratio_proxy"), "evidence_group_count": metrics.get("evidence_group_count")},
        },
        "metrics": {
            **metrics,
            "parallel_llm_provider": os.getenv("PARALLEL_LLM_PROVIDER", "gemini"),
            "missing_critical_count": 1 if label == "insufficient" else 0,
            "conflict_count": 0,
            "scoring_reason": scoring_reason,
        },
        "key_findings": [
            f"customer_contract_intake_manifest: {'FOUND' if manifest_path else 'MISSING'}",
            f"real_supply_contract_rows={metrics.get('real_supply_contract_rows')}",
            f"real_receivable_rows={metrics.get('real_receivable_rows')}",
            f"coverage_ratio_proxy={metrics.get('coverage_ratio_proxy')}",
        ],
        "key_risks": [
            "주요 고객/계약/수주 및 매출채권 evidence는 공시 원문과 기간·상대방·금액 단위 확인 전까지 확정 회수재원으로 사용하지 않는다."
        ],
        "condition_candidates": condition_candidates,
        "required_followups": [
            "주요 고객 10% 이상 공시 여부 및 상위 고객 매출 비중 확인",
            "공급계약/수주잔고의 계약금액·계약기간·상대방·해지조건 확인",
            "매출채권 연령분석·DSO·대손충당금/손실충당금 추이 확인",
            "IFRS15 계약자산·계약부채·미이행 수행의무 주석 확인",
        ],
        "dma_inputs": {
            "data_coverage": metrics.get("coverage_ratio_proxy") or 0.0,
            "source_authority_score": 0.95 if manifest_path else 0.0,
            "recency_score": 0.75 if manifest_path else 0.0,
            "conflict_count": 0,
            "missing_critical_count": 1 if label == "insufficient" else 0,
            "evidence_quality_score": 65 if label in {"positive", "neutral"} else 25,
        },
        "prompt_contract": {
            "system_prompt_name": "CUSTOMER_CONTRACT_SYSTEM_PROMPT_KO",
            "summary_schema_name": "CUSTOMER_CONTRACT_SUMMARY_JSON_SCHEMA",
            "methodology_references": CUSTOMER_CONTRACT_METHODOLOGY_REFERENCES,
            "no_final_approval_decision": True,
        },
        "claims": [
            {
                "claim_id": "customer_contract.intake_output_files_read",
                "text": "Customer Contract Agent는 intake manifest와 output_files의 CSV/JSON을 함께 읽어 도메인 신호를 생성했습니다.",
                "evidence_ids": [e.get("evidence_id") for e in evidences[:12]],
            }
        ],
        "evidences": evidences,
        "source_map": {
            "customer_contract_intake_manifest": _rel(manifest_path) if manifest_path else "",
            "normalized_json": _rel(normalized_path) if normalized_path else "",
            "raw_json": _rel(raw_path) if raw_path else "",
            "source_map_json": _rel(source_map_path) if source_map_path else "",
            "yearly_metrics_csv": _rel(yearly_path) if yearly_path else "",
            "receivable_metrics_csv": _rel(receivable_path) if receivable_path else "",
            "supply_contracts_csv": _rel(supply_path) if supply_path else "",
            "snippets_csv": _rel(snippets_path) if snippets_path else "",
            "source_events_csv": _rel(events_path) if events_path else "",
        },
        "output_file_previews": previews,
        "output_files": {},
    }

    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    packet_path = out_dir / "customer_contract_agent_packet.json"
    alias_path = out_dir / f"{company_dir}_customer_contract_agent_packet.json"
    summary_path = out_dir / "customer_contract_agent_summary.json"
    manifest_out_path = out_dir / "customer_contract_agent_manifest.json"
    md_path = out_dir / "customer_contract_agent_packet.md"
    packet["output_files"] = {
        "agent_packet_json": _rel(packet_path),
        "alias_packet_json": _rel(alias_path),
        "summary_json": _rel(summary_path),
        "manifest_json": _rel(manifest_out_path),
        "packet_md": _rel(md_path),
    }
    summary = {
        "agent": AGENT_NAME,
        "company_dir": company_dir,
        "company": company,
        "status": status,
        "domain_label": label,
        "domain_signal": signal,
        "metrics": packet["metrics"],
        "decision_label_scope": DECISION_SCOPE,
        "created_at": packet["created_at"],
    }
    manifest_out = {
        "agent": AGENT_NAME,
        "status": status,
        "created_at": packet["created_at"],
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "input_manifest_count": len(manifest_ctxs),
        "customer_contract_intake_manifest_exists": bool(manifest_path),
        "decision_label_scope": DECISION_SCOPE,
        "output_files": packet["output_files"],
        "input_files": packet["source_map"],
    }
    _write_json(packet_path, packet)
    _write_json(alias_path, packet)
    _write_json(summary_path, summary)
    _write_json(manifest_out_path, manifest_out)
    _write_md(md_path, _make_md(packet))
    print(f"[{DISPLAY_NAME}] customer_contract_csv_inputs: yearly={_rel(yearly_path) if yearly_path else ''}, receivable={_rel(receivable_path) if receivable_path else ''}, supply={_rel(supply_path) if supply_path else ''}, snippets={_rel(snippets_path) if snippets_path else ''}, events={_rel(events_path) if events_path else ''}")
    print(f"[{DISPLAY_NAME}] manifest 저장: {_rel(manifest_out_path)}")
    print(f"[{DISPLAY_NAME}] status: {status}")
    return packet


def run(*, company_dir: str, company: str, field: str = DEFAULT_FIELD, **kwargs: Any) -> dict[str, Any]:
    return run_customer_contract_agent(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Customer Contract Agent from latest customer_contract_intake outputs.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default=DEFAULT_FIELD)
    args = parser.parse_args(argv)
    run_customer_contract_agent(company_dir=args.company_dir, company=args.company, field=args.field)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
