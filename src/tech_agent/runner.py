
from __future__ import annotations

"""Tech Agent latest-manifest bridge.

This runner intentionally does not copy or depend on legacy Tech Agent output
JSON files. It reads the latest Tech Intake manifest and its output files
(CSV/JSON/MD), then writes fresh Tech Agent packets for Auditor/Chair.
"""

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"

try:
    from common.data_paths import (
        canonical_output_field_root,
        normalize_field_name,
        company_slug as _company_slug,
        KNOWN_COMPANY_DIR_TO_NAME,
        KNOWN_COMPANY_NAME_TO_DIR,
    )
except Exception:  # pragma: no cover
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")
    def canonical_output_field_root(field: str = "반도체", create: bool = True) -> Path:
        p = DATA_DIR / normalize_field_name(field, "반도체")
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p
    KNOWN_COMPANY_DIR_TO_NAME = {}
    KNOWN_COMPANY_NAME_TO_DIR = {}
    def _company_slug(value: Any, default: str | None = None) -> str:
        s = str(value or default or "company")
        s = re.sub(r"[^0-9A-Za-z가-힣_\-]+", "_", s).strip("_")
        return s or "company"


def _now() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def _norm_path_text(value: Any) -> str:
    return str(value or "").strip().strip('"').strip("'").replace("\\", "/")


def _rel_project_path(path: Any) -> str:
    if path is None:
        return ""
    s = _norm_path_text(path)
    if not s:
        return ""
    try:
        p = Path(s)
        if p.is_absolute():
            return str(p.resolve().relative_to(ROOT_DIR.resolve())).replace("\\", "/")
    except Exception:
        pass
    m = re.search(r"(data/.*)$", s)
    if m:
        return m.group(1)
    m = re.search(r"(src/.*)$", s)
    if m:
        return m.group(1)
    return s


def _resolve_path(value: Any, *, base_dir: Path | None = None) -> Path | None:
    s = _norm_path_text(value)
    if not s:
        return None
    p = Path(s)
    if p.is_absolute():
        return p
    candidates = []
    if base_dir is not None:
        candidates.append(base_dir / p)
    candidates.append(ROOT_DIR / p)
    candidates.append(p)
    for c in candidates:
        try:
            if c.exists():
                return c.resolve()
        except Exception:
            pass
    # Return the most likely repo-relative path even if it does not exist.
    return (ROOT_DIR / p).resolve()


def _read_text(path: Path, limit_chars: int = 3000) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            text = path.read_text(encoding=enc, errors="replace")
            return text[:limit_chars]
        except Exception:
            continue
    return ""


def _read_json(path: Path) -> Any:
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            return json.loads(path.read_text(encoding=enc))
        except UnicodeDecodeError:
            continue
        except Exception:
            break
    return None


def _json_preview(path: Path) -> dict[str, Any]:
    obj = _read_json(path)
    if isinstance(obj, dict):
        return {
            "type": "dict",
            "top_level_keys": list(obj.keys())[:80],
            "item_count": len(obj),
            "selected_values": {k: obj.get(k) for k in list(obj.keys())[:12] if not isinstance(obj.get(k), (dict, list))},
        }
    if isinstance(obj, list):
        sample = obj[:3]
        sample_keys: list[str] = []
        if sample and isinstance(sample[0], dict):
            sample_keys = list(sample[0].keys())[:40]
        return {"type": "list", "row_count": len(obj), "sample_item_keys": sample_keys, "sample_items": sample}
    return {"type": type(obj).__name__, "text_preview": _read_text(path, 1000)}


def _read_csv_rows(path: Path, max_rows: int | None = None) -> tuple[list[dict[str, Any]], list[str]]:
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            with path.open("r", encoding=enc, newline="", errors="replace") as f:
                reader = csv.DictReader(f)
                rows: list[dict[str, Any]] = []
                for row in reader:
                    rows.append(dict(row))
                    if max_rows is not None and len(rows) >= max_rows:
                        break
                return rows, list(reader.fieldnames or [])
        except Exception:
            continue
    return [], []


def _csv_preview(path: Path, max_rows: int = 10) -> dict[str, Any]:
    rows, cols = _read_csv_rows(path, max_rows=max_rows)
    total = None
    try:
        with path.open("r", encoding="utf-8-sig", errors="replace") as f:
            total = max(0, sum(1 for _ in f) - 1)
    except Exception:
        total = len(rows)
    return {
        "type": "csv",
        "columns": cols[:80],
        "column_count": len(cols),
        "row_count_estimated": total,
        "sample_rows": rows[:max_rows],
    }


def _file_preview(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    preview: dict[str, Any] = {"path": _rel_project_path(path), "exists": path.exists(), "suffix": suffix}
    if not path.exists() or not path.is_file():
        return preview
    try:
        preview["size_bytes"] = path.stat().st_size
    except Exception:
        pass
    if suffix == ".csv":
        preview.update(_csv_preview(path, max_rows=5))
    elif suffix == ".json":
        preview.update(_json_preview(path))
    elif suffix in {".md", ".txt"}:
        preview.update({"type": "text", "text_preview": _read_text(path, 2000)})
    else:
        preview.update({"type": suffix.lstrip(".") or "file"})
    return preview


def _extract_declared_output_files(manifest: dict[str, Any], manifest_path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for key_name in ("output_files", "outputs", "key_outputs", "input_files"):
        block = manifest.get(key_name)
        if isinstance(block, dict):
            for k, v in block.items():
                if isinstance(v, (str, Path)):
                    rp = _resolve_path(v, base_dir=manifest_path.parent)
                    out[str(k)] = _rel_project_path(rp or v)
                elif isinstance(v, dict):
                    for kk in ("path", "file", "csv", "json", "md"):
                        if isinstance(v.get(kk), str):
                            rp = _resolve_path(v.get(kk), base_dir=manifest_path.parent)
                            out[f"{k}.{kk}"] = _rel_project_path(rp or v.get(kk))
        elif isinstance(block, list):
            for i, item in enumerate(block):
                if isinstance(item, str):
                    rp = _resolve_path(item, base_dir=manifest_path.parent)
                    out[f"{key_name}_{i}"] = _rel_project_path(rp or item)
                elif isinstance(item, dict):
                    for kk in ("path", "file", "csv", "json", "md"):
                        if isinstance(item.get(kk), str):
                            rp = _resolve_path(item.get(kk), base_dir=manifest_path.parent)
                            out[f"{key_name}_{i}.{kk}"] = _rel_project_path(rp or item.get(kk))
    # If manifest did not declare outputs, infer all intake artifacts.
    if not out:
        for p in sorted(manifest_path.parent.glob("*")):
            if p.is_file() and p.suffix.lower() in {".csv", ".json", ".md", ".txt", ".xlsx"}:
                out[p.name] = _rel_project_path(p)
    return out


def _collect_intake_manifests(company_root: Path) -> list[dict[str, Any]]:
    manifests: list[dict[str, Any]] = []
    for path in sorted(company_root.rglob("*intake_manifest.json")):
        obj = _read_json(path)
        if not isinstance(obj, dict):
            continue
        output_files = _extract_declared_output_files(obj, path)
        output_previews = []
        for label, rel in list(output_files.items())[:24]:
            p = _resolve_path(rel, base_dir=path.parent)
            if p is not None:
                pv = _file_preview(p)
                pv["label"] = label
                output_previews.append(pv)
        manifests.append({
            "manifest_path": _rel_project_path(path),
            "intake": obj.get("intake") or obj.get("agent") or path.parent.parent.name,
            "status": obj.get("status"),
            "version": obj.get("version") or obj.get("intake_version"),
            "output_files": output_files,
            "output_file_previews": output_previews,
        })
    return manifests


def _find_tech_manifest(company_root: Path) -> tuple[Path | None, dict[str, Any]]:
    candidates = [
        company_root / "tech" / "intake" / "tech_intake_manifest.json",
        company_root / "tech" / "tech_intake_manifest.json",
    ]
    candidates.extend(sorted((company_root / "tech").glob("**/*tech*intake*manifest*.json")))
    seen: set[str] = set()
    for p in candidates:
        key = str(p)
        if key in seen:
            continue
        seen.add(key)
        if p.exists():
            obj = _read_json(p)
            if isinstance(obj, dict):
                return p, obj
    return None, {}


def _load_tech_outputs(company_root: Path, tech_manifest_path: Path | None, tech_manifest: dict[str, Any]) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if tech_manifest_path and isinstance(tech_manifest, dict):
        declared = _extract_declared_output_files(tech_manifest, tech_manifest_path)
        for label, rel in declared.items():
            p = _resolve_path(rel, base_dir=tech_manifest_path.parent)
            if p and p.exists():
                low = label.lower() + " " + p.name.lower()
                if "inventory" in low:
                    out.setdefault("inventory_csv", p)
                elif "metrics" in low:
                    out.setdefault("metrics_csv", p)
                elif "preview" in low:
                    out.setdefault("preview_csv", p)
                elif "source_map" in low:
                    out.setdefault("source_map_json", p)
                elif "bundle" in low:
                    out.setdefault("bundle_json", p)
                elif p.suffix.lower() == ".md" and "summary" in low:
                    out.setdefault("summary_md", p)
    intake_dir = company_root / "tech" / "intake"
    fallback = {
        "inventory_csv": intake_dir / "tech_csv_inventory.csv",
        "metrics_csv": intake_dir / "tech_intake_metrics.csv",
        "preview_csv": intake_dir / "tech_csv_preview.csv",
        "source_map_json": intake_dir / "tech_source_map.json",
        "bundle_json": intake_dir / "tech_intake_bundle.json",
        "summary_md": intake_dir / "tech_intake_summary.md",
    }
    for k, p in fallback.items():
        if k not in out and p.exists():
            out[k] = p
    return out


def _safe_float(value: Any, default: float | None = None) -> float | None:
    if value is None:
        return default
    try:
        if isinstance(value, str):
            s = value.strip().replace(",", "")
            if not s or s.lower() in {"nan", "none", "null", "no_official_value"}:
                return default
            return float(s)
        x = float(value)
        if math.isnan(x) or math.isinf(x):
            return default
        return x
    except Exception:
        return default


def _category_rows_from_bundle(bundle: dict[str, Any]) -> dict[str, float]:
    result: dict[str, float] = {}
    block = bundle.get("category_rows") if isinstance(bundle, dict) else None
    if isinstance(block, dict):
        for k, v in block.items():
            result[str(k)] = _safe_float(v, 0.0) or 0.0
    counts = bundle.get("counts") if isinstance(bundle, dict) else None
    if isinstance(counts, dict):
        cats = counts.get("categories")
        if isinstance(cats, dict):
            for k, v in cats.items():
                result.setdefault(str(k) + "_file_count", _safe_float(v, 0.0) or 0.0)
    return result


def _category_rows_from_source_map(source_map: dict[str, Any]) -> dict[str, float]:
    result: dict[str, float] = {}
    inv = source_map.get("csv_inventory") if isinstance(source_map, dict) else None
    if isinstance(inv, list):
        for item in inv:
            if not isinstance(item, dict):
                continue
            cat = str(item.get("category") or "other_csv")
            rows = _safe_float(item.get("rows"), 0.0) or 0.0
            result[cat] = result.get(cat, 0.0) + rows
    return result


def _read_metrics_csv(path: Path | None) -> list[dict[str, Any]]:
    if not path or not path.exists():
        return []
    rows, _ = _read_csv_rows(path, max_rows=None)
    return rows


def _find_optional_tech_files(company_root: Path, company_dir: str) -> dict[str, Path]:
    tech_dir = company_root / "tech"
    result: dict[str, Path] = {}
    patterns = {
        "kipris_bibliographic_csv": [f"{company_dir}_kipris_bibliographic_normalized.csv", "*kipris_bibliographic*normalized*.csv"],
        "kipris_claims_csv": [f"{company_dir}_kipris_claims_normalized.csv", "*kipris_claims*normalized*.csv"],
        "kipris_citations_csv": [f"{company_dir}_kipris_citations_normalized.csv", "*kipris_citations*normalized*.csv"],
        "kipris_family_csv": [f"{company_dir}_kipris_family_normalized.csv", "*kipris_family*normalized*.csv"],
        "kipris_tech_ml_features_json": [f"{company_dir}_kipris_tech_ml_features.json", "*kipris*tech_ml*features*.json"],
        "ip_evidence_composite_json": [f"{company_dir}_tech_ip_evidence_composite.json", "*ip_evidence_composite*.json"],
        "tech_to_value_bridge_json": [f"{company_dir}_tech_to_value_bridge.json", "*tech_to_value_bridge*.json"],
        "quantified_metrics_csv": ["quantified_metrics.csv", "tech_excel_quantified_metrics.csv", "*quantified*metrics*.csv"],
    }
    for label, pats in patterns.items():
        for pat in pats:
            matches = sorted(tech_dir.glob(pat)) if "*" in pat else ([tech_dir / pat] if (tech_dir / pat).exists() else [])
            if matches:
                result[label] = matches[0]
                break
    return result


def _value_from_nested(obj: Any, candidates: Iterable[str]) -> float | None:
    if not isinstance(obj, dict):
        return None
    # shallow exact
    for key in candidates:
        val = _safe_float(obj.get(key))
        if val is not None:
            return val
    # common nested blocks
    stack = [obj]
    seen = 0
    while stack and seen < 200:
        cur = stack.pop(0); seen += 1
        if isinstance(cur, dict):
            for key in candidates:
                val = _safe_float(cur.get(key))
                if val is not None:
                    return val
            for v in cur.values():
                if isinstance(v, (dict, list)):
                    stack.append(v)
        elif isinstance(cur, list):
            stack.extend([v for v in cur[:50] if isinstance(v, (dict, list))])
    return None


def _score_from_inputs(category_rows: dict[str, float], optional_files: dict[str, Path]) -> dict[str, Any]:
    # Raw counts from intake/source map.
    bibliographic = category_rows.get("bibliographic_patents", 0.0)
    claims = category_rows.get("claims", 0.0)
    citations = category_rows.get("citations", 0.0)
    family = category_rows.get("family", 0.0)
    ml_features = category_rows.get("ml_features", 0.0)
    quantified = category_rows.get("quantified_metrics", 0.0)
    request_targets = category_rows.get("request_targets", 0.0)

    # Optional score JSONs. These are treated as source/reference if present;
    # the packet still writes fresh Agent outputs.
    tech_ml_score = None
    ip_composite = None
    bridge_score = None
    if optional_files.get("kipris_tech_ml_features_json"):
        obj = _read_json(optional_files["kipris_tech_ml_features_json"])
        tech_ml_score = _value_from_nested(obj, ["kipris_tech_ml_score", "tech_ml_score", "score"])
    if optional_files.get("ip_evidence_composite_json"):
        obj = _read_json(optional_files["ip_evidence_composite_json"])
        ip_composite = _value_from_nested(obj, ["ip_evidence_composite", "ip_evidence_composite_score", "composite_score", "score"])
    if optional_files.get("tech_to_value_bridge_json"):
        obj = _read_json(optional_files["tech_to_value_bridge_json"])
        bridge_score = _value_from_nested(obj, ["tech_to_value_score", "bridge_score", "score", "base_score"])

    # Conservative evidence score. Count components prevent empty outputs,
    # optional score files refine the value when available.
    count_component = (
        min(bibliographic / 1500.0, 1.0) * 20.0 +
        min(claims / 3500.0, 1.0) * 18.0 +
        min(citations / 2500.0, 1.0) * 14.0 +
        min(family / 700.0, 1.0) * 13.0 +
        min(ml_features / 200.0, 1.0) * 15.0 +
        min(quantified / 50.0, 1.0) * 12.0 +
        min(request_targets / 200.0, 1.0) * 8.0
    )
    refiners = [v for v in [tech_ml_score, ip_composite, bridge_score] if v is not None]
    if refiners:
        # If values look like 0~1, scale; if 0~100, use as-is.
        norm_refiners = [v * 100.0 if 0 <= v <= 1 else v for v in refiners]
        evidence_score = round(0.65 * count_component + 0.35 * (sum(norm_refiners) / len(norm_refiners)), 2)
    else:
        evidence_score = round(count_component, 2)
    evidence_score = max(0.0, min(100.0, evidence_score))

    if bibliographic + claims + citations + family + ml_features + quantified <= 0:
        label = "insufficient"; signal = 0.0
    elif evidence_score >= 70:
        label = "positive"; signal = min(0.85, round((evidence_score - 50.0) / 50.0, 4))
    elif evidence_score >= 45:
        label = "neutral"; signal = round((evidence_score - 50.0) / 50.0, 4)
    elif evidence_score >= 25:
        label = "caution"; signal = round((evidence_score - 50.0) / 50.0, 4)
    else:
        label = "insufficient"; signal = 0.0

    return {
        "domain_label": label,
        "domain_signal": signal,
        "tech_evidence_score_0_100": evidence_score,
        "mapped_counts": {
            "bibliographic_patent_rows": bibliographic,
            "claim_rows": claims,
            "citation_rows": citations,
            "family_rows": family,
            "ml_feature_rows": ml_features,
            "quantified_metric_rows": quantified,
            "request_target_rows": request_targets,
        },
        "optional_scores": {
            "kipris_tech_ml_score": tech_ml_score,
            "ip_evidence_composite_score": ip_composite,
            "tech_to_value_bridge_score": bridge_score,
        },
    }


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_md(path: Path, packet: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    vals = packet.get("tech_csv_input_context", {}).get("mapped_values", {})
    lines = [
        f"# Tech Agent Packet - {packet.get('company')}",
        "",
        f"- status: {packet.get('status')}",
        f"- company_dir: {packet.get('company_dir')}",
        f"- domain_label: {packet.get('domain_label')}",
        f"- domain_signal: {packet.get('domain_signal')}",
        f"- tech_evidence_score_0_100: {packet.get('tech_evidence_score_0_100')}",
        "",
        "## CSV 기반 핵심 카운트",
    ]
    for k, v in (vals.get("mapped_counts") or {}).items():
        lines.append(f"- {k}: {v}")
    lines.extend([
        "",
        "## Responsibility Boundary",
        "- 이 Agent는 최종 승인/조건부 승인/유보·보완요청/부결을 판단하지 않는다.",
        "- 이 Agent는 Tech/IP 도메인 신호만 Auditor와 Chair에 전달한다.",
    ])
    path.write_text("\n".join(lines).rstrip()+"\n", encoding="utf-8")


def run_tech_agent(company_dir: str, company: str | None = None, *, field: str = "반도체") -> dict[str, Any]:
    field = normalize_field_name(field or os.getenv("ALPHAPROVE_DATA_FIELD") or "반도체", "반도체")
    field_root = canonical_output_field_root(field, create=True)
    cdir = _company_slug(company_dir)
    cname = company or KNOWN_COMPANY_DIR_TO_NAME.get(cdir) or company_dir
    company_root = field_root / str(cname)
    if not company_root.exists():
        # Fallback if caller passed Korean name or local has slug folders.
        alt_name = KNOWN_COMPANY_DIR_TO_NAME.get(cdir)
        if alt_name and (field_root / alt_name).exists():
            company_root = field_root / alt_name
            cname = alt_name
        elif (field_root / company_dir).exists():
            company_root = field_root / company_dir
            cname = company_dir
    tech_dir = company_root / "tech"
    out_dir = tech_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[Tech Agent] 시작: {cname} / {cdir}")
    tech_manifest_path, tech_manifest = _find_tech_manifest(company_root)
    all_manifests = _collect_intake_manifests(company_root)
    tech_outputs = _load_tech_outputs(company_root, tech_manifest_path, tech_manifest)
    optional_files = _find_optional_tech_files(company_root, cdir)

    print(f"[Tech Agent] input manifests: {len(all_manifests)}")
    print(f"[Tech Agent] tech_intake_manifest: {'FOUND' if tech_manifest_path else 'MISSING'} / {_rel_project_path(tech_manifest_path) if tech_manifest_path else 'N/A'}")
    print("[Tech Agent] tech_csv_inputs: " + ", ".join(f"{k}={v}" for k, v in tech_outputs.items() if v.suffix.lower() in {'.csv','.json','.md'}))

    bundle = _read_json(tech_outputs.get("bundle_json")) if tech_outputs.get("bundle_json") else {}
    source_map = _read_json(tech_outputs.get("source_map_json")) if tech_outputs.get("source_map_json") else {}
    category_rows: dict[str, float] = {}
    if isinstance(bundle, dict):
        category_rows.update(_category_rows_from_bundle(bundle))
    if isinstance(source_map, dict):
        # Source map is often more detailed; add/override row totals.
        sm_rows = _category_rows_from_source_map(source_map)
        for k, v in sm_rows.items():
            category_rows[k] = max(category_rows.get(k, 0.0), v)

    metrics_rows = _read_metrics_csv(tech_outputs.get("metrics_csv"))
    # Add metrics CSV category/source rows if present.
    for row in metrics_rows:
        cat = str(row.get("category") or row.get("metric") or "").strip()
        if not cat:
            continue
        rows = _safe_float(row.get("source_rows") or row.get("rows") or row.get("row_count"), 0.0) or 0.0
        if rows:
            category_rows[cat] = max(category_rows.get(cat, 0.0), rows)

    score = _score_from_inputs(category_rows, optional_files)
    status = "READY_WITH_TECH_INTAKE" if tech_manifest_path else "READY_WITH_TECH_INPUTS_LIMITED"
    if score["domain_label"] == "insufficient" and tech_manifest_path:
        status = "READY_WITH_TECH_INTAKE_LIMITED"

    csv_input_files = {k: _rel_project_path(v) for k, v in tech_outputs.items()}
    csv_input_files.update({f"optional.{k}": _rel_project_path(v) for k, v in optional_files.items()})

    tech_csv_input_context = {
        "csv_enrichment_version": "tech_agent_csv_manifest_bridge_v1.0",
        "csv_input_files": csv_input_files,
        "mapped_values": score,
        "tech_intake_counts": tech_manifest.get("counts") if isinstance(tech_manifest, dict) else {},
        "category_rows": category_rows,
        "metrics_preview": metrics_rows[:20],
        "inventory_preview": _csv_preview(tech_outputs.get("inventory_csv"), 5) if tech_outputs.get("inventory_csv") else {},
        "preview_csv_preview": _csv_preview(tech_outputs.get("preview_csv"), 5) if tech_outputs.get("preview_csv") else {},
        "source_map_preview": _json_preview(tech_outputs.get("source_map_json")) if tech_outputs.get("source_map_json") else {},
        "bundle_preview": _json_preview(tech_outputs.get("bundle_json")) if tech_outputs.get("bundle_json") else {},
    }

    packet = {
        "agent": "tech_agent",
        "status": status,
        "created_at": _now(),
        "company": cname,
        "company_dir": cdir,
        "field": field,
        "domain_label": score["domain_label"],
        "domain_signal": score["domain_signal"],
        "tech_evidence_score_0_100": score["tech_evidence_score_0_100"],
        "summary": (
            f"{cname} Tech Agent는 최신 Tech Intake manifest와 legacy CSV 기반 IP/기술 증거를 읽어 "
            f"특허·청구항·인용·패밀리·ML feature·정량 metric 신호를 평가했습니다. "
            f"domain_label={score['domain_label']}, domain_signal={score['domain_signal']}입니다. "
            "이는 최종 승인/부결 또는 투자추천이 아니라 Auditor와 Chair에 전달되는 Tech/IP 도메인 신호입니다."
        ),
        "tech_csv_input_context": tech_csv_input_context,
        "agent_input_manifest_context": {
            "bridge_version": "agent_manifest_output_files_bridge_v1.0",
            "input_manifest_count": len(all_manifests),
            "tech_intake_manifest": _rel_project_path(tech_manifest_path) if tech_manifest_path else "",
            "intake_manifests": all_manifests,
        },
        "decision_label_scope": "tech_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair",
        "responsibility_boundary": [
            "Tech Agent는 최종 승인/조건부 승인/유보·보완요청/부결을 판단하지 않는다.",
            "Tech Agent는 Tech/IP 도메인 신호와 근거 파일 context만 Auditor/Chair에 전달한다.",
            "기존 legacy Tech output 파일은 원천 보존/참고용이며, 이번 실행에서 fresh packet을 새로 생성한다.",
        ],
        "limitations": [],
        "output_files": {},
    }

    if not tech_manifest_path:
        packet["limitations"].append("tech_intake_manifest.json을 찾지 못해 tech 폴더 내 CSV/JSON fallback만 사용했습니다.")
    if not category_rows:
        packet["limitations"].append("Tech CSV category row count를 확인하지 못했습니다.")

    packet_path = out_dir / "tech_agent_packet.json"
    legacy_packet_path = out_dir / f"{cdir}_tech_agent_packet.json"
    summary_path = out_dir / "tech_agent_summary.json"
    manifest_path = out_dir / "tech_agent_manifest.json"
    md_path = out_dir / "tech_agent_packet.md"
    legacy_md_path = out_dir / f"{cdir}_tech_agent_packet.md"
    tech_json_path = out_dir / f"{cdir}_tech.json"

    packet["output_files"] = {
        "tech_agent_packet_json": _rel_project_path(packet_path),
        "legacy_company_tech_agent_packet_json": _rel_project_path(legacy_packet_path),
        "tech_agent_summary_json": _rel_project_path(summary_path),
        "tech_agent_manifest_json": _rel_project_path(manifest_path),
        "tech_agent_packet_md": _rel_project_path(md_path),
        "legacy_company_tech_agent_packet_md": _rel_project_path(legacy_md_path),
        "company_tech_json": _rel_project_path(tech_json_path),
    }

    summary = {
        "agent": "tech_agent",
        "company": cname,
        "company_dir": cdir,
        "status": status,
        "domain_label": packet["domain_label"],
        "domain_signal": packet["domain_signal"],
        "tech_evidence_score_0_100": packet["tech_evidence_score_0_100"],
        "mapped_counts": score["mapped_counts"],
        "optional_scores": score["optional_scores"],
        "decision_label_scope": packet["decision_label_scope"],
    }
    manifest = {
        "agent": "tech_agent",
        "version": "tech_agent_latest_manifest_bridge_v1.0",
        "company": cname,
        "company_dir": cdir,
        "field": field,
        "created_at": packet["created_at"],
        "status": status,
        "domain_label": packet["domain_label"],
        "domain_signal": packet["domain_signal"],
        "input_manifest_count": len(all_manifests),
        "tech_intake_manifest_exists": bool(tech_manifest_path),
        "tech_intake_manifest_json": _rel_project_path(tech_manifest_path) if tech_manifest_path else "",
        "input_files": csv_input_files,
        "output_files": packet["output_files"],
        "decision_label_scope": packet["decision_label_scope"],
    }

    for p in (packet_path, legacy_packet_path, tech_json_path):
        _write_json(p, packet)
    _write_json(summary_path, summary)
    _write_json(manifest_path, manifest)
    _write_md(md_path, packet)
    _write_md(legacy_md_path, packet)

    print(f"[Tech Agent] manifest 저장: {_rel_project_path(manifest_path)}")
    print(f"[Tech Agent] status: {status}")
    return packet


def run(company_dir: str, company_name: str | None = None, *, field: str = "반도체") -> dict[str, Any]:
    return run_tech_agent(company_dir, company_name, field=field)


def run_tech(company_dir: str, company: str | None = None, *, field: str = "반도체") -> dict[str, Any]:
    return run_tech_agent(company_dir, company, field=field)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tech Agent latest manifest/output_files bridge")
    parser.add_argument("--company", type=str, required=False)
    parser.add_argument("--company-dir", type=str, required=False)
    parser.add_argument("--company-name", "--name", dest="company_name", type=str, required=False)
    parser.add_argument("--field", type=str, default=os.getenv("ALPHAPROVE_DATA_FIELD") or "반도체")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    target = args.company_dir or args.company
    if not target:
        parser.error("--company 또는 --company-dir 중 하나는 필요합니다.")
    res = run_tech_agent(target, args.company_name, field=args.field)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
