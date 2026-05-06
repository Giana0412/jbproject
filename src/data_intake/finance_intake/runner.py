# src/data_intake/finance_intake/runner.py
"""
finance_intake 파이프라인 실행 진입점.
collect → normalize → validate → save 순서로 실행합니다.

사용 예시:
    python -m src.data_intake.finance_intake.runner --mode warning
    python -m src.data_intake.finance_intake.runner --mode financial --stock 014680
    python -m src.data_intake.finance_intake.runner --mode stock --stock 033640
    python -m src.data_intake.finance_intake.runner --mode all --stock 014680
"""

import argparse
import os
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from .schemas import STOCK_CODES
from .schemas import (
    FinancialConfig, StockConfig, WarningConfig,
    WARNING_COLS, STOCK_DISPLAY_COLS,
    DATA_DIR, WARNING_DIR, STOCK_DIR, FINANCIAL_DIR,
    CORP_CODES_PATH, RND_PATH,
)
from .collector import (
    fetch_kind_warning_excel,
    fetch_financials_raw, fetch_financials_all_raw,
    fetch_amortization_zip, fetch_rnd_zip,
    fetch_dart_quarterly_raw, fetch_shares_from_dart, fetch_shares_yfinance,
    fetch_stock_price, fetch_market_index, fetch_vix, fetch_vkospi,
    fetch_naver_investor_trend,
    resolve_ticker, get_market_ticker,
)
from .normalizer import (
    normalize_warning, merge_warning,
    normalize_financials, normalize_capex_ocf, normalize_interest,
    normalize_amortization, normalize_rnd_from_xml,
    compute_financial_metrics,
    normalize_stock_price, normalize_market_return, normalize_volatility,
    normalize_car, normalize_eps_psr, normalize_supply, rename_stock_columns,
)
from .validator import validate_warning, validate_financials, validate_stock, report_issues

load_dotenv()


# =========================
# 공통 유틸
# =========================

def _load_corp_code(stock_code: str) -> tuple[str, str]:
    """stock_code → (corp_code, corp_name)"""
    corp_df = pd.read_csv(CORP_CODES_PATH, dtype=str)
    matched = corp_df[corp_df["stock_code"] == stock_code]
    if matched.empty:
        raise ValueError(f"{stock_code}: corp_codes.csv에서 찾을 수 없습니다.")
    row = matched.iloc[0]
    return row["corp_code"], row["corp_name"]


def _load_rnd_csv(stock_code: str, year: int) -> float | None:
    """rnd.csv에서 해당 종목/연도 R&D 비용 조회"""
    rnd_df = pd.read_csv(RND_PATH, dtype={"stock_code": str})
    rnd_df["year"] = rnd_df["year"].astype(int)
    rnd_df["rnd"]  = pd.to_numeric(rnd_df["rnd"], errors="coerce")
    temp = rnd_df[(rnd_df["stock_code"] == stock_code) & (rnd_df["year"] == year)]
    return None if temp.empty else temp.iloc[0]["rnd"]


# =========================
# 1. 경고 파이프라인
# =========================

def run_warning(cfg: WarningConfig) -> None:
    """KIND 투자경고 수집 → 정규화 → 검증 → 저장"""
    cfg.download_dir.mkdir(parents=True, exist_ok=True)

    today = datetime.today()
    start_date = (today - timedelta(days=cfg.days)).strftime("%Y-%m-%d")
    end_date   = today.strftime("%Y-%m-%d")

    print(f"[warning] 조회 기간: {start_date} ~ {end_date}")

    # 1. Collect
    latest_file = fetch_kind_warning_excel(
        url=cfg.url,
        start_date=start_date,
        end_date=end_date,
        download_dir=str(cfg.download_dir),
    )
    if not latest_file:
        raise FileNotFoundError("엑셀 다운로드 완료되지 않음")
    print(f"[warning] 다운로드 파일: {latest_file}")

    try:
        new_df = pd.read_excel(latest_file)
    except Exception:
        new_df = pd.read_excel(latest_file, engine="xlrd")

    # 2. Normalize
    if new_df.dropna(how="all").empty:
        print("[warning] 신규 데이터 없음")
        if cfg.mode == "update" and cfg.csv_path.exists():
            final_df = pd.read_csv(cfg.csv_path, dtype={"종목코드": str})
        else:
            final_df = pd.DataFrame(columns=WARNING_COLS)
    else:
        new_df = normalize_warning(new_df)

        if cfg.mode == "overwrite":
            final_df = new_df
        elif cfg.mode == "update":
            if cfg.csv_path.exists():
                old_df = pd.read_csv(cfg.csv_path, dtype={"종목코드": str})
                old_df = normalize_warning(old_df)   # 기존 파일도 동일 형식 보장
                final_df = merge_warning(old_df, new_df)
            else:
                final_df = new_df
        else:
            raise ValueError("mode는 'update' 또는 'overwrite'만 허용됩니다.")

    # 3. Validate
    issues = validate_warning(final_df)
    report_issues("warning", issues)

    # 4. Save
    final_df.to_csv(cfg.csv_path,  index=False, encoding="utf-8-sig")
    final_df.to_json(cfg.json_path, orient="records", force_ascii=False, indent=2)
    print(f"[warning] 저장 완료 (총 {len(final_df)}건)")


# =========================
# 2. 재무제표 파이프라인
# =========================

def run_financial(cfg: FinancialConfig) -> None:
    """DART 재무제표 수집 → 정규화 → 검증 → 저장"""
    FINANCIAL_DIR.mkdir(parents=True, exist_ok=True)

    corp_code, company_name = _load_corp_code(cfg.stock_code)
    api_key = cfg.dart_api_key or os.getenv("DART_API_KEY")
    if not api_key:
        raise ValueError("DART_API_KEY 없음 (.env 또는 cfg 확인)")

    print(f"[financial] {company_name} ({corp_code}) / {cfg.years}")

    rows = []
    for year in cfg.years:
        # 1. Collect
        fin_raw   = fetch_financials_raw(api_key, corp_code, year)
        all_raw   = fetch_financials_all_raw(api_key, corp_code, year)
        all_raw_ofs = fetch_financials_all_raw(api_key, corp_code, year, fs_div="OFS")
        amort_zip = fetch_amortization_zip(api_key, corp_code, year)
        rnd_zip   = fetch_rnd_zip(api_key, corp_code, year)

        if not fin_raw:
            print(f"  {year}: 재무데이터 없음 - 스킵")
            continue

        # 2. Normalize
        fin    = normalize_financials(fin_raw, year)
        capex, ocf = normalize_capex_ocf(all_raw)
        interest   = normalize_interest(all_raw, all_raw_ofs)
        amort      = normalize_amortization(amort_zip, year)

        rnd = _load_rnd_csv(cfg.stock_code, year)
        if rnd is None:
            rnd = normalize_rnd_from_xml(rnd_zip, year)

        fin["rnd"]      = rnd
        fin["capex"]    = capex
        fin["ocf"]      = ocf
        fin["fcf"]      = (ocf or 0) - (capex or 0)
        fin["interest"] = interest
        fin.update(amort)

        rows.append(fin)

    df = pd.DataFrame(rows)
    df = compute_financial_metrics(df)

    # 3. Validate
    issues = validate_financials(rows)
    report_issues("financial", issues)

    # 4. Save
    output_path = FINANCIAL_DIR / f"{company_name}_재무데이터.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"[financial] 저장 완료: {output_path}")
    print(df)


# =========================
# 3. 주가 파이프라인
# =========================

def run_stock(cfg: StockConfig) -> None:
    """주가 수집 → 정규화 → 검증 → 저장"""
    STOCK_DIR.mkdir(parents=True, exist_ok=True)

    api_key = cfg.dart_api_key or os.getenv("DART_API_KEY")

    # corp_code / 회사명
    try:
        corp_code, corp_name = _load_corp_code(cfg.stock_code)
    except ValueError:
        corp_code = None
        corp_name = cfg.stock_code
        print(f"[stock] corp_codes.csv 미발견 → EPS/PSR 스킵")

    output_path = STOCK_DIR / f"{corp_name}_stock.csv"

    # 기존 파일 기반 start 날짜 결정
    if output_path.exists():
        old_df = pd.read_csv(output_path, index_col="날짜", parse_dates=True)
        start = (old_df.index.max() - timedelta(days=90)).strftime("%Y-%m-%d")
    else:
        old_df = None
        from dateutil.relativedelta import relativedelta
        start = (datetime.now() - relativedelta(years=cfg.lookback_years)).strftime("%Y-%m-%d")
        print("[stock] 초기 수집 시작")

    ticker       = resolve_ticker(cfg.stock_code)
    pure_code    = ticker.split(".")[0]
    market_ticker = get_market_ticker(ticker)
    price_col    = "Close"

    print(f"[stock] {corp_name} | ticker={ticker} | market={market_ticker} | start={start}")

    # 1. Collect
    df      = fetch_stock_price(ticker, start)
    mkt     = fetch_market_index(market_ticker, start)
    vix_df  = fetch_vix(start)
    vkospi_df = fetch_vkospi(start)

    shares = np.nan
    df_dart = pd.DataFrame()
    if corp_code and api_key:
        shares = fetch_shares_from_dart(api_key, corp_code,
                                        year=datetime.now().year - 1)
        if np.isnan(shares):
            shares = fetch_shares_yfinance(ticker)
        df_dart = fetch_dart_quarterly_raw(api_key, corp_code,
                                           start_year=cfg.dart_start_year)

    df_supply = fetch_naver_investor_trend(pure_code, start)

    # 2. Normalize
    df = normalize_stock_price(df, price_col)
    df = normalize_market_return(df, mkt, price_col)
    df = normalize_volatility(df, vix_df, vkospi_df, price_col)
    df = normalize_car(df)
    df = normalize_eps_psr(df, df_dart, shares, price_col)
    df = normalize_supply(df, df_supply)
    df = rename_stock_columns(df, shares, price_col)

    # 워밍업 기간 제거 (MA 계산 안정화)
    from datetime import datetime as dt
    from dateutil.relativedelta import relativedelta
    start_dt = dt.strptime(start, "%Y-%m-%d")
    df = df[df.index >= start_dt + timedelta(days=90)]

    df_save = df[STOCK_DISPLAY_COLS].copy()

    if old_df is not None:
        df_save = pd.concat([old_df, df_save])
    df_save = df_save[~df_save.index.duplicated(keep="last")].sort_index()

    cutoff = dt.now() - relativedelta(years=cfg.lookback_years)
    df_save = df_save[df_save.index >= cutoff]

    # 3. Validate
    issues = validate_stock(df_save)
    report_issues("stock", issues)

    # 4. Save
    df_save.to_csv(output_path, index=True, index_label="날짜", encoding="utf-8-sig")
    print(f"[stock] 저장 완료: {output_path}")
    print(df_save[STOCK_DISPLAY_COLS].tail())


# =========================
# CLI 진입점
# =========================

def main():
    parser = argparse.ArgumentParser(description="finance_intake runner")
    parser.add_argument(
        "--mode",
        choices=["warning", "financial", "stock", "all"],
        required=True,
    )
    parser.add_argument("--stock", type=str, help="종목코드 (financial / stock 필수)")
    parser.add_argument("--years", type=int, nargs="+", default=[2023, 2024, 2025])
    parser.add_argument("--warning-mode", choices=["update", "overwrite"], default="update")
    parser.add_argument("--warning-days", type=int, default=1)
    args = parser.parse_args()

    if args.mode in ("warning", "all"):
        run_warning(WarningConfig(mode=args.warning_mode, days=args.warning_days))

    if args.mode in ("financial", "all"):
        codes = [args.stock] if args.stock else STOCK_CODES
        for code in codes:
            run_financial(FinancialConfig(stock_code=code, years=args.years))

    if args.mode in ("stock", "all"):
        codes = [args.stock] if args.stock else STOCK_CODES
        for code in codes:
            run_stock(StockConfig(stock_code=code))


if __name__ == "__main__":
    main()

# # schemas.py의 STOCK_CODES 전체 실행
# python -m src.data_intake.finance_intake.runner --mode all

# # 특정 종목만 그때그때 지정
# python -m src.data_intake.finance_intake.runner --mode all --stock 005930

# # warning은 종목 무관
# python -m src.data_intake.finance_intake.runner --mode warning