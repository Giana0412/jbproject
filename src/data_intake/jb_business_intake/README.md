# JB Business Intake

`data_intake/jb_business_intake`는 JB Business Agent가 사용할 입력 bundle을 생성하는 Intake 모듈이다. 이 모듈은 직접 최종 판단을 수행하지 않는다. 역할은 여러 사전 산출물과 공식 데이터 조회 결과를 한 곳에 모아 `jb_business_agent`가 읽을 수 있는 구조화된 bundle을 만드는 것이다.

---

## 1. 파이프라인 내 역할

JB Business Intake는 다음 흐름에서 `jb_business_agent` 바로 앞에 위치한다.

```text
0. deal_role
1. jb_affiliate_router
1.5. jb_business_law_api
1.6. jb_business_financial_statistics
1.7. jb_business_group_strategy
2. jb_business_intake
3. jb_business_agent
4. auditor
5. chair
```

즉, JB Business Intake는 다음 데이터를 묶는다.

```text
- deal_role 결과
- jb_affiliate_router 결과
- law_api_results
- financial_statistics_results
- group_strategy_results
- affiliate_policy reference
- law_target reference
- financial_statistics_target reference
- group_strategy_target reference
- 다른 Specialist Agent summary file hints
```

---

## 2. 출력 경로 원칙

출력 기준은 항상 `company_dir`이다.

예를 들어 회사 표시명이 `네패스`, company_dir이 `nepes`라면 출력은 반드시 다음 경로에 생성된다.

```text
data/반도체/nepes/jb_business/intake/
```

다음 경로는 fallback 읽기용으로만 허용한다.

```text
data/반도체/네패스/...
```

즉, 표시명 폴더는 과거 산출물을 찾기 위한 fallback일 뿐이며, 새 산출물의 canonical path가 아니다.

---

## 3. 입력 파일

JB Business Intake가 읽는 주요 입력은 다음과 같다.

### 3.1 deal_role

```text
data/<field>/<company_dir>/deal_role/deal_role_policy_context.json
```

fallback:

```text
data/<field>/<company>/deal_role/deal_role_policy_context.json
```

역할:

```text
- 이 건이 기업여신인지, 설비금융·리스인지, 자산운용 포트폴리오 편입인지, 벤처·전략투자인지, 그룹 전략 배분인지 확인
- JB Affiliate Router와 JB Business Agent가 어떤 계열사를 우선 검토해야 하는지 판단하는 선행 context
```

---

### 3.2 JB Affiliate Router

```text
data/<field>/<company_dir>/jb_affiliate_router/jb_affiliate_routing_context.json
```

fallback:

```text
data/<field>/<company>/jb_affiliate_router/jb_affiliate_routing_context.json
```

역할:

```text
- 전북은행
- 광주은행
- JB우리캐피탈
- JB자산운용
- JB인베스트먼트
- JB금융지주
```

각 계열사가 primary, secondary, group coordinator, deferred, unrouted 중 어떤 상태인지 확인한다.

---

### 3.3 법령/API 결과

```text
data/<field>/<company_dir>/jb_business/law_api_results.json
```

역할:

```text
- 은행업감독업무시행세칙 제48조
- 여신전문금융업감독규정
- 금융지주회사법 시행령 제11조
- 금융투자회사 컴플라이언스 매뉴얼 등 manual/internal reference
- 전략투자 비법령 정책 reference
```

이 결과는 JB Business Agent의 `law_policy_alignment`에 사용된다.

---

### 3.4 금융통계/FISIS 결과

```text
data/<field>/<company_dir>/jb_business/financial_statistics_results.json
```

역할:

```text
- 은행권 환경
- 여전업권 환경
- 자산운용업권 환경
- 금융지주 그룹 여력
- 계열사별 직접 financeCd sample
- sector context source_ref
```

이 결과는 JB Business Agent의 `financial_statistics_alignment`, `industry_capacity`, `group_capacity_context`에 사용된다.

---

### 3.4.1 JB금융지주 그룹 전략성 결과

```text
data/<field>/<company_dir>/jb_business/group_strategy_results.json
```

역할:

```text
- JB금융지주 그룹 전략성
- 반도체·딥테크와 미래금융/기업금융/투자사업 연결성
- JB 사업방향/공모전 정의 1:1 매칭
- 기업금융 연결성: 전북은행·광주은행·JB우리캐피탈 기준
- 투자사업 연결성: JB자산운용·JB인베스트먼트 기준
- JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG public disclosure source_ref 6건
```

이 결과는 JB Business Agent의 `group_strategy_alignment`, JB금융지주 `affiliate_policy_precheck.source_refs`, `metric_snapshots`, Auditor Step 3 handoff에 사용된다.

---

### 3.5 정책 reference

코드에서 직접 로드한다.

```text
src/jb_business_agent/affiliate_policy.py
src/jb_business_agent/law_targets.py
src/jb_business_agent/financial_statistics_targets.py
src/jb_business_agent/group_strategy_targets.py
```

역할:

```text
affiliate_policy.py
-> 계열사별 후보 판단 기준

law_targets.py
-> 법령/API 조회 target과 manual/internal reference

financial_statistics_targets.py
-> FISIS 수집 target과 direct sample / sector context 정책

group_strategy_targets.py
-> JB금융지주 그룹 전략성·기업금융 연결성·투자사업 연결성 public disclosure target
```

---

### 3.6 다른 Specialist Agent summary hints

JB Business Intake는 다른 Agent 결과를 직접 대체하지 않는다. 대신 존재 여부와 경로 hint를 bundle에 포함한다.

예시:

```text
finance
tech
market
facility_leasing
credit_collateral
customer_contract
liquidity
valuation
risk
macro
```

이 summary들이 충분히 존재해야 JB Business Agent의 `data_gaps`가 줄어든다.

---

## 4. 출력 파일

JB Business Intake 실행 후 다음 파일이 생성된다.

```text
data/<field>/<company_dir>/jb_business/intake/jb_business_intake_bundle.json
data/<field>/<company_dir>/jb_business/intake/jb_business_intake_bundle.md
data/<field>/<company_dir>/jb_business/intake/jb_business_intake_manifest.json
data/<field>/<company_dir>/jb_business/intake/jb_business_policy_reference.md
data/<field>/<company_dir>/jb_business/intake/jb_business_financial_statistics_reference.md
```

각 파일의 역할은 다음과 같다.

| 파일 | 설명 |
|---|---|
| `jb_business_intake_bundle.json` | JB Business Agent가 실제로 읽는 main bundle |
| `jb_business_intake_bundle.md` | 사람이 확인하기 위한 요약 문서 |
| `jb_business_intake_manifest.json` | 입력 파일 발견 여부, readiness, output path 기록 |
| `jb_business_policy_reference.md` | 계열사별 후보 판단 기준과 법령 target 요약 |
| `jb_business_financial_statistics_reference.md` | FISIS target, direct sample, sector context 정책 요약 |

---

## 5. 실행 명령어

### 5.1 Intake 단독 실행

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"

python -m data_intake.jb_business_intake.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

---

### 5.2 금융통계 수집부터 Agent 실행까지 자동 실행

JB Business Intake만 따로 실행하기보다 금융통계 결과와 함께 갱신하려면 다음 명령어를 권장한다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"
$env:FISIS_API_KEY = "발급받은_금융통계정보시스템_API_KEY"

python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --fetch-statistics `
  --json
```

이 명령어는 다음을 순서대로 실행한다.

```text
1. financial_statistics_api_client
2. jb_business_intake
3. jb_business_agent
```

---

## 6. Intake bundle 주요 구조

`jb_business_intake_bundle.json`의 핵심 구조는 다음과 같다.

```json
{
  "intake": "jb_business_intake",
  "company_dir": "nepes",
  "company": "네패스",
  "field": "반도체",
  "deal_role_policy_context": {},
  "jb_affiliate_routing_context": {},
  "law_api_results": {},
  "financial_statistics_results": {},
  "affiliate_policy_reference": {},
  "law_target_reference": {},
  "financial_statistics_target_reference": {},
  "agent_summary_file_hints": {},
  "auditor_handoff": {}
}
```

---

## 7. readiness 기준

`jb_business_intake_manifest.json`에는 다음 readiness 항목이 기록된다.

```json
{
  "deal_role_found": true,
  "jb_affiliate_router_found": true,
  "law_api_results_found": true,
  "financial_statistics_results_found": true,
  "affiliate_policy_reference_loaded": true,
  "law_target_reference_loaded": true,
  "financial_statistics_target_reference_loaded": true
}
```

각 항목의 의미는 다음과 같다.

| 항목 | 의미 |
|---|---|
| `deal_role_found` | 0단계 업무 역할 분류 결과를 찾았는지 |
| `jb_affiliate_router_found` | 1단계 계열사 라우팅 결과를 찾았는지 |
| `law_api_results_found` | 법령/API 조회 결과를 찾았는지 |
| `financial_statistics_results_found` | FISIS 금융통계 결과를 찾았는지 |
| `affiliate_policy_reference_loaded` | 계열사별 후보 기준이 로드됐는지 |
| `law_target_reference_loaded` | 법령 target 기준이 로드됐는지 |
| `financial_statistics_target_reference_loaded` | 금융통계 target 기준이 로드됐는지 |

---

## 8. FISIS 결과를 Intake에서 어떻게 해석하는가

> 참고: 이 기본 구조는 유지한다. 최신 운영 버전과 실제 수집 결과는 16장 이후의 `FISIS v1.4.5` 최종 검증 섹션에 정리한다.

FISIS v1.3 결과는 단순히 “데이터 있음/없음”으로 보지 않는다. Intake는 다음 구분을 유지한 채 bundle에 넣는다.

### 8.1 direct sample

특정 JB 계열사의 financeCd가 직접 선택되고, 그 financeCd로 `statisticsInfoSearch` 원자료 sample을 조회한 경우다.

예시:

```text
전북은행: A / 0010022 / 전북은행
광주은행: A / 0010019 / 광주은행
JB우리캐피탈: T / 0010267 / 제이비우리캐피탈㈜
JB자산운용: G / 0011974 / 제이비자산운용
JB금융지주: L / 0013406 / JB금융지주
```

### 8.2 sector context

해당 권역은 계열사 직접 sample이 아니라 업권 환경 source_ref로만 쓰는 경우다.

예시:

```text
JB우리캐피탈 K/N/C:
- K 리스사
- N 신기술금융사
- C 신용카드사

JB금융지주 A/K/G:
- A 은행권
- K 리스사
- G 자산운용사
```

이 값들은 계열사 직접 재무 수치가 아니라 업권 환경과 계열사 취급 여력 map으로 해석해야 한다.

### 8.3 sample no rows

공식 API source_ref와 financeCd는 있으나 해당 통계표 원자료 row가 비어 있는 경우다.

현재 주의할 대표 항목:

```text
JB자산운용 SG002 sample no rows
JB자산운용 SG102 sample no rows
```

이 항목은 JB Business Agent의 data gap과 required follow-up으로 넘어갈 수 있다.

---

## 9. 계열사별 Intake 수집 목적

### 전북은행 / 광주은행

수집 목적:

```text
딥테크 기업여신 검토 시 은행권의 대출 건전성, 연체율, 유동성, 자본적정성 환경을 반영한다.
```

주요 데이터:

```text
- 재무상태표
- 연결 재무상태표
- 손익계산서
- 부문별 손익
- 자본적정성
- 유동성
- 연체율
- 고정이하여신
- 유형별 대출채권
```

JB Business Agent 활용:

```text
- 전북은행/광주은행 기업여신 후보 의견
- 상환능력과 신용위험을 직접 계산하는 것이 아니라 은행권 취급 환경 context 제공
- Credit & Collateral, Finance, Risk Agent 결과와 결합
```

---

### JB우리캐피탈

수집 목적:

```text
딥테크 기업의 CAPEX, 장비 도입, 설비금융·리스 검토 시 여전업권 환경과 JB우리캐피탈 직접 할부금융사 context를 반영한다.
```

주요 데이터:

```text
- 할부금융사 재무상태표
- 비카드여전사 재무상태표 관련 source_ref
- 리스사 업권 source_ref
- 신기술금융사 업권 source_ref
- 신용카드사 참고 source_ref
- 여전업권 자산건전성
- 대출·리스 운용 현황
```

JB Business Agent 활용:

```text
- JB우리캐피탈 설비금융·리스 후보 의견
- Facility & Leasing Agent의 장비·잔존가치·CAPEX 판단 보조
- Risk 및 Credit & Collateral Agent 결과와 결합
```

---

### JB자산운용

수집 목적:

```text
자산운용 포트폴리오 편입 후보 검토 시 자산운용업권 안정성, 운용사 재무상태, 투자일임/집합투자업권 context를 반영한다.
```

주요 데이터:

```text
- 자산운용사 재무상태 source_ref
- 자산운용사 주요 영업활동 source_ref
- 투자일임 현황 source_ref
- 제이비자산운용 직접 financeCd sample 가능 항목
```

주의:

```text
SG002, SG102는 source_ref 또는 financeCd는 있으나 sample row가 없을 수 있다.
```

JB Business Agent 활용:

```text
- 포트폴리오 편입 가능성 보조 context
- Liquidity Agent의 거래대금, 시가총액, 편입한도 판단과 결합
- Valuation, Market, Risk Agent 결과와 결합
```

---

### JB인베스트먼트

수집 목적:

```text
FISIS 직접 수집이 아니라 Tech, Customer Contract, Valuation, Liquidity, Risk Agent 결과를 통해 전략투자 판단을 보조한다.
```

주요 데이터:

```text
- 특허/IP
- 핵심 기술
- 고객사 채택
- 사업화 근거
- 후속투자 가능성
- 회수 가능성
- 밸류에이션
- 유동성/exit 가능성
```

JB Business Intake는 이 데이터를 직접 API로 수집하지 않고 summary file hint로 연결한다.

---

### JB금융지주

수집 목적:

```text
그룹 차원의 자산 규모, 자본 구조, 연결 재무 안정성, 계열사 확장 여력, 공동검토 필요성을 확인한다.
```

주요 데이터:

```text
- 금융지주회사 재무상태
- 자본 구조
- BIS 기준 자기자본비율
- 기본자본 비율
- 보통주자본 비율
- 자기자본
- 위험가중자산
- 은행/리스/자산운용 업권 source_ref
```

JB Business Agent 활용:

```text
- 그룹 전략성
- 계열사 배분
- 그룹 리스크
- 계열사 취급 여력
- 공동검토 구조
- 내부통제 정합성
```

---

## 10. policy reference markdown

`jb_business_policy_reference.md`는 다음 정보를 담는다.

```text
- Candidate Labels
- Law API Targets
- Manual/Internal Targets
- 계열사별 후보 기준 요약
```

문서 내 표현은 항상 `JB Business Agent`로 통일한다. 오래된 표현인 `JB Business/Fit Agent`는 사용하지 않는다.

---

## 11. financial statistics reference markdown

`jb_business_financial_statistics_reference.md`는 다음 정보를 담는다.

```text
- FISIS API 수집 목적
- 계열사별 direct sample / sector context 정책
- financeCd 선택 기준
- 2021~최신 확정 분기 기간 정책
- 수집 대상 통계표
- sample no rows 해석 기준
- Auditor handoff 기준
```

---

## 12. Auditor handoff

JB Business Intake는 Auditor Step 3가 읽을 수 있도록 다음 자료를 bundle에 넣는다.

```text
- affiliate_policy_reference
- law_target_reference
- law_api_results
- financial_statistics_target_reference
- financial_statistics_results
- routing context
- deal role context
- agent summary hints
```

Auditor Step 3에서는 이 bundle 자체가 아니라, 이 bundle을 기반으로 생성된 `jb_business_agent_packet.json`의 다음 필드를 읽는 것이 핵심이다.

```text
affiliate_policy_precheck
law_policy_alignment
financial_statistics_alignment
routing_alignment
data_gaps
required_followups
dma_inputs
```

---

## 13. QA 체크리스트

Intake 실행 후 다음을 확인한다.

```text
[경로]
□ output path가 data/<field>/<company_dir>/jb_business/intake인지
□ data/<field>/<company>/...는 fallback으로만 쓰이는지

[입력 발견]
□ deal_role_found = true
□ jb_affiliate_router_found = true
□ law_api_results_found = true
□ financial_statistics_results_found = true
□ affiliate_policy_reference_loaded = true
□ law_target_reference_loaded = true
□ financial_statistics_target_reference_loaded = true

[FISIS]
□ financial_statistics_results.client_version이 v1.3인지
□ period.startBaseMm = 202103인지
□ direct_sample_part_divs와 sector_context_part_divs가 구분되어 있는지
□ JB우리캐피탈 K/N/C가 직접 sample로 오해되지 않는지
□ JB금융지주 A/K/G가 직접 sample로 오해되지 않는지
□ JB자산운용 financeCd가 0011974로 잡히는지

[Agent 연결]
□ agent_summary_file_hints에 jb_business 자기 자신이 required missing으로 잡히지 않는지
□ 다른 Specialist Agent summary가 없으면 data gap으로 넘길 수 있는지
```

---

## 14. 현재 남은 작업

JB Business Intake는 현재 MVP 기준으로 필요한 bundle 생성 기능을 갖추고 있다. 다음 작업은 Intake보다 후단 연결이 중심이다.

```text
1. Auditor Step 3에서 JB Business Agent packet을 명시적으로 읽도록 보강
2. Auditor Step 4 DMA Reconciliation에서 jb_business dma_inputs 반영
3. Chair 보고서에서 Auditor 최종 판단과 JB Business Agent 후보 의견 구분 표시
4. 다른 Specialist Agent summary 보강
5. JB자산운용 SG002/SG102 sample no rows에 대한 공식 보조 출처 확인
```

---

## 15. 개발 원칙

```text
- Intake는 최종 판단하지 않는다.
- Intake는 데이터와 reference를 묶는 역할만 수행한다.
- 출력 경로는 company_dir 기준으로 통일한다.
- 표시명 경로는 fallback 읽기용으로만 둔다.
- source_ref와 sample row를 구분한다.
- direct sample과 sector context를 구분한다.
- 공식 API에서 비어 있는 값은 억지로 채우지 않는다.
- API key는 원문 저장하지 않는다.
- Agent 이름은 JB Business Agent로만 쓴다.
```

---
---

---

## 16. 최신 운영 상태: 2026-06-06 00:00 기준

이 섹션은 최신 `team-a-JB-main(9).zip` 실행 결과를 반영한다. 기존 1~15번의 Intake 설계 원칙은 유지한다. 다만 과거 FISIS v1.3/v1.4.x와 Law API v1.3 부록은 아래 최신 상태로 통합한다.

### 16.1 Intake 최종 정상 판정

| 확인 항목 | 최신 값 | 해석 |
|---|---|---|
| Intake version | `jb_business_intake_bundle_v1.3_financial_statistics_results` | Law/FISIS 결과 포함 bundle 구조 유지 |
| status | `BUNDLE_READY` | 정상 |
| company_dir | `nepes` | canonical path 기준 정상 |
| company | `네패스` | 표시명 정상 |
| field | `반도체` | 업종 정상 |
| deal_role_found | `true` | 0단계 role context 연결 |
| jb_affiliate_router_found | `true` | 1단계 계열사 라우팅 연결 |
| law_api_results_found | `true` | Law API v1.3.1 결과 연결 |
| financial_statistics_results_found | `true` | FISIS v1.4.5 결과 연결 |
| affiliate_policy_reference_loaded | `true` | 계열사 정책 reference 로드 |
| law_target_reference_loaded | `true` | 법령 target reference 로드 |
| financial_statistics_target_reference_loaded | `true` | FISIS target reference 로드 |

### 16.2 최신 upstream 파일

| 입력 | 최신 경로 | 설명 |
|---|---|---|
| Deal Role | `data/반도체/네패스/deal_role/deal_role_policy_context.json` | `R2_FACILITY_LEASING_FINANCE` 판정, 설비금융·리스 trigger |
| JB Affiliate Router | `data/반도체/nepes/jb_affiliate_router/jb_affiliate_routing_context.json` | JB우리캐피탈 primary, 전북/광주 secondary, JB금융지주 group coordinator |
| Law API results | `data/반도체/nepes/jb_business/law_api_results.json` | fetched target 10건 + manual/public disclosure target 4건 |
| FISIS results | `data/반도체/nepes/jb_business/financial_statistics_results.json` | FISIS source_ref 385건, compact sample 37건 |
| Policy reference | `src/jb_business_agent/affiliate_policy.py` 등 | 계열사별 판단 기준 |
| Law target reference | `src/jb_business_agent/law_targets.py` | 법령·감독규정·공개문서 fallback target |
| FISIS target reference | `src/jb_business_agent/financial_statistics_targets.py
src/jb_business_agent/group_strategy_targets.py` | 업권별 FISIS target |

---

## 17. Intake 데이터 흐름 구조

```mermaid
flowchart TD
    DR[deal_role_policy_context.json\nprimary_role=R2_FACILITY_LEASING_FINANCE] --> IN[JB Business Intake]
    RT[jb_affiliate_routing_context.json\nJB우리캐피탈 primary\n전북·광주 secondary\nJB금융지주 group coordinator] --> IN

    LT[law_targets.py] --> LAW[law_api_results.json\nfetched_targets 10\nmanual_reference_targets 4]
    FT[financial_statistics_targets.py] --> FISIS[financial_statistics_results.json\nsource_ref 385\ncompact sample 37]

    LAW --> IN
    FISIS --> IN
    SP[Specialist packet hints\nfinance/tech/valuation/market/macro found\ncredit_collateral/facility/customer/liquidity/risk missing] --> IN

    IN --> B[jb_business_intake_bundle.json]
    IN --> M[jb_business_intake_manifest.json]
    IN --> PR[jb_business_policy_reference.md]
    IN --> FR[jb_business_financial_statistics_reference.md]

    B --> AG[JB Business Agent]
    PR --> AG
    FR --> AG
    AG --> PK[jb_business_agent_packet.json]
    PK --> AU[Auditor Step 3/4]
```

---

## 18. 최신 Law API 데이터가 Intake에 들어오는 방식

### 18.1 fetched_targets 10건

Intake는 `law_api_results.law_api_results.fetched_targets`를 읽어 법령/API source_ref를 bundle에 포함한다.

| 계열사 | reference_name | api_target | Intake에서의 의미 |
|---|---|---|---|
| 전북은행 | 은행업감독업무시행세칙 제48조 | `admrul` | 은행 기업여신 심사·승인·사후관리 기준 |
| 광주은행 | 은행업감독업무시행세칙 제48조 | `admrul` | 은행 기업여신 심사·승인·사후관리 기준 |
| JB우리캐피탈 | 여신전문금융업감독규정 | `admrul` | 설비금융·리스·자산건전성 감독규정 기준 |
| JB금융지주 | 금융지주회사법 시행령 제11조 | `law` | 그룹 전략·자회사 업무지원 근거 |
| JB금융지주 | 금융지주회사감독규정 | `admrul` | 금융지주회사 감독·위험관리·자회사 관리 기준 |
| JB금융지주 | 금융회사의 지배구조에 관한 법률 | `law` | 지배구조·내부통제·위험관리 기준 |
| JB금융지주 | 금융회사의 지배구조에 관한 법률 시행령 | `law` | 지배구조법 세부 기준 |
| JB금융지주 | 금융회사지배구조감독규정 | `admrul` | 지배구조 내부규범·공시·위험관리 기준 |
| JB금융지주 | 금융소비자 보호에 관한 법률 | `law` | 금융소비자 보호·판매행위 준수 기준 |
| JB금융지주 | 금융소비자 보호에 관한 감독규정 | `admrul` | 금융소비자보호 감독규정상 내부통제·분쟁 예방 |

### 18.2 manual_reference_targets 4건

아래 4건은 법령 API 직접 조회 대상이 아니라, JB금융그룹 공개문서 또는 내부 기준으로 보강해야 하는 reference target이다. Intake는 이들을 `Manual/Internal Targets`로 policy reference markdown에 기록한다.

| target_id | reference_name | reference_type | 수집/연결 방식 |
|---|---|---|---|
| `jb_financial_group_internal_control_reference` | 내부통제규정 및 그룹 위험관리 기준 | `internal_control_reference` | 내부 정책 table 또는 공개 위험관리 설명과 연결 |
| `jb_financial_group_governance_report_public_disclosure` | JB금융그룹 지배구조 보고서 | `public_disclosure_governance_report` | JB금융그룹 홈페이지/경영공시/지배구조 보고서 PDF |
| `jb_financial_group_esg_environment_social_risk_public_disclosure` | JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준 | `public_disclosure_esg_report` | ESG 보고서/지속가능경영보고서/환경·사회 리스크 관리 문서 |
| `jb_financial_group_ir_management_disclosure_reference` | JB금융그룹 IR/경영공시 | `public_disclosure_ir_management` | IR 자료/경영공시/사업보고서/그룹 전략 자료 |

### 18.3 policy reference markdown 반영

`jb_business_policy_reference.md`에는 다음처럼 표시되어야 한다.

```text
## Law API Targets
- JB우리캐피탈: 여신전문금융업감독규정 ...
- 전북은행: 은행업감독업무시행세칙 제48조 ...
- 광주은행: 은행업감독업무시행세칙 제48조 ...
- JB금융지주: 금융지주회사법 시행령 제11조 ...
- JB금융지주: 금융지주회사감독규정 ...
- JB금융지주: 금융회사의 지배구조에 관한 법률 ...
- JB금융지주: 금융회사의 지배구조에 관한 법률 시행령 ...
- JB금융지주: 금융회사지배구조감독규정 ...
- JB금융지주: 금융소비자 보호에 관한 법률 ...
- JB금융지주: 금융소비자 보호에 관한 감독규정 ...

## Manual/Internal Targets
- JB금융지주: 내부통제규정 및 그룹 위험관리 기준
- JB금융지주: JB금융그룹 지배구조 보고서
- JB금융지주: JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준
- JB금융지주: JB금융그룹 IR/경영공시
- JB자산운용: 금융투자회사 컴플라이언스 매뉴얼
- JB인베스트먼트: 기술/IP·시장성·사업화·회수 가능성 기반 전략투자 검토 기준
```

---

## 19. 최신 FISIS 데이터가 Intake에 들어오는 방식

### 19.1 요약

| 계열사 | sample 수 | Intake 연결 목적 |
|---|---:|---|
| 전북은행 | 10 | 은행 기업여신 여력, 건전성, 유동성, 대출채권 구조 |
| 광주은행 | 10 | 은행 기업여신 여력, 건전성, 유동성, 대출채권 구조 |
| JB우리캐피탈 | 6 | 비카드여전사 재무상태, 자산건전성, 대출·리스 운용 |
| JB자산운용 | 4 | 자산운용사 재무상태, 업권 안정성 |
| JB금융지주 | 7 | 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사 취급 여력 |
| JB인베스트먼트 | 0 | FISIS 직접 target이 아니라 Specialist linkage 중심 |

### 19.2 listNo별 연결

| 계열사 | listNo |
|---|---|
| 전북은행 | `SA023`, `SA004`, `SA029`, `SA030`, `SA014`, `SA018`, `SA040`, `SA044`, `SA041`, `SA045` |
| 광주은행 | `SA023`, `SA004`, `SA029`, `SA030`, `SA014`, `SA018`, `SA040`, `SA044`, `SA041`, `SA045` |
| JB우리캐피탈 | `ST103`, `ST104`, `ST117`, `ST021`, `ST109`, `ST114` |
| JB자산운용 | `SG202`, `SG038`, `SG025`, `SG033` |
| JB금융지주 | `SL003`, `SL004`, `SL008`, `SL026`, `SL009`, `SL006`, `SL007` |

### 19.3 Intake가 만든 financial statistics reference

`jb_business_financial_statistics_reference.md`는 다음 target을 요약한다.

```text
- JB우리캐피탈: 설비금융·리스·기업금융 / specialized_credit_finance_statistics
- 전북은행: 은행 기업여신 / banking_sector_statistics
- 광주은행: 은행 기업여신·지역/중소기업 금융지원 / banking_sector_statistics
- JB금융지주: 그룹 전략·계열사 배분·공동검토 / financial_holding_group_statistics
- JB자산운용: 자산운용 포트폴리오 편입 / asset_management_sector_statistics
- JB인베스트먼트: FISIS 직접 target 없음. Tech, Customer Contract, Valuation, Liquidity, Risk, Market, Macro output linkage 중심
```

---

## 20. Intake 산출물이 Agent에서 쓰이는 방식

```mermaid
flowchart LR
    B[jb_business_intake_bundle.json] --> LA[law_policy_alignment]
    B --> FA[financial_statistics_alignment]
    B --> RA[routing_alignment]
    B --> SA[specialist_agent_coverage]

    LA --> AP[affiliate_policy_precheck]
    FA --> AP
    RA --> AP
    SA --> AP

    AP --> OUT[jb_business_agent_packet.json]
    FA --> MS[metric_snapshots\nfinancial_statistics_compact_samples]
    LA --> SR[source_refs\nlaw_api 10건]
    MS --> OUT
    SR --> OUT

    OUT --> AU3[Auditor Step 3]
    OUT --> AU4[Auditor Step 4]
```

Agent packet에서 최신 확인된 key finding은 다음과 같다.

```text
- 전체 계열사 후보 6개에 대해 preliminary candidate opinion 생성
- active 라우팅 계열사 4개: JB우리캐피탈, 전북은행, 광주은행, JB금융지주
- 법령/API source_ref 10건 연결
- FISIS source_ref 385건 연결
- FISIS compact sample 37건 정규화
- Specialist Agent summary coverage 5/10
- deferred/unrouted 계열사 후보: JB자산운용, JB인베스트먼트
```

---

## 21. 최신 Recollection Audit 결과

| 항목 | 최신 값 |
|---|---:|
| total_items | 25 |
| recollection_needed_count | 19 |
| P1 | 14 |
| P2 | 5 |
| INFO | 6 |
| missing_specialist_summary | 19 |
| collected_usable | 5 |
| manual_agent_output_linkage | 1 |

### 21.1 P1 우선 보강

| Agent | 건수 | 대상 |
|---|---:|---|
| Risk | 6 | 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 |
| Credit & Collateral | 3 | 전북은행, 광주은행, JB우리캐피탈 |
| Customer Contract | 3 | 전북은행, 광주은행, JB인베스트먼트 |
| Facility & Leasing | 1 | JB우리캐피탈 |
| Liquidity | 1 | JB자산운용 |

### 21.2 P2 후속 보강

| Agent | 건수 | 대상 |
|---|---:|---|
| Liquidity | 2 | JB금융지주, JB인베스트먼트 |
| Credit & Collateral | 1 | JB금융지주 |
| Facility & Leasing | 1 | JB금융지주 |
| Customer Contract | 1 | JB우리캐피탈 |

---

## 22. 실행 및 검증 명령어

### 22.1 Law API 전체 재수집

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"
$env:LAW_OPEN_API_OC = "발급받은_국가법령정보센터_OC"

python -m jb_business_agent.law_api_client `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --affiliates 전북은행,광주은행,JB우리캐피탈,JB금융지주 `
  --fetch-detail `
  --max-items 10
```

### 22.2 FISIS 전체 재수집

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"
$env:FISIS_API_KEY = "발급받은_FISIS_인증키"

python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --affiliates 전북은행,광주은행,JB우리캐피탈,JB자산운용,JB금융지주 `
  --fetch-statistics `
  --max-rows 6000 `
  --json
```

### 22.3 Intake/Agent만 재생성

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --skip-network `
  --json
```

### 22.4 Recollection Audit 재생성

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.recollection_audit `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

### 22.5 Manual/public disclosure target 확인

```powershell
$lawPath = "data\반도체\nepes\jb_business\law_api_results.json"
$law = [System.IO.File]::ReadAllText((Resolve-Path $lawPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$law.law_api_results.manual_reference_targets |
  Where-Object { $_.affiliate -eq "JB금융지주" } |
  Select-Object target_id, reference_name, api_target, reference_type, article_hint |
  Format-Table -AutoSize
```

---

## 23. Intake README 운영 원칙

```text
- 기존 Intake 설계 원칙은 유지한다.
- 출력 경로는 company_dir 기준으로 유지한다.
- 표시명 경로는 fallback 읽기용으로만 둔다.
- Law API fetched target과 manual/public disclosure target을 구분한다.
- FISIS source_ref와 statisticsInfoSearch sample을 구분한다.
- JB인베스트먼트는 FISIS 직접 target이 아니라 Specialist output linkage 중심이다.
- Intake는 최종 판단을 하지 않고, JB Business Agent가 읽을 bundle만 생성한다.
```


---

## 24. JB금융지주 그룹 전략성 public disclosure intake 보강 v1.4.1

### 24.1 최신 정상 판정: 2026-06-06 01:27 기준

`jb_business_intake`는 v1.4.1부터 `group_strategy_results.json` payload를 readiness 표시만 하는 것이 아니라 실제 bundle 안에 포함한다. 이 변경은 v1.0에서 발견된 packet 반영 실패를 해결하기 위한 bridge 수정이다.

정상 실행 시 기대값은 다음과 같다.

```text
intake_version = jb_business_intake_bundle_v1.4.1_group_strategy_payload_included
status = BUNDLE_READY
intake_readiness.group_strategy_results_found = true
intake_readiness.group_strategy_target_reference_loaded = true
upstream_files.group_strategy_results_json = data/<field>/<company_dir>/jb_business/group_strategy_results.json
output_files.group_strategy_results_json = data/<field>/<company_dir>/jb_business/group_strategy_results.json
```

이 상태가 되어야 `rules.py`가 `group_strategy_results`를 읽고, Agent packet에서 `alignment_status=source_ref_available`, `has_usable_source_ref=true`, `jb_group_public_disclosure source_ref 6건`으로 반영할 수 있다.

### 24.2 보강 목적

기획안 Step 2의 `[JB금융지주] 그룹 전략성` 항목은 다음 데이터를 요구한다.

- 반도체·딥테크와 미래금융/기업금융/투자사업 연결성
- JB 사업방향/공모전 정의 1:1 매칭
- 기업금융 연결성: 계열사 기준
- 투자사업 연결성: 계열사 기준

이 항목은 FISIS 수치만으로 해결되지 않는다. FISIS는 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사 취급 여력 map을 제공하지만, “JB 사업방향/공모전 정의와 1:1 매칭”은 JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG 공개문서와 라우팅 결과를 함께 묶어야 한다.

따라서 JB Business Intake는 `group_strategy_results.json`을 upstream으로 읽고, 그 payload를 `jb_business_intake_bundle.json` 안에 넣어 Agent가 읽을 수 있게 한다.

### 24.3 추가 upstream 파일

```text
data/<field>/<company_dir>/jb_business/group_strategy_results.json
data/<field>/<company_dir>/jb_business/group_strategy_results.md
```

생성 담당은 다음 모듈이다.

```text
src/jb_business_agent/group_strategy_client.py
```

이 파일은 다음 입력을 묶어 public disclosure 기반 그룹 전략성 매핑 결과를 만든다.

```text
1. JB금융그룹 공식 public disclosure target 6건
2. deal_role_policy_context.json
3. jb_affiliate_routing_context.json
4. law_api_results.json
5. financial_statistics_results.json
```

### 24.4 Intake readiness와 bundle payload

v1.4.1 기준 readiness는 다음 key를 포함한다.

```json
{
  "deal_role_found": true,
  "jb_affiliate_router_found": true,
  "law_api_results_found": true,
  "financial_statistics_results_found": true,
  "group_strategy_results_found": true,
  "affiliate_policy_reference_loaded": true,
  "law_target_reference_loaded": true,
  "financial_statistics_target_reference_loaded": true,
  "group_strategy_target_reference_loaded": true
}
```

v1.4.1의 핵심은 readiness뿐 아니라 payload를 포함하는 것이다.

```json
{
  "group_strategy_results": {
    "agent": "jb_business_group_strategy_client",
    "client_version": "jb_group_strategy_client_v1.0_public_disclosure_strategy_alignment",
    "status": "GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY",
    "group_strategy_results": {
      "collected_targets": ["공식 public disclosure target 6건"],
      "strategy_alignment": {
        "JB금융지주": {
          "alignment_status": "source_ref_available",
          "has_usable_source_ref": true
        }
      }
    }
  },
  "group_strategy_target_reference": {
    "official_public_disclosure_targets": ["공식 공개문서 target 6건"]
  }
}
```

`upstream_files`와 `checked_paths`에도 다음 경로가 남아야 한다.

```json
{
  "group_strategy_results_json": "C:\\Agent_6.9\\data\\반도체\\nepes\\jb_business\\group_strategy_results.json"
}
```

### 24.5 최신 Intake 데이터 흐름 구조

```mermaid
flowchart TD
    subgraph U[Upstream official and project artifacts]
        A[deal_role_policy_context.json<br/>primary_role=R2]
        B[jb_affiliate_routing_context.json<br/>계열사 라우팅]
        C[law_api_results.json<br/>법령/API 10건<br/>내부통제·지배구조·금융소비자보호]
        D[financial_statistics_results.json<br/>FISIS source_ref 385건<br/>compact sample 37건]
        E[group_strategy_results.json<br/>JB금융지주 public disclosure source_ref 6건]
    end

    subgraph R[Static references]
        F[affiliate_policy.py]
        G[law_targets.py]
        H[financial_statistics_targets.py]
        I[group_strategy_targets.py]
    end

    subgraph I2[JB Business Intake]
        J[runner.py<br/>v1.4.1 payload included]
        K[jb_business_intake_bundle.json<br/>BUNDLE_READY]
        L[jb_business_policy_reference.md]
        M[jb_business_financial_statistics_reference.md]
        N[jb_business_intake_manifest.json]
    end

    subgraph A2[JB Business Agent]
        O[rules.py<br/>group strategy bundle bridge]
        P[jb_business_agent_packet.json]
        Q[group_strategy_alignment<br/>source_ref_available]
        R2[JB금융지주 precheck source_refs<br/>jb_group_public_disclosure 6건]
    end

    A --> J
    B --> J
    C --> J
    D --> J
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J
    J --> K
    J --> L
    J --> M
    J --> N
    K --> O
    O --> P
    P --> Q
    P --> R2
```

### 24.6 공식 공개문서 target 6건

| source_ref | 역할 |
|---|---|
| JB금융그룹 Investor Relations / 계열사 사업 방향 | 계열사별 사업 렌즈를 그룹 전략성과 연결 |
| JB금융그룹 공시자료 / DART 연계 공시 | 사업보고서, 분기보고서, IR 안내공시, 경영공시 원천 연결 |
| JB금융그룹 사업보고서 / 영업보고서 | 사업 내용, 영업 현황, 내부통제, 계열사 현황 확인 |
| JB금융그룹 지배구조 공시 | 이사회, 위원회, 책무구조, 내부통제, 위험관리 확인 |
| JB금융그룹 ESG 보고서 | 책임금융, 환경·사회 리스크, 지속가능경영 확인 |
| JB금융그룹 ESG 정책 및 가이드라인 | 기업금융·투자사업·자산운용 후보의 ESG/환경사회 리스크 조건 확인 |

### 24.7 JB금융지주 항목별 intake 판정

| 항목 | Intake 기준 판정 | 설명 |
|---|---|---|
| 그룹 전략성 | 수집/연결 완료 | `group_strategy_results.strategy_alignment.JB금융지주`에 들어감 |
| 기업금융 연결성 | 수집/연결 완료 | 전북은행·광주은행·JB우리캐피탈 active route와 공식 공개문서 source_ref를 연결 |
| 투자사업 연결성 | JB Business 기준 수집/연결 완료 | JB자산운용·JB인베스트먼트 투자사업 축을 source_ref로 보존. 단 최종 투자 판단은 Liquidity/Risk/Customer Contract 등 Specialist summary 필요 |
| JB 사업방향/공모전 정의 1:1 매칭 | 수집/연결 완료 | official public disclosure target과 router/deal_role을 연결해 Agent packet으로 전달 |

### 24.8 실행 순서

`financial_statistics_flow` v1.1부터는 `group_strategy_client`가 자동 실행된다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --skip-network `
  --json
```

단독으로 생성하려면 다음을 실행한다.

```powershell
python -m jb_business_agent.group_strategy_client `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

그 뒤 Intake만 다시 만들 수도 있다.

```powershell
python -m data_intake.jb_business_intake.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

### 24.9 Intake 확인 명령

```powershell
$bundlePath = "data\반도체\nepes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText(
  (Resolve-Path $bundlePath),
  [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$bundle.intake_version
$bundle.intake_readiness.group_strategy_results_found
$bundle.intake_readiness.group_strategy_target_reference_loaded
$bundle.upstream_files.group_strategy_results_json
$bundle.group_strategy_results.status
$bundle.group_strategy_results.group_strategy_results.strategy_alignment."JB금융지주".alignment_status
$bundle.group_strategy_results.group_strategy_results.strategy_alignment."JB금융지주".has_usable_source_ref
$bundle.group_strategy_results.group_strategy_results.collected_targets.Count
```

정상 기대값은 다음과 같다.

```text
intake_version = jb_business_intake_bundle_v1.4.1_group_strategy_payload_included
group_strategy_results_found = True
group_strategy_target_reference_loaded = True
status = GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY
alignment_status = source_ref_available
has_usable_source_ref = True
collected_targets.Count = 6
```

### 24.10 Agent packet 확인 명령

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText(
  (Resolve-Path $packetPath),
  [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$packet.group_strategy_alignment."JB금융지주" |
  Select-Object alignment_status, has_usable_source_ref, group_strategy

$packet.affiliate_policy_precheck."JB금융지주".source_refs |
  Where-Object { $_.source_type -eq "jb_group_public_disclosure" } |
  Select-Object target_id, reference_name, official_url
```

정상 기대값은 다음과 같다.

```text
alignment_status = source_ref_available
has_usable_source_ref = True
source_type = jb_group_public_disclosure
source_ref count = 6
```

### 24.11 운영 경계

Intake가 해결하는 것은 `group_strategy_results.json`을 Agent가 읽을 수 있도록 bundle에 포함하는 것이다. Intake는 최종 판단을 하지 않는다.

```text
Intake가 하는 일:
- group_strategy_results.json 존재 확인
- group_strategy_target_reference 로드
- payload를 jb_business_intake_bundle.json에 포함
- upstream_files/checked_paths/output_files에 경로 기록

Agent가 하는 일:
- group_strategy_results payload를 읽음
- JB금융지주 group_strategy_alignment 생성
- source_type=jb_group_public_disclosure source_ref 6건을 precheck에 연결
- metric_snapshots와 key_findings에 반영

Auditor/Chair가 하는 일:
- Specialist summary와 충돌 여부 확인
- 최종 승인/조건부 승인/유보·보완요청/부결 판단
```
