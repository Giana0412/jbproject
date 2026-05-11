from __future__ import annotations

import json
from typing import Any

from common.evidence_contract import enforce_evidence_contract


VALID_OPINIONS = {"매수", "보유", "매도"}

POSITIVE_TERMS = [
    "성장", "개선", "흑자", "수혜", "확대", "회복", "견조", "호조",
    "수주", "계약", "증설", "반등", "ai", "hbm", "고급 패키징", "첨단 패키징",
]

NEGATIVE_TERMS = [
    "적자", "손실", "악화", "둔화", "하락", "부진", "리스크", "소송",
    "규제", "제재", "차질", "지연", "감소", "고금리", "부채", "상장폐지",
]


def _to_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).replace(",", "").replace("%", "").strip())
    except Exception:
        return None


def _normalize_opinion(value: Any) -> str | None:
    text = str(value or "").strip()
    return text if text in VALID_OPINIONS else None


def _normalize_confidence(value: Any, default: float) -> float:
    num = _to_number(value)
    if num is None:
        return default
    if num > 1:
        num = num / 100
    return max(0.0, min(float(num), 1.0))


def _text_blob(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False)
    except Exception:
        return str(value or "")


def _count_terms(text: str, terms: list[str]) -> int:
    lowered = str(text or "").lower()
    return sum(lowered.count(term.lower()) for term in terms)


def _risk_score(result: dict) -> int:
    risks = result.get("risks", [])
    if not isinstance(risks, list):
        return 0
    score = 0
    for risk in risks:
        text = _text_blob(risk)
        if "상" in text or "high" in text.lower():
            score += 2
        elif "중" in text or "medium" in text.lower():
            score += 1
        elif text:
            score += 1
    return score


def _infer_market(result: dict) -> tuple[str, float]:
    raw = result.get("raw_payload") if isinstance(result.get("raw_payload"), dict) else {}
    analysis = raw.get("analysis") if isinstance(raw.get("analysis"), dict) else raw
    parsed = _normalize_opinion(analysis.get("opinion"))
    if parsed:
        return parsed, _normalize_confidence(analysis.get("confidence"), 0.55)
    score = _to_number(result.get("total_score")) or _to_number(analysis.get("total_score"))
    risks = _risk_score(result)
    if score is None:
        return "보유", 0.40
    if score >= 75 and risks <= 2:
        return "매수", 0.62
    if score <= 45 or (score < 60 and risks >= 3):
        return "매도", 0.60
    return "보유", 0.50


def _infer_tech(result: dict) -> tuple[str, float]:
    raw = result.get("raw_payload") if isinstance(result.get("raw_payload"), dict) else {}
    total = _to_number(raw.get("total_score")) or _to_number(result.get("total_score"))
    max_score = _to_number(raw.get("max_score")) or 35.0
    if total is None or not max_score:
        return "보유", 0.40
    ratio = total / max_score
    weaknesses = raw.get("weaknesses", [])
    weakness_count = len(weaknesses) if isinstance(weaknesses, list) else 0
    risks = max(_risk_score(result), weakness_count)
    if ratio >= 0.78 and risks <= 2:
        return "매수", 0.58
    if ratio < 0.45 or risks >= 5:
        return "매도", 0.55
    return "보유", 0.48


def _infer_issue(result: dict) -> tuple[str, float]:
    raw = result.get("raw_payload") if isinstance(result.get("raw_payload"), dict) else {}
    analysis_text = str(raw.get("analysis_text") or "")
    for marker in ("opinion:", "투자의견:", "의견:"):
        if marker in analysis_text:
            tail = analysis_text.split(marker, 1)[1].strip()[:10]
            parsed = _normalize_opinion(tail.split()[0].replace("|", "").strip())
            if parsed:
                return parsed, 0.55
    blob = _text_blob(result)
    positive = _count_terms(blob, POSITIVE_TERMS)
    negative = _count_terms(blob, NEGATIVE_TERMS)
    if negative >= positive + 2 and negative >= 2:
        return "매도", 0.58
    if positive >= negative + 2 and positive >= 3:
        return "매수", 0.55
    return "보유", 0.45


def _infer_macro(result: dict) -> tuple[str, float]:
    current = _normalize_opinion(result.get("opinion"))
    if current:
        return current, _normalize_confidence(result.get("confidence"), 0.50)
    raw = result.get("raw_payload") if isinstance(result.get("raw_payload"), dict) else {}
    signal = str(raw.get("signal") or result.get("signal") or "").upper()
    if signal == "BUY":
        return "매수", _normalize_confidence(raw.get("confidence") or result.get("confidence"), 0.50)
    if signal == "SELL":
        return "매도", _normalize_confidence(raw.get("confidence") or result.get("confidence"), 0.50)
    if signal == "HOLD":
        return "보유", _normalize_confidence(raw.get("confidence") or result.get("confidence"), 0.50)
    errors = raw.get("errors", [])
    outputs = raw.get("outputs", {})
    if isinstance(errors, list) and len(errors) >= 2:
        return "보유", 0.25
    blob = _text_blob(outputs or result)
    positive = _count_terms(blob, POSITIVE_TERMS + ["완화", "금리 인하", "물가 안정", "공급 안정"])
    negative = _count_terms(blob, NEGATIVE_TERMS + ["침체", "긴축", "환율 상승", "공급 차질", "가격 급등"])
    if negative >= positive + 3 and negative >= 3:
        return "매도", 0.50
    if positive >= negative + 3 and positive >= 3:
        return "매수", 0.50
    return "보유", 0.40




def _safe_float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _fmt_num(value: Any, digits: int = 2) -> str:
    num = _safe_float(value)
    if num is None:
        return "확인 제한"
    return f"{num:,.{digits}f}"


def _fmt_pct(value: Any) -> str:
    num = _safe_float(value)
    if num is None:
        return "확인 제한"
    return f"{num * 100:.2f}%"


def _fmt_money(value: Any) -> str:
    num = _safe_float(value)
    if num is None:
        return "확인 제한"
    return f"{num:,.0f}원"


def _infer_valuation(result: dict) -> tuple[str, float]:
    """Valuation Agent 결과를 Chair용 매수/보유/매도 의견으로 보수 변환합니다."""
    metrics = result.get("metrics") if isinstance(result.get("metrics"), dict) else result
    dcf = metrics.get("dcf") or {}
    validation_status = str(metrics.get("validation_status") or result.get("status") or "").upper()
    upside = _safe_float(dcf.get("upside_downside_pct"))

    if validation_status not in {"PASS", "OK"}:
        return "보유", 0.45
    if upside is None:
        return "보유", 0.45
    if upside >= 0.20:
        return "매수", 0.55
    if upside <= -0.20:
        return "매도", 0.55
    return "보유", 0.50

def _normalize_for_chair(result: dict, *, agent_name: str) -> dict:
    normalized = dict(result or {})
    current_opinion = _normalize_opinion(normalized.get("opinion"))
    if agent_name == "finance" and current_opinion:
        normalized["opinion"] = current_opinion
        normalized["confidence"] = _normalize_confidence(normalized.get("confidence"), 0.50)
        normalized.setdefault("opinion_source", "agent")
        return normalized
    if agent_name == "market":
        opinion, confidence = _infer_market(normalized)
    elif agent_name == "tech":
        opinion, confidence = _infer_tech(normalized)
    elif agent_name == "issue":
        opinion, confidence = _infer_issue(normalized)
    elif agent_name == "macro":
        opinion, confidence = _infer_macro(normalized)
    elif agent_name == "valuation":
        opinion, confidence = _infer_valuation(normalized)
    else:
        opinion, confidence = current_opinion or "보유", 0.40
    normalized["opinion"] = opinion
    normalized["confidence"] = confidence
    normalized["opinion_source"] = "chair_adapter_inferred"
    return normalized


def _with_evidence_contract(result: dict, *, agent_name: str, company: str) -> dict:
    contracted = enforce_evidence_contract(result, agent_name=agent_name, company=company)
    return _normalize_for_chair(contracted, agent_name=agent_name)


def _flatten_finance_result(result: Any) -> tuple[dict, dict | None]:
    """Normalize finance_agent.runner.run_finance_agent output without editing finance_agent.

    Supported shapes:
    1) chair_view with _audit_packet
    2) {chair_json: {...}, audit_packet/full_packet: {...}}
    3) {result: {...}}
    4) full auditor packet directly
    """
    if not isinstance(result, dict):
        return {"summary": str(result), "opinion": "보유"}, None

    work = dict(result)
    audit_packet = work.pop("_audit_packet", None)
    for key in ("audit_packet", "full_packet", "auditor_packet", "packet"):
        if audit_packet is None and isinstance(work.get(key), dict):
            audit_packet = work.get(key)

    chair_json = None
    for key in ("chair_json", "chair_view", "chair", "summary_json"):
        if isinstance(work.get(key), dict):
            chair_json = dict(work.get(key) or {})
            break

    if chair_json is None:
        nested = work.get("result")
        if isinstance(nested, dict):
            if isinstance(nested.get("chair_json"), dict):
                chair_json = dict(nested.get("chair_json") or {})
                if audit_packet is None:
                    audit_packet = nested.get("_audit_packet") or nested.get("audit_packet") or nested.get("full_packet")
            else:
                chair_json = dict(nested)
        else:
            chair_json = work

    # Copy useful top-level fields that single-agent finance often emits.
    for key in ("summary", "key_thesis", "key_risks", "warning_note", "opinion", "confidence", "industry_type", "evidence", "claims", "evidences", "source_contexts"):
        if key in work and key not in chair_json:
            chair_json[key] = work[key]

    return chair_json, audit_packet if isinstance(audit_packet, dict) else None


def run_finance_for_chair(company_dir: str, company: str) -> dict:
    from finance_agent.runner import run_finance_agent

    raw_result = run_finance_agent(company_dir, company)
    chair_view, audit_packet = _flatten_finance_result(raw_result)

    if audit_packet is not None:
        contracted = _with_evidence_contract(audit_packet, agent_name="finance", company=company)
        for key in (
            "summary", "key_thesis", "key_risks", "warning_note", "opinion",
            "confidence", "industry_type", "evidence", "claims", "evidences", "source_contexts",
        ):
            if key in chair_view and chair_view[key] not in (None, "", []):
                contracted[key] = chair_view[key]
        contracted.setdefault("finance_adapter_status", "CHAIR_VIEW_MERGED_WITH_AUDIT_PACKET")
        return contracted

    normalized = _with_evidence_contract(chair_view, agent_name="finance", company=company)
    normalized.setdefault("finance_adapter_status", "CHAIR_VIEW_DIRECT")
    return normalized


def run_market_for_chair(company_dir: str, company: str) -> dict:
    from market_agent.runner import run_market_report

    return _with_evidence_contract(
        run_market_report(company, company_dir=company_dir),
        agent_name="market",
        company=company,
    )


def run_tech_for_chair(company_dir: str, company: str) -> dict:
    from tech_agent.runner import run_tech_agent

    return _with_evidence_contract(
        run_tech_agent(company_dir, company),
        agent_name="tech",
        company=company,
    )


def run_issue_for_chair(company_dir: str, company: str) -> dict:
    from issue_agent.runner import run_company

    try:
        result = run_company(company, company_dir=company_dir)
    except TypeError:
        result = run_company(company)

    return _with_evidence_contract(
        result,
        agent_name="issue",
        company=company,
    )


def run_macro_for_chair(company_dir: str, company: str) -> dict:
    from macro_agent.runner import run

    return _with_evidence_contract(
        run(date="latest", company_dir=company_dir, company=company),
        agent_name="macro",
        company=company,
    )



def _build_valuation_contract(raw_result: dict, *, company_dir: str, company: str) -> dict:
    """Build a claim/evidence packet for Valuation Agent without reading finance_agent outputs."""
    result = raw_result if isinstance(raw_result, dict) else {}
    metrics = result.get("metrics") if isinstance(result.get("metrics"), dict) else {}
    dcf = metrics.get("dcf") or {}
    wacc = metrics.get("wacc") or {}
    price = metrics.get("price_summary") or {}
    ml = metrics.get("ml_overlay") or {}
    validation = result.get("validation") if isinstance(result.get("validation"), dict) else {}
    validation_status = str(metrics.get("validation_status") or result.get("status") or validation.get("status") or "확인 제한")

    wacc_v = wacc.get("wacc")
    implied = dcf.get("implied_price")
    current = price.get("latest_close") or dcf.get("latest_close")
    upside = dcf.get("upside_downside_pct")
    market_cap = price.get("market_cap")
    price_rows = price.get("price_rows")
    shares = price.get("shares_outstanding") or dcf.get("shares_outstanding")
    avg_trading = price.get("avg_trading_value_20d")
    ml_label = ml.get("label_kr") or ml.get("label") or "확인 제한"

    evidences = [
        {
            "evidence_id": "VAL_DART_NORMALIZED_FS",
            "source_type": "valuation_intake_dart",
            "source_name": "Valuation Agent 전용 DART 정규화 재무제표",
            "snippet": (
                f"{company} valuation_intake는 DART 원천 계정과 정규화 재무제표를 사용합니다. "
                f"validation_status={validation_status}, WACC={_fmt_pct(wacc_v)}, "
                f"DCF 내재주가={_fmt_money(implied)}, 현재가={_fmt_money(current)}, "
                f"현재가 대비 괴리율={_fmt_pct(upside)}."
            ),
        },
        {
            "evidence_id": "VAL_PRICE_SHARE_DATA",
            "source_type": "valuation_intake_price",
            "source_name": "Valuation Agent 전용 주가·발행주식 수 intake",
            "snippet": (
                f"{company} valuation_intake 주가 데이터는 {price_rows}행이며, "
                f"발행주식수={_fmt_num(shares, 0)}주, 시가총액={_fmt_money(market_cap)}, "
                f"20일 평균 거래대금={_fmt_money(avg_trading)}입니다."
            ),
        },
        {
            "evidence_id": "VAL_WORKBOOK_DASHBOARD",
            "source_type": "valuation_workbook",
            "source_name": "Valuation Agent Excel workbook 및 dashboard payload",
            "snippet": (
                f"{company} Valuation Agent는 DCF, WACC, Peer Comps, 민감도, ML 보조판단을 "
                f"workbook/dashboard payload로 저장했습니다. ML 보조판단={ml_label}."
            ),
        },
    ]

    claims = [
        {
            "claim_id": "VAL_CLAIM_DCF_UPSIDE",
            "text": (
                f"{company}의 Valuation Agent DCF 내재주가는 {_fmt_money(implied)}이고 "
                f"현재가 {_fmt_money(current)} 대비 괴리율은 {_fmt_pct(upside)}입니다."
            ),
            "evidence_ids": ["VAL_DART_NORMALIZED_FS", "VAL_PRICE_SHARE_DATA"],
        },
        {
            "claim_id": "VAL_CLAIM_PRICE_LIQUIDITY",
            "text": (
                f"{company}의 valuation 전용 주가 데이터는 {price_rows}행이며 "
                f"시가총액은 {_fmt_money(market_cap)}, 20일 평균 거래대금은 {_fmt_money(avg_trading)}입니다."
            ),
            "evidence_ids": ["VAL_PRICE_SHARE_DATA"],
        },
        {
            "claim_id": "VAL_CLAIM_OUTPUTS",
            "text": (
                f"{company} Valuation Agent는 자체 intake 기반으로 DCF·WACC·피어비교·대시보드 payload를 생성했고 "
                f"검증 상태는 {validation_status}입니다."
            ),
            "evidence_ids": ["VAL_WORKBOOK_DASHBOARD", "VAL_DART_NORMALIZED_FS"],
        },
    ]

    summary = (
        f"{company} Valuation Agent는 finance_agent 산출물을 읽지 않고 자체 DART·주가·발행주식 수 intake를 사용해 "
        f"WACC {_fmt_pct(wacc_v)}, DCF 내재주가 {_fmt_money(implied)}, 현재가 대비 괴리율 {_fmt_pct(upside)}를 산출했습니다. "
        f"검증 상태는 {validation_status}이며 workbook과 dashboard payload가 생성되었습니다."
    )

    contracted = {
        "agent": "valuation",
        "company": company,
        "company_dir": company_dir,
        "summary": summary,
        "opinion": result.get("opinion"),
        "confidence": result.get("confidence"),
        "claims": claims,
        "evidences": evidences,
        "evidence": evidences,
        "source_contexts": evidences,
        "metrics": metrics,
        "validation": validation,
        "output_files": result.get("output_files") or {},
        "data_principle": "valuation_agent 자체 intake만 사용; finance_agent 산출물 미사용",
    }
    return contracted


def run_valuation_for_chair(company_dir: str, company: str) -> dict:
    from valuation_agent.runner import run_valuation

    raw_result = run_valuation(company_dir=company_dir, company=company, auto_intake=True)
    packet = _build_valuation_contract(raw_result, company_dir=company_dir, company=company)
    return _with_evidence_contract(packet, agent_name="valuation", company=company)

