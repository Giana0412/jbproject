# Macro Agent README

## 1. 역할

Macro Agent는 금리, 환율, 업황, 공급망, 원자재, 정책 환경을 분석해 회사별 투자 판단의 외부 배경을 제공한다. Macro는 보조 맥락이지만, Valuation의 WACC, Market의 가격 흐름, Finance의 자금조달 부담 해석에 모두 영향을 준다.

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
data/반도체/<회사명>/macro/intake/macro_intake_manifest.json
data/반도체/_sector_common/macro/company_macro_sensitivity_template.csv
data/반도체/_sector_common/market/semiconductor_cycle_monthly.csv
data/_global_common/...
```

## 3. 분석 과정

1. **거시지표 로딩**: 금리, 환율, 경기, 반도체 cycle, supply chain proxy를 읽는다.  
2. **회사 민감도 적용**: 장비/소재/팹리스/후공정 등 비즈니스 모델에 따라 영향 방향을 달리 본다.  
3. **단기/중기 구분**: 단기 뉴스성 충격과 중기 업황/금리 regime을 분리한다.  
4. **다른 에이전트와 연결**: WACC, valuation multiple, market volatility, issue risk와 연결될 수 있는 문장으로 요약한다.

## 4. 산출물

```text
data/반도체/<회사명>/macro/<company_dir>_macro.json
data/반도체/<회사명>/macro/<company_dir>_macro_agent_packet.json
data/반도체/<회사명>/macro/macro_signal_YYYYMMDD.csv
data/반도체/<회사명>/macro/macro_report_YYYYMMDD.md
```

## 5. 포인트

- Macro는 직접 매수/매도를 남발하지 않고, 다른 에이전트 판단의 외부 환경을 보정한다.
- 개인투자자 보고서에서 “왜 valuation 매력에도 보수적이어야 하는지” 또는 “왜 업황 회복이 기술/재무에 우호적인지” 설명하는 근거가 된다.
