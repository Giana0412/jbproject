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


def resolve_company_files(company_name: str) -> tuple[Path, Path, str]:
    company_name = company_name.strip()
    company_path = COMPANIES_DIR / company_name / "finance"

    finance_file = f"{company_name}_재무.csv"
    stock_file = f"{company_name}_주식.csv"

    finance_path = company_path / finance_file
    stock_path = company_path / stock_file

    return finance_path, stock_path, company_name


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
# - LLM이 prompts.py 규칙에 따라 만든 summary/key_thesis/key_risks/evidence/rationale을
#   최종 Chair 보고서에 최대한 반영한다.
# - 다만 First Auditor는 claim 단위로 숫자·기간·단위·evidence_id를 검증하므로,
#   pass/fail 대상 claims[]는 로컬 CSV에서 직접 확인 가능한 수치로 정규화한다.
#
# 구조
# 1) prompts.py → analyze_finance() → llm_data 생성
# 2) llm_data.evidence의 metric/rationale을 로컬 CSV metric과 매칭
# 3) 매칭된 항목은 보고서용 report_core_points에 반영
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


def _fmt_num(value: Any, digits: int = 2) -> str:
    value_f = _num(value)
    if value_f is None:
        return "확인 제한"
    return f"{value_f:.{digits}f}"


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


def _latest_stock_metric(rows: list[dict[str, Any]]) -> dict[str, Any]:
    clean_rows = [r for r in rows if isinstance(r, dict) and _num(r.get("year")) is not None]
    if not clean_rows:
        return {}
    return max(clean_rows, key=lambda r: int(_num(r.get("year")) or 0))


def _latest_yearly_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    clean_rows = [r for r in rows if isinstance(r, dict) and _num(r.get("year")) is not None]
    if not clean_rows:
        return {}
    return max(clean_rows, key=lambda r: int(_num(r.get("year")) or 0))


def _latest_recent_stock(recent_rows: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [r for r in recent_rows if isinstance(r, dict) and r.get("Date")]
    if not rows:
        return {}
    rows = sorted(rows, key=lambda r: str(r.get("Date")))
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
    return {
        "evidence_id": evidence_id,
        "source_type": source_type,
        "source": source,
        "metric": metric,
        "label": label or metric,
        "value": _num(value) if _num(value) is not None else value,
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
    "sales_growth_%": "매출성장률",
    "operating_margin_%": "영업이익률",
    "ROE_%": "ROE",
    "fcf": "FCF",
    "debt_ratio_%": "부채비율",
    "current_ratio_%": "유동비율",
    "annual_return_%": "연수익률",
    "annual_mdd_%": "연간 MDD",
    "volume_mean": "거래량",
    "volume_ma_ratio_mean": "이동평균 대비 비율",
    "vkospi_mean": "변동성지수",
    "latest_close": "최근 종가",
    "warning_stock": "투자경고 여부",
}


METRIC_DESCRIPTIONS: dict[str, str] = {
    "sales_growth_%": "성장성 방향을 보여주는 핵심 재무 지표입니다.",
    "operating_margin_%": "영업 단계 수익성 부담 여부를 판단하는 핵심 지표입니다.",
    "ROE_%": "자기자본 대비 수익성 수준을 확인하는 지표입니다.",
    "fcf": "투자·운전자본 변동을 반영한 현금창출력을 확인하는 지표입니다.",
    "debt_ratio_%": "재무 레버리지와 안정성 부담을 확인하는 지표입니다.",
    "current_ratio_%": "단기 유동성 대응력을 확인하는 지표입니다.",
    "annual_return_%": "해당 연도 주가 성과를 보여주는 지표입니다.",
    "annual_mdd_%": "투자자가 경험할 수 있는 최대 낙폭 위험을 보여주는 지표입니다.",
    "volume_mean": "해당 연도 평균 거래량을 통해 시장 관심과 유동성을 확인하는 지표입니다.",
    "volume_ma_ratio_mean": "거래량이 이동평균 대비 어느 수준인지 보여주는 수급 지표입니다.",
    "vkospi_mean": "시장 변동성 환경을 함께 확인하기 위한 보조 지표입니다.",
}


PROMPT_METRIC_ALIASES: list[tuple[str, tuple[str, ...]]] = [
    ("sales_growth_%", ("sales_growth", "매출성장", "매출 성장")),
    ("operating_margin_%", ("operating_margin", "영업이익률", "영업 이익률")),
    ("ROE_%", ("roe", "자기자본")),
    ("fcf", ("fcf", "free cash", "현금흐름", "현금 흐름")),
    ("debt_ratio_%", ("debt_ratio", "부채비율", "부채 비율")),
    ("current_ratio_%", ("current_ratio", "유동비율", "유동 비율")),
    ("annual_return_%", ("annual_return", "연수익률", "연 수익률", "수익률")),
    ("annual_mdd_%", ("annual_mdd", "mdd", "최대낙폭", "최대 낙폭")),
    ("volume_mean", ("volume", "거래량")),
    ("volume_ma_ratio_mean", ("이동평균", "이동 평균", "ma_ratio", "moving average")),
    ("vkospi_mean", ("vkospi", "변동성지수", "변동성 지수")),
]


def _canonical_metric(metric: Any) -> str | None:
    text = str(metric or "").strip().lower()
    if not text:
        return None
    normalized = text.replace(" ", "_")
    for key in METRIC_LABELS:
        if normalized == key.lower() or text == METRIC_LABELS[key].lower():
            return key
    for key, aliases in PROMPT_METRIC_ALIASES:
        for alias in aliases:
            if alias.lower() in text:
                if key == "annual_return_%" and "mdd" in text:
                    continue
                if key == "volume_mean" and ("이동" in text or "ma_ratio" in text):
                    continue
                return key
    return None


def _prompt_evidence_items(llm_data: dict[str, Any]) -> list[dict[str, Any]]:
    values = llm_data.get("evidence") if isinstance(llm_data, dict) else []
    return [v for v in values if isinstance(v, dict)] if isinstance(values, list) else []


def _build_report_points_from_prompt(
    *,
    company_name: str,
    prompt_items: list[dict[str, Any]],
    evidence_by_metric: dict[str, dict[str, Any]],
) -> tuple[list[str], list[dict[str, Any]], list[str]]:
    report_points: list[str] = []
    prompt_report_items: list[dict[str, Any]] = []
    used_metrics: set[str] = set()

    for item in prompt_items:
        metric = _canonical_metric(item.get("metric"))
        rationale = _clean_text(item.get("rationale"), 260)
        if not metric or metric not in evidence_by_metric:
            continue
        ev = evidence_by_metric[metric]
        label = METRIC_LABELS.get(metric, metric)
        value_text = _fmt_metric_value(ev.get("value"), ev.get("unit"))
        period = ev.get("period") or "최근"
        if rationale and "산출 불가" not in rationale:
            point = f"{label}: {rationale} (검증값: {period} 기준 {value_text})"
        else:
            point = f"{label}: {company_name} {period} 기준 {label} 값은 {value_text}이며, {METRIC_DESCRIPTIONS.get(metric, '재무·주가 판단에 필요한 지표입니다')}"
        if point not in report_points:
            report_points.append(point)
        prompt_report_items.append(
            {
                "metric": metric,
                "label": label,
                "prompt_value": item.get("value"),
                "prompt_rationale": rationale,
                "matched_evidence_id": ev.get("evidence_id"),
                "verified_value": ev.get("value"),
                "unit": ev.get("unit"),
                "period": ev.get("period"),
                "report_sentence": point,
            }
        )
        used_metrics.add(metric)

    missing_metrics: list[str] = []
    mandatory_order = [
        "sales_growth_%",
        "operating_margin_%",
        "ROE_%",
        "fcf",
        "debt_ratio_%",
        "annual_return_%",
        "annual_mdd_%",
        "volume_mean",
        "volume_ma_ratio_mean",
        "vkospi_mean",
    ]
    for metric in mandatory_order:
        label = METRIC_LABELS.get(metric, metric)
        if metric in used_metrics:
            continue
        if metric in evidence_by_metric:
            ev = evidence_by_metric[metric]
            value_text = _fmt_metric_value(ev.get("value"), ev.get("unit"))
            period = ev.get("period") or "최근"
            report_points.append(
                f"{label}: {company_name} {period} 기준 {label} 값은 {value_text}이며, {METRIC_DESCRIPTIONS.get(metric, '재무·주가 판단에 필요한 지표입니다')}"
            )
        else:
            missing_metrics.append(label)

    return report_points, prompt_report_items, missing_metrics


def _opinion_from_metrics(latest_fin: dict[str, Any], latest_stock: dict[str, Any]) -> tuple[str, float, list[str]]:
    sales_growth = _num(latest_fin.get("sales_growth_%"))
    op_margin = _num(latest_fin.get("operating_margin_%"))
    fcf = _num(latest_fin.get("fcf"))
    debt_ratio = _num(latest_fin.get("debt_ratio_%"))
    current_ratio = _num(latest_fin.get("current_ratio_%"))
    annual_mdd = _num(latest_stock.get("annual_mdd_%"))
    annual_return = _num(latest_stock.get("annual_return_%"))

    positives: list[str] = []
    negatives: list[str] = []

    if sales_growth is not None and sales_growth > 0:
        positives.append("매출 성장률 양수")
    if fcf is not None and fcf > 0:
        positives.append("FCF 양수")
    if annual_return is not None and annual_return > 0:
        positives.append("연간 수익률 양수")

    if op_margin is not None and op_margin < 0:
        negatives.append("영업이익률 음수")
    if debt_ratio is not None and debt_ratio >= 180:
        negatives.append("부채비율 부담")
    if current_ratio is not None and current_ratio < 100:
        negatives.append("유동비율 100% 미만")
    if annual_mdd is not None and annual_mdd <= -30:
        negatives.append("MDD 30% 초과")

    if len(negatives) >= 4:
        return "매도", 0.62, positives + negatives
    if len(positives) >= 3 and len(negatives) <= 1:
        return "매수", 0.58, positives + negatives
    if len(negatives) >= 3 and len(positives) <= 1:
        return "매도", 0.58, positives + negatives
    return "보유", 0.55, positives + negatives


_SUMMARY_OPINION_RE = re.compile(
    r"(?:투자\s*)?의견\s*(?:은|는|:)?\s*(?:매수|매도|보유|중립|buy|sell|hold)"
    r"|(?:매수|매도|보유|중립|buy|sell|hold)\s*(?:의견|추천|판단|전략|결론|스탠스|접근|관점)",
    re.IGNORECASE,
)
_SUMMARY_REASON_RE = re.compile(r"^(?:그\s*)?(?:근거|이유|배경|이는|이것은|따라서|다만)|(?:근거|이유|때문)")


def _summary_sentences(text: str) -> list[str]:
    sentences = [part.strip() for part in re.findall(r"[^.!?]+[.!?]?", text) if part.strip()]
    return sentences or ([text.strip()] if text.strip() else [])


def _opinion_reason_text(signal_reasons: list[str]) -> str:
    reasons: list[str] = []
    for reason in signal_reasons:
        clean = _clean_text(reason, 80)
        if clean and clean not in reasons:
            reasons.append(clean)
    if reasons:
        return ", ".join(reasons[:4])
    return "확인 가능한 재무·주가 지표만으로 강한 방향성이 제한적이라는 점"


def _aligned_opinion_summary_sentence(opinion: str, signal_reasons: list[str]) -> str:
    return f"투자의견은 {opinion}입니다. 근거는 {_opinion_reason_text(signal_reasons)}입니다."


def _align_summary_to_opinion(summary: str, opinion: str, signal_reasons: list[str]) -> str:
    """LLM summary 안의 투자의견 문장과 그 근거를 top-level opinion에 맞춘다."""
    summary = _clean_text(summary, 700)
    aligned_sentence = _aligned_opinion_summary_sentence(opinion, signal_reasons)
    if not summary:
        return aligned_sentence

    output: list[str] = []
    replaced = False
    skip_next_reason = False
    for sentence in _summary_sentences(summary):
        if _SUMMARY_OPINION_RE.search(sentence):
            if not replaced:
                output.append(aligned_sentence)
                replaced = True
            skip_next_reason = True
            continue
        if skip_next_reason and _SUMMARY_REASON_RE.search(sentence):
            skip_next_reason = False
            continue
        skip_next_reason = False
        output.append(sentence)

    return _clean_text(" ".join(output), 350)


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
    recent_3m = stock_result.get("recent_3m") if isinstance(stock_result, dict) else []

    latest_fin = _latest_row(finance_rows if isinstance(finance_rows, list) else [])
    latest_stock = _latest_stock_metric(stock_metrics if isinstance(stock_metrics, list) else [])
    latest_yearly = _latest_yearly_summary(yearly_summary if isinstance(yearly_summary, list) else [])
    latest_recent = _latest_recent_stock(recent_3m if isinstance(recent_3m, list) else [])

    year = int(_num(latest_fin.get("year")) or _num(latest_stock.get("year")) or 0) or None
    stock_year = int(_num(latest_stock.get("year")) or year or 0) or None
    yearly_stock_year = int(_num(latest_yearly.get("year")) or stock_year or 0) or None
    latest_date = latest_recent.get("Date")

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
    ) -> str | None:
        value = row.get(metric)
        value_n = _num(value)
        if value_n is None or period in (None, ""):
            return None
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
        return evidence_id

    add_metric(idx=1, source_type="financial_csv", source=finance_source, row=latest_fin, metric="sales_growth_%", unit="%", period=year)
    add_metric(idx=2, source_type="financial_csv", source=finance_source, row=latest_fin, metric="operating_margin_%", unit="%", period=year)
    add_metric(idx=3, source_type="financial_csv", source=finance_source, row=latest_fin, metric="ROE_%", unit="%", period=year)
    add_metric(idx=4, source_type="financial_csv", source=finance_source, row=latest_fin, metric="fcf", unit="원", period=year, digits=0)
    add_metric(idx=5, source_type="financial_csv", source=finance_source, row=latest_fin, metric="debt_ratio_%", unit="%", period=year)
    add_metric(idx=6, source_type="financial_csv", source=finance_source, row=latest_fin, metric="current_ratio_%", unit="%", period=year)
    add_metric(idx=7, source_type="stock_csv", source=stock_source, row=latest_stock, metric="annual_return_%", unit="%", period=stock_year)
    add_metric(idx=8, source_type="stock_csv", source=stock_source, row=latest_stock, metric="annual_mdd_%", unit="%", period=stock_year)
    add_metric(idx=9, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="volume_mean", unit="주", period=yearly_stock_year, digits=0)
    add_metric(idx=10, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="volume_ma_ratio_mean", unit="배", period=yearly_stock_year, digits=4)
    add_metric(idx=11, source_type="stock_csv", source=stock_source, row=latest_yearly, metric="vkospi_mean", unit=None, period=yearly_stock_year)

    if latest_date and _num(latest_recent.get("Close")) is not None:
        evidence_id = "finance.ev.012"
        ev = _evidence(
            evidence_id=evidence_id,
            source_type="stock_csv",
            source=stock_source,
            metric="latest_close",
            label="최근 종가",
            value=_num(latest_recent.get("Close")),
            unit="원",
            period=latest_date,
            snippet=f"{company_name} {latest_date} 최근 종가 값은 {_fmt_metric_value(latest_recent.get('Close'), '원')}입니다.",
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

    prompt_items = _prompt_evidence_items(llm_data)
    report_core_points, _prompt_report_items, missing_metrics = _build_report_points_from_prompt(
        company_name=company_name,
        prompt_items=prompt_items,
        evidence_by_metric=evidence_by_metric,
    )

    opinion, confidence, signal_reasons = _opinion_from_metrics(latest_fin, latest_stock)

    key_thesis: list[str] = []
    for value in llm_data.get("key_thesis") or []:
        text = _clean_text(value, 220)
        if text and text not in key_thesis:
            key_thesis.append(text)
    if not key_thesis:
        for point in report_core_points[:4]:
            clean_point = re.sub(r"\s*\(검증값:.*?\)$", "", point).strip()
            if clean_point and clean_point not in key_thesis:
                key_thesis.append(clean_point)


    key_risks: list[str] = []
    for value in llm_data.get("key_risks") or []:
        text = _clean_text(value, 220)
        if text and text not in key_risks:
            key_risks.append(text)
    if _num(latest_fin.get("operating_margin_%")) is not None and (_num(latest_fin.get("operating_margin_%")) or 0) < 0:
        key_risks.append(f"영업이익률 {_fmt_metric_value(latest_fin.get('operating_margin_%'), '%')}로 수익성 부담을 확인해야 합니다.")
    if _num(latest_fin.get("debt_ratio_%")) is not None and (_num(latest_fin.get("debt_ratio_%")) or 0) >= 180:
        key_risks.append(f"부채비율 {_fmt_metric_value(latest_fin.get('debt_ratio_%'), '%')}로 재무 레버리지 부담을 확인해야 합니다.")
    if _num(latest_stock.get("annual_mdd_%")) is not None and (_num(latest_stock.get("annual_mdd_%")) or 0) <= -25:
        key_risks.append(f"연간 MDD {_fmt_metric_value(latest_stock.get('annual_mdd_%'), '%')}로 주가 낙폭 리스크를 확인해야 합니다.")
    key_risks = list(dict.fromkeys([k for k in key_risks if k]))[:8]

    llm_summary = _clean_text(llm_data.get("summary"), 700)
    if llm_summary and "LLM 분석 실패" not in llm_summary and "validation errors" not in llm_summary:
        summary = _align_summary_to_opinion(llm_summary, opinion, signal_reasons)
    else:
        summary = _aligned_opinion_summary_sentence(opinion, signal_reasons)

    source_contexts = [
        f"financial_csv={finance_source}",
        f"stock_csv={stock_source}",
        f"warning_stock_csv={warning_source}",
        "prompts.py evidence/rationale is preserved in report_core_points.",
        "First Auditor claims are CSV-grounded one-to-one evidence claims for stable actual-information verification.",
    ]
    if missing_metrics:
        source_contexts.append("필수 지표 산출 한계: " + ", ".join(missing_metrics))

    packet = {
        "agent_name": "finance",
        "company_name": company_name,
        "company_dir": company_dir,
        "industry_type": llm_data.get("industry_type") or "deeptech_semiconductor",
        "opinion": opinion,
        "confidence": confidence,
        "summary": summary,
        "key_thesis": key_thesis[:8],
        "key_risks": key_risks[:8],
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
            "signal_reasons": signal_reasons,
            "audit_policy": "prompts_py_used_for_interpretation_claims_grounded_by_local_csv",
        },
        "packet_version": "finance_prompts_grounded_v4_compact",
    }

    return packet


def to_chair_view(packet: dict[str, Any]) -> dict[str, Any]:
    """Full audit packet에서 Chair Agent/terminal용 경량 뷰만 추출한다.

    claims, evidence, raw_payload, source_contexts 등
    auditor 전용 필드는 포함하지 않는다.
    """
    # evidence 필드: snippet/summary 수준의 요약 목록만 전달
    evidence_items: list[dict[str, Any]] = []
    for ev in (packet.get("evidence") or packet.get("evidences") or []):
        if not isinstance(ev, dict):
            continue
        evidence_items.append({
            "metric": ev.get("label") or ev.get("metric"),
            "value": ev.get("value"),
            "unit": ev.get("unit"),
            "period": ev.get("period"),
            "snippet": ev.get("snippet") or ev.get("summary"),
        })

    return {
        "agent": "finance",
        "company_name": packet.get("company_name") or packet.get("company") or "",
        "industry_type": packet.get("industry_type") or "deeptech_semiconductor",
        "opinion": packet.get("opinion") or "보유",
        "confidence": packet.get("confidence") or 0.55,
        "summary": packet.get("summary") or "",
        "key_thesis": (packet.get("key_thesis") or [])[:8],
        "key_risks": (packet.get("key_risks") or [])[:8],
        "evidence": evidence_items[:12],
        "warning_note": packet.get("warning_note"),
    }


def run_finance_agent(company_name: str, display_name: str | None = None) -> dict:
    finance_path, stock_path, resolved_name = resolve_company_files(company_name)
    display_name = (display_name or resolved_name).strip()

    print(f"[{company_name}] 재무 분석을 시작합니다...")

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
        print(f"[finance] LLM 분석 실패 → 로컬 CSV 기반 검증 패킷으로 대체합니다: {exc}")
        llm_data = {
            "agent": "finance",
            "company_name": display_name,
            "industry_type": "deeptech_semiconductor",
            "summary": "제공된 로컬 재무·주가 데이터 기준으로 핵심 지표를 점검했습니다.",
            "key_thesis": [],
            "key_risks": [],
            "evidence": [],
            "warning_note": None,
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

    # 2) Chair JSON과 audit packet을 분리하고, 각각 별도 JSON으로 저장한다.
    chair_json = to_chair_view(audit_packet)
    finance_json_path, packet_json_path = finance_output_paths(finance_path, display_name)
    write_json(finance_json_path, chair_json)
    write_json(packet_json_path, audit_packet)

    return {
        "chair_json": chair_json,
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

    # terminal 출력은 Chair Agent에 전달되는 경량 JSON만 사용한다.
    print("\n[분석 결과 (Chair View)]")
    print(json.dumps(result["chair_json"], ensure_ascii=False, indent=2))
    return 0
