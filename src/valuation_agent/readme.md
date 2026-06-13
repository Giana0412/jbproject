# Valuation Agent README

## 1. 역할

Valuation Agent는 DCF, WACC, Peer Multiples, Football Field, Reverse DCF, Owner Earnings, EPV/Graham 보조지표, 208개 reference universe ML overlay를 결합해 기업의 내재가치와 상대가치를 평가한다. 단순히 “비싸다/싸다”가 아니라, **현재 주가가 어떤 성장률·마진·할인율을 이미 반영하고 있는지**를 설명하는 것이 핵심이다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다. 심사위원에게 설명할 때는 아래 3개 공통 레이어를 먼저 제시하면 전체 구조가 명확해진다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다. `valuation_intake` 기준으로 legacy duplicate `sfa`를 제외한 30개 공식 기업의 valuation intake manifest가 존재하며, 대부분 2021-01부터 2025-09/10 또는 최신 보강일 기준까지 가격·재무·peer 데이터를 갖는다.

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

## 2. 입력

```text
data/반도체/<회사명>/valuation/intake/normalized_financials.csv
data/반도체/<회사명>/valuation/intake/price_history.csv
data/반도체/<회사명>/valuation/intake/share_count.csv
data/반도체/<회사명>/valuation/intake/valuation_peer_input.csv
data/반도체/<회사명>/valuation/intake/valuation_assumptions.json
data/반도체/<회사명>/valuation/intake/valuation_reference_universe_208.csv
data/반도체/<회사명>/valuation/intake/valuation_reference_universe_summary.json
```

## 3. 분석 과정

1. **WACC 산정**: CAPM 기반 자기자본비용, 세후 차입비용, market cap/book equity를 이용한 자본구조 가중치를 계산한다.  
2. **5년 DCF projection**: 최근 성장률·OP margin·FCF margin을 기반으로 5년 명시예측기간을 만들고 terminal growth로 수렴시킨다.  
3. **DCF 내재가치**: PV FCF + PV terminal value로 enterprise value를 구하고 cash/debt proxy를 반영해 equity value와 implied price를 계산한다.  
4. **Peer multiples**: PER, PBR, P/S, P/FCF, EV/Sales, EV/EBIT를 peer median/quantile로 계산한다. 이익이 불안정한 딥테크 기업은 P/S와 EV/Sales가 특히 중요하다.  
5. **Football Field**: DCF, PER, PBR, P/S, EV/Sales 등 여러 방법의 low/base/high 범위를 한 표에 정리한다.  
6. **Reverse DCF**: 현재 시가총액이 정당화되려면 terminal growth 또는 margin이 어느 정도여야 하는지 역산한다.  
7. **Owner Earnings/EPV**: FCF가 왜곡되는 기업을 위해 보수적 이익/현금흐름 관점으로 교차검증한다.  
8. **ML overlay**: 208개 reference universe의 valuation proxy와 credit risk proxy를 연결해 DCF 단일값 의존을 줄인다.  
9. **Scorecard**: DCF 25%, Peer P/S 15%, 품질 ML 15%, 208개 Universe 10%, advanced valuation 20%, 유동성/리스크 10%, 데이터 검증 5%를 결합한 valuation scorecard를 생성한다.

## 4. Workbook 구성

Valuation Agent는 심사위원이 바로 열어볼 수 있는 Excel workbook을 만든다. 핵심 구조는 다음과 같다.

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

## 5. 산출물

```text
data/반도체/<회사명>/valuation/<company_dir>_valuation_workbook.xlsx
data/반도체/<회사명>/valuation/<company_dir>_valuation_metrics.json
data/반도체/<회사명>/valuation/<company_dir>_dashboard_payload.json
data/반도체/<회사명>/valuation/<company_dir>_valuation_validation.json
data/반도체/<회사명>/valuation/<company_dir>_valuation_report.md
```

## 6. 포인트

- Valuation Agent는 결과 보고서뿐 아니라 **검산 가능한 Excel workbook**을 생성한다.
- DCF 하나만 믿지 않고 peer multiple, football field, reverse DCF, owner earnings, ML overlay로 교차검증한다.
- 개인투자자 관점에서는 “목표주가 하나”보다 “어떤 가정이 현재 주가를 설명하는가”를 보여주는 것이 더 신뢰도 높다.


## JB Screening Prompt/Label Policy Patch 2026-06-10

- `prompts.py`를 추가하여 Finance/Risk 등 다른 specialist agent와 동일한 구조의 `SYSTEM_PROMPT`, JSON schema, user prompt template을 제공한다.
- Valuation Agent는 PER/PBR/EV·EBITDA, peer multiple, dilution/overhang, valuation impact, fair value range, exit feasibility를 해석한다.
- 최종 승인/조건부 승인/유보/부결을 직접 결정하지 않고 `domain_label`, `domain_signal`, `decision_candidate`만 제공한다.
- 주식추천형 표현(매수/보유/매도, BUY/HOLD/SELL, 투자의견, 목표가)은 금지한다.
- loader는 `valuation_peer_multiples_summary.json`, `valuation_dilution.json`, `valuation_fair_value_range.json`, `valuation_impact.json`을 정규화해 runner/dashboard/scorecard가 같은 키로 읽도록 한다.
