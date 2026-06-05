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
- affiliate_policy reference
- law_target reference
- financial_statistics_target reference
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

### 3.5 정책 reference

코드에서 직접 로드한다.

```text
src/jb_business_agent/affiliate_policy.py
src/jb_business_agent/law_targets.py
src/jb_business_agent/financial_statistics_targets.py
```

역할:

```text
affiliate_policy.py
-> 계열사별 후보 판단 기준

law_targets.py
-> 법령/API 조회 target과 manual/internal reference

financial_statistics_targets.py
-> FISIS 수집 target과 direct sample / sector context 정책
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

## 8. FISIS v1.3 결과를 Intake에서 어떻게 해석하는가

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

## 16. 최신 운영 상태: JB Business Intake v1.3 + FISIS v1.4.5

이 섹션은 2026-06-05 최신 실행 기준으로 기존 Intake README를 보충한다. 기존 1~15번 섹션의 경로 원칙과 decision boundary는 유지한다.

최신 Intake 실행 결과는 다음 상태를 기대한다.

```text
intake_version = jb_business_intake_bundle_v1.3_financial_statistics_results
status = BUNDLE_READY
company_dir = nepes
company = 네패스
field = 반도체
canonical_company_root = C:\Agent_6.9\data\반도체\nepes
```

readiness 기준:

```text
deal_role_found = true
jb_affiliate_router_found = true
law_api_results_found = true
financial_statistics_results_found = true
affiliate_policy_reference_loaded = true
law_target_reference_loaded = true
financial_statistics_target_reference_loaded = true
```

---

## 17. Intake 데이터 흐름 구조

JB Business Intake는 데이터를 새로 판단하지 않는다. 이미 생성된 upstream output과 reference를 묶어 JB Business Agent가 읽을 수 있는 bundle을 만든다.

```mermaid
flowchart TD
    A[deal_role_policy_context.json\n업무 역할 R1~R6] --> I[JB Business Intake]
    B[jb_affiliate_routing_context.json\n계열사 후보 라우팅] --> I
    C[law_api_results.json\n법령/감독규정 source_ref] --> I
    D[financial_statistics_results.json\nFISIS v1.4.5] --> I
    E[affiliate_policy.py\n계열사 정책 기준] --> I
    F[law_targets.py\n법령 target reference] --> I
    G[financial_statistics_targets.py\nFISIS target reference] --> I
    H[Specialist Agent summary hints\nfinance/tech/valuation/market/macro 등] --> I

    I --> J[jb_business_intake_bundle.json]
    I --> K[jb_business_intake_bundle.md]
    I --> L[jb_business_intake_manifest.json]
    I --> M[jb_business_policy_reference.md]
    I --> N[jb_business_financial_statistics_reference.md]

    J --> O[JB Business Agent]
    O --> P[Auditor Step 3 Policy/Affiliate Fit]
```

canonical write path는 항상 `company_dir` 기준이다.

```text
data/반도체/nepes/jb_business/intake/
```

표시명 경로는 fallback read only로만 사용한다.

```text
data/반도체/네패스/...
```

---

## 18. 최신 입력 파일과 연결 방식

최신 네패스 기준 upstream은 다음과 같이 연결된다.

| 입력 | 경로 | Intake 내 역할 |
|---|---|---|
| deal_role | `data/<field>/<company 또는 company_dir>/deal_role/deal_role_policy_context.json` | R2 설비금융·리스 등 primary role 확인 |
| jb_affiliate_router | `data/<field>/<company_dir>/jb_affiliate_router/jb_affiliate_routing_context.json` | JB우리캐피탈 primary, 전북/광주 secondary, JB금융지주 group coordinator 등 라우팅 확인 |
| law_api_results | `data/<field>/<company_dir>/jb_business/law_api_results.json` | 은행업감독업무시행세칙, 여신전문금융업감독규정, 금융지주회사법 시행령 등 source_ref 제공 |
| financial_statistics_results | `data/<field>/<company_dir>/jb_business/financial_statistics_results.json` | FISIS v1.4.5 금융업권 데이터 제공 |
| references | `src/jb_business_agent/*.py` | 정책·법령·FISIS target reference를 markdown으로 변환 |

최신 FISIS 결과는 다음 버전을 기준으로 한다.

```text
client_version = jb_business_financial_statistics_api_client_v1.4.5_jb_capital_direct_sample_expansion
target_version = jb_business_financial_statistics_targets_v1.4.5_jb_capital_direct_sample_expansion_policy
network_mode = live_discovery_and_sample_fetch
period = 202103 ~ 202603
term = Q
max_rows = 6000
```

---

## 19. 계열사별 Intake에 들어오는 FISIS 데이터

### 19.1 전북은행 / 광주은행

Intake는 은행권 FISIS 결과를 다음 목적에 연결한다.

```text
- 기업여신 검토 시 은행권 대출 건전성 확인
- 연체율, 고정이하여신, 유형별 대출채권 확인
- 유동성, 자본적정성, 손익/부문별 손익 확인
- 전북은행/광주은행이 설비금융·시설자금 공동검토 후보인지 설명하는 보조 근거 제공
```

주요 listNo:

```text
SA003, SA004, SA021, SA022, SA023, SA024,
SA029~SA033, SA014, SA018, SA040, SA041, SA044~SA047
```

### 19.2 JB우리캐피탈

v1.4.5부터 Intake에는 JB우리캐피탈의 direct sample이 더 구체적으로 들어온다.

```text
ST103 비카드여전/할부금융사 재무상태표 자산
ST104 비카드여전/할부금융사 재무상태표 부채 및 자본
ST117 여전업 자산건전성, 연체채권비율
ST021 부문별 자산현황, 대출채권
ST109 부문별 자산현황, 리스자산
ST114 부문별 손익, 리스부문
```

이 데이터는 JB Business Agent에서 다음 판단 맥락으로 사용된다.

```text
- JB우리캐피탈이 설비금융·리스 후보로 검토될 수 있는 업권/회사 여력 context
- 비카드여전사 자산·부채·자본 구조
- 리스자산·대출채권 운용 현황
- 자산건전성·연체채권비율
```

### 19.3 JB자산운용

Intake는 JB자산운용을 active route가 아니라 deferred 후보로 받는다. 다만 FISIS에서는 자산운용사 재무상태와 업권 안정성 context를 보유한다.

```text
SG202 자산운용사 재무상태
SG038 / SG025 / SG033 관련 업권 안정성 proxy
```

과거 no rows 표는 반복 재호출하지 않는다.

```text
SG208 / SG102 / SG002 / SG004 = legacy/대체표
SG205 = 관련 최신 FISIS 표로 해결 처리
```

### 19.4 JB금융지주

Intake는 JB금융지주를 group coordinator로 받는다. FISIS 금융지주회사 직접 sample은 다음을 포함한다.

```text
SL003 요약연결재무상태표(자산)
SL004 요약연결재무상태표(부채 및 자본)
SL006 요약연결손익계산서
SL007 요약연결현금흐름표
SL008 자본적정성
SL009 여신건전성
SL026 자본적정성현황
```

`L-D`, `G-P` 같은 공식 미지원 조합은 Intake에서 미수집 실패로 키우지 않고, JB Business Agent가 notes/fallback으로 해석하게 둔다.

### 19.5 JB인베스트먼트

JB인베스트먼트는 FISIS 직접 target이 아니다. Intake는 다음 Specialist Agent 결과를 연결할 준비만 한다.

```text
Tech/IP
Customer Contract
Valuation
Liquidity
Risk
```

---

## 20. Intake 산출물이 Agent에서 쓰이는 방식

```mermaid
flowchart LR
    A[jb_business_intake_bundle.json] --> B[rules.py]
    B --> C[affiliate_policy_precheck]
    B --> D[law_policy_alignment]
    B --> E[financial_statistics_alignment]
    B --> F[metric_snapshots]
    B --> G[data_gaps]
    B --> H[required_followups]
    B --> I[dma_inputs]

    C --> J[jb_business_agent_packet.json]
    D --> J
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J
```

중요한 점은 Intake가 결론을 내지 않는다는 것이다.

```text
intake_makes_final_decision = false
intake_generates_candidate_label = false
jb_business_agent_generates_preliminary_affiliate_opinion = true
auditor_final_decision_owner = true
chair_final_report_owner = true
```

---

## 21. 실행 및 검증 명령어

### 21.1 FISIS + Intake + Agent 전체 실행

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

### 21.2 Intake bundle 확인

```powershell
$bundlePath = "data\반도체\nepes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText(
  (Resolve-Path $bundlePath),
  [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$bundle.status
$bundle.intake_version
$bundle.intake_readiness
$bundle.upstream_files
```

### 21.3 JB우리캐피탈 direct sample 확인

```powershell
$fsPath = "data\반도체\nepes\jb_business\financial_statistics_results.json"
$fs = [System.IO.File]::ReadAllText(
  (Resolve-Path $fsPath),
  [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$capital = $fs.financial_statistics_results.fetched_targets |
  Where-Object { $_.affiliate -eq "JB우리캐피탈" }

$capital.statistics_samples |
  Select-Object metric_id, list_no, lookup_status, total_count, finance_cd, finance_nm |
  Format-Table -AutoSize
```

정상 기대값은 `ST103`, `ST104`, `ST117`, `ST021`, `ST109`, `ST114`가 모두 `success`로 나오는 것이다.

### 21.4 Recollection Audit 확인

```powershell
python -m jb_business_agent.recollection_audit `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

최신 기대 상태:

```text
P0 없음
P3 truncation 없음
P1 required missing_specialist_summary 14건
P2 supporting/policy 보강 6건
INFO 6건
```

---

## 22. 현재 남은 Intake 관점 보강 대상

Intake 관점에서 FISIS 원천 수집은 닫혔지만, Agent packet 품질을 올리려면 아래 Specialist summary가 들어와야 한다.

| 우선순위 | 보강 대상 | 필요 이유 |
|---|---|---|
| P1 | Risk summary 6건 | 모든 계열사 후보의 hard gate. 감사의견, 소송, 제재, 거래정지, 불성실공시 필요 |
| P1 | Credit & Collateral summary 3건 | 전북은행·광주은행·JB우리캐피탈 여신/담보 검토에 필요 |
| P1 | Facility & Leasing summary 1건 | JB우리캐피탈 설비금융·리스 검토에 필요 |
| P1 | Customer Contract summary 3건 | 전북은행·광주은행·JB인베스트먼트의 상환재원/매출 파이프라인 확인에 필요 |
| P1 | Liquidity summary 1건 | JB자산운용 편입 가능성·유동성 확인에 필요 |
| P2 | JB금융지주 내부통제·지배구조·금융소비자보호 | 그룹 관제 및 정책 정합성 보강 |

---

## 23. README 운영 원칙

```text
- 기존 Intake 경로 원칙은 유지한다.
- 새 산출물은 company_dir 기준 경로에 쓴다.
- 표시명 경로는 fallback read only로 둔다.
- Intake는 최종 판단을 하지 않는다.
- FISIS no rows/unsupported category는 임의 수치로 채우지 않는다.
- API 키는 README와 로그에 원문으로 남기지 않는다.
- v1.4.5 이후 변경 사항은 이 섹션 아래에 누적한다.
```

