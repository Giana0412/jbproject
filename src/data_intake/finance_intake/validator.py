# src/data_intake/finance_intake/validator.py
"""
정규화된 데이터의 품질을 검증합니다.
이상값, 누락값, 비즈니스 룰 위반 여부를 반환합니다.
"""

import os

import pandas as pd


# =========================
# 경고 데이터 검증
# =========================

def validate_warning(df: pd.DataFrame) -> list[str]:
    """경고 데이터 품질 검증. 문제 메시지 리스트 반환"""
    issues = []

    null_codes = df["종목코드"].isna().sum()
    if null_codes > 0:
        issues.append(f"종목코드 누락 {null_codes}건")

    null_dates = df["지정일"].isna().sum()
    if null_dates > 0:
        issues.append(f"지정일 누락 {null_dates}건")

    dupes = df.duplicated(subset=["종목코드", "구분", "지정일"]).sum()
    if dupes > 0:
        issues.append(f"중복 행 {dupes}건 (종목코드+구분+지정일 기준)")

    return issues


# =========================
# 재무제표 데이터 검증
# =========================

def validate_financials(rows: list[dict]) -> list[str]:
    """재무제표 데이터 검증. 문제 메시지 리스트 반환"""
    issues = []

    if not rows:
        issues.append("수집된 재무 데이터가 없습니다.")
        return issues

    for row in rows:
        year = row.get("year")
        if row.get("sales") is None:
            issues.append(f"{year}: 매출액 없음")
        if row.get("total_equity") is None:
            issues.append(f"{year}: 자본총계 없음")
        # R&D 비용은 회사별 공시 표기 방식 차이가 커서 기본 검증 경고로 보지 않습니다.
        # 값이 없으면 CSV의 rnd_missing_fields / rnd_intensity NaN으로 보수적으로 남기고,
        # 엄격 검증이 필요할 때만 FINANCE_RND_STRICT=1로 경고를 켭니다.
        if str(os.getenv("FINANCE_RND_STRICT", "0")).strip().lower() in {"1", "true", "yes", "y", "on"}:
            if row.get("rnd") is None:
                issues.append(f"{year}: R&D 비용 없음 (CSV + XML 모두 미발견)")

        # CAPEX는 기존 capex 호환 컬럼과 신규 분리 컬럼을 함께 봅니다.
        # 유형자산/무형자산이 분리되지 않더라도 capex_total이 있으면 계산은 정상입니다.
        if row.get("capex") is None and row.get("capex_total") is None:
            issues.append(f"{year}: CAPEX 금액 없음 (유형/무형자산 취득 계정 미발견)")
        if row.get("investing_cash_flow") is None:
            issues.append(f"{year}: 투자활동현금흐름 없음")

        debt_fields = [
            "short_term_borrowings",
            "current_portion_lt_debt",
            "long_term_borrowings",
            "bonds",
            "lease_liabilities",
            "total_interest_bearing_debt",
        ]
        if all(row.get(field) is None for field in debt_fields):
            issues.append(f"{year}: 차입금/사채/리스부채 계정 없음 (DART 계정 + XML 주석 모두 미발견)")
        if row.get("cash_and_cash_equivalents") is None:
            issues.append(f"{year}: 현금및현금성자산 없음")

        if row.get("depreciation_amortization_total") is None:
            issues.append(f"{year}: 감가상각비/무형자산상각비 원천값 없음 (DART 계정 + XML 주석 모두 미발견)")
        elif row.get("depreciation") is None and row.get("amortization") is None:
            issues.append(f"{year}: 감가상각비와 무형자산상각비가 분리되지 않아 결합 D&A 계정만 사용")

        repayment_metric_fields = [
            "ocf_coverage",
            "debt_to_ebitda",
            "net_debt_to_ebitda",
            "ebitda_interest_coverage",
        ]
        # 기존 runner는 validate_financials()에 compute_financial_metrics() 적용 전 rows를 넘깁니다.
        # 따라서 파생지표 키가 실제로 존재할 때만 상환능력 지표를 검증해 기존 흐름을 깨지 않습니다.
        if any(field in row for field in repayment_metric_fields):
            if all(row.get(field) is None for field in repayment_metric_fields):
                issues.append(f"{year}: 상환능력 파생지표 전부 없음 (OCF/차입금/EBITDA/이자비용 확인 필요)")

        if row.get("repayment_capacity_missing_fields"):
            issues.append(f"{year}: 상환능력 계산 누락/제로분모 항목 - {row.get('repayment_capacity_missing_fields')}")

        # 만기구조는 사업보고서 주석 표 형식 차이로 1~2년/2~5년/5년 초과 bucket이
        # 결측일 수 있습니다. 다만 핵심 지표인 1년 내 만기도래 금액은
        # 단기차입금+유동성장기부채 fallback으로 확보되는지 확인합니다.
        if "maturity_bucket_1y" in row and row.get("maturity_bucket_1y") is None:
            issues.append(f"{year}: 1년 내 만기도래 차입금 금액 없음")

    return issues


# =========================
# 주가 데이터 검증
# =========================

def validate_stock(df: pd.DataFrame) -> list[str]:
    """주가 DataFrame 검증. 문제 메시지 리스트 반환"""

    issues = []

    if df.empty:
        issues.append("stock dataframe is empty")
        return issues

    # close
    if "close" in df.columns:
        null_close = df["close"].isna().sum()
    elif "Close" in df.columns:
        null_close = df["Close"].isna().sum()
    else:
        null_close = len(df)

    if null_close > 0:
        issues.append(f"close missing: {null_close}")

    # risk metrics
    risk_windows = {
        "volatility_20d": 20,
        "volatility_60d": 60,
        "volatility_120d": 120,
        "beta_20d": 20,
        "beta_60d": 60,
        "beta_120d": 120,
    }
    for col, window in risk_windows.items():
        if col in df.columns and len(df) >= window + 5 and df[col].isna().all():
            issues.append(f"{col} fully missing")

    # eps
    if "eps" in df.columns and df["eps"].isna().all():
        issues.append("eps fully missing")

    # psr
    if "psr" in df.columns and df["psr"].isna().all():
        issues.append("psr fully missing")

    # supply
    supply_cols = [
        "inst_net_buy",
        "foreign_net_buy",
    ]

    for col in supply_cols:
        if col in df.columns and df[col].isna().all():
            issues.append(f"{col} fully missing")

    return issues

# =========================
# 공통 출력 헬퍼
# =========================

def report_issues(label: str, issues: list[str]) -> None:
    if not issues:
        print(f"[{label}] 검증 통과 ✓")
    else:
        print(f"[{label}] 검증 경고 {len(issues)}건:")
        for msg in issues:
            print(f"  - {msg}")