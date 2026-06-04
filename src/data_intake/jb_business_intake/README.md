# JB Business Intake

`JB Business Intake`는 JB Business Agent가 읽을 입력 bundle을 생성하는 모듈이다.  
이 모듈은 최종 판단을 하지 않고, 계열사별 정책·법령·금융통계·다른 Specialist Agent summary를 하나의 입력 묶음으로 정리한다.

Agent 이름은 **JB Business Agent**로만 쓴다.  
`JB Business/Fit Agent`라는 표현은 사용하지 않는다.

---

## 1. 역할

`JB Business Intake`는 아래 자료를 묶는다.

```text
1. 0단계 deal_role 결과
2. 1단계 jb_affiliate_router 결과
3. 국가법령정보센터 law_api_results
4. 금융통계정보시스템/FISIS financial_statistics_results
5. affiliate_policy_reference
6. law_target_reference
7. financial_statistics_target_reference
8. 기존 Specialist Agent summary file hints
```

이 모듈은 다음을 하지 않는다.

```text
- 최종 승인 판단
- 최종 조건부 승인 판단
- 최종 유보·보완요청 판단
- 최종 부결 판단
- 계열사별 candidate_label 생성
```

candidate_label은 `JB Business Agent`가 preliminary opinion으로 만들고, 최종 판단은 `Auditor`가 한다.

---

## 2. 입력 파일

기본 입력 경로는 `company_dir` 기준이다.

```text
data/<field>/<company_dir>/deal_role/deal_role_policy_context.json
data/<field>/<company_dir>/jb_affiliate_router/jb_affiliate_routing_context.json
data/<field>/<company_dir>/jb_business/law_api_results.json
data/<field>/<company_dir>/jb_business/financial_statistics_results.json
```

네패스 예시:

```text
data/반도체/nepes/deal_role/deal_role_policy_context.json
data/반도체/nepes/jb_affiliate_router/jb_affiliate_routing_context.json
data/반도체/nepes/jb_business/law_api_results.json
data/반도체/nepes/jb_business/financial_statistics_results.json
```

기존 표시명 경로도 읽기 fallback으로만 지원한다.

```text
data/반도체/네패스/...
```

최신 실행에서는 `deal_role_policy_context.json`은 표시명 경로 fallback에서 읽혔고, 나머지는 `nepes` 기준 경로에서 읽혔다.  
출력은 항상 `nepes` 기준으로 쓴다.

---

## 3. 출력 파일

실행 후 생성되는 파일:

```text
data/<field>/<company_dir>/jb_business/intake/jb_business_intake_bundle.json
data/<field>/<company_dir>/jb_business/intake/jb_business_intake_bundle.md
data/<field>/<company_dir>/jb_business/intake/jb_business_intake_manifest.json
data/<field>/<company_dir>/jb_business/intake/jb_business_policy_reference.md
data/<field>/<company_dir>/jb_business/intake/jb_business_financial_statistics_reference.md
```

네패스 예시:

```text
data/반도체/nepes/jb_business/intake/jb_business_intake_bundle.json
data/반도체/nepes/jb_business/intake/jb_business_intake_bundle.md
data/반도체/nepes/jb_business/intake/jb_business_intake_manifest.json
data/반도체/nepes/jb_business/intake/jb_business_policy_reference.md
data/반도체/nepes/jb_business/intake/jb_business_financial_statistics_reference.md
```

---

## 4. 실행 명령어

단독 실행:

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"

python -m data_intake.jb_business_intake.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

권장 실행은 자동 flow다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --fetch-statistics `
  --json
```

자동 flow는 아래 순서로 실행된다.

```text
financial_statistics_api_client
→ jb_business_intake
→ jb_business_agent
```

---

## 5. 최신 readiness 상태

최신 실행 결과:

```text
status = BUNDLE_READY
deal_role_found = true
jb_affiliate_router_found = true
law_api_results_found = true
financial_statistics_results_found = true
affiliate_policy_reference_loaded = true
law_target_reference_loaded = true
financial_statistics_target_reference_loaded = true
```

즉, JB Business Agent가 읽을 입력 bundle이 정상 생성됐다.

---

## 6. bundle 구조

`jb_business_intake_bundle.json`의 핵심 구조:

```text
agent
intake
display_name
status
company_dir
company
field
canonical_company_root
read_fallback_company_roots
data_ownership
collection_mode
responsibility_boundary
intake_readiness
upstream_files
checked_paths
deal_role_context
jb_affiliate_routing_context
law_api_results
financial_statistics_results
affiliate_policy_reference
law_target_reference
financial_statistics_target_reference
industry_capacity_data_plan
agent_summary_file_hints
next_agent_instruction
auditor_handoff
output_files
```

중요 boundary:

```text
intake_makes_final_decision = false
intake_generates_candidate_label = false
jb_business_agent_generates_preliminary_affiliate_opinion = true
auditor_final_decision_owner = true
chair_final_report_owner = true
```

---

## 7. 최신 FISIS 결과가 bundle에 들어가는 방식

`financial_statistics_results.json`이 존재하면 bundle에 아래 두 축으로 들어간다.

```text
1. financial_statistics_results
   - FISIS API 실제 실행 결과
   - companySearch / statisticsListSearch / statisticsInfoSearch sample 결과 포함

2. financial_statistics_target_reference
   - 계열사별로 어떤 업권 데이터를 봐야 하는지 정의한 target reference

3. industry_capacity_data_plan
   - JB Business Agent가 업권 여력 metric을 만들 때 참고하는 계획
```

최신 실행은 `--fetch-statistics`가 포함되어 있었다.

```text
network_mode = live_discovery_and_sample_fetch
period = 202103 ~ 202603
```

---

## 8. 최신 FISIS 수집량 요약

전체 요약:

| 항목 | 값 |
|---|---:|
| FISIS 직접 조회 target | 5개 |
| manual reference target | 1개 |
| companySearch 호출 | 11회 |
| companySearch total_count 합산 | 1574개 |
| companySearch 저장 row | 88개 |
| statisticsListSearch 호출 | 37회 |
| statisticsListSearch total_count 합산 | 385개 |
| statisticsListSearch 저장 row/source_ref | 213개 |
| statisticsInfoSearch sample 호출 | 31회 |
| statisticsInfoSearch total_count 합산 | 12396개 |
| statisticsInfoSearch 저장 sample row | 136개 |

계열사별 요약:

| 계열사 | companySearch | statisticsListSearch | metric | source_ref | statisticsInfoSearch sample | gap |
|---|---:|---:|---:|---:|---:|---|
| 전북은행 | 1/34/8 | 3/46/22 | 7/6/1 | 11 | 22 | 8/6180/64 | 전북은행: FISIS matched statistics list 없음 - 유형별 대출채권 |
| 광주은행 | 1/34/8 | 3/46/22 | 7/6/1 | 11 | 22 | 8/6180/64 | 광주은행: FISIS matched statistics list 없음 - 유형별 대출채권 |
| JB우리캐피탈 | 4/283/32 | 12/107/60 | 4/4/0 | 19 | 60 | 8/0/0 | JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK003; JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK004; JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SC003; ... 외 5건 |
| JB자산운용 | 1/557/8 | 3/37/21 | 2/2/0 | 10 | 21 | 3/36/8 | JB자산운용: statisticsInfoSearch sample no rows for financeCd=0020349, listNo=SG002; JB자산운용: statisticsInfoSearch sample no rows for financeCd=0020349, listNo=SG004 |
| JB금융지주 | 4/666/32 | 16/149/88 | 4/4/0 | 20 | 88 | 4/0/0 | JB금융지주: FISIS statisticsListSearch no rows for partDiv=L, smlDiv=D; JB금융지주: FISIS statisticsListSearch no rows for partDiv=G, smlDiv=P; JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL003; ... 외 3건 |

---

## 9. 계열사별 Intake 활용 목적

### 전북은행 / 광주은행

Intake 목적:

```text
은행 기업여신 검토 시 은행권 환경을 반영한다.
```

수집·연결 데이터:

```text
- 은행권 재무상태표
- 손익계산서·부문별 손익
- 자본적정성
- 유동성
- 연체율
- 고정이하여신
- 유형별 대출채권 후보
```

현재 gap:

```text
- 유형별 대출채권 직접 매칭 부족
```

### JB우리캐피탈

Intake 목적:

```text
설비금융·리스 검토 시 여전업권 재무상태와 자산건전성 환경을 반영한다.
```

수집·연결 데이터:

```text
- 비카드여전사 재무상태표
- 신용카드사 재무상태표 참고
- 여전업권 자산건전성
- 대출·리스 운용 현황
```

현재 gap:

```text
- 일부 selected financeCd/listNo 조합의 statisticsInfoSearch sample no rows
```

### JB자산운용

Intake 목적:

```text
자산운용업권 안정성과 포트폴리오 편입 context를 보강한다.
```

수집·연결 데이터:

```text
- 자산운용사 재무상태
- 자산운용업권 안정성
```

### JB인베스트먼트

Intake 목적:

```text
전략투자 검토는 FISIS 직접 수치보다 전문 Agent 결과를 연결한다.
```

연결 Agent:

```text
tech
customer_contract
valuation
liquidity
risk
market
macro
```

### JB금융지주

Intake 목적:

```text
그룹 차원의 자산 규모, 자본 구조, 연결 안정성,
계열사 확장 여력, 계열사 배분, 그룹 관제 필요성을 보강한다.
```

현재 gap:

```text
- 일부 금융지주 sample no rows
- 실제 그룹 수치 해석은 financeCd/listNo 보정 또는 공시/DART 연결로 보강 필요
```

---

## 10. Agent summary file hints

Intake는 다른 Specialist Agent 산출물의 존재 여부도 확인한다.

현재 JB Business Agent 기준 주요 coverage:

```text
available:
- finance
- tech
- valuation
- market
- macro

missing:
- credit_collateral
- facility_leasing
- customer_contract
- liquidity
- risk
```

`jb_business` 자기 자신은 coverage/missing 계산에서 제외한다.

---

## 11. 삭제·정리한 내용

이번 README 기준으로 아래 내용을 삭제하거나 정리했다.

```text
삭제/정리:
- JB Business/Fit Agent 표현
- discovery_only 기준 sample=0 설명
- Intake가 최종 판단을 하는 것처럼 보이는 문구
- company 표시명 경로를 출력 기준으로 설명한 문구
- FISIS가 법령 정합성까지 담당한다는 오해 가능 문구
```

유지하는 공식 표현:

```text
JB Business Intake
JB Business Agent
company_dir 기준 출력
bundle_existing_outputs
preliminary candidate opinion
Auditor final decision owner
```

---

## 12. QA 체크리스트

```text
[ ] status = BUNDLE_READY
[ ] financial_statistics_results_found = true
[ ] law_api_results_found = true
[ ] output_files가 data/<field>/<company_dir>/... 기준인지 확인
[ ] policy_reference_md에 JB Business Agent 표현만 있는지 확인
[ ] financial_statistics_reference_md가 생성되었는지 확인
[ ] API key 원문이 저장되지 않았는지 확인
[ ] bundle 안에 source_ref와 sample_no_rows가 구분되어 있는지 확인
```

---

## 13. 다음 단계

다음 단계는 Auditor 연결이다.

```text
Auditor Step 3
- affiliate_policy_precheck
- law_policy_alignment
- financial_statistics_alignment
- routing_alignment
- data_gaps
- required_followups
- dma_inputs

Auditor Step 4
- jb_business dma_inputs 반영
```
