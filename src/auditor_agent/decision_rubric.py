from __future__ import annotations

"""Deterministic 3rd-stage recommendation rubric for the First Auditor.

This module is intentionally independent from individual agent code. It reads the packets
already collected by the Chair adapters and converts them into an auditable, quantitative
매수/보유/매도 signal before the Chair report is generated.
"""

import json
import math
import re
from typing import Any

AGENT_WEIGHTS: dict[str, float] = {
    # 문헌·IB·재무/신용 자료 기반의 균형형 기준.
    # Valuation을 유일한 anchor로 확정하지 않고,
    # 재무 지속성·기술 가치전환·가격 매력·시장 확인·촉매·거시 할인율을 함께 본다.
    "finance": 0.25,
    "valuation": 0.20,
    "tech": 0.20,
    "market": 0.15,
    "issue": 0.10,
    "macro": 0.10,
}

AGENT_KO: dict[str, str] = {
    "finance": "재무",
    "market": "시장",
    "tech": "기술",
    "valuation": "가치평가",
    "issue": "이슈",
    "macro": "거시",
}

POSITIVE_TERMS = [
    "성장", "개선", "흑자", "수혜", "확대", "회복", "견조", "호조", "반등",
    "수주", "계약", "채택", "양산", "등록", "존속", "특허", "정부과제", "기술이전",
    "positive", "buy", "bullish", "upside", "pass",
]

NEGATIVE_TERMS = [
    "적자", "손실", "악화", "둔화", "하락", "부진", "리스크", "소송", "규제",
    "차질", "지연", "감소", "고금리", "부채", "상장폐지", "오버행", "희석",
    "전환가액", "유상증자", "cb", "bw", "negative", "sell", "bearish", "downside",
]


def _to_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if math.isnan(float(value)) or math.isinf(float(value)):
            return None
        return float(value)
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null", "확인 제한"}:
        return None
    text = text.replace(",", "").replace("%", "").replace("원", "").strip()
    try:
        return float(text)
    except Exception:
        return None


def _json_text(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except Exception:
        return str(value or "")


def _clamp(value: float, low: float = -1.0, high: float = 1.0) -> float:
    return max(low, min(high, float(value)))


def _pct_to_ratio_or_percent(value: Any) -> float | None:
    """Return a percentage-point value, e.g. 12.3 means 12.3%."""
    num = _to_float(value)
    if num is None:
        return None
    # Some packets store ratios as 0.123, others store percentage points as 12.3.
    if -1.5 <= num <= 1.5:
        return num * 100.0
    return num


def _find_number_after_labels(text: str, labels: list[str]) -> float | None:
    for label in labels:
        patterns = [
            rf"{re.escape(label)}[^-+0-9]{{0,18}}([-+]?\d[\d,]*(?:\.\d+)?)\s*%?",
            rf"([-+]?\d[\d,]*(?:\.\d+)?)\s*%?\s*(?:인|의)?\s*{re.escape(label)}",
        ]
        for pat in patterns:
            m = re.search(pat, text, re.I)
            if m:
                return _to_float(m.group(1))
    return None


def _nested_get(data: Any, keys: list[str]) -> Any:
    """Depth-first search for one of keys in dict/list structures."""
    if isinstance(data, dict):
        for key in keys:
            if key in data and data.get(key) not in (None, ""):
                return data.get(key)
        for value in data.values():
            found = _nested_get(value, keys)
            if found not in (None, ""):
                return found
    elif isinstance(data, list):
        for value in data:
            found = _nested_get(value, keys)
            if found not in (None, ""):
                return found
    return None


def _metric(packet: dict[str, Any], labels: list[str], text: str | None = None) -> float | None:
    raw = _nested_get(packet, labels)
    num = _to_float(raw)
    if num is not None:
        return num
    return _find_number_after_labels(text or _json_text(packet), labels)


def _ratio_score(value: float | None, good: float, bad: float, *, higher_is_better: bool = True) -> float:
    if value is None:
        return 0.0
    if higher_is_better:
        if value >= good:
            return 1.0
        if value <= bad:
            return -1.0
        return (value - bad) / max(1e-9, (good - bad)) * 2 - 1
    if value <= good:
        return 1.0
    if value >= bad:
        return -1.0
    return (bad - value) / max(1e-9, (bad - good)) * 2 - 1


def _signal_to_label(signal: float) -> str:
    if signal >= 0.25:
        return "매수"
    if signal <= -0.25:
        return "매도"
    return "보유"


def _finance_signal(packet: dict[str, Any]) -> dict[str, Any]:
    text = _json_text(packet)
    sales_growth = _pct_to_ratio_or_percent(_metric(packet, ["sales_growth_%", "sales_growth", "매출성장률"], text))
    op_margin = _pct_to_ratio_or_percent(_metric(packet, ["operating_margin_%", "operating_margin", "영업이익률"], text))
    roe = _pct_to_ratio_or_percent(_metric(packet, ["ROE_%", "roe_%", "roe", "ROE"], text))
    fcf = _metric(packet, ["fcf", "FCF", "free_cash_flow", "잉여현금흐름"], text)
    debt_ratio = _pct_to_ratio_or_percent(_metric(packet, ["debt_ratio_%", "debt_ratio", "부채비율"], text))
    current_ratio = _pct_to_ratio_or_percent(_metric(packet, ["current_ratio_%", "current_ratio", "유동비율"], text))
    mdd = _pct_to_ratio_or_percent(_metric(packet, ["annual_mdd_%", "annual_mdd", "MDD", "연간 MDD"], text))
    warning = str(_nested_get(packet, ["warning_stock", "investment_warning", "투자경고"]) or "").lower()

    components = {
        "sales_growth": _ratio_score(sales_growth, good=12.0, bad=-5.0),
        "operating_margin": _ratio_score(op_margin, good=8.0, bad=-3.0),
        "roe": _ratio_score(roe, good=8.0, bad=-5.0),
        "fcf": 1.0 if fcf is not None and fcf > 0 else (-0.7 if fcf is not None and fcf < 0 else 0.0),
        "debt_ratio": _ratio_score(debt_ratio, good=100.0, bad=200.0, higher_is_better=False),
        "current_ratio": _ratio_score(current_ratio, good=130.0, bad=80.0),
        "mdd": _ratio_score(mdd, good=-10.0, bad=-35.0),
        "warning_stock": -1.0 if warning in {"true", "1", "yes", "y", "투자경고", "warning"} else 0.0,
    }
    weights = {
        "sales_growth": 0.14,
        "operating_margin": 0.18,
        "roe": 0.12,
        "fcf": 0.18,
        "debt_ratio": 0.16,
        "current_ratio": 0.10,
        "mdd": 0.10,
        "warning_stock": 0.02,
    }
    signal = sum(components[k] * weights[k] for k in weights)
    basis = []
    if sales_growth is not None:
        basis.append(f"매출성장률 {sales_growth:.2f}%")
    if op_margin is not None:
        basis.append(f"영업이익률 {op_margin:.2f}%")
    if roe is not None:
        basis.append(f"ROE {roe:.2f}%")
    if fcf is not None:
        basis.append(f"FCF {fcf:,.0f}")
    if debt_ratio is not None:
        basis.append(f"부채비율 {debt_ratio:.2f}%")
    if mdd is not None:
        basis.append(f"MDD {mdd:.2f}%")
    return {"signal": round(_clamp(signal), 4), "basis": basis, "components": components}


def _market_signal(packet: dict[str, Any]) -> dict[str, Any]:
    text = _json_text(packet)
    total_score = _metric(packet, ["total_score", "market_score", "score"], text)
    annual_return = _pct_to_ratio_or_percent(_metric(packet, ["annual_return_%", "annual_return", "연수익률"], text))
    mdd = _pct_to_ratio_or_percent(_metric(packet, ["annual_mdd_%", "annual_mdd", "MDD", "연간 MDD"], text))
    volume_ratio = _metric(packet, ["volume_ma_ratio_mean", "volume_ratio", "거래량비율"], text)
    volatility = _metric(packet, ["volatility", "vkospi_mean", "변동성"], text)

    if total_score is not None and 0 <= total_score <= 100:
        score_component = (total_score - 55.0) / 35.0
    else:
        score_component = 0.0
    components = {
        "market_score": _clamp(score_component),
        "annual_return": _ratio_score(annual_return, good=15.0, bad=-15.0),
        "mdd": _ratio_score(mdd, good=-10.0, bad=-35.0),
        "liquidity": _ratio_score(volume_ratio, good=1.2, bad=0.6),
        "volatility": _ratio_score(volatility, good=18.0, bad=35.0, higher_is_better=False),
    }
    weights = {"market_score": 0.35, "annual_return": 0.25, "mdd": 0.20, "liquidity": 0.10, "volatility": 0.10}
    signal = sum(components[k] * weights[k] for k in weights)
    basis = []
    if total_score is not None:
        basis.append(f"market_score {total_score:.2f}/100")
    if annual_return is not None:
        basis.append(f"연수익률 {annual_return:.2f}%")
    if mdd is not None:
        basis.append(f"MDD {mdd:.2f}%")
    return {"signal": round(_clamp(signal), 4), "basis": basis, "components": components}


def _original_view_signal(packet: dict[str, Any]) -> tuple[float, str | None]:
    """Use a specialist's original view as a small reference signal, not as a final answer."""
    candidates = [
        packet.get("opinion"),
        packet.get("final_opinion"),
        packet.get("recommendation"),
        packet.get("investment_view"),
    ]
    raw = packet.get("raw_payload") if isinstance(packet.get("raw_payload"), dict) else {}
    candidates.extend([raw.get("opinion"), raw.get("final_opinion"), raw.get("recommendation"), raw.get("investment_view")])
    for value in candidates:
        text = str(value or "").strip()
        if not text:
            continue
        upper = text.upper()
        if "매수" in text or "BUY" in upper:
            return 0.45, "매수"
        if "매도" in text or "SELL" in upper:
            return -0.45, "매도"
        if "보유" in text or "HOLD" in upper:
            return 0.0, "보유"
    return 0.0, None


def _score100_to_signal(value: Any, neutral: float = 60.0, scale: float = 35.0) -> float:
    num = _to_float(value)
    if num is None:
        return 0.0
    return _clamp((num - neutral) / max(scale, 1e-9))



def _tech_signal(packet: dict[str, Any]) -> dict[str, Any]:
    text = _json_text(packet)
    final_score = _metric(
        packet,
        [
            "final_tech_investor_score",
            "final_investor_tech_score",
            "final_bridge_score_after_ip_evidence",
            "tech_evidence_score",
            "investor_score",
        ],
        text,
    )
    bridge = _metric(packet, ["peer_adjusted_bridge_score", "tech_to_value_bridge_score", "bridge_score", "base_bridge_score"], text)
    peer_percentile = _metric(packet, ["peer_composite_percentile", "peer_percentile", "percentile"], text)
    ip_composite = _metric(packet, ["ip_evidence_composite_score", "ip_evidence_score", "ip_composite"], text)
    total = _metric(packet, ["total_score"], text)
    max_score = _metric(packet, ["max_score"], text) or 35.0
    legal_obj = _nested_get(packet, ["ip_legal_features", "ip_legal_stability"])
    if isinstance(legal_obj, dict):
        patents = _to_float(legal_obj.get("total_patents"))
        registered = _to_float(legal_obj.get("registered_patents_estimated") or legal_obj.get("registered_patents"))
        active = _to_float(legal_obj.get("alive_patents_estimated") or legal_obj.get("alive_patents"))
    else:
        patents = _metric(packet, ["normalized_patent_count", "patent_count", "patents", "특허"], text)
        registered = _metric(packet, ["registered_patent_count", "registered_patents", "등록특허"], text)
        active = _metric(packet, ["active_patent_count", "alive_patent_count", "alive_patents", "존속 가능 특허", "존속"], text)
    # Some rich Tech packets also contain claim_count/coverage rates; do not let those be mistaken for registered/alive patent counts.
    if patents is not None and registered is not None and registered > patents * 1.25:
        registered = None
    if patents is not None and active is not None and active > patents * 1.25:
        active = None
    if patents is not None and active is not None and active <= 1.5:
        active = None
    original_signal, original_label = _original_view_signal(packet)

    if final_score is None and bridge is not None:
        final_score = bridge
    if final_score is None and total is not None and max_score:
        final_score = total / max_score * 100.0

    score_component = _score100_to_signal(final_score, neutral=60.0, scale=35.0)
    peer_component = _score100_to_signal(peer_percentile, neutral=55.0, scale=35.0)
    ip_component = _score100_to_signal(ip_composite, neutral=50.0, scale=35.0)

    ip_quality = 0.0
    if patents and registered:
        ip_quality += 0.35 if registered / max(1.0, patents) >= 0.5 else -0.20
    if registered and active:
        ip_quality += 0.35 if active / max(1.0, registered) >= 0.6 else -0.20
    ip_quality = _clamp(ip_quality)

    has_commercial_terms = any(term in text for term in ["고객", "채택", "양산", "매출", "수익성", "CAPEX", "FCF", "사업화"])
    commercialization = 0.35 if has_commercial_terms else -0.20

    components = {
        "final_score": score_component,
        "peer_percentile": peer_component,
        "ip_composite": ip_component,
        "ip_quality": ip_quality,
        "commercialization": commercialization,
        "original_agent_view_reference": original_signal,
    }
    weights = {
        "final_score": 0.38,
        "peer_percentile": 0.18,
        "ip_composite": 0.15,
        "ip_quality": 0.09,
        "commercialization": 0.10,
        "original_agent_view_reference": 0.10,
    }
    signal = sum(components[k] * weights[k] for k in weights)
    basis = []
    if final_score is not None:
        basis.append(f"Tech 최종/Bridge 점수 {final_score:.2f}/100")
    if peer_percentile is not None:
        basis.append(f"peer percentile {peer_percentile:.2f}")
    if ip_composite is not None:
        basis.append(f"IP Evidence Composite {ip_composite:.2f}/100")
    if patents is not None:
        basis.append(f"특허 레코드 {patents:.0f}건")
    if registered is not None:
        basis.append(f"등록특허 {registered:.0f}건")
    if active is not None:
        basis.append(f"존속 가능 특허 {active:.0f}건")
    if original_label:
        basis.append(f"기존 Tech Agent 내부 판단 참고={original_label}")
    return {"signal": round(_clamp(signal), 4), "basis": basis, "components": components}


def _valuation_signal(packet: dict[str, Any]) -> dict[str, Any]:
    text = _json_text(packet)
    upside = _pct_to_ratio_or_percent(_metric(packet, ["upside_downside_pct", "upside", "괴리율"], text))
    validation_status = str(_nested_get(packet, ["validation_status", "status"]) or "").upper()
    wacc = _pct_to_ratio_or_percent(_metric(packet, ["wacc", "WACC"], text))
    scorecard_obj = _nested_get(packet, ["scorecard", "valuation_scorecard"])
    if isinstance(scorecard_obj, dict):
        valuation_score = _to_float(scorecard_obj.get("score") or scorecard_obj.get("valuation_scorecard_score"))
    else:
        valuation_score = _metric(packet, ["valuation_scorecard_score", "valuation_score", "scorecard_score"], text)
    target_psr = _metric(packet, ["target_psr", "psr"], text)
    peer_median_psr = _metric(packet, ["peer_median_psr", "median_psr"], text)
    psr_gap = _pct_to_ratio_or_percent(_metric(packet, ["psr_gap", "P/S 중앙값 대비"], text))
    reference_score = _metric(packet, ["valuation_proxy_score", "reference_universe_score", "reference_score"], text)
    if reference_score is not None and abs(reference_score) <= 1.5:
        reference_score = reference_score * 100.0
    credit_label = str(_nested_get(packet, ["credit_proxy_label", "credit_proxy_label_kr"]) or "")
    original_signal, original_label = _original_view_signal(packet)

    components: dict[str, float] = {}
    components["dcf_upside"] = _ratio_score(upside, good=25.0, bad=-25.0)
    components["scorecard"] = _score100_to_signal(valuation_score, neutral=60.0, scale=35.0)
    # P/S is better when target is lower than comparable peer median. psr_gap is already target/median - 1.
    if psr_gap is not None:
        components["peer_psr"] = _ratio_score(psr_gap, good=-35.0, bad=25.0, higher_is_better=False)
    elif target_psr is not None and peer_median_psr:
        gap = (target_psr / max(peer_median_psr, 1e-9) - 1.0) * 100.0
        components["peer_psr"] = _ratio_score(gap, good=-35.0, bad=25.0, higher_is_better=False)
        psr_gap = gap
    else:
        components["peer_psr"] = 0.0
    components["reference_universe"] = _score100_to_signal(reference_score, neutral=55.0, scale=35.0)
    components["original_agent_view_reference"] = original_signal

    if validation_status and validation_status not in {"PASS", "OK", "PASS_WITH_WARNINGS"}:
        components["validation_penalty"] = -0.60
    else:
        components["validation_penalty"] = 0.0
    if credit_label and "RISK" in credit_label.upper() and "LOW" not in credit_label.upper():
        components["credit_risk_overlay"] = -0.15
    else:
        components["credit_risk_overlay"] = 0.0

    weights = {
        "dcf_upside": 0.30,
        "scorecard": 0.22,
        "peer_psr": 0.18,
        "reference_universe": 0.12,
        "original_agent_view_reference": 0.08,
        "validation_penalty": 0.07,
        "credit_risk_overlay": 0.03,
    }
    signal = sum(components[k] * weights[k] for k in weights)

    basis = []
    if upside is not None:
        basis.append(f"DCF 괴리율 {upside:.2f}%")
    if valuation_score is not None:
        basis.append(f"Valuation scorecard {valuation_score:.2f}/100")
    if target_psr is not None:
        basis.append(f"P/S {target_psr:.2f}배")
    if peer_median_psr is not None:
        basis.append(f"peer median P/S {peer_median_psr:.2f}배")
    if psr_gap is not None:
        basis.append(f"peer P/S gap {psr_gap:.2f}%")
    if reference_score is not None:
        basis.append(f"reference universe score {reference_score:.2f}/100")
    if wacc is not None:
        basis.append(f"WACC {wacc:.2f}%")
    if validation_status:
        basis.append(f"validation_status={validation_status}")
    if original_label:
        basis.append(f"기존 Valuation Agent 내부 판단 참고={original_label}")
    return {"signal": round(_clamp(signal), 4), "basis": basis, "components": components}


def _issue_signal(packet: dict[str, Any]) -> dict[str, Any]:
    text = _json_text(packet).lower()
    positive = sum(text.count(term.lower()) for term in POSITIVE_TERMS)
    negative = sum(text.count(term.lower()) for term in NEGATIVE_TERMS)
    total = max(1, positive + negative)
    signal = _clamp((positive - negative) / total)
    if "확인 제한" in text or "뉴스 0" in text:
        signal = min(signal, 0.0)
    return {
        "signal": round(signal, 4),
        "basis": [f"긍정 키워드 {positive}회", f"부정/리스크 키워드 {negative}회"],
        "components": {"positive_terms": positive, "negative_terms": negative},
    }


def _macro_signal(packet: dict[str, Any]) -> dict[str, Any]:
    text = _json_text(packet).lower()
    raw_signal = str(_nested_get(packet, ["signal", "decision", "recommendation"]) or "").upper()
    score = _metric(packet, ["macro_environment_score", "macro_score", "score"], text)
    if raw_signal in {"BUY", "매수"}:
        signal = 0.45
    elif raw_signal in {"SELL", "매도"}:
        signal = -0.45
    elif raw_signal in {"HOLD", "보유"}:
        signal = 0.0
    elif score is not None and 0 <= score <= 100:
        signal = (score - 55.0) / 40.0
    else:
        positive = sum(text.count(term.lower()) for term in ["완화", "금리 인하", "수요 증가", "공급 안정", "성장"])
        negative = sum(text.count(term.lower()) for term in ["긴축", "금리 상승", "환율", "침체", "공급 차질", "가격 급등", "불확실"])
        signal = (positive - negative) / max(1, positive + negative)
    basis = []
    if score is not None:
        basis.append(f"macro_score {score:.2f}/100")
    if raw_signal:
        basis.append(f"macro_signal={raw_signal}")
    return {"signal": round(_clamp(signal), 4), "basis": basis, "components": {"macro_signal": signal}}


def compute_agent_decision(agent: str, packet: dict[str, Any]) -> dict[str, Any]:
    agent = str(agent or packet.get("agent") or packet.get("agent_name") or "unknown").lower().replace("_agent", "")
    if agent == "finance":
        result = _finance_signal(packet)
    elif agent == "market":
        result = _market_signal(packet)
    elif agent == "tech":
        result = _tech_signal(packet)
    elif agent == "valuation":
        result = _valuation_signal(packet)
    elif agent == "issue":
        result = _issue_signal(packet)
    elif agent == "macro":
        result = _macro_signal(packet)
    else:
        result = {"signal": 0.0, "basis": ["unknown agent"], "components": {}}
    signal = _clamp(float(result.get("signal") or 0.0))
    label = _signal_to_label(signal)
    return {
        "agent": agent,
        "agent_ko": AGENT_KO.get(agent, agent),
        "signal": round(signal, 4),
        "recommendation": label,
        "basis": result.get("basis") or [],
        "components": result.get("components") or {},
    }


def compute_portfolio_decision(agent_packets: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Create the Chair-facing quantitative decision without changing specialist agents.

    Weighting philosophy:
    - Finance is the largest single pillar because cash generation, leverage, liquidity,
      and funding quality determine whether a deep-tech story can survive to scale-up.
    - Valuation and Tech are equal co-core pillars. Valuation gives price discipline,
      while Tech captures IP/commercialization potential. Valuation is not treated as a
      fixed sole anchor because deep-tech value can be under-recognized before scale-up.
    - Market, Issue, and Macro are confirmation/discount pillars. They can reinforce or
      weaken the decision but should not dominate company fundamentals and Tech-to-Value.
    """
    available = {a: p for a, p in agent_packets.items() if isinstance(p, dict)}
    weights = {a: AGENT_WEIGHTS.get(a, 0.0) for a in available}
    total_weight = sum(weights.values()) or 1.0
    weights = {a: w / total_weight for a, w in weights.items() if w > 0}

    agent_decisions: dict[str, Any] = {}
    weighted_signal = 0.0
    for agent, weight in weights.items():
        dec = compute_agent_decision(agent, available[agent])
        dec["weight"] = round(weight, 4)
        dec["weighted_contribution"] = round(dec["signal"] * weight, 4)
        agent_decisions[agent] = dec
        weighted_signal += dec["signal"] * weight

    base = _signal_to_label(weighted_signal)
    final = base
    adjustment_reasons: list[str] = []

    finance_signal = float(agent_decisions.get("finance", {}).get("signal", 0.0) or 0.0)
    valuation_signal = float(agent_decisions.get("valuation", {}).get("signal", 0.0) or 0.0)
    tech_signal = float(agent_decisions.get("tech", {}).get("signal", 0.0) or 0.0)
    market_signal = float(agent_decisions.get("market", {}).get("signal", 0.0) or 0.0)
    macro_signal = float(agent_decisions.get("macro", {}).get("signal", 0.0) or 0.0)

    core_signals = {
        "finance": finance_signal,
        "valuation": valuation_signal,
        "tech": tech_signal,
    }
    core_positive_count = sum(1 for v in core_signals.values() if v > 0.05)
    core_negative_count = sum(1 for v in core_signals.values() if v < -0.20)

    # 매수는 단순 합산 점수뿐 아니라 핵심 3축 중 2축 이상의 확인이 필요하다.
    if base == "매수" and core_positive_count < 2:
        final = "보유"
        adjustment_reasons.append("핵심 3축(재무·가치평가·기술) 중 2개 이상이 뚜렷하게 양수일 때만 매수로 확정")
    if base == "매수" and finance_signal < -0.15:
        final = "보유"
        adjustment_reasons.append("현금흐름·수익성·부채 등 재무 지속성 신호가 약해 매수 결론을 보수화")
    if base == "매수" and valuation_signal < -0.25:
        final = "보유"
        adjustment_reasons.append("가격 안전마진이 약하거나 고평가 신호가 있어 매수 결론을 보수화")
    if base == "매수" and market_signal < -0.30:
        final = "보유"
        adjustment_reasons.append("시장 모멘텀·변동성 신호가 약해 매수 결론을 보수화")
    if base == "매수" and macro_signal < -0.40:
        final = "보유"
        adjustment_reasons.append("금리·환율·신용환경 부담이 커 매수 결론을 보수화")

    # 매도는 합산 점수 외에도 재무와 가격이 동시에 훼손될 때 보수적으로 인정한다.
    if final != "매도" and finance_signal <= -0.35 and valuation_signal <= -0.25:
        final = "매도"
        adjustment_reasons.append("재무 지속성과 가격 매력이 동시에 약해 매도 위험을 우선 반영")
    elif final != "매도" and core_negative_count >= 2 and weighted_signal <= -0.15:
        final = "매도"
        adjustment_reasons.append("핵심 3축 중 2개 이상이 음수이고 종합 신호도 약해 매도 위험을 반영")

    return {
        "method": "auditor_stage3_balanced_deeptech_investor_weighted_signal_v3",
        "weight_policy": "finance 0.25, valuation 0.20, tech 0.20, market 0.15, issue 0.10, macro 0.10",
        "weight_rationale": {
            "finance": "현금창출력·부채·유동성·자금조달 질은 딥테크 기업의 생존성과 scale-up 가능성을 결정하는 핵심축",
            "valuation": "DCF·동종기업 비교·안전마진은 가격 규율을 제공하되, 단독 anchor로 고정하지 않음",
            "tech": "특허/IP·기술차별성·사업화 연결은 딥테크의 성장 옵션을 설명하는 핵심축",
            "market": "주가 모멘텀·유동성·변동성은 투자자 체감 리스크와 가격 확인 신호",
            "issue": "뉴스·공시·섹터 촉매는 단기 기대와 리스크를 조정하는 보조축",
            "macro": "금리·환율·신용환경은 성장주 할인율과 위험선호를 조정하는 보조축",
        },
        "weights": weights,
        "agent_decisions": agent_decisions,
        "weighted_signal": round(_clamp(weighted_signal), 4),
        "base_recommendation": base,
        "final_recommendation": final,
        "adjustment_reasons": adjustment_reasons,
        "thresholds": {
            "buy": ">= +0.25 and at least two positive core pillars among finance/valuation/tech",
            "hold": "between sell and buy, or positive score with insufficient core confirmation",
            "sell": "<= -0.25, or finance+valuation/core-pillar deterioration rule",
        },
        "core_pillar_summary": {
            "finance_signal": round(finance_signal, 4),
            "valuation_signal": round(valuation_signal, 4),
            "tech_signal": round(tech_signal, 4),
            "core_positive_count": core_positive_count,
            "core_negative_count": core_negative_count,
        },
    }
