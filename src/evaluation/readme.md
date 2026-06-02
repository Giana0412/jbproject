# Evaluation README

## 1. 역할 요약

`src/evaluation`은 AlphaProve가 만든 투자 판단이 실제로 의미 있는 신호인지 검증하기 위한 **성과평가·백테스트·시점통제 모듈**입니다. 일반적인 “결과가 좋아 보이는지” 확인하는 수준이 아니라, 평가 시점 이후 데이터를 미리 본 오류를 줄이고, 6개 전문 에이전트의 신호를 동일한 기준으로 정규화한 뒤, Dynamic Model Averaging(DMA) 기반 종합 신호와 실제 다음 기간 수익률을 비교하는 구조입니다.

평가 모듈의 핵심 질문은 다음 4가지입니다.

| 질문 | Evaluation에서 확인하는 방식 |
|---|---|
| 이 판단이 특정 월 기준으로 재현 가능한가? | `as_of_date`를 기준으로 데이터 컷오프 환경변수 주입 |
| 에이전트별 판단을 같은 척도로 비교할 수 있는가? | Finance, Market, Tech, Valuation, Issue, Macro를 `[-1, 1]` 신호로 변환 |
| 고정 가중치가 아니라 성과 기반 가중치로 종합할 수 있는가? | Auditor의 `compute_dma_weights()`를 사용한 DMA posterior weight 적용 |
| 최종 판단이 단순 모멘텀이나 전체 균등 기준선보다 유의미한가? | 월별/일별 `signal_df` 생성 후 Top/Bottom 포트폴리오와 benchmark 비교 |

---

## 2. 폴더 내 파일 구성

```text
src/evaluation/
  __init__.py
  cutoff_env.py
  cutoff_data_auditor.py
  pipeline_executor.py
  monthly_eval.py
  monthly_signal_export.py
  signal_df_exporter.py
  daily_eval.py
  history_runner.py
  readme.md
```

| 파일 | 주요 역할 | 심사 포인트 |
|---|---|---|
| `cutoff_env.py` | 월별·일별 평가 기준일을 각 에이전트 환경변수로 주입 | 미래 데이터 누수 방지의 출발점 |
| `cutoff_data_auditor.py` | 실행 후 산출물 파일의 날짜 컬럼을 스캔하여 기준일 이후 데이터가 섞였는지 검사 | 백테스트 신뢰성 검증 장치 |
| `pipeline_executor.py` | 실제 `main.py <agent>` 파이프라인을 평가 기준일별로 반복 실행 | 실험 자동화·재현성 확보 |
| `monthly_eval.py` | 월말 기준 snapshot 생성, history 저장, Chair replay, 월별 signal CSV 생성 | 월별 평가의 기본 엔진 |
| `monthly_signal_export.py` | Google Sheets Chair replay 없이 local snapshot만으로 빠른 월별 signal_df 생성 | 빠른 실험·비교용 mini-chair |
| `signal_df_exporter.py` | 실제 파이프라인 실행 결과를 `signal_df_monthly_all_*.csv/xlsx`로 통합 | 성능평가 입력 데이터 표준화 |
| `daily_eval.py` | 일별 기준 valuation workbook, market/finance/macro/issue 파일을 보강하여 daily snapshot 생성 | 월별 평가를 일별 검증으로 확장 가능 |
| `history_runner.py` | 과거 agent snapshot/history 기반 평가 실행 보조 | Google Sheets/local history replay 연결 |

---

## 3. 평가 대상과 데이터 범위

현재 프로젝트의 기본 성능평가 대상은 **반도체 30개 기업 universe**입니다. 일반적인 5개 샘플 기업만 보는 것이 아니라, 평가용 universe CSV를 기준으로 포함 대상 기업을 고정한 뒤 동일한 기간·동일한 규칙으로 평가합니다.

대표 universe 입력 경로는 다음과 같습니다.

```text
data/반도체/_sector_common/universe/universe_30_semiconductor_20260514.csv
```

평가 CSV는 다음 컬럼 변형을 유연하게 인식합니다.

| 목적 | 인식 컬럼 예시 |
|---|---|
| 기업명 | `company_name`, `company`, `name`, `corp_name`, `종목명` |
| 폴더명 | `company_dir`, `slug`, `ticker_slug`, `folder`, `폴더명` |
| 종목코드 | `stock_code`, `ticker`, `code`, `종목코드` |
| 평가 포함 여부 | `include_in_evaluation` |
| 분야 | `field`, `sector_field`, `industry_field` |

종목코드는 숫자만 추출해 6자리로 보정합니다. 예를 들어 `33640`, `033640.0`, `033640`은 모두 `033640`으로 정규화됩니다.

---

## 4. 평가 파이프라인 전체 흐름

```mermaid
flowchart TD
    A[Universe CSV<br/>30개 반도체 기업] --> B[평가 기간 생성<br/>월말 또는 일별 as_of_date]
    B --> C[cutoff_env.py<br/>에이전트별 기준일 환경변수 주입]
    C --> D[6개 에이전트 실행 또는 snapshot 생성]
    D --> E[Finance / Market / Tech / Valuation / Issue / Macro packets]
    E --> F[Auditor DMA<br/>agent signal -> posterior weight]
    F --> G[weighted_signal 생성]
    G --> H[signal_df CSV/XLSX export]
    H --> I[Top/Bottom 포트폴리오 백테스트]
    I --> J[DMA 모멘텀 vs 단순 모멘텀 vs 전체 균등 기준선 비교]
```

평가 모듈은 크게 두 가지 실행 모드를 지원합니다.

| 모드 | 설명 | 사용 상황 |
|---|---|---|
| Real pipeline mode | 실제 `main.py finance/market/.../chair`를 기준일별로 실행하고 결과를 복사 | 최종 검증, 제출용 실험 |
| Snapshot export mode | 이미 생성된 로컬 산출물을 읽어 monthly signal CSV를 빠르게 생성 | 반복 실험, 지표 튜닝, 빠른 비교 |

---

## 5. No-Look-Ahead 기준일 통제

성과평가에서 가장 중요한 것은 **평가 기준일 이후 데이터를 보지 않는 것**입니다. `cutoff_env.py`는 월별 평가 기준일을 각 에이전트에 맞는 환경변수로 변환합니다.

예를 들어 `2025-08` 월별 평가는 다음 기준으로 처리됩니다.

| 구분 | 적용 방식 |
|---|---|
| 기준일 | `2025-08-31` |
| Market 가격·거래량 | `2025-08-31` 이하 데이터만 사용 |
| Issue 뉴스·이슈 | `2025-08-31` 이하 데이터만 사용 |
| Macro 지표 | `2025-08-31` 이하 데이터만 사용 |
| Valuation 주가·발행주식수 | `2025-08-31` 이하 데이터만 사용 |
| Finance 재무제표 | 연도 단위 데이터의 공시 지연을 고려하여 기본적으로 전년도 재무연도까지 사용 |
| Tech | 특허·기술 데이터의 날짜 정합성이 복잡하므로 기본 cutoff audit에서는 보수적으로 제외하고 별도 기술 검증 자료로 보완 |

`cutoff_env.py`가 주입하는 대표 환경변수는 다음과 같습니다.

```text
ALPHAPROVE_DATA_CUTOFF_DATE
ALPHAPROVE_AS_OF_DATE
FINANCE_AS_OF_DATE
FINANCE_CUTOFF_YEAR
FINANCE_STOCK_CUTOFF_DATE
MARKET_START_DATE
MARKET_AS_OF_DATE
MARKET_END_DATE
ISSUE_START_DATE
ISSUE_AS_OF_DATE
ISSUE_END_DATE
MACRO_START_DATE
MACRO_AS_OF_DATE
MACRO_END_DATE
MACRO_CUTOFF_DATE
VALUATION_AS_OF_DATE
VALUATION_CUTOFF_YEAR
VALUATION_PRICE_CUTOFF_DATE
VALUATION_END_DATE
```

이 구조는 “2026년에 수집한 전체 파일을 사용하더라도, 2025년 8월 평가에서는 2025년 8월 말까지 공개되었을 법한 행만 사용한다”는 실험 원칙을 코드로 강제합니다.

---

## 6. Cutoff Data Auditor

`cutoff_data_auditor.py`는 실행 후 산출물에 미래 데이터가 섞였는지 파일 단위로 검사합니다. CSV, XLSX, XLSM, XLS 파일을 읽고 날짜 컬럼을 자동 탐지합니다.

인식하는 날짜 컬럼 후보는 다음과 같습니다.

```text
date, 일자, 기준일, 거래일, 날짜, datetime, timestamp,
published_at, pubDate, 공시일, 보도일, 작성일,
fiscal_date, period_end, 결산일, year, 년도
```

검사 결과는 다음 항목으로 요약됩니다.

| 항목 | 의미 |
|---|---|
| `files_checked` | 검사 대상 파일 수 |
| `files_existing` | 실제 존재한 파일 수 |
| `cutoff_violations` | 기준일 이후 행이 발견된 파일 수 |
| `status` | 위반이 없으면 `PASS`, 있으면 `FAIL` |
| `rows_after_cutoff` | 기준일 이후 데이터 행 수 |
| `min_date`, `max_date` | 파일 내부 날짜 범위 |

출력 예시는 다음과 같습니다.

```text
cutoff_source_audit.json
```

이 파일은 성능평가 결과가 단순히 수익률만 보여주는 것이 아니라, **미래 데이터 누수 여부까지 함께 검증했다**는 증거가 됩니다.

---

## 7. 에이전트 신호 표준화

각 에이전트는 서로 다른 형태의 결과를 냅니다. Finance는 재무비율, Market은 수익률·변동성, Tech는 기술/IP 점수, Valuation은 적정가치·peer multiple, Issue는 뉴스 감성, Macro는 거시 점수입니다. Evaluation은 이를 모두 `[-1, 1]` 범위의 신호로 변환합니다.

```text
+1에 가까움  = 승인/긍정 방향
 0에 가까움  = 중립/유보·보완요청 방향
-1에 가까움  = 부결/부정 방향
```

### 7.1 Finance signal

Finance signal은 성장성, 수익성, 안정성, 현금흐름, 가격 리스크를 함께 봅니다.

| 지표 | 우호 처리 | 비우호 처리 |
|---|---|---|
| 매출성장률 | 15% 이상이면 가산 | 0% 미만이면 감산 |
| 영업이익률 | 10% 이상이면 가산 | 0% 미만이면 감산 |
| ROE | 8% 이상이면 가산 | 0% 미만이면 감산 |
| FCF | 양수면 가산 | 음수면 감산 |
| 부채비율 | 100% 이하 가산 | 200% 이상 감산 |
| 유동비율 | 120% 이상 가산 | 80% 미만 감산 |
| MDD | -25% 이하 낙폭이면 감산 | - |
| 월간 가격 모멘텀 | 8% 이상이면 소폭 가산 | - |

### 7.2 Market signal

Market signal은 시장 점수, 월간 수익률, 낙폭, 변동성, 거래량을 반영합니다.

```text
market_signal
= 0.50 * score100_to_signal(total_score)
+ 0.30 * clamp(monthly_return / 15)
+ MDD adjustment
+ volatility adjustment
+ volume ratio adjustment
```

| 지표 | 처리 방식 |
|---|---|
| `total_score` | 50점을 중립으로 두고 `[-1, 1]`로 변환 |
| `monthly_return_pct` | 월간 수익률을 15% 기준으로 정규화 |
| `mdd_pct` | -20% 이하 낙폭은 리스크 감산, -8%보다 안정적이면 소폭 가산 |
| `annualized_volatility_pct` | 80% 이상이면 변동성 부담 감산 |
| `volume_ma_ratio` | 1.5 이상이면 거래량 증가 가산, 0.6 이하이면 둔화 감산 |

### 7.3 Tech signal

Tech signal은 단순 특허 개수가 아니라 **기술 점수 + IP Evidence + 특허 레코드 규모**를 함께 봅니다.

```text
tech_signal
= 0.75 * score100_to_signal(final_tech_score, neutral=60, scale=40)
+ 0.20 * score100_to_signal(ip_evidence_score, neutral=50, scale=50)
+ patent_count_adjustment
```

활용 가능한 Tech 입력은 다음과 같습니다.

| 입력 | 활용 의미 |
|---|---|
| `final_tech_investor_score` | 투자자 관점 기술 종합점수 |
| `peer_adjusted_bridge_score` | peer percentile로 보정된 Tech-to-Value Bridge 점수 |
| `final_bridge_score_after_ip_evidence` | IP 근거를 반영한 최종 bridge 점수 |
| `ip_evidence_composite_score` | 특허·인용·패밀리·청구항 기반 IP Evidence Composite |
| `patent_count` | 특허 레코드 수. 100건 이상이면 데이터 기반 신뢰도 가산, 5건 이하이면 제한적 데이터로 감산 |

Tech는 평가에서 특히 중요합니다. AlphaProve의 차별점이 “일반 재무/주가 모델”이 아니라 **딥테크 기업의 기술력과 사업화 가능성을 투자 판단에 연결하는 구조**이기 때문입니다. 따라서 Evaluation은 Tech 점수를 단순 장식 요소로 두지 않고, DMA 입력 신호 중 하나로 정규화합니다.

### 7.4 Valuation signal

Valuation signal은 적정가치·상대가치·DCF upside·현금흐름을 함께 반영합니다.

```text
valuation_signal
= 0.50 * score100_to_signal(valuation_score)
+ 0.35 * clamp(-psr_gap / 100)
+ 0.30 * clamp(dcf_upside / 50)
+ fcf_adjustment
```

| 지표 | 해석 |
|---|---|
| `scorecard.score` | valuation 종합 scorecard |
| `peer_comps.psr_gap` | peer 대비 P/S gap. 음수이면 상대적으로 저평가되어 가산 |
| `dcf.upside_downside_pct` | DCF 적정가치 대비 현재가 upside/downside |
| `fcf` | 양수면 품질 가산, 음수면 감산 |

Valuation은 단순 PER/PBR 비교가 아니라 DCF, WACC, Peer Multiple, P/S gap, Reverse DCF, Owner Earnings, EPV, Graham Number 등에서 생성된 결과를 평가 신호로 압축합니다.

### 7.5 Issue signal

Issue signal은 월내 뉴스·이슈 건수와 긍정/부정 term을 반영합니다.

```text
issue_signal = clamp((positive_terms - negative_terms) / max(positive_terms + negative_terms + 3, 3))
```

뉴스 수는 다음 순서로 보강합니다.

1. `metrics.monthly_issue_count` 또는 `metrics.news_count`
2. evidence 내부 `news_count`
3. claim text 내부 `news_count` 패턴
4. 모두 없으면 해당 월 이슈 없음으로 중립 처리

긍정·부정 감성 집계가 없지만 news_count가 있으면 과도한 방향성 부여를 피하기 위해 최대 `0.1` 수준의 약한 신호만 부여합니다.

### 7.6 Macro signal

Macro signal은 macro score 또는 macro label을 기준으로 변환합니다.

```text
macro_signal = 0.75 * score100_to_signal(macro_score) + 0.25 * label_signal
```

`macro_score`가 없으면 `macro_signal`, `signal`, `risk_level` 같은 label을 승인/조건부 승인/유보·보완요청/부결 방향으로 정규화합니다.

---

## 8. DMA 기반 가중 평균

AlphaProve는 고정 가중치만 쓰지 않고, Auditor의 `dynamic_model_averaging.py`에 구현된 DMA posterior를 사용합니다. 각 에이전트를 하나의 예측 모델로 보고, 과거 signal/performance CSV가 존재하면 실제 결과와의 일치도를 바탕으로 가중치를 업데이트합니다.

기본 에이전트 순서는 다음과 같습니다.

```text
finance, valuation, tech, market, issue, macro
```

DMA의 핵심 수식은 다음과 같습니다.

```text
prior_i,0 = 1 / N

prior_i,t|t-1
= posterior_i,t-1^alpha / sum_j(posterior_j,t-1^alpha)

posterior_i,t
= prior_i,t|t-1 * predictive_likelihood_i,t
  / sum_j(prior_j,t|t-1 * predictive_likelihood_j,t)
```

AlphaProve에서는 기본 forgetting factor로 다음 값을 사용합니다.

```text
alpha = 0.99
```

예측 likelihood는 실제 target signal과 각 agent signal의 차이를 Gaussian predictive density로 계산합니다. 과거 오차가 충분하지 않을 때는 `sigma=1.0`으로 시작하고, 최소 3개 이상의 과거 오차가 쌓이면 agent별 rolling RMSE를 사용합니다.

과거 성과 CSV가 없거나 realized target을 읽을 수 없으면, 임의 가중치를 만들지 않고 **사용 가능한 에이전트에 균등 prior**를 적용합니다. 이 점이 중요합니다. 즉, “재무가 중요해 보이니 30%, 기술은 20%”처럼 주관적으로 고정하지 않고, 데이터가 없을 때는 객관적 균등 prior, 데이터가 쌓이면 posterior weight로 전환합니다.

최종 weighted signal은 다음과 같습니다.

```text
weighted_signal = sum_i(agent_signal_i * dma_weight_i)
```

---

## 9. signal_df 산출물

Evaluation의 핵심 산출물은 `signal_df`입니다. 각 월·기업·에이전트별 신호를 한 행으로 정리합니다.

대표 출력 경로는 다음과 같습니다.

```text
data/반도체/_sector_common/history_sheets_exports/
  signal_df_YYYY-MM_YYYYMMDD_HHMMSS.csv
  signal_df_monthly_all_<run_id>_<timestamp>.csv
  signal_df_monthly_all_<run_id>_<timestamp>.xlsx
```

대표 컬럼은 다음과 같습니다.

| 컬럼 | 의미 |
|---|---|
| `date` | 평가 월 또는 기준일 |
| `field` | 분야. 기본값은 반도체 |
| `company` | 기업명 |
| `ticker` / `stock_code` | 종목코드 |
| `recommendation` | 최종 방향 label |
| `weighted_signal` | DMA 가중 종합 신호 |
| `as_of_date` | 평가 기준일 |
| `signal_source` | 신호 생성 방식 |
| `<agent>_signal` | 에이전트별 정규화 신호 |
| `<agent>_weighted_signal` | 에이전트별 가중 기여도 |
| `<agent>_recommendation` | 에이전트별 label |
| `<agent>_weight` | DMA posterior weight |

`monthly_signal_export.py`는 추가로 다음 진단 컬럼을 포함할 수 있습니다.

| 컬럼 | 의미 |
|---|---|
| `dma_method` | 사용한 DMA 방식 |
| `dma_history_used` | 과거 realized history 사용 여부 |
| `dma_history_observations` | DMA 업데이트에 사용한 관측치 수 |
| `dma_history_csv` | DMA history 입력 파일 |
| `dma_alpha` | forgetting factor |
| `finance_reason`, `market_reason`, ... | 각 agent signal 산출 이유 |
| `monthly_return_pct`, `mdd_pct` | 시장/가격 성과 지표 |
| `valuation_score`, `valuation_psr_gap` | valuation 평가 지표 |
| `tech_score`, `ip_evidence_score` | 기술/IP 평가 지표 |
| `issue_news_count`, `macro_score` | 이슈·거시 지표 |

---

## 10. 백테스트 수익률 계산

성능평가는 단순히 `weighted_signal`이 높게 나왔는지가 아니라, 그 신호가 이후 수익률과 연결되는지를 봅니다.

기본 수익률 정의는 다음과 같습니다.

```text
개별 종목 다음달 수익률
= (다음달 말 종가 - 이번달 말 종가) / 이번달 말 종가
```

DMA 모멘텀 전략은 다음과 같이 구성합니다.

```text
Long portfolio  = weighted_signal 상위 5개 기업
Short portfolio = weighted_signal 하위 5개 기업
Short return    = -1 * 하위 5개 기업의 다음달 평균 수익률
Strategy return = (Long 평균 수익률 + Short 평균 수익률) / 2
```

Benchmark는 30개 반도체 universe 전체를 동일가중으로 편입하는 전체 균등 기준선입니다.

```text
Benchmark return = 30개 기업 다음달 수익률 평균
Excess return    = Strategy return - Benchmark return
```

단순 모멘텀 전략은 AlphaProve 신호 대신 전월 실제 주가 수익률을 기준으로 상위 5개 long, 하위 5개 short을 구성합니다. 따라서 DMA 모멘텀과 단순 모멘텀을 비교하면 “AlphaProve의 멀티에이전트 신호가 단순 가격 추세만 따라간 것인지, 아니면 추가 정보가 있었는지”를 확인할 수 있습니다.

---

## 11. 월별 평가와 일별 평가

### 11.1 월별 평가

월별 평가는 각 월의 말일을 `as_of_date`로 사용합니다.

```text
2025-01 -> 2025-01-31
2025-02 -> 2025-02-28
2025-03 -> 2025-03-31
```

주요 모듈은 다음과 같습니다.

| 모듈 | 역할 |
|---|---|
| `monthly_eval.py` | 월별 snapshot 생성, history 저장, Chair replay, CSV export |
| `monthly_signal_export.py` | 월별 mini-chair 방식 signal export |
| `signal_df_exporter.py` | 실제 pipeline output을 signal_df로 통합 |

### 11.2 일별 평가

`daily_eval.py`는 특정 날짜 하나를 기준으로 valuation workbook, market excel/csv, finance table, macro/issue 파일을 읽어 daily snapshot을 강화합니다. 월말뿐 아니라 이벤트 전후 특정 날짜의 판단을 검증할 수 있습니다.

일별 평가에서는 다음 작업을 수행합니다.

| 작업 | 설명 |
|---|---|
| 일자 컬럼 탐지 | `date`, `일자`, `기준일`, `published_at` 등 자동 탐지 |
| wide-date workbook 처리 | 날짜가 컬럼명으로 들어간 넓은 형태의 엑셀도 탐지 |
| valuation workbook 보강 | workbook 시트에서 key-value metric 추출 |
| market daily 보강 | 시장 엑셀/CSV에서 해당 날짜 행 추출 |
| finance/macro/issue 보강 | 회사별·공통 파일에서 기준일 이하 최신 행 추출 |
| objective signal backfill | agent packet의 0/공란 신호를 객관 지표로 보강 |

---

## 12. 실행 예시

### 12.1 PowerShell 기준 환경 설정

```powershell
cd C:\Agent_6.9
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH=(Resolve-Path .\src).Path
```

### 12.2 월별 signal CSV 빠른 생성

```powershell
python -m evaluation.monthly_signal_export `
  --month 2025-10 `
  --field 반도체 `
  --universe-csv "data/반도체/_sector_common/universe/universe_30_semiconductor_20260514.csv"
```

프로젝트 코드 버전에 따라 CLI가 다르면 다음 형태의 스크립트 래퍼를 사용할 수 있습니다.

```powershell
python data\반도체\_sector_common\scripts\run_monthly_cutoff_pipeline_30.py `
  --field 반도체 `
  --start 2025-01 `
  --end 2025-10 `
  --universe-csv "data/반도체/_sector_common/universe/universe_30_semiconductor_20260514.csv" `
  --run-id backtest_2025_01_2025_10_all `
  --timeout-sec 1200 `
  --continue-on-error
```

### 12.3 CMD 기준 실행 예시

```cmd
cd /d C:\Agent_6.9
chcp 65001
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set PYTHONPATH=%cd%\src

python data\반도체\_sector_common\scripts\run_monthly_cutoff_pipeline_30.py ^
  --field 반도체 ^
  --start 2025-01 ^
  --end 2025-10 ^
  --universe-csv "data/반도체/_sector_common/universe/universe_30_semiconductor_20260514.csv" ^
  --run-id backtest_2025_01_2025_10_all ^
  --timeout-sec 1200 ^
  --continue-on-error
```

### 12.4 cutoff audit만 확인

```powershell
python -m evaluation.cutoff_data_auditor
```

실제 프로젝트에서는 pipeline executor가 실행 산출물 복사 후 자동으로 `cutoff_source_audit.json`을 생성하도록 연결됩니다.

---

## 13. 결과 해석 기준

성과평가 결과는 다음 순서로 해석합니다.

1. `cutoff_source_audit.json`에서 미래 데이터 누수 여부 확인
2. `signal_df`에서 각 기업의 `weighted_signal`과 agent별 기여도 확인
3. `weighted_signal` 상위/하위 기업이 직관적으로 납득 가능한지 확인
4. 다음달 실현수익률과 비교
5. DMA 모멘텀, 단순 모멘텀, 전체 균등 기준선 benchmark 비교
6. 특정 월에 부진했다면 어떤 agent signal 또는 weight가 원인이었는지 추적

추천 해석 문장 예시는 다음과 같습니다.

```text
AlphaProve는 단순히 승인/조건부 승인/유보·보완요청/부결을 생성하는 데 그치지 않고,
각 판단을 월별 기준일로 고정한 뒤 30개 반도체 기업 universe에서
실제 다음달 수익률과 비교했다. 또한 6개 전문 에이전트를 고정 가중치로
합산하지 않고, DMA posterior를 통해 과거 성과가 있는 경우 가중치를
동적으로 조정하도록 설계했다.
```

---

## 14. 성능평가에서 특히 강조할 점

심사위원에게는 다음 포인트를 강조하는 것이 좋습니다.

| 포인트 | 설명 |
|---|---|
| 재현 가능한 universe | 30개 기업을 고정하고 같은 기준으로 평가하여 cherry-picking을 줄임 |
| 기준일 통제 | 월별 `as_of_date`를 주입해 미래 데이터 누수를 방지 |
| 에이전트별 신호 분해 | 최종 결과뿐 아니라 Finance/Market/Tech/Valuation/Issue/Macro 기여도를 모두 확인 가능 |
| DMA 적용 | 고정 가중치가 아니라 성과 기반 posterior weight 구조로 확장 가능 |
| 단순 모멘텀 대비 비교 | “그냥 오른 종목을 산 것인지”를 검증하기 위해 가격 기반 baseline과 비교 |
| 전체 균등 기준선 대비 비교 | 시장 전체가 강했던 월과 AlphaProve 신호의 순수 초과성과를 구분 |
| 감사 가능성 | `cutoff_source_audit`, `real_pipeline_agent_run_log`, `signal_df_manifest`로 실행 이력 추적 |
| 확장성 | 월별 평가뿐 아니라 일별 이벤트 평가, 섹터 확장, ablation test로 확장 가능 |

---

## 15. 향후 확장 가능한 평가 기법

현재 Evaluation 구조는 다음 확장에 바로 연결할 수 있습니다.

### 15.1 Agent ablation test

특정 agent를 제외하고 `weighted_signal`과 수익률을 다시 계산합니다.

```text
Full model: Finance + Market + Tech + Valuation + Issue + Macro
- Tech removed
- Valuation removed
- Market only
- Finance + Valuation only
```

이를 통해 “Tech Agent를 넣었을 때 실제로 성과나 설명력이 개선되는가?”를 검증할 수 있습니다.

### 15.2 Information Coefficient(IC)

월별 `weighted_signal` 순위와 다음달 수익률 순위의 Spearman 상관을 계산합니다.

```text
IC_t = SpearmanCorr(rank(weighted_signal_t), rank(return_t+1))
Mean IC = average(IC_t)
```

수익률 자체가 짧은 기간에 흔들릴 수 있기 때문에, IC는 신호의 순위 예측력을 보는 보조 지표로 유용합니다.

### 15.3 Confusion matrix / Macro-F1

승인/조건부 승인/유보·보완요청/부결 label을 실제 다음달 초과수익 방향과 비교합니다.

```text
실제 초과수익 > 0  -> Positive / Buy 방향
실제 초과수익 = 0  -> Review Request 방향
실제 초과수익 < 0  -> Negative / Sell 방향
```

이후 precision, recall, macro-F1로 방향성 분류 품질을 볼 수 있습니다.

### 15.4 Risk-adjusted return

단순 평균수익률뿐 아니라 변동성과 낙폭을 함께 봅니다.

```text
Sharpe-like score = average(strategy_return) / std(strategy_return)
MDD = 누적수익률 곡선의 최대 낙폭
Hit ratio = 전략 수익률이 benchmark를 이긴 월 비율
```

### 15.5 Transaction cost 반영

실제 투자 가능성을 보려면 거래비용과 회전율을 반영할 수 있습니다.

```text
net_return = gross_return - turnover * transaction_cost
```

---

## 16. 현재 한계와 보수적 해석

| 한계 | 보수적 해석 |
|---|---|
| 평가 기간이 아직 짧음 | 2025년 1~10월 등 제한된 기간은 통계적 유의성이 약할 수 있음 |
| 일부 agent 산출물의 날짜 정합성 차이 | cutoff audit과 기준일 환경변수로 통제하되, Tech/IP는 별도 해석 필요 |
| short-side 비용 미반영 | Long/Short 전략은 설명용 성과지표이며 실제 투자 구현 시 비용 반영 필요 |
| 거래정지·유동성 제약 | universe 선정 단계에서 데이터 가용성과 거래 가능성을 추가 검증해야 함 |
| LLM 판단의 변동성 | signal_df, DMA, Auditor log를 통해 구조화된 재현성을 보완 |

---

## 17. 산출물 체크리스트

성과평가 결과 제출 시 아래 파일이 있으면 좋습니다.

```text
data/반도체/_sector_common/history_sheets_exports/
  signal_df_monthly_all_*.csv
  signal_df_monthly_all_*.xlsx
  signal_df_manifest.json
  real_pipeline_agent_run_log.csv

각 회사/월별 snapshot 또는 복사본 경로/
  cutoff_source_audit.json

README_성능평가.md
  dma_backtest_result.png
```

발표용으로는 다음 세 가지를 보여주면 가장 설득력이 큽니다.

1. 월별 수익률 표: DMA 모멘텀 vs 단순 모멘텀 vs 전체 균등 기준선
2. `weighted_signal` 상위/하위 기업 예시와 agent별 기여도
3. `cutoff_source_audit.json` 또는 평가 기준일 환경변수 예시

---

## 18. 한 줄 요약

`src/evaluation`은 AlphaProve의 최종 승인/조건부 승인/유보·보완요청/부결 판단을 “그럴듯한 보고서”에서 끝내지 않고, **기준일 통제, 데이터 누수 검사, 에이전트별 신호 정규화, DMA 동적 가중치, 30개 기업 universe 백테스트, benchmark 비교**까지 연결하는 검증 모듈입니다. 이 구조 덕분에 AlphaProve는 설명 가능한 멀티에이전트 투자 판단 시스템이자, 결과를 수치로 검증할 수 있는 평가 가능한 시스템으로 제시될 수 있습니다.
