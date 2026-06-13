from __future__ import annotations

"""Tech Agent decision-label policy for JB Future Deal Screening AI.

The Tech Agent is a specialist evidence provider.  It must not emit stock
recommendation labels such as 매수/보유/매도.  Chair/Auditor-facing outputs use
JB deal-screening labels, while additional specialist fields expose the
positive/neutral/caution/critical/insufficient domain label space.
"""

from copy import deepcopy
from typing import Any

JB_APPROVE = "승인"
JB_REVIEW_REQUEST = "유보·보완요청"
JB_REJECT = "부결"

VALID_TECH_OPINIONS = {JB_APPROVE, JB_REVIEW_REQUEST, JB_REJECT}
DOMAIN_LABELS = {"positive", "neutral", "caution", "critical", "insufficient"}

# Keep this mapping explicit so old files can be migrated without changing the
# underlying KIPRIS/source collection artifacts.
LEGACY_STOCK_TO_JB = {
    "매수": JB_APPROVE,
    "강한매수": JB_APPROVE,
    "강한 매수": JB_APPROVE,
    "적극매수": JB_APPROVE,
    "적극 매수": JB_APPROVE,
    "buy": JB_APPROVE,
    "strong_buy": JB_APPROVE,
    "strong buy": JB_APPROVE,
    "long": JB_APPROVE,
    "보유": JB_REVIEW_REQUEST,
    "중립": JB_REVIEW_REQUEST,
    "관망": JB_REVIEW_REQUEST,
    "hold": JB_REVIEW_REQUEST,
    "neutral": JB_REVIEW_REQUEST,
    "wait": JB_REVIEW_REQUEST,
    "매도": JB_REJECT,
    "강한매도": JB_REJECT,
    "강한 매도": JB_REJECT,
    "sell": JB_REJECT,
    "strong_sell": JB_REJECT,
    "strong sell": JB_REJECT,
    "short": JB_REJECT,
}

DOMAIN_TO_JB = {
    "positive": JB_APPROVE,
    "neutral": JB_REVIEW_REQUEST,
    "caution": JB_REVIEW_REQUEST,
    "insufficient": JB_REVIEW_REQUEST,
    "critical": JB_REJECT,
}

JB_TO_DOMAIN = {
    JB_APPROVE: "positive",
    JB_REVIEW_REQUEST: "caution",
    JB_REJECT: "critical",
}

JB_TO_SIGNAL = {
    JB_APPROVE: 0.65,
    JB_REVIEW_REQUEST: 0.0,
    JB_REJECT: -0.65,
}

DECISION_KEYS = {
    "opinion",
    "recommendation",
    "final_recommendation",
    "investment_view",
    "final_opinion",
    "tech_review_opinion",
    "jb_review_opinion",
    "auditor_recommendation",
    "chair_recommendation",
}

STOCK_RECOMMENDATION_POLICY = (
    "Tech Agent는 주식 추천 모듈이 아니므로 매수/보유/매도 라벨을 출력하지 않는다. "
    "Chair/Auditor 전달용 opinion은 승인/유보·보완요청/부결 중 하나로만 정규화한다. "
    "이 값은 Tech 전문 신호이며 최종 여신·투자·편입 확정 판단은 Auditor와 Chair가 수행한다."
)

DECISION_BOUNDARY_NOTE = (
    "Tech Agent는 기술/IP·사업화 근거를 정리하는 specialist agent이다. "
    "최종 승인, 투자 확정, 여신 실행, 포트폴리오 편입 확정은 수행하지 않는다."
)


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _squash(value: Any) -> str:
    return _clean(value).replace(" ", "").replace("-", "_").lower()


def normalize_tech_opinion(value: Any, default: str = JB_REVIEW_REQUEST) -> str:
    """Normalize any legacy/specialist decision text to a JB Tech opinion.

    Compatibility note: the current Chair/Auditor adapters in this repository
    primarily consume three labels: 승인, 유보·보완요청, 부결.  Therefore
    조건부 승인 is intentionally folded into 유보·보완요청 unless a later
    Chair schema explicitly accepts a fourth label.
    """
    text = _clean(value)
    if not text:
        return default

    if text in VALID_TECH_OPINIONS:
        return text

    squashed = _squash(text)
    if squashed in LEGACY_STOCK_TO_JB:
        return LEGACY_STOCK_TO_JB[squashed]

    lowered = text.lower()
    if lowered in LEGACY_STOCK_TO_JB:
        return LEGACY_STOCK_TO_JB[lowered]

    if lowered in DOMAIN_TO_JB:
        return DOMAIN_TO_JB[lowered]

    # Textual containment fallback.  This is deliberately conservative and only
    # checks decision-like strings passed into decision fields.
    if any(token in text for token in ("매도", "부결", "reject", "REJECT", "sell", "SELL")):
        return JB_REJECT
    if any(token in text for token in ("매수", "승인", "approve", "APPROVE", "buy", "BUY")):
        # 조건부 승인은 final approval이 아니므로 review-request side로 둔다.
        if "조건부" in text or "conditional" in lowered:
            return JB_REVIEW_REQUEST
        return JB_APPROVE
    if any(token in text for token in ("보유", "유보", "보완", "중립", "관망", "hold", "HOLD", "neutral", "NEUTRAL")):
        return JB_REVIEW_REQUEST

    return default


def tech_domain_label_from_opinion(opinion: Any) -> str:
    return JB_TO_DOMAIN.get(normalize_tech_opinion(opinion), "caution")


def tech_domain_signal_from_opinion(opinion: Any) -> float:
    return float(JB_TO_SIGNAL.get(normalize_tech_opinion(opinion), 0.0))


def tech_review_opinion_from_score(total_score: Any, *, bridge_score: Any | None = None) -> str:
    """Deterministic Tech specialist opinion from existing score outputs."""
    try:
        score = float(total_score)
    except Exception:
        score = 0.0
    try:
        bridge = float(bridge_score) if bridge_score is not None else None
    except Exception:
        bridge = None

    # Preserve the previous threshold behavior, with an optional bridge-score
    # guard so a low Tech-to-Value conversion score cannot become a strong signal.
    if score >= 29 and (bridge is None or bridge >= 55):
        return JB_APPROVE
    if score < 18 or (bridge is not None and bridge < 35):
        return JB_REJECT
    return JB_REVIEW_REQUEST


def annotate_tech_decision_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Attach non-stock decision metadata to a Tech payload in place."""
    opinion = normalize_tech_opinion(payload.get("opinion") or payload.get("tech_review_opinion"))
    payload["opinion"] = opinion
    payload["tech_review_opinion"] = opinion
    payload["domain_label"] = tech_domain_label_from_opinion(opinion)
    payload["domain_signal"] = tech_domain_signal_from_opinion(opinion)
    payload["stock_recommendation_policy"] = STOCK_RECOMMENDATION_POLICY
    payload["decision_boundary_note"] = DECISION_BOUNDARY_NOTE
    return payload


def sanitize_tech_payload(payload: Any) -> Any:
    """Return a copy with legacy stock labels removed from Tech decision fields."""
    data = deepcopy(payload)
    migrations: list[dict[str, Any]] = []

    def walk(obj: Any, path: str = "$") -> Any:
        if isinstance(obj, dict):
            for key, value in list(obj.items()):
                child_path = f"{path}.{key}"
                if key in DECISION_KEYS and isinstance(value, str):
                    normalized = normalize_tech_opinion(value)
                    if normalized != value:
                        obj[key] = normalized
                        migrations.append({"path": child_path, "from": value, "to": normalized})
                else:
                    obj[key] = walk(value, child_path)
            return obj
        if isinstance(obj, list):
            return [walk(value, f"{path}[{idx}]") for idx, value in enumerate(obj)]
        return obj

    data = walk(data)
    if isinstance(data, dict):
        is_tech_like = (
            _clean(data.get("agent")).lower() == "tech"
            or "tech_chair_summary" in data
            or "tech_to_value" in data
            or "tech_to_value_inputs" in data
            or "selected_ml" in data
            or "ip_quant_signals" in data
        )
        if is_tech_like:
            annotate_tech_decision_payload(data)
        nested = data.get("tech_chair_summary")
        if isinstance(nested, dict):
            annotate_tech_decision_payload(nested)
        if migrations:
            existing = data.get("legacy_decision_label_migrations")
            if not isinstance(existing, list):
                existing = []
            data["legacy_decision_label_migrations"] = existing + migrations
            data["legacy_stock_labels_removed"] = True
    return data
