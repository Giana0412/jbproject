from __future__ import annotations

from typing import Any

from .utils import safe_div, to_float


def _percentile_rank(values: list[float], value: float | None) -> float | None:
    if value is None:
        return None
    clean = sorted(v for v in values if v is not None)
    if not clean:
        return None
    below = sum(1 for v in clean if v <= value)
    return below / len(clean) * 100.0


def _score_percentile(percentile: float | None, invert: bool = False) -> float | None:
    if percentile is None:
        return None
    return 100.0 - percentile if invert else percentile


def build_ml_overlay(financials: list[dict[str, Any]], peers: list[dict[str, Any]], price_summary: dict[str, Any]) -> dict[str, Any]:
    latest = financials[-1] if financials else {}
    target_dir = None
    for p in peers:
        if str(p.get("is_target", "")).lower() in {"true", "1"}:
            target_dir = p.get("company_dir")
            break
    peer_opm = [to_float(p.get("op_margin")) or safe_div(p.get("operating_profit"), p.get("revenue")) for p in peers]
    peer_roe = [to_float(p.get("roe")) or safe_div(p.get("net_income"), p.get("equity")) for p in peers]
    peer_debt = [to_float(p.get("debt_ratio")) or safe_div(p.get("liabilities"), p.get("equity")) for p in peers]
    peer_vol = [to_float(p.get("volatility_annualized")) for p in peers]
    peer_fcf_margin = [to_float(p.get("fcf_margin")) or safe_div(p.get("fcf"), p.get("revenue")) for p in peers]
    opm = to_float(latest.get("op_margin"))
    roe = to_float(latest.get("roe"))
    debt = to_float(latest.get("debt_ratio"))
    vol = to_float(price_summary.get("volatility_annualized"))
    fcf_margin = to_float(latest.get("fcf_margin"))
    factors = [
        {"factor": "영업이익률 peer percentile", "factor_code": "operating_margin_percentile", "score": _score_percentile(_percentile_rank([x for x in peer_opm if x is not None], opm), False), "direction": "높을수록 우수"},
        {"factor": "ROE peer percentile", "factor_code": "roe_percentile", "score": _score_percentile(_percentile_rank([x for x in peer_roe if x is not None], roe), False), "direction": "높을수록 우수"},
        {"factor": "FCF margin peer percentile", "factor_code": "fcf_margin_percentile", "score": _score_percentile(_percentile_rank([x for x in peer_fcf_margin if x is not None], fcf_margin), False), "direction": "높을수록 우수"},
        {"factor": "부채비율 peer percentile", "factor_code": "debt_ratio_percentile", "score": _score_percentile(_percentile_rank([x for x in peer_debt if x is not None], debt), True), "direction": "낮을수록 우수"},
        {"factor": "주가 변동성 peer percentile", "factor_code": "volatility_percentile", "score": _score_percentile(_percentile_rank([x for x in peer_vol if x is not None], vol), True), "direction": "낮을수록 우수"},
    ]
    clean_scores = [float(f["score"]) for f in factors if f.get("score") is not None]
    composite = sum(clean_scores) / len(clean_scores) if clean_scores else None
    label = "DATA_INSUFFICIENT"
    label_kr = "데이터 부족"
    if composite is not None:
        if composite >= 70:
            label = "VALUATION_QUALITY_STRONG"
            label_kr = "가치평가 품질 강"
        elif composite >= 50:
            label = "VALUATION_QUALITY_NEUTRAL"
            label_kr = "가치평가 품질 중립"
        else:
            label = "VALUATION_QUALITY_WEAK"
            label_kr = "가치평가 품질 약"
    cluster = None
    try:
        from sklearn.cluster import KMeans  # type: ignore
        import numpy as np  # type: ignore
        matrix = []
        names = []
        for p in peers:
            vals = [
                to_float(p.get("operating_profit")) or 0,
                to_float(p.get("net_income")) or 0,
                to_float(p.get("equity")) or 0,
                to_float(p.get("volatility_annualized")) or 0,
                to_float(p.get("fcf")) or 0,
            ]
            matrix.append(vals)
            names.append(p.get("company_dir"))
        if len(matrix) >= 3:
            arr = np.array(matrix, dtype=float)
            std = arr.std(axis=0)
            std[std == 0] = 1
            arr = (arr - arr.mean(axis=0)) / std
            if len({tuple(row) for row in arr.tolist()}) >= 2:
                km = KMeans(n_clusters=min(3, len(matrix)), random_state=42, n_init=10).fit(arr)
                cluster = {str(names[i]): int(km.labels_[i]) for i in range(len(names))}
    except Exception:
        cluster = None
    return {
        "method": "peer_percentile_composite_with_optional_kmeans",
        "method_kr": "피어 백분위 점수 + 선택적 KMeans 클러스터링",
        "target_company_dir": target_dir,
        "composite_score": composite,
        "label": label,
        "label_kr": label_kr,
        "factors": factors,
        "kmeans_peer_cluster": cluster,
        "note": "This is a valuation-support ML overlay, not a return predictor. It uses only Valuation Agent intake data.",
        "note_kr": "수익률 예측 모델이 아니라 가치평가 보조 품질 점검용 ML overlay입니다. Valuation Agent 전용 intake 데이터만 사용합니다.",
    }
