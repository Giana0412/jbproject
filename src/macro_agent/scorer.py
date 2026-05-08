from __future__ import annotations

from typing import Dict, Any, List
import pandas as pd


def calculate_macro_score(feature_data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """
    feature_builder.py에서 만든 feature_data를 바탕으로
    매크로 환경 점수를 계산한다.

    점수 의미:
    + 점수 = 매수 우호적
    - 점수 = 매도/위험 회피
    """

    total_score = 0
    reasons: List[str] = []
    details: Dict[str, Any] = {}

    # 1. ECOS 일별 데이터
    ecos_daily = feature_data.get("ecos_일별")
    if ecos_daily is not None:
        score, reason, detail = score_ecos_daily(ecos_daily)
        total_score += score
        reasons.extend(reason)
        details["ecos_일별"] = detail

    # 2. 외부 일별 데이터
    ext_daily = feature_data.get("ext_일별")
    if ext_daily is not None:
        score, reason, detail = score_ext_daily(ext_daily)
        total_score += score
        reasons.extend(reason)
        details["ext_일별"] = detail

    # 3. 뉴스 데이터
    news = feature_data.get("뉴스")
    if news is not None:
        score, reason, detail = score_news(news)
        total_score += score
        reasons.extend(reason)
        details["뉴스"] = detail

    # 4. 규제 데이터
    regulation = feature_data.get("규제")
    if regulation is not None:
        score, reason, detail = score_regulation(regulation)
        total_score += score
        reasons.extend(reason)
        details["규제"] = detail

    return {
        "score": total_score,
        "reasons": reasons,
        "details": details,
    }


def score_ecos_daily(df: pd.DataFrame):
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()

    score = 0
    reasons = []
    detail = {}

    latest = df.iloc[-1]

    # 국내 금리 상승은 위험자산에 부정적
    for col in ["국고채_10년", "국고채_3년", "콜금리", "cd금리_91일"]:
        if f"{col}_diff" in df.columns:
            value = latest[f"{col}_diff"]
            detail[f"{col}_diff"] = round(float(value), 4)

            if value > 0:
                score -= 1
                reasons.append(f"{col} 상승 → 금리 부담 증가")
            elif value < 0:
                score += 1
                reasons.append(f"{col} 하락 → 유동성 환경 개선")

    # 원달러 상승은 보통 위험 회피 신호
    for col in ["원달러"]:
        if f"{col}_diff" in df.columns:
            value = latest[f"{col}_diff"]
            detail[f"{col}_diff"] = round(float(value), 4)

            if value > 0:
                score -= 1
                reasons.append("원달러 환율 상승 → 원화 약세/위험 회피")
            elif value < 0:
                score += 1
                reasons.append("원달러 환율 하락 → 원화 강세/위험 선호")

    # 회사채 스프레드 확대는 신용위험 증가
    if "회사채_bbb-_diff" in df.columns and "회사채_aa-_diff" in df.columns:
        bbb = latest["회사채_bbb-_diff"]
        aa = latest["회사채_aa-_diff"]
        spread_change = bbb - aa
        detail["credit_spread_change"] = round(float(spread_change), 4)

        if spread_change > 0:
            score -= 2
            reasons.append("회사채 BBB-와 AA- 간 스프레드 확대 → 신용 리스크 증가")
        elif spread_change < 0:
            score += 1
            reasons.append("회사채 스프레드 축소 → 신용 리스크 완화")

    return score, reasons, detail


def score_ext_daily(df: pd.DataFrame):
    score = 0
    reasons = []
    detail = {}

    latest = df.iloc[-1]

    # 미국 금리 상승은 위험자산에 부정적
    for col in ["미국_국채_10년", "미국_국채_13주"]:
        if f"{col}_diff" in df.columns:
            value = latest[f"{col}_diff"]
            detail[f"{col}_diff"] = round(float(value), 4)

            if value > 0:
                score -= 1
                reasons.append(f"{col} 상승 → 글로벌 금리 부담")
            elif value < 0:
                score += 1
                reasons.append(f"{col} 하락 → 글로벌 유동성 부담 완화")

    # 달러인덱스 상승은 위험자산에 부정적
    for col in ["달러인덱스_dxy"]:
        if f"{col}_diff" in df.columns:
            value = latest[f"{col}_diff"]
            detail[f"{col}_diff"] = round(float(value), 4)

            if value > 0:
                score -= 1
                reasons.append("달러인덱스 상승 → 달러 강세/위험자산 부담")
            elif value < 0:
                score += 1
                reasons.append("달러인덱스 하락 → 위험자산에 우호적")

    # 유가 상승은 인플레이션 부담
    for col in ["유가_wti", "유가_brent"]:
        if f"{col}_diff" in df.columns:
            value = latest[f"{col}_diff"]
            detail[f"{col}_diff"] = round(float(value), 4)

            if value > 0:
                score -= 1
                reasons.append(f"{col} 상승 → 인플레이션 부담")
            elif value < 0:
                score += 1
                reasons.append(f"{col} 하락 → 인플레이션 부담 완화")

    # 구리 상승은 경기 기대 개선으로 해석
    for col in ["구리"]:
        if f"{col}_diff" in df.columns:
            value = latest[f"{col}_diff"]
            detail[f"{col}_diff"] = round(float(value), 4)

            if value > 0:
                score += 1
                reasons.append("구리 가격 상승 → 경기 기대 개선")
            elif value < 0:
                score -= 1
                reasons.append("구리 가격 하락 → 경기 둔화 우려")

    return score, reasons, detail


def score_news(df: pd.DataFrame):
    score = 0
    reasons = []
    detail = {}

    text_cols = [col for col in df.columns if col in ["title", "summary", "description", "content"]]

    if not text_cols:
        return 0, ["뉴스 텍스트 컬럼이 없어 뉴스 점수 계산 생략"], detail

    recent_text = " ".join(
        df.tail(30)[text_cols]
        .fillna("")
        .astype(str)
        .agg(" ".join, axis=1)
        .tolist()
    ).lower()

    negative_keywords = [
        "tariff", "ban", "sanction", "export control",
        "war", "risk", "shortage", "inflation",
        "rate hike", "recession",
    ]

    positive_keywords = [
        "growth", "recovery", "deal", "agreement",
        "rate cut", "stimulus", "expansion",
        "supply improves",
    ]

    neg_count = sum(recent_text.count(k) for k in negative_keywords)
    pos_count = sum(recent_text.count(k) for k in positive_keywords)

    detail["positive_keyword_count"] = pos_count
    detail["negative_keyword_count"] = neg_count

    if neg_count > pos_count:
        score -= 1
        reasons.append("부정 뉴스 키워드 우세 → 투자심리 부담")
    elif pos_count > neg_count:
        score += 1
        reasons.append("긍정 뉴스 키워드 우세 → 투자심리 개선")
    else:
        reasons.append("뉴스 긍정/부정 신호 중립")

    return score, reasons, detail


def score_regulation(df: pd.DataFrame):
    score = 0
    reasons = []
    detail = {}

    text_cols = [col for col in df.columns if col in ["title", "summary", "description", "content"]]

    if not text_cols:
        return 0, ["규제 텍스트 컬럼이 없어 규제 점수 계산 생략"], detail

    recent_text = " ".join(
        df.tail(30)[text_cols]
        .fillna("")
        .astype(str)
        .agg(" ".join, axis=1)
        .tolist()
    ).lower()

    risk_keywords = [
        "export control", "restriction", "sanction",
        "tariff", "ban", "regulation", "penalty",
        "investigation", "emission", "carbon border",
    ]

    risk_count = sum(recent_text.count(k) for k in risk_keywords)
    detail["regulation_risk_keyword_count"] = risk_count

    if risk_count >= 5:
        score -= 2
        reasons.append("규제 리스크 키워드 다수 발견 → 매도/관망 요인")
    elif risk_count > 0:
        score -= 1
        reasons.append("규제 리스크 키워드 일부 발견 → 투자심리 부담")
    else:
        reasons.append("규제 리스크 신호 약함")

    return score, reasons, detail