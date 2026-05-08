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

    total = (
        _to_number(raw.get("total_score"))
        or _to_number(result.get("total_score"))
    )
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
    raw = result.get("raw_payload") if isinstance(result.get("raw_payload"), dict) else {}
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


def _normalize_for_chair(result: dict, *, agent_name: str) -> dict:
    """
    Chair가 최종 추천을 산정할 수 있도록 모든 하위 에이전트 의견을
    '매수/보유/매도' 중 하나로 맞춘다.

    - finance는 네가 이미 prompts.py에서 매수/보유/매도 출력을 강제했으므로 우선 존중
    - market / tech / issue / macro는 기존 코드에서 보유 또는 해당없음이 하드코딩된 경우가 있어
      Chair 진입 직전에 데이터 기반 의견으로 다시 정규화
    """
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
    else:
        opinion, confidence = current_opinion or "보유", 0.40

    normalized["opinion"] = opinion
    normalized["confidence"] = confidence
    normalized["opinion_source"] = "chair_adapter_inferred"
    return normalized


def _with_evidence_contract(result: dict, *, agent_name: str, company: str) -> dict:
    contracted = enforce_evidence_contract(result, agent_name=agent_name, company=company)
    return _normalize_for_chair(contracted, agent_name=agent_name)


def run_finance_for_chair(company_dir: str, company: str) -> dict:
    from finance_agent.runner import run_finance_agent

    result = run_finance_agent(company_dir, company)

    # run_finance_agent()는 chair_view를 반환하되,
    # _audit_packet 키에 auditor 검증용 full packet을 내장한다.
    audit_packet = result.pop("_audit_packet", None)

    if audit_packet is not None:
        # auditor 검증 경로: full packet으로 evidence_contract + normalize 수행
        contracted = _with_evidence_contract(
            audit_packet,
            agent_name="finance",
            company=company,
        )
        # contracted에서 auditor 검증용 필드(claims, evidences 등)를 유지하되,
        # Chair/terminal 출력용 최상위 필드는 chair_view 값으로 덮어씌운다.
        for key in ("summary", "key_thesis", "key_risks", "warning_note",
                     "opinion", "confidence", "industry_type"):
            if key in result:
                contracted[key] = result[key]
        # evidence 필드: chair_view의 경량 evidence로 교체
        contracted["evidence"] = result.get("evidence", [])
        # 내부 auditor 전용 heavy 필드는 보존하되 Chair prompt에서는 사용되지 않는다.
        return contracted

    # _audit_packet이 없는 경우 (단독 실행 등) 기존 방식 fallback
    return _with_evidence_contract(
        result,
        agent_name="finance",
        company=company,
    )


def run_market_for_chair(company: str) -> dict:
    from market_agent.runner import run_market_report

    return _with_evidence_contract(
        run_market_report(company),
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


def run_issue_for_chair(company: str) -> dict:
    from issue_agent.runner import run_company

    return _with_evidence_contract(
        run_company(company),
        agent_name="issue",
        company=company,
    )


def run_macro_for_chair(company: str) -> dict:
    from macro_agent.cli import run_all_macro_tasks

    return _with_evidence_contract(
        run_all_macro_tasks(company),
        agent_name="macro",
        company=company,
    )