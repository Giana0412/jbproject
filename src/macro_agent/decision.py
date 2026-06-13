from __future__ import annotations

from typing import Dict, Any
from datetime import datetime


def make_decision(score_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    scorer.py에서 계산한 score_result를 받아서
    APPROVE / REJECT / REVIEW_REQUEST macro environment signal을 만든다.
    이 signal은 JB 최종 승인/부결이 아니라 Auditor/Chair로 넘기는 보조 신호다.

    coverage_ratio가 낮을수록 confidence에 penalty를 적용한다.
    - coverage_ratio >= 0.85: penalty 없음
    - coverage_ratio >= 0.57: -0.10
    - coverage_ratio >= 0.43: -0.20
    - coverage_ratio <  0.43: -0.30

    2026-06-08 추가:
    - semicon_cycle_summary: 반도체 업황 사이클 요약 (details에 주입)
    - market_size_summary_flag: TAM/SAM/SOM 경쟁력 약화 여부 (details에 주입)
    - build_summary에 업황 국면·점유율 신호 반영
    """
    score = score_result.get("score", 0)
    reasons = score_result.get("reasons", [])
    details = dict(score_result.get("details", {}))

    llm_analysis = score_result.get("llm_analysis")
    if llm_analysis:
        details["llm_analysis"] = llm_analysis

    if score_result.get("macro_numeric_criteria"):
        details["macro_numeric_criteria"] = score_result.get("macro_numeric_criteria")

    signal = decide_signal(score)
    risk_level = decide_risk_level(score)

    # coverage_ratio 기반 confidence penalty
    coverage = score_result.get("data_coverage") or {}
    coverage_ratio = coverage.get("coverage_ratio", 1.0)
    base_confidence = calculate_confidence(score)
    confidence, coverage_penalty = apply_coverage_penalty(base_confidence, coverage_ratio)

    # coverage 정보를 details에 포함
    details["data_coverage"] = {
        "available": coverage.get("available", []),
        "missing": coverage.get("missing", []),
        "coverage_ratio": coverage_ratio,
        "coverage_penalty": coverage_penalty,
    }

    # ── 2026-06-08: 반도체 업황 사이클 요약 ──────────────────────
    semicon_cycle_summary = _extract_semicon_cycle_summary(score_result)
    if semicon_cycle_summary:
        details["semicon_cycle_summary"] = semicon_cycle_summary

    # ── 2026-06-08: TAM/SAM/SOM 경쟁력 플래그 ────────────────────
    market_size_flag = _extract_market_size_flag(score_result)
    if market_size_flag:
        details["market_size_flag"] = market_size_flag

    return {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "signal": signal,
        "score": score,
        "risk_level": risk_level,
        "confidence": confidence,
        "coverage_ratio": coverage_ratio,
        "summary": build_summary(
            signal, score, risk_level, coverage_ratio,
            semicon_cycle_summary=semicon_cycle_summary,
            market_size_flag=market_size_flag,
        ),
        "reasons": reasons,
        "details": details,
    }


def apply_coverage_penalty(base_confidence: float, coverage_ratio: float) -> tuple[float, float]:
    """coverage_ratio에 따라 confidence에 penalty를 적용한다.

    반환: (penalized_confidence, penalty_amount)

    기준:
    - coverage_ratio >= 0.85 → penalty 0.00  (6~7개 데이터: 충분)
    - coverage_ratio >= 0.57 → penalty 0.10  (4~5개 데이터: 보통)
    - coverage_ratio >= 0.43 → penalty 0.20  (3개 데이터: 부족)
    - coverage_ratio <  0.43 → penalty 0.30  (0~2개 데이터: 매우 부족)
    """
    if coverage_ratio >= 0.85:
        penalty = 0.00
    elif coverage_ratio >= 0.57:
        penalty = 0.10
    elif coverage_ratio >= 0.43:
        penalty = 0.20
    else:
        penalty = 0.30

    penalized = round(max(0.0, base_confidence - penalty), 2)
    return penalized, penalty


def decide_signal(score: int | float) -> str:
    """
    점수 기준으로 macro 환경 보조 신호를 산출한다.
    APPROVE/REJECT는 최종 여신·투자 승인/부결이 아니라 우호/비우호 환경 flag다.
    """

    if score >= 3:
        return "APPROVE"
    elif score <= -3:
        return "REJECT"
    else:
        return "REVIEW_REQUEST"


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


def build_summary(
    signal: str,
    score: int | float,
    risk_level: str,
    coverage_ratio: float = 1.0,
    semicon_cycle_summary: Dict[str, Any] | None = None,
    market_size_flag: Dict[str, Any] | None = None,
) -> str:
    """
    리포트에 들어갈 한 줄 요약.

    2026-06-08: semicon_cycle_summary, market_size_flag 추가로
    업황 국면과 점유율 신호를 요약 문장에 반영한다.
    """
    coverage_note = (
        f" (데이터 커버리지 {int(coverage_ratio * 100)}% — 신뢰도 제한)"
        if coverage_ratio < 0.85
        else ""
    )

    # 반도체 업황 국면 문구 (있을 때만)
    cycle_note = ""
    if semicon_cycle_summary:
        regime = semicon_cycle_summary.get("regime", "")
        _regime_label = {
            "recovery": "업황 회복 구간",
            "neutral": "업황 중립 구간",
            "downturn": "업황 둔화 구간",
        }
        if regime in _regime_label:
            cycle_note = f" 반도체 업황은 현재 {_regime_label[regime]}입니다."

    # TAM/SAM/SOM 경쟁력 약화 문구 (있을 때만)
    competitiveness_note = ""
    if market_size_flag:
        flag = market_size_flag.get("competitiveness_flag")
        if flag == 1:
            competitiveness_note = " 시장 성장률 대비 기업 점유율 성장이 낮아 경쟁력 추이 모니터링이 필요합니다."
        elif flag == 0:
            competitiveness_note = " 기업 점유율 성장이 시장 성장률을 유지하고 있습니다."

    if signal == "APPROVE":
        return (
            f"매크로 환경 점수는 {score}점으로, 외부환경은 상대적으로 우호적입니다."
            f" 위험도는 {risk_level}입니다.{cycle_note}{competitiveness_note}{coverage_note}"
        )

    if signal == "REJECT":
        return (
            f"매크로 환경 점수는 {score}점으로, 외부환경은 상대적으로 비우호적입니다."
            f" 위험도는 {risk_level}입니다.{cycle_note}{competitiveness_note}{coverage_note}"
        )

    return (
        f"매크로 환경 점수는 {score}점으로, 뚜렷한 우호/비우호 우위가 없어 보완확인이 필요합니다."
        f" 위험도는 {risk_level}입니다.{cycle_note}{competitiveness_note}{coverage_note}"
    )


# ================================================================
# 2026-06-08 추가: 반도체 업황·TAM/SAM/SOM 헬퍼
# ================================================================

def _extract_semicon_cycle_summary(score_result: Dict[str, Any]) -> Dict[str, Any] | None:
    """
    score_result.details['semicon_업황'] 또는 feature_builder가 생성한
    semicon_cycle_* 컬럼에서 업황 국면 요약을 추출한다.

    반환 예시:
    {
        "regime": "recovery",          # downturn / neutral / recovery
        "demand_score": 0.72,          # 0~1
        "equipment_score": 0.61,       # 0~1
        "cycle_signal": 0.68,          # 0~1
    }
    """
    details = score_result.get("details") or {}
    semicon = details.get("semicon_업황")
    if not semicon or not isinstance(semicon, dict):
        return None

    regime = semicon.get("semicon_cycle_regime") or semicon.get("regime")
    demand = semicon.get("semicon_demand_score") or semicon.get("demand_score")
    equipment = semicon.get("semicon_equipment_score") or semicon.get("equipment_score")
    cycle = semicon.get("semicon_cycle_signal") or semicon.get("cycle_signal")

    # 최소 regime이라도 있어야 의미 있는 요약
    if not regime:
        return None

    summary: Dict[str, Any] = {"regime": str(regime)}
    if demand is not None:
        summary["demand_score"] = round(float(demand), 3)
    if equipment is not None:
        summary["equipment_score"] = round(float(equipment), 3)
    if cycle is not None:
        summary["cycle_signal"] = round(float(cycle), 3)

    return summary


def _extract_market_size_flag(score_result: Dict[str, Any]) -> Dict[str, Any] | None:
    """
    score_result.details['market_size_summary'] 또는 'som_intake'에서
    TAM/SAM/SOM 경쟁력 신호를 추출한다.

    반환 예시:
    {
        "competitiveness_flag": 1,       # 1=약화, 0=유지/개선
        "som_share_of_tam_pct": 0.229,
        "som_share_momentum": -0.012,
        "market_position_score": 0.42,
        "revenue_yoy_pct": 7.7,          # som_intake 기준
    }
    """
    details = score_result.get("details") or {}
    ms = details.get("market_size_summary")
    si = details.get("som_intake")

    if not ms and not si:
        return None

    flag: Dict[str, Any] = {}

    if ms and isinstance(ms, dict):
        for key in (
            "competitiveness_flag",
            "som_share_of_tam_pct",
            "som_share_momentum",
            "market_position_score",
            "tam_yoy_pct",
            "som_yoy_pct",
        ):
            val = ms.get(key)
            if val is not None:
                try:
                    flag[key] = round(float(val), 4)
                except (TypeError, ValueError):
                    flag[key] = val

    if si and isinstance(si, dict):
        for key in ("revenue_yoy_pct", "revenue_qoq_pct", "op_margin_pct"):
            val = si.get(key)
            if val is not None:
                try:
                    flag[key] = round(float(val), 4)
                except (TypeError, ValueError):
                    flag[key] = val

    return flag if flag else None