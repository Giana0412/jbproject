from __future__ import annotations

from typing import Any

from .utils import to_float

MISSING_TEXT = "해당 없음"


def _clip(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def _safe(value: Any, default: float | None = None) -> float | None:
    num = to_float(value)
    return default if num is None else num


def _score_from_upside(upside: Any) -> float:
    """Map DCF upside to 0~100 around a neutral 50.

    +30% 이상이면 강한 우호, -30% 이하면 강한 비우호로 보되 극단값은 clipped 처리한다.
    """
    u = _safe(upside, 0.0) or 0.0
    return _clip(50.0 + (u / 0.30) * 50.0)


def _score_from_psr(peer: dict[str, Any]) -> float:
    score = _safe(peer.get("psr_peer_percentile_lower_better"))
    if score is not None:
        return _clip(score)
    target = _safe(peer.get("target_psr"))
    median = _safe(peer.get("median_psr"))
    if target is None or median in (None, 0):
        return 50.0
    # P/S가 peer 중앙값 대비 낮을수록 우호.  중앙값과 같으면 50.
    discount = 1.0 - (target / median)
    return _clip(50.0 + discount * 80.0)


def _score_from_reference(summary: dict[str, Any]) -> float:
    row = summary.get("target_reference_row") if isinstance(summary, dict) else {}
    if not isinstance(row, dict):
        return 50.0
    score = _safe(row.get("valuation_proxy_score"))
    if score is not None:
        # 원천 후보 파일의 score scale이 0~1 또는 0~100 모두 가능하므로 자동 보정.
        return _clip(score * 100.0 if score <= 1.5 else score)
    label = str(row.get("valuation_proxy_label") or row.get("valuation_pred_label") or "").upper()
    if "ATTRACTIVE" in label or "APPROVE" in label:
        return 70.0
    if "UNATTRACTIVE" in label or "REJECT" in label:
        return 35.0
    return 50.0


def _score_from_liquidity_and_risk(price: dict[str, Any]) -> float:
    avg_value = _safe(price.get("avg_trading_value_20d"), 0.0) or 0.0
    vol = _safe(price.get("volatility_annualized"), 0.35) or 0.35
    mdd = abs(_safe(price.get("mdd"), 0.25) or 0.25)

    # 20일 평균 거래대금 50억원 미만은 낮게, 500억원 이상은 높게 점수화.
    if avg_value <= 0:
        liquidity = 50.0
    elif avg_value >= 50_000_000_000:
        liquidity = 90.0
    elif avg_value >= 10_000_000_000:
        liquidity = 70.0
    elif avg_value >= 5_000_000_000:
        liquidity = 60.0
    else:
        liquidity = 45.0

    risk_penalty = 0.0
    if vol > 0.45:
        risk_penalty += 12.0
    elif vol > 0.35:
        risk_penalty += 6.0
    if mdd > 0.50:
        risk_penalty += 12.0
    elif mdd > 0.35:
        risk_penalty += 6.0
    return _clip(liquidity - risk_penalty)


def _validation_score(validation: dict[str, Any]) -> float:
    status = str(validation.get("status") or "").upper()
    if status in {"PASS", "OK"}:
        return 100.0
    if status == "PASS_WITH_WARNINGS":
        return 75.0
    if status == "FAIL":
        return 20.0
    return 60.0


def _label(score: float) -> tuple[str, str, str]:
    if score >= 72:
        return "VALUATION_ATTRACTIVE", "가치평가 매력 우위", "DCF·Peer·품질·유동성 조합이 우호적입니다."
    if score >= 58:
        return "VALUATION_NEUTRAL_POSITIVE", "중립 이상", "핵심 지표는 중립권이나 일부 우호 요인이 있습니다."
    if score >= 45:
        return "VALUATION_NEUTRAL", "중립", "현 가격과 내재가치·상대가치가 크게 벌어지지 않은 구간입니다."
    return "VALUATION_RISK", "밸류에이션 부담", "DCF·상대가치 또는 품질 지표의 보수적 확인이 필요합니다."


def _score_from_dilution(dilution: dict[str, Any]) -> float:
    """희석률이 낮을수록 우호. 20% 이상이면 강한 부담."""
    dil_data = dilution.get("dilution") or {}
    ratio = (
        _safe(dilution.get("dilution_ratio_vs_existing_pct"), None)
        or _safe(dilution.get("overhang_ratio_pct"), None)
        or _safe(dil_data.get("dilution_ratio_vs_existing_pct"), None)
        or _safe(dil_data.get("overhang_ratio_pct"), 0.0)
        or 0.0
    )
    if ratio <= 0:
        return 80.0   # 희석 없음
    if ratio <= 5.0:
        return 70.0
    if ratio <= 10.0:
        return 60.0
    if ratio <= 20.0:
        return 45.0
    return _clip(30.0 - (ratio - 20.0))


def _score_from_fair_value_range(fair_value: dict[str, Any], current_price: float | None) -> float:
    """현재가가 하단~상단 범위 내 어디 있는지로 점수화."""
    floor = _safe(fair_value.get("floor_price"))
    ceiling = _safe(fair_value.get("ceiling_price"))
    if floor is None or ceiling is None or current_price is None or current_price <= 0:
        return 50.0
    if current_price <= floor:
        return 85.0   # 하단 이하 → 강한 저평가
    if current_price <= (floor + ceiling) / 2:
        return 68.0   # 하단~중간
    if current_price <= ceiling:
        return 52.0   # 중간~상단
    return _clip(35.0 - (current_price / ceiling - 1.0) * 50.0)  # 상단 초과


def build_valuation_scorecard(
    *,
    dcf: dict[str, Any],
    peer: dict[str, Any],
    ml: dict[str, Any],
    price_summary: dict[str, Any] | None = None,
    reference_summary: dict[str, Any] | None = None,
    validation: dict[str, Any] | None = None,
    advanced: dict[str, Any] | None = None,
    dilution: dict[str, Any] | None = None,
    fair_value_range: dict[str, Any] | None = None,
) -> dict[str, Any]:
    price_summary = price_summary or {}
    reference_summary = reference_summary or {}
    validation = validation or {}
    advanced = advanced or {}
    dilution = dilution or {}
    fair_value_range = fair_value_range or {}

    current_price = _safe(price_summary.get("latest_close") or dcf.get("latest_close"))
    advanced_score = _clip(_safe(advanced.get("advanced_valuation_score"), 50.0) or 50.0)

    # 희석/적정가 factor 존재 여부에 따라 가중치 배분 조정
    # 있으면: DCF 20% + PSR 12% + ML 12% + Ref 8% + Advanced 18% + Liq 8% + Val 4% + Dilution 8% + FVR 10% = 100%
    # 없으면: 기존 DCF 25% + PSR 15% + ML 15% + Ref 10% + Advanced 20% + Liq 10% + Val 5% = 100%
    has_dilution = bool(dilution.get("dilution")) or dilution.get("potential_new_shares") is not None or dilution.get("overhang_ratio_pct") is not None
    has_fvr = bool(fair_value_range.get("floor_price") or fair_value_range.get("fair_value_low"))

    if has_dilution and has_fvr:
        w = dict(DCF=0.20, PSR=0.12, ML=0.12, REF=0.08, ADV=0.18, LIQ=0.08, VAL=0.04, DIL=0.08, FVR=0.10)
    elif has_dilution:
        w = dict(DCF=0.22, PSR=0.13, ML=0.13, REF=0.09, ADV=0.19, LIQ=0.09, VAL=0.05, DIL=0.10, FVR=0.00)
    elif has_fvr:
        w = dict(DCF=0.22, PSR=0.13, ML=0.13, REF=0.09, ADV=0.19, LIQ=0.09, VAL=0.05, DIL=0.00, FVR=0.10)
    else:
        w = dict(DCF=0.25, PSR=0.15, ML=0.15, REF=0.10, ADV=0.20, LIQ=0.10, VAL=0.05, DIL=0.00, FVR=0.00)

    factors = [
        {
            "factor_code": "DCF_UPSIDE",
            "factor": "DCF 현재가 대비 괴리율",
            "weight": w["DCF"],
            "raw_value": _safe(dcf.get("upside_downside_pct"), 0.0),
            "score": _score_from_upside(dcf.get("upside_downside_pct")),
            "interpretation": "내재주가가 현재가보다 높을수록 우호",
        },
        {
            "factor_code": "PEER_PSR",
            "factor": "Peer P/S 상대 매력도",
            "weight": w["PSR"],
            "raw_value": _safe(peer.get("target_psr"), None),
            "score": _score_from_psr(peer),
            "interpretation": "P/S가 동종 피어 대비 낮을수록 우호",
        },
        {
            "factor_code": "QUALITY_ML",
            "factor": "수익성·현금흐름·안정성 ML 보조점수",
            "weight": w["ML"],
            "raw_value": _safe(ml.get("composite_score"), 50.0),
            "score": _clip(_safe(ml.get("composite_score"), 50.0) or 50.0),
            "interpretation": "Valuation Agent 자체 peer percentile composite",
        },
        {
            "factor_code": "REFERENCE_UNIVERSE",
            "factor": "208개 반도체 Reference Universe 위치",
            "weight": w["REF"],
            "raw_value": _score_from_reference(reference_summary),
            "score": _score_from_reference(reference_summary),
            "interpretation": "업로드/기존 universe 후보 파일의 valuation proxy 기반 상대 위치",
        },
        {
            "factor_code": "ADVANCED_VALUATION",
            "factor": "가치범위표·역산 DCF·오너 이익 교차검증",
            "weight": w["ADV"],
            "raw_value": advanced_score,
            "score": advanced_score,
            "interpretation": "DCF 하나에 의존하지 않고 복수 가치평가 방법의 중앙값·안전마진·역산가정을 함께 평가",
        },
        {
            "factor_code": "LIQUIDITY_RISK",
            "factor": "유동성·변동성 리스크",
            "weight": w["LIQ"],
            "raw_value": _safe(price_summary.get("avg_trading_value_20d"), 0.0),
            "score": _score_from_liquidity_and_risk(price_summary),
            "interpretation": "거래대금은 높을수록, 변동성과 MDD는 낮을수록 우호",
        },
        {
            "factor_code": "DATA_VALIDATION",
            "factor": "데이터 검증 상태",
            "weight": w["VAL"],
            "raw_value": validation.get("status") or MISSING_TEXT,
            "score": _validation_score(validation),
            "interpretation": "PASS이면 workbook/dashboard용 주요 데이터 준비 완료",
        },
    ]

    # dilution / fair_value_range factor는 데이터 있을 때만 추가
    if has_dilution:
        factors.append({
            "factor_code": "DILUTION_PENALTY",
            "factor": "CB/BW/유상증자 희석 부담",
            "weight": w["DIL"],
            "raw_value": _safe(
                dilution.get("dilution_ratio_vs_existing_pct")
                or dilution.get("overhang_ratio_pct")
                or (dilution.get("dilution") or {}).get("dilution_ratio_vs_existing_pct")
                or (dilution.get("dilution") or {}).get("overhang_ratio_pct"),
                0.0,
            ),
            "score": _score_from_dilution(dilution),
            "interpretation": "잠재신주수 / 현재 발행주식수. 낮을수록 기존 주주 가치 보호",
        })
    if has_fvr:
        factors.append({
            "factor_code": "FAIR_VALUE_RANGE",
            "factor": "Peer 배수 기반 적정가 범위 위치",
            "weight": w["FVR"],
            "raw_value": current_price,
            "score": _score_from_fair_value_range(fair_value_range, current_price),
            "interpretation": "현재가가 하단(보수적)~상단(낙관적) 범위 내 어디 있는지",
        })

    weighted_score = sum(float(f["score"]) * float(f["weight"]) for f in factors)
    code, label_kr, narrative = _label(weighted_score)

    active_methods = "DCF+PSR+ML+Ref+Adv+Liq+Val"
    if has_dilution:
        active_methods += "+Dilution"
    if has_fvr:
        active_methods += "+FVR"

    return {
        "method": active_methods,
        "method_kr": (
            f"DCF {int(w['DCF']*100)}% + Peer P/S {int(w['PSR']*100)}% + 품질 ML {int(w['ML']*100)}% "
            f"+ 208개 Universe {int(w['REF']*100)}% + 가치범위표/역산 DCF {int(w['ADV']*100)}% "
            f"+ 유동성/리스크 {int(w['LIQ']*100)}% + 검증 {int(w['VAL']*100)}%"
            + (f" + 희석 부담 {int(w['DIL']*100)}%" if has_dilution else "")
            + (f" + 적정가 범위 {int(w['FVR']*100)}%" if has_fvr else "")
        ),
        "score": round(weighted_score, 2),
        "label": code,
        "label_kr": label_kr,
        "narrative_kr": narrative,
        "factors": factors,
        "has_dilution_factor": has_dilution,
        "has_fair_value_range_factor": has_fvr,
        "dashboard_note_kr": "Chair 최종 가중합을 대체하지 않는 보조 밸류에이션 스코어입니다. DCF 단일값보다 다중 방법 검증을 우선합니다.",
    }