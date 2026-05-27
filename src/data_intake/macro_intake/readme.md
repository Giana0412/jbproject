# Macro Intake README

## 1. 목적

`macro_intake`는 금리·환율·반도체 경기·원자재/공급망 변수를 회사별 투자 판단에 연결할 수 있도록 정리하는 단계다. Macro Agent는 개별 기업 실적을 직접 예측하기보다, **기업 분석의 배경 환경과 위험 보정 계수**를 제공한다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다. 심사위원에게 설명할 때는 아래 3개 공통 레이어를 먼저 제시하면 전체 구조가 명확해진다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다. `valuation_intake` 기준으로 legacy duplicate `sfa`를 제외한 30개 공식 기업의 valuation intake manifest가 존재하며, 대부분 2021-01부터 2025-09/10 또는 최신 보강일 기준까지 가격·재무·peer 데이터를 갖는다.

## 2. 수집 데이터

| 데이터 | 대표 원천/경로 | 활용 |
|---|---|---|
| 금리/환율 | ECOS/FRED/OECD 또는 로컬 fallback | WACC, discount rate, 수출기업 환율 민감도 |
| 반도체 cycle | `_sector_common/macro`, `_sector_common/market/semiconductor_cycle_*` | 업황 회복/둔화 문맥 |
| 소재/공급망 | material collector, worldmonitor fallback | 희소가스/소재/장비 supply risk |
| company macro sensitivity | `company_macro_sensitivity_template.csv`, external sensitivity | 회사별 민감도 차등 적용 |
| market indices | 시장/섹터 지수 | 개별 주가와 시장 전체 방향 분리 |

## 3. 전처리 상세

1. **날짜/빈도 정규화**: 일별·월별·분기별 데이터가 섞이므로 월말 기준으로 맞추고 최신 가용값을 표시한다.  
2. **지표 방향성 표준화**: 금리 상승, 환율 상승, cycle 개선처럼 지표마다 투자 영향 방향이 다르므로 신호 방향을 명시한다.  
3. **회사별 민감도 매핑**: 소재/장비/팹리스/OSAT 등 반도체 세부 분야별로 환율·금리·cycle 민감도가 다를 수 있어 sensitivity template로 보정한다.  
4. **fallback 기록**: API 실패 시 로컬 CSV를 사용하되, manifest에 source와 error를 남긴다.  
5. **보조 맥락 원칙**: Macro 단독으로 매수/매도를 강하게 결론 내리지 않고, Finance/Valuation/Market 해석의 배경으로 사용한다.

## 4. 산출물

```text
data/반도체/<회사명>/macro/intake/macro_intake_manifest.json
data/반도체/<회사명>/macro/<company_dir>_macro.json
data/반도체/<회사명>/macro/<company_dir>_macro_agent_packet.json
data/반도체/<회사명>/macro/macro_signal_YYYYMMDD.csv
data/반도체/<회사명>/macro/macro_signal_YYYYMMDD.json
data/반도체/<회사명>/macro/macro_report_YYYYMMDD.md
```

## 5. 평가 지표

| 축 | 예시 지표 | 판단 방식 |
|---|---|---|
| rates/FX | 기준금리, 시장금리, 원/달러 | 할인율·수출채산성·자금조달 부담 |
| semiconductor cycle | 업황 proxy, cycle score | 개별 기업 매출/수주 해석 배경 |
| supply chain | 소재/장비 제약, 정책/관세 | 생산 차질·원가 상승 리스크 |
| market regime | 지수 수익률, 변동성 | Market Agent 결과의 외부 환경 보정 |

## 6. 포인트

- Macro는 회사 데이터를 대체하지 않고 **개별 기업 신호를 과대해석하지 않도록 보정**한다.
- 공급망/금리/환율/업황이 각 에이전트의 판단과 충돌할 때 Chair가 “왜 지금 보수적이어야 하는지” 설명할 수 있다.
