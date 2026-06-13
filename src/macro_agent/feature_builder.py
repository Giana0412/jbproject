from __future__ import annotations

from typing import Dict, List

import pandas as pd

from .rolling_criteria import add_rolling_criteria_features, is_generated_feature_column


def build_macro_features(data_dict: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """
    전처리된 macro_data dict를 받아서 분석에 필요한 feature 컬럼을 생성한다.

    기존 feature:
    - 전일/전기간 diff
    - 전일/전기간 pct_change
    - 5/20 이동평균
    - ma5-ma20 trend

    추가 feature(B. 변화율/rolling 기준):
    - 일별: 1/5/20/60영업일 변화율
    - 월별: 1/3/6/12개월 변화율
    - rolling z-score
    - 평균회귀 신호
    - 경험적 분위수 기반 급등/급락 cutoff

    (2026-06-08 추가) TAM/SAM/SOM 피처:
    - market_size_summary: 점유율 추이, 시장 성장 대비 기업 위치
    - som_intake: 분기 매출 모멘텀, 시장 점유율 연계 피처

    (2026-06-08 추가) 반도체 업황 직접 지표 피처:
    - macro_일별/ext_일별: semicon_cycle_signal rolling 통계
    """
    featured: Dict[str, pd.DataFrame] = {}

    for name, df in data_dict.items():
        print(f"🧪 Feature 생성 중: {name}")

        if df is None or df.empty:
            featured[name] = df
            print(f"  ⚠️ 빈 데이터 → feature 생성 생략: {name}")
            continue

        # -------------------------------------------------------
        # TAM/SAM/SOM 전용 피처 생성
        # -------------------------------------------------------
        if name == "market_size_summary":
            frame = _build_market_size_features(df)
            featured[name] = frame
            print(f"  ✅ 완료: {len(frame)}행, {len(frame.columns)}컬럼 (market_size_summary)")
            continue

        if name == "som_intake":
            frame = _build_som_intake_features(df)
            featured[name] = frame
            print(f"  ✅ 완료: {len(frame)}행, {len(frame.columns)}컬럼 (som_intake)")
            continue

        # -------------------------------------------------------
        # 일반 거시 데이터 피처 생성
        # -------------------------------------------------------
        frame = df.copy()

        if "date" not in frame.columns:
            print(f"  ⚠️ date 컬럼 없음 → feature 생성 생략: {name}")
            featured[name] = frame
            continue

        frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
        frame = frame.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)

        # 숫자 원천 컬럼만 feature 생성. 이미 생성된 feature 컬럼은 재귀 생성에서 제외.
        numeric_cols: List[str] = []
        for col in frame.columns:
            if col == "date" or is_generated_feature_column(str(col)):
                continue
            s = pd.to_numeric(frame[col], errors="coerce")
            if s.notna().sum() >= 2:
                frame[col] = s
                numeric_cols.append(str(col))

        if not numeric_cols:
            featured[name] = frame
            print(f"  ⚠️ 숫자 원천 컬럼 없음 → 기본 feature 생성 생략: {name}")
            continue

        base_features = {}
        for col in numeric_cols:
            s = pd.to_numeric(frame[col], errors="coerce")

            # 기존 호환 feature
            base_features[f"{col}_diff"] = s.diff()
            base_features[f"{col}_pct_change"] = s.pct_change(fill_method=None)
            base_features[f"{col}_ma5"] = s.rolling(window=5, min_periods=3).mean()
            base_features[f"{col}_ma20"] = s.rolling(window=20, min_periods=10).mean()
            base_features[f"{col}_trend"] = base_features[f"{col}_ma5"] - base_features[f"{col}_ma20"]

        if base_features:
            frame = pd.concat([frame, pd.DataFrame(base_features, index=frame.index)], axis=1)

        # B 기준: 변화율/rolling/z-score/평균회귀/급등급락 cutoff
        frame = add_rolling_criteria_features(frame, dataset_name=name)

        # 반도체 업황 신호 컬럼에 대한 추가 rolling 통계
        if name in ("macro_일별", "ext_일별"):
            frame = _build_semicon_cycle_features(frame)

        # 결측치 보정
        value_cols = [c for c in frame.columns if c != "date"]
        frame[value_cols] = frame[value_cols].ffill().bfill()

        featured[name] = frame

        rolling_meta = getattr(frame, "attrs", {}).get("rolling_criteria", {}) or {}
        rolling_msg = ""
        if rolling_meta.get("applied", True):
            rolling_msg = (
                f", rolling={rolling_meta.get('frequency', 'unknown')}"
                f"/window={rolling_meta.get('z_window', '-')}"
                f"/cols={rolling_meta.get('source_column_count', '-')}"
            )

        print(f"  ✅ 완료: {len(frame)}행, {len(frame.columns)}컬럼{rolling_msg}")

    print("\n✅ 전체 Feature 생성 완료")
    return featured


# ================================================================
# TAM/SAM/SOM 피처 생성
# ================================================================

def _build_market_size_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    market_size_summary 전용 피처 생성.

    preprocessor에서 이미 생성된 컬럼:
      som_share_of_tam_pct, som_share_of_sam_pct,
      tam_yoy_pct, som_yoy_pct, competitiveness_flag

    여기서 추가 생성:
      som_share_of_tam_diff       : 점유율 전년 대비 변화 (pp)
      som_share_of_tam_3y_avg     : 3개년 점유율 평균
      som_share_momentum          : 최근 점유율 - 3개년 평균 (양수 = 점유율 확장)
      tam_growth_vs_som_growth    : TAM 성장률 - SOM 성장률 (양수 = 시장이 기업보다 빠르게 성장 = 경쟁력 약화)
      market_position_score       : 0~1 정규화 점수 (높을수록 시장 내 위치 양호)
    """
    frame = df.copy()

    if "date" not in frame.columns:
        return frame

    frame = frame.sort_values("date").reset_index(drop=True)

    # 점유율 전년 대비 변화 (연간 데이터이므로 diff(1) = 전년 대비)
    if "som_share_of_tam_pct" in frame.columns:
        s = pd.to_numeric(frame["som_share_of_tam_pct"], errors="coerce")
        frame["som_share_of_tam_diff"] = s.diff()
        frame["som_share_of_tam_3y_avg"] = s.rolling(window=3, min_periods=2).mean()
        frame["som_share_momentum"] = s - frame["som_share_of_tam_3y_avg"]

    # TAM 성장률 - SOM 성장률 (양수 = 기업이 시장보다 느리게 성장)
    if "tam_yoy_pct" in frame.columns and "som_yoy_pct" in frame.columns:
        tam_g = pd.to_numeric(frame["tam_yoy_pct"], errors="coerce")
        som_g = pd.to_numeric(frame["som_yoy_pct"], errors="coerce")
        frame["tam_growth_vs_som_growth"] = tam_g - som_g

    # market_position_score: som_share_momentum을 0~1로 min-max 정규화
    if "som_share_momentum" in frame.columns:
        s = pd.to_numeric(frame["som_share_momentum"], errors="coerce")
        s_min, s_max = s.min(), s.max()
        if pd.notna(s_min) and pd.notna(s_max) and s_max > s_min:
            frame["market_position_score"] = (s - s_min) / (s_max - s_min)
        else:
            frame["market_position_score"] = 0.5

    # 결측치 보정
    value_cols = [c for c in frame.columns if c != "date"]
    frame[value_cols] = frame[value_cols].ffill().bfill()

    return frame


def _build_som_intake_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    som_intake 전용 피처 생성 (기업별 분기 매출 모멘텀).

    생성 피처:
      revenue_qoq_pct        : 분기 매출 QoQ 성장률
      revenue_yoy_pct        : 분기 매출 YoY 성장률 (4분기 전 대비)
      revenue_4q_rolling_avg : 최근 4분기 평균 매출 (USD 기준)
      revenue_momentum       : 최근 매출 - 4분기 평균 (양수 = 모멘텀 개선)
      op_margin_pct          : 영업이익률 (op_income / revenue, KRW 기준)
    """
    frame = df.copy()

    if "date" not in frame.columns:
        return frame

    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)

    # 기업별로 피처를 생성한다 (corp_code 또는 company 기준)
    group_by = [c for c in ["corp_code", "company"] if c in frame.columns]

    if not group_by:
        # 그룹 없이 전체 데이터 기준으로 생성
        frame = _som_features_for_group(frame)
        return frame

    result_frames = []
    for _, group in frame.groupby(group_by, sort=False):
        group = group.sort_values("date").copy()
        group = _som_features_for_group(group)
        result_frames.append(group)

    if result_frames:
        frame = pd.concat(result_frames, ignore_index=True).sort_values("date").reset_index(drop=True)

    return frame


def _som_features_for_group(df: pd.DataFrame) -> pd.DataFrame:
    """단일 기업(또는 전체) som_intake 데이터에 피처를 추가한다."""
    rev_col = "revenue_usd_mil" if "revenue_usd_mil" in df.columns else (
        "revenue_krw_mil" if "revenue_krw_mil" in df.columns else None
    )

    if rev_col:
        s = pd.to_numeric(df[rev_col], errors="coerce")
        df["revenue_qoq_pct"] = s.pct_change(1, fill_method=None) * 100
        df["revenue_yoy_pct"] = s.pct_change(4, fill_method=None) * 100
        df["revenue_4q_rolling_avg"] = s.rolling(window=4, min_periods=2).mean()
        df["revenue_momentum"] = s - df["revenue_4q_rolling_avg"]

    # 영업이익률
    if "op_income_krw_mil" in df.columns and "revenue_krw_mil" in df.columns:
        op = pd.to_numeric(df["op_income_krw_mil"], errors="coerce")
        rev = pd.to_numeric(df["revenue_krw_mil"], errors="coerce")
        df["op_margin_pct"] = (op / rev.replace(0, pd.NA)) * 100

    return df


# ================================================================
# 반도체 업황 직접 지표 피처 (일별)
# ================================================================

_SEMICON_SIGNAL_COLS = [
    "semicon_cycle_signal",
    "semicon_demand_score",
    "semicon_equipment_score",
]

# 개별 종목 컬럼 (preprocessor에서 소문자화된 이름 기준)
_SEMICON_STOCK_COLS = [
    "엔비디아", "tsmc", "appliedmaterials", "asml",
    "삼성전자", "sk하이닉스", "soxx_etf",
    "반도체장비주_평균", "hbm_수혜주_평균",
]

_SEMICON_MACRO_MONTHLY = [
    "미국_반도체생산지수",
    "미국_반도체ppi",
    "반도체_수출금액지수",
    "oecd_cli_중국",
]


def _build_semicon_cycle_features(frame: pd.DataFrame) -> pd.DataFrame:
    """
    macro_일별 / ext_일별 데이터에 반도체 업황 추가 피처를 생성한다.

    생성 피처:
      semicon_cycle_signal_ma20      : 20일 이동평균 (노이즈 제거)
      semicon_cycle_signal_ma60      : 60일 이동평균 (중기 추세)
      semicon_cycle_regime           : 'recovery'(≥0.6) / 'neutral'(0.4~0.6) / 'downturn'(<0.4)
      {종목}_20d_pct                 : 각 반도체 종목 20일 수익률
      {종목}_60d_pct                 : 각 반도체 종목 60일 수익률
    """
    # semicon_cycle_signal rolling 통계
    if "semicon_cycle_signal" in frame.columns:
        sig = pd.to_numeric(frame["semicon_cycle_signal"], errors="coerce")
        frame["semicon_cycle_signal_ma20"] = sig.rolling(20, min_periods=10).mean()
        frame["semicon_cycle_signal_ma60"] = sig.rolling(60, min_periods=30).mean()

        # 업황 국면 분류
        ma20 = frame["semicon_cycle_signal_ma20"]
        ma20_1d = pd.to_numeric(ma20, errors="coerce")
        frame["semicon_cycle_regime"] = pd.cut(
            ma20_1d,
            bins=[-0.01, 0.4, 0.6, 1.01],
            labels=["downturn", "neutral", "recovery"],
            right=True,
        )

    # 개별 종목 중기 수익률
    present_stocks = [c for c in _SEMICON_STOCK_COLS if c in frame.columns]
    for col in present_stocks:
        s = pd.to_numeric(frame[col], errors="coerce")
        if s.notna().sum() >= 5:
            frame[f"{col}_20d_pct"] = s.pct_change(20, fill_method=None) * 100
            frame[f"{col}_60d_pct"] = s.pct_change(60, fill_method=None) * 100

    return frame


# ================================================================
# 공통 유틸
# ================================================================

def find_date_column(df: pd.DataFrame) -> str | None:
    """
    date 컬럼 후보를 찾아 반환한다.
    """
    candidates = [
        "date",
        "Date",
        "DATE",
        "날짜",
        "기준일",
        "time",
        "TIME",
        "period",
        "Period",
        "PERIOD",
    ]

    for col in candidates:
        if col in df.columns:
            return col

    return None