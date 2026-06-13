from __future__ import annotations

from typing import Dict
import pandas as pd


def preprocess_macro_data(data_dict: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """
    loader.py에서 읽어온 macro_data dict를 전처리한다.

    처리 내용:
    1. date 컬럼 통일
    2. 날짜 정렬
    3. 중복 제거
    4. 숫자 컬럼 변환
    5. 결측치 보정
    6. (2026-06-08 추가) TAM/SAM/SOM 전용 전처리
       - market_size_summary: year → date 변환, 점유율 파생 컬럼 생성
       - som_intake: Q4 누적값 → 분기 차분 처리, USD 환산 보정
    7. (2026-06-08 추가) 반도체 업황 파생 지표 방향성 플래그 생성
       - macro_일별/ext_일별: 엔비디아·TSMC·SK하이닉스 주가 기반 업황 신호
    """

    cleaned = {}

    for name, df in data_dict.items():
        print(f"🧹 전처리 중: {name}")

        df = df.copy()

        # 1. 컬럼명 정리
        df.columns = df.columns.str.strip()
        df.columns = df.columns.str.lower()

        # -----------------------------------------------------------
        # TAM/SAM/SOM 전용 전처리
        # -----------------------------------------------------------
        if name == "market_size_summary":
            df = _preprocess_market_size_summary(df)
            cleaned[name] = df
            print(f"  ✅ 완료: {len(df)}행, {len(df.columns)}컬럼")
            continue

        if name == "som_intake":
            df = _preprocess_som_intake(df)
            cleaned[name] = df
            print(f"  ✅ 완료: {len(df)}행, {len(df.columns)}컬럼")
            continue

        # -----------------------------------------------------------
        # 일반 거시 데이터 전처리
        # -----------------------------------------------------------
        date_col = find_date_column(df)

        if date_col is None:
            print(f"  ⚠️ date 컬럼 없음 → 그대로 저장: {name}")
            cleaned[name] = df
            continue

        # 3. date 컬럼명 통일
        df = df.rename(columns={date_col: "date"})

        # 4. 날짜 변환
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"])

        # 5. 날짜 정렬
        df = df.sort_values("date")

        # 6. 날짜 중복 제거
        before = len(df)
        df = df.drop_duplicates(subset=["date"], keep="last")
        after = len(df)
        if before != after:
            print(f"  ⚠️ 중복 date 제거: {before - after}개")

        # 7. 숫자 컬럼 변환
        for col in df.columns:
            if col == "date":
                continue
            converted = pd.to_numeric(df[col], errors="coerce")
            if converted.notna().sum() > 0:
                df[col] = converted

        # 8. 결측치 처리
        df = df.ffill()
        df = df.bfill()

        # 9. 반도체 업황 파생 지표 방향성 플래그 (일별 데이터)
        if name in ("macro_일별", "ext_일별"):
            df = _add_semiconductor_cycle_flags(df)

        cleaned[name] = df
        print(f"  ✅ 완료: {len(df)}행, {len(df.columns)}컬럼")

    print("\n✅ 전체 전처리 완료")
    return cleaned


# ================================================================
# TAM/SAM/SOM 전처리 함수
# ================================================================

def _preprocess_market_size_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    market_size_summary 전용 전처리.

    - year 컬럼 → date (연도 말일 기준: YYYY-12-31)
    - tam_usd_b / sam_usd_b / som_usd_m 단위 통일 (모두 USD 백만달러)
    - 점유율 파생 컬럼 생성:
        som_share_of_tam_pct  : SOM / TAM × 100
        som_share_of_sam_pct  : SOM / SAM × 100
    - YoY 성장률 컬럼 생성:
        tam_yoy_pct, som_yoy_pct
    - 경쟁력 약화 신호 플래그:
        competitiveness_flag  : som_yoy < tam_yoy → 1 (약화), 0 (유지/개선)
    """
    # year 컬럼 → date
    year_col = _find_year_column(df)
    if year_col and "date" not in df.columns:
        df["date"] = pd.to_datetime(df[year_col].astype(str) + "-12-31", errors="coerce")
    elif "date" not in df.columns:
        print("  ⚠️ market_size_summary: year/date 컬럼 없음 → 정렬 생략")
        return df

    df = df.sort_values("date").reset_index(drop=True)

    # 단위 통일: TAM은 보통 Billion USD, SOM은 Million USD
    # tam_usd_b 컬럼이 있으면 tam_usd_m(백만달러)으로 환산
    if "tam_usd_b" in df.columns and "tam_usd_m" not in df.columns:
        df["tam_usd_m"] = pd.to_numeric(df["tam_usd_b"], errors="coerce") * 1000

    if "sam_usd_b" in df.columns and "sam_usd_m" not in df.columns:
        df["sam_usd_m"] = pd.to_numeric(df["sam_usd_b"], errors="coerce") * 1000

    # 숫자 컬럼 변환
    for col in df.columns:
        if col == "date":
            continue
        converted = pd.to_numeric(df[col], errors="coerce")
        if converted.notna().sum() > 0:
            df[col] = converted

    # 점유율 파생 컬럼
    if "som_usd_m" in df.columns:
        if "tam_usd_m" in df.columns:
            df["som_share_of_tam_pct"] = (df["som_usd_m"] / df["tam_usd_m"].replace(0, pd.NA)) * 100
        if "sam_usd_m" in df.columns:
            df["som_share_of_sam_pct"] = (df["som_usd_m"] / df["sam_usd_m"].replace(0, pd.NA)) * 100

    # YoY 성장률
    for col, new_col in [("tam_usd_m", "tam_yoy_pct"), ("som_usd_m", "som_yoy_pct")]:
        if col in df.columns:
            df[new_col] = df[col].pct_change(fill_method=None) * 100

    # 경쟁력 약화 신호 플래그
    if "som_yoy_pct" in df.columns and "tam_yoy_pct" in df.columns:
        df["competitiveness_flag"] = (
            (df["som_yoy_pct"] < df["tam_yoy_pct"]).astype("Int64")
        )

    return df


def _preprocess_som_intake(df: pd.DataFrame) -> pd.DataFrame:
    """
    som_intake 전용 전처리.

    - quarter 컬럼 기반 date 생성 (year + quarter → 분기말 date)
    - Q4 누적값 → 분기 차분 처리
        DART 사업보고서의 Q4는 연간 누적이므로 분기 단독값으로 역산한다.
        분기 단독값 = 누적값(Q4) - 누적값(Q3)
    - revenue_usd_mil: krw_usd_rate 없으면 1300 기본값 적용 (경고 출력)
    """
    # 숫자 컬럼 변환
    for col in df.columns:
        if col in ("date", "source_file", "source_file_date"):
            continue
        converted = pd.to_numeric(df[col], errors="coerce")
        if converted.notna().sum() > 0:
            df[col] = converted

    # date 생성: year + quarter → 분기말
    if "date" not in df.columns:
        year_col = _find_year_column(df)
        quarter_col = "quarter" if "quarter" in df.columns else None
        if year_col and quarter_col:
            df["date"] = df.apply(
                lambda r: _quarter_to_date(r[year_col], r[quarter_col]), axis=1
            )
        elif year_col:
            df["date"] = pd.to_datetime(df[year_col].astype(str) + "-12-31", errors="coerce")
        else:
            print("  ⚠️ som_intake: date/year 컬럼 없음 → 날짜 생성 생략")
            return df

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)

    # Q4 누적값 → 분기 차분
    key_cols = ["revenue_krw_mil", "op_income_krw_mil", "net_income_krw_mil", "revenue_usd_mil"]
    group_by = [c for c in ["corp_code", "company"] if c in df.columns]
    if "quarter" in df.columns and group_by:
        df = _apply_q4_diff(df, group_by=group_by, value_cols=[c for c in key_cols if c in df.columns])

    # revenue_usd_mil 재계산 (krw_usd_rate 보정)
    if "revenue_krw_mil" in df.columns and "revenue_usd_mil" not in df.columns:
        if "krw_usd_rate" in df.columns and df["krw_usd_rate"].notna().any():
            df["revenue_usd_mil"] = df["revenue_krw_mil"] / df["krw_usd_rate"]
        else:
            print("  ⚠️ som_intake: krw_usd_rate 없음 → 1300 기본값으로 USD 환산")
            df["revenue_usd_mil"] = df["revenue_krw_mil"] / 1300

    return df


def _apply_q4_diff(df: pd.DataFrame, group_by: list[str], value_cols: list[str]) -> pd.DataFrame:
    """
    DART 분기 데이터에서 Q4(=연간 누적)를 분기 단독값으로 역산한다.

    quarter 컬럼 값 기준:
      Q1=1분기(단독), Q2=반기(Q1+Q2 누적), Q3=3분기(Q1~Q3 누적), Q4=연간(Q1~Q4 누적)

    역산 방법:
      Q4_단독 = Q4_누적 - Q3_누적
      Q3_단독 = Q3_누적 - Q2_누적
      Q2_단독 = Q2_누적 - Q1_누적
      Q1_단독 = Q1 (변경 없음)
    """
    records = []
    for keys, group in df.groupby(group_by, sort=False):
        group = group.sort_values("date").copy()
        # year 추출
        group["_year"] = group["date"].dt.year
        for year, yg in group.groupby("_year"):
            yg = yg.sort_values("quarter").copy()
            q_map: dict[int, pd.Series] = {}
            for _, row in yg.iterrows():
                q = _parse_quarter_value(row.get("quarter", 0))
                q_map[q] = row

            for q in [4, 3, 2]:
                prev_q = q - 1
                if q in q_map and prev_q in q_map:
                    for col in value_cols:
                        if col in q_map[q].index:
                            curr = pd.to_numeric(q_map[q][col], errors="coerce")
                            prev = pd.to_numeric(q_map[prev_q][col], errors="coerce")
                            if pd.notna(curr) and pd.notna(prev):
                                q_map[q] = q_map[q].copy()
                                q_map[q][col] = curr - prev

            for row in q_map.values():
                records.append(row)

    if records:
        result = pd.DataFrame(records).drop(columns=["_year"], errors="ignore")
        result = result.sort_values("date").reset_index(drop=True)
        return result
    return df


def _parse_quarter_value(quarter) -> int:
    """Parse quarter values such as 1, 2, 3, 4, Q1, Q2, 1Q."""
    if pd.isna(quarter):
        return 4
    text = str(quarter).strip().upper()
    text = text.replace("분기", "").replace("QUARTER", "Q").replace(" ", "")
    m = __import__("re").search(r"([1-4])", text)
    if m:
        return int(m.group(1))
    return 4


def _quarter_to_date(year, quarter) -> pd.Timestamp:
    """year + quarter(1~4/Q1~Q4) → 분기말 날짜."""
    q = _parse_quarter_value(quarter)
    month_end = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
    try:
        return pd.Timestamp(f"{int(float(year))}-{month_end.get(q, '12-31')}")
    except Exception:
        return pd.NaT


def _find_year_column(df: pd.DataFrame) -> str | None:
    for col in ["year", "연도", "년도", "기준연도"]:
        if col in df.columns:
            return col
    return None


# ================================================================
# 반도체 업황 파생 지표 방향성 플래그
# ================================================================

# 방향 해석 기준:
#   - 주가 상승 = 수요 강세 신호 → cycle_positive
#   - 생산지수/PPI/수출금액지수 상승 = 업황 호조 → cycle_positive
_SEMICON_DEMAND_COLS = ["엔비디아", "tsmc", "sk하이닉스", "삼성전자", "soxx_etf", "hbm_수혜주_평균"]
_SEMICON_EQUIPMENT_COLS = ["appliedmaterials", "asml", "반도체장비주_평균"]
_SEMICON_MACRO_COLS = ["미국_반도체생산지수", "미국_반도체ppi", "반도체_수출금액지수"]


def _add_semiconductor_cycle_flags(df: pd.DataFrame) -> pd.DataFrame:
    """
    일별 macro 데이터에 반도체 업황 방향성 플래그를 추가한다.

    생성 컬럼:
      semicon_demand_score   : 수요 대표 종목 20일 추세(ma5-ma20) 양수 개수 / 전체 유효 개수
      semicon_equipment_score: 장비 대표 종목 20일 추세 양수 개수 / 전체 유효 개수
      semicon_cycle_signal   : demand + equipment 종합 (0.0 ~ 1.0, 높을수록 업황 호조)
    """
    present_demand = [c for c in _SEMICON_DEMAND_COLS if c in df.columns]
    present_equip = [c for c in _SEMICON_EQUIPMENT_COLS if c in df.columns]

    if not present_demand and not present_equip:
        return df  # 반도체 업황 컬럼이 아예 없으면 스킵

    def _trend_score(cols: list[str]) -> pd.Series | None:
        """각 컬럼의 ma5-ma20 trend가 양수인 비율 (0~1)."""
        scores = []
        for col in cols:
            s = pd.to_numeric(df[col], errors="coerce")
            if s.notna().sum() < 5:
                continue
            ma5 = s.rolling(5, min_periods=3).mean()
            ma20 = s.rolling(20, min_periods=10).mean()
            scores.append((ma5 > ma20).astype(float))
        if not scores:
            return None
        return pd.concat(scores, axis=1).mean(axis=1)

    demand_score = _trend_score(present_demand)
    equip_score = _trend_score(present_equip)

    if demand_score is not None:
        df["semicon_demand_score"] = demand_score
    if equip_score is not None:
        df["semicon_equipment_score"] = equip_score

    # 종합 사이클 신호: demand 60% + equipment 40% 가중 평균
    if demand_score is not None and equip_score is not None:
        df["semicon_cycle_signal"] = demand_score * 0.6 + equip_score * 0.4
    elif demand_score is not None:
        df["semicon_cycle_signal"] = demand_score
    elif equip_score is not None:
        df["semicon_cycle_signal"] = equip_score

    return df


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