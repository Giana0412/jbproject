# Market Intake README

## 1. 목적

`market_intake`는 반도체 기업의 주가·거래대금·시장수급·섹터 사이클 데이터를 회사별/섹터별로 정리해 Market Agent와 DMA 평가가 사용할 수 있는 시장 신호를 만든다. 최근 폴더 정리 기준으로 과거 `data/market_excel`에 있던 시장 Excel/CSV성 데이터는 **`data/반도체/_sector_common/market`** 아래로 통합하는 것이 원칙이다.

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

| 데이터 | 범위 | 경로/원천 | 활용 |
|---|---|---|---|
| market semiconductor daily | 2021-01 이후 일별, manifest 기준 다수 기업 2025-09/10 또는 최신일 | `data/반도체/_sector_common/market/market_semiconductor_daily.csv` | 수익률·변동성·추세 계산 |
| market semiconductor monthly | 일별을 월말 기준으로 집계 | `market_semiconductor_monthly.csv` | 월별 backtest/DMA history 연결 |
| market signals daily/monthly | 가격·거래량·수급·뉴스 attention 결합 | `_sector_common/market` | Market Agent scoring 입력 |
| company market sensitivity | 회사별 시장 민감도 | `_sector_common/market/company_market_sensitivity.csv` | 시장 충격에 대한 기업별 민감도 설명 |
| semiconductor cycle | 반도체 업황 cycle proxy | `_sector_common/market/semiconductor_cycle_*.csv` | 개별 주가와 업황 방향 분리 |

## 3. 전처리 상세

1. **시장 공통 파일 중앙화**: 회사별 폴더에 중복 market Excel을 만들지 않고 sector_common/market의 공통 파일을 참조한다.  
2. **일별 → 월별 집계**: 종가는 월말 close, 거래량/거래대금은 평균 또는 합계, 수익률은 기간 시작/종료 가격으로 계산한다.  
3. **수익률·위험 지표**: `return_60d`, `return_120d`, `return_252d`, `volatility_60d/120d/252d`, `max_drawdown_252d`, `avg_trading_value_60d/120d` 등을 생성한다.  
4. **look-ahead 방지**: `as_of_date` 또는 평가 기준월이 있으면 그 날짜 이후 가격을 잘라낸 뒤 분석한다.  
5. **결측/비상장/거래정지 처리**: 가격 행이 0이면 PASS가 아니라 warning으로 남기고, Chair에는 “시장 데이터 제한”으로 전달한다.  
6. **DMA 성능평가 연결**: 월별 market signal은 `signal_df`와 결합되어 2025년 월별 승인/조건부 승인/유보·보완요청/부결 성과 검증에 활용된다.

## 4. 산출물

```text
data/반도체/<회사명>/market/intake/market_intake_manifest.json
data/반도체/<회사명>/market/<company_dir>_market.json
data/반도체/<회사명>/market/<company_dir>_market_agent_packet.json
data/반도체/_sector_common/market/market_semiconductor_daily.csv
data/반도체/_sector_common/market/market_semiconductor_monthly.csv
data/반도체/_sector_common/market/market_signals_daily.csv
data/반도체/_sector_common/market/market_signals_monthly.csv
```

## 5. 평가 지표

| 지표 | 계산/의미 |
|---|---|
| 단기·중기 수익률 | 60/120/252거래일 수익률로 모멘텀 확인 |
| 변동성 | 일별 수익률 표준편차를 연율화해 위험 측정 |
| MDD | 최근 252거래일 최대 낙폭으로 개인투자자 체감 위험 반영 |
| 평균 거래대금 | 유동성/실현 가능성 확인. 너무 낮으면 신호 신뢰도 하락 |
| 섹터 cycle | 개별 기업 상승이 시장 전체 업황 때문인지 분리 |

## 6. 포인트

- 시장 데이터는 단순 주가 차트가 아니라 **수익률·위험·유동성·섹터 사이클**로 분해했다.
- 공통 시장 파일을 sector_common으로 모아 중복 파일과 경로 오류를 줄였다.
- DMA 기반 성능평가에서 월별 history로 연결되어 “AI가 말만 하는 것”이 아니라 사후 검증 가능한 구조를 만든다.
