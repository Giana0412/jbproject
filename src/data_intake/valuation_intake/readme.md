# Valuation Intake README

## 1. 목적

`valuation_intake`는 AlphaProve에서 가장 “투자 보고서다운” 산출물을 만드는 Valuation Agent의 원천 데이터 계층이다. DART 재무제표, 주가, 발행주식수, peer multiple, 208개 reference universe, market snapshot을 결합해 DCF/WACC/Peer/Football Field/Reverse DCF/Owner Earnings가 돌아갈 수 있는 정형 입력을 만든다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다. 심사위원에게 설명할 때는 아래 3개 공통 레이어를 먼저 제시하면 전체 구조가 명확해진다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다. `valuation_intake` 기준으로 legacy duplicate `sfa`를 제외한 30개 공식 기업의 valuation intake manifest가 존재하며, 대부분 2021-01부터 2025-09/10 또는 최신 보강일 기준까지 가격·재무·peer 데이터를 갖는다.

## 2. 현재 30개 기업 적용 범위

아래 표는 현재 official 30개 기업의 valuation intake manifest 기준이다. legacy duplicate `sfa`는 제외했다.

| 기업               | company_dir      | status   |   재무연도 |   가격행 | 가격기간              |   peer |   reference |   focus |   DART계정 |
|:-------------------|:-----------------|:---------|-----------:|---------:|:----------------------|-------:|------------:|--------:|-----------:|
| DB하이텍           | dbhitek          | OK       |          4 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| GST                | gst              | OK       |          4 |     1164 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| ISC                | isc              | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| LX세미콘           | lxsemicon        | OK       |          4 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| SFA반도체          | sfa_semicon      | OK       |          5 |     1320 | 2021-01-04~2026-05-27 |      5 |         208 |      40 |        765 |
| 가온칩스           | gaochips         | OK       |          3 |      824 | 2022-05-20~2025-09-30 |      5 |         208 |      40 |          0 |
| 네패스             | nepes            | OK       |          4 |     1097 | 2021-01-04~2025-06-30 |      5 |         208 |      40 |          0 |
| 넥스틴             | nextin           | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 덕산테코피아       | duksan           | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 동진쎄미켐         | dongjin_semichem | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 두산테스나         | doosan_tesna     | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 리노공업           | leeno            | OK       |          4 |     1153 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 미코               | mico             | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 솔브레인           | soulbrain        | OK       |          5 |     1318 | 2021-01-04~2026-05-27 |      5 |         208 |      40 |        771 |
| 어보브반도체       | abov             | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 에스티아이         | sti              | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 엘티씨             | ltc              | OK       |          3 |     1161 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 원익IPS            | wonik_ips        | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 원익머트리얼즈     | wonik_materials  | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 월덱스             | woldex           | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 유진테크           | eugene_tech      | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 이엔에프테크놀로지 | enf_tech         | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 제주반도체         | jeju_semicon     | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 코아시아           | coasia           | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 테스               | tes              | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 텔레칩스           | telechips        | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 티씨케이           | tck              | OK       |          5 |     1161 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 피에스케이         | psk              | OK       |          5 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 한미반도체         | hanmi            | OK       |          3 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 한솔케미칼         | hansol           | OK       |          3 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |

## 3. 수집 데이터

| 데이터 | 파일 예시 | 사용 목적 |
|---|---|---|
| raw DART accounts | `raw_dart_accounts.csv` | 계정 원문 보존, 전처리 추적 |
| normalized financials | `normalized_financials.csv` | DCF base year, revenue growth, margin, FCF, balance sheet 산출 |
| price history | `price_history.csv` | latest close, return, volatility, MDD, market cap, liquidity 계산 |
| share count | `share_count.csv` | 주당가치, market cap, WACC equity weight 계산 |
| peer input | `valuation_peer_input.csv` | PER/PBR/PSR/P/FCF/EV/Sales/EV/EBIT peer median/quantile 계산 |
| reference universe 208 | `valuation_reference_universe_208.csv` | 208개 반도체 비교군에서 valuation/credit proxy 위치 확인 |
| focus universe 40 | `valuation_reference_universe_focus.csv` | 더 가까운 peer group 비교 |
| assumptions | `valuation_assumptions.json` | WACC, terminal growth, projection years, tax rate 등 |
| market snapshot | `market_snapshot.csv/json` | 가격·유동성·변동성 보조 지표 |

## 4. 전처리 상세

1. **DART 계정 정규화**: 계정명이 회사별로 달라도 매출, 영업이익, 순이익, 자산, 부채, 자본, 현금, 영업현금흐름, CAPEX, FCF 필드로 통일한다.  
2. **재무연도 정렬**: 최신 가용 사업연도를 DCF base year로 사용하고, 최근 3년 평균 성장률/마진을 forecast assumption의 기본값으로 사용한다.  
3. **가격 history 절단**: 평가 기준일 이후 가격을 제거해 look-ahead bias를 방지한다.  
4. **발행주식수 정합성**: share count가 있으면 market cap과 implied price를 계산하고, 없으면 workbook/validation에서 경고를 남긴다.  
5. **peer multiple 계산**: live peer 5개는 현재 DART/가격 데이터를 기반으로 계산하고, 208개 universe는 proxy/percentile로 보조한다.  
6. **reference universe 연결**: 208개 feature matrix와 overlay candidate를 읽어 valuation proxy score, credit risk score, confidence를 valuation workbook에 연결한다.  
7. **품질진단**: 가격행 0, share count 결측, WACC 수학 불능, terminal growth ≥ WACC 같은 치명 조건을 validation JSON에 남긴다.

## 가치평가 핵심 산식

| 구분 | 산식/로직 | 해석 |
|---|---|---|
| Cost of Equity | `risk_free_rate + beta × market_risk_premium` | CAPM 기반 자기자본비용. 기본값은 무위험수익률 3.5%, 시장위험프리미엄 6.0%, beta 1.10을 사용하되 수집값이 있으면 대체 |
| After-tax Cost of Debt | `pre_tax_cost_of_debt × (1 - tax_rate)` | 세후 차입비용. 기본 pre-tax cost of debt 5.5%, tax rate 24% |
| WACC | `E/(D+E) × CoE + D/(D+E) × CoD_after_tax` | 주가·발행주식수로 시가총액을 구할 수 있으면 E에 market cap을 우선 사용, 없으면 장부자본으로 보수적 대체 |
| DCF revenue projection | `Revenue_t = Revenue_(t-1) × (1 + g_t)` | 최근 성장률과 terminal growth를 5년 동안 점진적으로 fade-in/fade-out |
| FCF | `Revenue × FCF margin` | 최근 3년 FCF margin을 기본으로 하되 극단값은 상·하한으로 clip |
| PV FCF | `FCF_t / (1 + WACC)^t` | 명시예측기간 현금흐름 현재가치 |
| Terminal Value | `FCF_n × (1 + g) / (WACC - g)` | Gordon Growth Model. WACC가 g보다 큰 경우만 유효 |
| Enterprise Value | `ΣPV(FCF) + PV(Terminal Value)` | 영업자산가치 |
| Equity Value | `Enterprise Value + Cash - Debt proxy` | 세부 차입금이 없을 때 총부채를 보수적 debt proxy로 사용 |
| Implied Price | `Equity Value / Shares Outstanding` | 주당 내재가치 |
| Upside/Downside | `Implied Price / Latest Close - 1` | 현재 주가 대비 가치 괴리율 |
| P/S | `Market Cap / Revenue` | 반도체 딥테크에서 이익 변동성이 큰 기업까지 비교하기 위한 보조 multiple |
| Peer percentile | `target metric`을 peer distribution 안에서 분위수화 | 높은/낮은 값이 좋은지에 따라 방향성을 반대로 적용 |

## 5. valuation workbook 시트 구조

네패스 workbook 기준으로 확인되는 대표 시트 구조는 아래와 같다. 회사별 workbook은 동일한 설계를 따른다.

| 시트                   | 용도                                    |
|:-----------------------|:----------------------------------------|
| 30_발표용_원페이지     | 원천/전처리/모델/대시보드/발표용 산출물 |
| 00_대시보드            | 원천/전처리/모델/대시보드/발표용 산출물 |
| 01_사용안내            | 원천/전처리/모델/대시보드/발표용 산출물 |
| 02_출처맵              | 원천/전처리/모델/대시보드/발표용 산출물 |
| 03_원천_DART           | 원천/전처리/모델/대시보드/발표용 산출물 |
| 04_주가_데이터         | 원천/전처리/모델/대시보드/발표용 산출물 |
| 05_정규재무제표        | 원천/전처리/모델/대시보드/발표용 산출물 |
| 06_핵심비율            | 원천/전처리/모델/대시보드/발표용 산출물 |
| 07_WACC                | 원천/전처리/모델/대시보드/발표용 산출물 |
| 08_FCF_추정            | 원천/전처리/모델/대시보드/발표용 산출물 |
| 09_DCF_가치평가        | 원천/전처리/모델/대시보드/발표용 산출물 |
| 10_피어비교            | 원천/전처리/모델/대시보드/발표용 산출물 |
| 11_ML_보조판단         | 원천/전처리/모델/대시보드/발표용 산출물 |
| 12_민감도              | 원천/전처리/모델/대시보드/발표용 산출물 |
| 13_검증체크            | 원천/전처리/모델/대시보드/발표용 산출물 |
| 14_대시보드_JSON       | 원천/전처리/모델/대시보드/발표용 산출물 |
| 15_감사추적            | 원천/전처리/모델/대시보드/발표용 산출물 |
| 16_모델링_설계         | 원천/전처리/모델/대시보드/발표용 산출물 |
| 17_투자자요약          | 원천/전처리/모델/대시보드/발표용 산출물 |
| 18_밸류에이션_유니버스 | 원천/전처리/모델/대시보드/발표용 산출물 |
| 19_가치평가_브릿지     | 원천/전처리/모델/대시보드/발표용 산출물 |
| 20_시나리오_요약       | 원천/전처리/모델/대시보드/발표용 산출물 |
| 21_품질_커버리지       | 원천/전처리/모델/대시보드/발표용 산출물 |
| 22_종합가치평가        | 원천/전처리/모델/대시보드/발표용 산출물 |
| 23_가치범위표          | 원천/전처리/모델/대시보드/발표용 산출물 |
| 24_역산DCF             | 원천/전처리/모델/대시보드/발표용 산출물 |
| 25_데이터수집현황      | 원천/전처리/모델/대시보드/발표용 산출물 |
| 26_투자판단_요약       | 원천/전처리/모델/대시보드/발표용 산출물 |
| 27_데이터보강_내역     | 원천/전처리/모델/대시보드/발표용 산출물 |
| 28_대시보드_연동키     | 원천/전처리/모델/대시보드/발표용 산출물 |
| 29_시장위치_맵         | 원천/전처리/모델/대시보드/발표용 산출물 |
| 99_표시개선_점검       | 원천/전처리/모델/대시보드/발표용 산출물 |

## 6. 산출물

```text
data/반도체/<회사명>/valuation/intake/valuation_intake_manifest.json
data/반도체/<회사명>/valuation/intake/normalized_financials.csv
data/반도체/<회사명>/valuation/intake/price_history.csv
data/반도체/<회사명>/valuation/intake/share_count.csv
data/반도체/<회사명>/valuation/intake/valuation_peer_input.csv
data/반도체/<회사명>/valuation/<company_dir>_valuation_workbook.xlsx
data/반도체/<회사명>/valuation/<company_dir>_valuation_metrics.json
data/반도체/<회사명>/valuation/<company_dir>_dashboard_payload.json
data/반도체/<회사명>/valuation/<company_dir>_valuation_validation.json
data/반도체/<회사명>/valuation/<company_dir>_valuation_report.md
```

## 7. 포인트

- Valuation Intake는 단순 숫자 수집이 아니라 **DCF를 실제로 돌릴 수 있는 데이터 모델**을 만든다.
- 30개 기업 전체에 적용되어 발표용 5개 기업에만 최적화된 구조가 아니다.
- 208개 reference universe와 live peer 5개를 함께 써서 “상대가치 + 내재가치 + ML 보조점검”을 동시에 수행한다.
