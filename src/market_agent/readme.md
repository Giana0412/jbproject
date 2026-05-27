# Market Agent README

## 1. 역할

Market Agent는 주가 흐름, 변동성, 유동성, 반도체 섹터 사이클을 분석해 “시장이 현재 이 기업을 어떻게 평가하고 있는가”를 보여준다. Finance/Valuation이 내재가치와 펀더멘털을 본다면, Market은 실제 가격·수급·위험을 통해 투자 실행 가능성을 점검한다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다. 심사위원에게 설명할 때는 아래 3개 공통 레이어를 먼저 제시하면 전체 구조가 명확해진다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다. `valuation_intake` 기준으로 legacy duplicate `sfa`를 제외한 30개 공식 기업의 valuation intake manifest가 존재하며, 대부분 2021-01부터 2025-09/10 또는 최신 보강일 기준까지 가격·재무·peer 데이터를 갖는다.

## 2. 입력

```text
data/반도체/<회사명>/market/intake/market_intake_manifest.json
data/반도체/_sector_common/market/market_semiconductor_daily.csv
data/반도체/_sector_common/market/market_semiconductor_monthly.csv
data/반도체/_sector_common/market/market_signals_daily.csv
data/반도체/_sector_common/market/market_signals_monthly.csv
```

## 3. 분석 과정

1. **가격 추세 분석**: 최신 종가, 이동평균, 60/120/252일 수익률을 계산한다.  
2. **위험 분석**: 변동성, MDD, 낙폭 회복 여부를 확인한다.  
3. **유동성 분석**: 평균 거래대금/거래량으로 개인투자자가 실제 매매 가능한 수준인지 본다.  
4. **섹터 분리**: 반도체 전체 cycle과 개별 기업 주가를 비교해 “기업 고유 강세”인지 “섹터 동반 강세”인지 구분한다.  
5. **Market packet 생성**: Chair/Auditor가 읽을 수 있도록 가격·위험·유동성 근거를 구조화한다.

## 4. 지표 해석

| 지표 | 의미 | 투자 판단 연결 |
|---|---|---|
| return_60d/120d/252d | 단기·중기·장기 모멘텀 | 가격 추세의 방향성 |
| volatility_annualized | 연율화 변동성 | 손실 위험과 포지션 크기 조절 |
| max_drawdown | 최근 고점 대비 최대 낙폭 | 개인투자자 손실 체감 |
| avg_trading_value_20d/60d | 거래대금 | 매매 가능성과 수급 관심 |
| cycle proxy | 업황 신호 | 개별/섹터 요인 분리 |

## 5. 산출물

```text
data/반도체/<회사명>/market/<company_dir>_market.json
data/반도체/<회사명>/market/<company_dir>_market_agent_packet.json
```

## 6. 포인트

- Market Agent는 단순 모멘텀 표가 아니라 수익률·위험·유동성·섹터 cycle을 함께 본다.
- Valuation이 매력적이어도 유동성이 낮거나 MDD가 크면 Chair가 보수적으로 해석할 수 있다.
- 월별 signal history와 연결되어 DMA 성능평가의 핵심 입력이 된다.
