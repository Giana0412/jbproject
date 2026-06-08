from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

from .analyzer import analyze_finance
from .config import COMPANIES_DIR, WORKSPACE_DIR
from .data_loader import check_warning_stock, load_finance_data, load_stock_data, get_stock_data_range
from .prompts import build_prompt, build_extended_prompt

try:
    from common.data_paths import (
        company_name as _canonical_company_name,
        company_slug as _company_slug,
        decode_escaped_unicode as _decode_escaped_unicode,
        warning_csv_path as _canonical_warning_csv_path,
    )
except Exception:  # pragma: no cover - standalone fallback
    _canonical_company_name = None  # type: ignore[assignment]
    _company_slug = None  # type: ignore[assignment]
    _canonical_warning_csv_path = None  # type: ignore[assignment]

    def _decode_escaped_unicode(value: Any) -> str:  # type: ignore[no-redef]
        return str(value or "")


def _safe_company_slug(value: str, default: str | None = None) -> str:
    if callable(_company_slug):
        try:
            return str(_company_slug(value, default=default)).strip()
        except Exception:
            pass
    return (default or value or "").strip()


def _safe_company_display(value: str, fallback: str | None = None) -> str:
    if callable(_canonical_company_name):
        try:
            return str(_canonical_company_name(value)).strip()
        except Exception:
            pass
    return (fallback or value or "").strip()


def _first_existing_path(candidates: list[Path], default: Path) -> Path:
    for path in candidates:
        if path.exists():
            return path
    return default


def resolve_company_files(company_name: str, display_name: str | None = None) -> tuple[Path, Path, str]:
    """Resolve the fixed finance-agent input files.

    Canonical input layout:
      data/반도체/<회사명>/finance/<회사명>_재무.csv
      data/반도체/<회사명>/finance/<회사명>_주식.csv
    """
    raw = _decode_escaped_unicode(str(company_name or "")).strip()
    display = _decode_escaped_unicode(str(display_name or "")).strip()
    slug = _safe_company_slug(raw or display, default=raw or display)
    canonical_display = _safe_company_display(slug, fallback=display or raw or slug)
    finance_dir = COMPANIES_DIR / canonical_display / "finance"
    finance_candidates = [
        finance_dir / f"{canonical_display}_재무.csv",
        finance_dir / f"{canonical_display}_재무데이터.csv",
        finance_dir / f"{canonical_display}_finance.csv",
        finance_dir / f"{slug}_finance.csv",
        finance_dir / f"{slug}_재무.csv",
    ]
    stock_candidates = [
        finance_dir / f"{canonical_display}_주식.csv",
        finance_dir / f"{canonical_display}_stock.csv",
        finance_dir / f"{canonical_display}_주가.csv",
        finance_dir / f"{slug}_stock.csv",
        finance_dir / f"{slug}_주식.csv",
        finance_dir / f"{slug}_주가.csv",
    ]
    finance_path = _first_existing_path(finance_candidates, finance_candidates[0])
    stock_path = _first_existing_path(stock_candidates, stock_candidates[0])

    return finance_path, stock_path, slug


def finance_output_paths(finance_path: Path, company_name: str) -> tuple[Path, Path]:
    output_dir = finance_path.parent
    return (
        output_dir / f"{company_name}_finance.json",
        output_dir / f"{company_name}_finance_agent_packet.json",
    )


def write_json(path: Path, payload: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


# -----------------------------------------------------------------------------
# Finance packet builder using prompts.py as the primary interpretation layer
# -----------------------------------------------------------------------------
# 목적
# - 팀원이 만든 prompts.py는 그대로 사용한다.
# - LLM이 prompts.py 규칙에 따라 만든 Finance summary JSON을
#   최종 산출물에 최대한 반영한다.
# - 다만 First Auditor는 claim 단위로 숫자·기간·단위·evidence_id를 검증하므로,
#   pass/fail 대상 claims[]는 로컬 CSV에서 직접 확인 가능한 수치로 정규화한다.
#
# 구조
# 1) prompts.py → analyze_finance() → llm_data 생성
# 2) 로컬 CSV metric을 metric_snapshots/report_core_points에 반영
# 3) LLM의 key_findings/key_risks/domain_signal은 Finance summary에 반영
# 4) Auditor용 claims[]는 evidence_id와 1:1 연결된 안전 claim만 생성
# 5) 검증 packet은 중복 alias 없이 evidence/claims와 최소 raw_payload만 보존
# -----------------------------------------------------------------------------


def _num(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return float(value)
    text = str(value).strip().replace(",", "").replace("%", "")
    if not text or text.lower() in {"nan", "none", "null", "확인 제한"}:
        return None
    try:
        value_f = float(text)
    except Exception:
        return None
    if math.isnan(value_f) or math.isinf(value_f):
        return None
    return value_f


def _fmt_metric_value(value: Any, unit: str | None = None, digits: int = 2) -> str:
    value_f = _num(value)
    if value_f is None:
        return "확인 제한"
    if unit == "원":
        return f"{value_f:,.0f}원"
    if unit:
        return f"{value_f:.{digits}f}{unit}"
    return f"{value_f:.{digits}f}"


def _latest_row(rows: list[dict[str, Any]]) -> dict[str, Any]:
    clean_rows = [r for r in rows if isinstance(r, dict) and _num(r.get("year")) is not None]
    if not clean_rows:
        return {}
    return max(clean_rows, key=lambda r: int(_num(r.get("year")) or 0))


def _latest_recent_stock(recent_rows: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [r for r in recent_rows if isinstance(r, dict) and r.get("date")]
    if not rows:
        return {}
    rows = sorted(rows, key=lambda r: str(r.get("date")))
    return rows[-1]


def _clean_source_name(path: Path) -> str:
    try:
        return path.name
    except Exception:
        return str(path)


def _clean_text(text: Any, limit: int = 260) -> str:
    text = str(text or "").replace("\n", " ").strip()
    text = re.sub(r"\s+", " ", text)
    if len(text) > limit:
        return text[: limit - 1].rstrip() + "…"
    return text


def _evidence(
    *,
    evidence_id: str,
    source_type: str,
    source: str,
    metric: str,
    value: Any,
    unit: str | None,
    period: str | int | None,
    snippet: str,
    label: str | None = None,
    prompt_rationale: str | None = None,
) -> dict[str, Any]:
    numeric_value = _num(value)
    return {
        "evidence_id": evidence_id,
        "source_type": source_type,
        "source": source,
        "metric": metric,
        "label": label or metric,
        "value": numeric_value if numeric_value is not None else value,
        "unit": unit,
        "period": str(period) if period not in (None, "") else None,
        "snippet": snippet,
        "prompt_rationale": prompt_rationale,
    }


def _claim(claim_id: str, text: str, evidence_ids: list[str], *, audit_safe: bool = True) -> dict[str, Any]:
    return {
        "claim_id": claim_id,
        "text": text,
        "evidence_ids": evidence_ids,
        "audit_safe": audit_safe,
    }


METRIC_LABELS: dict[str, str] = {
    "sales_growth": "매출성장률",
    "operating_margin": "영업이익률",
    "roe": "ROE",
    "fcf": "FCF",
    "debt_ratio": "부채비율",
    "annual_return_%": "연수익률",
    "annual_mdd_%": "연간 MDD",
    "volume_mean": "거래량",
    "ma20_ratio_mean": "MA20 대비 비율",
    "vkospi_mean": "변동성지수",
    "latest_close": "최근 종가",
    "warning_stock": "투자경고 여부",
}


METRIC_DESCRIPTIONS: dict[str, str] = {
    "sales_growth": "성장성 방향을 보여주는 핵심 재무 지표입니다.",
    "operating_margin": "영업 단계 수익성 부담 여부를 판단하는 핵심 지표입니다.",
    "roe": "자기자본 대비 수익성 수준을 확인하는 지표입니다.",
    "fcf": "투자·운전자본 변동을 반영한 현금창출력을 확인하는 지표입니다.",
    "debt_ratio": "재무 레버리지와 안정성 부담을 확인하는 지표입니다.",
    "annual_return_%": "해당 연도 주가 성과를 보여주는 지표입니다.",
    "annual_mdd_%": "투자자가 경험할 수 있는 최대 낙폭 위험을 보여주는 지표입니다.",
    "volume_mean": "해당 연도 평균 거래량을 통해 시장 관심과 유동성을 확인하는 지표입니다.",
    "ma20_ratio_mean": "현재 가격이 20일 이동평균선(MA20) 대비 얼마나 떨어져/올라가 있는지 보여주는 지표입니다.",
    "vkospi_mean": "시장 변동성 환경을 함께 확인하기 위한 보조 지표입니다.",
}


def _build_report_points_from_metrics(
    *,
    company_name: str,
    evidence_by_metric: dict[str, dict[str, Any]],
) -> tuple[list[str], list[str]]:
    report_points: list[str] = []
    missing_metrics: list[str] = []
    mandatory_order = [
        "sales_growth",
        "operating_margin",
        "roe",
        "fcf",
        "debt_ratio",
        "annual_return_%",
        "annual_mdd_%",
        "volume_mean",
        "ma20_ratio_mean",
        "vkospi_mean",
    ]
    for metric in mandatory_order:
        label = METRIC_LABELS.get(metric, metric)
        if metric in evidence_by_metric:
            ev = evidence_by_metric[metric]
            value_text = _fmt_metric_value(ev.get("value"), ev.get("unit"))
            period = ev.get("period") or "최근"
            report_points.append(
                f"{label}: {company_name} {period} 기준 {label} 값은 {value_text}이며, {METRIC_DESCRIPTIONS.get(metric, '재무·주가 판단에 필요한 지표입니다')}"
            )
        else:
            missing_metrics.append(label)

    return report_points, missing_metrics


SUMMARY_METRIC_CANDIDATES: list[tuple[str, str | None, str, str]] = [
    (
        "financial_stability",
        "debt_ratio",
        "debt_ratio",
        "부채비율 기준 재무 레버리지와 안정성 부담을 확인합니다.",
    ),
    (
        "repayment_capacity",
        "operating_margin",
        "operating_margin",
        "영업이익률 기준 본업 이익으로 상환재원을 만들 수 있는지 확인합니다.",
    ),
    (
        "debt_maturity_structure",
        None,
        "단기차입금/장기차입금/만기별 상환 스케줄",
        "차입금 만기 구조 데이터가 없어 차환 부담은 추가 확인이 필요합니다.",
    ),
    (
        "interest_coverage",
        None,
        "영업이익/이자비용",
        "이자비용 데이터가 없어 이자보상능력은 추가 확인이 필요합니다.",
    ),
    (
        "cashflow_buffer",
        "fcf",
        "fcf",
        "FCF 기준 내부 현금흐름으로 투자와 상환 부담을 감당할 수 있는지 확인합니다.",
    ),
]


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [value]


def _clamp_signal(value: Any, default: float = 0.0) -> float:
    try:
        out = float(value)
    except Exception:
        out = default
    return round(max(0.0, min(1.0, out)), 4)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def _safe_count(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except Exception:
        return default


def _valid_domain_label(value: Any) -> str | None:
    label = str(value or "").strip().lower()
    if label in {"positive", "neutral", "caution", "critical", "insufficient"}:
        return label
    return None


def _metric_snapshot_from_evidence(
    *,
    name: str,
    evidence: dict[str, Any],
    formula: str,
    interpretation: str,
) -> dict[str, Any]:
    source_refs = [
        ref
        for ref in (
            evidence.get("source_type"),
            evidence.get("source"),
            evidence.get("evidence_id"),
        )
        if ref
    ]
    return {
        "name": name,
        "value": evidence.get("value"),
        "unit": evidence.get("unit") or "",
        "period": str(evidence.get("period") or ""),
        "formula": formula,
        "source_refs": [str(v) for v in source_refs],
        "missing": False,
        "interpretation": interpretation,
    }


def _missing_metric_snapshot(name: str, formula: str, interpretation: str) -> dict[str, Any]:
    return {
        "name": name,
        "value": None,
        "unit": "",
        "period": "",
        "formula": formula,
        "source_refs": [],
        "missing": True,
        "interpretation": interpretation,
    }


def _normalize_metric_snapshots(value: Any) -> list[dict[str, Any]]:
    snapshots: list[dict[str, Any]] = []
    for item in _as_list(value):
        if not isinstance(item, dict):
            continue
        source_refs = item.get("source_refs")
        if not isinstance(source_refs, list):
            source_refs = _as_list(source_refs)
        snapshots.append(
            {
                "name": str(item.get("name") or item.get("metric") or "unknown_metric"),
                "value": item.get("value"),
                "unit": str(item.get("unit") or ""),
                "period": str(item.get("period") or ""),
                "formula": str(item.get("formula") or ""),
                "source_refs": [str(v) for v in source_refs if str(v).strip()],
                "missing": bool(item.get("missing", item.get("value") is None)),
                "interpretation": _clean_text(item.get("interpretation") or item.get("summary"), 320),
            }
        )
    return snapshots


def _local_metric_snapshots(evidence_by_metric: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    snapshots: list[dict[str, Any]] = []
    for name, metric, formula, interpretation in SUMMARY_METRIC_CANDIDATES:
        if metric and metric in evidence_by_metric:
            snapshots.append(
                _metric_snapshot_from_evidence(
                    name=name,
                    evidence=evidence_by_metric[metric],
                    formula=formula,
                    interpretation=interpretation,
                )
            )
        else:
            snapshots.append(_missing_metric_snapshot(name, formula, interpretation))
    return snapshots


def _finance_summary_json(
    *,
    company_name: str,
    field: str,
    stock_result: dict[str, Any],
    llm_data: dict[str, Any],
    summary: str,
    key_findings: list[str],
    key_risks: list[str],
    evidence_by_metric: dict[str, dict[str, Any]],
    latest_date: str | None,
    year: int | None,
) -> dict[str, Any]:
    company_payload = llm_data.get("company") if isinstance(llm_data.get("company"), dict) else {}
    ticker = (
        company_payload.get("ticker")
        or (stock_result.get("meta") or {}).get("ticker")
        or ""
    )
    as_of = str(llm_data.get("as_of") or latest_date or (f"{year}-12-31" if year else "YYYY-MM-DD"))

    local_snapshots = _local_metric_snapshots(evidence_by_metric)
    llm_snapshots = _normalize_metric_snapshots(llm_data.get("metric_snapshots"))
    metric_snapshots = llm_snapshots or local_snapshots

    snapshot_names = {str(item.get("name")) for item in metric_snapshots}
    for snapshot in local_snapshots:
        if str(snapshot.get("name")) not in snapshot_names:
            metric_snapshots.append(snapshot)
            snapshot_names.add(str(snapshot.get("name")))

    data_gaps = [
        _clean_text(v, 260)
        for v in _as_list(llm_data.get("data_gaps"))
        if _clean_text(v, 260)
    ]
    for snapshot in metric_snapshots:
        if snapshot.get("missing"):
            name = snapshot.get("name") or "unknown_metric"
            gap = f"{name} 산출을 위한 입력 데이터가 부족합니다."
            if gap not in data_gaps:
                data_gaps.append(gap)

    required_followups = [
        _clean_text(v, 260)
        for v in _as_list(llm_data.get("required_followups"))
        if _clean_text(v, 260)
    ]
    if not required_followups and data_gaps:
        required_followups = data_gaps[:5]

    condition_candidates = [
        _clean_text(v, 260)
        for v in _as_list(llm_data.get("condition_candidates"))
        if _clean_text(v, 260)
    ]
    if not condition_candidates:
        condition_candidates = [
            "이자비용 및 차입금 만기 구조 확인",
            "최근 분기 FCF와 영업이익률 개선 여부 확인",
        ]

    domain_label = _valid_domain_label(llm_data.get("domain_label")) or "insufficient"
    domain_signal = _safe_float(llm_data.get("domain_signal"), 0.0)

    missing_count = sum(1 for snapshot in metric_snapshots if snapshot.get("missing"))
    present_count = sum(1 for snapshot in metric_snapshots if not snapshot.get("missing"))
    total_count = len(metric_snapshots) or 1
    llm_dma = llm_data.get("dma_inputs") if isinstance(llm_data.get("dma_inputs"), dict) else {}
    dma_inputs = {
        "data_coverage": _clamp_signal(llm_dma.get("data_coverage"), present_count / total_count),
        "source_authority_score": _clamp_signal(llm_dma.get("source_authority_score"), 0.85 if present_count else 0.0),
        "recency_score": _clamp_signal(llm_dma.get("recency_score"), 0.75 if as_of != "YYYY-MM-DD" else 0.0),
        "conflict_count": _safe_count(llm_dma.get("conflict_count"), 0),
        "missing_critical_count": _safe_count(llm_dma.get("missing_critical_count"), missing_count),
    }

    return {
        "agent": "finance",
        "company": {
            "name": str(company_payload.get("name") or company_name),
            "ticker": str(ticker),
            "field": str(company_payload.get("field") or field or "반도체"),
        },
        "as_of": as_of,
        "summary": summary,
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "metric_snapshots": metric_snapshots[:8],
        "key_findings": key_findings[:8],
        "key_risks": key_risks[:8],
        "condition_candidates": condition_candidates[:8],
        "required_followups": required_followups[:8],
        "data_gaps": data_gaps[:8],
        "dma_inputs": dma_inputs,
    }


def build_auditor_safe_finance_packet(
    *,
    company_dir: str,
    company_name: str,
    finance_path: Path,
    stock_path: Path,
    warning_path: Path,
    finance_result: dict[str, Any],
    stock_result: dict[str, Any],
    warning_info: dict[str, Any],
    llm_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """prompts.py 분석 결과를 보고서에 살리고, audit claims는 CSV 기반으로 안정화한다."""
    llm_data = dict(llm_data or {})

    finance_rows = finance_result.get("finance_data") if isinstance(finance_result, dict) else []
    stock_metrics = stock_result.get("annual_metrics") if isinstance(stock_result, dict) else []
    yearly_summary = stock_result.get("yearly_summary") if isinstance(stock_result, dict) else []
    recent_1m = stock_result.get("recent_1m") if isinstance(stock_result, dict) else []

    latest_fin = _latest_row(finance_rows if isinstance(finance_rows, list) else [])
    latest_stock = _latest_row(stock_metrics if isinstance(stock_metrics, list) else [])
    latest_yearly = _latest_row(yearly_summary if isinstance(yearly_summary, list) else [])
    latest_recent = _latest_recent_stock(recent_1m if isinstance(recent_1m, list) else [])

    year = int(_num(latest_fin.get("year")) or _num(latest_stock.get("year")) or 0) or None
    stock_year = int(_num(latest_stock.get("year")) or year or 0) or None
    yearly_stock_year = int(_num(latest_yearly.get("year")) or stock_year or 0) or None
    latest_date = latest_recent.get("date")

    finance_source = _clean_source_name(finance_path)
    stock_source = _clean_source_name(stock_path)
    warning_source = _clean_source_name(warning_path)

    evidences: list[dict[str, Any]] = []
    claims: list[dict[str, Any]] = []
    evidence_by_metric: dict[str, dict[str, Any]] = {}

    def add_metric(
        *,
        idx: int,
        source_type: str,
        source: str,
        row: dict[str, Any],
        metric: str,
        unit: str | None,
        period: str | int | None,
        digits: int = 2,
    ) -> None:
        value = row.get(metric)
        value_n = _num(value)
        if value_n is None or period in (None, ""):
            return
        label = METRIC_LABELS.get(metric, metric)
        value_text = _fmt_metric_value(value_n, unit, digits=digits)
        evidence_id = f"finance.ev.{idx:03d}"
        ev = _evidence(
            evidence_id=evidence_id,
            source_type=source_type,
            source=source,
            metric=metric,
            label=label,
            value=value_n,
            unit=unit,
            period=period,
            snippet=f"{company_name} {period} 기준 {label} 값은 {value_text}입니다.",
        )
        evidences.append(ev)
        evidence_by_metric[metric] = ev
        claims.append(
            _claim(
                f"finance.safe_cl.{idx:03d}",
                f"{company_name} {period} 기준 {label} 값은 {value_text}입니다.",
                [evidence_id],
            )
        )

    add_metric(idx=1, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="sales_growth", unit="%", period=yearly_stock_year)
    add_metric(idx=2, source_type="financial_csv", source=finance_source, row=latest_fin, metric="operating_margin", unit="%", period=year)
    add_metric(idx=3, source_type="financial_csv", source=finance_source, row=latest_fin, metric="roe", unit="%", period=year)
    add_metric(idx=4, source_type="financial_csv", source=finance_source, row=latest_fin, metric="fcf", unit="원", period=year, digits=0)
    add_metric(idx=5, source_type="financial_csv", source=finance_source, row=latest_fin, metric="debt_ratio", unit="%", period=year)
    add_metric(idx=7, source_type="stock_csv", source=stock_source, row=latest_stock, metric="annual_return_%", unit="%", period=stock_year)
    add_metric(idx=8, source_type="stock_csv", source=stock_source, row=latest_stock, metric="annual_mdd_%", unit="%", period=stock_year)
    add_metric(idx=9, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="volume_mean", unit="주", period=yearly_stock_year, digits=0)
    add_metric(idx=10, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="ma20_ratio_mean", unit="배", period=yearly_stock_year, digits=4)
    add_metric(idx=11, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="vkospi_mean", unit=None, period=yearly_stock_year)

    latest_close = latest_recent.get("close")
    if latest_date and _num(latest_close) is not None:
        evidence_id = "finance.ev.012"
        ev = _evidence(
            evidence_id=evidence_id,
            source_type="stock_csv",
            source=stock_source,
            metric="latest_close",
            label="최근 종가",
            value=_num(latest_close),
            unit="원",
            period=latest_date,
            snippet=f"{company_name} {latest_date} 최근 종가 값은 {_fmt_metric_value(latest_close, '원')}입니다.",
        )
        evidences.append(ev)
        evidence_by_metric["latest_close"] = ev

    if warning_info:
        warning_flag = bool(warning_info.get("warning"))
        evidence_id = "finance.ev.013"
        ev = _evidence(
            evidence_id=evidence_id,
            source_type="warning_stock_csv",
            source=warning_source,
            metric="warning_stock",
            label="투자경고 여부",
            value=1 if warning_flag else 0,
            unit=None,
            period=warning_info.get("date") or warning_info.get("source_date") or "최근",
            snippet=(
                warning_info.get("message")
                or f"{company_name} 투자경고종목 해당 여부 값은 {1 if warning_flag else 0}입니다."
            ),
        )
        evidences.append(ev)
        evidence_by_metric["warning_stock"] = ev

    if not claims and evidences:
        first = evidences[0]
        claims.append(
            _claim(
                "finance.safe_cl.001",
                f"{company_name} finance 데이터에서 {first.get('label') or first.get('metric')} 값은 {first.get('value')}입니다.",
                [str(first.get("evidence_id"))],
            )
        )

    report_core_points, missing_metrics = _build_report_points_from_metrics(
        company_name=company_name,
        evidence_by_metric=evidence_by_metric,
    )

    key_findings: list[str] = []
    for value in llm_data.get("key_findings") or llm_data.get("key_thesis") or []:
        text = _clean_text(value, 220)
        if text and text not in key_findings:
            key_findings.append(text)
    if not key_findings:
        for point in report_core_points[:4]:
            clean_point = re.sub(r"\s*\(검증값:.*?\)$", "", point).strip()
            if clean_point and clean_point not in key_findings:
                key_findings.append(clean_point)


    key_risks: list[str] = []
    for value in llm_data.get("key_risks") or []:
        text = _clean_text(value, 220)
        if text and text not in key_risks:
            key_risks.append(text)
    operating_margin = latest_fin.get("operating_margin")
    debt_ratio = latest_fin.get("debt_ratio")
    if _num(operating_margin) is not None and (_num(operating_margin) or 0) < 0:
        key_risks.append(f"영업이익률 {_fmt_metric_value(operating_margin, '%')}로 수익성 부담을 확인해야 합니다.")
    if _num(debt_ratio) is not None and (_num(debt_ratio) or 0) >= 180:
        key_risks.append(f"부채비율 {_fmt_metric_value(debt_ratio, '%')}로 재무 레버리지 부담을 확인해야 합니다.")
    if _num(latest_stock.get("annual_mdd_%")) is not None and (_num(latest_stock.get("annual_mdd_%")) or 0) <= -25:
        key_risks.append(f"연간 MDD {_fmt_metric_value(latest_stock.get('annual_mdd_%'), '%')}로 주가 낙폭 리스크를 확인해야 합니다.")
    key_risks = list(dict.fromkeys([k for k in key_risks if k]))[:8]

    llm_summary = _clean_text(llm_data.get("summary"), 700)
    if llm_summary and "LLM 분석 실패" not in llm_summary and "validation errors" not in llm_summary:
        summary = llm_summary
    else:
        summary = "제공된 로컬 재무·주가 데이터 기준으로 핵심 지표를 점검했습니다."

    source_contexts = [
        f"financial_csv={finance_source}",
        f"stock_csv={stock_source}",
        f"warning_stock_csv={warning_source}",
        "prompts.py Finance summary fields are preserved where available.",
        "First Auditor claims are CSV-grounded one-to-one evidence claims for stable actual-information verification.",
    ]
    if missing_metrics:
        source_contexts.append("필수 지표 산출 한계: " + ", ".join(missing_metrics))

    finance_summary = _finance_summary_json(
        company_name=company_name,
        field="반도체",
        stock_result=stock_result,
        llm_data=llm_data,
        summary=summary,
        key_findings=key_findings,
        key_risks=key_risks,
        evidence_by_metric=evidence_by_metric,
        latest_date=latest_date,
        year=year,
    )

    packet = {
        "agent_name": "finance",
        "company_name": company_name,
        "company_dir": company_dir,
        "industry_type": "반도체",
        "summary": summary,
        "domain_label": finance_summary.get("domain_label"),
        "domain_signal": finance_summary.get("domain_signal"),
        "metric_snapshots": finance_summary.get("metric_snapshots"),
        "key_findings": key_findings[:8],
        "key_thesis": key_findings[:8],
        "key_risks": key_risks[:8],
        "condition_candidates": finance_summary.get("condition_candidates"),
        "required_followups": finance_summary.get("required_followups"),
        "data_gaps": finance_summary.get("data_gaps"),
        "dma_inputs": finance_summary.get("dma_inputs"),
        "finance_summary": finance_summary,
        "report_core_points": report_core_points[:12],
        "missing_prompt_metrics": missing_metrics,
        "evidence": evidences,
        "claims": claims,
        "warning_note": warning_info.get("message") if isinstance(warning_info, dict) else None,
        "source_contexts": source_contexts,
        "raw_payload": {
            "latest_financial_row": latest_fin,
            "latest_stock_metric": latest_stock,
            "latest_yearly_summary": latest_yearly,
            "latest_recent_stock_row": latest_recent,
            "audit_policy": "prompts_py_used_for_interpretation_claims_grounded_by_local_csv",
        },
    }

    return packet


def to_chair_view(packet: dict[str, Any]) -> dict[str, Any]:
    """Full audit packet에서 새 Finance summary JSON만 추출한다."""
    finance_summary = packet.get("finance_summary")
    if isinstance(finance_summary, dict):
        return finance_summary

    return {
        "agent": "finance",
        "company": {
            "name": packet.get("company_name") or "",
            "ticker": "",
            "field": packet.get("industry_type") or "반도체",
        },
        "as_of": "YYYY-MM-DD",
        "summary": packet.get("summary") or "",
        "domain_label": packet.get("domain_label") or "insufficient",
        "domain_signal": _safe_float(packet.get("domain_signal"), 0.0),
        "metric_snapshots": _normalize_metric_snapshots(packet.get("metric_snapshots")),
        "key_findings": (packet.get("key_findings") or packet.get("key_thesis") or [])[:8],
        "key_risks": (packet.get("key_risks") or [])[:8],
        "condition_candidates": (packet.get("condition_candidates") or [])[:8],
        "required_followups": (packet.get("required_followups") or [])[:8],
        "data_gaps": (packet.get("data_gaps") or [])[:8],
        "dma_inputs": packet.get("dma_inputs")
        or {
            "data_coverage": 0.0,
            "source_authority_score": 0.0,
            "recency_score": 0.0,
            "conflict_count": 0,
            "missing_critical_count": 0,
        },
    }


def run_finance_agent(company_name: str, display_name: str | None = None) -> dict:
    finance_path, stock_path, resolved_name = resolve_company_files(company_name, display_name)
    display_name = (display_name or _safe_company_display(resolved_name, fallback=resolved_name)).strip()

    print(f"[{company_name}] 재무 분석을 시작합니다...")

    try:
        warning_path = _canonical_warning_csv_path() if callable(_canonical_warning_csv_path) else WORKSPACE_DIR / "투자경고종목.csv"
    except Exception:
        warning_path = WORKSPACE_DIR / "투자경고종목.csv"

    if not finance_path.exists():
        raise FileNotFoundError(f"재무 데이터 파일을 찾을 수 없습니다: {finance_path}")

    if not stock_path.exists():
        raise FileNotFoundError(f"주식 데이터 파일을 찾을 수 없습니다: {stock_path}")

    if not warning_path.exists():
        print(f"[경고] 투자경고종목 데이터 파일을 찾을 수 없습니다: {warning_path}. 경고 검사를 생략합니다.")
        warning_info = {"warning": False, "message": None, "source_date": None}
    else:
        warning_info = check_warning_stock(str(warning_path), display_name)

    finance_result = load_finance_data(str(finance_path))
    stock_result = load_stock_data(str(stock_path))

    # 팀원이 작성한 prompts.py를 그대로 사용한다.
    prompt = build_prompt(
        company_name=display_name,
        finance_result=finance_result,
        stock_result=stock_result,
        warning_info=warning_info,
    )

    def get_extended_data(start_date: str, end_date: str) -> str:
        extended_data = get_stock_data_range(str(stock_path), start_date, end_date)
        return build_extended_prompt(prompt, extended_data, start_date, end_date)

    llm_data: dict[str, Any] = {}
    try:
        response = analyze_finance(prompt, get_extended_data=get_extended_data)
        llm_data = response.model_dump()
    except Exception as exc:
        # API 장애나 네트워크 실패 시에도 파이프라인은 유지한다.
        # 단, 사용자-facing summary에는 긴 validation/traceback 문구를 넣지 않는다.
        print(f"[finance] Gemini LLM 분석 실패 → NVIDIA 자동 fallback 없이 로컬 CSV 기반 검증 패킷으로 대체합니다: {exc}")
        llm_data = {
            "agent": "finance",
            "company": {
                "name": display_name,
                "ticker": (stock_result.get("meta") or {}).get("ticker", ""),
                "field": "반도체",
            },
            "as_of": "YYYY-MM-DD",
            "summary": "제공된 로컬 재무·주가 데이터 기준으로 핵심 지표를 점검했습니다.",
            "domain_label": "insufficient",
            "domain_signal": 0.0,
            "metric_snapshots": [],
            "key_findings": [],
            "key_risks": [],
            "condition_candidates": [],
            "required_followups": [],
            "data_gaps": [],
            "dma_inputs": {
                "data_coverage": 0.0,
                "source_authority_score": 0.0,
                "recency_score": 0.0,
                "conflict_count": 0,
                "missing_critical_count": 0,
            },
            "llm_error": str(exc),
        }

    # 1) Compact audit packet 생성 (auditor 검증용 구조 유지)
    audit_packet = build_auditor_safe_finance_packet(
        company_dir=company_name,
        company_name=display_name,
        finance_path=finance_path,
        stock_path=stock_path,
        warning_path=warning_path,
        finance_result=finance_result,
        stock_result=stock_result,
        warning_info=warning_info,
        llm_data=llm_data,
    )

    # 2) Finance summary JSON과 audit packet을 분리하고, 각각 별도 JSON으로 저장한다.
    chair_json = to_chair_view(audit_packet)
    finance_json_path, packet_json_path = finance_output_paths(finance_path, display_name)
    write_json(finance_json_path, chair_json)
    write_json(packet_json_path, audit_packet)

    return {
        "chair_json": chair_json,
        "finance_summary": chair_json,
        "_audit_packet": audit_packet,
        "output_files": {
            "finance_json": str(finance_json_path),
            "finance_agent_packet_json": str(packet_json_path),
        },
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Finance Agent")
    parser.add_argument(
        "--company",
        type=str,
        required=True,
        help="표시용 회사명. 비우면 company.yaml의 corp_name 사용",
    )

    args = parser.parse_args(argv)
    result = run_finance_agent(args.company)

    # terminal 출력은 새 Finance Agent summary JSON을 사용한다.
    print("\n[분석 결과 (Finance Summary)]")
    print(json.dumps(result["chair_json"], ensure_ascii=False, indent=2))
    return 0
