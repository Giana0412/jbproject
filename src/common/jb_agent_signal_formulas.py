from __future__ import annotations

import csv
import json
import math
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from common.jb_agent_formula_catalog import (
    AGENT_FORMULAS,
    AFFILIATE_SIGNAL_MODELS,
    DMA_POSTERIOR_FORMULA,
    FORMULA_CATALOG_NOTE,
    HARD_GATE_KEYWORDS,
)


def _date_from_env(value: str | None) -> date | None:
    text = str(value or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except Exception:
            pass
    return None


def current_kst_date() -> date:
    """Return the Agent-visible date.

    During historical backtests, scripts set JB_DATA_CUT_OFF/JB_EVAL_AS_OF_DATE.
    Older compact Agent code used the real wall-clock date, which made a
    2025-12-31 backtest write 2026-06-xx as_of labels and let latest_rows()
    prefer post-cutoff rows.  This function centralizes the cut-off date so all
    compact Agent outputs and source-row selection share the same clock.
    """
    for key in ("JB_AGENT_AS_OF_DATE", "JB_EVAL_AS_OF_DATE", "JB_DATA_CUT_OFF"):
        d = _date_from_env(os.getenv(key))
        if d is not None:
            return d
    return datetime.now(timezone(timedelta(hours=9))).date()


def current_data_cut_off() -> str:
    for key in ("JB_DATA_CUT_OFF", "JB_AGENT_AS_OF_DATE", "JB_EVAL_AS_OF_DATE"):
        text = str(os.getenv(key) or "").strip()
        if _date_from_env(text) is not None:
            return text[:10].replace(".", "-").replace("/", "-")
    return current_kst_date().isoformat()


@dataclass
class SourceFile:
    path: str
    suffix: str
    row_count: int = 0
    columns: list[str] | None = None
    rows: list[dict[str, Any]] | None = None
    text: str = ""
    json_obj: Any = None


def safe_float(value: Any, default: float | None = None) -> float | None:
    if value is None or isinstance(value, bool):
        return float(value) if isinstance(value, bool) else default
    s = str(value).strip().replace(",", "")
    if s.lower() in {"", "-", "n/a", "na", "nan", "none", "null", "확인 필요"}:
        return default
    m = re.search(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", s)
    if not m:
        return default
    try:
        x = float(m.group(0))
        if math.isnan(x) or math.isinf(x):
            return default
        return x
    except Exception:
        return default


def clamp(x: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(x)))


def signal_to_label(signal: float, *, insufficient: bool = False) -> str:
    if insufficient:
        return "insufficient"
    if signal <= -0.60:
        return "critical"
    if signal <= -0.20:
        return "caution"
    if signal < 0.20:
        return "neutral"
    return "positive"


def normalize_numeric_to_signal(value: float | None, *, direction: str = "positive", center: float | None = None, scale: float | None = None) -> float:
    if value is None:
        return 0.0
    v = float(value)
    scale = abs(scale or 0.0) or max(abs(v), 1.0)
    z = (v - (center or 0.0)) / scale
    s = math.tanh(z)
    if direction == "negative":
        s = -s
    elif direction == "mixed":
        s = 0.5 * s
    return round(clamp(s), 4)


def equal_weights(names: Iterable[str]) -> dict[str, float]:
    xs = [x for x in names if x]
    if not xs:
        return {}
    return {x: round(1.0 / len(xs), 8) for x in xs}


def weighted_average(signals: dict[str, float], weights: dict[str, float] | None = None) -> float:
    if not signals:
        return 0.0
    weights = weights or equal_weights(signals.keys())
    total = sum(float(signals[k]) * float(weights.get(k, 0.0)) for k in signals)
    used = sum(float(weights.get(k, 0.0)) for k in signals)
    return round(clamp(total / (used or 1.0)), 4)


COMPONENT_PRIORITY = {
    "finance": {"ocf_coverage": 1.25, "interest_coverage": 1.20, "net_debt_ebitda": 1.20, "debt_ratio": 1.15, "current_ratio": 1.10, "operating_margin": 1.00, "sales_growth": 0.90},
    "valuation": {"fair_value_floor": 1.20, "fair_value_ceiling": 1.20, "dilution_overhang": 1.15, "ev_ebitda": 1.10, "per": 1.00, "pbr": 1.00},
    "liquidity": {"adv_20d": 1.20, "position_capacity": 1.20, "amihud_illiquidity": 1.15, "liquidity_pressure": 1.15, "turnover": 1.00, "adv_60d": 1.00},
    "market": {"sector_relative": 1.15, "momentum_3m": 1.10, "momentum_6m": 1.10, "momentum_1m": 0.95, "attention_event": 0.85},
    "macro": {"credit_spread": 1.20, "interest_rate_regime": 1.15, "macro_stress": 1.15, "fx_regime": 1.00, "semiconductor_cycle": 1.00},
    "risk": {"audit_opinion": 1.30, "going_concern": 1.30, "trading_halt_warning": 1.25, "unfaithful_disclosure": 1.25, "litigation_sanction": 1.10, "restatement_correction": 1.10},
    "credit_collateral": {"collateral_coverage": 1.25, "pledged_assets": 1.20, "guarantees": 1.10, "contingent_liabilities": 1.15, "covenant_or_commitment_risk": 1.15},
    "customer_contract": {"receivable_collection_risk": 1.20, "major_customer_dependency": 1.15, "order_backlog": 1.10, "supply_contract_signal": 1.10, "commercialization_proof": 1.00},
    "facility_leasing": {"residual_value_proxy": 1.25, "ppe_asset_base": 1.20, "capex_intensity": 1.15, "lease_liability": 1.10, "g2b_reference": 1.00},
    "tech": {"ip_right_status": 1.25, "claim_scope": 1.20, "citation_influence": 1.15, "commercialization_bridge": 1.15, "family_extension": 1.00, "patent_activity": 0.95},
}


def evidence_prior_weights(agent: str, comp: dict[str, Any], snapshots: list[dict[str, Any]]) -> dict[str, float]:
    """Non-equal pre-history weights based on component priority and evidence observability.

    This is a prior only. Once realized outcome history exists, Auditor/Chair can replace
    it with posterior weights. The compact JSON should not explain this method in prose.
    """
    if not comp:
        return {}
    snap_by_name = {str(m.get("name")): m for m in snapshots}
    scores: dict[str, float] = {}
    priority = COMPONENT_PRIORITY.get(agent, {})
    for name, c in comp.items():
        q = float(priority.get(name, 1.0))
        snap = snap_by_name.get(name, {})
        # Numeric values directly extracted from CSV/JSON get higher observability.
        val = snap.get("value")
        if safe_float(val) is not None:
            q *= 1.10
        if snap.get("source_refs"):
            q *= 1.05
        if unit_of_for_weight(str(snap.get("unit") or "")):
            q *= 1.03
        if str(c.get("evidence_basis", "")).startswith("keyword") or str(snap.get("unit")) == "건":
            q *= 0.92
        scores[name] = q
    total = sum(scores.values()) or 1.0
    return {k: round(v / total, 8) for k, v in scores.items()}


def unit_of_for_weight(unit: str) -> bool:
    return unit not in {"", "ratio", "numeric_or_mentions", "KRW_or_ratio", "count_or_ratio"}


def read_text_safe(path: Path, limit: int | None = None) -> str:
    for enc in ("utf-8", "utf-8-sig", "cp949", "euc-kr"):
        try:
            text = path.read_text(encoding=enc, errors="strict")
            return text[:limit] if limit else text
        except Exception:
            pass
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        return text[:limit] if limit else text
    except Exception:
        return ""


def read_json_safe(path: Path) -> Any:
    try:
        return json.loads(read_text_safe(path))
    except Exception:
        return None


def iter_json_values(obj: Any, prefix: str = "") -> Iterable[tuple[str, Any]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else str(k)
            yield from iter_json_values(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:8000]):
            yield from iter_json_values(v, f"{prefix}[{i}]")
    else:
        yield prefix, obj


def maybe_date(value: Any) -> date | None:
    s = str(value or "")
    for pat in (r"(20\d{2})[-./](\d{1,2})[-./](\d{1,2})", r"(20\d{2})(\d{2})(\d{2})"):
        m = re.search(pat, s)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except Exception:
                return None
    m = re.search(r"\b(20\d{2})\b", s)
    if m:
        try:
            return date(int(m.group(1)), 12, 31)
        except Exception:
            return None
    return None


def read_csv_source(path: Path, *, max_rows: int = 12000) -> SourceFile:
    text = read_text_safe(path, limit=12_000_000)
    rows: list[dict[str, Any]] = []
    cols: list[str] = []
    if not text:
        return SourceFile(str(path), path.suffix.lower(), 0, [], [], "")
    try:
        reader = csv.DictReader(text.splitlines())
        cols = [str(c) for c in (reader.fieldnames or [])]
        for i, row in enumerate(reader):
            if i >= max_rows:
                break
            rows.append({str(k): v for k, v in row.items()})
    except Exception:
        pass
    return SourceFile(str(path), path.suffix.lower(), len(rows), cols, rows, text[:30000])


def should_skip_source_file(path: Path) -> bool:
    name = path.name.lower()
    if "__pycache__" in str(path):
        return True
    # Never consume old large Agent outputs or the new compact outputs as inputs.
    skip_bits = ["_agent_packet", "_agent_summary", "_agent_manifest", "_jb_business_bridge.json"]
    if any(bit in name for bit in skip_bits):
        return True
    # Avoid reading output files from the same compact pattern if they already exist.
    if re.search(r"_[a-z_]+\.json$", name) and "intake" not in str(path).lower() and "source" not in str(path).lower():
        if any(agent in name for agent in AGENT_FORMULAS):
            return True
    if name.endswith((".png", ".jpg", ".jpeg", ".xlsx", ".xls", ".pdf")):
        return True
    return False


def collect_sources(agent_dir: Path, *, max_files: int = 220) -> list[SourceFile]:
    out: list[SourceFile] = []
    if not agent_dir.exists():
        return out
    candidates: list[Path] = []
    for p in agent_dir.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".csv", ".json", ".md", ".txt"} and not should_skip_source_file(p):
            candidates.append(p)
    candidates.sort(key=lambda p: (0 if "intake" in str(p).lower() else 1, 0 if p.suffix.lower() == ".csv" else 1, p.stat().st_size, len(str(p))))
    for p in candidates[:max_files]:
        try:
            if p.stat().st_size > 35_000_000:
                out.append(SourceFile(str(p), p.suffix.lower(), 0, [], [], f"large_source_file:{p.name}"))
                continue
            if p.suffix.lower() == ".csv":
                out.append(read_csv_source(p))
            elif p.suffix.lower() == ".json":
                obj = read_json_safe(p)
                out.append(SourceFile(str(p), ".json", 0, [], [], read_text_safe(p, 30000), obj))
            else:
                out.append(SourceFile(str(p), p.suffix.lower(), 0, [], [], read_text_safe(p, 30000)))
        except Exception:
            continue
    return out


def latest_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not rows:
        return []
    visible_date = current_kst_date()
    cutoff = visible_date - timedelta(days=365)
    dated: list[tuple[date, dict[str, Any]]] = []
    undated: list[dict[str, Any]] = []
    for r in rows:
        d = None
        for k, v in r.items():
            if any(x in k.lower() for x in ["date", "일자", "period", "year", "기준", "rcept", "접수"]):
                d = maybe_date(v)
                if d:
                    break
        if d:
            # Critical backtest guard: never let post-cutoff rows enter Agent signals.
            if d <= visible_date:
                dated.append((d, r))
        else:
            undated.append(r)
    if not dated:
        return undated or rows
    recent = [r for d, r in dated if d >= cutoff]
    if recent:
        return recent
    dated.sort(key=lambda x: x[0], reverse=True)
    latest_year = dated[0][0].year
    return [r for d, r in dated if d.year >= latest_year - 1]


def text_corpus(sources: list[SourceFile]) -> str:
    chunks: list[str] = []
    for sf in sources:
        chunks.append(Path(sf.path).name)
        if sf.columns:
            chunks.append(" ".join(sf.columns))
        if sf.rows:
            for row in latest_rows(sf.rows)[:60]:
                chunks.append(" ".join(str(v)[:250] for v in row.values()))
        if sf.text:
            chunks.append(sf.text[:8000])
        if sf.json_obj is not None:
            try:
                chunks.append(json.dumps(sf.json_obj, ensure_ascii=False)[:20000])
            except Exception:
                pass
    return "\n".join(chunks)


def count_keywords(corpus: str, keywords: Iterable[str]) -> int:
    c = corpus.lower()
    total = 0
    for kw in keywords:
        try:
            total += len(re.findall(kw.lower(), c))
        except re.error:
            total += c.count(kw.lower())
    return total


def source_ref(path: str) -> str:
    s = str(path).replace("\\", "/")
    m = re.search(r"(data/.*)$", s)
    return m.group(1) if m else s


def is_identifier_like(value: Any, *, metric_name: str = "") -> bool:
    s = str(value or "").strip().replace("-", "").replace("_", "")
    if not re.fullmatch(r"\d+(?:\.0+)?", s):
        return False
    s = s.split(".")[0]
    # Patent/application/publication numbers often look like 10/20-year prefixes and should not be treated as magnitude.
    if len(s) >= 8 and any(x in metric_name.lower() for x in ["patent", "citation", "family", "claim"]):
        return True
    if len(s) >= 10 and (s.startswith("10") or s.startswith("20")):
        return True
    return False


def numeric_values_from_rows(rows: list[dict[str, Any]], col: str, metric_name: str) -> list[float]:
    vals = []
    for r in rows:
        raw = r.get(col)
        if is_identifier_like(raw, metric_name=metric_name):
            continue
        x = safe_float(raw)
        if x is not None:
            vals.append(x)
    return vals


def find_numeric_metric(sources: list[SourceFile], patterns: list[str], *, metric_name: str = "") -> tuple[float | None, str, str, str]:
    compiled = []
    for p in patterns:
        try:
            compiled.append(re.compile(p, re.I))
        except Exception:
            compiled.append(re.compile(re.escape(p), re.I))
    for sf in sources:
        if sf.rows and sf.columns:
            rows = latest_rows(sf.rows)
            for col in sf.columns:
                if not any(rx.search(col) for rx in compiled):
                    continue
                vals = numeric_values_from_rows(rows, col, metric_name)
                if vals:
                    return vals[-1], sf.path, col, "최근 1년" if len(rows) < len(sf.rows) else "최신/가용 기간"
    for sf in sources:
        if sf.json_obj is not None:
            for k, v in iter_json_values(sf.json_obj):
                if any(rx.search(k) for rx in compiled):
                    if is_identifier_like(v, metric_name=metric_name):
                        continue
                    num = safe_float(v)
                    if num is not None:
                        return num, sf.path, k, "최신/원천 JSON"
    return None, "", "", ""


def tech_metric_from_sources(name: str, sources: list[SourceFile]) -> tuple[float | None, str, str, str, str]:
    # Avoid using patent/application IDs as magnitudes. Prefer counts, ratios, and averages from CSV rows.
    best_path = ""
    total_rows = 0
    text_hits = 0
    ratios: list[float] = []
    nums: list[float] = []
    for sf in sources:
        path_low = sf.path.lower()
        rows = latest_rows(sf.rows or [])
        if not rows:
            continue
        cols = sf.columns or []
        total_rows += len(rows)
        if name == "claim_scope" and ("claim" in path_low or "청구" in path_low):
            # Average claim count if claim count column exists; otherwise count claim rows.
            for col in cols:
                if re.search(r"claim.*count|청구항.*수|항수", col, re.I):
                    vals = numeric_values_from_rows(rows, col, name)
                    if vals:
                        return sum(vals)/len(vals), sf.path, col, "최근 1년/최신", "평균 청구항 수"
            return float(len(rows)), sf.path, "row_count", "최근 1년/최신", "청구항 관련 행 수"
        if name == "citation_influence" and ("citation" in path_low or "인용" in path_low):
            count_cols = [c for c in cols if re.search(r"citation.*count|인용.*수|cited_by|citing", c, re.I)]
            for col in count_cols:
                vals = numeric_values_from_rows(rows, col, name)
                if vals:
                    return sum(vals)/len(vals), sf.path, col, "최근 1년/최신", "특허당 평균 인용 수"
            return float(len(rows)), sf.path, "row_count", "최근 1년/최신", "인용 레코드 수"
        if name == "family_extension" and ("family" in path_low or "패밀리" in path_low):
            return float(len(rows)), sf.path, "row_count", "최근 1년/최신", "패밀리/해외 확장 레코드 수"
        if name == "patent_activity" and any(x in path_low for x in ["kipris", "patent", "bibliographic", "특허"]):
            return float(len(rows)), sf.path, "row_count", "최근 1년/최신", "특허 관련 레코드 수"
    corpus = text_corpus(sources)
    if name == "commercialization_bridge":
        text_hits = count_keywords(corpus, ["양산", "고객", "제품", "매출", "commercialization", "bridge", "채택"])
        return (float(text_hits), "keyword_scan", "commercialization_terms", "가용 텍스트", "사업화 연결 표현 수") if text_hits else (None, "", "", "", "")
    if name == "ip_right_status":
        pos = count_keywords(corpus, ["등록", "존속", "유지", "active", "registered"])
        neg = count_keywords(corpus, ["거절", "소멸", "취하", "포기", "expired", "rejected"])
        if pos or neg:
            ratio = pos / max(pos + neg, 1)
            return ratio, "keyword_scan", "right_status_terms", "가용 텍스트", "권리상태 긍정 표현 비율"
    return None, "", "", "", ""


def canonical_unit_for_metric(name: str) -> str:
    """Return a concrete unit for compact Agent outputs.

    Never return placeholders such as ratio/numeric_or_mentions/KRW_or_ratio.
    Units are intentionally practical report units so reviewers can read the value
    without opening the source CSV first.
    """
    n = name.lower()
    percent_metrics = {
        "sales_growth", "operating_margin", "debt_ratio", "current_ratio", "dilution_overhang",
        "turnover", "momentum_1m", "momentum_3m", "momentum_6m", "sector_relative",
        "major_customer_dependency", "receivable_collection_risk", "capex_intensity",
        "residual_value_proxy", "collateral_coverage", "ip_right_status",
    }
    multiple_metrics = {"interest_coverage", "ocf_coverage", "net_debt_ebitda", "per", "pbr", "ev_ebitda"}
    krw_metrics = {
        "adv_20d", "adv_60d", "position_capacity", "fair_value_floor", "fair_value_ceiling",
        "pledged_assets", "guarantees", "contingent_liabilities", "order_backlog",
        "supply_contract_signal", "ppe_asset_base", "lease_liability",
    }
    event_metrics = {
        "audit_opinion", "going_concern", "litigation_sanction", "unfaithful_disclosure",
        "trading_halt_warning", "restatement_correction", "covenant_or_commitment_risk",
        "attention_event", "g2b_reference", "commercialization_proof", "commercialization_bridge",
    }
    count_metrics = {"patent_activity", "claim_scope", "citation_influence", "family_extension"}
    if n in percent_metrics:
        return "%"
    if n in multiple_metrics:
        return "배"
    if n in krw_metrics:
        return "KRW"
    if n in event_metrics:
        return "건"
    if n in count_metrics:
        return "건"
    if "amihud" in n:
        return "|수익률|/거래대금"
    if "pressure" in n or "stress" in n or "cycle" in n or "regime" in n:
        return "index"
    if "spread" in n:
        return "bp"
    if "fx" in n or "exchange" in n:
        return "KRW/USD 또는 index"
    return "건"


def normalize_metric_value_for_unit(name: str, value: Any, unit: str) -> Any:
    """Normalize display value to match the selected unit.

    - Returns/momentum/turnover stored as decimals are displayed as percent.
    - Finance ratios already reported in percent, such as 185.2 debt ratio, are not doubled.
    - Multiples remain multiples.
    """
    x = safe_float(value)
    if x is None:
        return value
    n = name.lower()
    if unit == "%":
        decimal_percent = {
            "turnover", "momentum_1m", "momentum_3m", "momentum_6m", "sector_relative",
            "dilution_overhang", "major_customer_dependency", "receivable_collection_risk",
            "residual_value_proxy", "collateral_coverage", "ip_right_status",
        }
        if n in decimal_percent and abs(x) <= 2.0:
            x *= 100.0
        elif n in {"sales_growth", "operating_margin", "debt_ratio", "current_ratio", "capex_intensity"} and abs(x) <= 2.0:
            x *= 100.0
    return format_value(x)


def infer_unit(name: str, value: Any) -> str:
    return canonical_unit_for_metric(name)


def format_value(value: Any) -> Any:
    if isinstance(value, float):
        if abs(value) >= 100000000:
            return round(value, 0)
        if abs(value) >= 1000:
            return round(value, 2)
        return round(value, 4)
    return value


def signal_from_metric(agent: str, name: str, value: Any, direction: str) -> float:
    v = safe_float(value, 0.0) or 0.0
    n = name.lower()
    if agent == "liquidity":
        if "adv" in n or "capacity" in n:
            return normalize_numeric_to_signal(math.log10(max(v, 1.0)), direction="positive", center=9.5, scale=2.0)
        if "amihud" in n or "pressure" in n:
            return normalize_numeric_to_signal(v, direction="negative", center=0.0, scale=max(abs(v), 50.0))
    if agent == "risk":
        return normalize_numeric_to_signal(v, direction="negative", center=0.0, scale=8.0)
    if agent == "finance":
        if "debt_ratio" in n:
            return normalize_numeric_to_signal(v, direction="negative", center=150.0 if abs(v) > 20 else 1.5, scale=150.0 if abs(v) > 20 else 1.5)
        if "net_debt" in n:
            return normalize_numeric_to_signal(v, direction="negative", center=3.0, scale=3.0)
        if "current_ratio" in n:
            return normalize_numeric_to_signal(v, direction="positive", center=100.0 if abs(v)>20 else 1.0, scale=100.0 if abs(v)>20 else 1.0)
        if any(x in n for x in ["coverage", "margin", "growth"]):
            return normalize_numeric_to_signal(v, direction="positive", center=0.0, scale=100.0 if abs(v) > 20 else 5.0)
    if agent == "valuation":
        if any(x in n for x in ["per", "pbr", "ev_ebitda"]):
            return normalize_numeric_to_signal(v, direction="negative", center=15.0, scale=30.0)
        if "dilution" in n or "overhang" in n:
            return normalize_numeric_to_signal(v, direction="negative", center=0.0, scale=0.25 if abs(v) < 5 else 25.0)
    if agent == "tech":
        # Counts/ratios are gently transformed; no official technology score is asserted.
        if "right_status" in n:
            return normalize_numeric_to_signal(v, direction="positive", center=0.5, scale=0.5)
        return normalize_numeric_to_signal(math.log1p(max(v, 0.0)), direction="positive", center=1.0, scale=3.0)
    if agent in {"credit_collateral", "customer_contract", "facility_leasing"}:
        return normalize_numeric_to_signal(v, direction=direction if direction in {"positive", "negative", "mixed"} else "positive", center=0.0, scale=max(abs(v), 10.0))
    return normalize_numeric_to_signal(v, direction=direction if direction in {"positive", "negative", "mixed"} else "positive")


def interpret_metric(agent: str, name: str, value: Any, direction: str, evidence_desc: str = "") -> str:
    if agent == "tech":
        return evidence_desc or "특허/IP 원천 CSV·JSON에서 계산한 건수·비율 기반 관찰치이며, 기술가치 점수가 아니라 권리상태·청구항·인용·사업화 근거와 함께 해석해야 함"
    if agent == "facility_leasing":
        return "설비금융·리스 검토를 위한 DART/G2B/설비 원천 근거 관찰치이며, 담보권·보험·소유권 확인과 함께 검토해야 함"
    if agent == "risk":
        return "공시·감사·시장무결성 관련 이벤트 관찰치이며, hard-gate 해당 여부는 별도 rule로 우선 처리해야 함"
    if direction == "negative":
        return "값이 커질수록 해당 Agent 도메인에서 부담 또는 위험 방향으로 해석되는 변수"
    if direction == "positive":
        return "값이 커질수록 해당 Agent 도메인에서 우호적인 방향으로 해석되는 변수"
    return "상황에 따라 긍정·부정 방향이 달라져 다른 증거와 함께 해석해야 하는 변수"


def metric_snapshot(name: str, value: Any, unit: str, period: str, formula: str, source: str, interpretation: str) -> dict[str, Any]:
    return {
        "name": name,
        "value": normalize_metric_value_for_unit(name, value, unit),
        "unit": unit,
        "period": period or "최신/가용 데이터",
        "formula": formula,
        "source_refs": [source_ref(source)] if source else [],
        "missing": False,
        "interpretation": interpretation,
    }


def build_component_signals(agent: str, sources: list[SourceFile]) -> tuple[list[dict[str, Any]], dict[str, Any], float]:
    specs = AGENT_FORMULAS.get(agent, [])
    snapshots: list[dict[str, Any]] = []
    comp: dict[str, Any] = {}
    signals: dict[str, float] = {}
    corpus = text_corpus(sources)
    for spec in specs:
        name = spec["name"]
        if agent == "tech":
            value, src, col, period, desc = tech_metric_from_sources(name, sources)
        else:
            value, src, col, period = find_numeric_metric(sources, spec["patterns"], metric_name=name)
            desc = ""
        keyword_hits = count_keywords(corpus, spec["patterns"])
        if value is None and keyword_hits > 0 and agent in {"risk", "credit_collateral", "customer_contract", "facility_leasing", "macro", "market"}:
            value = float(keyword_hits)
            src = "keyword_scan"
            col = ", ".join(spec["patterns"][:3])
            period = "텍스트/공시 이벤트"
            unit = "mentions"
            desc = f"원천 CSV/JSON/본문에서 관련 표현이 {keyword_hits}회 확인됨"
        else:
            unit = infer_unit(name, value)
        if value is None:
            continue
        sig = signal_from_metric(agent, name, value, spec.get("direction", "positive"))
        signals[name] = sig
        snapshots.append(metric_snapshot(name, value, unit, period, spec["formula"], src, interpret_metric(agent, name, value, spec.get("direction", "positive"), desc)))
        comp[name] = {"signal": sig, "direction": spec.get("direction", "positive"), "confidence": 0.94 if src and src != "keyword_scan" else 0.76, "evidence_basis": "csv_json_numeric" if src and src != "keyword_scan" else "text_keyword", "formula": spec["formula"], "source": source_ref(src)}
    if not snapshots:
        file_count = len(sources)
        csv_rows = sum(sf.row_count for sf in sources if sf.suffix == ".csv")
        val = file_count + min(csv_rows, 10000) / 10000.0
        signal = 0.0 if file_count else -0.15
        snapshots.append(metric_snapshot("source_coverage", {"files": file_count, "csv_rows_sampled": csv_rows}, "files/rows", "가용 원천", "COUNT(readable source files and CSV rows)", "source_inventory", "에이전트가 읽은 원천 파일 수와 CSV 샘플 행 수"))
        comp["source_coverage"] = {"signal": signal, "direction": "coverage", "confidence": 0.5, "evidence_basis": "source_inventory", "formula": "readable source coverage", "source": "source_inventory"}
        signals["source_coverage"] = signal
    snapshots = snapshots[:8]
    weights = evidence_prior_weights(agent, comp, snapshots)
    total = weighted_average(signals, weights)
    return snapshots, comp, total


def has_hard_gate(corpus: str) -> tuple[bool, list[str]]:
    found = []
    low = corpus.lower()
    for kw in HARD_GATE_KEYWORDS:
        if kw.lower() in low and kw not in found:
            found.append(kw)
    return bool(found), found[:10]


def value_by_name(snapshots: list[dict[str, Any]]) -> dict[str, Any]:
    return {m.get("name", ""): m.get("value") for m in snapshots}


def build_korean_summary(agent: str, company: str, label: str, signal: float, snapshots: list[dict[str, Any]]) -> str:
    vals = value_by_name(snapshots)
    agent_ko = {
        "finance":"재무 안정성·상환능력",
        "valuation":"밸류에이션·희석·회수 가능성",
        "liquidity":"유동성·편입 가능 규모",
        "market":"시장성·업황·모멘텀",
        "macro":"거시·금리·환율·업황 민감도",
        "risk":"공시·감사·소송·시장무결성 리스크",
        "credit_collateral":"담보·보증·우발채무·신용보강",
        "customer_contract":"고객계약·수주·매출채권 회수",
        "facility_leasing":"CAPEX·설비·리스 회수 가능성",
        "tech":"특허/IP·기술차별성·사업화 연결성",
    }.get(agent, agent)
    bits = []
    if agent == "finance":
        for k in ["sales_growth","operating_margin","interest_coverage","ocf_coverage","debt_ratio","current_ratio","net_debt_ebitda"]:
            if k in vals: bits.append(f"{k}={vals[k]}")
    elif agent == "tech":
        for k in ["patent_activity","claim_scope","citation_influence","family_extension","commercialization_bridge","ip_right_status"]:
            if k in vals: bits.append(f"{k}={vals[k]}")
    elif agent == "liquidity":
        for k in ["adv_20d","adv_60d","turnover","amihud_illiquidity","position_capacity","liquidity_pressure"]:
            if k in vals: bits.append(f"{k}={vals[k]}")
    else:
        bits = [f"{m['name']}={m['value']}" for m in snapshots[:5]]
    data_text = "; ".join(bits[:6]) if bits else "가용 원천 파일 수와 행 수"
    return f"{company}의 {agent_ko} 원천 CSV/JSON을 기준으로 {data_text}를 확인했습니다. Agent 도메인 신호는 {label}({round(signal,4)})이며 최종 승인 판단은 Auditor/Chair에서 수행합니다."


def top_terms(corpus: str, candidates: list[str]) -> list[str]:
    counts = []
    low = corpus.lower()
    for c in candidates:
        counts.append((low.count(c.lower()), c))
    return [c for n, c in sorted(counts, reverse=True) if n > 0]


def pad_unique(items: list[str], fillers: list[str], n: int) -> list[str]:
    out: list[str] = []
    for x in items + fillers:
        s = str(x or "").strip()
        if s and s not in out:
            out.append(s)
        if len(out) >= n:
            break
    return out


def fmt(v: Any) -> str:
    if isinstance(v, float): return f"{v:,.4g}"
    return str(v)


def unit_of(snapshot: dict[str, Any]) -> str:
    return str(snapshot.get("unit") or "").strip()


def value_unit(vals: dict[str, Any], snaps: dict[str, dict[str, Any]], name: str, precision: int = 4) -> str:
    if name not in vals:
        return "확인 제한"
    v = vals[name]
    u = unit_of(snaps.get(name, {}))
    if isinstance(v, float):
        txt = f"{v:,.{precision}g}"
    else:
        txt = str(v)
    return f"{txt}{u}" if u else txt


def snapshot_maps(snapshots: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    vals = value_by_name(snapshots)
    snaps = {str(m.get("name")): m for m in snapshots}
    return vals, snaps


def add_if(items: list[str], text: str | None) -> None:
    if text:
        text = text.strip()
        if text and text not in items:
            items.append(text)


def build_findings_and_risks(agent: str, snapshots: list[dict[str, Any]], comp: dict[str, Any], signal: float, corpus: str):
    """Build interpretive Korean findings/risks only from observed data.

    The returned sentences must not explain DMA, file paths, formulas, or source mechanics.
    They interpret what the numeric/text observations mean in the Agent's business domain.
    """
    vals, snaps = snapshot_maps(snapshots)
    findings: list[str] = []
    risks: list[str] = []
    conditions: list[str] = []
    followups: list[str] = []
    gaps: list[str] = []

    if agent == "finance":
        sg, om = safe_float(vals.get("sales_growth")), safe_float(vals.get("operating_margin"))
        ic, ocf = safe_float(vals.get("interest_coverage")), safe_float(vals.get("ocf_coverage"))
        dr, cr, nde = safe_float(vals.get("debt_ratio")), safe_float(vals.get("current_ratio")), safe_float(vals.get("net_debt_ebitda"))
        if sg is not None and om is not None:
            add_if(findings, f"매출성장률 {value_unit(vals, snaps, 'sales_growth')}와 영업이익률 {value_unit(vals, snaps, 'operating_margin')}가 함께 양수이면 외형 성장과 본업 수익성이 동시에 유지된 것으로 해석할 수 있습니다.")
        if ic is not None:
            add_if(findings, f"이자보상배율 {value_unit(vals, snaps, 'interest_coverage')}는 영업이익이 이자비용을 몇 배 감당하는지를 보여주므로, 1배 초과 여부가 상환능력 판단의 핵심 기준입니다.")
        if ocf is not None:
            add_if(findings, f"OCF coverage {value_unit(vals, snaps, 'ocf_coverage')}는 차입금 대비 영업현금흐름의 직접 상환 여력을 보여주며, 이자보상배율과 함께 보면 회계이익과 현금흐름의 차이를 분리할 수 있습니다.")
        if dr is not None and cr is not None:
            add_if(findings, f"부채비율 {value_unit(vals, snaps, 'debt_ratio')}와 유동비율 {value_unit(vals, snaps, 'current_ratio')}를 같이 보면 장기 레버리지 부담과 단기 유동성 완충을 동시에 확인할 수 있습니다.")
        if nde is not None:
            add_if(findings, f"순차입금/EBITDA {value_unit(vals, snaps, 'net_debt_ebitda')}는 영업창출력으로 순차입금을 회수하는 데 필요한 배수를 의미합니다.")
        if dr is not None and dr >= 150:
            add_if(risks, f"부채비율 {value_unit(vals, snaps, 'debt_ratio')}는 자본 대비 부채 부담이 큰 구간이므로 신규 여신에서는 한도·만기·담보 조건을 보수적으로 볼 필요가 있습니다.")
        if cr is not None and cr < 100:
            add_if(risks, f"유동비율 {value_unit(vals, snaps, 'current_ratio')}는 100% 미만이므로 유동자산만으로 단기부채를 모두 덮기 어려운 구조일 수 있습니다.")
        if ocf is not None and ocf < 0.2:
            add_if(risks, f"OCF coverage {value_unit(vals, snaps, 'ocf_coverage')}는 현금흐름 기준 상환 여력이 약한 편이라 차환 계획과 만기구조 확인이 중요합니다.")
        if nde is not None and nde >= 4:
            add_if(risks, f"순차입금/EBITDA {value_unit(vals, snaps, 'net_debt_ebitda')}는 영업창출력 대비 차입금 부담이 큰 구간이므로 재무약정과 차입금 만기분포를 함께 봐야 합니다.")
        if ic is not None and ic < 1.5:
            add_if(risks, f"이자보상배율 {value_unit(vals, snaps, 'interest_coverage')}는 이자비용 흡수력이 낮은 구간이므로 금리 상승 시 손익 부담이 커질 수 있습니다.")
        conditions += ["차입금 만기구조와 1년 내 상환부담 확인", "OCF coverage와 이자보상배율의 원천 주석 대조", "담보·보증 보강 필요 여부 확인"]

    elif agent == "valuation":
        per, pbr, ev = safe_float(vals.get("per")), safe_float(vals.get("pbr")), safe_float(vals.get("ev_ebitda"))
        floor, ceil, dil = safe_float(vals.get("fair_value_floor")), safe_float(vals.get("fair_value_ceiling")), safe_float(vals.get("dilution_overhang"))
        if per is not None:
            add_if(findings, f"PER {value_unit(vals, snaps, 'per')}는 현재 가격이 순이익의 몇 배로 거래되는지를 보여주므로, 이익 성장성 없이 높아질수록 밸류에이션 부담이 커집니다.")
        if pbr is not None:
            add_if(findings, f"PBR {value_unit(vals, snaps, 'pbr')}는 장부자본 대비 시장가격의 프리미엄을 의미하며, 높을수록 미래 수익성 기대가 이미 가격에 반영된 것으로 볼 수 있습니다.")
        if ev is not None:
            add_if(findings, f"EV/EBITDA {value_unit(vals, snaps, 'ev_ebitda')}는 차입금 구조를 포함한 기업가치가 영업현금창출력 대비 어느 정도인지를 보여줍니다.")
        if floor is not None and ceil is not None:
            add_if(findings, f"공정가치 하단 {value_unit(vals, snaps, 'fair_value_floor')}와 상단 {value_unit(vals, snaps, 'fair_value_ceiling')}의 간격은 회수 가능성 검토 시 안전마진 범위를 보여줍니다.")
        if dil is not None:
            add_if(findings, f"희석/오버행 {value_unit(vals, snaps, 'dilution_overhang')}는 잠재주식이나 전환증권이 기존 주주가치에 미칠 수 있는 부담을 나타냅니다.")
        if per is not None and per >= 25:
            add_if(risks, f"PER {value_unit(vals, snaps, 'per')}는 이익 대비 가격 부담이 큰 구간이어서 실적 둔화 시 평가배수 축소 위험이 있습니다.")
        if pbr is not None and pbr >= 3:
            add_if(risks, f"PBR {value_unit(vals, snaps, 'pbr')}는 자본 대비 높은 프리미엄을 의미하므로 ROE 유지 여부가 핵심 리스크입니다.")
        if ev is not None and ev >= 12:
            add_if(risks, f"EV/EBITDA {value_unit(vals, snaps, 'ev_ebitda')}는 영업창출력 대비 기업가치 부담이 커질 수 있는 구간입니다.")
        if dil is not None and dil > 0:
            add_if(risks, f"희석/오버행 {value_unit(vals, snaps, 'dilution_overhang')}가 존재하면 향후 주당가치와 회수 조건을 보수적으로 검토해야 합니다.")
        conditions += ["peer multiple의 기준 기업군 확인", "잠재주식·전환증권·상환전환 조건 확인", "공정가치 산정의 기준 이익과 주식수 확인"]

    elif agent == "liquidity":
        adv20, adv60, cap = safe_float(vals.get("adv_20d")), safe_float(vals.get("adv_60d")), safe_float(vals.get("position_capacity"))
        turn, ami, press = safe_float(vals.get("turnover")), safe_float(vals.get("amihud_illiquidity")), safe_float(vals.get("liquidity_pressure"))
        if adv20 is not None and cap is not None:
            add_if(findings, f"20일 평균 거래대금 {value_unit(vals, snaps, 'adv_20d')}와 편입 가능 금액 {value_unit(vals, snaps, 'position_capacity')}를 함께 보면 실제 매수·매도 집행 가능한 규모를 추정할 수 있습니다.")
        if adv60 is not None:
            add_if(findings, f"60일 평균 거래대금 {value_unit(vals, snaps, 'adv_60d')}는 단기 거래대금이 일시적인지 중기 유동성으로 이어지는지 비교하는 기준입니다.")
        if turn is not None:
            add_if(findings, f"회전율 {value_unit(vals, snaps, 'turnover')}는 상장주식 대비 실제 거래 활성도를 보여주며, 낮을수록 포지션 진입·청산 시간이 길어질 수 있습니다.")
        if ami is not None:
            add_if(findings, f"Amihud illiquidity {value_unit(vals, snaps, 'amihud_illiquidity')}는 거래대금 대비 가격충격 민감도를 나타내므로 작을수록 대량거래 부담이 낮습니다.")
        if press is not None:
            add_if(findings, f"유동성 소화 압력 {value_unit(vals, snaps, 'liquidity_pressure')}는 편입 규모가 시장 거래대금에 주는 부담을 index로 보여줍니다.")
        if adv20 is not None and adv20 < 1e10:
            add_if(risks, f"20일 평균 거래대금 {value_unit(vals, snaps, 'adv_20d')}는 대형 포지션을 빠르게 소화하기에는 제한적일 수 있습니다.")
        if cap is not None and adv20 is not None and cap > adv20 * 0.1:
            add_if(risks, f"편입 가능 금액 {value_unit(vals, snaps, 'position_capacity')}이 거래대금 대비 커지면 진입·청산 과정에서 시장충격이 커질 수 있습니다.")
        if ami is not None and ami > 0:
            add_if(risks, f"Amihud illiquidity {value_unit(vals, snaps, 'amihud_illiquidity')}가 존재하므로 같은 거래대금에서도 가격충격 비용을 별도 반영해야 합니다.")
        if press is not None and press >= 50:
            add_if(risks, f"유동성 소화 압력 {value_unit(vals, snaps, 'liquidity_pressure')}는 편입·리밸런싱 시 거래비용과 슬리피지 관리가 필요한 수준입니다.")
        conditions += ["편입 한도와 참여율 가정 확인", "20일·60일 거래대금의 일시성 여부 확인", "리밸런싱·손실제한 조건 확인"]

    elif agent == "market":
        m1, m3, m6, rel = safe_float(vals.get("momentum_1m")), safe_float(vals.get("momentum_3m")), safe_float(vals.get("momentum_6m")), safe_float(vals.get("sector_relative"))
        att = safe_float(vals.get("attention_event"))
        if m1 is not None:
            add_if(findings, f"1개월 모멘텀 {value_unit(vals, snaps, 'momentum_1m')}는 최근 단기 가격 반응의 강도를 보여줍니다.")
        if m3 is not None and m6 is not None:
            trend = "이어지고" if (m3 >= 0 and m6 >= 0) else "엇갈리고"
            add_if(findings, f"3개월 모멘텀 {value_unit(vals, snaps, 'momentum_3m')}와 6개월 모멘텀 {value_unit(vals, snaps, 'momentum_6m')}가 {trend} 있어 단기 반등인지 중기 추세인지 구분할 수 있습니다.")
        if rel is not None:
            add_if(findings, f"업종 대비 상대 모멘텀 {value_unit(vals, snaps, 'sector_relative')}는 개별 종목 흐름이 반도체/시장 벤치마크보다 강한지 약한지를 보여줍니다.")
        if att is not None:
            add_if(findings, f"뉴스·관심 이벤트 {value_unit(vals, snaps, 'attention_event')}은 가격 모멘텀의 배경에 수급·정보 이벤트가 동반됐는지 확인하는 보조 지표입니다.")
        if m1 is not None and abs(m1) >= 20:
            add_if(risks, f"1개월 모멘텀 {value_unit(vals, snaps, 'momentum_1m')}는 단기 변동이 큰 구간이어서 추격 매수·진입가 리스크가 커질 수 있습니다.")
        if m3 is not None and m6 is not None and (m3 * m6 < 0):
            add_if(risks, f"3개월과 6개월 모멘텀 방향이 다르면 추세 전환 또는 일시 반등 가능성을 분리해 봐야 합니다.")
        if rel is not None and rel < 0:
            add_if(risks, f"상대 모멘텀 {value_unit(vals, snaps, 'sector_relative')}가 음수이면 업종 흐름 대비 약세가 지속될 수 있습니다.")
        if att is not None and att >= 1:
            add_if(risks, f"뉴스·관심 이벤트가 존재하면 가격 반응이 실적 기반인지 이벤트성 수급인지 구분해야 합니다.")
        conditions += ["1개월·3개월·6개월 수익률의 기준일 확인", "벤치마크/업종 상대수익률 산정 기준 확인", "뉴스 이벤트와 실적 이벤트 구분"]

    elif agent == "macro":
        ir, fx, sp, cyc, stress = [safe_float(vals.get(k)) for k in ["interest_rate_regime","fx_regime","credit_spread","semiconductor_cycle","macro_stress"]]
        if ir is not None:
            add_if(findings, f"금리 국면 {value_unit(vals, snaps, 'interest_rate_regime')}는 할인율과 차입비용을 통해 설비투자·밸류에이션에 영향을 줍니다.")
        if fx is not None:
            add_if(findings, f"환율 민감도 {value_unit(vals, snaps, 'fx_regime')}는 수출 매출과 원재료·장비 도입비용을 동시에 흔들 수 있습니다.")
        if sp is not None:
            add_if(findings, f"신용스프레드 {value_unit(vals, snaps, 'credit_spread')}는 자금시장 위험선호와 차입 여건의 변화를 보여줍니다.")
        if cyc is not None:
            add_if(findings, f"반도체 사이클 {value_unit(vals, snaps, 'semiconductor_cycle')}은 업황 회복·둔화가 기업 실적에 반영될 가능성을 보여줍니다.")
        if stress is not None:
            add_if(findings, f"시장 스트레스 {value_unit(vals, snaps, 'macro_stress')}는 변동성 확대와 위험자산 선호 약화를 나타내는 보조 지표입니다.")
        if ir is not None and ir > 0:
            add_if(risks, f"금리 부담이 높아지면 할인율 상승과 이자비용 증가가 동시에 발생할 수 있습니다.")
        if sp is not None and sp > 0:
            add_if(risks, f"신용스프레드 확대는 차환비용 상승과 여신조건 강화로 이어질 수 있습니다.")
        if stress is not None and stress > 0:
            add_if(risks, f"시장 스트레스가 높을수록 주가 변동성·유동성 위축·위험회피가 동반될 수 있습니다.")
        conditions += ["금리·환율 기준일 확인", "반도체 업황 proxy와 기업 매출 민감도 연결", "신용스프레드와 차환비용 영향 확인"]

    elif agent == "risk":
        for k, label in [("audit_opinion","감사의견"),("going_concern","계속기업"),("litigation_sanction","소송·제재"),("unfaithful_disclosure","불성실공시"),("trading_halt_warning","거래정지·관리종목"),("restatement_correction","정정공시")]:
            if k in vals:
                add_if(findings, f"{label} 관련 이벤트 {value_unit(vals, snaps, k)}은 공시 신뢰도와 자본시장 접근성 검토에 직접 연결됩니다.")
        hard, flags = has_hard_gate(corpus)
        if flags:
            add_if(risks, f"{', '.join(flags[:5])} 표현은 단순 주의가 아니라 심사 보류·조건 강화로 이어질 수 있는 hard-gate 후보입니다.")
        for k, label in [("audit_opinion","감사의견"),("going_concern","계속기업"),("trading_halt_warning","거래정지·관리종목"),("restatement_correction","정정공시")]:
            if safe_float(vals.get(k), 0) and safe_float(vals.get(k), 0) > 0:
                add_if(risks, f"{label} 이벤트가 있으면 재무 수치보다 공시의 확정성·최근성·해소 여부를 먼저 확인해야 합니다.")
        conditions += ["감사의견 및 계속기업 주석 최신 원문 확인", "거래정지·관리종목·불성실공시 지정 여부 확인", "정정공시의 사유와 재무제표 영향 확인"]

    elif agent == "credit_collateral":
        for k, label in [("pledged_assets","담보제공자산"),("guarantees","보증·지급보증"),("contingent_liabilities","우발채무·약정"),("collateral_coverage","담보 커버리지"),("covenant_or_commitment_risk","약정·제한조건")]:
            if k in vals:
                add_if(findings, f"{label} {value_unit(vals, snaps, k)}은 여신 회수 가능성과 신용보강 수준을 판단하는 핵심 근거입니다.")
        if safe_float(vals.get("contingent_liabilities"), 0) and safe_float(vals.get("contingent_liabilities"), 0) > 0:
            add_if(risks, f"우발채무·약정 {value_unit(vals, snaps, 'contingent_liabilities')}은 실제 채무로 전환될 수 있어 한도 산정 시 보수적으로 반영해야 합니다.")
        if safe_float(vals.get("covenant_or_commitment_risk"), 0) and safe_float(vals.get("covenant_or_commitment_risk"), 0) > 0:
            add_if(risks, f"약정·제한조건 {value_unit(vals, snaps, 'covenant_or_commitment_risk')}은 차입금 조기상환·추가담보 요구 가능성과 연결될 수 있습니다.")
        conditions += ["담보 금액·순위·설정 가능 여부 확인", "보증 상대방과 만기 확인", "우발채무의 현실화 가능성 확인"]

    elif agent == "customer_contract":
        for k, label in [("major_customer_dependency","주요 고객 집중도"),("order_backlog","수주잔고"),("supply_contract_signal","공급계약"),("receivable_collection_risk","매출채권 회수 리스크"),("commercialization_proof","양산·제품 적용 근거")]:
            if k in vals:
                add_if(findings, f"{label} {value_unit(vals, snaps, k)}은 매출 지속성, 회수 가능성, 사업화 단계 판단에 연결됩니다.")
        if safe_float(vals.get("major_customer_dependency"), 0) and safe_float(vals.get("major_customer_dependency"), 0) >= 30:
            add_if(risks, f"주요 고객 집중도 {value_unit(vals, snaps, 'major_customer_dependency')}는 특정 고객 이탈 시 매출 변동성이 커질 수 있음을 의미합니다.")
        if safe_float(vals.get("receivable_collection_risk"), 0) and safe_float(vals.get("receivable_collection_risk"), 0) > 0:
            add_if(risks, f"매출채권 회수 리스크 {value_unit(vals, snaps, 'receivable_collection_risk')}는 매출이 현금으로 전환되는 속도와 대손 가능성을 함께 봐야 하는 항목입니다.")
        conditions += ["주요 고객별 매출 비중 확인", "수주잔고의 납기·해지조건 확인", "매출채권 연령분석과 대손충당금 확인"]

    elif agent == "facility_leasing":
        for k, label in [("capex_intensity","CAPEX intensity"),("ppe_asset_base","유형자산 기반"),("lease_liability","리스부채·사용권자산"),("residual_value_proxy","잔존가치 proxy"),("g2b_reference","G2B/입찰 참조")]:
            if k in vals:
                add_if(findings, f"{label} {value_unit(vals, snaps, k)}은 설비금융에서 자금용도, 담보성, 회수 가능성을 판단하는 근거입니다.")
        if safe_float(vals.get("lease_liability"), 0) and safe_float(vals.get("lease_liability"), 0) > 0:
            add_if(risks, f"리스부채·사용권자산 {value_unit(vals, snaps, 'lease_liability')}은 기존 리스 부담이 추가 설비금융 여력에 영향을 줄 수 있음을 의미합니다.")
        if "residual_value_proxy" not in vals:
            add_if(risks, "잔존가치 proxy가 부족하면 장비 회수·재판매 가능성을 가격 근거로 확정하기 어렵습니다.")
        conditions += ["장비 목록·견적·소유권 확인", "보험 및 담보권 설정 가능 여부 확인", "잔존가치와 중고시장 회수 가능성 확인"]

    elif agent == "tech":
        for k, label in [("patent_activity","특허 활동"),("claim_scope","청구항 범위"),("citation_influence","인용 영향"),("family_extension","패밀리/해외 확장"),("commercialization_bridge","사업화 연결"),("ip_right_status","권리상태 안정성")]:
            if k in vals:
                add_if(findings, f"{label} {value_unit(vals, snaps, k)}은 기술의 권리범위·영향력·사업화 가능성을 분리해 검토하는 근거입니다.")
        if safe_float(vals.get("citation_influence"), 0) == 0:
            add_if(risks, "인용 영향 근거가 약하면 특허가 후속 기술에 미친 파급력을 보수적으로 해석해야 합니다.")
        if safe_float(vals.get("commercialization_bridge"), 0) == 0:
            add_if(risks, "사업화 연결 근거가 약하면 기술/IP가 실제 고객 채택·제품·매출로 이어졌는지 추가 확인이 필요합니다.")
        conditions += ["핵심 특허 권리상태와 청구항 범위 확인", "고객 채택·양산·제품 적용 근거 확인", "특허 소유권·전용실시권 변동 확인"]

    else:
        for m in snapshots[:5]:
            name = str(m.get("name"))
            val = m.get("value")
            unit = unit_of(m)
            add_if(findings, f"{name} {val}{unit}은 해당 도메인의 최신 상태를 보여주는 핵심 관찰치입니다.")

    if not findings:
        add_if(findings, "읽을 수 있는 정량 관찰치가 제한적이어서 텍스트 근거 중심의 보수적 해석이 필요합니다.")
    if not risks:
        add_if(risks, "명확한 부정 수치가 적더라도 기간·단위·원천이 다르면 동일 기준으로 재정렬한 뒤 판단해야 합니다.")
    # Fill to five with domain-specific, non-DMA, non-path interpretive sentences.
    generic_fillers = {
        "finance": ["성장성·수익성·현금흐름·레버리지는 같은 방향으로 움직이지 않을 수 있으므로 상환능력은 복수 지표로 함께 판단해야 합니다.", "이익 지표가 양호해도 현금흐름과 만기구조가 약하면 여신 조건은 보수적으로 설정해야 합니다."],
        "valuation": ["높은 배수는 성장 기대를 반영하지만 실적 하향 시 평가배수 조정 위험이 커집니다.", "공정가치 범위는 기준 이익·peer 선택·희석 가정에 따라 크게 달라질 수 있습니다."],
        "liquidity": ["거래대금과 회전율이 낮으면 원하는 가격에 진입·청산하기 어려울 수 있습니다.", "포트폴리오 편입 검토에서는 수익률보다 먼저 집행 가능 규모와 시장충격을 확인해야 합니다."],
        "market": ["단기 모멘텀이 강해도 중기 모멘텀이 약하면 이벤트성 반등일 가능성을 점검해야 합니다.", "업종 대비 상대수익률은 종목 고유 요인과 반도체 사이클 요인을 구분하는 데 유용합니다."],
        "macro": ["금리·환율·신용스프레드는 실적과 밸류에이션에 동시에 영향을 줄 수 있습니다.", "거시 변수는 기업 고유 경쟁력보다 국면 전환에 따른 민감도를 보는 보조 축입니다."],
        "risk": ["공시 리스크는 발생 여부뿐 아니라 해소 여부와 최근성이 중요합니다.", "감사·정정·거래정지 관련 이벤트는 재무 수치보다 우선 확인해야 하는 심사 제약입니다."],
        "credit_collateral": ["담보와 보증은 금액뿐 아니라 순위·상대방·만기·실행 가능성이 함께 확인되어야 합니다.", "우발채무와 약정은 현재 부채가 아니어도 신용한도 산정에서 보수적으로 반영해야 합니다."],
        "customer_contract": ["수주잔고는 매출 지속성의 근거가 될 수 있지만 납기·취소조건·마진 확인이 필요합니다.", "매출채권 회수 리스크는 매출 성장과 현금흐름의 괴리를 설명할 수 있습니다."],
        "facility_leasing": ["설비금융은 CAPEX 규모보다 장비 식별성·소유권·담보권·잔존가치가 더 중요할 수 있습니다.", "특수 장비는 중고시장 회수 가능성이 낮으면 담보가치를 보수적으로 봐야 합니다."],
        "tech": ["특허 건수는 기술활동의 규모를 보여주지만 권리범위와 사업화 연결 없이는 가치로 단정할 수 없습니다.", "인용·패밀리·권리상태는 기술 영향력과 방어력을 나누어 보는 보조 근거입니다."],
    }.get(agent, ["기간·단위·원천이 다르면 같은 값이라도 해석이 달라질 수 있습니다."])
    findings = pad_unique(findings, generic_fillers, 5)
    risks = pad_unique(risks, generic_fillers, 5)
    conditions = pad_unique(conditions, ["핵심 수치의 단위·기간·상대방 확인", "부정 방향 지표의 원천값 재검증"], 3)
    followups = pad_unique(followups, ["원천 CSV/JSON의 최신 기준일 확인", "필요 시 최신 공시 원문으로 누락 항목 보완"], 3)
    # Safety: remove method/path-like wording from public findings/risks.
    banned_bits = ["data/", "csv", "json", "domain_signal", "DMA", "dma", "Auditor", "auditor", "관찰치", "방향 신호", "원천 텍스트"]
    findings = [x for x in findings if not any(b in x for b in banned_bits)]
    risks = [x for x in risks if not any(b in x for b in banned_bits)]
    safe_fillers = generic_fillers + [
        "해당 지표는 단독으로 결론을 내리기보다 같은 기간의 보조 지표와 함께 해석해야 합니다.",
        "값의 방향성이 우호적이어도 변동성·상대 기준·최근성에 따라 실무 판단은 달라질 수 있습니다.",
        "동일 업종 내 상대 수준을 함께 보면 절대값만 볼 때보다 과대·과소 해석을 줄일 수 있습니다.",
        "최근 수치가 과거 흐름과 다르면 일회성 요인과 구조적 변화 가능성을 구분해야 합니다.",
        "수치의 크기뿐 아니라 기간, 지속성, 상대 비교가 실무 해석의 핵심입니다.",
    ]
    findings = pad_unique(findings, safe_fillers, 5)
    risks = pad_unique(risks, safe_fillers, 5)
    return findings[:5], risks[:5], conditions[:5], followups[:5], gaps


def count_source_files_from_corpus(corpus: str) -> int:
    return len(re.findall(r"\.(csv|json|md|txt)\b", corpus, re.I))


def sanitize_no_null(value: Any) -> Any:
    if value is None:
        return "확인 필요"
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return "확인 필요"
        return value
    if isinstance(value, dict):
        # remove all verbose/reference/runtime/schema keys from final compact output
        banned = {"schema_version", "runtime", "method_references", "references", "paper_basis", "domain_signal_meaning", "formula_catalog_file", "signal_formula"}
        return {str(k): sanitize_no_null(v) for k, v in value.items() if k not in banned}
    if isinstance(value, list):
        return [sanitize_no_null(v) for v in value]
    if isinstance(value, str) and value.strip().upper() in {"N/A", "NA", "NULL", "NONE"}:
        return "확인 필요"
    return value


def build_specialist_output(agent: str, company: str, ticker: str, field: str, sources: list[SourceFile]) -> dict[str, Any]:
    snapshots, comp, signal = build_component_signals(agent, sources)
    corpus = text_corpus(sources)
    hard, hard_flags = has_hard_gate(corpus)
    if agent == "risk" and hard:
        signal = min(signal, -0.65)
    elif agent != "risk" and hard and agent in {"liquidity", "market", "valuation", "jb_business"}:
        signal = min(signal, -0.25)
    label = signal_to_label(signal, insufficient=(not sources))
    findings, risks, conditions, followups, gaps = build_findings_and_risks(agent, snapshots, comp, signal, corpus)
    weights = evidence_prior_weights(agent, comp, snapshots)
    output = {
        "agent": agent,
        "company": {"name": company, "ticker": ticker or "", "field": field},
        "as_of": current_kst_date().isoformat(),
        "data_cut_off": current_data_cut_off(),
        "summary": build_korean_summary(agent, company, label, signal, snapshots),
        "domain_label": label,
        "domain_signal": round(signal, 4),
        "metric_snapshots": snapshots,
        "component_signals": comp,
        "component_weights": weights,
        "key_findings": findings,
        "key_risks": risks,
        "condition_candidates": conditions,
        "required_followups": followups,
        "data_gaps": gaps,
        "hard_gate_flags": hard_flags if hard else [],
        "dma_inputs": {
            "candidate_model_name": f"{agent}_agent_model",
            "data_coverage": round(min(1.0, len(sources) / 10.0), 4),
            "source_authority_score": source_authority(agent, sources),
            "recency_score": recency_score(sources),
            "conflict_count": 0,
            "missing_critical_count": 0 if sources else 1,
            "history_used": False,
            "prior_policy": "component_evidence_prior_until_realized_outcome_history_is_available",
            "forgetting_factor_alpha": 0.99,
        },
        "auditor_handoff": {
            "file_contract": "single Korean compact JSON per Specialist Agent; JB Business additionally writes a small bridge JSON",
            "final_decision_reserved_for": "auditor_and_chair",
            "can_be_used_as_dma_candidate_model": True,
        },
    }
    return sanitize_no_null(output)


def source_authority(agent: str, sources: list[SourceFile]) -> float:
    if not sources:
        return 0.0
    text = " ".join(Path(s.path).name.lower() for s in sources)
    score = 0.55
    if "dart" in text or "공시" in text or "intake" in text:
        score += 0.20
    if any(s.suffix == ".csv" for s in sources):
        score += 0.10
    if any(s.suffix == ".json" for s in sources):
        score += 0.10
    if agent == "tech" and ("kipris" in text or "patent" in text or "claim" in text or "citation" in text):
        score += 0.10
    return round(min(1.0, score), 4)


def recency_score(sources: list[SourceFile]) -> float:
    if not sources:
        return 0.0
    today = current_kst_date()
    dates = []
    for sf in sources:
        if sf.rows:
            for r in sf.rows[:2000]:
                for v in r.values():
                    d = maybe_date(v)
                    if d:
                        dates.append(d)
        if sf.text:
            for m in re.finditer(r"20\d{2}[-./]?\d{0,2}[-./]?\d{0,2}", sf.text[:20000]):
                d = maybe_date(m.group(0))
                if d:
                    dates.append(d)
    if not dates:
        return 0.65
    latest = max(dates)
    days = max(0, (today - latest).days)
    return round(max(0.2, min(1.0, 1.0 - days / 730.0)), 4)


def extract_signal(obj: Any) -> float:
    if not isinstance(obj, dict): return 0.0
    sig = obj.get("domain_signal", 0.0)
    if isinstance(sig, dict): sig = sig.get("value", 0.0)
    return round(clamp(safe_float(sig, 0.0) or 0.0), 4)


def extract_label(obj: Any) -> str:
    if not isinstance(obj, dict): return "insufficient"
    return str(obj.get("domain_label") or signal_to_label(extract_signal(obj))).lower()


def build_jb_business_outputs(company: str, ticker: str, field: str, jb_sources: list[SourceFile], upstream: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    upstream_signals = {a: extract_signal(v.get("json")) for a, v in upstream.items() if v.get("exists")}
    upstream_labels = {a: extract_label(v.get("json")) for a, v in upstream.items() if v.get("exists")}
    risk_sig = upstream_signals.get("risk", 0.0)
    hard_gate = risk_sig <= -0.60 or any(extract_label(v.get("json")) == "critical" for v in upstream.values())
    affiliate_fit: dict[str, Any] = {}
    for affiliate, models in AFFILIATE_SIGNAL_MODELS.items():
        sigs: dict[str, float] = {}
        for model in models:
            if model == "jb_group_strategy":
                sigs[model] = 0.20 if jb_sources else 0.0
            elif model in upstream_signals:
                sigs[model] = upstream_signals[model]
        weights = equal_weights(sigs.keys())
        sig = weighted_average(sigs, weights)
        if hard_gate and affiliate != "JB금융지주":
            sig = min(sig, -0.20)
        affiliate_fit[affiliate] = {
            "domain_signal": sig,
            "domain_label": signal_to_label(sig, insufficient=not sigs),
            "candidate_opinion": affiliate_opinion(affiliate, sig, hard_gate),
            "dma_component_models": sigs,
            "dma_component_weights": weights,
            "basis": affiliate_basis(affiliate),
        }
    best = sorted(affiliate_fit.items(), key=lambda kv: kv[1]["domain_signal"], reverse=True)[0] if affiliate_fit else ("JB금융지주", {"domain_signal": 0.0})
    portfolio_components = {k: upstream_signals[k] for k in ("liquidity", "risk", "market") if k in upstream_signals}
    portfolio_weights = equal_weights(portfolio_components.keys())
    portfolio_signal = weighted_average(portfolio_components, portfolio_weights)
    if hard_gate:
        portfolio_signal = min(portfolio_signal, -0.20)
    overall_models = {"affiliate_" + k: v["domain_signal"] for k, v in affiliate_fit.items()}
    overall_signal = weighted_average(overall_models, equal_weights(overall_models.keys())) if overall_models else 0.0
    overall_label = signal_to_label(overall_signal, insufficient=not upstream_signals)
    bridge = {
        "company": {"name": company, "ticker": ticker or "", "field": field},
        "as_of": current_kst_date().isoformat(),
        "data_cut_off": current_data_cut_off(),
        "upstream_matrix": {a: {"exists": v.get("exists", False), "path": v.get("path", ""), "domain_label": upstream_labels.get(a, "insufficient"), "domain_signal": upstream_signals.get(a, 0.0), "source_as_of": (v.get("json") or {}).get("as_of", "") if isinstance(v.get("json"), dict) else "", "source_data_cut_off": (v.get("json") or {}).get("data_cut_off", "") if isinstance(v.get("json"), dict) else ""} for a, v in upstream.items()},
        "affiliate_fit": affiliate_fit,
        "asset_management_portfolio_fit": {
            "domain_signal": portfolio_signal,
            "domain_label": signal_to_label(portfolio_signal, insufficient=not portfolio_components),
            "component_models": portfolio_components,
            "component_weights": portfolio_weights,
        },
        "hard_gate_constraint": {"triggered": hard_gate, "risk_signal": risk_sig, "policy": "risk hard-gate is reviewed as a separate constraint"},
    }
    read_count = sum(1 for v in upstream.values() if v.get('exists'))
    findings = [
        f"10개 specialist 결과 중 {read_count}개가 연결되어 계열사별 검토 축을 구성했습니다.",
        f"가장 높은 계열사 적합 후보는 {best[0]}이며, 해당 후보는 {affiliate_basis(best[0])}에 우선 연결됩니다.",
        f"JB자산운용 검토 축은 유동성·공시리스크·시장성을 함께 반영해 포트폴리오 편입 가능성을 분리해 봅니다.",
        f"Risk 신호 {round(risk_sig,4)}는 계열사 배분보다 먼저 보류·조건 강화 필요성을 판단하는 제약 조건으로 사용됩니다.",
        "복수 계열사가 동시에 검토 가능하면 주관 계열사와 보조 계열사를 나누어 조건부 자료 요청 범위를 정할 수 있습니다.",
    ]
    risks = [
        "공시·감사·거래정지 관련 중대 리스크가 있으면 다른 우호 신호가 있어도 계열사 실행 조건을 먼저 강화해야 합니다.",
        "상위 Agent 결과의 기준일·단위·기간이 다르면 계열사별 적합도 비교가 왜곡될 수 있습니다.",
        "법령/API/업권 여력 정보가 오래되면 실제 실행 가능 계열사와 후보 계열사가 달라질 수 있습니다.",
        "공동검토 구조에서는 주관 계열사, 보조 계열사, 조건 이행 책임을 명확히 나누어야 합니다.",
        "계열사 적합도는 내부 승인 그 자체가 아니므로 조건부 자료 확인 전 실행 판단으로 사용하면 안 됩니다.",
    ]
    output = {
        "agent": "jb_business",
        "company": {"name": company, "ticker": ticker or "", "field": field},
        "as_of": current_kst_date().isoformat(),
        "data_cut_off": current_data_cut_off(),
        "summary": f"{company}의 JB Business Agent는 10개 Specialist compact JSON을 계열사 관점으로 bridge했습니다. 현재 최상위 후보는 {best[0]}이고 전체 bridge domain_label은 {overall_label}({overall_signal})입니다. 최종 승인/조건부/유보/부결은 Auditor와 Chair에서만 결정합니다.",
        "domain_label": overall_label,
        "domain_signal": overall_signal,
        "best_affiliate_fit": best[0],
        "affiliate_fit": affiliate_fit,
        "candidate_opinion_by_affiliate": {k: v["candidate_opinion"] for k, v in affiliate_fit.items()},
        "group_strategy_connection": group_strategy_connection(jb_sources, affiliate_fit),
        "cross_affiliate_review": cross_affiliate_review(affiliate_fit),
        "asset_management_portfolio_fit": bridge["asset_management_portfolio_fit"],
        "key_findings": findings,
        "key_risks": risks,
        "condition_candidates": [
            "주관 계열사와 보조 계열사를 분리하여 조건부 검토 범위 확정",
            "은행/캐피탈 검토 시 차입금 만기구조·담보·보증 조건 확인",
            "자산운용 검토 시 유동성 한도·리밸런싱·손실제한 조건 확인",
            "인베스트먼트 검토 시 IP 권리상태·고객계약·회수전략 확인",
            "금융지주 검토 시 그룹 전략성·평판/규제 리스크·익스포저 관리 확인",
        ],
        "required_followups": [
            "전북은행·광주은행: 상환재원, 차입금 만기구조, 담보/보증 보강 자료",
            "JB우리캐피탈: 설비 목록, 견적, 소유권, 보험, 잔존가치 자료",
            "JB자산운용: 거래대금, 변동성, 편입 한도, 리스크 이벤트 자료",
            "JB인베스트먼트: 특허 권리상태, 고객사 채택, 밸류에이션·회수전략 자료",
            "JB금융지주: 그룹 전략 연결성, 계열사 배분, 공동검토 책임구조 자료",
        ],
        "data_gaps": [],
        "hard_gate_flags": bridge["hard_gate_constraint"],
        "component_signals": {a: {"domain_label": upstream_labels.get(a, "insufficient"), "domain_signal": upstream_signals.get(a, 0.0)} for a in upstream},
        "dma_inputs": {
            "candidate_model_name": "jb_business_agent_model",
            "data_coverage": round(sum(1 for v in upstream.values() if v.get("exists")) / 10.0, 4),
            "source_authority_score": source_authority("jb_business", jb_sources),
            "recency_score": recency_score(jb_sources),
            "conflict_count": 1 if hard_gate and best[1].get("domain_signal", 0) > 0 else 0,
            "missing_critical_count": 10 - sum(1 for v in upstream.values() if v.get("exists")),
            "history_used": False,
            "prior_policy": "equal_prior_by_affiliate_component_until_realized_outcome_history_is_available",
            "forgetting_factor_alpha": 0.99,
        },
        "auditor_handoff": {
            "file_contract": "JB Business compact JSON plus bridge JSON; both are small files and do not restore legacy large packets",
            "final_decision_reserved_for": "auditor_and_chair",
            "can_be_used_as_dma_candidate_model": True,
        },
    }
    return sanitize_no_null(output), sanitize_no_null(bridge)


def affiliate_opinion(affiliate: str, signal: float, hard_gate: bool) -> str:
    if hard_gate and affiliate != "JB금융지주": return "유보·보완요청 후보"
    if signal >= 0.35: return "승인 검토 후보"
    if signal >= 0.05: return "조건부 승인 검토 후보"
    if signal >= -0.35: return "유보·보완요청 후보"
    return "부결 검토 후보"


def affiliate_basis(affiliate: str) -> str:
    return {
        "전북은행":"기업여신 관점: 상환능력, 차입금 구조, 담보·보증, 고객계약 안정성",
        "광주은행":"지역·중소/중견 기업여신 관점: 재무 안정성, 상환재원, 신용보강",
        "JB우리캐피탈":"설비금융·리스 관점: CAPEX, 설비자산, 담보성, 잔존가치, 회수 가능성",
        "JB자산운용":"포트폴리오 편입 관점: 유동성, 시장성, 밸류에이션, 공시 리스크",
        "JB인베스트먼트":"전략투자 관점: 기술/IP, 고객 채택, 성장성, 회수 가능성",
        "JB금융지주":"그룹 전략·계열사 배분·리스크 관제 관점",
    }.get(affiliate, affiliate)


def group_strategy_connection(jb_sources: list[SourceFile], affiliate_fit: dict[str, Any]) -> dict[str, Any]:
    corpus = text_corpus(jb_sources)
    terms = top_terms(corpus, ["기업금융", "투자", "디지털", "미래", "그룹", "리스크", "계열사", "반도체", "딥테크"])
    return {"connected": bool(terms or affiliate_fit), "main_terms": terms[:5], "interpretation": "JB금융지주는 계열사 배분·그룹 전략성·공동 리스크 관제의 조정 주체로 해석됩니다."}


def cross_affiliate_review(affiliate_fit: dict[str, Any]) -> dict[str, Any]:
    candidates = [k for k, v in affiliate_fit.items() if v.get("domain_signal", 0) >= -0.20]
    return {"recommended": len(candidates) >= 2, "candidate_affiliates": candidates[:4], "interpretation": "복수 계열사가 조건부 이상으로 검토 가능하면 공동검토 후보로 유지합니다."}


# =============================================================================
# JB-34 override: unit-safe, data-interpretive compact outputs for all agents
# =============================================================================
# These overrides intentionally appear at the end of the module. Python resolves
# global function names at call time, so build_specialist_output() above uses the
# definitions below when this module is imported by the run_* scripts.

PLACEHOLDER_UNITS_JB34 = {"", "ratio", "numeric_or_mentions", "KRW_or_ratio", "count_or_ratio", "mentions", "N/A", "NA"}


def _jb34_num(value: Any) -> float | None:
    return safe_float(value)


def _jb34_round(value: Any) -> Any:
    x = _jb34_num(value)
    if x is None:
        return value
    # Public compact outputs should be readable; keep two decimals everywhere.
    return round(float(x), 2)


def _jb34_metric_unit(agent: str, name: str, value: Any = None, source: str = "") -> str:
    n = str(name).lower()
    src = str(source).lower()
    x = _jb34_num(value)
    # Price/return/liquidity units
    if n in {"momentum_1m", "momentum_3m", "momentum_6m", "sector_relative", "turnover", "dilution_overhang", "major_customer_dependency", "ip_right_status"}:
        return "%"
    if n in {"sales_growth", "operating_margin", "debt_ratio", "current_ratio"}:
        return "%"
    if n in {"interest_coverage", "ocf_coverage", "net_debt_ebitda", "per", "pbr", "ev_ebitda"}:
        return "배"
    if n in {"adv_20d", "adv_60d", "position_capacity", "order_backlog", "ppe_asset_base", "lease_liability"}:
        return "KRW"
    if n in {"fair_value_floor", "fair_value_ceiling"}:
        return "원/주"
    if n == "amihud_illiquidity":
        return "|수익률|/거래대금"
    if n in {"credit_spread"}:
        return "bp"
    if n in {"liquidity_pressure", "macro_stress", "interest_rate_regime", "fx_regime", "semiconductor_cycle"}:
        return "index"
    # Credit/collateral amounts vs event counts. Manifest-only small numbers are counts, not KRW.
    if n in {"pledged_assets", "guarantees", "contingent_liabilities"}:
        if x is not None and abs(x) >= 1_000_000:
            return "KRW"
        return "건"
    if n == "collateral_coverage":
        return "%"
    if n == "covenant_or_commitment_risk":
        return "건"
    # Customer contract: infer amount/count/ratio from scale and metric meaning.
    if n == "supply_contract_signal":
        if x is not None and abs(x) >= 1_000_000:
            return "KRW"
        return "건"
    if n == "receivable_collection_risk":
        if x is not None and abs(x) >= 1_000_000:
            return "KRW"
        return "%"
    if n == "commercialization_proof":
        return "회" if "keyword" in src else "건"
    # Facility: capex_intensity can be ratio or raw CAPEX amount. Large values are not percentages.
    if n == "capex_intensity":
        if x is not None and abs(x) > 1000:
            return "KRW"
        return "%"
    if n in {"residual_value_proxy", "g2b_reference"}:
        return "회" if "keyword" in src else "건"
    # Risk event/text counts
    if n in {"audit_opinion", "going_concern", "litigation_sanction", "unfaithful_disclosure", "trading_halt_warning", "restatement_correction", "attention_event"}:
        return "회" if "keyword" in src else "건"
    # Tech counts/ratios
    if n in {"patent_activity", "claim_scope", "citation_influence", "family_extension"}:
        return "건"
    if n == "commercialization_bridge":
        return "회" if "keyword" in src else "건"
    return "건"


def _jb34_normalize_value(name: str, value: Any, unit: str) -> Any:
    x = _jb34_num(value)
    if x is None:
        return value
    n = str(name).lower()
    # Convert decimal returns/ratios to percent only when source appears decimal.
    decimal_percent = {"momentum_1m", "momentum_3m", "momentum_6m", "sector_relative", "turnover", "dilution_overhang", "major_customer_dependency", "ip_right_status", "collateral_coverage"}
    if unit == "%" and n in decimal_percent and abs(x) <= 2:
        x *= 100.0
    elif unit == "%" and n in {"sales_growth", "operating_margin", "debt_ratio", "current_ratio", "capex_intensity", "receivable_collection_risk"} and abs(x) <= 2:
        x *= 100.0
    return _jb34_round(x)


def _jb34_source_ref(path: str) -> str:
    return source_ref(path)


def metric_snapshot(name: str, value: Any, unit: str, period: str, formula: str, source: str, interpretation: str) -> dict[str, Any]:
    # Override old metric_snapshot so every Agent gets concrete units and rounded values.
    canonical = _jb34_metric_unit("", name, value, source) if unit in PLACEHOLDER_UNITS_JB34 else unit
    if canonical in PLACEHOLDER_UNITS_JB34:
        canonical = _jb34_metric_unit("", name, value, source)
    return {
        "name": name,
        "value": _jb34_normalize_value(name, value, canonical),
        "unit": canonical,
        "period": period or "최신/가용 데이터",
        "formula": formula,
        "source_refs": [_jb34_source_ref(source)] if source else [],
        "missing": False,
        "interpretation": interpretation,
    }


def _jb34_display_value(vals: dict[str, Any], snaps: dict[str, dict[str, Any]], name: str) -> str:
    if name not in vals:
        return "확인 제한"
    v = vals[name]
    unit = str(snaps.get(name, {}).get("unit") or "").strip()
    x = _jb34_num(v)
    if x is None:
        return f"{v}{unit}" if unit else str(v)
    if unit == "KRW":
        ax = abs(x)
        if ax >= 100_000_000:
            return f"{x/100_000_000:,.2f}억 원"
        if ax >= 10_000:
            return f"{x/10_000:,.2f}만 원"
        return f"{x:,.2f}원"
    if unit == "원/주":
        return f"{x:,.2f}원/주"
    if unit in {"%", "배", "건", "회", "bp", "index", "|수익률|/거래대금"}:
        # Counts should not show .00 if they are integer counts.
        if unit in {"건", "회"} and abs(x - round(x)) < 1e-9:
            return f"{int(round(x)):,}{unit}"
        return f"{x:,.2f}{unit}"
    return f"{x:,.2f}{unit}"


def value_unit(vals: dict[str, Any], snaps: dict[str, dict[str, Any]], name: str, precision: int = 2) -> str:
    return _jb34_display_value(vals, snaps, name)


def _jb34_metric_label(name: str, unit: str = "") -> str:
    return {
        "sales_growth": "매출성장률", "operating_margin": "영업이익률", "interest_coverage": "이자보상배율", "ocf_coverage": "영업현금흐름/이자성차입금", "debt_ratio": "부채비율", "current_ratio": "유동비율", "net_debt_ebitda": "순차입금/EBITDA",
        "per": "PER", "pbr": "PBR", "ev_ebitda": "EV/EBITDA", "fair_value_floor": "공정가치 하단", "fair_value_ceiling": "공정가치 상단", "dilution_overhang": "희석/오버행",
        "adv_20d": "20일 평균 거래대금", "adv_60d": "60일 평균 거래대금", "turnover": "회전율", "amihud_illiquidity": "Amihud 비유동성", "position_capacity": "편입 가능 금액", "liquidity_pressure": "유동성 소화 압력",
        "momentum_1m": "1개월 수익률", "momentum_3m": "3개월 수익률", "momentum_6m": "6개월 수익률", "sector_relative": "업종 대비 상대수익률", "attention_event": "관심도/뉴스 이벤트",
        "interest_rate_regime": "금리 부담 지수", "fx_regime": "환율 민감도", "credit_spread": "신용스프레드", "semiconductor_cycle": "반도체 업황 지수", "macro_stress": "거시 스트레스 지수",
        "audit_opinion": "감사의견 관련 이벤트", "going_concern": "계속기업 관련 표현", "litigation_sanction": "소송·제재 이벤트", "unfaithful_disclosure": "불성실공시 이벤트", "trading_halt_warning": "거래정지·관리종목 이벤트", "restatement_correction": "정정공시 이벤트",
        "pledged_assets": "담보제공자산", "guarantees": "보증·지급보증", "contingent_liabilities": "우발채무·약정", "collateral_coverage": "담보 커버리지", "covenant_or_commitment_risk": "약정·제한조건",
        "major_customer_dependency": "주요 고객 집중도", "order_backlog": "수주잔고", "supply_contract_signal": "공급계약", "receivable_collection_risk": "매출채권 회수 리스크", "commercialization_proof": "양산·제품 적용 근거",
        "capex_intensity": "CAPEX 규모" if unit == "KRW" else "CAPEX intensity", "ppe_asset_base": "유형자산 기반", "lease_liability": "리스부채·사용권자산", "residual_value_proxy": "잔존가치 관련 표현", "g2b_reference": "G2B/입찰 참조",
        "patent_activity": "특허 활동", "claim_scope": "청구항 범위", "citation_influence": "인용 영향", "family_extension": "패밀리/해외 확장", "commercialization_bridge": "사업화 연결 표현", "ip_right_status": "권리상태 긍정 비율",
    }.get(name, name)


def _jb34_interp(agent: str, name: str, value: Any, unit: str, src: str, desc: str = "") -> str:
    label = _jb34_metric_label(name, unit)
    if agent == "finance":
        return "재무 안정성·상환능력 판단용 수치로, 같은 기간의 수익성·현금흐름·레버리지 지표와 함께 해석해야 함"
    if agent == "valuation":
        return "가치평가 배수·공정가치·희석 부담을 비교하는 수치로, peer와 기준이익 가정에 따라 해석이 달라짐"
    if agent == "liquidity":
        return "포트폴리오 편입·청산 가능성과 시장충격 비용을 판단하는 유동성 수치"
    if agent == "market":
        return "주가 모멘텀·업종 상대성과·관심도 변화를 통해 시장 반응과 과열 가능성을 함께 보는 수치"
    if agent == "macro":
        return "금리·환율·신용·업황 국면이 기업 실적과 밸류에이션에 미치는 민감도를 보는 수치"
    if agent == "risk":
        return "공시·감사·시장무결성 관련 표현/이벤트로, 해소 여부와 실제 hard-gate 해당성을 원문에서 분리 확인해야 함"
    if agent == "credit_collateral":
        return "여신 회수 가능성과 신용보강 수준을 판단하는 담보·보증·약정 관련 근거"
    if agent == "customer_contract":
        return "매출 지속성, 고객 집중도, 수주 가시성, 현금 회수 가능성을 함께 보는 계약·채권 근거"
    if agent == "facility_leasing":
        return "설비금융·리스에서 자금용도, 장비 식별성, 담보성, 잔존가치 확인에 쓰이는 근거"
    if agent == "tech":
        return "기술/IP의 양적 규모가 아니라 권리범위·영향력·해외확장·사업화 연결성을 나누어 보는 근거"
    return f"{label}의 실무적 의미를 판단하는 근거"


def build_component_signals(agent: str, sources: list[SourceFile]) -> tuple[list[dict[str, Any]], dict[str, Any], float]:
    specs = AGENT_FORMULAS.get(agent, [])
    snapshots: list[dict[str, Any]] = []
    comp: dict[str, Any] = {}
    signals: dict[str, float] = {}
    corpus = text_corpus(sources)
    for spec in specs:
        name = spec["name"]
        if agent == "tech":
            value, src, col, period, desc = tech_metric_from_sources(name, sources)
        else:
            value, src, col, period = find_numeric_metric(sources, spec["patterns"], metric_name=name)
            desc = ""
        keyword_hits = count_keywords(corpus, spec["patterns"])
        if value is None and keyword_hits > 0 and agent in {"risk", "credit_collateral", "customer_contract", "facility_leasing", "macro", "market"}:
            value = float(keyword_hits)
            src = "keyword_scan"
            col = ", ".join(spec["patterns"][:3])
            period = "텍스트/공시 이벤트"
        if value is None:
            continue
        unit = _jb34_metric_unit(agent, name, value, src)
        value_norm = _jb34_normalize_value(name, value, unit)
        sig = signal_from_metric(agent, name, value_norm if _jb34_num(value_norm) is not None else value, spec.get("direction", "positive"))
        signals[name] = sig
        interp = _jb34_interp(agent, name, value_norm, unit, src, desc)
        snapshots.append(metric_snapshot(name, value, unit, period, spec["formula"], src, interp))
        comp[name] = {
            "signal": round(sig, 4),
            "direction": spec.get("direction", "positive"),
            "confidence": 0.94 if src and src != "keyword_scan" else 0.76,
            "evidence_basis": "csv_json_numeric" if src and src != "keyword_scan" else "text_keyword",
        }
    if not snapshots:
        file_count = len(sources)
        csv_rows = sum(sf.row_count for sf in sources if sf.suffix == ".csv")
        signal = 0.0 if file_count else -0.15
        snapshots.append(metric_snapshot("source_coverage", {"files": file_count, "csv_rows_sampled": csv_rows}, "files/rows", "가용 원천", "COUNT(readable source files and CSV rows)", "source_inventory", "읽을 수 있는 원천 파일 수와 CSV 행 수"))
        comp["source_coverage"] = {"signal": signal, "direction": "coverage", "confidence": 0.5, "evidence_basis": "source_inventory"}
        signals["source_coverage"] = signal
    snapshots = snapshots[:8]
    weights = evidence_prior_weights(agent, comp, snapshots)
    total = weighted_average(signals, weights)
    return snapshots, comp, total


def build_korean_summary(agent: str, company: str, label: str, signal: float, snapshots: list[dict[str, Any]]) -> str:
    vals, snaps = snapshot_maps(snapshots)
    agent_ko = {
        "finance":"재무 안정성·상환능력", "valuation":"밸류에이션·희석·회수 가능성", "liquidity":"유동성·편입 가능 규모", "market":"시장성·업황·모멘텀", "macro":"거시·금리·환율·업황 민감도", "risk":"공시·감사·소송·시장무결성 리스크", "credit_collateral":"담보·보증·우발채무·신용보강", "customer_contract":"고객계약·수주·매출채권 회수", "facility_leasing":"CAPEX·설비·리스 회수 가능성", "tech":"특허/IP·기술차별성·사업화 연결성", "jb_business":"JB 계열사 적합성"
    }.get(agent, agent)
    parts = []
    for m in snapshots[:3]:
        name = str(m.get("name"))
        parts.append(f"{_jb34_metric_label(name, str(m.get('unit') or ''))} {_jb34_display_value(vals, snaps, name)}")
    evidence = ", ".join(parts) if parts else "정량 근거 제한"
    return f"{company}의 {agent_ko} 분석 결과, {evidence}를 중심으로 실무 의미를 해석했습니다. 종합 라벨은 {label}, 신호값은 {round(signal, 4)}입니다."


def build_findings_and_risks(agent: str, snapshots: list[dict[str, Any]], comp: dict[str, Any], signal: float, corpus: str):
    vals, snaps = snapshot_maps(snapshots)
    findings: list[str] = []
    risks: list[str] = []
    conditions: list[str] = []
    followups: list[str] = []
    gaps: list[str] = []
    def has(k: str) -> bool: return k in vals and _jb34_num(vals.get(k)) is not None
    def vu(k: str) -> str: return _jb34_display_value(vals, snaps, k)
    def add(xs: list[str], s: str | None):
        if s:
            s = str(s).strip()
            if s and s not in xs:
                xs.append(s)

    if agent == "finance":
        if has("sales_growth") and has("operating_margin"):
            add(findings, f"매출성장률 {vu('sales_growth')}와 영업이익률 {vu('operating_margin')}가 모두 양수이면 외형 성장과 본업 수익성이 동시에 확인된다는 의미입니다.")
        if has("interest_coverage"):
            add(findings, f"이자보상배율 {vu('interest_coverage')}는 영업이익이 이자비용을 몇 배 감당하는지를 보여주므로 1배 초과 여부가 상환능력 판단의 핵심입니다.")
        if has("ocf_coverage"):
            add(findings, f"영업현금흐름/이자성차입금 {vu('ocf_coverage')}는 차입금 대비 현금 상환재원의 두께를 보여주며, 낮을수록 차환 의존도가 커질 수 있습니다.")
        if has("debt_ratio") and has("current_ratio"):
            add(findings, f"부채비율 {vu('debt_ratio')}와 유동비율 {vu('current_ratio')}를 함께 보면 장기 레버리지와 단기 지급여력의 균형을 볼 수 있습니다.")
        if has("net_debt_ebitda"):
            add(findings, f"순차입금/EBITDA {vu('net_debt_ebitda')}는 영업창출력으로 순차입금을 회수하는 데 필요한 배수를 의미합니다.")
        dr, cr, ocf, nde, ic = map(lambda k: _jb34_num(vals.get(k)), ["debt_ratio","current_ratio","ocf_coverage","net_debt_ebitda","interest_coverage"])
        if dr is not None and dr >= 150: add(risks, f"부채비율 {vu('debt_ratio')}는 자본 대비 부채 부담이 큰 구간이므로 신규 여신에서는 한도·만기·담보 조건을 보수적으로 볼 필요가 있습니다.")
        if cr is not None and cr < 100: add(risks, f"유동비율 {vu('current_ratio')}는 100% 미만이어서 유동자산만으로 단기부채를 모두 덮기 어려운 구조일 수 있습니다.")
        if ocf is not None and ocf < 0.2: add(risks, f"영업현금흐름/이자성차입금 {vu('ocf_coverage')}는 현금흐름 기준 상환 여력이 얇아 차입금 만기구조 확인이 중요합니다.")
        if nde is not None and nde >= 4: add(risks, f"순차입금/EBITDA {vu('net_debt_ebitda')}는 영업창출력 대비 차입금 부담이 큰 구간입니다.")
        if ic is not None and ic < 1.5: add(risks, f"이자보상배율 {vu('interest_coverage')}는 금리 상승이나 영업이익 둔화 때 이자비용 흡수력이 약해질 수 있음을 의미합니다.")
        conditions = ["차입금 만기구조와 1년 내 상환부담 확인", "영업현금흐름과 이자보상배율의 원천 주석 대조", "담보·보증 보강 필요 여부 확인"]
    elif agent == "market":
        m1, m3, m6, sr = [_jb34_num(vals.get(k)) for k in ["momentum_1m","momentum_3m","momentum_6m","sector_relative"]]
        if m1 is not None: add(findings, f"1개월 수익률 {vu('momentum_1m')}는 최근 단기 가격 반응의 강도를 보여줍니다.")
        if m3 is not None and m6 is not None: add(findings, f"3개월 수익률 {vu('momentum_3m')}와 6개월 수익률 {vu('momentum_6m')}를 함께 보면 단기 반등인지 중기 추세인지 구분할 수 있습니다.")
        if sr is not None: add(findings, f"업종 대비 상대수익률 {vu('sector_relative')}는 종목 고유 성과와 반도체 업황 효과를 분리해 보는 기준입니다.")
        if has("attention_event"): add(findings, f"관심도/뉴스 이벤트 {vu('attention_event')}는 가격 움직임이 실적 변화인지 뉴스·수급 반응인지 구분할 때 보조 근거가 됩니다.")
        if m1 is not None and m1 > 20: add(risks, f"1개월 수익률 {vu('momentum_1m')}가 높으면 단기 과열과 차익실현 변동성을 함께 고려해야 합니다.")
        if m3 is not None and m6 is not None and m3 > 50 and m6 > 50: add(risks, f"3개월·6개월 수익률이 모두 {vu('momentum_3m')}, {vu('momentum_6m')} 수준이면 기대가 가격에 선반영됐을 가능성이 있습니다.")
        if sr is not None and sr < 0: add(risks, f"업종 대비 상대수익률 {vu('sector_relative')}가 음수이면 업황보다 개별 기업 요인이 약할 수 있습니다.")
        elif sr is not None and sr > 20: add(risks, f"업종 대비 상대수익률 {vu('sector_relative')}가 높으면 업황 개선 이상의 기대가 가격에 반영됐는지 확인해야 합니다.")
        conditions = ["1개월·3개월·6개월 수익률의 지속성 확인", "업종 벤치마크 대비 초과수익률 확인", "뉴스 이벤트와 실제 실적 변화의 연결성 확인"]
    elif agent == "liquidity":
        if has("adv_20d") and has("position_capacity"): add(findings, f"20일 평균 거래대금 {vu('adv_20d')}와 편입 가능 금액 {vu('position_capacity')}를 함께 보면 실제 매수·매도 집행 가능한 규모를 추정할 수 있습니다.")
        if has("adv_60d"): add(findings, f"60일 평균 거래대금 {vu('adv_60d')}는 최근 거래대금이 일시적인지 중기 유동성으로 유지되는지 비교하는 기준입니다.")
        if has("turnover"): add(findings, f"회전율 {vu('turnover')}는 상장주식 대비 실제 거래 활성도를 보여주며 낮을수록 포지션 진입·청산 시간이 길어질 수 있습니다.")
        if has("amihud_illiquidity"): add(findings, f"Amihud 비유동성 {vu('amihud_illiquidity')}는 거래대금 대비 가격충격 민감도를 나타내므로 작을수록 대량거래 부담이 낮습니다.")
        if has("liquidity_pressure"): add(findings, f"유동성 소화 압력 {vu('liquidity_pressure')}은 편입 규모가 시장 거래대금에 주는 부담을 index로 보여줍니다.")
        adv20 = _jb34_num(vals.get("adv_20d")); cap = _jb34_num(vals.get("position_capacity")); ami = _jb34_num(vals.get("amihud_illiquidity"))
        if adv20 is not None and adv20 < 10_000_000_000: add(risks, f"20일 평균 거래대금 {vu('adv_20d')}는 대형 포지션을 빠르게 소화하기에는 제한적일 수 있습니다.")
        if cap is not None and adv20 is not None and cap > adv20 * 0.1: add(risks, f"편입 가능 금액 {vu('position_capacity')}이 거래대금 대비 커지면 매수·매도 과정에서 시장충격이 커질 수 있습니다.")
        if ami is not None and ami > 0: add(risks, f"Amihud 비유동성 {vu('amihud_illiquidity')}가 존재하므로 같은 거래대금에서도 가격충격 비용을 별도 반영해야 합니다.")
        conditions = ["편입 한도와 참여율 가정 확인", "20일·60일 거래대금의 일시성 여부 확인", "리밸런싱·손실제한 조건 확인"]
    elif agent == "valuation":
        if has("per"): add(findings, f"PER {vu('per')}는 현재 가격이 순이익의 몇 배로 거래되는지를 보여주므로, 이익 성장성 없이 높아질수록 가격 부담이 커집니다.")
        if has("pbr"): add(findings, f"PBR {vu('pbr')}는 장부자본 대비 시장가격의 프리미엄을 의미하며, 높을수록 미래 수익성 기대가 이미 가격에 반영된 것으로 볼 수 있습니다.")
        if has("ev_ebitda"): add(findings, f"EV/EBITDA {vu('ev_ebitda')}는 차입금 구조를 포함한 기업가치가 영업현금창출력 대비 어느 정도인지를 보여줍니다.")
        if has("fair_value_floor") and has("fair_value_ceiling"):
            floor = _jb34_num(vals.get("fair_value_floor")); ceil = _jb34_num(vals.get("fair_value_ceiling"))
            if ceil is not None and floor is not None and ceil < floor:
                add(findings, f"공정가치 하단 {vu('fair_value_floor')}과 상단 {vu('fair_value_ceiling')}이 역전되어 있어 가치범위 산정의 상·하단 정의를 재확인해야 합니다.")
            else:
                add(findings, f"공정가치 하단 {vu('fair_value_floor')}과 상단 {vu('fair_value_ceiling')}은 회수 가능성 검토에서 안전마진 범위를 보여줍니다.")
        if has("dilution_overhang"): add(findings, f"희석/오버행 {vu('dilution_overhang')}는 잠재주식이나 전환증권이 기존 주주가치에 미칠 수 있는 부담을 나타냅니다.")
        per,pbr,ev,dil = [_jb34_num(vals.get(k)) for k in ["per","pbr","ev_ebitda","dilution_overhang"]]
        if per is not None and per >= 25: add(risks, f"PER {vu('per')}는 이익 대비 가격 부담이 큰 구간이어서 실적 둔화 시 평가배수 축소 위험이 있습니다.")
        if pbr is not None and pbr >= 3: add(risks, f"PBR {vu('pbr')}는 자본 대비 높은 프리미엄을 의미하므로 ROE 유지 여부가 핵심 리스크입니다.")
        if ev is not None and ev >= 12: add(risks, f"EV/EBITDA {vu('ev_ebitda')}는 영업창출력 대비 기업가치 부담이 커질 수 있는 구간입니다.")
        if dil is not None and dil > 0: add(risks, f"희석/오버행 {vu('dilution_overhang')}가 존재하면 향후 주당가치와 회수 조건을 보수적으로 검토해야 합니다.")
        if has("fair_value_floor") and has("fair_value_ceiling") and _jb34_num(vals.get("fair_value_ceiling")) is not None and _jb34_num(vals.get("fair_value_floor")) is not None and _jb34_num(vals.get("fair_value_ceiling")) < _jb34_num(vals.get("fair_value_floor")):
            add(risks, f"공정가치 상단 {vu('fair_value_ceiling')}이 하단 {vu('fair_value_floor')}보다 낮아 산정 로직이나 단위 입력 오류 가능성을 먼저 점검해야 합니다.")
        conditions = ["peer multiple의 기준 기업군 확인", "잠재주식·전환증권·상환전환 조건 확인", "공정가치 산정의 기준 이익과 주식수 확인"]
    elif agent == "risk":
        for k in ["audit_opinion","going_concern","litigation_sanction","unfaithful_disclosure","trading_halt_warning","restatement_correction"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)} {vu(k)}는 공시 신뢰도와 자본시장 접근성 검토에서 원문 성격을 구분해야 하는 신호입니다.")
        if has("audit_opinion") and _jb34_num(vals.get("audit_opinion")) > 0: add(risks, f"감사의견 관련 이벤트 {vu('audit_opinion')}가 있으면 적정·한정·부적정·의견거절 중 어느 유형인지가 심사 강도를 좌우합니다.")
        if has("going_concern") and _jb34_num(vals.get("going_concern")) > 0: add(risks, f"계속기업 관련 표현 {vu('going_concern')}는 단순 표준문구인지 실제 불확실성 주석인지 구분해야 합니다.")
        if has("trading_halt_warning") and _jb34_num(vals.get("trading_halt_warning")) > 0: add(risks, f"거래정지·관리종목 이벤트 {vu('trading_halt_warning')}는 유동성·시장접근성 제약으로 이어질 수 있어 우선 확인 대상입니다.")
        if has("restatement_correction") and _jb34_num(vals.get("restatement_correction")) > 0: add(risks, f"정정공시 이벤트 {vu('restatement_correction')}는 과거 정보의 안정성이 낮아졌을 가능성을 시사하므로 정정 사유와 재무 영향 확인이 필요합니다.")
        if has("litigation_sanction") and _jb34_num(vals.get("litigation_sanction")) > 0: add(risks, f"소송·제재 이벤트 {vu('litigation_sanction')}는 우발손실과 평판 리스크로 연결될 수 있습니다.")
        conditions = ["감사의견 및 계속기업 주석 최신 원문 확인", "거래정지·관리종목·불성실공시 지정 여부 확인", "정정공시의 사유와 재무제표 영향 확인"]
    elif agent == "credit_collateral":
        for k in ["pledged_assets","guarantees","contingent_liabilities","collateral_coverage","covenant_or_commitment_risk"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)} {vu(k)}는 여신 회수 가능성과 신용보강 수준을 판단하는 핵심 근거입니다.")
        if has("contingent_liabilities") and _jb34_num(vals.get("contingent_liabilities")) > 0: add(risks, f"우발채무·약정 {vu('contingent_liabilities')}은 실제 채무로 전환될 수 있어 한도 산정 시 보수적으로 반영해야 합니다.")
        if has("covenant_or_commitment_risk") and _jb34_num(vals.get("covenant_or_commitment_risk")) > 0: add(risks, f"약정·제한조건 {vu('covenant_or_commitment_risk')}은 조기상환·추가담보 요구 가능성과 연결될 수 있습니다.")
        conditions = ["담보 금액·순위·설정 가능 여부 확인", "보증 상대방과 만기 확인", "우발채무의 현실화 가능성 확인"]
    elif agent == "customer_contract":
        for k in ["major_customer_dependency","order_backlog","supply_contract_signal","receivable_collection_risk","commercialization_proof"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)} {vu(k)}는 매출 지속성, 회수 가능성, 사업화 단계 판단에 연결됩니다.")
        if has("major_customer_dependency") and _jb34_num(vals.get("major_customer_dependency")) >= 30: add(risks, f"주요 고객 집중도 {vu('major_customer_dependency')}는 특정 고객 이탈 시 매출 변동성이 커질 수 있음을 의미합니다.")
        if has("receivable_collection_risk") and _jb34_num(vals.get("receivable_collection_risk")) > 0: add(risks, f"매출채권 회수 리스크 {vu('receivable_collection_risk')}는 매출이 현금으로 전환되는 속도와 대손 가능성을 함께 봐야 하는 항목입니다.")
        if has("order_backlog") and _jb34_num(vals.get("order_backlog")) == 0: add(risks, "수주잔고가 0원으로 표시되면 향후 매출 가시성을 계약잔액만으로 확인하기 어렵습니다.")
        conditions = ["주요 고객별 매출 비중 확인", "수주잔고의 납기·해지조건 확인", "매출채권 연령분석과 대손충당금 확인"]
    elif agent == "facility_leasing":
        for k in ["capex_intensity","ppe_asset_base","lease_liability","residual_value_proxy","g2b_reference"]:
            if has(k): add(findings, f"{_jb34_metric_label(k, str(snaps.get(k, {}).get('unit') or ''))} {vu(k)}은 설비금융에서 자금용도, 담보성, 회수 가능성을 판단하는 근거입니다.")
        if has("lease_liability") and _jb34_num(vals.get("lease_liability")) > 0: add(risks, f"리스부채·사용권자산 {vu('lease_liability')}은 기존 리스 부담이 추가 설비금융 여력에 영향을 줄 수 있음을 의미합니다.")
        if has("capex_intensity") and str(snaps.get("capex_intensity", {}).get("unit")) == "KRW": add(risks, f"CAPEX 규모 {vu('capex_intensity')}는 투자 필요성을 보여주지만 장비 식별성·소유권·잔존가치가 확인되어야 담보성 판단이 가능합니다.")
        if not has("residual_value_proxy"): add(risks, "잔존가치 근거가 부족하면 장비 회수·재판매 가능성을 가격 근거로 확정하기 어렵습니다.")
        conditions = ["장비 목록·견적·소유권 확인", "보험 및 담보권 설정 가능 여부 확인", "잔존가치와 중고시장 회수 가능성 확인"]
    elif agent == "tech":
        for k in ["patent_activity","claim_scope","citation_influence","family_extension","commercialization_bridge","ip_right_status"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)} {vu(k)}은 기술/IP를 권리범위·영향력·해외확장·사업화 연결성으로 나누어 보는 근거입니다.")
        if has("citation_influence") and _jb34_num(vals.get("citation_influence")) <= 1: add(risks, f"인용 영향 {vu('citation_influence')}은 후속 기술에 미친 파급력을 강하게 주장하기에는 제한적인 수준일 수 있습니다.")
        if has("family_extension") and _jb34_num(vals.get("family_extension")) <= 1: add(risks, f"패밀리/해외 확장 {vu('family_extension')}은 해외 권리화나 방어 범위가 제한적일 수 있음을 의미합니다.")
        if has("commercialization_bridge") and _jb34_num(vals.get("commercialization_bridge")) > 0: add(risks, f"사업화 연결 표현 {vu('commercialization_bridge')}이 많아도 실제 고객계약·양산·매출 전환 자료와 연결되지 않으면 기술가치로 단정하기 어렵습니다.")
        conditions = ["핵심 특허 권리상태와 청구항 범위 확인", "고객 채택·양산·제품 적용 근거 확인", "특허 소유권·전용실시권 변동 확인"]
    elif agent == "macro":
        for k in ["interest_rate_regime","fx_regime","credit_spread","semiconductor_cycle","macro_stress"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)} {vu(k)}는 기업 고유 요인과 별도로 업황·할인율·자금조달 여건의 방향을 보여줍니다.")
        if has("credit_spread") and _jb34_num(vals.get("credit_spread")) > 0: add(risks, f"신용스프레드 {vu('credit_spread')} 확대는 차입비용과 위험프리미엄 상승으로 연결될 수 있습니다.")
        if has("macro_stress") and _jb34_num(vals.get("macro_stress")) > 0: add(risks, f"거시 스트레스 지수 {vu('macro_stress')}가 높으면 실적보다 할인율과 유동성 환경이 먼저 악화될 수 있습니다.")
        conditions = ["금리·환율·신용스프레드 최신 구간 확인", "반도체 업황 지표와 기업 매출 민감도 비교", "거시 스트레스의 일회성·구조성 구분"]
    else:
        for m in snapshots[:5]:
            k = str(m.get("name")); add(findings, f"{_jb34_metric_label(k, str(m.get('unit') or ''))} {vu(k)}는 해당 도메인의 실무 판단에서 함께 비교해야 하는 수치입니다.")
    # Fallbacks: still data-specific if possible, otherwise cautious but non-methodological.
    for m in snapshots:
        if len(findings) >= 5: break
        k = str(m.get("name")); add(findings, f"{_jb34_metric_label(k, str(m.get('unit') or ''))} {vu(k)}는 같은 기간의 보조 지표와 함께 해석할 때 의미가 커집니다.")
    for m in snapshots:
        if len(risks) >= 5: break
        k = str(m.get("name")); add(risks, f"{_jb34_metric_label(k, str(m.get('unit') or ''))} {vu(k)}는 절대값만으로 결론을 내리기보다 최근성·지속성·상대 수준을 함께 봐야 합니다.")
    if not findings: findings = ["읽을 수 있는 정량 수치가 제한적이어서 텍스트 근거와 공시 원문 중심의 보수적 검토가 필요합니다."]
    if not risks: risks = ["부정 수치가 뚜렷하지 않아도 기간·단위·상대 기준이 다르면 실무 해석이 달라질 수 있습니다."]
    banned = ["data/", "csv", "json", "domain_signal", "DMA", "dma", "Auditor", "auditor", "관찰치", "방향 신호", "원천 텍스트", "keyword_scan"]
    findings = [x for x in findings if not any(b in x for b in banned)]
    risks = [x for x in risks if not any(b in x for b in banned)]
    # If filtering removed too much, add value-specific safe lines from snapshots.
    for m in snapshots:
        if len(findings) >= 5: break
        k = str(m.get("name")); s = f"{_jb34_metric_label(k, str(m.get('unit') or ''))} {vu(k)}는 {_jb34_interp(agent, k, vals.get(k), str(m.get('unit') or ''), '').replace('함','하는 항목입니다')}"
        if not any(b in s for b in banned): add(findings, s)
    for m in snapshots:
        if len(risks) >= 5: break
        k = str(m.get("name")); add(risks, f"{_jb34_metric_label(k, str(m.get('unit') or ''))} {vu(k)}는 절대값·동종업계 상대 수준·최근 흐름을 함께 확인해야 오해를 줄일 수 있습니다.")
    conditions = pad_unique(conditions, ["핵심 수치의 단위·기간·상대방 확인", "최근 공시 기준으로 변동 여부 확인"], 3)
    followups = pad_unique(followups, ["최신 기준일과 이전 연도 흐름 비교", "필요 시 공시 원문으로 수치의 성격 확인"], 2)
    return findings[:5], risks[:5], conditions[:5], followups[:5], gaps


def sanitize_no_null(value: Any) -> Any:
    if value is None:
        return "확인 필요"
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return "확인 필요"
        return _jb34_round(value)
    if isinstance(value, dict):
        banned = {"schema_version", "runtime", "method_references", "references", "paper_basis", "domain_signal_meaning", "formula_catalog_file", "signal_formula"}
        return {str(k): sanitize_no_null(v) for k, v in value.items() if k not in banned}
    if isinstance(value, list):
        return [sanitize_no_null(v) for v in value]
    if isinstance(value, str):
        if value.strip().upper() in {"N/A", "NA", "NULL", "NONE", "NUMERIC_OR_MENTIONS", "KRW_OR_RATIO", "COUNT_OR_RATIO"}:
            return "확인 필요"
        # Avoid scientific notation in public text when it slipped in through f-strings.
        return re.sub(r"(?<![A-Za-z])([0-9]+\.?[0-9]*)e\+?([0-9]+)", lambda m: f"{float(m.group(0)):,.2f}", value)
    return value


# =============================================================================
# JB-35 override: polished Korean particles and stronger data-meaning findings
# =============================================================================

def _jb35_phrase(vals: dict[str, Any], snaps: dict[str, dict[str, Any]], name: str) -> str:
    return f"{_jb34_metric_label(name, str(snaps.get(name, {}).get('unit') or ''))}은 {_jb34_display_value(vals, snaps, name)}로"


def _jb35_add(xs: list[str], s: str | None) -> None:
    if not s:
        return
    s = str(s).strip()
    # Remove method/file/DMA wording and awkward particles.
    banned = ["data/", "csv", "json", "domain_signal", "DMA", "dma", "Auditor", "auditor", "관찰치", "방향 신호", "원천 텍스트", "keyword_scan", "공시 원문을 대조"]
    if any(b in s for b in banned):
        return
    for a, b in [("건는", "건은"), ("건이", "건은"), ("회은", "회는"), ("회이", "회는"), ("원는", "원은"), ("배는", "배는"), ("%은", "%는"), ("원/주과", "원/주와")]:
        s = s.replace(a, b)
    if s and s not in xs:
        xs.append(s)


def _jb35_fill_from_metrics(agent: str, vals: dict[str, Any], snaps: dict[str, dict[str, Any]], target: list[str], kind: str) -> None:
    for name in vals:
        if len(target) >= 5:
            break
        label = _jb34_metric_label(name, str(snaps.get(name, {}).get('unit') or ''))
        val = _jb34_display_value(vals, snaps, name)
        if kind == "finding":
            _jb35_add(target, f"{label}은 {val}로, 동일 기간의 관련 보조지표와 함께 보면 해당 도메인의 현재 상태를 해석하는 기준이 됩니다.")
        else:
            _jb35_add(target, f"{label}은 {val}로, 절대 수준뿐 아니라 전년 대비 변화와 동종업계 상대 수준을 함께 확인해야 합니다.")


def build_findings_and_risks(agent: str, snapshots: list[dict[str, Any]], comp: dict[str, Any], signal: float, corpus: str):
    vals, snaps = snapshot_maps(snapshots)
    findings: list[str] = []
    risks: list[str] = []
    conditions: list[str] = []
    followups: list[str] = []
    gaps: list[str] = []
    def has(k: str) -> bool: return k in vals and _jb34_num(vals.get(k)) is not None
    def n(k: str) -> float | None: return _jb34_num(vals.get(k))
    def vu(k: str) -> str: return _jb34_display_value(vals, snaps, k)
    def ph(k: str) -> str: return _jb35_phrase(vals, snaps, k)
    add = _jb35_add

    if agent == "finance":
        if has("sales_growth") and has("operating_margin"):
            add(findings, f"매출성장률은 {vu('sales_growth')}, 영업이익률은 {vu('operating_margin')}로, 외형 성장과 본업 수익성이 동시에 양수인지 확인할 수 있습니다.")
        if has("interest_coverage"):
            add(findings, f"이자보상배율은 {vu('interest_coverage')}로, 영업이익이 이자비용을 어느 정도 흡수하는지 보여줍니다.")
        if has("ocf_coverage"):
            add(findings, f"영업현금흐름/이자성차입금은 {vu('ocf_coverage')}로, 회계상 이익이 아니라 현금흐름으로 차입 부담을 감당하는 정도를 보여줍니다.")
        if has("debt_ratio") and has("current_ratio"):
            add(findings, f"부채비율은 {vu('debt_ratio')}, 유동비율은 {vu('current_ratio')}로, 장기 레버리지와 단기 지급여력을 동시에 봐야 하는 구조입니다.")
        if has("net_debt_ebitda"):
            add(findings, f"순차입금/EBITDA는 {vu('net_debt_ebitda')}로, 영업창출력 대비 차입금 회수 부담을 나타냅니다.")
        if has("debt_ratio") and n("debt_ratio") >= 150: add(risks, f"부채비율은 {vu('debt_ratio')}로, 자본 대비 부채 부담이 큰 구간이어서 여신 한도와 담보 조건을 보수적으로 볼 필요가 있습니다.")
        if has("current_ratio") and n("current_ratio") < 100: add(risks, f"유동비율은 {vu('current_ratio')}로 100% 미만이어서 단기부채 대비 유동자산 완충이 부족할 수 있습니다.")
        if has("ocf_coverage") and n("ocf_coverage") < 0.2: add(risks, f"영업현금흐름/이자성차입금은 {vu('ocf_coverage')}로 낮아 현금 상환재원보다 차환 계획 확인이 중요합니다.")
        if has("net_debt_ebitda") and n("net_debt_ebitda") >= 4: add(risks, f"순차입금/EBITDA는 {vu('net_debt_ebitda')}로, 영업창출력 대비 차입금 회수기간이 길어질 수 있습니다.")
        if has("interest_coverage") and n("interest_coverage") < 1.5: add(risks, f"이자보상배율은 {vu('interest_coverage')}로, 금리 상승이나 이익 둔화 시 이자비용 흡수력이 약해질 수 있습니다.")
        conditions = ["차입금 만기구조와 1년 내 상환부담 확인", "영업현금흐름과 이자보상배율의 원천 주석 대조", "담보·보증 보강 필요 여부 확인"]
    elif agent == "market":
        if has("momentum_1m"): add(findings, f"1개월 수익률은 {vu('momentum_1m')}로, 최근 단기 가격 반응이 상승인지 하락인지 보여줍니다.")
        if has("momentum_3m") and has("momentum_6m"):
            add(findings, f"3개월 수익률은 {vu('momentum_3m')}, 6개월 수익률은 {vu('momentum_6m')}로, 단기 흐름과 중기 추세가 같은 방향인지 구분할 수 있습니다.")
        if has("sector_relative"): add(findings, f"업종 대비 상대수익률은 {vu('sector_relative')}로, 종목 고유 성과가 반도체 업황 대비 우위인지 열위인지 판단하는 기준입니다.")
        if has("attention_event"): add(findings, f"관심도/뉴스 이벤트는 {vu('attention_event')}로, 가격 움직임이 실적 변화인지 뉴스·수급 반응인지 구분할 때 보조 근거가 됩니다.")
        if has("momentum_1m") and n("momentum_1m") < 0: add(risks, f"1개월 수익률은 {vu('momentum_1m')}로 하락 구간이어서 최근 매수심리 약화나 차익실현 압력을 점검해야 합니다.")
        if has("momentum_1m") and n("momentum_1m") > 20: add(risks, f"1개월 수익률은 {vu('momentum_1m')}로 높아 단기 과열과 변동성 확대 가능성을 함께 봐야 합니다.")
        if has("momentum_3m") and has("momentum_6m") and n("momentum_3m") < 0 and n("momentum_6m") > 0: add(risks, f"3개월 수익률은 {vu('momentum_3m')}이나 6개월 수익률은 {vu('momentum_6m')}로, 중기 상승 뒤 최근 흐름이 약해졌는지 확인해야 합니다.")
        if has("sector_relative") and n("sector_relative") < 0: add(risks, f"업종 대비 상대수익률은 {vu('sector_relative')}로 음수이면 업황보다 개별 기업 요인이 약할 수 있습니다.")
        elif has("sector_relative") and n("sector_relative") > 20: add(risks, f"업종 대비 상대수익률은 {vu('sector_relative')}로 높아 업황 개선 이상의 기대가 가격에 반영됐을 수 있습니다.")
        conditions = ["1개월·3개월·6개월 수익률의 지속성 확인", "업종 벤치마크 대비 초과수익률 확인", "뉴스 이벤트와 실제 실적 변화의 연결성 확인"]
    elif agent == "liquidity":
        if has("adv_20d") and has("position_capacity"): add(findings, f"20일 평균 거래대금은 {vu('adv_20d')}, 편입 가능 금액은 {vu('position_capacity')}로, 실제 포지션 진입·청산 가능 규모를 추정할 수 있습니다.")
        if has("adv_60d"): add(findings, f"60일 평균 거래대금은 {vu('adv_60d')}로, 최근 거래대금이 일시적인지 중기 유동성으로 유지되는지 비교하는 기준입니다.")
        if has("turnover"): add(findings, f"회전율은 {vu('turnover')}로, 상장주식 대비 실제 거래 활성도를 보여줍니다.")
        if has("amihud_illiquidity"): add(findings, f"Amihud 비유동성은 {vu('amihud_illiquidity')}로, 거래대금 대비 가격충격 민감도를 나타냅니다.")
        if has("liquidity_pressure"): add(findings, f"유동성 소화 압력은 {vu('liquidity_pressure')}로, 편입 규모가 시장 거래대금에 주는 부담을 index로 보여줍니다.")
        if has("adv_20d") and n("adv_20d") < 10_000_000_000: add(risks, f"20일 평균 거래대금은 {vu('adv_20d')}로, 대형 포지션을 빠르게 소화하기에는 제한적일 수 있습니다.")
        if has("position_capacity") and has("adv_20d") and n("position_capacity") > n("adv_20d") * 0.1: add(risks, f"편입 가능 금액은 {vu('position_capacity')}로, 거래대금 대비 커지면 매수·매도 과정에서 시장충격이 커질 수 있습니다.")
        if has("amihud_illiquidity") and n("amihud_illiquidity") > 0: add(risks, f"Amihud 비유동성은 {vu('amihud_illiquidity')}로, 같은 거래대금에서도 가격충격 비용을 별도 반영해야 합니다.")
        conditions = ["편입 한도와 참여율 가정 확인", "20일·60일 거래대금의 일시성 여부 확인", "리밸런싱·손실제한 조건 확인"]
    elif agent == "valuation":
        if has("per"): add(findings, f"PER은 {vu('per')}로, 현재 가격이 순이익의 몇 배로 거래되는지 보여줍니다.")
        if has("pbr"): add(findings, f"PBR은 {vu('pbr')}로, 장부자본 대비 시장가격의 프리미엄을 의미합니다.")
        if has("ev_ebitda"): add(findings, f"EV/EBITDA는 {vu('ev_ebitda')}로, 차입금 구조를 포함한 기업가치가 영업현금창출력 대비 어느 정도인지 보여줍니다.")
        if has("fair_value_floor") and has("fair_value_ceiling"):
            if n("fair_value_ceiling") < n("fair_value_floor"): add(findings, f"공정가치 하단은 {vu('fair_value_floor')}, 상단은 {vu('fair_value_ceiling')}로 역전되어 있어 가치범위 산정의 상·하단 정의를 먼저 재확인해야 합니다.")
            else: add(findings, f"공정가치 하단은 {vu('fair_value_floor')}, 상단은 {vu('fair_value_ceiling')}로 회수 가능성의 안전마진 범위를 보여줍니다.")
        if has("dilution_overhang"): add(findings, f"희석/오버행은 {vu('dilution_overhang')}로, 잠재주식이나 전환증권이 주당가치에 줄 수 있는 부담을 나타냅니다.")
        if has("pbr") and n("pbr") >= 3: add(risks, f"PBR은 {vu('pbr')}로 높아 자본 대비 프리미엄이 크며, ROE 유지 여부가 핵심 리스크입니다.")
        if has("ev_ebitda") and n("ev_ebitda") >= 12: add(risks, f"EV/EBITDA는 {vu('ev_ebitda')}로, 영업창출력 대비 기업가치 부담이 커질 수 있는 구간입니다.")
        if has("fair_value_floor") and has("fair_value_ceiling") and n("fair_value_ceiling") < n("fair_value_floor"): add(risks, f"공정가치 상단 {vu('fair_value_ceiling')}이 하단 {vu('fair_value_floor')}보다 낮아 산정 로직이나 단위 입력 오류 가능성을 점검해야 합니다.")
        if has("dilution_overhang") and n("dilution_overhang") > 0: add(risks, f"희석/오버행은 {vu('dilution_overhang')}로, 향후 주당가치와 회수 조건을 보수적으로 검토해야 합니다.")
        conditions = ["peer multiple의 기준 기업군 확인", "잠재주식·전환증권·상환전환 조건 확인", "공정가치 산정의 기준 이익과 주식수 확인"]
    elif agent == "risk":
        for k in ["audit_opinion","going_concern","litigation_sanction","unfaithful_disclosure","trading_halt_warning","restatement_correction"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)}는 {vu(k)}로, 공시 신뢰도와 시장접근성 검토에서 원문 성격을 구분해야 하는 신호입니다.")
        if has("audit_opinion") and n("audit_opinion") > 0: add(risks, f"감사의견 관련 이벤트는 {vu('audit_opinion')}로, 적정·한정·부적정·의견거절 중 어느 유형인지가 심사 강도를 좌우합니다.")
        if has("going_concern") and n("going_concern") > 0: add(risks, f"계속기업 관련 표현은 {vu('going_concern')}로, 단순 표준문구인지 실제 불확실성 주석인지 구분해야 합니다.")
        if has("trading_halt_warning") and n("trading_halt_warning") > 0: add(risks, f"거래정지·관리종목 이벤트는 {vu('trading_halt_warning')}로, 유동성·시장접근성 제약으로 이어질 수 있어 우선 확인 대상입니다.")
        if has("restatement_correction") and n("restatement_correction") > 0: add(risks, f"정정공시 이벤트는 {vu('restatement_correction')}로, 과거 정보의 안정성이 낮아졌을 가능성을 시사합니다.")
        if has("litigation_sanction") and n("litigation_sanction") > 0: add(risks, f"소송·제재 이벤트는 {vu('litigation_sanction')}로, 우발손실과 평판 리스크로 연결될 수 있습니다.")
        conditions = ["감사의견 및 계속기업 주석 최신 원문 확인", "거래정지·관리종목·불성실공시 지정 여부 확인", "정정공시의 사유와 재무제표 영향 확인"]
    elif agent == "credit_collateral":
        for k in ["pledged_assets","guarantees","contingent_liabilities","collateral_coverage","covenant_or_commitment_risk"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)}은 {vu(k)}로, 여신 회수 가능성과 신용보강 수준을 판단하는 근거입니다.")
        if has("contingent_liabilities") and n("contingent_liabilities") > 0: add(risks, f"우발채무·약정은 {vu('contingent_liabilities')}로, 실제 채무로 전환될 수 있어 한도 산정 시 보수적으로 반영해야 합니다.")
        if has("covenant_or_commitment_risk") and n("covenant_or_commitment_risk") > 0: add(risks, f"약정·제한조건은 {vu('covenant_or_commitment_risk')}로, 조기상환·추가담보 요구 가능성과 연결될 수 있습니다.")
        conditions = ["담보 금액·순위·설정 가능 여부 확인", "보증 상대방과 만기 확인", "우발채무의 현실화 가능성 확인"]
    elif agent == "customer_contract":
        for k in ["major_customer_dependency","order_backlog","supply_contract_signal","receivable_collection_risk","commercialization_proof"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)}는 {vu(k)}로, 매출 지속성·현금 회수 가능성·사업화 단계를 해석하는 근거입니다.")
        if has("major_customer_dependency") and n("major_customer_dependency") >= 30: add(risks, f"주요 고객 집중도는 {vu('major_customer_dependency')}로, 특정 고객 이탈 시 매출 변동성이 커질 수 있습니다.")
        if has("receivable_collection_risk") and n("receivable_collection_risk") > 0: add(risks, f"매출채권 회수 리스크는 {vu('receivable_collection_risk')}로, 매출이 현금으로 전환되는 속도와 대손 가능성을 함께 봐야 합니다.")
        if has("order_backlog") and n("order_backlog") == 0: add(risks, "수주잔고가 0원으로 표시되면 향후 매출 가시성을 계약잔액만으로 확인하기 어렵습니다.")
        conditions = ["주요 고객별 매출 비중 확인", "수주잔고의 납기·해지조건 확인", "매출채권 연령분석과 대손충당금 확인"]
    elif agent == "facility_leasing":
        for k in ["capex_intensity","ppe_asset_base","lease_liability","residual_value_proxy","g2b_reference"]:
            if has(k): add(findings, f"{_jb34_metric_label(k, str(snaps.get(k, {}).get('unit') or ''))}은 {vu(k)}로, 설비금융에서 자금용도·담보성·회수 가능성을 판단하는 근거입니다.")
        if has("lease_liability") and n("lease_liability") > 0: add(risks, f"리스부채·사용권자산은 {vu('lease_liability')}로, 기존 리스 부담이 추가 설비금융 여력에 영향을 줄 수 있습니다.")
        if has("capex_intensity") and str(snaps.get("capex_intensity", {}).get("unit")) == "KRW": add(risks, f"CAPEX 규모는 {vu('capex_intensity')}로, 장비 식별성·소유권·잔존가치가 확인되어야 담보성 판단이 가능합니다.")
        conditions = ["장비 목록·견적·소유권 확인", "보험 및 담보권 설정 가능 여부 확인", "잔존가치와 중고시장 회수 가능성 확인"]
    elif agent == "tech":
        for k in ["patent_activity","claim_scope","citation_influence","family_extension","commercialization_bridge","ip_right_status"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)}은 {vu(k)}로, 기술/IP를 권리범위·영향력·해외확장·사업화 연결성으로 나누어 보는 근거입니다.")
        if has("citation_influence") and n("citation_influence") <= 1: add(risks, f"인용 영향은 {vu('citation_influence')}로, 후속 기술에 미친 파급력을 강하게 주장하기에는 제한적인 수준일 수 있습니다.")
        if has("family_extension") and n("family_extension") <= 1: add(risks, f"패밀리/해외 확장은 {vu('family_extension')}로, 해외 권리화나 방어 범위가 제한적일 수 있습니다.")
        if has("commercialization_bridge") and n("commercialization_bridge") > 0: add(risks, f"사업화 연결 표현은 {vu('commercialization_bridge')}로 많더라도 실제 고객계약·양산·매출 전환 자료와 연결되지 않으면 기술가치로 단정하기 어렵습니다.")
        conditions = ["핵심 특허 권리상태와 청구항 범위 확인", "고객 채택·양산·제품 적용 근거 확인", "특허 소유권·전용실시권 변동 확인"]
    elif agent == "macro":
        for k in ["interest_rate_regime","fx_regime","credit_spread","semiconductor_cycle","macro_stress"]:
            if has(k): add(findings, f"{_jb34_metric_label(k)}는 {vu(k)}로, 업황·할인율·자금조달 여건의 방향을 보여줍니다.")
        if has("credit_spread") and n("credit_spread") > 0: add(risks, f"신용스프레드는 {vu('credit_spread')}로, 확대될수록 차입비용과 위험프리미엄 부담이 커질 수 있습니다.")
        if has("macro_stress") and n("macro_stress") > 0: add(risks, f"거시 스트레스 지수는 {vu('macro_stress')}로, 실적보다 할인율과 유동성 환경이 먼저 악화될 수 있습니다.")
        conditions = ["금리·환율·신용스프레드 최신 구간 확인", "반도체 업황 지표와 기업 매출 민감도 비교", "거시 스트레스의 일회성·구조성 구분"]
    # fill data-specific lines, not method lines
    _jb35_fill_from_metrics(agent, vals, snaps, findings, "finding")
    _jb35_fill_from_metrics(agent, vals, snaps, risks, "risk")
    conditions = pad_unique(conditions, ["핵심 수치의 단위·기간·상대방 확인", "최근 공시 기준으로 변동 여부 확인"], 3)
    followups = pad_unique(followups, ["최신 기준일과 이전 연도 흐름 비교", "공시 원문에서 수치의 성격 확인"], 2)
    return findings[:5], risks[:5], conditions[:5], followups[:5], gaps

# JB-35b final wrapper: pad to 5 and polish common particles.
_jb35_previous_build_findings_and_risks = build_findings_and_risks

def _jb35_polish_sentence(s: str) -> str:
    repl = {
        "건는": "건은", "건이": "건은", "회은": "회는", "회이": "회는", "원는": "원은", "%은": "%는",
        "지수은": "지수는", "민감도은": "민감도는", "수익률은은": "수익률은", "규모은": "규모는", "기반은": "기반은",
        "원/주과": "원/주와", "index로": " index로", "KRW로": " KRW로",
    }
    for a,b in repl.items():
        s = s.replace(a,b)
    return s

def build_findings_and_risks(agent: str, snapshots: list[dict[str, Any]], comp: dict[str, Any], signal: float, corpus: str):
    findings, risks, conditions, followups, gaps = _jb35_previous_build_findings_and_risks(agent, snapshots, comp, signal, corpus)
    vals, snaps = snapshot_maps(snapshots)
    findings = [_jb35_polish_sentence(x) for x in findings]
    risks = [_jb35_polish_sentence(x) for x in risks]
    # Pad with non-methodological, domain-specific sentences if a sparse Agent has fewer than 5.
    domain_fill = {
        "macro": [
            "금리와 환율 지표가 동시에 높게 나타나면 자금조달비용과 원가·매출 민감도를 함께 봐야 합니다.",
            "반도체 업황 지수는 개별 기업 실적보다 먼저 움직일 수 있어 매출 회복 시차를 확인해야 합니다.",
            "거시 변수는 단일 값보다 최근 1년 흐름과 전년 대비 방향성이 더 중요합니다.",
            "환율 민감도가 높으면 수출매출과 외화원가의 자연헤지 여부를 함께 확인해야 합니다.",
            "금리 부담이 커지는 구간에서는 밸류에이션 배수와 이자보상 여력이 동시에 압박받을 수 있습니다.",
        ],
        "market": [
            "수익률 모멘텀이 단기와 중기에서 엇갈리면 이벤트성 반등과 추세 전환을 구분해야 합니다.",
            "업종 대비 상대수익률은 반도체 사이클보다 기업 고유 요인이 강한지 확인하는 기준입니다.",
        ],
        "liquidity": [
            "거래대금이 충분해 보여도 편입 예정 금액이 크면 실제 체결 가격은 불리해질 수 있습니다.",
            "회전율과 Amihud 비유동성을 함께 보면 거래 활발도와 가격충격 비용을 분리해 볼 수 있습니다.",
        ],
        "risk": [
            "공시 리스크는 발생 건수보다 해소 여부와 최근성이 심사 강도에 더 직접적으로 작용합니다.",
            "정정공시가 반복되면 재무정보의 신뢰성과 비교가능성이 낮아질 수 있습니다.",
        ],
        "tech": [
            "특허 활동은 양적 규모이고 인용·패밀리·청구항은 권리의 질과 방어력을 보는 보조 근거입니다.",
            "사업화 연결 표현이 많아도 실제 고객명·제품명·양산 일정이 없으면 실무 검증이 필요합니다.",
        ],
    }.get(agent, [
        "같은 수치라도 기간과 기준이 다르면 실무 해석이 달라질 수 있습니다.",
        "절대값보다 최근 흐름과 동종업계 상대 수준을 함께 확인해야 합니다.",
        "우호적인 수치도 지속성과 원천 기준이 불명확하면 보수적으로 해석해야 합니다.",
    ])
    findings = pad_unique(findings, domain_fill, 5)
    risks = pad_unique(risks, domain_fill, 5)
    return findings[:5], risks[:5], conditions, followups, gaps


# =============================================================================
# JB-DMA v5 date_cut_off strict backtest overrides
# =============================================================================
# The team uses "date_cut_off" as the official backtest parameter.  Existing CSV
# columns keep the legacy name "data_cut_off" for backward compatibility, but all
# Agent-visible clocks and source-row selection below use JB_DATE_CUT_OFF first.

try:
    from common.jb_date_cutoff import (
        apply_date_cutoff_env as _v5_apply_date_cutoff_env,
        current_as_of_date as _v5_current_as_of_date,
        current_date_cut_off as _v5_current_date_cut_off,
        filter_rows_by_cutoff as _v5_filter_rows_by_cutoff,
        filter_text_by_cutoff as _v5_filter_text_by_cutoff,
        norm_date_text as _v5_norm_date_text,
        parse_date as _v5_parse_date,
        row_date as _v5_row_date,
    )
except Exception:  # pragma: no cover
    _v5_apply_date_cutoff_env = None
    _v5_current_as_of_date = None
    _v5_current_date_cut_off = None
    _v5_filter_rows_by_cutoff = None
    _v5_filter_text_by_cutoff = None
    _v5_norm_date_text = None
    _v5_parse_date = None
    _v5_row_date = None


def current_kst_date() -> date:  # type: ignore[override]
    if _v5_current_as_of_date is not None and _v5_parse_date is not None:
        d = _v5_parse_date(_v5_current_as_of_date())
        if d is not None:
            return d
    return datetime.now(timezone(timedelta(hours=9))).date()


def current_date_cut_off() -> str:
    if _v5_current_date_cut_off is not None:
        return _v5_current_date_cut_off()
    return current_kst_date().isoformat()


def current_data_cut_off() -> str:  # legacy alias used by existing JSON schema
    return current_date_cut_off()


def read_csv_source(path: Path, *, max_rows: int = 12000) -> SourceFile:  # type: ignore[override]
    text = read_text_safe(path, limit=12_000_000)
    rows: list[dict[str, Any]] = []
    cols: list[str] = []
    if not text:
        return SourceFile(str(path), path.suffix.lower(), 0, [], [], "")
    try:
        reader = csv.DictReader(text.splitlines())
        cols = [str(c) for c in (reader.fieldnames or [])]
        for i, row in enumerate(reader):
            if i >= max_rows:
                break
            rows.append({str(k): v for k, v in row.items()})
    except Exception:
        pass
    cut = current_date_cut_off()
    removed = 0
    if _v5_filter_rows_by_cutoff is not None:
        rows, removed = _v5_filter_rows_by_cutoff(rows, cut)
    src = SourceFile(str(path), path.suffix.lower(), len(rows), cols, rows, text[:30000])
    if removed:
        src.text = (src.text or "") + f"\n[date_cut_off_filter] removed_future_rows={removed} date_cut_off={cut}"
    return src


def latest_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:  # type: ignore[override]
    if not rows:
        return []
    visible_date = current_kst_date()
    cutoff = visible_date - timedelta(days=365)
    dated: list[tuple[date, dict[str, Any]]] = []
    undated: list[dict[str, Any]] = []
    for r in rows:
        d = _v5_row_date(r) if _v5_row_date is not None else None
        if d:
            if d <= visible_date:
                dated.append((d, r))
        else:
            undated.append(r)
    if not dated:
        return undated or rows
    recent = [r for d, r in dated if cutoff <= d <= visible_date]
    if recent:
        return recent
    dated.sort(key=lambda x: x[0], reverse=True)
    latest_year = dated[0][0].year
    return [r for d, r in dated if d.year >= latest_year - 1 and d <= visible_date]


def _v5_json_filter(obj: Any, cut: str) -> Any:
    """Best-effort JSON guard: remove list rows whose own date is post-cutoff."""
    if isinstance(obj, list):
        kept = []
        for item in obj[:8000]:
            if isinstance(item, dict) and _v5_row_date is not None:
                d = _v5_row_date(item)
                c = _v5_parse_date(cut) if _v5_parse_date is not None else None
                if d is not None and c is not None and d > c:
                    continue
            kept.append(_v5_json_filter(item, cut))
        return kept
    if isinstance(obj, dict):
        return {k: _v5_json_filter(v, cut) for k, v in obj.items()}
    return obj


def collect_sources(agent_dir: Path, *, max_files: int = 220) -> list[SourceFile]:  # type: ignore[override]
    out: list[SourceFile] = []
    if not agent_dir.exists():
        return out
    cut = current_date_cut_off()
    candidates: list[Path] = []
    for p in agent_dir.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".csv", ".json", ".md", ".txt"} and not should_skip_source_file(p):
            candidates.append(p)
    candidates.sort(key=lambda p: (0 if "intake" in str(p).lower() else 1, 0 if p.suffix.lower() == ".csv" else 1, p.stat().st_size, len(str(p))))
    for p in candidates[:max_files]:
        try:
            if p.stat().st_size > 35_000_000:
                out.append(SourceFile(str(p), p.suffix.lower(), 0, [], [], f"large_source_file:{p.name}"))
                continue
            if p.suffix.lower() == ".csv":
                out.append(read_csv_source(p))
            elif p.suffix.lower() == ".json":
                obj = read_json_safe(p)
                obj = _v5_json_filter(obj, cut)
                txt = json.dumps(obj, ensure_ascii=False) if obj is not None else read_text_safe(p, 30000)
                if _v5_filter_text_by_cutoff is not None:
                    txt, removed = _v5_filter_text_by_cutoff(txt, cut, max_chars=30000)
                    if removed:
                        txt += f"\n[date_cut_off_filter] removed_future_text_lines={removed} date_cut_off={cut}"
                out.append(SourceFile(str(p), ".json", 0, [], [], txt[:30000], obj))
            else:
                txt = read_text_safe(p, 30000)
                if _v5_filter_text_by_cutoff is not None:
                    txt, removed = _v5_filter_text_by_cutoff(txt, cut, max_chars=30000)
                    if removed:
                        txt += f"\n[date_cut_off_filter] removed_future_text_lines={removed} date_cut_off={cut}"
                out.append(SourceFile(str(p), p.suffix.lower(), 0, [], [], txt[:30000]))
        except Exception:
            continue
    return out


def text_corpus(sources: list[SourceFile]) -> str:  # type: ignore[override]
    chunks: list[str] = []
    cut = current_date_cut_off()
    for sf in sources:
        chunks.append(Path(sf.path).name)
        if sf.columns:
            chunks.append(" ".join(sf.columns))
        if sf.rows:
            for row in latest_rows(sf.rows)[:60]:
                chunks.append(" ".join(str(v)[:250] for v in row.values()))
        if sf.text:
            txt = sf.text[:8000]
            if _v5_filter_text_by_cutoff is not None:
                txt, _ = _v5_filter_text_by_cutoff(txt, cut, max_chars=8000)
            chunks.append(txt)
        if sf.json_obj is not None:
            try:
                obj = _v5_json_filter(sf.json_obj, cut)
                chunks.append(json.dumps(obj, ensure_ascii=False)[:20000])
            except Exception:
                pass
    return "\n".join(chunks)


def recency_score(sources: list[SourceFile]) -> float:  # type: ignore[override]
    if not sources:
        return 0.0
    today = current_kst_date()
    dates = []
    for sf in sources:
        if sf.rows:
            for r in sf.rows[:2000]:
                d = _v5_row_date(r) if _v5_row_date is not None else None
                if d and d <= today:
                    dates.append(d)
        if sf.text:
            for m in re.finditer(r"20\d{2}[-./]?\d{0,2}[-./]?\d{0,2}", sf.text[:20000]):
                d = maybe_date(m.group(0))
                if d and d <= today:
                    dates.append(d)
    if not dates:
        return 0.65
    latest = max(dates)
    days = max(0, (today - latest).days)
    return round(max(0.2, min(1.0, 1.0 - days / 730.0)), 4)
