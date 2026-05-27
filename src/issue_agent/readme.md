# Issue Agent README

## 1. 역할

Issue Agent는 뉴스와 이벤트를 투자 판단 언어로 바꾸는 에이전트다. 단순 기사 요약이 아니라, 사건의 회사 관련성, 영향 방향, 재무/시장/기술과의 연결 경로, 향후 확인 포인트를 구조화한다.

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
data/반도체/<회사명>/issue/intake/issue_intake_output.json
data/반도체/_sector_common/data/Issue_Integration.xlsx
data/반도체/_sector_common/issue/issue_events_daily.csv
data/반도체/_sector_common/issue/issue_events_monthly.csv
```

## 3. 분석 과정

1. **이벤트 후보 로딩**: RSS/API/Excel fallback으로 수집된 뉴스와 키워드 이벤트를 읽는다.  
2. **회사 관련성 판단**: 회사명, 제품, 고객사, ticker, 계열 키워드가 있는지 확인한다.  
3. **영향 경로 분류**: 실적, 수주, 고객 채택, 규제, 소송/품질, 공급망, 투자/증설, 정책 수혜 등으로 나눈다.  
4. **긍정/부정/중립 분류**: 감성보다 투자 영향 경로를 우선한다.  
5. **watch point 작성**: Chair 보고서의 투자 전 체크포인트로 바로 사용할 수 있게 남긴다.

## 4. 산출물

```text
data/반도체/<회사명>/issue/<company_dir>_issue.json
data/반도체/<회사명>/issue/<company_dir>_issue_agent_packet.json
data/반도체/<회사명>/issue/<company_dir>_issue_report.md
```

## 5. 포인트

- 뉴스 API 장애나 429 제한이 있어도 Excel/RSS fallback으로 파이프라인이 계속된다.
- Issue는 단독 결론이 아니라 Finance/Market/Tech/Valuation과 충돌·보완되는 사건성을 Chair에게 전달한다.
- `source`, `date`, `impact_path`가 남아 Auditor가 “근거 없는 뉴스 해석”을 걸러낼 수 있다.
