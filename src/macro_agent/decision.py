from __future__ import annotations

from typing import Dict, Any
from datetime import datetime


def make_decision(score_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    scorer.py에서 계산한 score_result를 받아서
    BUY / SELL / HOLD 최종 판단을 만든다.
    """

    score = score_result.get("score", 0)
    reasons = score_result.get("reasons", [])
    details = dict(score_result.get("details", {}))
    
    llm_analysis = score_result.get("llm_analysis")

    if llm_analysis:
        details["llm_analysis"] = llm_analysis
    signal = decide_signal(score)
    risk_level = decide_risk_level(score)
    confidence = calculate_confidence(score)

    return {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "signal": signal,
        "score": score,
        "risk_level": risk_level,
        "confidence": confidence,
        "summary": build_summary(signal, score, risk_level),
        "reasons": reasons,
        "details": details,
    }


def decide_signal(score: int | float) -> str:
    """
    점수 기준으로 매수/매도/관망 판단
    """

    if score >= 3:
        return "BUY"
    elif score <= -3:
        return "SELL"
    else:
        return "HOLD"


def decide_risk_level(score: int | float) -> str:
    """
    점수 기준으로 시장 위험도 판단
    """

    if score <= -5:
        return "HIGH"
    elif score <= -3:
        return "MEDIUM_HIGH"
    elif score < 3:
        return "NEUTRAL"
    elif score < 5:
        return "MEDIUM_LOW"
    else:
        return "LOW"


def calculate_confidence(score: int | float) -> float:
    """
    점수 절댓값이 클수록 판단 신뢰도 증가
    최대 1.0
    """

    confidence = min(abs(score) / 6, 1.0)
    return round(confidence, 2)


def build_summary(signal: str, score: int | float, risk_level: str) -> str:
    """
    리포트에 들어갈 한 줄 요약
    """

    if signal == "BUY":
        return f"매크로 환경 점수는 {score}점으로, 위험자산에 우호적인 환경입니다. 위험도는 {risk_level}입니다."

    if signal == "SELL":
        return f"매크로 환경 점수는 {score}점으로, 위험자산에 비우호적인 환경입니다. 위험도는 {risk_level}입니다."

    return f"매크로 환경 점수는 {score}점으로, 뚜렷한 매수/매도 우위가 없어 관망 판단입니다. 위험도는 {risk_level}입니다."