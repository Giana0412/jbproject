# Macro Intake README

## 1. 목적

`macro_intake`는 금리·환율·반도체 경기·원자재/공급망 변수를 회사별 투자 판단에 연결할 수 있도록 정리하는 단계다. Macro Agent는 개별 기업 실적을 직접 예측하기보다, **기업 분석의 배경 환경과 위험 보정 계수**를 제공한다.

이번 단계에서 **TAM/SAM/SOM 시장 규모 데이터**를 추가로 수집·정제하여 반도체 업종 전체 시장 대비 개별 기업의 위치를 정량화한다.

---

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

---

## 2. 수집 데이터

| 데이터 | 대표 원천/경로 | 활용 |
|---|---|---|
| 금리/환율 | ECOS/FRED/OECD 또는 로컬 fallback | WACC, discount rate, 수출기업 환율 민감도 |
| 반도체 cycle | `_sector_common/macro`, `_sector_common/market/semiconductor_cycle_*` | 업황 회복/둔화 문맥 |
| 소재/공급망 | material collector, worldmonitor fallback | 희소가스/소재/장비 supply risk |
| company macro sensitivity | `company_macro_sensitivity_template.csv`, external sensitivity | 회사별 민감도 차등 적용 |
| market indices | 시장/섹터 지수 | 개별 주가와 시장 전체 방향 분리 |
| **반도체 업황 지표** | yfinance, FRED, ECOS, OECD | 반도체 섹터 경기 직접 측정 ← **2026-06-08 추가** |
| **TAM** | WSTS/SIA 공개 보도자료 (수동 CSV) | 글로벌 반도체 전체 시장 규모 (2021~2026) |
| **SAM** | WSTS 세그먼트별 수치, SEMI 장비 통계 (수동 CSV) | 세그먼트별 시장 규모 (로직/메모리/장비 등) |
| **SOM** | DART API (자동 수집) | 30개 기업 분기별 매출·영업이익·순이익 |

---

## 2-1. 반도체 업황 지표 (2026-06-08 추가)

`runner.py`에 반도체 업황을 직접 측정하는 지표를 추가했다. 기존 거시지표 수집 흐름에 통합되어 별도 실행 없이 `macro_일별` / `macro_월별` CSV에 자동으로 포함된다.

### 추가된 일별 지표 (`ext_daily_list`)

| 컬럼명 | 티커 | 의미 |
|---|---|---|
| `엔비디아` | NVDA | AI 반도체 수요 최전선 |
| `TSMC` | TSM | 파운드리 수요 선행 지표 |
| `AppliedMaterials` | AMAT | 반도체 장비 투자 사이클 |
| `ASML` | ASML | 노광장비 독점 — 선단 공정 투자 선행 |
| `삼성전자` | 005930.KS | 국내 메모리 업황 대표 |
| `SK하이닉스` | 000660.KS | DRAM/HBM 직결 지표 |
| `SOXX_ETF` | SOXX | SOX 지수 추종 ETF |

### 추가된 일별 파생 지표

| 컬럼명 | 계산 | 의미 |
|---|---|---|
| `반도체장비주_평균` | (AMAT + ASML) / 2 | 장비 투자 사이클 종합 |
| `HBM_수혜주_평균` | (SK하이닉스 + 엔비디아) / 2 | HBM 수요 강도 |

### 추가된 월별 지표 (`ext_monthly_list`)

| 컬럼명 | Series ID | 의미 |
|---|---|---|
| `미국_반도체생산지수` | FRED IPG3344S | 미국 반도체 직접 생산량 |
| `미국_반도체PPI` | FRED PCU334413334413 | 반도체 생산자물가 — 가격 사이클 |
| `OECD_CLI_중국` | OECD CHN | 중국 경기선행지수 — 최대 소비국 수요 |

### 추가된 월별 지표 (`monthly_list`, ECOS)

| 컬럼명 | stat_code / item_code | 의미 |
|---|---|---|
| `반도체_수출금액지수` | 403Y001 / 30911AA | 한국 반도체 수출 동향 |

> ℹ️ 기존 `008Y001 / C260` 코드는 ECOS에서 데이터 없음 확인 → `403Y001 / 30911AA`로 교체

### 실행 방법

```powershell
# team-a 루트에서 실행
$env:PYTHONPATH="C:\Users\smile\team-a\src"
.venv\Scripts\python.exe -m data_intake.macro_intake.runner

# 오늘 이미 실행한 경우 강제 재실행
$env:PYTHONPATH="C:\Users\smile\team-a\src"
$env:MACRO_FORCE_REFRESH="1"
.venv\Scripts\python.exe -m data_intake.macro_intake.runner
```

### 저장 위치

```
data/_global_common/macro/macro_일별_YYYYMMDD.csv   ← 반도체 종목 + 파생 지표 포함
data/_global_common/macro/macro_월별_YYYYMMDD.csv   ← 반도체생산지수, PPI, 수출금액지수, 중국CLI 포함
data/_global_common/macro/macro_공통_YYYYMMDD.csv
```

---

## 3. TAM/SAM/SOM 정의

| 레벨 | 정의 | 예시 (2024) |
|---|---|---|
| **TAM** (Total Addressable Market) | 글로벌 반도체 전체 시장 | $611.2B (WSTS) |
| **SAM** (Serviceable Addressable Market) | 기업이 속한 세그먼트 시장 | 로직 $240B, 장비 $113B |
| **SOM** (Serviceable Obtainable Market) | 기업의 실제 매출 | DB하이텍 $1.4B (TAM 대비 0.24%) |

TAM 대비 SOM 점유율 추이를 통해 시장 성장 대비 기업의 상대적 위치 변화를 파악한다.

---

## 4. TAM/SAM/SOM 수집 스크립트

**위치: `data/반도체/_sector_common/scripts/`**

| 스크립트 | 역할 | 실행 방법 |
|---|---|---|
| `crawl_tam_sam.py` | TAM/SAM 수집 (글로벌 수동CSV + KOSIS/KSIA 자동) | 단독 또는 pipeline 통해 실행 |
| `crawl_som_dart.py` | SOM 수집 (DART API → 30개 기업 분기 매출) | DART_API_KEY 필요 (.env) |
| `preprocess_market_size.py` | TAM/SAM/SOM 정제 + 통합 요약 생성 | 단독 또는 pipeline 통해 실행 |
| `run_market_size_pipeline.py` | 위 3개를 순서대로 실행하는 통합 실행기 | `python run_market_size_pipeline.py` |

### 실행 방법

```powershell
# 전체 실행 (.env의 DART_API_KEY 자동 사용)
python run_market_size_pipeline.py

# TAM/SAM만 (DART 키 없이)
python run_market_size_pipeline.py --skip-som

# SOM만 특정 기업
python run_market_size_pipeline.py --only-som --only dbhitek hanmi

# 경로 확인만
python run_market_size_pipeline.py --dry-run
```

### 필요 환경변수 (.env)

```
DART_API_KEY=발급받은키   # https://opendart.fss.or.kr 무료 발급
```

---

## 5. TAM/SAM/SOM 산출물

**`_sector_common/macro/` 에 저장:**

| 파일 | 내용 |
|---|---|
| `tam_global_manual.csv` | 글로벌 TAM 수동 입력 (WSTS 기준, 직접 편집 가능) |
| `sam_global_manual.csv` | 글로벌 SAM 수동 입력 (세그먼트별, 직접 편집 가능) |
| `tam_raw_YYYYMMDD.csv` | TAM 수집 결과 (6행, 2021~2026) |
| `sam_raw_YYYYMMDD.csv` | SAM 수집 결과 (24행, 연도×세그먼트) |
| `som_raw_YYYYMMDD.csv` | SOM 전체 통합 (600행, 30개 기업 × 20분기) |
| `market_size_summary_YYYYMMDD.csv` | TAM+SAM+SOM 통합 요약 + 점유율 계산 |
| `market_size_summary_YYYYMMDD.json` | 위와 동일, JSON 형식 |

**`<회사명>/macro/intake/` 에 저장:**

| 파일 | 내용 |
|---|---|
| `som_intake_YYYYMMDD.csv` | 기업별 분기 매출·영업이익·순이익 (DART 기준) |

### som_intake 컬럼 설명

| 컬럼 | 설명 |
|---|---|
| `revenue_krw_mil` | 매출액 (백만원) |
| `revenue_usd_mil` | 매출액 (백만달러, 연도별 환율 적용) |
| `op_income_krw_mil` | 영업이익 (백만원) |
| `net_income_krw_mil` | 당기순이익 (백만원) |
| `krw_usd_rate` | 적용 환율 (연도별 평균) |
| `quarter` | Q1=1분기, Q2=반기, Q3=3분기, Q4=연간(누적) |

> ⚠️ Q4는 DART 사업보고서 기준으로 **연간 누적값**이다. 연간 집계 시 Q4만 사용하거나 분기 차분 처리 필요.

---

## 6. 전처리 상세

1. **날짜/빈도 정규화**: 일별·월별·분기별 데이터가 섞이므로 월말 기준으로 맞추고 최신 가용값을 표시한다.
2. **지표 방향성 표준화**: 금리 상승, 환율 상승, cycle 개선처럼 지표마다 투자 영향 방향이 다르므로 신호 방향을 명시한다.
3. **회사별 민감도 매핑**: 소재/장비/팹리스/OSAT 등 반도체 세부 분야별로 환율·금리·cycle 민감도가 다를 수 있어 sensitivity template로 보정한다.
4. **fallback 기록**: API 실패 시 로컬 CSV를 사용하되, manifest에 source와 error를 남긴다.
5. **보조 맥락 원칙**: Macro 단독으로 승인/부결을 강하게 결론 내리지 않고, Finance/Valuation/Market 해석의 배경으로 사용한다.
6. **단위 통일**: 원화(백만원) → USD(백만달러) 변환 시 연도별 평균 환율 적용.

---

## 7. 기존 산출물 (macro agent)

```text
data/반도체/<회사명>/macro/intake/macro_intake_manifest.json
data/반도체/<회사명>/macro/<company_dir>_macro.json
data/반도체/<회사명>/macro/<company_dir>_macro_agent_packet.json
data/반도체/<회사명>/macro/macro_signal_YYYYMMDD.csv
data/반도체/<회사명>/macro/macro_signal_YYYYMMDD.json
data/반도체/<회사명>/macro/macro_report_YYYYMMDD.md
```

---

## 8. 평가 지표

| 축 | 예시 지표 | 판단 방식 |
|---|---|---|
| rates/FX | 기준금리, 시장금리, 원/달러 | 할인율·수출채산성·자금조달 부담 |
| semiconductor cycle | 업황 proxy, cycle score | 개별 기업 매출/수주 해석 배경 |
| supply chain | 소재/장비 제약, 정책/관세 | 생산 차질·원가 상승 리스크 |
| market regime | 지수 수익률, 변동성 | Market Agent 결과의 외부 환경 보정 |
| **반도체 업황 직접 지표** | 종목 주가, 생산지수, PPI, 수출금액지수 | 섹터 경기 직접 측정 ← **2026-06-08 추가** |
| **TAM/SAM/SOM** | 시장 규모, 기업 점유율, 연도별 추이 | 시장 성장 대비 기업 상대적 위치 파악 |

---

## 9. 포인트

- Macro는 회사 데이터를 대체하지 않고 **개별 기업 신호를 과대해석하지 않도록 보정**한다.
- 공급망/금리/환율/업황이 각 에이전트의 판단과 충돌할 때 Chair가 "왜 지금 보수적이어야 하는지" 설명할 수 있다.
- TAM/SAM 대비 SOM 점유율이 시장 성장률보다 낮아지는 기업은 경쟁력 약화 신호로 해석한다.
- 반도체 업황 직접 지표(엔비디아·TSMC·SK하이닉스 주가, 반도체 생산지수, 수출금액지수)는 업황 사이클의 현재 위치를 빠르게 파악하는 데 활용한다.

---

## 변경 이력

| 날짜 | 변경 내용 |
|---|---|
| 2026-06-08 | `runner.py`에 반도체 업황 직접 지표 추가 (종목 7개, 월별 3개, ECOS 수출금액지수, 파생 지표 2개) |