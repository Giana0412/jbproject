# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    from common.data_paths import (
        DATA_DIR,
        DEFAULT_FIELD,
        KNOWN_COMPANY_DIR_TO_NAME,
        company_agent_dir,
        company_name,
        company_slug,
        decode_escaped_unicode,
        normalize_field_name,
        safe_name,
        rel_project_path,
    )
except Exception:  # pragma: no cover - isolated execution fallback
    DATA_DIR = Path.cwd() / "data"
    DEFAULT_FIELD = "반도체"
    KNOWN_COMPANY_DIR_TO_NAME: dict[str, str] = {}

    def decode_escaped_unicode(value: Any) -> str:
        text = str(value or "")
        return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), text)

    def safe_name(value: Any, default: str = "output") -> str:
        text = decode_escaped_unicode(value).strip().strip('"').strip("'")
        text = re.sub(r'[\\/:*?"<>|]+', "_", text)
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

LABEL_TO_SIGNAL = {
    "positive": 0.55,
    "neutral": 0.15,
    "caution": -0.45,
    "critical": -0.90,
    "insufficient": 0.0,
}

CORE_CHECKS = [
    "adv_20d_krw",
    "adv_60d_krw",
    "latest_market_cap_krw",
    "turnover_20d",
    "spread_proxy",
    "position_capacity",
    "liquidity_absorption",
    "amihud_illiquidity_proxy",
    "zero_return_liquidity",
    "zero_volume_liquidity",
    "liu_liquidity_measure",
    "liquidity_stress",
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _today() -> str:
    return _now()[:10]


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


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _to_float(value: Any, default: float | None = None) -> float | None:
    if value is None or value == "":
        return default
    try:
        result = float(value)
    except Exception:
        return default
    if math.isnan(result) or math.isinf(result):
        return default
    return result


def _to_int(value: Any, default: int | None = None) -> int | None:
    f = _to_float(value)
    if f is None:
        return default
    try:
        return int(f)
    except Exception:
        return default


def _round(value: Any, digits: int = 4) -> float | None:
    f = _to_float(value)
    if f is None:
        return None
    return round(f, digits)


def _money(value: Any) -> str:
    f = _to_float(value)
    if f is None:
        return "확인 필요"
    if abs(f) >= 1_0000_0000:
        return f"{f / 1_0000_0000:,.1f}억원"
    if abs(f) >= 1_0000:
        return f"{f / 1_0000:,.1f}만원"
    return f"{f:,.0f}원"


def _percent(value: Any, digits: int = 1) -> str:
    f = _to_float(value)
    if f is None:
        return "확인 필요"
    return f"{f * 100:.{digits}f}%"


def _shorten(text: Any, limit: int = 240) -> str:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(value) <= limit:
        return value
    return value[: max(0, limit - 1)].rstrip() + "…"


def _field_folder_candidates(field: str) -> list[str]:
    normalized = safe_name(normalize_field_name(field or DEFAULT_FIELD_VALUE, DEFAULT_FIELD_VALUE), DEFAULT_FIELD_VALUE)
    values = [normalized, _escape_unicode_folder(normalized), str(field or ""), _escape_unicode_folder(field or "")]
    out: list[str] = []
    for v in values:
        if v and v not in out:
            out.append(v)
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


def _company_match_tokens(company_dir: str, company: str) -> set[str]:
    tokens = {
        str(company_dir or "").strip(),
        str(company or "").strip(),
        company_slug(company_dir),
        company_slug(company),
        company_name(company_dir),
        company_name(company),
        KNOWN_COMPANY_DIR_TO_NAME.get(company_dir, ""),
    }
    return {decode_escaped_unicode(x).strip() for x in tokens if x and str(x).strip()}


def infer_intake_manifest_path(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD_VALUE,
    input_manifest: str | None = None,
) -> Path:
    """Find the Liquidity Intake manifest for a company.

    Handles canonical Korean folders, legacy slug folders, and #Uxxxx escaped
    folders that appear in zip-extracted artifacts.
    """

    candidates: list[Path] = []
    if input_manifest:
        raw = Path(input_manifest)
        candidates.append(raw)
        if not raw.is_absolute():
            candidates.append(Path.cwd() / raw)

    try:
        candidates.append(company_agent_dir(company_dir, AGENT_NAME, create=False) / "intake" / "liquidity_intake_manifest.json")
        candidates.append(company_agent_dir(company, AGENT_NAME, create=False) / "intake" / "liquidity_intake_manifest.json")
    except Exception:
        pass

    for field_folder in _field_folder_candidates(field):
        for company_folder in _company_folder_candidates(company_dir, company):
            candidates.append(DATA_DIR / field_folder / company_folder / AGENT_NAME / "intake" / "liquidity_intake_manifest.json")

    wanted = _company_match_tokens(company_dir, company)
    for path in DATA_DIR.rglob("liquidity/intake/liquidity_intake_manifest.json"):
        if path in candidates:
            continue
        try:
            payload = _read_json(path)
            keys = {
                str(payload.get("company_dir") or "").strip(),
                str(payload.get("company") or "").strip(),
                str(payload.get("ticker") or "").strip(),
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
        "Liquidity Intake manifest를 찾지 못했습니다. 먼저 liquidity-intake를 실행하거나 --input-manifest를 지정하세요. "
        f"company_dir={company_dir}, company={company}, field={field}"
    )


def _read_csv_rows(path: Path) -> list[dict[str, Any]]:
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            with path.open(encoding=enc, newline="") as f:
                return list(csv.DictReader(f))
        except UnicodeDecodeError:
            continue
    with path.open(encoding="utf-8", errors="replace", newline="") as f:
        return list(csv.DictReader(f))


def infer_universe_rank_path(*, field: str = DEFAULT_FIELD_VALUE, input_rank: str | None = None) -> Path | None:
    candidates: list[Path] = []
    if input_rank:
        raw = Path(input_rank)
        candidates.append(raw)
        if not raw.is_absolute():
            candidates.append(Path.cwd() / raw)
    for field_folder in _field_folder_candidates(field):
        candidates.append(DATA_DIR / field_folder / "_sector_common" / "liquidity" / "liquidity_universe_rank.csv")
        candidates.append(DATA_DIR / field_folder / "_sector_common" / "liquidity" / "liquidity_universe_rank.json")

    for candidate in candidates:
        try:
            if candidate.exists():
                return candidate
        except Exception:
            continue
    return None


def load_universe_rank_row(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD_VALUE,
    input_rank: str | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    path = infer_universe_rank_path(field=field, input_rank=input_rank)
    if not path:
        return None, None

    wanted = _company_match_tokens(company_dir, company)
    rows: list[dict[str, Any]] = []
    if path.suffix.lower() == ".csv":
        rows = _read_csv_rows(path)
    else:
        payload = _read_json(path)
        rows = payload.get("rows") if isinstance(payload.get("rows"), list) else []

    for row in rows:
        keys = {
            str(row.get("company_dir") or "").strip(),
            str(row.get("company") or "").strip(),
            str(row.get("ticker") or "").strip(),
        }
        if wanted & {k for k in keys if k}:
            return row, rel_project_path(path)
    return None, rel_project_path(path)


def _metric(name: str, value: Any, unit: str, period: str, formula: str, source_refs: list[str], interpretation: str, missing: bool | None = None) -> dict[str, Any]:
    if missing is None:
        missing = value is None or value == {} or value == []
    return {
        "name": name,
        "value": value,
        "unit": unit,
        "period": period,
        "formula": formula,
        "source_refs": source_refs,
        "missing": bool(missing),
        "interpretation": interpretation,
    }



# -----------------------------------------------------------------------------
# Latest Intake Manifest / output_files bridge
# -----------------------------------------------------------------------------
# 공통 Agent 원칙:
# - 각 intake의 ``*_manifest.json``을 먼저 읽는다.
# - manifest 내부 ``output_files``가 있으면 JSON/CSV/MD를 함께 evidence input으로 인식한다.
# - ``output_files``가 없으면 manifest 주변 intake 폴더 파일을 보수적으로 추론한다.
# - Liquidity Agent는 최신 ``normalized.metrics`` 구조와 legacy nested 구조를 모두 지원한다.
# -----------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _to_project_path(value: Any) -> Path | None:
    if value is None:
        return None
    text = str(value).strip().strip('"').strip("'")
    if not text:
        return None
    text = text.replace("\\", "/")
    # Windows absolute path such as C:/Agent_6.9/data/...
    marker = "/data/"
    if marker in text:
        text = "data/" + text.split(marker, 1)[1]
    elif text.startswith("data/"):
        pass
    p = Path(text)
    if p.is_absolute():
        return p
    return (_PROJECT_ROOT / p).resolve()


def _rel_path(path: Path | None) -> str:
    if path is None:
        return ""
    try:
        return str(path.resolve().relative_to(_PROJECT_ROOT)).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _read_json_safe(path: Path) -> dict[str, Any]:
    try:
        obj = _read_json(path)
        if isinstance(obj, dict):
            return obj
        if isinstance(obj, list):
            return {"_json_type": "list", "row_count": len(obj), "sample_rows": obj[:5]}
        return {"_json_type": type(obj).__name__, "value": obj}
    except Exception:
        return {}


def _metrics_csv_to_dict(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists():
        return {}
    rows = _read_csv_rows(path)
    out: dict[str, Any] = {}
    for row in rows:
        key = str(row.get("metric") or row.get("name") or row.get("key") or "").strip()
        if not key:
            continue
        value = row.get("value")
        f = _to_float(value)
        out[key] = f if f is not None else value
    return out


def _csv_preview(path: Path | None, *, max_rows: int = 5) -> dict[str, Any]:
    if not path or not path.exists():
        return {}
    try:
        rows = _read_csv_rows(path)
        columns = list(rows[0].keys()) if rows else []
        return {
            "kind": "csv",
            "path": _rel_path(path),
            "rows": len(rows),
            "columns": columns[:80],
            "sample_rows": rows[:max_rows],
        }
    except Exception as exc:
        return {"kind": "csv", "path": _rel_path(path), "read_error": str(exc)[:240]}


def _file_preview(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists() or not path.is_file():
        return {}
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _csv_preview(path)
    if suffix == ".json":
        obj = _read_json_safe(path)
        return {
            "kind": "json",
            "path": _rel_path(path),
            "top_level_keys": list(obj.keys())[:80],
            "summary": {k: obj.get(k) for k in list(obj.keys())[:14] if k != "output_files"},
        }
    if suffix in {".md", ".txt"}:
        try:
            body = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            body = path.read_text(encoding="cp949", errors="ignore")
        except Exception as exc:
            body = f"READ_ERROR: {exc}"
        return {"kind": "text", "path": _rel_path(path), "snippet": body[:1400]}
    return {"kind": suffix.lstrip(".") or "file", "path": _rel_path(path), "size_bytes": path.stat().st_size if path.exists() else None}


def _manifest_output_file_paths(manifest_path: Path, manifest: Mapping[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    output_files = manifest.get("output_files")
    if isinstance(output_files, dict):
        for key, value in output_files.items():
            p = _to_project_path(value)
            if p and p.exists() and p.is_file():
                out[str(key)] = _rel_path(p)
    if out:
        return out

    search_dirs = [manifest_path.parent]
    if manifest_path.parent.name == "intake":
        search_dirs.append(manifest_path.parent.parent)
    seen: set[str] = set()
    for root in search_dirs:
        if not root.exists():
            continue
        for p in sorted(root.glob("*")):
            if not p.is_file() or p.suffix.lower() not in {".csv", ".json", ".md", ".txt", ".xlsx"}:
                continue
            rp = _rel_path(p)
            if rp in seen:
                continue
            seen.add(rp)
            key = p.stem
            base = key
            i = 2
            while key in out:
                key = f"{base}_{i}"
                i += 1
            out[key] = rp
    return out


def build_agent_input_manifest_context(*, company_path: Path, company_dir: str, company_name: str, field: str = DEFAULT_FIELD_VALUE) -> dict[str, Any]:
    manifests = sorted(company_path.rglob("*manifest.json")) if company_path.exists() else []
    manifests = [p for p in manifests if not p.name.endswith("_agent_manifest.json")]
    context_items: list[dict[str, Any]] = []
    primary_files: dict[str, str] = {}
    for manifest_path in manifests:
        manifest = _read_json_safe(manifest_path)
        output_files = _manifest_output_file_paths(manifest_path, manifest)
        previews: dict[str, Any] = {}
        for key, rel in list(output_files.items())[:32]:
            p = _to_project_path(rel)
            if p and p.exists() and p.is_file():
                previews[key] = _file_preview(p)
        agent_name = str(manifest.get("agent") or manifest.get("intake") or (manifest_path.parent.parent.name if manifest_path.parent.name == "intake" else manifest_path.parent.name))
        item = {
            "agent": agent_name,
            "manifest_path": _rel_path(manifest_path),
            "status": manifest.get("status") or manifest.get("bundle_status") or manifest.get("collection_status"),
            "company": manifest.get("company") or company_name,
            "company_dir": manifest.get("company_dir") or company_dir,
            "created_at": manifest.get("created_at") or manifest.get("ended_at"),
            "output_files": output_files,
            "file_previews": previews,
        }
        context_items.append(item)
        is_liquidity = "liquidity" in manifest_path.as_posix().lower() or agent_name == "liquidity"
        if is_liquidity:
            for key, rel in output_files.items():
                low = (str(key) + " " + rel.replace("\\", "/").split("/")[-1]).lower()
                if "daily_ohlcv" in low or "ohlcv" in low:
                    primary_files.setdefault("daily_ohlcv_csv", rel)
                if "liquidity_metrics" in low or "metrics_csv" in low:
                    primary_files.setdefault("metrics_csv", rel)
                if "liquidity_raw" in low or "raw_json" in low:
                    primary_files.setdefault("raw_json", rel)
                if "liquidity_intake_manifest" in low or "manifest_json" in low:
                    primary_files.setdefault("manifest_json", rel)
    return {
        "bridge_version": "agent_manifest_output_files_bridge_v1.0",
        "field": normalize_field_name(field, DEFAULT_FIELD_VALUE),
        "company": company_name,
        "company_dir": company_dir,
        "company_root": _rel_path(company_path),
        "input_manifest_count": len(context_items),
        "liquidity_primary_files": primary_files,
        "intake_manifests": context_items,
        "policy": {
            "manifest_first": True,
            "read_output_files": True,
            "fallback_when_output_files_missing": "manifest_sibling_files_and_agent_folder_files",
            "no_final_approval_label": True,
        },
    }


def _liquidity_output_paths_from_manifest(manifest_path: Path, manifest: Mapping[str, Any]) -> dict[str, Path | None]:
    output_files = _manifest_output_file_paths(manifest_path, manifest)
    def find(*needles: str) -> Path | None:
        for key, rel in output_files.items():
            low = (str(key) + " " + rel.replace("\\", "/").split("/")[-1]).lower()
            if all(n.lower() in low for n in needles):
                p = _to_project_path(rel)
                if p and p.exists():
                    return p
        return None
    return {
        "metrics_csv": find("metrics"),
        "daily_ohlcv_csv": find("ohlcv") or find("daily"),
        "raw_json": find("raw"),
        "manifest_json": manifest_path,
    }


def build_liquidity_csv_input_context(manifest_path: Path, manifest: Mapping[str, Any]) -> dict[str, Any]:
    paths = _liquidity_output_paths_from_manifest(manifest_path, manifest)
    metrics_path = paths.get("metrics_csv")
    daily_path = paths.get("daily_ohlcv_csv")
    raw_path = paths.get("raw_json")
    metrics_map = _metrics_csv_to_dict(metrics_path)
    return {
        "csv_enrichment_version": "liquidity_agent_csv_input_bridge_v1.0",
        "csv_input_files": {
            "metrics_csv": _rel_path(metrics_path) if metrics_path else None,
            "daily_ohlcv_csv": _rel_path(daily_path) if daily_path else None,
            "raw_json": _rel_path(raw_path) if raw_path else None,
        },
        "mapped_values": {
            k: metrics_map.get(k)
            for k in [
                "daily_record_count", "latest_trade_date", "latest_close", "latest_volume",
                "latest_trading_value_krw", "adv_20d_krw", "adv_60d_krw", "adv_120d_krw",
                "turnover_20d", "hlc_spread_proxy_20d", "position_capacity_20d_krw",
                "position_capacity_60d_krw", "capacity_to_market_cap", "beta_1y",
                "amihud_20d", "zero_return_ratio_20d", "zero_volume_ratio_20d",
            ]
            if k in metrics_map
        },
        "file_previews": {
            "metrics_csv": _csv_preview(metrics_path),
            "daily_ohlcv_csv": _csv_preview(daily_path),
            "raw_json": _file_preview(raw_path),
        },
    }


def _derive_pressure_index(metrics: Mapping[str, Any]) -> float | None:
    pressure = _to_float(metrics.get("pressure_index") or metrics.get("liquidity_absorption_pressure_index"))
    if pressure is not None:
        return pressure
    vol = _to_float(metrics.get("volatility_60d") or metrics.get("volatility_20d"), 0.0) or 0.0
    spread = _to_float(metrics.get("hlc_spread_proxy_20d") or metrics.get("spread_proxy_20d"), 0.0) or 0.0
    cap_to_mcap = _to_float(metrics.get("capacity_to_market_cap") or metrics.get("capacity_to_market_cap_20d"), 0.0) or 0.0
    if vol == 0.0 and spread == 0.0 and cap_to_mcap == 0.0:
        return None
    derived = 45.0 + min(35.0, vol * 15.0) + min(20.0, spread * 100.0) - min(25.0, cap_to_mcap * 10000.0)
    return round(max(0.0, min(100.0, derived)), 4)


def _flatten_latest_liquidity_normalized(manifest: Mapping[str, Any]) -> dict[str, Any]:
    raw_norm = _as_dict(manifest.get("normalized"))
    metrics = dict(_as_dict(raw_norm.get("metrics")))
    # CSV output_files를 우선 evidence로 읽되, manifest 값이 있으면 manifest 값을 보존한다.
    try:
        manifest_path_text = _as_dict(manifest.get("output_files")).get("manifest_json")
        manifest_path = _to_project_path(manifest_path_text) if manifest_path_text else None
        if manifest_path and manifest_path.exists():
            paths = _liquidity_output_paths_from_manifest(manifest_path, manifest)
            csv_metrics = _metrics_csv_to_dict(paths.get("metrics_csv"))
            merged = dict(csv_metrics)
            merged.update(metrics)
            metrics = merged
    except Exception:
        pass

    if not metrics:
        return raw_norm

    dq = dict(_as_dict(raw_norm.get("data_quality")))
    if "finance_fallback_used" in dq and "trading_value_proxy_used" not in dq:
        dq["trading_value_proxy_used"] = bool(dq.get("finance_fallback_used"))
    dq.setdefault("daily_record_count", metrics.get("daily_record_count"))
    pressure_index = _derive_pressure_index(metrics)
    stress_ratio = None
    adv20 = _to_float(metrics.get("adv_20d_krw"))
    adv120 = _to_float(metrics.get("adv_120d_krw"))
    if adv20 is not None and adv120 not in (None, 0):
        stress_ratio = adv20 / adv120
    stress_level = "normal"
    stress_flag = False
    if stress_ratio is not None:
        if stress_ratio < 0.45:
            stress_level = "stress"; stress_flag = True
        elif stress_ratio < 0.75:
            stress_level = "watch"
    days_to_trade = None
    market_cap = _to_float(metrics.get("latest_market_cap_krw"))
    cap20 = _to_float(metrics.get("position_capacity_20d_krw"))
    if market_cap is not None and cap20 not in (None, 0):
        days_to_trade = (market_cap * 0.01) / cap20
    flat = dict(metrics)
    flat.update({
        "data_quality": dq,
        "market": manifest.get("market") or metrics.get("market"),
        "beta": metrics.get("beta") or metrics.get("beta_1y"),
        "trading_volume": {
            "latest_volume": metrics.get("latest_volume"),
            "avg_volume_20d": metrics.get("avg_volume_20d"),
            "avg_volume_60d": metrics.get("avg_volume_60d"),
        },
        "shares": {
            "latest_shares_outstanding": metrics.get("latest_shares_outstanding"),
            "latest_listed_shares": metrics.get("latest_shares_outstanding"),
        },
        "spread_proxy": {
            "20d": metrics.get("hlc_spread_proxy_20d") or metrics.get("spread_proxy_20d"),
            "60d": metrics.get("hlc_spread_proxy_60d") or metrics.get("spread_proxy_60d"),
            "120d": metrics.get("hlc_spread_proxy_120d") or metrics.get("spread_proxy_120d"),
        },
        "position_capacity": {
            "participation_rate": metrics.get("participation_rate"),
            "adv20_capacity_krw": metrics.get("position_capacity_20d_krw") or metrics.get("adv20_capacity_krw"),
            "adv60_capacity_krw": metrics.get("position_capacity_60d_krw") or metrics.get("adv60_capacity_krw"),
            "capacity_to_market_cap_20d": metrics.get("capacity_to_market_cap") or metrics.get("capacity_to_market_cap_20d"),
        },
        "liquidity_absorption": {
            "pressure_index": pressure_index,
            "days_to_trade_1pct_market_cap_at_adv20_limit": days_to_trade,
            "volatility_adjusted_capacity_20d_krw": metrics.get("volatility_adjusted_capacity_20d_krw") or metrics.get("position_capacity_20d_krw"),
        },
        "amihud_illiquidity_proxy": {
            "20d": metrics.get("amihud_20d"),
            "60d": metrics.get("amihud_60d"),
            "120d": metrics.get("amihud_120d"),
            "1y": metrics.get("amihud_1y") or metrics.get("amihud_20d"),
            "full_period": metrics.get("amihud_full_period") or metrics.get("amihud_1y") or metrics.get("amihud_20d"),
        },
        "zero_return_liquidity": {
            "zero_return_ratio_1y": metrics.get("zero_return_ratio_1y") if metrics.get("zero_return_ratio_1y") is not None else metrics.get("zero_return_ratio_20d"),
        },
        "zero_volume_liquidity": {
            "zero_volume_ratio_1y": metrics.get("zero_volume_ratio_1y") if metrics.get("zero_volume_ratio_1y") is not None else metrics.get("zero_volume_ratio_20d"),
        },
        "liu_liquidity_measure": {
            "liu_liquidity_measure_1y": metrics.get("liu_liquidity_measure_1y"),
        },
        "liquidity_stress": {
            "stress_flag": stress_flag,
            "stress_level": stress_level,
            "adv20_to_adv120_ratio": stress_ratio,
        },
    })
    return flat


def _get_norm(manifest: Mapping[str, Any]) -> dict[str, Any]:
    return _flatten_latest_liquidity_normalized(manifest)


def _core_values(manifest: Mapping[str, Any]) -> dict[str, Any]:
    n = _get_norm(manifest)
    tv = _as_dict(n.get("trading_volume"))
    shares = _as_dict(n.get("shares"))
    spread = _as_dict(n.get("spread_proxy"))
    capacity = _as_dict(n.get("position_capacity"))
    absorption = _as_dict(n.get("liquidity_absorption"))
    amihud = _as_dict(n.get("amihud_illiquidity_proxy"))
    zero_return = _as_dict(n.get("zero_return_liquidity"))
    zero_volume = _as_dict(n.get("zero_volume_liquidity"))
    liu = _as_dict(n.get("liu_liquidity_measure"))
    stress = _as_dict(n.get("liquidity_stress"))
    return {
        "adv20": n.get("adv_20d_krw"),
        "adv60": n.get("adv_60d_krw"),
        "market_cap": n.get("latest_market_cap_krw"),
        "turnover20": n.get("turnover_20d"),
        "beta": n.get("beta") or n.get("beta_1y"),
        "market": n.get("market") or manifest.get("market"),
        "ticker": manifest.get("ticker"),
        "latest_volume": tv.get("latest_volume") or n.get("latest_volume"),
        "avg_volume20": tv.get("avg_volume_20d") or n.get("avg_volume_20d"),
        "avg_volume60": tv.get("avg_volume_60d") or n.get("avg_volume_60d"),
        "shares_outstanding": shares.get("latest_shares_outstanding") or shares.get("latest_listed_shares") or n.get("latest_shares_outstanding"),
        "spread20": spread.get("20d") or n.get("hlc_spread_proxy_20d"),
        "spread60": spread.get("60d") or n.get("hlc_spread_proxy_60d"),
        "spread120": spread.get("120d") or n.get("hlc_spread_proxy_120d"),
        "cap20": capacity.get("adv20_capacity_krw") or n.get("position_capacity_20d_krw") or n.get("position_capacity_krw"),
        "cap60": capacity.get("adv60_capacity_krw") or n.get("position_capacity_60d_krw"),
        "cap_to_mcap20": capacity.get("capacity_to_market_cap_20d") or n.get("capacity_to_market_cap"),
        "pressure": absorption.get("pressure_index") or n.get("pressure_index"),
        "days_to_trade_1pct": absorption.get("days_to_trade_1pct_market_cap_at_adv20_limit"),
        "vol_adj_cap20": absorption.get("volatility_adjusted_capacity_20d_krw"),
        "amihud20": amihud.get("20d") or n.get("amihud_20d"),
        "amihud60": amihud.get("60d") or n.get("amihud_60d"),
        "amihud120": amihud.get("120d") or n.get("amihud_120d"),
        "amihud1y": amihud.get("1y") or n.get("amihud_1y") or n.get("amihud_20d"),
        "amihud_full": amihud.get("full_period") or n.get("amihud_full_period"),
        "zero_return_ratio_1y": zero_return.get("zero_return_ratio_1y") or n.get("zero_return_ratio_1y") or n.get("zero_return_ratio_20d"),
        "zero_volume_ratio_1y": zero_volume.get("zero_volume_ratio_1y") or n.get("zero_volume_ratio_1y") or n.get("zero_volume_ratio_20d"),
        "liu_1y": liu.get("liu_liquidity_measure_1y") or n.get("liu_liquidity_measure_1y"),
        "stress_flag": stress.get("stress_flag"),
        "stress_level": stress.get("stress_level"),
        "stress_ratio": stress.get("adv20_to_adv120_ratio"),
        "data_quality": _as_dict(n.get("data_quality")),
    }

def _rank_values(rank_row: Mapping[str, Any] | None) -> dict[str, Any]:
    r = _as_dict(rank_row)
    return {
        "liquidity_composite_rank": r.get("liquidity_composite_rank"),
        "liquidity_composite_percentile": r.get("liquidity_composite_percentile"),
        "adv_20d_krw_percentile": r.get("adv_20d_krw_percentile"),
        "position_capacity_20d_krw_percentile": r.get("position_capacity_20d_krw_percentile"),
        "amihud_illiquidity_1y_quality_percentile": r.get("amihud_illiquidity_1y_quality_percentile"),
        "zero_return_ratio_1y_quality_percentile": r.get("zero_return_ratio_1y_quality_percentile"),
        "zero_volume_ratio_1y_quality_percentile": r.get("zero_volume_ratio_1y_quality_percentile"),
        "liu_liquidity_measure_1y_quality_percentile": r.get("liu_liquidity_measure_1y_quality_percentile"),
        "liquidity_absorption_pressure_index_quality_percentile": r.get("liquidity_absorption_pressure_index_quality_percentile"),
    }


def _score_from_values(core: Mapping[str, Any], rank: Mapping[str, Any]) -> tuple[str, float, dict[str, Any], list[str], list[str], list[str], list[str]]:
    q = _as_dict(core.get("data_quality"))
    missing_critical: list[str] = []
    for key in ["adv20", "adv60", "market_cap", "cap20", "pressure"]:
        if _to_float(core.get(key)) is None:
            missing_critical.append(key)

    status_ok = True
    # status is checked by caller via core data only; missing critical is enough here.
    if missing_critical:
        return (
            "insufficient",
            0.0,
            {"coverage_score": 0.0, "reason": "missing_critical_metrics", "missing_critical": missing_critical},
            [],
            ["Liquidity Intake 핵심 수치가 부족하여 유동성 판단을 확정할 수 없습니다."],
            ["liquidity-intake를 재실행하고 ADV, 편입한도, 유동성 소화 지표를 확인해야 합니다."],
            missing_critical,
        )

    composite = _to_float(rank.get("liquidity_composite_percentile"))
    adv_pct = _to_float(rank.get("adv_20d_krw_percentile"))
    cap_pct = _to_float(rank.get("position_capacity_20d_krw_percentile"))
    pressure_quality_pct = _to_float(rank.get("liquidity_absorption_pressure_index_quality_percentile"))

    score_parts: list[float] = []
    if composite is not None:
        score_parts.append(composite)
    if adv_pct is not None:
        score_parts.append(adv_pct)
    if cap_pct is not None:
        score_parts.append(cap_pct)
    if pressure_quality_pct is not None:
        score_parts.append(pressure_quality_pct)

    if score_parts:
        score = sum(score_parts) / len(score_parts)
    else:
        # Fallback without universe rank: absolute/rule-based neutral score.
        score = 0.55

    pressure = _to_float(core.get("pressure"))
    days_to_trade = _to_float(core.get("days_to_trade_1pct"))
    cap_to_mcap = _to_float(core.get("cap_to_mcap20"))
    zero_volume = _to_float(core.get("zero_volume_ratio_1y"), 0.0) or 0.0
    zero_return = _to_float(core.get("zero_return_ratio_1y"), 0.0) or 0.0
    stress_flag = core.get("stress_flag")
    stress_level = str(core.get("stress_level") or "").lower()

    risks: list[str] = []
    findings: list[str] = []
    conditions: list[str] = []
    followups: list[str] = []

    if pressure is not None:
        if pressure >= 80:
            score -= 0.20
            risks.append(f"유동성 소화 압력지수 {pressure:.2f}로 대량 편입 시 가격충격 부담이 큽니다.")
            conditions.append("편입 비중 제한 및 분할 매수 조건 필요")
        elif pressure >= 50:
            score -= 0.10
            risks.append(f"유동성 소화 압력지수 {pressure:.2f}로 단기 편입 부담을 점검해야 합니다.")
            conditions.append("거래대금 대비 참여율 한도 재확인")
        else:
            findings.append(f"유동성 소화 압력지수 {pressure:.2f}로 과도한 압력 신호는 제한적입니다.")

    if stress_flag is True or stress_level == "stress":
        score -= 0.20
        risks.append("최근 ADV가 장기 ADV 대비 급감한 liquidity stress 신호가 있습니다.")
        conditions.append("최근 거래대금 급감 원인 및 리밸런싱 한도 점검 필요")
    elif stress_level == "watch":
        score -= 0.08
        risks.append("최근 ADV가 장기 평균 대비 약화된 watch 구간입니다.")

    if zero_volume >= 0.05:
        score -= 0.15
        risks.append(f"1년 zero-volume 비율이 {_percent(zero_volume)}로 거래 부재 리스크가 있습니다.")
    if zero_return >= 0.20:
        score -= 0.10
        risks.append(f"1년 zero-return 비율이 {_percent(zero_return)}로 비유동성/거래비용 proxy가 높습니다.")
    if days_to_trade is not None and days_to_trade > 20:
        score -= 0.10
        risks.append(f"시총 1% 편입을 5% 참여율로 소화하는 데 약 {days_to_trade:.1f}거래일이 필요합니다.")
    if cap_to_mcap is not None and cap_to_mcap < 0.0005:
        score -= 0.10
        risks.append(f"20일 ADV 기반 편입 가능 금액이 시가총액 대비 {_percent(cap_to_mcap, 3)}로 낮습니다.")

    if q.get("trading_value_proxy_used") is True:
        followups.append("거래대금은 close × volume proxy로 계산되었으므로 공식 KRX 거래대금 컬럼 확보 시 재검증 권장")

    score = max(0.0, min(1.0, score))
    if score >= 0.75 and not risks:
        label = "positive"
    elif score >= 0.55:
        label = "neutral"
    elif score >= 0.25:
        label = "caution"
    else:
        label = "critical"

    signal = round((score - 0.5) * 2, 4)
    if label == "positive":
        signal = max(signal, LABEL_TO_SIGNAL["positive"])
    elif label == "neutral":
        signal = max(min(signal, 0.35), 0.05)
    elif label == "caution":
        signal = min(signal, LABEL_TO_SIGNAL["caution"])
    elif label == "critical":
        signal = min(signal, LABEL_TO_SIGNAL["critical"])

    components = {
        "liquidity_score": round(score, 4),
        "composite_percentile": _round(composite, 4),
        "adv_percentile": _round(adv_pct, 4),
        "capacity_percentile": _round(cap_pct, 4),
        "pressure_quality_percentile": _round(pressure_quality_pct, 4),
        "pressure_index": _round(pressure, 4),
        "days_to_trade_1pct_market_cap": _round(days_to_trade, 4),
        "zero_volume_ratio_1y": _round(zero_volume, 6),
        "zero_return_ratio_1y": _round(zero_return, 6),
        "stress_level": core.get("stress_level"),
        "trading_value_proxy_used": q.get("trading_value_proxy_used"),
    }

    if not findings:
        findings.append("Liquidity Intake와 universe rank 기반 유동성 지표가 Agent packet으로 변환되었습니다.")
    if not conditions:
        conditions.append("편입 가능 시에도 내부 participation_rate와 거래비용 한도 내 분할 편입 검토")
    return label, signal, components, findings, risks, followups, missing_critical


def _build_metric_snapshots(manifest: Mapping[str, Any], rank_row: Mapping[str, Any] | None, rank_source: str | None) -> list[dict[str, Any]]:
    n = _get_norm(manifest)
    core = _core_values(manifest)
    rank = _rank_values(rank_row)
    source_refs = ["liquidity_intake_manifest"]
    rank_refs = ["liquidity_universe_rank"] if rank_row else []

    return [
        _metric(
            "liquidity_depth",
            {
                "adv_20d_krw": core.get("adv20"),
                "adv_60d_krw": core.get("adv60"),
                "latest_volume": core.get("latest_volume"),
                "avg_volume_20d": core.get("avg_volume20"),
                "avg_volume_60d": core.get("avg_volume60"),
                "turnover_20d": core.get("turnover20"),
            },
            "KRW/shares/ratio",
            "latest_20d_60d",
            "ADV20, ADV60, avg_volume, turnover_20d",
            source_refs,
            "거래대금·거래량·회전율 기반 시장 진입/청산 가능성",
        ),
        _metric(
            "market_accessibility",
            {
                "latest_market_cap_krw": core.get("market_cap"),
                "market": core.get("market"),
                "ticker": core.get("ticker"),
                "latest_shares_outstanding": core.get("shares_outstanding"),
                "beta": core.get("beta"),
            },
            "KRW/shares/text",
            "latest",
            "market_cap, listed_shares, market, ticker, beta",
            source_refs,
            "상장시장·시가총액·상장주식수 기반 편입 가능성",
        ),
        _metric(
            "spread_cost_proxy",
            {
                "spread_proxy_20d": core.get("spread20"),
                "spread_proxy_60d": core.get("spread60"),
                "spread_proxy_120d": core.get("spread120"),
            },
            "ratio",
            "20d/60d/120d",
            "mean((high-low)/close)",
            source_refs,
            "값이 클수록 일중 가격폭과 체결비용 proxy가 높음",
        ),
        _metric(
            "position_capacity",
            {
                "participation_rate": _as_dict(n.get("position_capacity")).get("participation_rate"),
                "adv20_capacity_krw": core.get("cap20"),
                "adv60_capacity_krw": core.get("cap60"),
                "capacity_to_market_cap_20d": core.get("cap_to_mcap20"),
            },
            "KRW/ratio",
            "20d/60d",
            "ADV × participation_rate",
            source_refs,
            "내부 참여율 기준 편입 가능 금액과 시총 대비 비중",
        ),
        _metric(
            "liquidity_absorption",
            {
                "volatility_adjusted_capacity_20d_krw": core.get("vol_adj_cap20"),
                "days_to_trade_1pct_market_cap_at_adv20_limit": core.get("days_to_trade_1pct"),
                "pressure_index": core.get("pressure"),
            },
            "KRW/days/index",
            "latest_20d_60d",
            "volatility_adjusted_capacity, days_to_trade_1pct_market_cap, pressure_index",
            source_refs,
            "거래대금·변동성·스프레드 기반 유동성 소화 가능성",
        ),
        _metric(
            "literature_liquidity",
            {
                "zero_return_ratio_1y": core.get("zero_return_ratio_1y"),
                "zero_volume_ratio_1y": core.get("zero_volume_ratio_1y"),
                "liu_liquidity_measure_1y": core.get("liu_1y"),
                "amihud_illiquidity_120d": core.get("amihud120"),
                "amihud_illiquidity_1y": core.get("amihud1y"),
                "amihud_illiquidity_full_period": core.get("amihud_full"),
                "liquidity_stress_flag": core.get("stress_flag"),
                "liquidity_stress_level": core.get("stress_level"),
                "liquidity_stress_adv20_to_adv120_ratio": core.get("stress_ratio"),
            },
            "ratio/index",
            "1y/full_period",
            "zero-return, zero-volume, Liu-style, Amihud, liquidity stress",
            source_refs,
            "논문 기반 비유동성·거래부재·stress proxy",
        ),
        _metric(
            "universe_rank",
            {**rank, "rank_source": rank_source},
            "rank/percentile",
            "cross_section_latest",
            "universe-level percentile/rank",
            rank_refs,
            "후보군 내 상대적 편입 용이성",
            missing=rank_row is None,
        ),
    ]


def _build_claims(core: Mapping[str, Any], rank: Mapping[str, Any]) -> list[dict[str, Any]]:
    claims: list[dict[str, Any]] = []
    evidences = ["liquidity.ev.intake_manifest"]
    if rank:
        evidences.append("liquidity.ev.universe_rank")

    if _to_float(core.get("adv20")) is not None:
        claims.append({
            "claim_id": "liquidity.cl.adv20",
            "text": f"20일 평균 거래대금은 {_money(core.get('adv20'))}입니다.",
            "metric_name": "adv_20d_krw",
            "value": core.get("adv20"),
            "unit": "KRW",
            "period": "latest_20_trading_days",
            "formula": "mean(trading_value, 20d)",
            "evidence_ids": ["liquidity.ev.intake_manifest"],
        })
    if _to_float(core.get("cap20")) is not None:
        claims.append({
            "claim_id": "liquidity.cl.position_capacity",
            "text": f"20일 ADV와 내부 참여율 기준 편입 가능 금액은 {_money(core.get('cap20'))}입니다.",
            "metric_name": "position_capacity_20d_krw",
            "value": core.get("cap20"),
            "unit": "KRW",
            "period": "latest_20_trading_days",
            "formula": "ADV20 × participation_rate",
            "evidence_ids": ["liquidity.ev.intake_manifest"],
        })
    if _to_float(core.get("pressure")) is not None:
        claims.append({
            "claim_id": "liquidity.cl.absorption_pressure",
            "text": f"유동성 소화 압력지수는 {_round(core.get('pressure'), 2)}입니다.",
            "metric_name": "liquidity_absorption_pressure_index",
            "value": core.get("pressure"),
            "unit": "index",
            "period": "latest_20d_60d",
            "formula": "((vol_60d + spread_proxy_20d) / (ADV20 / market_cap))",
            "evidence_ids": ["liquidity.ev.intake_manifest"],
        })
    if _to_float(rank.get("liquidity_composite_percentile")) is not None:
        claims.append({
            "claim_id": "liquidity.cl.universe_rank",
            "text": f"Universe 유동성 종합 percentile은 {_percent(rank.get('liquidity_composite_percentile'))}, 순위는 {rank.get('liquidity_composite_rank')}위입니다.",
            "metric_name": "liquidity_composite_percentile",
            "value": rank.get("liquidity_composite_percentile"),
            "unit": "percentile",
            "period": "cross_section_latest",
            "formula": "ADV/capacity/turnover/stress and illiquidity-quality percentiles composite",
            "evidence_ids": evidences,
        })
    return claims


def _build_evidences(manifest_path: Path, rank_source: str | None, manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw_json = _as_dict(manifest.get("output_files")).get("raw_json")
    dq = _as_dict(_get_norm(manifest).get("data_quality"))
    evidences = [
        {
            "evidence_id": "liquidity.ev.intake_manifest",
            "source_type": "local_json",
            "source": rel_project_path(manifest_path),
            "source_authority": "KRX/pykrx derived Liquidity Intake",
            "metric": "liquidity_intake_manifest",
            "value": manifest.get("status"),
            "unit": None,
            "period": f"{manifest.get('created_at', '')[:10] or _today()}",
            "snippet": _shorten(
                f"status={manifest.get('status')}, ticker={manifest.get('ticker')}, "
                f"daily_record_count={dq.get('daily_record_count')}, trading_value_source={dq.get('trading_value_source')}"
            ),
        }
    ]
    if raw_json:
        evidences.append({
            "evidence_id": "liquidity.ev.raw_json",
            "source_type": "local_json",
            "source": str(raw_json),
            "source_authority": "KRX/pykrx raw OHLCV/cap data cached by Liquidity Intake",
            "metric": "liquidity_raw",
            "value": None,
            "unit": None,
            "period": "20210101~latest" if "20210101" in str(raw_json) else "intake_period",
            "snippet": "일별 OHLCV, 시가총액, 상장주식수, 거래대금 또는 거래대금 proxy를 포함하는 raw liquidity file",
        })
    if rank_source:
        evidences.append({
            "evidence_id": "liquidity.ev.universe_rank",
            "source_type": "local_csv_or_json",
            "source": rank_source,
            "source_authority": "Liquidity Intake universe-level percentile/rank output",
            "metric": "liquidity_universe_rank",
            "value": None,
            "unit": None,
            "period": "cross_section_latest",
            "snippet": "30개/31개 후보군 내 ADV, 편입한도, Amihud, zero-return, zero-volume, Liu, stress 기반 percentile/rank",
        })
    return evidences


def _data_coverage(manifest: Mapping[str, Any], rank_row: Mapping[str, Any] | None) -> tuple[float, int]:
    n = _get_norm(manifest)
    present = 0
    total = len(CORE_CHECKS) + 1  # + universe rank
    for key in CORE_CHECKS:
        value = n.get(key)
        if value is not None and value != {} and value != []:
            present += 1
    if rank_row:
        present += 1
    missing = max(0, total - present)
    return round(present / total, 4) if total else 0.0, missing


def _recency_score(manifest: Mapping[str, Any]) -> float:
    # Prefer raw_end if available through output files; otherwise use manifest created_at.
    created = str(manifest.get("created_at") or "")[:10]
    if not created:
        return 0.7
    try:
        dt = datetime.fromisoformat(created).date()
        days = (datetime.now().date() - dt).days
        if days <= 7:
            return 1.0
        if days <= 30:
            return 0.9
        if days <= 90:
            return 0.75
        return 0.6
    except Exception:
        return 0.7


def build_liquidity_packet(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD_VALUE,
    input_manifest: str | None = None,
    input_rank: str | None = None,
) -> dict[str, Any]:
    manifest_path = infer_intake_manifest_path(
        company_dir=company_dir,
        company=company,
        field=field,
        input_manifest=input_manifest,
    )
    manifest = _read_json(manifest_path)
    normalized = _get_norm(manifest)
    core = _core_values(manifest)
    try:
        company_path = manifest_path.parents[2]
    except Exception:
        company_path = company_agent_dir(company_dir, AGENT_NAME, create=False).parent
    agent_input_manifest_context = build_agent_input_manifest_context(
        company_path=company_path,
        company_dir=company_dir,
        company_name=company,
        field=field,
    )
    liquidity_csv_input_context = build_liquidity_csv_input_context(manifest_path, manifest)
    rank_row, rank_source = load_universe_rank_row(company_dir=company_dir, company=company, field=field, input_rank=input_rank)
    rank = _rank_values(rank_row)

    status = str(manifest.get("status") or "").upper()
    if status != "OK":
        label = "insufficient"
        signal = 0.0
        components = {"reason": f"intake_status={manifest.get('status')}", "liquidity_score": 0.0}
        findings = ["Liquidity Intake가 OK 상태가 아니어서 실제 유동성 판단을 보류합니다."]
        risks = ["connection-only 또는 skip-network 산출물은 포트폴리오 편입 판단에 직접 사용할 수 없습니다."]
        followups = ["liquidity-intake를 20210101~최신일자로 재실행하고 universe_rank를 재생성하세요."]
        missing_critical = ["intake_status_ok"]
    else:
        label, signal, components, findings, risks, followups, missing_critical = _score_from_values(core, rank)

    coverage, missing_count = _data_coverage(manifest, rank_row)
    missing_count += len(missing_critical)
    dq = _as_dict(normalized.get("data_quality"))
    source_authority = 0.88
    if dq.get("trading_value_proxy_used") is True:
        source_authority = 0.78
    if status != "OK":
        source_authority = 0.35

    metrics = _build_metric_snapshots(manifest, rank_row, rank_source)
    claims = _build_claims(core, rank)
    evidences = _build_evidences(manifest_path, rank_source, manifest)

    if not claims:
        claims = [
            {
                "claim_id": "liquidity.cl.intake_status",
                "text": f"Liquidity Intake 상태는 {manifest.get('status')}입니다.",
                "metric_name": "intake_status",
                "value": manifest.get("status"),
                "unit": None,
                "period": _today(),
                "formula": "intake_status",
                "evidence_ids": ["liquidity.ev.intake_manifest"],
            }
        ]

    summary = (
        f"{company}의 Liquidity Agent 판단은 {label}입니다. "
        f"20일 평균 거래대금은 {_money(core.get('adv20'))}, 20일 참여율 기준 편입 가능 금액은 {_money(core.get('cap20'))}, "
        f"유동성 소화 압력지수는 {_round(core.get('pressure'), 2)}입니다. "
        f"Universe percentile은 {_percent(rank.get('liquidity_composite_percentile')) if rank.get('liquidity_composite_percentile') is not None else '확인 필요'}입니다."
    )

    packet = {
        "agent": AGENT_NAME,
        "agent_name": AGENT_NAME,
        "agent_display_name": AGENT_DISPLAY_NAME,
        "status": "LIQUIDITY_AGENT_READY" if status == "OK" and label != "insufficient" else "LIQUIDITY_AGENT_INSUFFICIENT",
        "created_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "company_name": company,
        "field": normalize_field_name(field, DEFAULT_FIELD_VALUE),
        "ticker": manifest.get("ticker"),
        "as_of": _today(),
        "summary": summary,
        "domain_label": label,
        "domain_signal": signal,
        "decision_opinion": "전문 Agent 의견 - 최종 계열사 승인/부결 아님",
        "jb_affiliate_implications": {
            "jb_asset_management": "포트폴리오 편입 가능성, 편입 비중 제한, 리밸런싱 조건 판단에 직접 사용",
            "jb_investment": "상장 딥테크 전략투자·회수 가능성의 시장 유동성 보조 신호로 사용",
            "jb_financial_holding": "그룹 차원의 계열사 배분 및 포트폴리오 리스크 관제 보조 신호로 사용",
        },
        "metrics": {
            "domain_label": label,
            "domain_signal": signal,
            "components": components,
            "core": core,
            "universe_rank": rank,
        },
        "metric_snapshots": metrics,
        "key_findings": findings,
        "key_risks": risks,
        "condition_candidates": [
            *(["편입 비중 제한 또는 분할 편입 조건 검토"] if label in {"neutral", "caution", "critical"} else []),
            *([] if not rank.get("liquidity_composite_rank") else [f"Universe 유동성 순위 {rank.get('liquidity_composite_rank')}위 기준 편입 우선순위 조정"]),
        ],
        "required_followups": followups,
        "data_gaps": missing_critical,
        "dma_inputs": {
            "data_coverage": coverage,
            "source_authority_score": source_authority,
            "recency_score": _recency_score(manifest),
            "conflict_count": 0,
            "missing_critical_count": missing_count,
        },
        "claims": claims,
        "evidences": evidences,
        "source_boundary": {
            "does_not_collect_new_data": True,
            "reads_only": [
                "liquidity_intake_manifest.json",
                "liquidity_universe_rank.csv/json",
            ],
            "excluded_domains": [
                "price momentum 판단",
                "PER/PBR/valuation 산출",
                "Risk hard-gate 판단",
                "최종 승인/조건부 승인/유보/부결",
            ],
        },
        "quality_checks": {
            "intake_status_ok": status == "OK",
            "has_adv": _to_float(core.get("adv20")) is not None and _to_float(core.get("adv60")) is not None,
            "has_position_capacity": _to_float(core.get("cap20")) is not None,
            "has_liquidity_absorption": _to_float(core.get("pressure")) is not None,
            "has_literature_liquidity": any(_to_float(core.get(k)) is not None for k in ["amihud1y", "zero_return_ratio_1y", "zero_volume_ratio_1y", "liu_1y"]),
            "has_universe_rank": rank_row is not None,
            "trading_value_proxy_used": dq.get("trading_value_proxy_used"),
        },
        "input_files": {
            "liquidity_intake_manifest": rel_project_path(manifest_path),
            "liquidity_universe_rank": rank_source,
        },
        "agent_input_manifest_context": agent_input_manifest_context,
        "liquidity_csv_input_context": liquidity_csv_input_context,
        "decision_label_scope": "liquidity_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair",
        "output_files": {},
    }
    return packet


def _summary_payload(packet: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "agent": AGENT_NAME,
        "status": packet.get("status"),
        "created_at": packet.get("created_at"),
        "company_dir": packet.get("company_dir"),
        "company": packet.get("company"),
        "ticker": packet.get("ticker"),
        "field": packet.get("field"),
        "domain_label": packet.get("domain_label"),
        "domain_signal": packet.get("domain_signal"),
        "summary": packet.get("summary"),
        "key_findings": packet.get("key_findings"),
        "key_risks": packet.get("key_risks"),
        "condition_candidates": packet.get("condition_candidates"),
        "required_followups": packet.get("required_followups"),
        "dma_inputs": packet.get("dma_inputs"),
        "quality_checks": packet.get("quality_checks"),
        "input_files": packet.get("input_files"),
    }


def _packet_markdown(packet: Mapping[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"# Liquidity Agent Packet - {packet.get('company')}")
    lines.append("")
    lines.append(f"- Status: `{packet.get('status')}`")
    lines.append(f"- Domain label: `{packet.get('domain_label')}`")
    lines.append(f"- Domain signal: `{packet.get('domain_signal')}`")
    lines.append(f"- Ticker: `{packet.get('ticker')}`")
    lines.append(f"- Field: `{packet.get('field')}`")
    lines.append("")
    lines.append("## Summary")
    lines.append(str(packet.get("summary") or ""))
    lines.append("")
    lines.append("## Key Findings")
    for item in packet.get("key_findings") or []:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Key Risks")
    risks = packet.get("key_risks") or []
    if risks:
        for item in risks:
            lines.append(f"- {item}")
    else:
        lines.append("- 중대한 유동성 리스크 신호는 제한적으로 확인됩니다.")
    lines.append("")
    lines.append("## Metric Snapshots")
    for m in packet.get("metric_snapshots") or []:
        lines.append(f"### {m.get('name')}")
        lines.append(f"- Missing: `{m.get('missing')}`")
        lines.append(f"- Formula: `{m.get('formula')}`")
        lines.append(f"- Interpretation: {m.get('interpretation')}")
        lines.append("```json")
        lines.append(json.dumps(m.get("value"), ensure_ascii=False, indent=2))
        lines.append("```")
    lines.append("")
    lines.append("## Claims")
    for c in packet.get("claims") or []:
        lines.append(f"- `{c.get('claim_id')}`: {c.get('text')}")
    lines.append("")
    lines.append("## Evidences")
    for e in packet.get("evidences") or []:
        lines.append(f"- `{e.get('evidence_id')}`: {e.get('source')} ({e.get('source_type')})")
    lines.append("")
    lines.append("## DMA Inputs")
    lines.append("```json")
    lines.append(json.dumps(packet.get("dma_inputs"), ensure_ascii=False, indent=2))
    lines.append("```")
    return "\n".join(lines) + "\n"


def run_liquidity_agent(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD_VALUE,
    input_manifest: str | None = None,
    input_rank: str | None = None,
    **_: Any,
) -> dict[str, Any]:
    packet = build_liquidity_packet(
        company_dir=company_dir,
        company=company,
        field=field,
        input_manifest=input_manifest,
        input_rank=input_rank,
    )
    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True)
    packet_path = out_dir / "liquidity_agent_packet.json"
    packet_md_path = out_dir / "liquidity_agent_packet.md"
    summary_path = out_dir / "liquidity_agent_summary.json"
    compat_packet_path = out_dir / f"{company_dir}_{AGENT_NAME}_agent_packet.json"
    agent_manifest_path = out_dir / "liquidity_agent_manifest.json"

    output_files = {
        "packet_json": rel_project_path(packet_path),
        "packet_md": rel_project_path(packet_md_path),
        "summary_json": rel_project_path(summary_path),
        "compat_packet_json": rel_project_path(compat_packet_path),
        "agent_manifest_json": rel_project_path(agent_manifest_path),
    }
    packet["output_files"] = output_files

    agent_manifest = {
        "agent": "liquidity_agent",
        "status": packet.get("status"),
        "created_at": _now(),
        "company_dir": packet.get("company_dir"),
        "company": packet.get("company"),
        "field": packet.get("field"),
        "ticker": packet.get("ticker"),
        "domain_label": packet.get("domain_label"),
        "domain_signal": packet.get("domain_signal"),
        "input_manifest_count": _as_dict(packet.get("agent_input_manifest_context")).get("input_manifest_count"),
        "liquidity_intake_manifest_exists": bool(_as_dict(packet.get("input_files")).get("liquidity_intake_manifest")),
        "liquidity_csv_input_context_exists": bool(_as_dict(packet.get("liquidity_csv_input_context")).get("csv_input_files")),
        "input_files": packet.get("input_files"),
        "output_files": output_files,
        "decision_label_scope": packet.get("decision_label_scope"),
        "bridge_version": "liquidity_agent_latest_manifest_bridge_v1.0",
    }

    _write_json(packet_path, packet)
    _write_json(compat_packet_path, packet)
    _write_json(summary_path, _summary_payload(packet))
    _write_json(agent_manifest_path, agent_manifest)
    _write_text(packet_md_path, _packet_markdown(packet))

    print(f"[{AGENT_DISPLAY_NAME}] manifest 저장: {agent_manifest_path}")
    print(f"[{AGENT_DISPLAY_NAME}] status={packet.get('status')} domain_label={packet.get('domain_label')} domain_signal={packet.get('domain_signal')}")
    return packet


def run(*, company_dir: str, company: str, field: str = DEFAULT_FIELD_VALUE, **kwargs: Any) -> dict[str, Any]:
    return run_liquidity_agent(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Liquidity Agent from Liquidity Intake outputs.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default=DEFAULT_FIELD_VALUE)
    parser.add_argument("--input-manifest", default=None, help="Optional direct path to liquidity_intake_manifest.json")
    parser.add_argument("--input-rank", default=None, help="Optional direct path to liquidity_universe_rank.csv/json")
    args = parser.parse_args(argv)
    run_liquidity_agent(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        input_manifest=args.input_manifest,
        input_rank=args.input_rank,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
