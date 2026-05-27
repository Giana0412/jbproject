# Issue Intake README

## 1. 목적

`issue_intake`는 기업별 뉴스·공시성 이벤트·키워드 이슈를 수집하고, Issue Agent가 투자 판단에 사용할 수 있는 구조화 이벤트로 바꾸는 단계다. 이 단계의 핵심은 뉴스 수를 많이 모으는 것이 아니라, **회사 관련성·출처·영향 경로·추적 포인트**를 남겨 Noise를 줄이는 것이다.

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

| 데이터 | 원천 | 활용 |
|---|---|---|
| Issue_Integration.xlsx | `data/반도체/_sector_common/data/Issue_Integration.xlsx` | 회사/섹터 키워드, 보조 분류, 이슈 범주 |
| RSS/news feed | 포털/언론 RSS, API optional | 최신 이벤트 후보 수집 |
| 회사명/ticker keyword | company.yaml, alias | 기업 관련성 필터링 |
| 월별 issue events | `data/반도체/_sector_common/issue/issue_events_monthly.csv` | DMA/history 평가용 월별 이슈 신호 |

## 3. 전처리 상세

1. **키워드 확장**: 회사명, ticker, 주요 제품명, 반도체 tag, 계열/브랜드 표현을 함께 사용한다.  
2. **중복 제거**: 제목·URL·게시일 기준으로 중복 기사를 제거한다.  
3. **관련성 필터링**: 회사명이 없거나 섹터 일반 뉴스만 있는 경우 low relevance로 낮춘다.  
4. **감성/영향 방향 분리**: 긍정/부정 감성만 보지 않고 `매출 영향`, `공급망`, `규제`, `고객사`, `소송/품질`, `투자/증설`처럼 투자 경로를 분류한다.  
5. **시간 집계**: 이벤트를 일별/월별로 집계해 Market/Chair가 단기 노이즈와 지속 이슈를 구분하게 한다.  
6. **출처 보존**: Issue Agent와 Auditor가 확인할 수 있도록 source URL 또는 파일 출처를 남긴다.

## 4. 산출물

```text
data/반도체/<회사명>/issue/intake/issue_intake_manifest.json
data/반도체/<회사명>/issue/intake/issue_intake_output.json
data/반도체/<회사명>/issue/<company_dir>_issue.json
data/반도체/<회사명>/issue/<company_dir>_issue_agent_packet.json
data/반도체/_sector_common/issue/issue_events_daily.csv
data/반도체/_sector_common/issue/issue_events_monthly.csv
```

## 5. 검증 기준

| 검증 항목 | 설명 |
|---|---|
| source 존재 | URL 또는 Excel row 출처가 있어야 Auditor가 확인 가능 |
| company relevance | 회사명/제품명/티커 중 최소 하나가 연결되어야 함 |
| event date | 월별 성능평가와 연결하려면 날짜가 필요 |
| impact path | 단순 “호재/악재”가 아니라 실적·수급·규제·고객·공급망 중 어느 경로인지 표시 |
| watch point | 향후 확인해야 할 사건을 Chair가 투자 전 체크포인트로 전환 |

## 6. 포인트

- 이슈 분석은 기사 요약이 아니라 **투자 판단에 연결되는 이벤트 구조화**다.
- 뉴스 API가 제한될 때도 Excel/RSS fallback을 통해 파이프라인이 멈추지 않게 설계했다.
- Issue 결과는 Market의 가격 반응, Macro의 업황/정책 이슈와 충돌 여부를 Chair가 비교한다.
