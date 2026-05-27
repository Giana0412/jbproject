# Finance Intake README

## 1. 목적

`finance_intake`는 DART 기반 재무제표와 주가·발행주식수·투자경고 데이터를 회사별 표준 CSV로 정리해 Finance Agent, Valuation Agent, Auditor가 같은 숫자를 보도록 만드는 단계다. 핵심은 “LLM이 재무 수치를 기억으로 말하는 구조”가 아니라, **회사별 재무 CSV와 주식 CSV를 먼저 만들고 이후 에이전트는 그 파일을 읽는 구조**로 고정하는 것이다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다. 심사위원에게 설명할 때는 아래 3개 공통 레이어를 먼저 제시하면 전체 구조가 명확해진다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다. `valuation_intake` 기준으로 legacy duplicate `sfa`를 제외한 30개 공식 기업의 valuation intake manifest가 존재하며, 대부분 2021-01부터 2025-09/10 또는 최신 보강일 기준까지 가격·재무·peer 데이터를 갖는다.

## 2. 수집 데이터와 기간

| 데이터 | 대표 원천 | 기본 범위 | 사용 목적 |
|---|---|---|---|
| 정기 재무제표 계정 | DART API, 로컬 보강 CSV | 최근 3~5개년 | 매출, 영업이익, 순이익, 자산, 부채, 자본, 현금, 영업현금흐름, CAPEX, FCF 계산 |
| 주가/거래 데이터 | KRX/주가 provider, 로컬 CSV fallback | 2021년 이후 일별 또는 평가 기준월까지 | 수익률, MDD, 거래량, 이동평균, 변동성, valuation market cap 계산 |
| 발행주식수 | DART/공시, share count CSV | 사업보고서/분기보고서 기준 snapshot | 시가총액, 주당 가치, WACC equity weight 산정 |
| 투자경고/관리종목 | warning CSV | 최신 공통 파일 | Auditor에서 위험 flag로 확인 |
| VKOSPI/시장 변동성 | 로컬/공통 CSV | 연도별/월별 평균 | 개별 기업 주가 해석에 시장 변동성 문맥 부여 |

## 3. 전처리 상세

1. **회사 식별자 통합**: `company.yaml`의 `company_dir`, 한국어 회사명, ticker, DART corp_code를 연결한다. 같은 회사가 영문 slug와 한국어 폴더를 동시에 가질 수 있으므로 `_company_common`을 기준으로 정리한다.  
2. **계정명 표준화**: DART 계정은 회사·연도별로 이름이 다르게 들어오므로 `revenue`, `operating_profit`, `net_income`, `total_assets`, `liabilities`, `equity`, `cash`, `operating_cash_flow`, `capex`, `fcf` 중심의 표준 필드로 변환한다.  
3. **연도 정렬과 최신행 선택**: 연도 컬럼을 숫자로 변환하고 최신 사업연도 기준 행을 별도로 식별한다. Valuation에서는 최신 행을 DCF base year로 사용한다.  
4. **비율 지표 생성**: `debt_ratio = liabilities / equity`, `op_margin = operating_profit / revenue`, `roe = net_income / equity`, `fcf_margin = fcf / revenue`처럼 해석 가능한 지표를 추가한다.  
5. **주가 결측 처리**: 가격 데이터가 비어 있으면 무근거 숫자를 만들지 않고 status를 warning으로 남긴다. 단, market/valuation 쪽에 이미 생성된 가격 summary가 있으면 그 파일을 우선 재사용한다.  
6. **Auditor-safe evidence 연결**: Finance Agent가 사용할 claim은 `evidence_id`를 부여할 수 있도록 CSV 파일명, metric, period, value, unit을 함께 남긴다.

## 4. 산출물

```text
data/반도체/<회사명>/finance/intake/finance_intake_manifest.json
data/반도체/<회사명>/finance/<회사명>_재무.csv
data/반도체/<회사명>/finance/<회사명>_주식.csv
```

## 5. 품질 검증 기준

| 검증 항목 | 통과 기준 |
|---|---|
| 회사 식별자 | ticker 또는 corp_code 중 최소 1개 이상 확인 |
| 재무 기간 | 최근 3개년 이상이면 기본 분석 가능, 5개년이면 추세 분석 우수 |
| 숫자 단위 | 원/천원/백만원 혼동 방지를 위해 동일 파일 내 단위 통일 |
| 가격 데이터 | 평가 기준일 이전 데이터만 사용해 look-ahead 방지 |
| 결측 처리 | 결측은 `확인 제한` 또는 manifest warning으로 남기고 임의 대체 금지 |

## 6. 포인트

- Finance Intake는 “재무제표 수집”이 아니라 **모든 에이전트가 같은 재무 숫자를 보도록 만드는 근거 계층**이다.
- 이후 Valuation의 DCF/WACC, Auditor의 수치 검증, Chair의 재무 요약이 모두 이 intake를 통해 연결된다.
- 단위·기간·회사 식별자 오류를 줄이는 장치가 있으므로 LLM 환각을 구조적으로 줄인다.
