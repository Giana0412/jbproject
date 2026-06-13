from __future__ import annotations

from datetime import datetime, timedelta
import csv
import json
import os
from pathlib import Path
from typing import Any, Mapping

from common.data_paths import company_agent_dir, company_slug, macro_common_dir, rel_project_path
from common.grounded_output import finalize_agent_output
from common.output_paths import company_dir_from_name

from .decision import make_decision
from .feature_builder import build_macro_features
from .llm_analyzer import analyze_with_llm
from .loader import load_macro_data, resolve_macro_input_dir
from .preprocessor import preprocess_macro_data
from .prompts import MACRO_PROMPT_VERSION
from .reporter import save_csv_report, save_json_report, save_markdown_report
from .scorer import calculate_macro_score


def _parse_macro_date(value: str | None) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    text = text.replace(".", "-").replace("/", "-")
    if "T" in text:
        text = text.split("T", 1)[0]
    if " " in text:
        text = text.split(" ", 1)[0]
    for fmt in ("%Y%m%d", "%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            parsed = datetime.strptime(text, fmt)
            if fmt == "%Y-%m":
                # Use first day of next month as exclusive cutoff for a YYYY-MM as-of value.
                if parsed.month == 12:
                    return datetime(parsed.year + 1, 1, 1)
                return datetime(parsed.year, parsed.month + 1, 1)
            if fmt == "%Y":
                return datetime(parsed.year + 1, 1, 1)
            return parsed
        except Exception:
            continue
    return None


def _resolve_macro_cutoff(cutoff: str | None) -> str | None:
    """Resolve macro loader's exclusive cutoff date as YYYYMMDD.

    macro_agent.loader keeps rows where date < cutoff.  Therefore an as-of
    date of 2025-01-31 is converted to 20250201 so that 2025-01-31 remains
    available and 2025-02-01 onward is removed.
    """
    for key in ("MACRO_CUTOFF_DATE", "MACRO_CUTOFF_EXCLUSIVE_DATE"):
        parsed = _parse_macro_date(os.getenv(key))
        if parsed:
            return parsed.strftime("%Y%m%d")

    for key in ("MACRO_AS_OF_DATE", "MACRO_END_DATE", "ALPHAPROVE_DATA_CUTOFF_DATE"):
        parsed = _parse_macro_date(os.getenv(key))
        if parsed:
            return (parsed + timedelta(days=1)).strftime("%Y%m%d")

    if cutoff:
        parsed = _parse_macro_date(cutoff)
        return parsed.strftime("%Y%m%d") if parsed else cutoff
    return None


def _signal_to_opinion(signal: str) -> str:
    """Map macro environment signal to candidate wording, not a final decision."""
    signal = str(signal or "").upper()
    if signal == "APPROVE":
        return "승인 후보"
    if signal == "REJECT":
        return "부결 후보"
    if signal == "CONDITIONAL_APPROVE":
        return "조건부 승인 후보"
    return "유보·보완요청 후보"


def _signal_to_domain_label(signal: str, coverage_ratio: float | None = None) -> str:
    signal = str(signal or "").upper()
    if coverage_ratio is not None and coverage_ratio < 0.43:
        return "insufficient"
    if signal == "APPROVE":
        return "positive"
    if signal == "REJECT":
        return "critical"
    if signal == "CONDITIONAL_APPROVE":
        return "neutral"
    return "caution"


def _domain_signal(confidence: Any, coverage_ratio: float | None = None) -> float:
    try:
        value = float(confidence)
    except Exception:
        value = 0.5
    if coverage_ratio is not None:
        try:
            value *= max(0.0, min(1.0, float(coverage_ratio)))
        except Exception:
            pass
    return round(max(0.0, min(1.0, value)), 3)


def _build_macro_evidences(score_result: dict[str, Any], run_date: str) -> list[dict[str, Any]]:
    evidences: list[dict[str, Any]] = []
    details = score_result.get("details") or {}
    idx = 1
    for section, values in details.items():
        if not isinstance(values, dict):
            continue
        snippet = "; ".join(f"{k}={v}" for k, v in list(values.items())[:8])
        if not snippet:
            continue
        evidences.append(
            {
                "evidence_id": f"macro_ev_{idx}",
                "source_type": "macro_csv_feature",
                "source_name": f"macro_{section}_{run_date}",
                "title": f"{section} 최신 macro feature",
                "snippet": snippet,
                "url": "",
                "as_of": run_date,
            }
        )
        idx += 1
    return evidences


def _build_macro_claims(reasons: list[str], evidences: list[dict[str, Any]]) -> list[dict[str, Any]]:
    evidence_ids = [e.get("evidence_id") for e in evidences if e.get("evidence_id")]
    if not evidence_ids:
        return []
    claims = []
    for i, reason in enumerate(reasons[:6], start=1):
        claims.append(
            {
                "claim_id": f"macro_claim_{i}",
                "text": str(reason),
                "evidence_ids": evidence_ids,
            }
        )
    return claims


def _save_standard_packet(company_dir: str, packet: dict[str, Any]) -> dict[str, str]:
    out_dir = company_agent_dir(company_dir, "macro", create=True)
    primary = out_dir / f"{company_dir}_macro.json"
    packet_path = out_dir / f"{company_dir}_macro_agent_packet.json"
    save_json_report(packet, primary)
    save_json_report(packet, packet_path)
    return {
        "macro_json": rel_project_path(primary),
        "macro_agent_packet_json": rel_project_path(packet_path),
    }




def _env_bool(name: str, default: bool = False) -> bool:
    raw = __import__("os").getenv(name)
    if raw is None or str(raw).strip() == "":
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "y", "on"}


def _run_macro_intake_once_if_missing(input_dir: Path) -> None:
    """Build raw macro CSVs once when standalone macro is executed without source files.

    Full pipeline normally runs data_intake first.  This fallback is only for
    direct commands such as `python main.py macro ...` after a copy/patch step
    where data/_global_common/macro is empty.
    """
    if not _env_bool("MACRO_AUTO_INTAKE_IF_MISSING", True):
        return
    print("\n[Macro] raw CSV 없음 → macro_intake 1회 자동 실행을 시도합니다.")
    print("        자동 실행을 원하지 않으면 $env:MACRO_AUTO_INTAKE_IF_MISSING='0' 설정")
    try:
        from data_intake.macro_intake.runner import run as run_macro_intake
        run_macro_intake()
    except Exception as exc:
        print(f"⚠️ macro_intake 자동 실행 실패: {exc}")


# -----------------------------------------------------------------------------
# Latest Intake Manifest / output_files bridge
# -----------------------------------------------------------------------------
# 공통 Agent 원칙:
# - 각 intake의 ``*_manifest.json``을 먼저 읽는다.
# - manifest 내부 ``output_files``가 있으면 JSON/CSV/MD/XLSX를 evidence input으로 인식한다.
# - ``output_files``가 없으면 macro intake가 실제로 사용한 company/global/sector macro 파일을 추론한다.
# - prompts.py 고도화 시 이 context만 읽어도 manifest 본문 + 산출 파일 내용을 함께 활용할 수 있다.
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
        return json.loads(path.read_text(encoding='utf-8'))
    except UnicodeDecodeError:
        try:
            return json.loads(path.read_text(encoding='utf-8-sig'))
        except Exception:
            return {}
    except Exception:
        return {}


def _csv_preview(path: Path | None, *, max_rows: int = 5) -> dict[str, Any]:
    if not path or not path.exists():
        return {}
    for enc in ('utf-8-sig', 'utf-8', 'cp949', 'euc-kr'):
        try:
            with path.open('r', encoding=enc, newline='') as f:
                reader = csv.DictReader(f)
                rows: list[dict[str, Any]] = []
                for i, row in enumerate(reader):
                    if i < max_rows:
                        rows.append(dict(row))
                    else:
                        break
                return {
                    'kind': 'csv',
                    'path': _rel_path(path),
                    'columns': list(reader.fieldnames or [])[:120],
                    'sample_rows': rows,
                    'encoding': enc,
                    'size_bytes': path.stat().st_size,
                }
        except UnicodeDecodeError:
            continue
        except Exception as exc:
            return {'kind': 'csv', 'path': _rel_path(path), 'read_error': str(exc)[:260]}
    return {'kind': 'csv', 'path': _rel_path(path), 'read_error': 'encoding_failed'}


def _file_preview(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists() or not path.is_file():
        return {}
    suffix = path.suffix.lower()
    if suffix == '.csv':
        return _csv_preview(path)
    if suffix == '.json':
        obj = _read_json_safe(path)
        if isinstance(obj, dict):
            return {
                'kind': 'json',
                'path': _rel_path(path),
                'top_level_keys': list(obj.keys())[:100],
                'summary': {k: obj.get(k) for k in list(obj.keys())[:18] if k != 'output_files'},
            }
        if isinstance(obj, list):
            sample = obj[:3]
            return {
                'kind': 'json',
                'path': _rel_path(path),
                'top_level_type': 'list',
                'length': len(obj),
                'sample': sample,
            }
        return {'kind': 'json', 'path': _rel_path(path), 'top_level_type': type(obj).__name__}
    if suffix in {'.md', '.txt'}:
        try:
            body = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            body = path.read_text(encoding='cp949', errors='ignore')
        except Exception as exc:
            body = f'READ_ERROR: {exc}'
        return {'kind': 'text', 'path': _rel_path(path), 'snippet': body[:1600]}
    return {'kind': suffix.lstrip('.') or 'file', 'path': _rel_path(path), 'size_bytes': path.stat().st_size}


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

    search_dirs = [manifest_path.parent]
    # macro intake often writes only a minimal manifest but uses global/sector macro files.
    field = os.getenv('ALPHAPROVE_DATA_FIELD') or os.getenv('FIELD') or '반도체'
    search_dirs.extend([
        _PROJECT_ROOT / 'data' / '_global_common' / 'macro',
        _PROJECT_ROOT / 'data' / field / '_sector_common' / 'macro',
        _PROJECT_ROOT / 'data' / field / '_sector_common' / 'data' / 'macro',
    ])

    seen: set[str] = set()
    for root in search_dirs:
        if not root.exists():
            continue
        for p in sorted(root.glob('*')):
            if not p.is_file() or p.suffix.lower() not in {'.csv', '.json', '.md', '.txt', '.xlsx'}:
                continue
            # Exclude agent outputs from input context.
            if 'macro_agent' in p.name or p.name.startswith('macro_signal_') or p.name.startswith('macro_report_'):
                continue
            rp = _rel_path(p)
            if rp in seen:
                continue
            seen.add(rp)
            key = p.stem
            base = key
            i = 2
            while key in out:
                key = f'{base}_{i}'
                i += 1
            out[key] = rp
    return out


def _discover_macro_csv_inputs(*, company_path: Path, field: str) -> dict[str, str]:
    candidates = [
        company_path / 'macro' / 'intake',
        _PROJECT_ROOT / 'data' / '_global_common' / 'macro',
        _PROJECT_ROOT / 'data' / field / '_sector_common' / 'macro',
        _PROJECT_ROOT / 'data' / field / '_sector_common' / 'data' / 'macro',
    ]
    out: dict[str, str] = {}
    for root in candidates:
        if not root.exists():
            continue
        for p in sorted(root.glob('*.csv')):
            name = p.name
            if name.startswith('macro_signal_'):
                continue
            key = p.stem
            base = key
            i = 2
            while key in out:
                key = f'{base}_{i}'
                i += 1
            out[key] = _rel_path(p)
    return out


def build_agent_input_manifest_context(*, company_path: Path, company_dir: str, company_name: str, field: str) -> dict[str, Any]:
    manifests = sorted(company_path.rglob('*manifest.json')) if company_path.exists() else []
    manifests = [p for p in manifests if not p.name.endswith('_agent_manifest.json')]
    items: list[dict[str, Any]] = []
    primary_files: dict[str, str] = {}

    for manifest_path in manifests:
        manifest = _read_json_safe(manifest_path)
        output_files = _manifest_output_file_paths(manifest_path, manifest)
        previews: dict[str, Any] = {}
        for key, rel in list(output_files.items())[:48]:
            p = _to_project_path(rel)
            preview = _file_preview(p)
            if preview:
                previews[key] = preview
        agent_name = str(manifest.get('agent') or manifest.get('intake') or (manifest_path.parent.parent.name if manifest_path.parent.name == 'intake' else manifest_path.parent.name))
        item = {
            'agent': agent_name,
            'manifest_path': _rel_path(manifest_path),
            'status': manifest.get('status'),
            'created_at': manifest.get('created_at'),
            'output_files': output_files,
            'file_previews': previews,
            'manifest_keys': list(manifest.keys())[:80],
            'manifest_summary': {k: manifest.get(k) for k in list(manifest.keys())[:18] if k != 'output_files'},
        }
        items.append(item)
        if manifest_path.name == 'macro_intake_manifest.json':
            for key, rel in output_files.items():
                primary_files[f'macro_{key}'] = rel

    macro_csv_inputs = _discover_macro_csv_inputs(company_path=company_path, field=field)
    primary_files.update({f'csv_{k}': v for k, v in macro_csv_inputs.items()})

    return {
        'bridge_version': 'agent_manifest_output_files_bridge_v1.0',
        'company_dir': company_dir,
        'company': company_name,
        'field': field,
        'input_manifest_count': len(items),
        'intake_manifests': items,
        'primary_input_files': primary_files,
        'macro_csv_inputs': macro_csv_inputs,
    }


def _build_macro_csv_input_context(csv_inputs: Mapping[str, str]) -> dict[str, Any]:
    previews: dict[str, Any] = {}
    for key, rel in list(csv_inputs.items())[:60]:
        p = _to_project_path(rel)
        preview = _file_preview(p)
        if preview:
            previews[key] = preview
    return {
        'csv_enrichment_version': 'macro_agent_csv_input_bridge_v1.0',
        'csv_input_files': dict(csv_inputs),
        'csv_previews': previews,
    }


def _save_latest_agent_outputs(company_dir: str, packet: dict[str, Any], *, run_date: str, input_context: dict[str, Any]) -> dict[str, str]:
    out_dir = company_agent_dir(company_dir, 'macro', create=True)
    paths = {
        'macro_agent_packet_json': out_dir / 'macro_agent_packet.json',
        'macro_agent_packet_prefixed_json': out_dir / f'{company_dir}_macro_agent_packet.json',
        'macro_agent_summary_json': out_dir / 'macro_agent_summary.json',
        'macro_agent_manifest_json': out_dir / 'macro_agent_manifest.json',
        'macro_agent_packet_md': out_dir / 'macro_agent_packet.md',
        'macro_agent_packet_prefixed_md': out_dir / f'{company_dir}_macro_agent_packet.md',
    }
    output_files = {k: rel_project_path(v) for k, v in paths.items()}
    packet.setdefault('output_files', {}).update(output_files)
    packet['agent_input_manifest_context'] = input_context
    packet['macro_csv_input_context'] = _build_macro_csv_input_context(input_context.get('macro_csv_inputs') or {})
    packet['decision_label_scope'] = 'macro_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair'

    summary = {
        'agent': 'macro_agent',
        'company': packet.get('company'),
        'company_name': packet.get('company_name'),
        'company_dir': company_dir,
        'domain_label': packet.get('domain_label'),
        'domain_signal': packet.get('domain_signal'),
        'confidence': packet.get('confidence'),
        'status': 'READY_WITH_MACRO_INTAKE',
        'summary': packet.get('summary'),
        'run_date': run_date,
        'input_manifest_count': input_context.get('input_manifest_count'),
        'macro_csv_input_count': len(input_context.get('macro_csv_inputs') or {}),
    }
    manifest = {
        'agent': 'macro_agent',
        'status': 'READY_WITH_MACRO_INTAKE',
        'company': packet.get('company'),
        'company_dir': company_dir,
        'created_at': datetime.now().isoformat(timespec='seconds'),
        'decision_label_scope': packet['decision_label_scope'],
        'input_manifest_count': input_context.get('input_manifest_count'),
        'macro_csv_input_count': len(input_context.get('macro_csv_inputs') or {}),
        'output_files': output_files,
        'agent_input_manifest_context': {
            'bridge_version': input_context.get('bridge_version'),
            'input_manifest_count': input_context.get('input_manifest_count'),
            'primary_input_files': input_context.get('primary_input_files'),
        },
    }

    for key in ['macro_agent_packet_json', 'macro_agent_packet_prefixed_json']:
        save_json_report(packet, paths[key])
    save_json_report(summary, paths['macro_agent_summary_json'])
    save_json_report(manifest, paths['macro_agent_manifest_json'])

    md = [
        f"# Macro Agent Packet - {packet.get('company')}",
        '',
        f"- status: READY_WITH_MACRO_INTAKE",
        f"- domain_label: {packet.get('domain_label')}",
        f"- domain_signal: {packet.get('domain_signal')}",
        f"- confidence: {packet.get('confidence')}",
        f"- input_manifest_count: {input_context.get('input_manifest_count')}",
        f"- macro_csv_input_count: {len(input_context.get('macro_csv_inputs') or {})}",
        '',
        '## Summary',
        str(packet.get('summary') or ''),
        '',
        '## Key Points',
    ]
    for point in packet.get('key_points') or []:
        md.append(f"- {point}")
    md.append('')
    md.append('## Macro CSV Inputs')
    for key, rel in (input_context.get('macro_csv_inputs') or {}).items():
        md.append(f"- {key}: {rel}")
    text = '\n'.join(md) + '\n'
    for key in ['macro_agent_packet_md', 'macro_agent_packet_prefixed_md']:
        paths[key].write_text(text, encoding='utf-8')

    return output_files




def _latest_csv_row(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists():
        return {}
    rows: list[dict[str, Any]] = []
    for enc in ('utf-8-sig', 'utf-8', 'cp949', 'euc-kr'):
        try:
            with path.open('r', encoding=enc, newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    rows.append(dict(row))
            break
        except UnicodeDecodeError:
            continue
        except Exception:
            return {}
    return rows[-1] if rows else {}


def _to_float_or_none(value: Any) -> float | None:
    try:
        text = str(value).replace(',', '').replace('%', '').strip()
        if text == '' or text.lower() in {'nan', 'none', 'null', 'no_official_value'}:
            return None
        return float(text)
    except Exception:
        return None


def _pick_value(row: Mapping[str, Any], aliases: list[str]) -> tuple[str, float | None]:
    lowered = {str(k).strip().lower(): k for k in row.keys()}
    for alias in aliases:
        key = lowered.get(alias.lower())
        if key is not None:
            val = _to_float_or_none(row.get(key))
            if val is not None:
                return str(key), val
    # fuzzy contains fallback
    for k, v in row.items():
        lk = str(k).lower()
        for alias in aliases:
            if alias.lower() in lk:
                val = _to_float_or_none(v)
                if val is not None:
                    return str(k), val
    return '', None


def _find_input_by_name(csv_inputs: Mapping[str, str], tokens: list[str]) -> Path | None:
    for key, rel in csv_inputs.items():
        lk = str(key).lower()
        if all(t.lower() in lk for t in tokens):
            p = _to_project_path(rel)
            if p and p.exists():
                return p
    return None


def _run_lightweight_macro_agent(*, slug: str, company_value: str, run_date: str, output_dir: Path, input_context: dict[str, Any]) -> dict[str, Any]:
    """Fast-safe Macro Agent path for the latest manifest bridge.

    The legacy full scorer can be enabled with MACRO_AGENT_LEGACY_FULL_SCORER=1.
    Default fast-safe mode prevents long hangs while still reading the same macro intake CSVs.
    """
    csv_inputs = input_context.get('macro_csv_inputs') or {}
    daily_path = _find_input_by_name(csv_inputs, ['macro_일별']) or _find_input_by_name(csv_inputs, ['일별'])
    monthly_path = _find_input_by_name(csv_inputs, ['macro_월별']) or _find_input_by_name(csv_inputs, ['월별'])
    common_path = _find_input_by_name(csv_inputs, ['macro_공통']) or _find_input_by_name(csv_inputs, ['공통'])
    som_path = _find_input_by_name(csv_inputs, ['som_intake'])
    market_size_path = _find_input_by_name(csv_inputs, ['market_size_summary'])

    daily = _latest_csv_row(daily_path)
    monthly = _latest_csv_row(monthly_path)
    common = _latest_csv_row(common_path)
    som = _latest_csv_row(som_path)
    market_size = _latest_csv_row(market_size_path)

    score = 0.50
    reasons: list[str] = []
    details: dict[str, Any] = {}

    def add_signal(name: str, value: float | None, delta: float, reason: str) -> None:
        nonlocal score
        if value is None:
            return
        score += delta
        reasons.append(reason)
        details[name] = {'value': value, 'score_delta': delta, 'reason': reason}

    key, kr10 = _pick_value(daily, ['국고채_10년', 'kr_10y', 'korea_10y'])
    if kr10 is not None:
        if kr10 >= 4.0:
            add_signal('kr_10y_rate', kr10, -0.08, f'{key}={kr10:.3f}: 고금리 부담')
        elif kr10 <= 3.0:
            add_signal('kr_10y_rate', kr10, +0.04, f'{key}={kr10:.3f}: 금리 부담 완화')

    key, usdkrw = _pick_value(daily, ['원달러', 'usdkrw', '환율'])
    if usdkrw is not None:
        if usdkrw >= 1400:
            add_signal('usdkrw', usdkrw, -0.06, f'{key}={usdkrw:.2f}: 환율/수입원가 부담')
        elif usdkrw <= 1300:
            add_signal('usdkrw', usdkrw, +0.03, f'{key}={usdkrw:.2f}: 환율 부담 완화')

    key, dxy = _pick_value(daily, ['달러인덱스_dxy', 'dxy', '달러인덱스'])
    if dxy is not None:
        if dxy >= 105:
            add_signal('dxy', dxy, -0.04, f'{key}={dxy:.2f}: 강달러 부담')
        elif dxy <= 100:
            add_signal('dxy', dxy, +0.03, f'{key}={dxy:.2f}: 달러 부담 완화')

    key, us10 = _pick_value(daily, ['미국_국채_10년', 'us_10y', 'dgs10'])
    if us10 is not None:
        if us10 >= 4.5:
            add_signal('us_10y_rate', us10, -0.06, f'{key}={us10:.3f}: 글로벌 할인율 부담')
        elif us10 <= 3.5:
            add_signal('us_10y_rate', us10, +0.03, f'{key}={us10:.3f}: 글로벌 금리 부담 완화')

    key, cpi = _pick_value(monthly, ['cpi_전년비', '소비자물가', 'cpi'])
    if cpi is not None:
        if cpi >= 3.0:
            add_signal('cpi_yoy', cpi, -0.04, f'{key}={cpi:.2f}: 물가/긴축 부담')
        elif cpi <= 2.0:
            add_signal('cpi_yoy', cpi, +0.02, f'{key}={cpi:.2f}: 물가 부담 완화')

    key, bsi = _pick_value(monthly, ['bsi_전산업_전망', 'bsi'])
    if bsi is not None:
        if bsi >= 100:
            add_signal('bsi_outlook', bsi, +0.04, f'{key}={bsi:.2f}: 경기 심리 우호')
        elif bsi <= 95:
            add_signal('bsi_outlook', bsi, -0.04, f'{key}={bsi:.2f}: 경기 심리 둔화')

    key, semicon = _pick_value(daily, ['semicon_cycle_signal', 'semicon_demand_score', '반도체'])
    if semicon is not None:
        if semicon >= 0.60:
            add_signal('semicon_cycle_signal', semicon, +0.08, f'{key}={semicon:.3f}: 반도체 사이클 우호')
        elif semicon <= 0.40:
            add_signal('semicon_cycle_signal', semicon, -0.08, f'{key}={semicon:.3f}: 반도체 사이클 둔화')

    key, market_position = _pick_value(market_size, ['market_position_score', 'som_share_momentum', 'som_share_of_tam_pct'])
    if market_position is not None:
        if market_position >= 0.60:
            add_signal('market_size_position', market_position, +0.05, f'{key}={market_position:.3f}: 시장 포지션 우호')
        elif market_position <= 0.30:
            add_signal('market_size_position', market_position, -0.04, f'{key}={market_position:.3f}: 시장 포지션 약화')

    score = round(max(0.0, min(1.0, score)), 3)
    if score >= 0.65:
        domain_label = 'positive'
    elif score >= 0.45:
        domain_label = 'neutral'
    elif score >= 0.25:
        domain_label = 'caution'
    else:
        domain_label = 'critical'
    if not reasons:
        domain_label = 'insufficient'
        score = 0.0
        reasons = ['macro intake CSV는 발견됐으나 점수화 가능한 핵심 지표가 부족합니다.']

    summary = (
        f"{company_value} Macro Agent는 macro_intake manifest 및 CSV 입력 {len(csv_inputs)}개를 읽어 "
        f"금리, 환율, 달러, 물가, 경기심리, 반도체 사이클 proxy를 점검했습니다. "
        f"domain_label={domain_label}, domain_signal={score:.3f}입니다. "
        "이는 최종 승인/부결이 아니라 Auditor와 Chair에 전달되는 Macro 도메인 신호입니다."
    )
    evidences = []
    for i, (name, rel) in enumerate(list(csv_inputs.items())[:12], start=1):
        evidences.append({
            'evidence_id': f'macro_csv_{i}',
            'source_type': 'macro_intake_csv',
            'source_name': name,
            'title': name,
            'snippet': rel,
            'url': '',
            'as_of': run_date,
        })
    claims = []
    ev_ids = [e['evidence_id'] for e in evidences]
    for i, reason in enumerate(reasons[:8], start=1):
        claims.append({'claim_id': f'macro_claim_{i}', 'text': reason, 'evidence_ids': ev_ids})

    decision_result = {
        'signal': domain_label.upper(),
        'score': score,
        'confidence': score,
        'summary': summary,
        'reasons': reasons,
        'details': details,
        'coverage_ratio': 1.0 if reasons else 0.0,
        'is_final_decision': False,
        'final_decision_owner': 'Auditor Step 3~4 and Chair',
    }
    json_path = output_dir / f'macro_signal_{run_date}.json'
    csv_path = output_dir / f'macro_signal_{run_date}.csv'
    report_path = output_dir / f'macro_report_{run_date}.md'
    save_json_report(decision_result, json_path)
    save_csv_report(decision_result, csv_path)
    report_path.write_text('# Macro Agent Report\n\n' + summary + '\n\n## Reasons\n' + '\n'.join(f'- {r}' for r in reasons) + '\n', encoding='utf-8')

    packet = {
        'agent': 'macro',
        'agent_display_name': 'Macro Agent',
        'prompt_version': MACRO_PROMPT_VERSION,
        'company_name': company_value,
        'company': company_value,
        'opinion': f'{domain_label} 후보',
        'is_final_decision': False,
        'final_decision_owner': 'Auditor Step 3~4 and Chair',
        'domain_label': domain_label,
        'domain_signal': score,
        'confidence': score,
        'summary': summary,
        'key_points': reasons[:3],
        'risks': [r for r in reasons if '부담' in r or '둔화' in r or '약화' in r],
        'claims': claims,
        'evidences': evidences,
        'evidence': evidences,
        'macro_chair_summary': {
            'signal': domain_label,
            'score': score,
            'confidence': score,
            'coverage_ratio': decision_result['coverage_ratio'],
            'one_liner': summary,
            'key_risks': [r for r in reasons if '부담' in r or '둔화' in r or '약화' in r],
            'watch_points': reasons,
            'prompt_version': MACRO_PROMPT_VERSION,
            'is_final_decision': False,
            'final_decision_owner': 'Auditor Step 3~4 and Chair',
        },
        'raw_payload': decision_result,
        'output_files': {
            'macro_signal_json': rel_project_path(json_path),
            'macro_signal_csv': rel_project_path(csv_path),
            'macro_report_md': rel_project_path(report_path),
        },
        'agent_input_manifest_context': input_context,
        'macro_csv_input_context': _build_macro_csv_input_context(csv_inputs),
        'decision_label_scope': 'macro_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair',
    }
    packet = finalize_agent_output(packet, agent_name='macro', company_name=company_value)
    packet.setdefault('output_files', {}).update(_save_standard_packet(slug, packet))
    packet.setdefault('output_files', {}).update(_save_latest_agent_outputs(slug, packet, run_date=run_date, input_context=input_context))
    print('\n✅ Macro Agent 실행 완료')
    print(f"판단 결과: {domain_label} / domain_signal={score}")
    print(f"[Macro Agent] manifest 저장: {output_dir / 'macro_agent_manifest.json'}")
    print('[Macro Agent] status: READY_WITH_MACRO_INTAKE')
    return packet

def run(date: str = "latest", cutoff: str | None = "20250601", company_dir: str | None = None, company: str | None = None, use_llm: bool = True) -> dict[str, Any]:
    """Macro Agent 실행.

    원천 CSV 입력은 data/_global_common/macro, data/반도체/_sector_common/macro,
    data/반도체/<회사명>/macro/intake를 함께 사용한다.
    결과는 company_dir이 있으면 data/<field>/<company>/macro에 저장한다.
    """
    print("=" * 60)
    print("📊 Macro Agent 실행 시작")
    print("=" * 60)

    slug = company_dir_from_name(company_dir or company or "macro")
    input_dir = macro_common_dir(create=True)
    run_date = datetime.now().strftime("%Y%m%d") if date == "latest" else date
    effective_cutoff = _resolve_macro_cutoff(cutoff)

    if company_dir or company:
        output_dir = company_agent_dir(slug, "macro", create=True)
        os.environ["MACRO_COMPANY_DIR"] = slug
        os.environ["MACRO_COMPANY_NAME"] = str(company or slug)
    else:
        output_dir = macro_common_dir(create=True) / "analysis"
        output_dir.mkdir(parents=True, exist_ok=True)

    field = os.getenv("ALPHAPROVE_DATA_FIELD") or os.getenv("FIELD") or "반도체"
    company_path = output_dir.parent if (company_dir or company) else output_dir
    input_context = build_agent_input_manifest_context(
        company_path=company_path,
        company_dir=slug,
        company_name=str(company or slug),
        field=field,
    )

    print(f"📁 입력 데이터 위치: {input_dir}")
    print(f"📁 결과 저장 위치: {output_dir}")
    print(f"[Macro Agent] input manifests: {input_context.get('input_manifest_count')}")
    print(f"[Macro Agent] macro_csv_inputs: {len(input_context.get('macro_csv_inputs') or {})}")
    print(f"📅 분석 기준일: {run_date}")
    if effective_cutoff:
        print(f"📅 Macro cutoff(exclusive): {effective_cutoff}")

    if not _env_bool("MACRO_AGENT_LEGACY_FULL_SCORER", False):
        print("[Macro Agent] latest bridge fast-safe mode 사용")
        print("              legacy full scorer가 필요하면 $env:MACRO_AGENT_LEGACY_FULL_SCORER='1' 설정")
        return _run_lightweight_macro_agent(
            slug=slug,
            company_value=str(company or slug),
            run_date=run_date,
            output_dir=output_dir,
            input_context=input_context,
        )

    print("\n[1/6] 데이터 로드 중...")
    try:
        raw_data = load_macro_data(input_dir=input_dir, date=date, cutoff=effective_cutoff)
    except ValueError as exc:
        if "CSV 파일이 없습니다" not in str(exc) and "raw CSV" not in str(exc):
            raise
        print(f"⚠️ Macro raw CSV 로드 실패: {exc}")
        _run_macro_intake_once_if_missing(input_dir)
        raw_data = load_macro_data(input_dir=input_dir, date=date, cutoff=effective_cutoff)

    print("[2/6] 데이터 전처리 중...")
    clean_data = preprocess_macro_data(raw_data)

    print("[3/6] 매크로 Feature 생성 중...")
    feature_data = build_macro_features(clean_data)

    print("[4/6] 매크로 점수 계산 중...")
    score_result = calculate_macro_score(feature_data, company_dir=slug, company=company)

    if use_llm:
        try:
            llm_result = analyze_with_llm(score_result)
            print("LLM RESULT:", llm_result)
            score_result["llm_analysis"] = llm_result
        except Exception as exc:
            print(f"⚠️ Macro LLM 보조 분석 실패 → rule-based 결과만 사용: {exc}")
            score_result["llm_analysis"] = {
                "llm_summary": "LLM 보조 분석 실패로 rule-based macro score만 사용했습니다.",
                "macro_interpretation": "",
                "key_risks": [],
                "watch_points": [],
            }

    print("[5/6] Macro environment signal 및 domain_label 산출 중...")
    decision_result = make_decision(score_result)

    # 기존 결과 삭제
    for pattern in [
        "macro_signal_*.json",
        "macro_signal_*.csv",
        "macro_report_*.md",
    ]:
        for old_file in output_dir.glob(pattern):
            try:
                old_file.unlink()
                print(f"🗑️ 삭제: {old_file.name}")
            except Exception as e:
                print(f"⚠️ 삭제 실패: {e}")

    print("[6/6] 리포트 저장 중...")
    json_path = output_dir / f"macro_signal_{run_date}.json"
    csv_path = output_dir / f"macro_signal_{run_date}.csv"
    report_path = output_dir / f"macro_report_{run_date}.md"

    save_json_report(decision_result, json_path)
    save_csv_report(decision_result, csv_path)
    save_markdown_report(decision_result, report_path)

    evidences = _build_macro_evidences(score_result, run_date)
    claims = _build_macro_claims(decision_result.get("reasons", []) or [], evidences)
    opinion = _signal_to_opinion(decision_result.get("signal"))

    llm_result = (decision_result.get("details", {}).get("llm_analysis") or {})
    coverage_ratio = decision_result.get("coverage_ratio", 1.0)
    domain_label = _signal_to_domain_label(decision_result.get("signal"), coverage_ratio)
    domain_signal = _domain_signal(decision_result.get("confidence", 0.5), coverage_ratio)

    # watch_points: 구조화 객체 또는 문자열 리스트 모두 지원
    raw_watch = llm_result.get("watch_points") or []
    if raw_watch and isinstance(raw_watch[0], dict):
        watch_points_text = [
            f"{wp.get('indicator', '')}: {wp.get('current', '')} (기준: {wp.get('threshold', '')})"
            for wp in raw_watch
        ]
    else:
        watch_points_text = [str(wp) for wp in raw_watch]

    # macro_chair_summary: Chair가 바로 쓸 수 있는 구조화 요약
    macro_chair_summary = {
        "signal": decision_result.get("signal"),
        "score": decision_result.get("score"),
        "confidence": decision_result.get("confidence"),
        "coverage_ratio": coverage_ratio,
        "one_liner": decision_result.get("summary", ""),
        "sector_impact": llm_result.get("sector_impact", ""),
        "key_risks": llm_result.get("key_risks") or [],
        "watch_points": watch_points_text,
        "evidence_links": llm_result.get("evidence_links") or [],
        "macro_numeric_criteria": decision_result.get("details", {}).get("macro_numeric_criteria", {}),
        "company_macro_sensitivity": decision_result.get("details", {}).get("기업별_macro_민감도", {}),
        "prompt_version": MACRO_PROMPT_VERSION,
        "is_final_decision": False,
        "final_decision_owner": "Auditor Step 3~4 and Chair",
    }

    packet = {
        "agent": "macro",
        "agent_display_name": "Macro Agent",
        "prompt_version": MACRO_PROMPT_VERSION,
        "company_name": company or slug,
        "company": company or slug,
        "opinion": opinion,
        "is_final_decision": False,
        "final_decision_owner": "Auditor Step 3~4 and Chair",
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "confidence": decision_result.get("confidence", 0.5),
        "summary": decision_result.get("summary", ""),
        "key_points": [c.get("text", "") for c in claims[:3]],
        "risks": llm_result.get("key_risks", []),
        "affiliate_implications": llm_result.get("affiliate_implications") or {
            "bank": [],
            "capital": [],
            "asset_management": [],
            "investment": [],
            "holding_company": [],
        },
        "claims": claims,
        "evidences": evidences,
        "evidence": evidences,
        "macro_chair_summary": macro_chair_summary,
        "raw_payload": decision_result,
        "output_files": {
            "macro_signal_json": rel_project_path(json_path),
            "macro_signal_csv": rel_project_path(csv_path),
            "macro_report_md": rel_project_path(report_path),
        },
        "agent_input_manifest_context": input_context,
        "macro_csv_input_context": _build_macro_csv_input_context(input_context.get("macro_csv_inputs") or {}),
        "decision_label_scope": "macro_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair",
    }

    # JB 심사용 산출물에는 BUY/HOLD/SELL 투자추천형 레거시 라벨을 남기지 않는다.
    raw = packet.get("raw_payload") or {}
    if str(raw.get("signal") or "").upper() in {"BUY", "HOLD", "SELL"}:
        raw["legacy_stock_signal_removed"] = raw.get("signal")
        raw["signal"] = "REVIEW_REQUEST"
    raw["domain_label"] = domain_label
    raw["domain_signal"] = domain_signal
    raw["is_final_decision"] = False
    raw["final_decision_owner"] = "Auditor Step 3~4 and Chair"
    raw["prompt_version"] = MACRO_PROMPT_VERSION
    packet = finalize_agent_output(packet, agent_name="macro", company_name=company or slug)
    if company_dir or company:
        packet.setdefault("output_files", {}).update(_save_standard_packet(slug, packet))
        packet.setdefault("output_files", {}).update(_save_latest_agent_outputs(slug, packet, run_date=run_date, input_context=input_context))

    print("\n✅ Macro Agent 실행 완료")
    print(f"판단 결과: {decision_result.get('signal')} / opinion={opinion}")
    print(f"점수: {decision_result.get('score')}")
    print(f"JSON: {json_path}")
    print(f"CSV: {csv_path}")
    print(f"REPORT: {report_path}")
    return packet


if __name__ == "__main__":
    run()