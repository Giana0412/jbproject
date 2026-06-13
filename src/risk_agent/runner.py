from __future__ import annotations

"""Deterministic Risk Agent runner for JB Future Deal Screening AI.

This module converts the company-level Risk Intake bundle into a structured
Risk Agent packet used by the Auditor and Chair.  It is intentionally
non-generative: all findings are grounded in the intake bundle and source events.
"""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

try:
    from common.data_paths import (
        DATA_DIR,
        DEFAULT_FIELD,
        KNOWN_COMPANY_DIR_TO_NAME,
        KNOWN_COMPANY_NAME_TO_DIR,
        company_agent_dir,
        company_name,
        company_slug,
        decode_escaped_unicode,
        normalize_field_name,
        safe_name,
        rel_project_path,
    )
except Exception:  # pragma: no cover - fallback for isolated execution
    DATA_DIR = Path.cwd() / "data"
    DEFAULT_FIELD = "반도체"
    KNOWN_COMPANY_DIR_TO_NAME: dict[str, str] = {}
    KNOWN_COMPANY_NAME_TO_DIR: dict[str, str] = {}

    def decode_escaped_unicode(value: Any) -> str:
        text = str(value or "")
        return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), text)

    def safe_name(value: Any, default: str = "output") -> str:
        text = decode_escaped_unicode(value).strip().replace("/", "_").replace("\\", "_")
        return text or default

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def company_slug(value: Any, default: str | None = None) -> str:
        return safe_name(value or default or "company")

    def company_name(value: Any) -> str:
        return safe_name(value or "company")

    def company_agent_dir(value: Any, agent: str, *, create: bool = True) -> Path:
        path = DATA_DIR / DEFAULT_FIELD / company_name(value) / agent
        if create:
            path.mkdir(parents=True, exist_ok=True)
        return path

    def rel_project_path(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(Path.cwd().resolve()))
        except Exception:
            return str(path)

from .prompts import AGENT_DISPLAY_NAME, AGENT_NAME, DEFAULT_FIELD as PROMPT_DEFAULT_FIELD

DEFAULT_FIELD_VALUE = PROMPT_DEFAULT_FIELD or "반도체"


# -----------------------------------------------------------------------------
# Latest Intake Manifest / output_files bridge
# -----------------------------------------------------------------------------
# 공통 Agent 원칙:
# - 각 intake의 ``*_manifest.json``을 먼저 읽는다.
# - manifest 내부 ``output_files``가 있으면 JSON/CSV/MD를 함께 evidence input으로 인식한다.
# - ``output_files``가 없으면 manifest 주변 intake 폴더 파일을 보수적으로 추론한다.
# - Risk Agent는 Risk Intake bundle을 우선 사용하되 events/source_map/raw CSV·JSON도
#   agent_input_manifest_context와 risk_csv_input_context에 보존한다.
# -----------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _to_project_path(value: Any) -> Path | None:
    if value is None:
        return None
    text = str(value).strip().strip('"').strip("'")
    if not text:
        return None
    text = text.replace('\\', '/')
    marker = '/data/'
    if marker in text:
        text = 'data/' + text.split(marker, 1)[1]
    elif text.startswith('data/'):
        pass
    p = Path(text)
    if p.is_absolute():
        return p
    return (_PROJECT_ROOT / p).resolve()


def _rel_path(path: Path | None) -> str:
    if path is None:
        return ''
    try:
        return str(path.resolve().relative_to(_PROJECT_ROOT)).replace('\\', '/')
    except Exception:
        return str(path).replace('\\', '/')


def _read_json_safe(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists():
        return {}
    try:
        return _read_json(path)
    except Exception:
        return {}


def _read_csv_preview(path: Path | None, *, max_rows: int = 5) -> dict[str, Any]:
    if not path or not path.exists() or not path.is_file():
        return {}
    try:
        with path.open('r', encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            rows = []
            for i, row in enumerate(reader):
                if i < max_rows:
                    rows.append(dict(row))
            columns = list(reader.fieldnames or [])
        # row count in a second, cheap pass. If this fails, sample still exists.
        row_count = 0
        try:
            with path.open('r', encoding='utf-8-sig', newline='') as f2:
                row_count = max(0, sum(1 for _ in f2) - 1)
        except Exception:
            row_count = len(rows)
        return {"kind": "csv", "path": _rel_path(path), "rows": row_count, "columns": columns[:100], "sample_rows": rows}
    except Exception as exc:
        return {"kind": "csv", "path": _rel_path(path), "read_error": str(exc)[:240]}


def _file_preview(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists() or not path.is_file():
        return {}
    suffix = path.suffix.lower()
    if suffix == '.csv':
        return _read_csv_preview(path)
    if suffix == '.json':
        obj = _read_json_safe(path)
        if isinstance(obj, Mapping):
            keys = list(obj.keys())
            return {
                "kind": "json",
                "path": _rel_path(path),
                "json_type": "object",
                "top_level_keys": keys[:100],
                "summary": {k: obj.get(k) for k in keys[:18] if k != 'output_files'},
            }
        if isinstance(obj, list):
            sample = obj[:5]
            sample_keys = []
            if sample and isinstance(sample[0], Mapping):
                sample_keys = list(sample[0].keys())[:100]
            return {
                "kind": "json",
                "path": _rel_path(path),
                "json_type": "array",
                "row_count": len(obj),
                "sample_item_keys": sample_keys,
                "sample_items": sample,
            }
        return {
            "kind": "json",
            "path": _rel_path(path),
            "json_type": type(obj).__name__,
            "summary": str(obj)[:800],
        }
    if suffix in {'.md', '.txt'}:
        try:
            body = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            body = path.read_text(encoding='cp949', errors='ignore')
        except Exception as exc:
            body = f'READ_ERROR: {exc}'
        return {"kind": "text", "path": _rel_path(path), "snippet": body[:1600]}
    return {"kind": suffix.lstrip('.') or "file", "path": _rel_path(path), "size_bytes": path.stat().st_size if path.exists() else None}


def _manifest_output_file_paths(manifest_path: Path, manifest: Mapping[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    output_files = manifest.get('output_files')
    if isinstance(output_files, dict):
        for key, value in output_files.items():
            p = _to_project_path(value)
            if p and p.exists() and p.is_file():
                out[str(key)] = _rel_path(p)
    if out:
        return out

    # Fallback: if output_files is absent, use files around the manifest.
    search_dirs = [manifest_path.parent]
    if manifest_path.parent.name == 'intake':
        search_dirs.append(manifest_path.parent.parent)
    seen: set[str] = set()
    for root in search_dirs:
        if not root.exists():
            continue
        for p in sorted(root.glob('*')):
            if not p.is_file() or p.suffix.lower() not in {'.csv', '.json', '.md', '.txt', '.xlsx'}:
                continue
            rp = _rel_path(p)
            if rp in seen:
                continue
            seen.add(rp)
            key = p.stem
            base = key
            idx = 2
            while key in out:
                key = f"{base}_{idx}"
                idx += 1
            out[key] = rp
    return out


def _resolve_company_path(company_dir: str, company: str, field: str = DEFAULT_FIELD_VALUE) -> Path:
    try:
        return company_agent_dir(company_dir or company, AGENT_NAME, create=True).parent
    except Exception:
        root = DATA_DIR / safe_name(normalize_field_name(field, DEFAULT_FIELD_VALUE), DEFAULT_FIELD_VALUE)
        return root / (KNOWN_COMPANY_DIR_TO_NAME.get(company_dir, '') or company or company_dir)


def build_agent_input_manifest_context(*, company_path: Path, company_dir: str, company_name: str, field: str = DEFAULT_FIELD_VALUE) -> dict[str, Any]:
    manifests = sorted(company_path.rglob('*manifest.json')) if company_path.exists() else []
    manifests = [p for p in manifests if not p.name.endswith('_agent_manifest.json')]
    context_items: list[dict[str, Any]] = []
    primary_files: dict[str, str] = {}
    for manifest_path in manifests:
        manifest = _read_json_safe(manifest_path)
        output_files = _manifest_output_file_paths(manifest_path, manifest)
        previews: dict[str, Any] = {}
        for key, rel in list(output_files.items())[:40]:
            p = _to_project_path(rel)
            if p and p.exists() and p.is_file():
                previews[key] = _file_preview(p)
        agent_name = str(manifest.get('agent') or manifest.get('intake') or (manifest_path.parent.parent.name if manifest_path.parent.name == 'intake' else manifest_path.parent.name))
        item = {
            "agent": agent_name,
            "manifest_path": _rel_path(manifest_path),
            "status": manifest.get('status') or manifest.get('bundle_status') or manifest.get('collection_status'),
            "company": manifest.get('company') or company_name,
            "company_dir": manifest.get('company_dir') or company_dir,
            "created_at": manifest.get('created_at') or manifest.get('ended_at'),
            "output_files": output_files,
            "file_previews": previews,
        }
        context_items.append(item)
        is_risk = 'risk' in manifest_path.as_posix().lower() or agent_name in {'risk', 'risk_intake'}
        if is_risk:
            primary_files.setdefault('manifest_json', _rel_path(manifest_path))
            for key, rel in output_files.items():
                low = (str(key) + ' ' + rel.replace('\\', '/').split('/')[-1]).lower()
                if 'bundle' in low or 'risk_intake_bundle' in low:
                    primary_files.setdefault('bundle_json', rel)
                if 'events_csv' in low or 'source_events' in low or 'risk_source_events' in low:
                    primary_files.setdefault('events_csv', rel)
                if 'source_map' in low:
                    primary_files.setdefault('source_map_json', rel)
                if 'raw' in low and rel.lower().endswith('.json'):
                    primary_files.setdefault('raw_json', rel)
                if 'manifest_json' in low or 'risk_intake_manifest' in low:
                    primary_files.setdefault('manifest_json', rel)
    return {
        "bridge_version": "agent_manifest_output_files_bridge_v1.0",
        "field": normalize_field_name(field, DEFAULT_FIELD_VALUE),
        "company": company_name,
        "company_dir": company_dir,
        "company_root": _rel_path(company_path),
        "input_manifest_count": len(context_items),
        "risk_primary_files": primary_files,
        "intake_manifests": context_items,
        "policy": {
            "manifest_first": True,
            "read_output_files": True,
            "fallback_when_output_files_missing": "manifest_sibling_files_and_agent_folder_files",
            "no_final_approval_label": True,
        },
    }


def _risk_csv_input_context(primary_files: Mapping[str, str]) -> dict[str, Any]:
    events_csv = _to_project_path(primary_files.get('events_csv'))
    source_map_json = _to_project_path(primary_files.get('source_map_json'))
    bundle_json = _to_project_path(primary_files.get('bundle_json'))
    raw_json = _to_project_path(primary_files.get('raw_json'))
    preview = _read_csv_preview(events_csv, max_rows=10)
    counts_by_level: dict[str, int] = {}
    counts_by_metric: dict[str, int] = {}
    if events_csv and events_csv.exists():
        try:
            with events_csv.open('r', encoding='utf-8-sig', newline='') as f:
                for row in csv.DictReader(f):
                    level = str(row.get('risk_level') or row.get('level') or row.get('risk_label') or 'unknown')
                    metric = str(row.get('metric_key') or row.get('metric') or row.get('name') or 'unknown')
                    counts_by_level[level] = counts_by_level.get(level, 0) + 1
                    counts_by_metric[metric] = counts_by_metric.get(metric, 0) + 1
        except Exception:
            pass
    return {
        "csv_enrichment_version": "risk_agent_csv_input_bridge_v1.0",
        "csv_input_files": {
            "events_csv": _rel_path(events_csv) if events_csv and events_csv.exists() else "",
            "source_map_json": _rel_path(source_map_json) if source_map_json and source_map_json.exists() else "",
            "bundle_json": _rel_path(bundle_json) if bundle_json and bundle_json.exists() else "",
            "raw_json": _rel_path(raw_json) if raw_json and raw_json.exists() else "",
        },
        "events_csv_preview": preview,
        "event_counts_by_risk_level": counts_by_level,
        "event_counts_by_metric": counts_by_metric,
    }


def _risk_bundle_from_manifest_context(context: Mapping[str, Any]) -> Path | None:
    primary = context.get('risk_primary_files') if isinstance(context.get('risk_primary_files'), dict) else {}
    for key in ['bundle_json', 'raw_json']:
        p = _to_project_path(primary.get(key))
        if p and p.exists() and p.name.endswith('.json'):
            # bundle_json is preferred. raw_json may be useful only if it has metric_snapshots/events.
            obj = _read_json_safe(p)
            if key == 'bundle_json' or 'metric_snapshots' in obj or 'events' in obj:
                return p
    return None

METRIC_DISPLAY_NAMES = {
    "audit_opinion": "감사의견",
    "going_concern": "계속기업 불확실성",
    "litigation": "소송·분쟁·횡령·배임",
    "sanction": "제재·과징금·벌금",
    "unfaithful_disclosure": "불성실공시",
    "trading_halt_warning": "거래정지·관리종목·투자주의/경고/위험",
    "restatement_correction_events": "회계오류·정정공시·재무제표 재작성",
    "internal_control_weakness_events": "내부회계관리제도 실제 취약점",
    "financing_overhang_events": "CB/BW/유상증자 등 투자조건·희석 이벤트",
}

METRIC_PURPOSES = {
    "audit_opinion": "은행·캐피탈 여신 hard-gate 및 자산운용 편입 제한 여부를 확인하는 감사 신뢰성 지표",
    "going_concern": "계속기업 관련 중요한 불확실성 존재 여부를 확인하는 존속가능성 지표",
    "litigation": "소송·분쟁·횡령·배임 등 평판·법적 손실 가능성을 확인하는 사건 지표",
    "sanction": "제재·과징금·영업정지 등 규제·준법 리스크를 확인하는 사건 지표",
    "unfaithful_disclosure": "불성실공시 지정 여부를 확인하는 공시 신뢰성 지표",
    "trading_halt_warning": "거래정지·관리종목·투자주의/경고/위험 등 시장조치 지표",
    "restatement_correction_events": "정정공시·재작성 기반 재무보고 신뢰성 및 정보품질 보조 지표",
    "internal_control_weakness_events": "실제 내부회계관리제도 비적정·취약점·미비점 기반 정보품질 보조 지표",
    "financing_overhang_events": "CB/BW/유상증자 등 투자조건·희석 이벤트의 source_ref를 Valuation/JB Investment에 넘기는 지표",
}

LABEL_RANK = {"positive": 0, "neutral": 1, "insufficient": 1, "caution": 2, "critical": 3}
EVENT_RANK = {"watch": 1, "elevated": 2, "hard_gate": 3, "critical": 3}
LABEL_TO_SIGNAL = {"positive": 0.25, "neutral": -0.25, "insufficient": 0.0, "caution": -0.65, "critical": -1.0}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _escape_unicode_folder(value: Any) -> str:
    text = str(value or "")
    return "".join(f"#U{ord(ch):04x}" if ord(ch) > 127 else ch for ch in text)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except Exception:
        return default


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except Exception:
        return default


def _shorten(text: Any, limit: int = 240) -> str:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(value) <= limit:
        return value
    return value[: max(0, limit - 1)].rstrip() + "…"


def _field_folder_candidates(field: str) -> list[str]:
    normalized = safe_name(normalize_field_name(field or DEFAULT_FIELD_VALUE, DEFAULT_FIELD_VALUE), DEFAULT_FIELD_VALUE)
    candidates = [normalized, _escape_unicode_folder(normalized), str(field or ""), _escape_unicode_folder(field or "")]
    out: list[str] = []
    for c in candidates:
        if c and c not in out:
            out.append(c)
    return out


def _company_folder_candidates(company_dir: str, company: str) -> list[str]:
    values: list[str] = []
    for value in [company_dir, company, company_name(company_dir), company_name(company), KNOWN_COMPANY_DIR_TO_NAME.get(company_dir, "")]:
        if value:
            values.extend([str(value), safe_name(value, str(value)), _escape_unicode_folder(value)])
    out: list[str] = []
    for v in values:
        if v and v not in out:
            out.append(v)
    return out


def infer_intake_bundle_path(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD_VALUE,
    input_bundle: str | None = None,
) -> Path:
    """Return the most likely Risk Intake bundle path.

    The canonical local layout uses Korean folder names.  Some uploaded ZIPs in
    this chat preserve Korean paths as #Uxxxx sequences, so this function checks
    both forms without changing the user's repository layout.
    """

    candidates: list[Path] = []
    if input_bundle:
        path = Path(input_bundle)
        candidates.append(path)
        if not path.is_absolute():
            candidates.append(Path.cwd() / path)
        for candidate in list(candidates):
            try:
                if candidate.exists():
                    return candidate
            except Exception:
                continue
        # Do not fail immediately.  Universe summaries can contain normal Korean
        # paths while uploaded ZIPs store folders as #Uxxxx.  Fall through to the
        # company/field based resolver and final scan.

    try:
        candidates.append(company_agent_dir(company_dir, AGENT_NAME, create=False) / "intake" / "risk_intake_bundle.json")
        candidates.append(company_agent_dir(company, AGENT_NAME, create=False) / "intake" / "risk_intake_bundle.json")
    except Exception:
        pass

    for field_folder in _field_folder_candidates(field):
        for company_folder in _company_folder_candidates(company_dir, company):
            candidates.append(DATA_DIR / field_folder / company_folder / AGENT_NAME / "intake" / "risk_intake_bundle.json")

    # Last fallback: scan risk/intake bundles and match company_dir/name/stock code.
    wanted = {str(company_dir).strip(), str(company).strip(), company_slug(company_dir), company_slug(company)}
    wanted = {w for w in wanted if w}
    for path in DATA_DIR.rglob("risk/intake/risk_intake_bundle.json"):
        if path in candidates:
            continue
        try:
            payload = _read_json(path)
            c = _as_dict(payload.get("company"))
            keys = {
                str(c.get("company_dir") or "").strip(),
                str(c.get("name") or "").strip(),
                str(c.get("stock_code") or "").strip(),
                decode_escaped_unicode(path.parts[-4]) if len(path.parts) >= 4 else "",
            }
            if wanted & {k for k in keys if k}:
                candidates.append(path)
        except Exception:
            continue

    for path in candidates:
        try:
            if path.exists():
                return path
        except Exception:
            continue

    raise FileNotFoundError(
        "Risk Intake bundle을 찾지 못했습니다. 먼저 risk_intake를 실행하거나 --input-bundle을 지정하세요. "
        f"company_dir={company_dir}, company={company}, field={field}"
    )


def _normalize_event(event: Mapping[str, Any]) -> dict[str, Any]:
    metric_key = str(event.get("metric_key") or "").strip()
    risk_level = str(event.get("risk_level") or "watch").strip() or "watch"
    return {
        "metric_key": metric_key,
        "metric_name": METRIC_DISPLAY_NAMES.get(metric_key, metric_key),
        "risk_level": risk_level,
        "event_type": event.get("event_type"),
        "event_scope": event.get("event_scope"),
        "title": event.get("title") or event.get("report_nm") or "",
        "date": event.get("date") or event.get("rcept_dt") or "",
        "matched_keywords": _as_list(event.get("matched_keywords")),
        "source_type": event.get("source_type"),
        "rcept_no": event.get("rcept_no"),
        "official_url": event.get("official_url") or event.get("detail_url_public"),
        "authority_score": event.get("authority_score"),
        "snippet": _shorten(event.get("snippet"), 500),
    }


def _event_sort_key(event: Mapping[str, Any]) -> tuple[int, str]:
    level = str(event.get("risk_level") or "watch")
    date = str(event.get("date") or "")
    return (EVENT_RANK.get(level, 0), date)


def _top_events(events: Iterable[Mapping[str, Any]], *, levels: set[str] | None = None, limit: int = 20) -> list[dict[str, Any]]:
    filtered = []
    for event in events:
        level = str(event.get("risk_level") or "")
        if levels is None or level in levels:
            filtered.append(_normalize_event(event))
    filtered.sort(key=_event_sort_key, reverse=True)
    return filtered[:limit]


def _normalize_metric(metric: Mapping[str, Any]) -> dict[str, Any]:
    name = str(metric.get("name") or "").strip()
    return {
        "name": name,
        "display_name": METRIC_DISPLAY_NAMES.get(name, name),
        "purpose": METRIC_PURPOSES.get(name, "Risk Intake metric"),
        "value": metric.get("value"),
        "unit": metric.get("unit") or "events_or_snippets",
        "period": metric.get("period") or metric.get("date") or "",
        "formula": metric.get("formula") or "count(events_or_snippets matched to this metric)",
        "missing": bool(metric.get("missing", False)),
        "risk_label": metric.get("risk_label") or "insufficient",
        "risk_signal": metric.get("risk_signal"),
        "interpretation": metric.get("interpretation") or "",
        "matched_keywords": _as_list(metric.get("matched_keywords")),
        "hard_gate_count": _safe_int(metric.get("hard_gate_count")),
        "elevated_count": _safe_int(metric.get("elevated_count")),
        "source_ref_count": len(_as_list(metric.get("source_refs"))),
        "source_refs": _as_list(metric.get("source_refs"))[:5],
    }


def _watch_event_summary(events: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    by_metric: Counter[str] = Counter()
    by_source: Counter[str] = Counter()
    total = 0
    for event in events:
        if str(event.get("risk_level") or "watch") != "watch":
            continue
        total += 1
        metric_key = str(event.get("metric_key") or "unknown")
        by_metric[metric_key] += 1
        by_source[str(event.get("source_type") or "unknown")] += 1
    return {
        "total_watch_events": total,
        "by_metric": dict(by_metric),
        "by_source_type": dict(by_source),
    }


def _data_coverage_from_metrics(metrics: list[dict[str, Any]]) -> float:
    if not metrics:
        return 0.0
    available = sum(1 for m in metrics if not m.get("missing"))
    return round(available / len(metrics), 4)


def _build_summary_text(
    *,
    company: str,
    label: str,
    hard_gate_count: int,
    elevated_count: int,
    metrics: list[dict[str, Any]],
) -> str:
    active_metrics = [m["display_name"] for m in metrics if _safe_int(m.get("value")) > 0 and not m.get("missing")]
    active_text = ", ".join(active_metrics[:5]) if active_metrics else "직접 이벤트 미검출 항목 중심"
    if label == "critical" or hard_gate_count > 0:
        return (
            f"{company} Risk Agent는 Risk Intake 기반으로 hard-gate 성격의 사건 {hard_gate_count}건을 확인했습니다. "
            f"주요 확인 축은 {active_text}이며, Auditor/Chair에서 강한 유보 또는 부결 사유로 재검증해야 합니다."
        )
    if label == "caution" or elevated_count > 0:
        return (
            f"{company} Risk Agent는 elevated risk evidence {elevated_count}건을 확인했습니다. "
            f"주요 확인 축은 {active_text}이며, 조건부 승인·유보 검토 시 세부 공시 원문 확인이 필요합니다."
        )
    if label == "neutral":
        return (
            f"{company} Risk Agent는 수집 범위 내에서 hard-gate 또는 elevated 사건을 확인하지 않았습니다. "
            "다만 이는 무위험 단정이 아니라 DART/KIND/로컬 테이블 수집 범위 내 직접 evidence 미검출입니다."
        )
    return (
        f"{company} Risk Agent는 핵심 Risk Intake evidence가 부족해 판단을 보류합니다. "
        "DART/KIND 수집 상태와 누락 metric을 재확인해야 합니다."
    )


def _affiliate_implications(label: str, metrics: list[dict[str, Any]], hard_events: list[dict[str, Any]], elevated_events: list[dict[str, Any]]) -> dict[str, list[str]]:
    metric_map = {m["name"]: m for m in metrics}

    def active(name: str) -> bool:
        m = metric_map.get(name) or {}
        return _safe_int(m.get("hard_gate_count")) > 0 or _safe_int(m.get("elevated_count")) > 0

    implications = {
        "bank": [],
        "capital": [],
        "asset_management": [],
        "investment": [],
        "holding_company": [],
    }

    if hard_events:
        implications["bank"].append("hard-gate 사건이 있으면 기업여신 취급 전 법무·준법·상환재원 재검증이 필요합니다.")
        implications["asset_management"].append("hard-gate 사건은 포트폴리오 편입 제외 또는 한도 축소 검토 사유입니다.")
        implications["holding_company"].append("그룹 평판·규제 리스크 관점에서 공동검토 및 사후관리 조건이 필요합니다.")

    if active("audit_opinion") or active("going_concern"):
        implications["bank"].append("감사의견·계속기업 관련 신호는 은행/캐피탈 심사의 자료 신뢰성 및 상환능력 검증 우선순위를 높입니다.")
    if active("litigation") or active("sanction"):
        implications["bank"].append("소송·제재 사건은 보완자료 요청, 약정조건, 법무 검토의 핵심 근거입니다.")
        implications["holding_company"].append("소송·제재 사건은 JB금융지주의 평판·내부통제 관제 입력으로 사용됩니다.")
    if active("trading_halt_warning") or active("unfaithful_disclosure"):
        implications["asset_management"].append("시장조치·불성실공시 신호는 유동성, 환매 가능성, 편입 가능성 검토에 직접 연결됩니다.")
    if active("restatement_correction_events") or active("internal_control_weakness_events"):
        implications["investment"].append("정정공시·내부회계 취약점 신호는 투자 전 실사에서 재무보고 신뢰성 재검증 항목으로 사용됩니다.")
        implications["bank"].append("정정공시·내부회계 신호는 여신심사 자료 신뢰성 확인 및 추가 증빙 요청 근거입니다.")
    if active("financing_overhang_events"):
        implications["capital"].append("CB/BW/유상증자 등 투자조건 이벤트는 담보·리스·회수조건 검토와 Valuation Agent 희석률 산식의 source_ref로 연결됩니다.")
        implications["investment"].append("희석·오버행 이벤트는 투자조건, 전환가격, 회수전략 재검증 항목입니다.")

    if label in {"neutral", "positive"} and not any(implications.values()):
        implications["holding_company"].append("수집 범위 내 직접 hard-gate evidence는 확인되지 않았으나, 최신 공시 업데이트는 정기적으로 재확인해야 합니다.")

    for key, values in implications.items():
        if not values:
            implications[key] = ["직접적인 계열사 제한 신호는 확인되지 않았으며, Auditor/Chair에서 타 Agent 결과와 결합해 판단합니다."]
    return implications


def _build_condition_candidates(label: str, hard_events: list[dict[str, Any]], elevated_events: list[dict[str, Any]], metrics: list[dict[str, Any]]) -> list[str]:
    conditions: list[str] = []
    if hard_events:
        conditions.append("hard-gate 사건별 원문 공시, 후속 정정공시, 현재 진행상태, 금액·영향 범위를 법무/준법 검토로 확인")
    if elevated_events:
        conditions.append("elevated 사건별 source_ref 원문 확인 후 조건부 승인 또는 유보 사유로 반영할지 Auditor Step 3에서 재판정")
    for m in metrics:
        name = m.get("name")
        if name == "restatement_correction_events" and _safe_int(m.get("elevated_count")) > 0:
            conditions.append("정정공시·재작성 관련 항목은 재무제표 수치, 감사보고서, 주요 투자조건 변경 여부를 원문 기준으로 재검증")
        if name == "internal_control_weakness_events" and _safe_int(m.get("elevated_count")) > 0:
            conditions.append("내부회계관리제도 비적정·취약점·미비점이 실제 부정 문맥인지 감사보고서/사업보고서 원문으로 재확인")
        if name == "financing_overhang_events" and _safe_int(m.get("value")) > 0:
            conditions.append("CB/BW/유상증자 등은 Valuation Agent에서 희석률·전환가능주식수·오버행 영향을 계산")
    if label == "insufficient":
        conditions.append("DART/KIND 수집 실패 또는 missing critical metric 보완 후 재실행")
    return list(dict.fromkeys(conditions))


def _build_required_followups(intake: Mapping[str, Any], metrics: list[dict[str, Any]], label: str) -> list[str]:
    followups: list[str] = []
    followups.extend(str(x) for x in _as_list(intake.get("required_followups")) if x)
    for m in metrics:
        if m.get("missing") and m.get("name") in {"audit_opinion", "going_concern", "litigation", "sanction"}:
            followups.append(f"{m.get('display_name')} 직접 evidence 미검출 또는 누락 여부 재확인")
    if label == "critical":
        followups.append("critical label의 원인이 된 hard-gate 사건 원문과 후속 공시를 Auditor/Chair에서 재검증")
    if not followups:
        followups.append("최신 DART/KIND 공시 업데이트 시 Risk Intake와 Risk Agent를 재실행")
    return list(dict.fromkeys(followups))


def _build_claims_and_evidences(
    *,
    company: str,
    label: str,
    signal: float,
    summary: str,
    metrics: list[dict[str, Any]],
    hard_events: list[dict[str, Any]],
    elevated_events: list[dict[str, Any]],
    intake_path: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    evidences: list[dict[str, Any]] = []
    claims: list[dict[str, Any]] = []

    intake_ev_id = "risk.ev.intake_bundle"
    evidences.append(
        {
            "evidence_id": intake_ev_id,
            "source_type": "risk_intake_bundle",
            "source": rel_project_path(intake_path),
            "metric": "risk_intake_bundle",
            "value": "loaded",
            "unit": None,
            "period": _now()[:10],
            "snippet": "Risk Agent는 Risk Intake bundle의 metric_snapshots, events, quality_checks를 해석해 packet을 생성했습니다.",
        }
    )

    for idx, metric in enumerate(metrics, 1):
        if metric.get("missing"):
            continue
        ev_id = f"risk.ev.metric.{idx:02d}.{metric.get('name')}"
        evidences.append(
            {
                "evidence_id": ev_id,
                "source_type": "risk_metric_snapshot",
                "source": rel_project_path(intake_path),
                "metric": metric.get("name"),
                "value": metric.get("value"),
                "unit": metric.get("unit"),
                "period": metric.get("period"),
                "snippet": f"{metric.get('display_name')}: risk_label={metric.get('risk_label')}, elevated={metric.get('elevated_count')}, hard_gate={metric.get('hard_gate_count')}",
            }
        )

    for idx, event in enumerate((hard_events + elevated_events)[:20], 1):
        ev_id = f"risk.ev.event.{idx:02d}"
        evidences.append(
            {
                "evidence_id": ev_id,
                "source_type": event.get("source_type") or event.get("event_type") or "risk_event",
                "source": event.get("official_url") or rel_project_path(intake_path),
                "metric": event.get("metric_key"),
                "value": event.get("risk_level"),
                "unit": "risk_level",
                "period": event.get("date"),
                "snippet": _shorten(f"{event.get('title', '')}: {event.get('snippet', '')}", 500),
            }
        )

    domain_evidence_ids = [e["evidence_id"] for e in evidences[: min(len(evidences), 8)]]
    claims.append(
        {
            "claim_id": "risk.cl.domain_label",
            "text": f"{company}의 Risk domain_label은 {label}, domain_signal은 {signal}입니다. {summary}",
            "evidence_ids": domain_evidence_ids,
        }
    )
    if hard_events:
        claims.append(
            {
                "claim_id": "risk.cl.hard_gate",
                "text": f"{company}에서 hard-gate 성격 risk event {len(hard_events)}건이 확인되었습니다.",
                "evidence_ids": [e["evidence_id"] for e in evidences if e["evidence_id"].startswith("risk.ev.event.")][:10],
            }
        )
    elif elevated_events:
        claims.append(
            {
                "claim_id": "risk.cl.elevated",
                "text": f"{company}에서 elevated risk event {len(elevated_events)}건이 확인되었습니다.",
                "evidence_ids": [e["evidence_id"] for e in evidences if e["evidence_id"].startswith("risk.ev.event.")][:10],
            }
        )
    else:
        claims.append(
            {
                "claim_id": "risk.cl.no_direct_hard_gate",
                "text": f"{company}의 수집 범위 내에서 직접 hard-gate 또는 elevated risk event는 확인되지 않았습니다.",
                "evidence_ids": [intake_ev_id],
            }
        )
    return claims, evidences


def _build_markdown(packet: Mapping[str, Any]) -> str:
    company = _as_dict(packet.get("company"))
    lines: list[str] = [
        f"# Risk Agent Packet - {company.get('name', packet.get('company', ''))}",
        "",
        f"- status: {packet.get('status')}",
        f"- company_dir: {company.get('company_dir', packet.get('company_dir', ''))}",
        f"- stock_code: {company.get('stock_code', '')}",
        f"- domain_label: {packet.get('domain_label')}",
        f"- domain_signal: {packet.get('domain_signal')}",
        f"- hard_gate_count: {packet.get('hard_gate_count')}",
        f"- elevated_count: {packet.get('elevated_count')}",
        "",
        "## Summary",
        str(packet.get("summary") or ""),
        "",
        "## Metric Snapshots",
        "| metric | value | label | hard_gate | elevated | purpose |",
        "|---|---:|---|---:|---:|---|",
    ]
    for m in _as_list(packet.get("metric_snapshots")):
        if not isinstance(m, dict):
            continue
        lines.append(
            f"| {m.get('display_name', m.get('name'))} | {m.get('value')} | {m.get('risk_label')} | "
            f"{m.get('hard_gate_count', 0)} | {m.get('elevated_count', 0)} | {m.get('purpose', '')} |"
        )

    for key, title in [("hard_gate_events", "Hard-gate Events"), ("elevated_events", "Elevated Events")]:
        lines.extend(["", f"## {title}"])
        events = _as_list(packet.get(key))
        if not events:
            lines.append("- 없음")
        else:
            for event in events[:30]:
                if not isinstance(event, dict):
                    continue
                lines.append(
                    f"- [{event.get('date', '')}] {event.get('metric_name', event.get('metric_key'))} / "
                    f"{event.get('risk_level')} / {event.get('title', '')}"
                )

    lines.extend(["", "## Key Findings"])
    for item in _as_list(packet.get("key_findings")):
        lines.append(f"- {item}")
    lines.extend(["", "## Key Risks"])
    for item in _as_list(packet.get("key_risks")):
        lines.append(f"- {item}")
    lines.extend(["", "## Condition Candidates"])
    for item in _as_list(packet.get("condition_candidates")):
        lines.append(f"- {item}")
    lines.extend(["", "## Required Followups"])
    for item in _as_list(packet.get("required_followups")):
        lines.append(f"- {item}")

    lines.extend(["", "## Affiliate Implications"])
    implications = _as_dict(packet.get("affiliate_implications"))
    for key, values in implications.items():
        lines.append(f"### {key}")
        for item in _as_list(values):
            lines.append(f"- {item}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_risk_agent_packet(
    *,
    intake_bundle: Mapping[str, Any],
    intake_path: Path,
    company_dir: str | None = None,
    company: str | None = None,
    field: str = DEFAULT_FIELD_VALUE,
) -> dict[str, Any]:
    intake_company = _as_dict(intake_bundle.get("company"))
    resolved_company_dir = str(company_dir or intake_company.get("company_dir") or company_slug(company or intake_company.get("name") or "company"))
    resolved_company = str(company or intake_company.get("name") or company_name(resolved_company_dir))
    resolved_field = str(field or intake_company.get("field") or DEFAULT_FIELD_VALUE)

    metrics = [_normalize_metric(m) for m in _as_list(intake_bundle.get("metric_snapshots")) if isinstance(m, dict)]
    events = [_normalize_event(e) for e in _as_list(intake_bundle.get("events")) if isinstance(e, dict)]
    hard_events = _top_events(events, levels={"hard_gate", "critical"}, limit=30)
    elevated_events = _top_events(events, levels={"elevated"}, limit=40)

    domain_preview = _as_dict(intake_bundle.get("domain_preview"))
    hard_gate_count = len(hard_events)
    elevated_count = len(elevated_events)
    label = str(domain_preview.get("domain_label") or "")
    if not label:
        if hard_gate_count:
            label = "critical"
        elif elevated_count:
            label = "caution"
        elif metrics:
            label = "neutral"
        else:
            label = "insufficient"
    signal = _safe_float(domain_preview.get("domain_signal"), LABEL_TO_SIGNAL.get(label, 0.0))
    if domain_preview.get("domain_signal") is None:
        signal = LABEL_TO_SIGNAL.get(label, signal)

    summary = str(domain_preview.get("summary") or "").strip() or _build_summary_text(
        company=resolved_company,
        label=label,
        hard_gate_count=hard_gate_count,
        elevated_count=elevated_count,
        metrics=metrics,
    )

    key_findings = [str(x) for x in _as_list(intake_bundle.get("key_findings")) if str(x).strip()]
    if not key_findings:
        key_findings = [summary]
    key_risks = [str(x) for x in _as_list(intake_bundle.get("key_risks")) if str(x).strip()]
    if hard_events:
        key_risks.extend(f"hard-gate 확인: {event.get('metric_name')} / {event.get('title')}" for event in hard_events[:5])
    elif elevated_events:
        key_risks.extend(f"elevated 확인: {event.get('metric_name')} / {event.get('title')}" for event in elevated_events[:5])
    if not key_risks and label in {"neutral", "positive"}:
        key_risks.append("수집 범위 내 직접 hard-gate evidence는 확인되지 않았으나, 최신 공시 업데이트는 계속 확인해야 합니다.")

    condition_candidates = _build_condition_candidates(label, hard_events, elevated_events, metrics)
    required_followups = _build_required_followups(intake_bundle, metrics, label)
    data_gaps = [str(x) for x in _as_list(intake_bundle.get("data_gaps")) if str(x).strip()]
    missing_metrics = [m["display_name"] for m in metrics if m.get("missing")]
    if missing_metrics:
        data_gaps.append("직접 evidence 미검출 또는 missing metric: " + ", ".join(missing_metrics[:8]))
    data_gaps = list(dict.fromkeys(data_gaps))

    dma_preview = _as_dict(intake_bundle.get("dma_inputs_preview")) or _as_dict(intake_bundle.get("dma_inputs"))
    dma_inputs = {
        "data_coverage": _safe_float(dma_preview.get("data_coverage"), _data_coverage_from_metrics(metrics)),
        "source_authority_score": _safe_float(dma_preview.get("source_authority_score"), 0.95 if events else 0.0),
        "recency_score": _safe_float(dma_preview.get("recency_score"), 1.0 if events else 0.0),
        "conflict_count": _safe_int(dma_preview.get("conflict_count"), 0),
        "missing_critical_count": _safe_int(dma_preview.get("missing_critical_count"), sum(1 for m in metrics if m.get("missing"))),
    }

    claims, evidences = _build_claims_and_evidences(
        company=resolved_company,
        label=label,
        signal=signal,
        summary=summary,
        metrics=metrics,
        hard_events=hard_events,
        elevated_events=elevated_events,
        intake_path=intake_path,
    )

    quality_checks = _as_dict(intake_bundle.get("quality_checks"))
    collection_status = _as_dict(intake_bundle.get("collection_status"))
    source_map = _as_dict(intake_bundle.get("source_map"))

    return {
        "agent": AGENT_NAME,
        "agent_name": AGENT_NAME,
        "agent_display_name": AGENT_DISPLAY_NAME,
        "status": "RISK_AGENT_READY" if metrics or events else "RISK_AGENT_INSUFFICIENT_INPUT",
        "created_at": _now(),
        "company_dir": resolved_company_dir,
        "company": resolved_company,
        "company_name": resolved_company,
        "field": resolved_field,
        "industry_type": "jb_future_deal_screening",
        "source_intake_bundle": rel_project_path(intake_path),
        "summary": summary,
        "domain_label": label,
        "domain_signal": signal,
        "decision_opinion": "최종 판단 아님; Auditor/Chair 재검증 필요",
        "is_final_decision": False,
        "final_decision_owner": "Auditor Step 3~4 and Chair",
        "risk_interpretation": {
            "hard_gate_count": hard_gate_count,
            "elevated_count": elevated_count,
            "watch_count": _watch_event_summary(events).get("total_watch_events", 0),
            "interpretation_scope": "Risk Intake evidence interpretation only",
            "collects_jb_affiliate_own_risk": False,
        },
        "hard_gate_count": hard_gate_count,
        "elevated_count": elevated_count,
        "metric_snapshots": metrics,
        "hard_gate_events": hard_events,
        "elevated_events": elevated_events,
        "watch_events_summary": _watch_event_summary(events),
        "key_findings": list(dict.fromkeys(key_findings)),
        "key_thesis": list(dict.fromkeys(key_findings)),
        "key_risks": list(dict.fromkeys(key_risks)),
        "risks": list(dict.fromkeys(key_risks)),
        "condition_candidates": condition_candidates,
        "required_followups": required_followups,
        "data_gaps": data_gaps,
        "affiliate_implications": _affiliate_implications(label, metrics, hard_events, elevated_events),
        "source_boundary": {
            "uses_dart_audit_report": True,
            "uses_dart_disclosures": True,
            "uses_kind_krx_market_actions": True,
            "uses_local_warning_csv": True,
            "collects_jb_affiliate_own_risk": False,
            "does_not_recompute_finance_or_valuation": True,
        },
        "collection_status_summary": {
            "dart_status": _as_dict(collection_status.get("dart")).get("status"),
            "kind_status": _as_dict(collection_status.get("kind")).get("status"),
            "kind_dynamic_status": _as_dict(collection_status.get("kind_dynamic")).get("status"),
            "local_warning_csv_status": _as_dict(collection_status.get("local_warning_csv")).get("status"),
        },
        "quality_checks": quality_checks,
        "dma_inputs": dma_inputs,
        "claims": claims,
        "evidences": evidences,
        "source_map_summary": {
            "source_map_version": source_map.get("source_map_version"),
            "target_count": len(_as_list(source_map.get("targets"))),
            "official_rulebook_count": len(_as_list(source_map.get("official_rulebook"))),
        },
        "output_files": {},
    }


def _out_dir(company_dir: str, company: str, field: str, out_dir: str | None = None) -> Path:
    if out_dir:
        path = Path(out_dir)
    else:
        try:
            path = company_agent_dir(company_dir or company, AGENT_NAME, create=True)
        except Exception:
            path = DATA_DIR / safe_name(normalize_field_name(field, DEFAULT_FIELD_VALUE), DEFAULT_FIELD_VALUE) / safe_name(company or company_dir, "company") / AGENT_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_packet_outputs(packet: dict[str, Any], out_dir: Path) -> dict[str, str]:
    company_dir = str(packet.get("company_dir") or "company")
    packet_json = out_dir / "risk_agent_packet.json"
    packet_md = out_dir / "risk_agent_packet.md"
    summary_json = out_dir / "risk_agent_summary.json"

    summary_payload = {
        "agent": packet.get("agent"),
        "company": packet.get("company"),
        "company_dir": packet.get("company_dir"),
        "domain_label": packet.get("domain_label"),
        "domain_signal": packet.get("domain_signal"),
        "hard_gate_count": packet.get("hard_gate_count"),
        "elevated_count": packet.get("elevated_count"),
        "summary": packet.get("summary"),
        "key_findings": packet.get("key_findings"),
        "key_risks": packet.get("key_risks"),
        "required_followups": packet.get("required_followups"),
        "dma_inputs": packet.get("dma_inputs"),
    }

    _write_json(packet_json, packet)
    packet_md.write_text(_build_markdown(packet), encoding="utf-8")
    _write_json(summary_json, summary_payload)

    # Backward-compatible filename for tools that expect company-dir prefixed output.
    prefixed_json = out_dir / f"{company_dir}_risk_agent_packet.json"
    _write_json(prefixed_json, packet)

    return {
        "risk_agent_packet_json": rel_project_path(packet_json),
        "risk_agent_packet_md": rel_project_path(packet_md),
        "risk_agent_summary_json": rel_project_path(summary_json),
        "risk_agent_packet_prefixed_json": rel_project_path(prefixed_json),
    }


def run_risk_agent(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD_VALUE,
    input_bundle: str | None = None,
    out_dir: str | None = None,
    **_: Any,
) -> dict[str, Any]:
    company_path = _resolve_company_path(company_dir, company, field)
    manifest_context = build_agent_input_manifest_context(
        company_path=company_path,
        company_dir=company_dir,
        company_name=company,
        field=field,
    )
    primary_files = _as_dict(manifest_context.get("risk_primary_files"))
    intake_path: Path | None = None
    if input_bundle:
        p = _to_project_path(input_bundle) or Path(input_bundle)
        if p.exists():
            intake_path = p
    if intake_path is None:
        intake_path = _risk_bundle_from_manifest_context(manifest_context)
    if intake_path is None:
        intake_path = infer_intake_bundle_path(company_dir=company_dir, company=company, field=field, input_bundle=input_bundle)
    intake = _read_json(intake_path)
    packet = build_risk_agent_packet(
        intake_bundle=intake,
        intake_path=intake_path,
        company_dir=company_dir,
        company=company,
        field=field,
    )
    packet["agent_input_manifest_context"] = manifest_context
    packet["risk_csv_input_context"] = _risk_csv_input_context(primary_files)
    packet["decision_label_scope"] = "risk_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair"
    output_dir = _out_dir(str(packet.get("company_dir") or company_dir), str(packet.get("company") or company), field, out_dir)
    packet["output_files"] = _write_packet_outputs(packet, output_dir)

    agent_manifest_path = output_dir / "risk_agent_manifest.json"
    manifest_payload = {
        "agent": "risk_agent",
        "status": packet.get("status"),
        "created_at": _now(),
        "field": field,
        "company": packet.get("company"),
        "company_dir": packet.get("company_dir"),
        "domain_label": packet.get("domain_label"),
        "domain_signal": packet.get("domain_signal"),
        "hard_gate_count": packet.get("hard_gate_count"),
        "elevated_count": packet.get("elevated_count"),
        "input_manifest_count": manifest_context.get("input_manifest_count"),
        "risk_intake_manifest_exists": bool(primary_files.get("manifest_json")),
        "risk_primary_files": primary_files,
        "decision_label_scope": packet.get("decision_label_scope"),
        "agent_input_manifest_context": manifest_context,
        "risk_csv_input_context": packet.get("risk_csv_input_context"),
        "output_files": dict(packet.get("output_files") or {}),
    }
    manifest_payload["output_files"]["risk_agent_manifest_json"] = rel_project_path(agent_manifest_path)
    _write_json(agent_manifest_path, manifest_payload)
    packet["output_files"]["risk_agent_manifest_json"] = rel_project_path(agent_manifest_path)
    # Rewrite after output_files and contexts are populated.
    _write_json(output_dir / "risk_agent_packet.json", packet)
    _write_json(output_dir / f"{packet.get('company_dir')}_risk_agent_packet.json", packet)
    print(f"[{AGENT_DISPLAY_NAME}] input manifests: {manifest_context.get('input_manifest_count')}")
    print(
        f"[{AGENT_DISPLAY_NAME}] risk_csv_inputs: events_csv={primary_files.get('events_csv', '')}, "
        f"bundle_json={primary_files.get('bundle_json', '')}, source_map_json={primary_files.get('source_map_json', '')}"
    )
    print(
        f"[{AGENT_DISPLAY_NAME}] packet saved: {output_dir / 'risk_agent_packet.json'} "
        f"label={packet.get('domain_label')} hard_gate={packet.get('hard_gate_count')} elevated={packet.get('elevated_count')}"
    )
    return packet


def _field_common_risk_dir(field: str) -> Path:
    path = DATA_DIR / safe_name(normalize_field_name(field or DEFAULT_FIELD_VALUE, DEFAULT_FIELD_VALUE), DEFAULT_FIELD_VALUE) / "_sector_common" / AGENT_NAME
    if not path.exists():
        # In uploaded ZIPs the field can be #U escaped.  Prefer existing folder if present.
        escaped = DATA_DIR / _escape_unicode_folder(safe_name(normalize_field_name(field or DEFAULT_FIELD_VALUE, DEFAULT_FIELD_VALUE), DEFAULT_FIELD_VALUE)) / "_sector_common" / AGENT_NAME
        if escaped.exists():
            path = escaped
    path.mkdir(parents=True, exist_ok=True)
    return path


def _load_universe_summary(field: str, summary_json: str | None = None) -> dict[str, Any]:
    if summary_json:
        path = Path(summary_json)
        if not path.exists():
            raise FileNotFoundError(f"Risk Intake universe summary를 찾지 못했습니다: {summary_json}")
        return _read_json(path)
    candidates = []
    for field_folder in _field_folder_candidates(field):
        candidates.append(DATA_DIR / field_folder / "_sector_common" / AGENT_NAME / "risk_intake_universe_summary.json")
    for path in candidates:
        if path.exists():
            return _read_json(path)
    raise FileNotFoundError("risk_intake_universe_summary.json을 찾지 못했습니다. 먼저 risk_intake --run-universe를 실행하세요.")


def run_risk_agent_universe(*, field: str = DEFAULT_FIELD_VALUE, summary_json: str | None = None, limit: int | None = None) -> dict[str, Any]:
    summary = _load_universe_summary(field, summary_json)
    rows = _as_list(summary.get("rows"))
    if limit is not None and limit > 0:
        rows = rows[:limit]

    packets: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        try:
            packet = run_risk_agent(
                company_dir=str(row.get("company_dir") or ""),
                company=str(row.get("company") or ""),
                field=field,
                input_bundle=str(row.get("bundle_json") or "") if row.get("bundle_json") else None,
            )
            packets.append(packet)
        except Exception as exc:
            errors.append({"company": row.get("company"), "company_dir": row.get("company_dir"), "error": str(exc)})

    label_counts = Counter(str(p.get("domain_label") or "unknown") for p in packets)
    out_rows = [
        {
            "company_dir": p.get("company_dir"),
            "company": p.get("company"),
            "domain_label": p.get("domain_label"),
            "domain_signal": p.get("domain_signal"),
            "hard_gate_count": p.get("hard_gate_count"),
            "elevated_count": p.get("elevated_count"),
            "packet_json": _as_dict(p.get("output_files")).get("risk_agent_packet_json"),
        }
        for p in packets
    ]
    result = {
        "agent": AGENT_NAME,
        "status": "RISK_AGENT_UNIVERSE_READY" if not errors else "RISK_AGENT_UNIVERSE_PARTIAL",
        "created_at": _now(),
        "field": field,
        "company_count": len(rows),
        "success_count": len(packets),
        "error_count": len(errors),
        "summary_counts": dict(label_counts),
        "rows": out_rows,
        "errors": errors,
    }

    out_dir = _field_common_risk_dir(field)
    json_path = out_dir / "risk_agent_universe_summary.json"
    md_path = out_dir / "risk_agent_universe_summary.md"
    csv_path = out_dir / "risk_agent_universe_summary.csv"
    _write_json(json_path, result)
    md_lines = [
        "# Risk Agent Universe Summary",
        "",
        f"- status: {result['status']}",
        f"- company_count: {result['company_count']}",
        f"- success_count: {result['success_count']}",
        f"- error_count: {result['error_count']}",
        f"- summary_counts: {result['summary_counts']}",
        "",
        "| company_dir | company | domain_label | domain_signal | hard_gate | elevated |",
        "|---|---|---|---:|---:|---:|",
    ]
    for row in out_rows:
        md_lines.append(
            f"| {row.get('company_dir')} | {row.get('company')} | {row.get('domain_label')} | {row.get('domain_signal')} | {row.get('hard_gate_count')} | {row.get('elevated_count')} |"
        )
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["company_dir", "company", "domain_label", "domain_signal", "hard_gate_count", "elevated_count", "packet_json"])
        writer.writeheader()
        writer.writerows(out_rows)
    result["output_files"] = {
        "summary_json": rel_project_path(json_path),
        "summary_md": rel_project_path(md_path),
        "summary_csv": rel_project_path(csv_path),
    }
    _write_json(json_path, result)
    print(f"[{AGENT_DISPLAY_NAME}] universe summary saved: {json_path}")
    return result


def run(*, company_dir: str, company: str, field: str = DEFAULT_FIELD_VALUE, **kwargs: Any) -> dict[str, Any]:
    return run_risk_agent(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Risk Agent from Risk Intake bundle.")
    parser.add_argument("--company-dir")
    parser.add_argument("--company")
    parser.add_argument("--field", default=DEFAULT_FIELD_VALUE)
    parser.add_argument("--input-bundle", help="Optional explicit path to risk_intake_bundle.json")
    parser.add_argument("--out-dir", help="Optional output directory for single-company packet")
    parser.add_argument("--run-universe", action="store_true", help="Run Risk Agent for every company in risk_intake_universe_summary.json")
    parser.add_argument("--summary-json", help="Optional risk_intake_universe_summary.json path")
    parser.add_argument("--limit", type=int, default=None, help="Limit universe rows for smoke testing")
    args = parser.parse_args(argv)

    if args.run_universe:
        run_risk_agent_universe(field=args.field, summary_json=args.summary_json, limit=args.limit)
        return 0

    if not args.company_dir or not args.company:
        parser.error("single-company 실행에는 --company-dir과 --company가 필요합니다. 전체 실행은 --run-universe를 사용하세요.")
    run_risk_agent(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        input_bundle=args.input_bundle,
        out_dir=args.out_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
