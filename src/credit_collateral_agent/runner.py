# -*- coding: utf-8 -*-
from __future__ import annotations

"""Credit & Collateral Agent runner for latest DMA-JB layout.

This version intentionally restores the legacy src/credit_collateral_agent module
without restoring stale company outputs. It reads the latest
credit_collateral_intake_manifest.json and the files referenced by
manifest["output_files"] so downstream prompts/agents can use both manifest
metadata and concrete CSV/JSON evidence.
"""

import argparse
import csv
import json
import math
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Sequence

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

AGENT_NAME = "credit_collateral"
DISPLAY_NAME = "Credit & Collateral Agent"
DEFAULT_FIELD = "반도체"
DECISION_SCOPE = "credit_collateral_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair"
BRIDGE_VERSION = "credit_collateral_agent_manifest_output_files_bridge_v1.0"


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


def _read_csv_rows(path: Path, limit: int | None = None) -> list[dict[str, Any]]:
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
    p = Path(str(value).replace("\\", "/"))
    if p.is_absolute():
        return p
    candidates: list[Path] = []
    candidates.append(_root() / p)
    if base_dir is not None:
        candidates.append(base_dir / p)
        candidates.append(base_dir.parent / p)
    for c in candidates:
        if c.exists():
            return c
    return candidates[0] if candidates else p


def _company_dir_candidates(company_dir: str, company: str, field: str) -> list[Path]:
    field = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    out: list[Path] = []
    try:
        p = company_agent_dir(company_dir, AGENT_NAME, create=False)
        out.append(p)
    except Exception:
        pass
    root = _root() / "data" / field
    for name in [company, company_dir]:
        if name:
            out.append(root / name / AGENT_NAME)
    # Some layouts use Korean company folder even when company_dir is a slug.
    try:
        if root.exists():
            for child in root.iterdir():
                if child.is_dir() and (child.name == company or child.name == company_dir):
                    out.append(child / AGENT_NAME)
    except Exception:
        pass
    uniq: list[Path] = []
    seen: set[str] = set()
    for p in out:
        k = str(p)
        if k not in seen:
            uniq.append(p)
            seen.add(k)
    return uniq


def _find_credit_manifest(company_dir: str, company: str, field: str) -> Path | None:
    candidates: list[Path] = []
    for base in _company_dir_candidates(company_dir, company, field):
        candidates.append(base / "intake" / "credit_collateral_intake_manifest.json")
        candidates.extend(base.glob("intake/*manifest.json"))
    # Last-resort exact path scan, but constrained to credit_collateral/intake only.
    for root in [(_root() / "data" / normalize_field_name(field, DEFAULT_FIELD))]:
        if root.exists():
            candidates.extend(root.glob("*/credit_collateral/intake/credit_collateral_intake_manifest.json"))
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
    """Collect all manifest files under this company folder for generic Agent context."""
    roots: list[Path] = []
    field_root = _root() / "data" / normalize_field_name(field, DEFAULT_FIELD)
    for x in [field_root / company, field_root / company_dir]:
        if x.exists():
            roots.append(x)
    try:
        # If company_agent_dir resolved to Korean path, include its parent.
        p = company_agent_dir(company_dir, AGENT_NAME, create=False)
        if p.parent.exists():
            roots.append(p.parent)
    except Exception:
        pass
    out: list[Path] = []
    seen: set[str] = set()
    for r in roots:
        for p in r.rglob("*manifest.json"):
            if p.is_file() and str(p) not in seen:
                out.append(p)
                seen.add(str(p))
    return sorted(out, key=lambda p: str(p))


def _json_preview(obj: Any, max_items: int = 3) -> dict[str, Any]:
    if isinstance(obj, dict):
        return {
            "json_type": "object",
            "top_level_keys": list(obj.keys())[:40],
            "key_count": len(obj),
        }
    if isinstance(obj, list):
        sample = obj[:max_items]
        keys: list[str] = []
        if sample and isinstance(sample[0], dict):
            keys = list(sample[0].keys())[:40]
        return {
            "json_type": "array",
            "row_count": len(obj),
            "sample_item_keys": keys,
            "sample_items": sample,
        }
    return {"json_type": type(obj).__name__, "preview": str(obj)[:500]}


def _csv_profile(path: Path, max_preview_rows: int = 5) -> dict[str, Any]:
    rows = _read_csv_rows(path)
    columns = list(rows[0].keys()) if rows else []
    return {
        "path": _rel(path),
        "exists": path.exists(),
        "row_count": len(rows),
        "columns": columns,
        "preview_rows": rows[:max_preview_rows],
    }


def _load_manifest_context(manifest_path: Path) -> dict[str, Any]:
    manifest = _read_json(manifest_path)
    if not isinstance(manifest, dict):
        manifest = {"_non_object_manifest": manifest}
    output_files = manifest.get("output_files")
    if not isinstance(output_files, dict):
        # Backward-compatible fallback: infer files in the intake folder.
        intake_dir = manifest_path.parent
        output_files = {
            "manifest_json": _rel(manifest_path),
        }
        for p in sorted(intake_dir.glob("*")):
            if p.suffix.lower() in {".json", ".csv", ".md", ".xlsx"} and p.name != manifest_path.name:
                output_files[p.stem] = _rel(p)
    resolved: dict[str, str] = {}
    previews: dict[str, Any] = {}
    for key, value in output_files.items():
        p = _resolve_path(value, manifest_path.parent)
        if not p:
            continue
        resolved[key] = _rel(p)
        if p.exists():
            try:
                if p.suffix.lower() == ".json":
                    previews[key] = {"path": _rel(p), **_json_preview(_read_json(p))}
                elif p.suffix.lower() == ".csv":
                    previews[key] = _csv_profile(p)
                elif p.suffix.lower() == ".md":
                    text = _read_text(p)
                    previews[key] = {"path": _rel(p), "char_count": len(text), "snippet": text[:1000]}
                else:
                    previews[key] = {"path": _rel(p), "exists": True, "kind": p.suffix.lower().lstrip('.')}
            except Exception as exc:
                previews[key] = {"path": _rel(p), "error": str(exc)}
        else:
            previews[key] = {"path": _rel(p), "exists": False}
    return {"manifest": manifest, "output_files_resolved": resolved, "output_file_previews": previews}


def _to_float(value: Any) -> float | None:
    if value in (None, "", "NaN", "nan", "NO_OFFICIAL_VALUE"):
        return None
    try:
        f = float(str(value).replace(",", ""))
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except Exception:
        return None


def _yn(value: Any) -> bool:
    return str(value or "").strip().upper() in {"Y", "YES", "TRUE", "1", "FOUND"}


def _derive_metrics(manifest: dict[str, Any], resolved: dict[str, str]) -> dict[str, Any]:
    counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
    normalized = manifest.get("normalized") if isinstance(manifest.get("normalized"), dict) else {}
    metrics: dict[str, Any] = {
        "source_event_rows": counts.get("source_event_rows"),
        "note_found_rows": counts.get("note_found_rows"),
        "amount_candidate_rows": counts.get("amount_candidate_rows"),
        "coverage_ratio": normalized.get("coverage_ratio", counts.get("coverage_ratio")),
        "warning_count": counts.get("warning_count"),
        "collection_status": manifest.get("status"),
        "collection_mode": manifest.get("collection_mode"),
    }
    events_path = _resolve_path(resolved.get("source_events_csv")) or _resolve_path(resolved.get("events_csv"))
    amount_path = _resolve_path(resolved.get("amount_candidates_csv")) or _resolve_path(resolved.get("amounts_csv"))
    raw_path = _resolve_path(resolved.get("raw_json"))
    events = _read_csv_rows(events_path) if events_path and events_path.exists() else []
    amounts = _read_csv_rows(amount_path) if amount_path and amount_path.exists() else []
    raw_obj: Any = None
    if raw_path and raw_path.exists():
        try:
            raw_obj = _read_json(raw_path)
        except Exception:
            raw_obj = None
    if metrics.get("source_event_rows") is None:
        metrics["source_event_rows"] = len(events)
    if metrics.get("amount_candidate_rows") is None:
        metrics["amount_candidate_rows"] = len(amounts)
    note_found_rows = sum(1 for r in events if _yn(r.get("note_found")))
    zero_exposure_rows = sum(1 for r in events if _yn(r.get("zero_exposure_sentence_found")))
    metrics["note_found_rows_from_csv"] = note_found_rows
    metrics["zero_exposure_sentence_rows_from_csv"] = zero_exposure_rows
    by_note: dict[str, dict[str, int]] = {}
    for r in events:
        nt = str(r.get("note_type") or "unknown")
        by_note.setdefault(nt, {"attempted": 0, "found": 0})
        by_note[nt]["attempted"] += 1
        if _yn(r.get("note_found")):
            by_note[nt]["found"] += 1
    metrics["by_note_type_from_csv"] = by_note
    amount_numeric_values: list[float] = []
    for r in amounts:
        f = _to_float(r.get("numeric_value_raw_unit"))
        if f is not None:
            amount_numeric_values.append(f)
    metrics["amount_candidate_numeric_count"] = len(amount_numeric_values)
    metrics["amount_candidate_numeric_sum_raw_unit"] = sum(amount_numeric_values) if amount_numeric_values else None
    if isinstance(raw_obj, dict):
        summary = raw_obj.get("summary") if isinstance(raw_obj.get("summary"), dict) else {}
        for k in ["event_rows", "note_found_rows", "coverage_ratio", "amount_candidate_rows", "warning_count"]:
            if k in summary:
                metrics[f"raw_summary_{k}"] = summary.get(k)
    return metrics


def _score_label(metrics: dict[str, Any]) -> tuple[str, float, str]:
    status = str(metrics.get("collection_status") or "")
    source_rows = int(metrics.get("source_event_rows") or 0)
    found = int(metrics.get("note_found_rows") or metrics.get("note_found_rows_from_csv") or 0)
    amount_rows = int(metrics.get("amount_candidate_rows") or 0)
    zero_rows = int(metrics.get("zero_exposure_sentence_rows_from_csv") or 0)
    coverage = _to_float(metrics.get("coverage_ratio"))
    if "SKIPPED_NETWORK" in status or str(metrics.get("collection_mode")) == "skip_network_placeholder":
        return "insufficient", -0.10, "network_skipped_or_placeholder"
    if source_rows == 0:
        return "insufficient", -0.10, "no_source_events"
    if amount_rows > 0:
        return "caution", -0.35, "amount_candidates_require_exposure_validation"
    if found > 0:
        return "caution", -0.25, "credit_collateral_or_contingent_note_found"
    if zero_rows > 0 and (coverage or 0) > 0:
        return "neutral", 0.05, "zero_exposure_sentence_found_without_amount_candidates"
    if coverage is not None and coverage > 0:
        return "neutral", 0.0, "partial_coverage_without_amount_candidate"
    return "insufficient", -0.10, "no_confirmed_note_evidence"


def _evidence_from_events(events_csv: Path | None, limit: int = 30) -> list[dict[str, Any]]:
    if not events_csv or not events_csv.exists():
        return []
    out: list[dict[str, Any]] = []
    for i, r in enumerate(_read_csv_rows(events_csv), 1):
        # Keep found rows first, but also keep a limited audit trail when all are placeholder/missing.
        if not _yn(r.get("note_found")) and len(out) >= 8:
            continue
        out.append({
            "evidence_id": f"credit_collateral.event.{i}",
            "source_type": "credit_collateral_intake_source_events_csv",
            "period": r.get("year"),
            "report_type": r.get("report_type"),
            "note_type": r.get("note_type"),
            "matched_keyword": r.get("matched_keyword"),
            "note_found": r.get("note_found"),
            "zero_exposure_sentence_found": r.get("zero_exposure_sentence_found"),
            "source": r.get("source"),
            "snippet": str(r.get("excerpt") or "")[:800],
        })
        if len(out) >= limit:
            break
    return out


def run_credit_collateral_agent(*, company_dir: str, company: str, field: str = DEFAULT_FIELD, **_: Any) -> dict[str, Any]:
    os.environ.setdefault("PARALLEL_LLM_PROVIDER", "gemini")
    field = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    print(f"[{DISPLAY_NAME}] 시작: {company} / {company_dir}")
    manifest_path = _find_credit_manifest(company_dir, company, field)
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
            manifest_ctxs.append({"path": _rel(mp), "name": mp.name, "error": str(exc)})
    if manifest_path is None:
        manifest: dict[str, Any] = {
            "status": "MISSING_CREDIT_COLLATERAL_INTAKE_MANIFEST",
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
    domain_label, domain_signal, scoring_reason = _score_label(metrics)
    events_path = _resolve_path(resolved.get("source_events_csv")) or _resolve_path(resolved.get("events_csv"))
    amount_path = _resolve_path(resolved.get("amount_candidates_csv")) or _resolve_path(resolved.get("amounts_csv"))
    source_map_path = _resolve_path(resolved.get("source_map_json"))
    raw_path = _resolve_path(resolved.get("raw_json"))
    evidences = _evidence_from_events(events_path)
    condition_candidates: list[str] = []
    if domain_label == "insufficient":
        condition_candidates.append("담보제공자산·지급보증·우발채무·특수관계자 주석 원문 재확인")
    if int(metrics.get("amount_candidate_rows") or 0) > 0:
        condition_candidates.append("금액 후보의 통화·단위·상대방·만기·실행여부를 수동 검증")
    if int(metrics.get("note_found_rows") or metrics.get("note_found_rows_from_csv") or 0) > 0:
        condition_candidates.append("담보/약정/특수관계자 evidence의 최신 사업보고서 유지 여부 확인")
    if not condition_candidates:
        condition_candidates.append("최근 정기보고서의 담보·우발·약정사항 주석 업데이트 여부 확인")
    status = "READY_WITH_CREDIT_COLLATERAL_INTAKE" if manifest_path and domain_label != "insufficient" else "READY_WITH_CREDIT_COLLATERAL_INTAKE_LIMITED"
    if manifest_path is None:
        status = "CREDIT_COLLATERAL_INTAKE_MANIFEST_MISSING"
    packet: dict[str, Any] = {
        "agent": AGENT_NAME,
        "agent_name": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "company_dir": company_dir,
        "company": company,
        "company_name": company,
        "field": field,
        "stock_code": manifest.get("stock_code", "") if isinstance(manifest, dict) else "",
        "status": status,
        "created_at": _now(),
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "summary": (
            f"{company} Credit & Collateral Agent는 credit_collateral_intake_manifest.json과 output_files의 "
            f"source_events/amount_candidates/raw/source_map을 읽어 담보·보증·우발채무·특수관계자 evidence를 평가했습니다. "
            f"domain_label={domain_label}, domain_signal={domain_signal:.4f}, reason={scoring_reason}. "
            "이는 최종 승인/조건부 승인/유보/부결이 아니라 Auditor/Chair에 전달되는 신용보강·담보 도메인 신호입니다."
        ),
        "decision_label_scope": DECISION_SCOPE,
        "agent_input_manifest_context": {
            "bridge_version": BRIDGE_VERSION,
            "input_manifest_count": len(manifest_ctxs),
            "credit_collateral_intake_manifest": _rel(manifest_path) if manifest_path else "",
            "manifests": manifest_ctxs,
        },
        "credit_collateral_csv_input_context": {
            "csv_enrichment_version": "credit_collateral_agent_csv_input_bridge_v1.0",
            "csv_input_files": {
                "source_events_csv": _rel(events_path) if events_path else "",
                "amount_candidates_csv": _rel(amount_path) if amount_path else "",
                "raw_json": _rel(raw_path) if raw_path else "",
                "source_map_json": _rel(source_map_path) if source_map_path else "",
            },
            "mapped_values": {
                "source_event_rows": metrics.get("source_event_rows"),
                "note_found_rows": metrics.get("note_found_rows"),
                "note_found_rows_from_csv": metrics.get("note_found_rows_from_csv"),
                "amount_candidate_rows": metrics.get("amount_candidate_rows"),
                "coverage_ratio": metrics.get("coverage_ratio"),
                "zero_exposure_sentence_rows_from_csv": metrics.get("zero_exposure_sentence_rows_from_csv"),
            },
        },
        "metric_snapshots": [
            {
                "name": "credit_collateral_coverage_ratio",
                "value": metrics.get("coverage_ratio"),
                "unit": "ratio",
                "source_refs": ["credit_collateral_intake_manifest", "source_events_csv"],
                "missing": metrics.get("coverage_ratio") in (None, ""),
                "interpretation": "담보/우발/특수관계자 주석 evidence 수집 coverage proxy",
            },
            {
                "name": "amount_candidate_rows",
                "value": metrics.get("amount_candidate_rows"),
                "unit": "rows",
                "source_refs": ["amount_candidates_csv"],
                "missing": False,
                "interpretation": "금액 후보는 원천 단위·통화·상대방 확인 전 확정 익스포저로 사용하지 않음",
            },
            {
                "name": "note_found_rows",
                "value": metrics.get("note_found_rows") or metrics.get("note_found_rows_from_csv"),
                "unit": "rows",
                "source_refs": ["source_events_csv"],
                "missing": False,
                "interpretation": "DART 정기보고서 내 관련 주석 문맥 확인 건수",
            },
        ],
        "metrics": {
            **metrics,
            "parallel_llm_provider": os.getenv("PARALLEL_LLM_PROVIDER", "gemini"),
            "missing_critical_count": 1 if domain_label == "insufficient" else 0,
            "conflict_count": 0,
            "scoring_reason": scoring_reason,
        },
        "key_findings": [
            f"credit_collateral_intake_manifest: {'FOUND' if manifest_path else 'MISSING'}",
            f"source_event_rows={metrics.get('source_event_rows')}",
            f"amount_candidate_rows={metrics.get('amount_candidate_rows')}",
        ],
        "key_risks": [
            "담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다.",
        ] if domain_label != "positive" else [],
        "condition_candidates": condition_candidates,
        "required_followups": [
            "담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조",
            "amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인",
        ],
        "dma_inputs": {
            "data_coverage": metrics.get("coverage_ratio") or 0.0,
            "source_authority_score": 0.95 if manifest_path else 0.0,
            "recency_score": 0.75 if manifest_path else 0.0,
            "conflict_count": 0,
            "missing_critical_count": 1 if domain_label == "insufficient" else 0,
            "evidence_quality_score": 60 if domain_label in {"neutral", "caution"} else 20,
        },
        "claims": [
            {
                "claim_id": "credit_collateral.intake_output_files_read",
                "text": "Credit & Collateral Agent는 intake manifest와 output_files의 CSV/JSON을 함께 읽어 도메인 신호를 생성했습니다.",
                "evidence_ids": [e.get("evidence_id") for e in evidences[:10]],
            }
        ],
        "evidences": evidences,
        "source_map": {
            "credit_collateral_intake_manifest": _rel(manifest_path) if manifest_path else "",
            "raw_json": _rel(raw_path) if raw_path else "",
            "source_events_csv": _rel(events_path) if events_path else "",
            "amount_candidates_csv": _rel(amount_path) if amount_path else "",
            "source_map_json": _rel(source_map_path) if source_map_path else "",
        },
        "output_file_previews": previews,
        "output_files": {},
    }
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    packet_path = out_dir / "credit_collateral_agent_packet.json"
    alias_path = out_dir / f"{company_dir}_credit_collateral_agent_packet.json"
    summary_path = out_dir / "credit_collateral_agent_summary.json"
    manifest_out_path = out_dir / "credit_collateral_agent_manifest.json"
    md_path = out_dir / "credit_collateral_agent_packet.md"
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
        "domain_label": domain_label,
        "domain_signal": domain_signal,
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
        "credit_collateral_intake_manifest_exists": bool(manifest_path),
        "decision_label_scope": DECISION_SCOPE,
        "output_files": packet["output_files"],
        "input_files": packet["source_map"],
    }
    _write_json(packet_path, packet)
    _write_json(alias_path, packet)
    _write_json(summary_path, summary)
    _write_json(manifest_out_path, manifest_out)
    md = [
        f"# Credit & Collateral Agent Packet - {company}",
        "",
        f"- status: {status}",
        f"- domain_label: {domain_label}",
        f"- domain_signal: {domain_signal}",
        f"- credit_collateral_intake_manifest: {_rel(manifest_path) if manifest_path else 'MISSING'}",
        f"- source_event_rows: {metrics.get('source_event_rows')}",
        f"- amount_candidate_rows: {metrics.get('amount_candidate_rows')}",
        "",
        "## Responsibility Boundary",
        "- 이 Agent는 최종 승인/조건부 승인/유보/부결을 판단하지 않는다.",
        "- 최종 판단은 Auditor와 Chair가 수행한다.",
    ]
    md_path.write_text("\n".join(md), encoding="utf-8")
    print(f"[{DISPLAY_NAME}] input manifests: {len(manifest_ctxs)}")
    print(f"[{DISPLAY_NAME}] risk/credit csv inputs: source_events_csv={_rel(events_path) if events_path else ''}, amount_candidates_csv={_rel(amount_path) if amount_path else ''}")
    print(f"[{DISPLAY_NAME}] manifest 저장: {_rel(manifest_out_path)}")
    print(f"[{DISPLAY_NAME}] status: {status}")
    return packet


def run(*, company_dir: str, company: str, field: str = DEFAULT_FIELD, **kwargs: Any) -> dict[str, Any]:
    return run_credit_collateral_agent(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Credit & Collateral Agent using latest intake manifest/output_files.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default=DEFAULT_FIELD)
    args = parser.parse_args(argv)
    run_credit_collateral_agent(company_dir=args.company_dir, company=args.company, field=args.field)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
