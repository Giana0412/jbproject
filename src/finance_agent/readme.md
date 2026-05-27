# Finance Agent README

## 1. 역할

Finance Agent는 `finance_intake`에서 만든 회사별 재무/주식 CSV를 읽어 성장성, 수익성, 현금흐름, 재무안정성, 주가 위험을 해석한다. 중요한 설계 원칙은 **팀원이 만든 prompts.py 기반 LLM 해석은 살리되, Auditor가 검증하는 핵심 claim은 CSV 기반 evidence로 제한**하는 것이다.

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
data/반도체/<회사명>/finance/<회사명>_재무.csv
data/반도체/<회사명>/finance/<회사명>_주식.csv
data/반도체/<회사명>/finance/intake/finance_intake_manifest.json
```

## 3. 분석 과정

1. **CSV metric 로딩**: 매출성장률, 영업이익률, ROE, FCF, 부채비율, 연수익률, MDD, 평균 거래량, MA20 비율, VKOSPI 등을 로딩한다.  
2. **재무 핵심 축 분해**: 성장성, 수익성, 현금흐름, 레버리지, 시장위험으로 나눈다.  
3. **LLM 해석**: prompts.py의 재무 분석 문맥을 사용해 summary, key thesis, key risks를 만든다.  
4. **Auditor-safe claim 생성**: 최종 packet의 `claims[]`는 반드시 `evidence_id`와 연결된다. 예를 들어 “2024년 FCF는 -XXX원” 같은 문장은 CSV evidence와 1:1 매칭된다.  
5. **Chair용 요약**: 숫자 나열이 아니라 개인투자자가 이해할 수 있는 “성장성은 있으나 현금흐름 부담”, “부채비율은 낮지만 수익성 변동성 존재” 같은 문장으로 변환한다.

## 4. 평가 지표

| 축 | 대표 지표 | 해석 |
|---|---|---|
| 성장성 | sales_growth, revenue CAGR | 딥테크 기업의 scale-up 여부 |
| 수익성 | operating_margin, net_margin, ROE | 기술이 이익으로 연결되는지 |
| 현금흐름 | OCF, FCF, fcf_margin | 투자 지속 가능성과 자금조달 부담 |
| 안정성 | debt_ratio, current_ratio, cash_to_liabilities | 신용위험과 refinancing risk |
| 시장위험 | annual_return, MDD, volatility | 주가 변동성과 투자자 체감 위험 |

## 5. 산출물

```text
data/반도체/<회사명>/finance/<회사명>_finance.json
data/반도체/<회사명>/finance/<회사명>_finance_agent_packet.json
```

## 6. 포인트

- Finance Agent는 LLM이 재무 숫자를 생성하지 않는다. 숫자는 intake CSV에서 오고, LLM은 해석과 보고서화에 집중한다.
- Auditor-safe packet으로 evidence_id를 연결해 수치 환각을 줄였다.
- Valuation Agent의 DCF와 같은 재무 원천을 공유하므로 두 에이전트 간 충돌을 Chair가 명확히 비교할 수 있다.
