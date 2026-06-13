# Finance Intake README

`finance_intake`는 JB Future Deal Screening AI에서 **재무제표·차입금·상환능력·주가 위험의 원천 데이터를 표준화하는 수집/전처리 레이어**다. 이후 Finance Agent, Valuation Agent, JB Business Agent, Auditor, Chair가 같은 숫자를 보도록 회사별 고정 CSV와 manifest를 만든다. 이 단계의 핵심 원칙은 LLM이 재무 수치를 기억으로 생성하지 않도록, DART·주가·투자경고·보조 CSV를 먼저 구조화하고 모든 후속 Agent가 그 파일을 읽게 만드는 것이다.

현재 저장 구조 기준으로 반도체 30개 기업에 대해 재무 CSV 30개, 주식 CSV 30개, Finance Agent packet 30개, JB Business packet 30개, Finance 품질검사 30개가 확인된다. 회사별 재무 CSV는 총 179행이며 2021~2026 기간을 포함한다. 주식 CSV는 총 39,445행이며 2021-01-04부터 2026-06-09까지의 일별 주가·시장위험 지표를 포함한다.

---

## 1. 전체 파이프라인 구조

```mermaid
flowchart TD
    A1[corp_codes.csv\nDART corp_code·회사명·종목코드 매핑] --> B[Finance Intake Runner]
    A2[DART API\n재무제표 단일회사 주요계정] --> C[collector.py]
    A3[DART API\n전체 재무제표 CFS/OFS] --> C
    A4[DART 사업/분기/반기보고서 ZIP\nXML 주석·연구개발·차입금·만기구조] --> C
    A5[yfinance / 시장지수\n주가·시장수익률·VIX] --> C
    A6[data/_global_common/vkospi.csv\nVKOSPI 보조 데이터] --> C
    A7[KIND 투자경고\nSelenium optional] --> C
    A8[rnd.csv / shares.csv\n수동 보강 fallback] --> C

    C --> D[normalizer.py\n계정명 표준화·숫자 변환·XML 표 파싱]
    D --> E[compute_financial_metrics\n상환능력·만기구조·성장성·R&D 집중도 산출]
    D --> F[stock normalizer\n수익률·MDD·변동성·Beta·EPS/PSR·수급 산출]
    E --> G[validator.py\n재무 필수값·차입금·CAPEX·D&A·상환능력 점검]
    F --> G
    G --> H1[data/반도체/<회사명>/finance/<회사명>_재무.csv]
    G --> H2[data/반도체/<회사명>/finance/<회사명>_주식.csv]
    B --> H3[data/반도체/<회사명>/finance/intake/finance_intake_manifest.json]

    H1 --> I[Finance Agent]
    H2 --> I
    H3 --> I
    I --> J[JB Business Finance Bridge]
    J --> K[Group Financial Risk\nFinance + Risk]
    I --> L[Auditor / Chair]
```

---

## 2. 이 Intake가 담당하는 질문

Finance Intake는 단순히 “재무제표를 다운로드하는 코드”가 아니다. JB 계열사 심사 관점에서 아래 질문에 답할 수 있도록 데이터를 정규화한다.

| 심사 질문 | 필요한 데이터 | Finance Intake 산출 컬럼 |
|---|---|---|
| 이 기업이 돈을 빌려도 갚을 수 있는가 | 영업현금흐름, EBITDA, 이자비용, 총이자성차입금 | `ocf`, `ebitda`, `interest_expense`, `total_interest_bearing_debt`, `ocf_coverage`, `ebitda_interest_coverage` |
| 단기 지급능력은 충분한가 | 유동자산, 유동부채 | `current_assets`, `current_liabilities`, `current_ratio_%` |
| 차입 부담이 과도한가 | 부채총계, 자본총계, 단기/장기차입금, 사채, 리스부채, 현금성자산 | `debt_ratio`, `short_term_borrowings`, `current_portion_lt_debt`, `long_term_borrowings`, `bonds`, `lease_liabilities`, `cash_and_cash_equivalents`, `net_debt` |
| 1년 내 만기도래 부담이 큰가 | 차입금 만기 주석, 단기차입금, 유동성장기부채 | `maturity_bucket_1y`, `debt_due_within_1y_ratio`, `maturity_structure_source_map` |
| 설비금융/리스 검토에 필요한 과거 설비투자 집행액이 있는가 | 유형자산 취득, 무형자산 취득, 투자활동현금흐름 | `capex_ppe`, `capex_intangible`, `capex_total`, `investing_cash_flow` |
| 성장성과 딥테크 투자강도는 어떤가 | 매출, 영업이익, 연구개발비 | `sales_growth`, `operating_income_growth`, `rnd`, `rnd_intensity` |
| 주가 변동성과 포트폴리오 위험은 어떤가 | 일별 가격, 시장지수, VIX, VKOSPI | `return`, `market_return`, `mdd`, `volatility_20d`, `volatility_60d`, `volatility_120d`, `beta_20d`, `beta_60d`, `beta_120d` |

---

## 3. 입력 파일과 외부 원천

### 3-1. 코드 내부 기준 입력

| 입력 | 경로 | 현재 확인 규모 | 역할 |
|---|---:|---:|---|
| DART 기업코드 매핑 | `src/data_intake/finance_intake/corp_codes.csv` | 116,338행 | 종목코드 → DART `corp_code`, `corp_name` 변환 |
| R&D 수동 보강 | `src/data_intake/finance_intake/rnd.csv` | 15행 | DART XML에서 R&D 표를 못 찾을 때 보조 입력 |
| 발행주식수 수동 보강 | `src/data_intake/finance_intake/shares.csv` | 5행 | DART/yfinance/시총 역산 실패 시 fallback |
| VKOSPI 공통 파일 | `data/_global_common/vkospi.csv` | 729행 | 시장 변동성 보조 지표 |
| 투자경고 공통 파일 | `data/_global_common/warning_data.csv`, `warning_data.json` | 공통 데이터 | KIND 수집이 생략되거나 실패할 때 기존 파일 사용 |
| 회사 식별자 | `data/반도체/<회사명>/_company_common/company.yaml` | 회사별 | slug, 회사명, 종목코드, alias 확인 |

### 3-2. 외부 API/수집 원천

| 원천 | 호출 함수 | 수집 내용 |
|---|---|---|
| DART 단일회사 주요계정 | `fetch_financials_raw()` | 매출, 영업이익, 당기순이익, 자산총계, 부채총계, 자본총계, 유동자산, 유동부채 |
| DART 전체 재무제표 CFS/OFS | `fetch_financials_all_raw()` | 현금흐름표, 이자비용, 차입금/사채/리스부채 계정, CAPEX 계정 |
| DART 정기보고서 ZIP | `fetch_business_report_zip()` | XML 주석 기반 차입금 구조, 만기구조, D&A, R&D 표 파싱 |
| DART 발행주식수 | `fetch_shares_from_dart()` | EPS/PSR 계산용 발행주식수 |
| yfinance | `fetch_stock_price()`, `fetch_market_index()`, `fetch_vix()` | 개별 주가, 시장지수, VIX |
| 네이버 금융 | `fetch_naver_investor_trend()` | 기관/외국인 수급 보조 지표 |
| KIND | `fetch_kind_warning_excel()` | 투자경고·주의 종목 optional 수집 |

KIND 수집은 Selenium과 Chrome이 필요하므로 필수 단계가 아니다. `run_warning_optional()`은 Chrome 또는 optional dependency가 없으면 긴 오류를 내지 않고 `SKIPPED_OPTIONAL_DEPENDENCY`, `SKIPPED_BROWSER_UNAVAILABLE` 등의 상태로 manifest에 기록한다.

---

## 4. 실행 명령

### 4-1. 통합 Data Intake 경유

```powershell
cd C:\Agent_6.9
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

python main.py intake --company-dir 네패스 --company "네패스" --agents finance
```

Finance만 전체 재수집하려면:

```powershell
python main.py intake --company-dir 네패스 --company "네패스" --agents finance --finance-mode all
```

특정 연도 범위를 명시하려면:

```powershell
python main.py intake --company-dir 네패스 --company "네패스" --agents finance --finance-mode all --finance-years 2021 2022 2023 2024 2025 2026
```

### 4-2. Finance Intake 직접 실행

```powershell
python -m src.data_intake.finance_intake.runner --mode all --stock 033640 --sector 반도체
```

모드별 실행:

```powershell
python -m src.data_intake.finance_intake.runner --mode financial --stock 033640 --sector 반도체
python -m src.data_intake.finance_intake.runner --mode stock --stock 033640 --sector 반도체
python -m src.data_intake.finance_intake.runner --mode warning
python -m src.data_intake.finance_intake.runner --mode vkospi
```

---

## 5. 핵심 환경변수

| 환경변수 | 기본/의미 |
|---|---|
| `DART_API_KEY` | DART 재무제표·정기보고서 ZIP 수집에 필요 |
| `FINANCE_FINANCIAL_START_YEAR` / `FINANCE_START_DATE` | 재무제표 시작 연도. 기본은 2021 |
| `FINANCE_FINANCIAL_END_YEAR` / `FINANCE_CUTOFF_YEAR` / `FINANCE_END_DATE` | 재무제표 종료 연도. 기본은 현재 연도 |
| `FINANCE_STOCK_START_DATE` | 주가 저장 시작일. 기본은 재무 시작 연도 1월 1일 |
| `FINANCE_STOCK_CUTOFF_DATE` / `FINANCE_PRICE_CUTOFF_DATE` | 주가 cutoff. 월별 검증 시 미래 데이터 누수 방지 |
| `FINANCE_STOCK_RISK_WARMUP_DAYS` | 120영업일 변동성/Beta 안정 계산용 사전 수집 기간. 기본 370일 |
| `FINANCE_INTAKE_PARALLEL` | `mode=all`에서 warning/financial/stock 병렬 실행 여부 |
| `FINANCE_INTAKE_MAX_WORKERS` | 병렬 실행 worker 수. 기본 최대 3 |
| `FINANCE_WARNING_DISABLE` | KIND 투자경고 optional 수집 생략 |
| `FINANCE_WARNING_STRICT` | KIND 수집 실패를 전체 실패로 볼지 여부 |
| `FINANCE_RND_STRICT` | R&D 미발견을 validator 경고로 볼지 여부 |

---

## 6. 주요 함수와 역할

### 6-1. `runner.py`

| 함수 | 역할 |
|---|---|
| `_load_corp_code()` | 종목코드로 DART corp_code와 회사명을 찾는다. |
| `_finance_intake_years_from_env()` | 명시 연도가 없으면 2021~현재 연도를 자동 생성한다. |
| `_candidate_report_codes_for_year()` | 과거 연도는 사업보고서 우선, 현재 연도는 3분기→반기→1분기→사업보고서 순서로 시도한다. |
| `run_warning_optional()` | KIND 투자경고 수집을 optional하게 실행하고 실패 시 기존 파일 또는 skip 상태를 남긴다. |
| `run_financial()` | DART 재무제표·전체계정·OFS·정기보고서 ZIP을 수집하고 재무 CSV를 만든다. |
| `run_stock()` | 주가·시장지수·VIX·VKOSPI·발행주식수·수급 데이터를 수집하고 주식 CSV를 만든다. |
| `run_vkospi_update()` | 공통 VKOSPI CSV를 기존 주식 CSV에 보강한다. |
| `run_finance_intake()` | 통합 `main.py intake`에서 호출되는 wrapper. company_dir/company로 종목코드를 찾고 manifest를 저장한다. |
| `run_intake()` | 통합 intake runner와의 호환 진입점. |

### 6-2. `collector.py`

| 함수 | 역할 |
|---|---|
| `resolve_ticker()` | 6자리 종목코드를 yfinance의 `.KS` 또는 `.KQ` ticker로 판별한다. |
| `get_market_ticker()` | KOSPI/KOSDAQ 시장지수를 선택해 개별 기업 Beta 계산에 연결한다. |
| `fetch_financials_raw()` | DART 단일회사 주요계정 API를 호출한다. |
| `fetch_financials_all_raw()` | DART 전체 재무제표 API를 CFS/OFS 기준으로 호출한다. |
| `fetch_business_report_zip()` | 정기보고서 원문 ZIP을 받아 XML 주석 표를 파싱할 준비를 한다. |
| `fetch_shares_from_dart()` | DART 주요사항/주식 수 데이터를 통해 발행주식수를 찾는다. |
| `fetch_shares_yfinance()`, `fetch_shares_from_marketcap()`, `fetch_shares_from_csv()` | 발행주식수 fallback 체계. |
| `fetch_stock_price()` | 일별 주가를 수집한다. |
| `fetch_market_index()` | 시장수익률 계산용 지수를 수집한다. |
| `fetch_vkospi()` | 우선 CSV, 이후 네이버 fallback으로 VKOSPI를 수집한다. |
| `fetch_naver_investor_trend()` | 기관/외국인 수급 보조 데이터를 수집한다. |
| `fetch_kind_warning_excel()` | KIND 투자경고 엑셀/HTML 파일을 다운로드한다. |

### 6-3. `normalizer.py`

| 함수 | 역할 |
|---|---|
| `_to_number()` | 콤마, 괄호 음수, 비숫자 기호를 제거해 숫자로 통일한다. |
| `normalize_financials()` | 주요계정 API에서 매출, 영업이익, 순이익, 자산, 부채, 자본, 유동자산, 유동부채를 추출한다. |
| `normalize_capex_cashflows()` | 유형자산 취득, 무형자산 취득, CAPEX 합계, 투자활동현금흐름, OCF를 분리한다. |
| `normalize_interest()` | 손익계산서/주석 계정에서 이자비용을 찾는다. |
| `normalize_debt_structure()` | 단기차입금, 유동성장기부채, 장기차입금, 사채, 리스부채, 현금성자산, 순차입금을 만든다. |
| `normalize_maturity_structure()` | 차입금 만기 주석과 fallback을 이용해 1년 내 만기도래 금액 및 bucket을 만든다. |
| `normalize_depreciation_amortization()` | 감가상각비와 무형자산상각비를 DART 계정과 XML 표에서 찾는다. |
| `normalize_rnd_from_xml()` | 사업보고서 연구개발활동 표에서 R&D 비용을 파싱한다. |
| `compute_financial_metrics()` | ROE, 영업이익률, 유동비율, 부채비율, EBITDA, OCF Coverage, Net Debt/EBITDA, EBITDA 이자보상배율, 1년 내 만기도래 비중, R&D 집중도, annual 성장률을 계산한다. |
| `normalize_stock_risk_metrics()` | 20/60/120일 변동성 및 Beta를 산출한다. |
| `normalize_eps_psr()` | 발행주식수와 DART 순이익/매출을 이용해 EPS/PSR을 계산한다. |
| `normalize_supply()` | 기관·외국인 수급 데이터를 붙인다. |
| `rename_stock_columns()` | 주식 CSV 표준 컬럼으로 정리한다. |

### 6-4. `validator.py`

| 함수 | 역할 |
|---|---|
| `validate_warning()` | 투자경고 데이터의 종목코드, 지정일, 중복을 확인한다. |
| `validate_financials()` | 매출, 자본, CAPEX, 투자활동현금흐름, 차입금, 현금성자산, D&A, 상환능력 계산 가능성을 점검한다. |
| `validate_stock()` | 종가, 20/60/120일 변동성, Beta, EPS, PSR, 수급 결측을 점검한다. |
| `report_issues()` | 검증 통과/경고 로그를 표준 형식으로 출력한다. |

---

## 7. 산출물 경로

회사별 기본 산출물:

```text
data/반도체/<회사명>/finance/<회사명>_재무.csv
data/반도체/<회사명>/finance/<회사명>_주식.csv
data/반도체/<회사명>/finance/intake/finance_intake_manifest.json
```

공통 품질 산출물:

```text
data/반도체/_sector_common/quality/finance_30_quality_summary.csv
```

현재 확인된 산출 규모:

| 항목 | 확인 수량 |
|---|---:|
| 대상 기업 폴더 | 30개 |
| 재무 CSV | 30개 |
| 주식 CSV | 30개 |
| Finance Intake manifest | 30개 |
| 재무 CSV 총 행 수 | 179행 |
| 주식 CSV 총 행 수 | 39,445행 |
| 재무 데이터 연도 | 2021~2026 |
| 주식 데이터 기간 | 2021-01-04~2026-06-09 |
| Finance 품질검사 | `OK` 30개 |

---

## 8. 재무 CSV 컬럼 설명

현재 회사별 `<회사명>_재무.csv`는 약 67개 컬럼을 가진다.

| 컬럼군 | 주요 컬럼 | 의미 |
|---|---|---|
| 기간/보고서 | `year`, `report_code`, `report_name`, `period_type` | 사업보고서/분기보고서 구분. annual 핵심 심사와 interim 참고를 분리한다. |
| 손익 | `sales`, `operating_income`, `net_income` | 매출, 영업이익, 순이익. 성장성과 수익성의 원천값이다. |
| 재무상태 | `total_assets`, `total_liabilities`, `total_equity`, `current_assets`, `current_liabilities` | 안정성·유동성 비율 계산 원천값이다. |
| 현금흐름/CAPEX | `ocf`, `capex_ppe`, `capex_intangible`, `capex_total`, `investing_cash_flow`, `fcf` | 상환재원, 투자집행, 설비금융 검토의 핵심이다. |
| 차입금 구조 | `short_term_borrowings`, `current_portion_lt_debt`, `long_term_borrowings`, `bonds`, `lease_liabilities`, `total_interest_bearing_debt`, `net_debt` | 은행/캐피탈 신용위험과 차환 부담의 원천값이다. |
| 만기구조 | `maturity_bucket_1y`, `maturity_bucket_1_2y`, `maturity_bucket_2_5y`, `maturity_bucket_over_5y`, `debt_due_within_1y_ratio` | 1년 내 만기도래 비중 및 만기집중도 점검용이다. |
| D&A/EBITDA | `depreciation`, `amortization`, `depreciation_amortization_total`, `ebitda`, `ebitda_margin` | 현금성 이익 기반 상환능력 계산에 사용된다. |
| 상환능력 | `interest_expense`, `interest_coverage`, `ocf_coverage`, `debt_to_ebitda`, `net_debt_to_ebitda`, `ebitda_interest_coverage` | 차입금·이자비용 감당 가능성을 보여준다. |
| R&D/성장성 | `rnd`, `rnd_intensity`, `sales_growth`, `operating_income_growth`, `sales_growth_basis`, `operating_income_growth_basis` | 딥테크 투자강도와 annual-to-annual 성장성이다. |
| 근거/결측 기록 | `*_source_map`, `*_missing_fields` | 계정 출처와 계산 불가 사유를 후속 Agent/Auditor가 확인할 수 있게 남긴다. |

---

## 9. 주식 CSV 컬럼 설명

현재 회사별 `<회사명>_주식.csv`는 약 33개 컬럼을 가진다.

| 컬럼군 | 주요 컬럼 | 의미 |
|---|---|---|
| 가격/거래 | `date`, `open`, `high`, `low`, `close`, `volume`, `market_cap` | 일별 주가와 시가총액 원천값이다. |
| 수익률/시장대비 | `return`, `market_return`, `abnormal_return` | 개별 수익률과 시장대비 초과수익률이다. |
| 하락위험 | `mdd` | 누적 고점 대비 최대낙폭이다. |
| 추세 | `ma20`, `ma60`, `ma20_ratio`, `ma60_ratio` | 단기/중기 이동평균 대비 주가 위치다. |
| 변동성/Beta | `volatility_20d`, `volatility_60d`, `volatility_120d`, `beta_20d`, `beta_60d`, `beta_120d` | JB자산운용 편입 위험과 시장 민감도에 연결된다. |
| 시장 변동성 | `vix`, `vkospi` | 외부 시장 변동성 환경이다. |
| 가치 보조 | `eps`, `psr` | 순이익/매출 대비 주가 수준 확인용이다. |
| 이벤트 반응 | `car_3`, `car_5` | 단기 누적이상수익률이다. |
| 수급 | `inst_net_buy`, `foreign_net_buy`, `foreign_holding_shares`, `foreign_holding_pct` | 기관·외국인 수급 보조 신호다. |
| 근거/결측 기록 | `stock_risk_source_map`, `stock_risk_missing_fields` | 변동성·Beta 산출 출처와 결측 사유다. |

---

## 10. 전처리 원칙

1. **annual과 interim을 섞지 않는다.** 2026년 1분기보고서가 존재해도 핵심 annual 성장률은 2025년 사업보고서와 2024년 사업보고서를 비교한다. interim 행은 `SKIPPED_INTERIM_NOT_ANNUAL_COMPARABLE`로 남긴다.
2. **차입금은 구성요소를 합산한다.** 단기차입금, 유동성장기부채, 장기차입금, 사채, 리스부채를 합쳐 `total_interest_bearing_debt`를 만들고, 현금성자산을 차감해 `net_debt`를 만든다.
3. **1년 내 만기도래는 주석과 fallback을 병행한다.** XML 만기표를 우선 파싱하되, 실패하면 단기차입금+유동성장기부채로 핵심 1년 내 만기 부담을 보수적으로 계산한다.
4. **CAPEX는 설비금융과 연결되도록 분리한다.** 유형자산 취득 `capex_ppe`와 무형자산 취득 `capex_intangible`을 분리하고, 합계는 `capex_total`로 보존한다.
5. **R&D는 없다고 0으로 만들지 않는다.** 로컬 R&D CSV와 DART XML 연구개발활동 표에서 찾지 못하면 `rnd_missing_fields`로 남긴다.
6. **주가 위험은 warm-up을 사용한다.** 20/60/120일 변동성·Beta가 저장 시작일부터 안정적으로 계산되도록 기본 370일 사전 수집 후 저장 구간을 다시 자른다.
7. **미래 데이터 누수를 막는다.** `FINANCE_STOCK_CUTOFF_DATE`, `FINANCE_AS_OF_DATE`가 있으면 해당 날짜 이후의 주가 데이터를 제외한다.
8. **절대경로 대신 상대경로를 지향한다.** 후속 JB Business/Chair/Dashboard가 팀원 PC에서도 재현되도록 `data/...` 형태를 기본 설명 경로로 사용한다.

---

## 11. Finance Agent 및 Risk/JB 연결

Finance Intake 산출물은 다음 파일들이 사용한다.

| 후속 파일 | 연결 방식 |
|---|---|
| `src/finance_agent/data_loader.py` | `<회사명>_재무.csv`, `<회사명>_주식.csv`를 읽고 cutoff를 적용한다. |
| `src/finance_agent/runner.py` | CSV 기반 evidence, claims, metric_snapshots, domain_label/domain_signal을 만든다. |
| `src/jb_business_agent/finance_bridge.py` | Finance Agent packet을 읽어 은행/캐피탈/지주 fit에 연결한다. |
| `src/jb_business_agent/group_risk.py` | Finance bridge와 Risk Agent packet을 결합해 `group_financial_risk`를 만든다. |
| `scripts/check_finance_quality_30.py` | 30개 Finance 산출물 품질을 검사한다. |
| `scripts/check_jb_group_financial_risk_30.py` | Finance + Risk 기반 그룹 재무 리스크를 검사한다. |
| `scripts/check_jb_group_risk_final_ready_30.py` | 8개 그룹 리스크 KRI 전체 최종 readiness를 검사한다. |

Finance Intake 자체는 Risk Agent 데이터를 수집하지 않는다. 다만 Finance Intake가 만든 재무·상환능력·차입금 구조가 Finance Agent를 거쳐 JB Business의 `group_financial_risk`에 들어가고, 이때 Risk Agent의 감사의견, 정정공시, 내부통제, 자금조달 이벤트와 결합된다.

---

## 12. 품질검사 명령

```powershell
python -X utf8 .\scripts\check_finance_quality_30.py
```

정상 기대:

```text
[Finance Quality] company_count=30
OK: 30
```

그룹 재무 리스크까지 확인:

```powershell
python -X utf8 .\scripts\check_jb_group_financial_risk_30.py
python -X utf8 .\scripts\check_jb_group_risk_final_ready_30.py
```

현재 확인 결과는 Finance quality `OK` 30개, Group Financial Risk quality `OK` 30개, 8개 그룹 리스크 최종 readiness `OK` 240개다.

---

## 13. 문제 발생 시 확인 순서

| 증상 | 확인할 파일/명령 | 해석 |
|---|---|---|
| `DART_API_KEY 없음` | `.env`의 `DART_API_KEY` | 재무제표 수집 불가. 키 값은 GitHub에 올리지 않는다. |
| `corp_codes.csv에서 찾을 수 없습니다` | `src/data_intake/finance_intake/corp_codes.csv` | 종목코드 매핑 누락. corp_code를 보강해야 한다. |
| KIND 경고 수집 skip | `finance_intake_manifest.json`의 warning step | 필수 실패가 아니다. Chrome/Selenium optional 문제일 수 있다. |
| 주가 CSV 날짜가 부족 | `<회사명>_주식.csv`, `FINANCE_STOCK_START_DATE`, cutoff 환경변수 | start/cutoff 또는 기존 CSV 병합 문제를 확인한다. |
| 매출성장률이 분기 기준으로 왜곡 | `sales_growth_basis` | `ANNUAL_TO_PRIOR_ANNUAL`만 핵심 evidence로 사용한다. |
| R&D가 전부 NaN | `rnd.csv`, XML 연구개발 표 | 0으로 보정하지 말고 `rnd_missing_fields`로 유지한다. |
| 상환능력 지표가 비어 있음 | `repayment_capacity_missing_fields` | OCF, 총차입금, EBITDA, 이자비용 중 누락/0분모를 확인한다. |
| 만기 bucket 일부가 비어 있음 | `maturity_structure_missing_fields` | XML 주석 형식 차이. 1년 내 만기도래 fallback이 있는지 우선 확인한다. |

---

## 14. 제출/발표용 설명 문장

Finance Intake는 DART 정기보고서와 주가 데이터를 단순 수집하는 수준을 넘어, 전북은행·광주은행의 기업여신, JB우리캐피탈의 설비금융·리스, JB금융지주의 그룹 리스크 관제에 필요한 재무 안정성·상환능력·차입금 구조·주가 위험 데이터를 표준화한다. 30개 반도체 기업에 대해 2021년부터 최신 정기보고서까지 재무 데이터를 정리하고, 일별 주가 데이터는 변동성·Beta·MDD까지 확장했다. 후속 Finance Agent는 이 파일에서만 evidence를 생성하므로, LLM이 숫자를 추정하는 위험을 줄이고 Auditor가 같은 원천값으로 검증할 수 있다.
