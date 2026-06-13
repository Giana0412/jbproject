from __future__ import annotations

"""Small deterministic DMA utilities for the JB First Auditor.

This module follows the Dynamic Model Averaging idea used in the legacy Auditor:
multiple specialist agents are candidate models, posterior label mass is
aggregated from available agent labels/signals, and if no validated performance
history is available the fallback is an equal prior rather than a subjective
manual weight.
"""

from dataclasses import dataclass
from typing import Any

AGENT_ORDER: tuple[str, ...] = (
    "finance",
    "facility_leasing",
    "liquidity",
    "risk",
    "macro",
    "credit_collateral",
    "customer_contract",
    "tech",
    "valuation",
    "market",
    "jb_business",
)

LABEL_ORDER: tuple[str, ...] = ("승인", "조건부 승인", "유보·보완요청", "부결")

LABEL_ALIASES: dict[str, tuple[str, ...]] = {
    "승인": ("승인", "approve", "approved", "positive", "strong_positive", "conditional_candidate_positive"),
    "조건부 승인": ("조건부 승인", "조건부승인", "conditional", "conditional_candidate", "caution", "supplement_request_candidate"),
    "유보·보완요청": ("유보·보완요청", "유보", "보완요청", "review", "review_request", "neutral", "insufficient"),
    "부결": ("부결", "reject", "rejected", "negative", "critical", "reject_candidate"),
}

SIGNAL_BY_LABEL = {
    "승인": 1.0,
    "조건부 승인": 0.35,
    "유보·보완요청": 0.0,
    "부결": -1.0,
}


def safe_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "").replace("%", "")
    if not text or text.lower() in {"none", "null", "nan", "n/a", "na"}:
        return None
    try:
        return float(text)
    except Exception:
        return None


def clip_signal(value: Any) -> float | None:
    v = safe_float(value)
    if v is None:
        return None
    if abs(v) > 1.0 and abs(v) <= 100.0:
        v = v / 100.0
    return max(-1.0, min(1.0, v))


def normalize_label(value: Any, signal: Any = None) -> str:
    text = str(value or "").strip()
    low = text.lower()
    for label, aliases in LABEL_ALIASES.items():
        if low in aliases or text in aliases:
            return label
    if "reject" in low or "critical" in low or "부결" in text:
        return "부결"
    if "조건" in text or "caution" in low or "conditional" in low or "supplement" in low:
        return "조건부 승인"
    if "review" in low or "neutral" in low or "보완" in text or "유보" in text or "insufficient" in low:
        return "유보·보완요청"
    if "positive" in low or "approve" in low or "승인" in text:
        return "승인"
    sig = clip_signal(signal)
    if sig is None:
        return "유보·보완요청"
    if sig >= 0.45:
        return "승인"
    if sig >= -0.20:
        return "조건부 승인"
    if sig <= -0.55:
        return "부결"
    return "유보·보완요청"


@dataclass(frozen=True)
class AgentEvidence:
    agent: str
    label: str
    signal: float | None = None
    ready: bool = True


def compute_equal_prior_dma(evidences: list[AgentEvidence]) -> dict[str, Any]:
    available = [e for e in evidences if e.ready and e.agent]
    if not available:
        return {
            "method": "equal_prior_dma_no_available_agents",
            "agent_weights": {},
            "label_posterior": {label: 0.0 for label in LABEL_ORDER},
            "top_label": "유보·보완요청",
            "weighted_signal": 0.0,
        }
    w = 1.0 / len(available)
    weights = {e.agent: w for e in available}
    posterior = {label: 0.0 for label in LABEL_ORDER}
    weighted_signal = 0.0
    for e in available:
        label = normalize_label(e.label, e.signal)
        posterior[label] = posterior.get(label, 0.0) + w
        sig = e.signal if e.signal is not None else SIGNAL_BY_LABEL.get(label, 0.0)
        weighted_signal += w * float(sig)
    top_label = max(LABEL_ORDER, key=lambda x: (posterior.get(x, 0.0), -LABEL_ORDER.index(x)))
    return {
        "method": "equal_prior_dma_fallback_no_validated_history",
        "agent_weights": weights,
        "label_posterior": posterior,
        "top_label": top_label,
        "weighted_signal": round(weighted_signal, 6),
        "available_agent_count": len(available),
    }
