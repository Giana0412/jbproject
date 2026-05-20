from __future__ import annotations

"""Archive daily/monthly historical agent snapshots to Google Sheets only.

This script is intentionally history-only:
- it never writes under data/<field>/<company>/<agent>;
- it enriches Google Sheets snapshots from objective existing sources such as
  data/market_excel, data/_global_common/macro, and valuation workbooks;
- it is designed to run before Chair replay with ALPHAPROVE_USE_AGENT_HISTORY=1.
"""

import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

try:
    import openpyxl  # type: ignore
except Exception:  # pragma: no cover
    openpyxl = None

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.agent_history import save_agent_snapshot  # noqa: E402
from common.data_paths import normalize_field_name  # noqa: E402

AGENTS = ["finance", "market", "tech", "valuation", "issue", "macro"]
DEFAULT_FIVE = [
    {"company_dir": "nepes", "company": "네패스", "stock_code": "033640"},
    {"company_dir": "hanmi", "company": "한미반도체", "stock_code": "042700"},
    {"company_dir": "hansol", "company": "한솔케미칼", "stock_code": "014680"},
    {"company_dir": "duksan", "company": "덕산테코피아", "stock_code": "317330"},
    {"company_dir": "ltc", "company": "엘티씨", "stock_code": "170920"},
]


def _ensure_sheets_env() -> None:
    os.environ.setdefault("ALPHAPROVE_HISTORY_BACKEND", "sheets")
    os.environ.setdefault("ALPHAPROVE_SHEETS_DB_ONLY", "1")
    os.environ.setdefault("ALPHAPROVE_HISTORY_LOCAL_WRITE_DISABLED", "1")


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="cp949"))
    except Exception:
        return None


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(v) for v in value]
    try:
        json.dumps(value, ensure_ascii=False)
        return value
    except Exception:
        return str(value)


def _parse_date(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    m = re.search(r"(20\d{2})[-./]?(\d{1,2})[-./]?(\d{1,2})", text)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"(20\d{2})[-./]?(\d{1,2})", text)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    return text


def _date_key(value: Any) -> str:
    return _parse_date(value).replace("-", "")[:8]


def _month_key(value: Any) -> str:
    return _parse_date(value).replace("-", "")[:6]


def _is_asof_row(row: dict[str, Any], as_of_date: str, frequency: str) -> bool:
    date_keys = [k for k in row if "date" in str(k).lower() or "일자" in str(k) or "기준" in str(k) or "월" == str(k)]
    if not date_keys:
        return False
    asof_day = _date_key(as_of_date)
    asof_month = _month_key(as_of_date)
    for key in date_keys:
        raw = row.get(key)
        if not raw:
            continue
        if frequency == "monthly":
            if _month_key(raw) == asof_month:
                return True
        else:
            dk = _date_key(raw)
            if dk and dk <= asof_day:
                return True
    return False


def _candidate_jsons(company_dir: str, company: str, agent: str) -> list[Path]:
    base = PROJECT_ROOT / "data" / "반도체"
    company_keys: list[str] = []
    for key in (company_dir, company):
        key = str(key or "").strip()
        if key and key not in company_keys:
            company_keys.append(key)

    patterns: list[Path] = []
    for key in company_keys:
        company_root = base / key
        patterns.extend(
            [
                company_root / agent,
                company_root / "history_replay",
                company_root / "chair",
                company_root / "auditor",
            ]
        )

    def _score_candidate(path: Path) -> int | None:
        name = path.name.lower()
        path_text = str(path).lower()
        if "__pycache__" in path_text or path.stat().st_size <= 0:
            return None
        if any(token in path_text for token in ("receipt", "repair_request", "intake_manifest")):
            return None
        if f"_{agent}_agent_packet.json" in name:
            return 0
        if name.endswith(f"_{agent}.json") or f"_{agent}." in name:
            return 1
        if f"{agent}_compact_packet" in name and "compact_agent_packets" in path_text:
            return 2
        if agent in name:
            return 3
        if agent in str(path.parent).lower():
            return 4
        if any(key.lower() in path_text for key in company_keys if key):
            return 5
        return None

    out: dict[Path, int] = {}
    for root in patterns:
        if not root.exists():
            continue
        for p in root.rglob("*.json"):
            score = _score_candidate(p)
            if score is not None:
                out[p] = min(score, out.get(p, score))
    return sorted(out, key=lambda p: (out[p], -p.stat().st_mtime))


def _load_base_agent_payload(company_dir: str, company: str, agent: str) -> tuple[dict[str, Any], str]:
    for path in _candidate_jsons(company_dir, company, agent):
        data = _read_json(path)
        if isinstance(data, dict):
            data = dict(data)
            data.setdefault("agent", agent)
            data.setdefault("company", company)
            data.setdefault("company_dir", company_dir)
            return data, str(path.relative_to(PROJECT_ROOT))
    return {"agent": agent, "company": company, "company_dir": company_dir, "status": "NO_LOCAL_AGENT_JSON_FOUND"}, ""


def _excel_rows(path: Path, *, max_rows_per_sheet: int = 500) -> dict[str, list[dict[str, Any]]]:
    if openpyxl is None or not path.exists():
        return {}
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    out: dict[str, list[dict[str, Any]]] = {}
    try:
        for ws in wb.worksheets:
            rows = list(ws.iter_rows(values_only=True))
            header_idx = None
            header: list[str] = []
            for i, row in enumerate(rows[:30]):
                cells = [str(x).strip() if x is not None else "" for x in row]
                nonempty = [c for c in cells if c]
                if len(nonempty) >= 2:
                    header_idx = i
                    header = [c or f"col_{j+1}" for j, c in enumerate(cells)]
                    break
            if header_idx is None:
                continue
            sheet_rows: list[dict[str, Any]] = []
            for row in rows[header_idx + 1: header_idx + 1 + max_rows_per_sheet]:
                item: dict[str, Any] = {}
                for j, value in enumerate(row[: len(header)]):
                    key = header[j] if j < len(header) else f"col_{j+1}"
                    item[str(key)] = _jsonable(value)
                if any(v not in (None, "") for v in item.values()):
                    sheet_rows.append(item)
            if sheet_rows:
                out[ws.title] = sheet_rows
    finally:
        wb.close()
    return out


def _excel_key_values(path: Path, *, keywords: Iterable[str]) -> dict[str, Any]:
    if openpyxl is None or not path.exists():
        return {}
    keys = [k.lower() for k in keywords]
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    out: dict[str, Any] = {}
    try:
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=True):
                cells = list(row)
                for i, cell in enumerate(cells[:-1]):
                    label = str(cell or "").strip()
                    if not label:
                        continue
                    low = label.lower()
                    if any(k in low or k in label for k in keys):
                        for nxt in cells[i + 1 : i + 5]:
                            if nxt not in (None, ""):
                                out[f"{ws.title}:{label}"] = _jsonable(nxt)
                                break
                if len(out) >= 80:
                    return out
    finally:
        wb.close()
    return out


def _find_market_workbooks(company: str, company_dir: str) -> list[Path]:
    base = PROJECT_ROOT / "data" / "market_excel"
    if not base.exists():
        return []
    keys = {company.lower(), company_dir.lower()}
    out = []
    for p in base.glob("*.xlsx"):
        low = p.name.lower()
        if any(k and k in low for k in keys) or "market_final" in low:
            out.append(p)
    return sorted(out, key=lambda p: p.stat().st_mtime, reverse=True)[:5]


def _enrich_market(payload: dict[str, Any], *, company: str, company_dir: str, as_of_date: str, frequency: str) -> dict[str, Any]:
    books = _find_market_workbooks(company, company_dir)
    sources = []
    rows_out = []
    latest_row: dict[str, Any] | None = None
    for book in books:
        sources.append(str(book.relative_to(PROJECT_ROOT)))
        for sheet, rows in _excel_rows(book).items():
            filtered = [r for r in rows if _is_asof_row(r, as_of_date, frequency)]
            if filtered:
                rows_out.extend({"sheet": sheet, **r} for r in filtered[-30:])
                latest_row = filtered[-1]
    payload["history_market_source"] = {
        "status": "FOUND" if sources else "NOT_FOUND",
        "source_files": sources,
        "frequency": frequency,
        "as_of_date": as_of_date,
        "selected_rows": rows_out[-120:],
        "latest_asof_row": latest_row or {},
        "policy": "data/market_excel workbook rows filtered by as_of_date/month; no local agent output overwrite",
    }
    payload.setdefault("metrics", {})
    if isinstance(payload["metrics"], dict) and latest_row:
        for k, v in latest_row.items():
            payload["metrics"].setdefault(f"market_{k}", v)
    return payload



def _safe_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        try:
            num = float(value)
        except Exception:
            return None
        return num if num == num and abs(num) != float("inf") else None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null", "na", "n/a", "확인 제한"}:
        return None
    text = text.replace(",", "").replace("%", "").strip()
    try:
        num = float(text)
    except Exception:
        return None
    return num if num == num and abs(num) != float("inf") else None


def _mean(values: list[float]) -> float | None:
    clean = [float(v) for v in values if v == v]
    return sum(clean) / len(clean) if clean else None


def _quantile(values: list[float], q: float) -> float | None:
    clean = sorted(float(v) for v in values if v == v)
    if not clean:
        return None
    if len(clean) == 1:
        return clean[0]
    pos = (len(clean) - 1) * max(0.0, min(1.0, q))
    lo = int(pos)
    hi = min(lo + 1, len(clean) - 1)
    frac = pos - lo
    return clean[lo] * (1 - frac) + clean[hi] * frac


def _std(values: list[float]) -> float | None:
    clean = [float(v) for v in values if v == v]
    if len(clean) < 2:
        return None
    avg = sum(clean) / len(clean)
    var = sum((v - avg) ** 2 for v in clean) / (len(clean) - 1)
    return var ** 0.5


def _tanh(value: float) -> float:
    # math.tanh without adding a top-level dependency elsewhere.
    import math
    return math.tanh(value)


def _macro_factor_spec(column: str) -> tuple[str, int] | None:
    """Map a macro column to an objective direction.

    Direction means whether a higher standardized value is favorable (+1) or
    unfavorable (-1) for listed semiconductor/deep-tech equities.  The mapping
    uses the column's economic meaning, not a hand-picked threshold:
    - returns/momentum/CLI/BSI/GDP/employment: higher is better;
    - rates/credit spreads/FX stress/inflation/volatility/risk-off: higher is worse;
    - drawdown columns are usually negative numbers, so higher means closer to
      zero and therefore less stress.
    """
    name = str(column or "")
    low = name.lower()
    if name == "date" or "source_file" in low:
        return None

    if "고점대비낙폭" in name:
        return ("market_drawdown", 1)
    if "risk_off" in low or "리스크오프" in name:
        return ("market_stress", -1)
    if "변동성" in name or "volatility" in low:
        return ("market_stress", -1)
    if "스프레드" in name or "spread" in low:
        return ("rates_credit_fx", -1)
    if "금리" in name or "국고채" in name or "국채" in name or "회사채" in name or "sofr" in low or "ffr" in low:
        return ("rates_credit_fx", -1)
    if "원달러" in name or "달러인덱스" in name or "dxy" in low or "환율" in name:
        return ("rates_credit_fx", -1)
    if "cpi" in low or "물가" in name or "inflation" in low:
        return ("inflation_commodity", -1)
    if "유가" in name or "wti" in low or "brent" in low or "천연가스" in name or "gas" in low:
        return ("inflation_commodity", -1)
    if "실업률" in name or "unemployment" in low:
        return ("real_economy", -1)

    if "수익률" in name or "return" in low or "모멘텀" in name or "momentum" in low:
        return ("market_return_momentum", 1)
    if "cli" in low or "bsi" in low or "기업심리" in name:
        return ("real_economy", 1)
    if "gdp성장률" in low or "gdp" in low or "성장률" in name:
        return ("real_economy", 1)
    if "고용률" in name or "employment" in low:
        return ("real_economy", 1)
    if "외환보유액" in name:
        return ("real_economy", 1)
    if "구리" in name or "copper" in low:
        return ("inflation_commodity", 1)

    return None


def _macro_row_date(row: dict[str, Any]) -> str:
    for key in row:
        if "date" in str(key).lower() or "일자" in str(key) or "기준" in str(key) or str(key) == "월":
            return _parse_date(row.get(key))
    return ""


def _rows_up_to_asof(rows: list[dict[str, Any]], as_of_date: str, frequency: str) -> list[dict[str, Any]]:
    asof_day = _date_key(as_of_date)
    asof_month = _month_key(as_of_date)
    out: list[dict[str, Any]] = []
    for row in rows:
        parsed = _macro_row_date(row)
        if not parsed:
            continue
        if frequency == "monthly":
            if _month_key(parsed) and _month_key(parsed) <= asof_month:
                out.append(row)
        else:
            if _date_key(parsed) and _date_key(parsed) <= asof_day:
                out.append(row)
    return out


def _build_macro_continuous_signal(
    *,
    source_file: Path,
    rows: list[dict[str, Any]],
    matched_row: dict[str, Any],
    as_of_date: str,
    frequency: str,
) -> dict[str, Any] | None:
    """Build a continuous macro signal from the official macro CSV itself.

    The score is not a buy/hold/sell cutoff.  For every usable macro indicator,
    the current observation is converted to a robust z-score versus the past rows
    available up to the as-of date.  The z-score is signed by the economic
    direction of that factor and squashed with tanh so outliers cannot force a
    binary -1/0/1 signal.  Factor groups are averaged first, then the group
    averages are averaged equally to avoid one category dominating only because
    it has more columns.
    """
    hist = _rows_up_to_asof(rows, as_of_date, frequency)
    if len(hist) < 12:
        hist = rows
    if not hist or not matched_row:
        return None

    group_scores: dict[str, list[float]] = {}
    component_preview: list[dict[str, Any]] = []

    for col in matched_row.keys():
        spec = _macro_factor_spec(str(col))
        if spec is None:
            continue
        group, direction = spec
        current = _safe_float(matched_row.get(col))
        if current is None:
            continue
        values = [_safe_float(r.get(col)) for r in hist]
        values = [float(v) for v in values if v is not None]
        if len(values) < 12:
            continue
        median = _quantile(values, 0.50)
        q1 = _quantile(values, 0.25)
        q3 = _quantile(values, 0.75)
        if median is None or q1 is None or q3 is None:
            continue
        iqr = q3 - q1
        scale = (iqr / 1.349) if abs(iqr) > 1e-12 else (_std(values) or 0.0)
        if abs(scale) <= 1e-12:
            continue
        z = (current - median) / scale
        # tanh(z/3) keeps the score continuous and robust.  It is not a
        # recommendation threshold; it only normalizes heterogeneous macro units.
        score = _tanh(float(direction) * z / 3.0)
        score = max(-1.0, min(1.0, float(score)))
        group_scores.setdefault(group, []).append(score)
        component_preview.append(
            {
                "column": str(col),
                "group": group,
                "direction": direction,
                "value": round(float(current), 6),
                "robust_z": round(float(z), 6),
                "component_signal": round(float(score), 6),
            }
        )

    group_means = {group: _mean(vals) for group, vals in group_scores.items() if vals}
    group_means = {group: float(val) for group, val in group_means.items() if val is not None}
    if not group_means:
        return None
    signal = _mean(list(group_means.values()))
    if signal is None:
        return None
    signal = max(-1.0, min(1.0, float(signal)))
    component_preview = sorted(component_preview, key=lambda item: abs(float(item.get("component_signal", 0.0))), reverse=True)[:30]
    return {
        "method": "continuous_macro_robust_z_by_factor_group_v9",
        "source_file": str(source_file.relative_to(PROJECT_ROOT)),
        "frequency": frequency,
        "as_of_date": as_of_date,
        "matched_date": _macro_row_date(matched_row),
        "history_rows_used": len(hist),
        "factor_count": sum(len(vals) for vals in group_scores.values()),
        "group_count": len(group_means),
        "group_signals": {k: round(v, 6) for k, v in sorted(group_means.items())},
        "macro_history_continuous_signal": round(signal, 6),
        "top_components_by_abs_signal": component_preview,
        "note": "Continuous macro signal from official macro CSV rows; no macro BUY/HOLD/SELL threshold is applied.",
    }


def _macro_dirs() -> list[Path]:
    return [
        PROJECT_ROOT / "data" / "_global_common" / "macro",
        PROJECT_ROOT / "data" / "_global_common_" / "macro",
        PROJECT_ROOT / "data" / "반도체" / "_sector_common" / "macro",
    ]


def _read_csv_rows(path: Path, limit: int = 20000) -> list[dict[str, Any]]:
    for enc in ("utf-8-sig", "cp949", "utf-8"):
        try:
            with path.open("r", encoding=enc, newline="") as f:
                return list(csv.DictReader(f))[-limit:]
        except Exception:
            continue
    return []


def _find_macro_csvs(frequency: str) -> list[Path]:
    tokens = ["공통"]
    tokens.append("월별" if frequency == "monthly" else "일별")
    out: list[Path] = []
    for d in _macro_dirs():
        if not d.exists():
            continue
        for p in d.glob("macro_*.csv"):
            if any(t in p.name for t in tokens):
                out.append(p)
    return sorted(set(out), key=lambda p: p.stat().st_mtime, reverse=True)


def _enrich_macro(payload: dict[str, Any], *, as_of_date: str, frequency: str) -> dict[str, Any]:
    files = _find_macro_csvs(frequency)
    selected: list[dict[str, Any]] = []
    continuous_models: list[dict[str, Any]] = []

    for path in files:
        rows = _read_csv_rows(path)
        matched = [r for r in rows if _is_asof_row(r, as_of_date, frequency)]
        if not matched and rows:
            # 공통 파일에 명시적 날짜 컬럼이 없거나 최신 스냅샷일 수 있으므로 원본 preview만 보관.
            matched = rows[-3:]
        selected.extend({"source_file": str(path.relative_to(PROJECT_ROOT)), **r} for r in matched[-20:])

        # Build a continuous macro score primarily from the frequency-specific
        # monthly/daily CSV.  Common files still remain available as supporting
        # source rows, but they do not override the as-of monthly/daily signal.
        is_frequency_file = ("월별" in path.name and frequency == "monthly") or ("일별" in path.name and frequency != "monthly")
        if rows and matched and is_frequency_file:
            model = _build_macro_continuous_signal(
                source_file=path,
                rows=rows,
                matched_row=matched[-1],
                as_of_date=as_of_date,
                frequency=frequency,
            )
            if model:
                continuous_models.append(model)

    # Use the model with the largest number of usable factors; it is usually the
    # main monthly/daily macro file rather than a small common/material file.
    continuous_model = None
    if continuous_models:
        continuous_model = sorted(
            continuous_models,
            key=lambda m: (int(m.get("factor_count", 0) or 0), int(m.get("history_rows_used", 0) or 0)),
            reverse=True,
        )[0]

    payload["history_macro_source"] = {
        "status": "FOUND" if files else "NOT_FOUND",
        "source_files": [str(p.relative_to(PROJECT_ROOT)) for p in files[:10]],
        "frequency": frequency,
        "as_of_date": as_of_date,
        "selected_rows": selected[-120:],
        "continuous_signal_model": continuous_model or {},
        "policy": "macro_공통 file is included as support; daily/monthly macro files are filtered by as_of_date/month and converted into a continuous robust-z macro signal",
    }
    payload.setdefault("metrics", {})
    if isinstance(payload["metrics"], dict):
        if selected:
            for k, v in selected[-1].items():
                payload["metrics"].setdefault(f"macro_{k}", v)
        if continuous_model:
            payload["metrics"]["macro_history_continuous_signal"] = continuous_model.get("macro_history_continuous_signal")
            payload["metrics"]["macro_history_continuous_signal_method"] = continuous_model.get("method")
            payload["metrics"]["macro_history_continuous_signal_source_file"] = continuous_model.get("source_file")
            payload["metrics"]["macro_history_continuous_signal_matched_date"] = continuous_model.get("matched_date")
            payload["metrics"]["macro_history_continuous_signal_factor_count"] = continuous_model.get("factor_count")
            payload["metrics"]["macro_history_continuous_signal_group_count"] = continuous_model.get("group_count")
            payload["metrics"]["macro_history_continuous_signal_group_signals"] = continuous_model.get("group_signals")
    return payload


def _find_valuation_workbook(company: str, company_dir: str) -> Path | None:
    root = PROJECT_ROOT / "data" / "반도체" / company / "valuation"
    candidates = list(root.glob("*_valuation_workbook.xlsx")) if root.exists() else []
    alt = PROJECT_ROOT / "data" / "반도체" / company_dir / "valuation"
    if alt.exists():
        candidates.extend(alt.glob("*_valuation_workbook.xlsx"))
    candidates = [p for p in candidates if p.exists() and p.stat().st_size > 0]
    return max(candidates, key=lambda p: p.stat().st_mtime) if candidates else None


def _enrich_valuation(payload: dict[str, Any], *, company: str, company_dir: str, as_of_date: str, frequency: str) -> dict[str, Any]:
    book = _find_valuation_workbook(company, company_dir)
    if not book:
        payload["history_valuation_source"] = {"status": "NOT_FOUND", "as_of_date": as_of_date}
        return payload
    rows_by_sheet = _excel_rows(book, max_rows_per_sheet=800)
    selected: list[dict[str, Any]] = []
    for sheet, rows in rows_by_sheet.items():
        matched = [r for r in rows if _is_asof_row(r, as_of_date, frequency)]
        selected.extend({"sheet": sheet, **r} for r in matched[-60:])
    kv = _excel_key_values(
        book,
        keywords=["implied", "fair", "target", "적정", "내재", "현재", "주가", "wacc", "dcf", "psr", "p/s", "valuation", "gap"],
    )
    payload["history_valuation_source"] = {
        "status": "FOUND",
        "source_file": str(book.relative_to(PROJECT_ROOT)),
        "frequency": frequency,
        "as_of_date": as_of_date,
        "selected_rows": selected[-160:],
        "formula_key_values": kv,
        "policy": "valuation workbook is read data_only; if exact date rows are unavailable, workbook formula values are used without overwriting local files",
    }
    payload.setdefault("metrics", {})
    if isinstance(payload["metrics"], dict):
        payload["metrics"].setdefault("valuation_workbook_status", "FOUND")
        payload["metrics"].setdefault("valuation_workbook_source_file", str(book.relative_to(PROJECT_ROOT)))
        for k, v in kv.items():
            payload["metrics"].setdefault(f"valuation_{k}", v)
    return payload


def build_history_snapshot(*, field: str, company_dir: str, company: str, stock_code: str, agent: str, as_of_date: str, frequency: str) -> tuple[dict[str, Any], str]:
    payload, source_file = _load_base_agent_payload(company_dir, company, agent)
    payload = dict(payload)
    payload.update({
        "agent": agent,
        "company": company,
        "company_dir": company_dir,
        "field": field,
        "as_of_date": as_of_date,
        "history_frequency": frequency,
        "stock_code": stock_code,
        "ticker": stock_code or company,
        "history_storage_policy": "google_sheets_only_no_local_agent_folder_write",
    })
    if agent == "market":
        payload = _enrich_market(payload, company=company, company_dir=company_dir, as_of_date=as_of_date, frequency=frequency)
    elif agent == "macro":
        payload = _enrich_macro(payload, as_of_date=as_of_date, frequency=frequency)
    elif agent == "valuation":
        payload = _enrich_valuation(payload, company=company, company_dir=company_dir, as_of_date=as_of_date, frequency=frequency)
    else:
        payload["history_source_policy"] = {
            "frequency": frequency,
            "as_of_date": as_of_date,
            "policy": "existing agent JSON is archived as snapshot; no local file overwrite; neutral/no-date handling remains evidence-based in Auditor/Chair",
        }
    return _jsonable(payload), source_file


def _read_universe(path: Path | None, *, default_five: bool) -> list[dict[str, str]]:
    if default_five:
        return list(DEFAULT_FIVE)
    if not path or not path.exists():
        raise RuntimeError("--universe-csv 또는 --default-five 중 하나가 필요합니다")
    rows = _read_csv_rows(path, limit=10000)
    out: list[dict[str, str]] = []
    for row in rows:
        slug = row.get("company_dir") or row.get("slug") or row.get("company_slug") or row.get("폴더")
        name = row.get("company") or row.get("company_name") or row.get("name") or row.get("기업명") or row.get("회사명")
        code = row.get("stock_code") or row.get("ticker6") or row.get("ticker") or row.get("종목코드") or row.get("단축코드") or row.get("code") or ""
        if slug and name:
            code_text = str(code or "").strip().replace("'", "")
            if code_text.endswith(".0") and code_text[:-2].isdigit():
                code_text = code_text[:-2]
            if code_text.isdigit() and len(code_text) <= 6:
                code_text = code_text.zfill(6)
            out.append({"company_dir": str(slug).strip(), "company": str(name).strip(), "stock_code": code_text})
    return out


def archive_snapshots(*, field: str, as_of_date: str, frequency: str, companies: list[dict[str, str]], agents: list[str], overwrite: bool = True) -> list[dict[str, Any]]:
    _ensure_sheets_env()
    field = normalize_field_name(field)
    results: list[dict[str, Any]] = []
    for item in companies:
        company_dir = item["company_dir"]
        company = item["company"]
        stock_code = item.get("stock_code", "")
        print(f"[archive] {as_of_date} {company}/{company_dir} snapshots -> Google Sheets only")
        for agent in agents:
            payload, source_file = build_history_snapshot(
                field=field,
                company_dir=company_dir,
                company=company,
                stock_code=stock_code,
                agent=agent,
                as_of_date=as_of_date,
                frequency=frequency,
            )
            res = save_agent_snapshot(
                as_of_date=as_of_date,
                field=field,
                company_dir=company_dir,
                company_name=company,
                agent=agent,
                payload=payload,
                source_file=source_file,
                source_mode=f"history_{frequency}_snapshot_google_sheets_only",
                overwrite=overwrite,
            )
            results.append({"company_dir": company_dir, "company": company, "agent": agent, "result": res})
            print(f"  - {agent}: saved source={source_file or 'generated_snapshot'}")
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Archive historical agent snapshots to Google Sheets without local agent-folder writes.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--as-of-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--frequency", choices=["daily", "monthly"], default="daily")
    parser.add_argument("--universe-csv")
    parser.add_argument("--default-five", action="store_true")
    parser.add_argument("--agents", default=",".join(AGENTS))
    parser.add_argument("--no-overwrite", action="store_true")
    args = parser.parse_args(argv)

    companies = _read_universe(Path(args.universe_csv) if args.universe_csv else None, default_five=args.default_five)
    agents = [a.strip().lower() for a in args.agents.replace(";", ",").split(",") if a.strip()]
    archive_snapshots(
        field=args.field,
        as_of_date=args.as_of_date,
        frequency=args.frequency,
        companies=companies,
        agents=agents,
        overwrite=not args.no_overwrite,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
