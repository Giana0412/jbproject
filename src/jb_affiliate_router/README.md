# jb_affiliate_router

`src/jb_affiliate_router`는 JB Future Business Deal AI의 **1단계 JB Affiliate Router** 모듈이다.

이 모듈은 0단계 `deal_role`이 생성한 `deal_role_policy_context.json`을 읽고, 전북은행·광주은행·JB우리캐피탈·JB자산운용·JB인베스트먼트·JB금융지주 중 어떤 계열사를 1차 후보, 2차 후보, 그룹 관제 후보, 보류 후보로 둘지 정리한다.

```text
0. deal_role
   금융업무 Role 분류
   ↓
1. jb_affiliate_router
   JB 계열사 후보 라우팅
   ↓
2. Intake 11개
   ↓
3. Specialist Agent 11개
   ↓
4. Auditor 4-step
   ↓
5. Chair
   ↓
6. Next-Best-Action / Post-Monitoring
```

---

## 1. 핵심 역할

`jb_affiliate_router`는 다음을 생성한다.

```text
1. primary_affiliate_candidates
2. secondary_affiliate_candidates
3. group_coordinator_candidates
4. deferred_affiliates
5. affiliate_routing_matrix
6. specialist_activation_plan
7. intake_activation_plan
8. next_best_action_seed
9. post_monitoring_seed
10. auditor_handoff
11. chair_handoff
```

이 모듈의 출력은 “계열사 후보”와 “후속 실행 우선순위”다. 승인 판단이 아니다.

---

## 2. 하지 않는 것

`jb_affiliate_router`는 다음 일을 하지 않는다.

```text
1. 대출 승인, 투자 확정, 펀드 편입 확정을 말하지 않는다.
2. 승인 / 조건부 승인 / 유보·보완요청 / 부결을 결정하지 않는다.
3. 기존 11개 Specialist Agent의 prompts.py 또는 schemas.py를 수정하지 않는다.
4. evidence 구조를 만들지 않는다.
5. source_catalog, required_evidence, missing_evidence를 생성하지 않는다.
6. JB Business/Fit Agent의 역할을 대신하지 않는다.
```

`jb_affiliate_router`와 `jb_business_agent`는 역할이 다르다.

| 구분 | 역할 |
|---|---|
| `jb_affiliate_router` | 0단계 Role 결과를 읽고 어느 JB 계열사가 1차/2차/그룹 관제 후보인지 라우팅한다. |
| `jb_business_agent` | 11개 Specialist Agent 중 하나로, 계열사별 사업 적합성·정책 적합성·그룹 시너지 판단에 참여한다. |

따라서 라우터는 `jb_business_agent`를 대체하지 않고, 오히려 `jb_business_agent`가 참고할 선행 routing context를 만든다.

---

## 3. 입력

기본 입력은 0단계 산출물이다.

```text
data/<field>/<company_dir>/deal_role/deal_role_policy_context.json
```

기본 실행 시 `jb_affiliate_router`는 이 파일을 자동으로 찾는다.

```powershell
python -m jb_affiliate_router.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체
```

경로를 직접 지정하려면 `--deal-role-json`을 쓴다.

```powershell
python -m jb_affiliate_router.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --deal-role-json data/반도체/nepes/deal_role/deal_role_policy_context.json
```

호환용으로 `jb_business` 폴더에도 라우팅 결과를 복사하려면 다음 옵션을 붙인다.

```powershell
python -m jb_affiliate_router.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --compat-copy-to-jb-business
```

이 경우 아래 파일도 생성된다.

```text
data/<field>/<company_dir>/jb_business/jb_affiliate_routing_context.json
```

---

## 4. 출력

기본 출력 위치는 다음과 같다.

```text
data/<field>/<company_dir>/jb_affiliate_router/jb_affiliate_routing_context.json
data/<field>/<company_dir>/jb_affiliate_router/jb_affiliate_routing_context.md
data/<field>/<company_dir>/jb_affiliate_router/jb_affiliate_router_prompt_snapshot.md
```

예시:

```text
data/반도체/nepes/jb_affiliate_router/jb_affiliate_routing_context.json
data/반도체/nepes/jb_affiliate_router/jb_affiliate_routing_context.md
data/반도체/nepes/jb_affiliate_router/jb_affiliate_router_prompt_snapshot.md
```

---

## 5. 출력 필드 설명

| 필드 | 의미 |
|---|---|
| `primary_affiliate_candidates` | 1차 검토 후보 계열사. 업무 Role과 가장 직접 연결되는 계열사다. |
| `secondary_affiliate_candidates` | 2차 또는 공동검토 후보 계열사. primary 업무와 함께 검토할 수 있다. |
| `group_coordinator_candidates` | 그룹 관제 또는 공동검토 조정 후보. 일반적으로 JB금융지주가 들어간다. |
| `monitor_only_affiliates` | 직접 후보는 아니지만 관찰 대상으로 둘 수 있는 계열사. |
| `deferred_affiliates` | 현재 입력 신호상 후순위 또는 보류 계열사. |
| `joint_review_required` | 복수 계열사 공동검토가 필요한지 여부. |
| `routing_reason` | 왜 이렇게 라우팅했는지에 대한 자연어 설명. |
| `affiliate_routing_matrix` | 계열사별 route_type, score, matched_roles, matched_tags, 추천 Intake/Agent, 후속 액션 seed. |
| `specialist_activation_plan` | Specialist Agent 실행 우선순위. |
| `intake_activation_plan` | Intake 실행 우선순위. |
| `next_best_action_seed` | 6단계 Next-Best-Action에 넘길 계열사별 후속 액션 seed. |
| `post_monitoring_seed` | 6단계 Post-Monitoring에 넘길 계열사별 사후관리 seed. |
| `auditor_handoff` | Auditor 4-step 중 Step 3 Policy/Affiliate Fit에서 참고할 정보. |
| `chair_handoff` | Chair 보고서에 허용되는 표현과 금지 표현. |
| `role_inputs` | 0단계 `deal_role`에서 받은 핵심 입력 요약. |

---

## 6. 계열사별 라우팅 원칙

### 전북은행

**연결 Role**

```text
R1_BANK_CREDIT_SCREENING
R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE
```

**업무 연결**

전북은행은 은행 기업여신, 운전자금, 시설자금, 거래관계 기반 중소·중견기업 금융지원 후보로 라우팅된다. R1에서 상환재원·차입·신용위험이 중심이면 primary 또는 secondary 후보가 되고, R5에서 매출채권·구매확약·공급계약 기반 운전자금 가능성이 있으면 공동검토 후보가 된다.

**추천 Intake/Agent**

```text
finance
credit_collateral
customer_contract
risk
macro
jb_business
```

---

### 광주은행

**연결 Role**

```text
R1_BANK_CREDIT_SCREENING
R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE
```

**업무 연결**

광주은행은 전북은행과 병렬로 은행성 기업여신, 지역·중소·중견기업 금융지원, 거래관계 기반 기업금융 후보로 라우팅된다. R1 기업여신 신호가 있으면 전북은행과 함께 후보가 되고, R5 고객계약·공급망금융 신호가 있으면 매출채권·납품계약 기반 금융지원 후보가 된다.

**추천 Intake/Agent**

```text
finance
credit_collateral
customer_contract
risk
macro
jb_business
```

---

### JB우리캐피탈

**연결 Role**

```text
R2_FACILITY_LEASING_FINANCE
R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE
```

**업무 연결**

JB우리캐피탈은 설비금융, 리스, 장비금융, 캐피탈성 기업금융, 구조화금융 후보로 라우팅된다. R2 설비금융·리스가 primary_role이면 JB우리캐피탈은 1차 후보로 고정된다. R5에서 매출채권·구매확약·장비금융이 결합되는 경우에도 공동검토 후보가 된다.

**추천 Intake/Agent**

```text
facility_leasing
finance
credit_collateral
risk
customer_contract
jb_business
```

---

### JB자산운용

**연결 Role**

```text
R3_ASSET_MANAGEMENT_PORTFOLIO_FIT
```

**업무 연결**

JB자산운용은 상장자산 포트폴리오 편입, 펀드 운용, 유동성·변동성·환매 리스크 관리 후보로 라우팅된다. R3에서 거래대금, 유동성, 변동성, MDD, 편입 가능 금액, 환매 대응 신호가 강하면 1차 후보가 된다.

**추천 Intake/Agent**

```text
liquidity
valuation
market
risk
macro
jb_business
```

---

### JB인베스트먼트

**연결 Role**

```text
R4_VENTURE_STRATEGIC_INVESTMENT
```

**업무 연결**

JB인베스트먼트는 벤처·전략투자, 신기술·신성장 사업 발굴, 투자 후 모니터링 후보로 라우팅된다. R4에서 특허/IP, R&D, 고객채택, PoC, 양산, 전략투자, exit 가능성 신호가 강하면 1차 후보가 된다. 단, 구조화금융·메자닌·캐피탈성 금융 태그가 함께 있으면 JB우리캐피탈도 보조 후보로 추가될 수 있다.

**추천 Intake/Agent**

```text
tech
customer_contract
valuation
market
risk
jb_business
```

---

### JB금융지주

**연결 Role**

```text
R6_GROUP_STRATEGIC_ALLOCATION
모든 R1~R5의 group coordinator
```

**업무 연결**

JB금융지주는 개별 승인자가 아니라 그룹 관제와 계열사 배분 후보로 라우팅된다. 복수 계열사가 동시에 활성화되거나, 공동검토·위험전이·이해상충·내부통제·그룹 익스포저·고객정보 공유 이슈가 있으면 group_coordinator_candidates에 들어간다.

**추천 Intake/Agent**

```text
jb_business
risk
macro
```

---

## 7. Role → Affiliate 기본 매핑

| Role | 1차 후보 | 2차/공동검토 후보 | 그룹 관제 |
|---|---|---|---|
| R1 기업여신 | 전북은행, 광주은행 | 없음 | JB금융지주 |
| R2 설비금융·리스 | JB우리캐피탈 | 전북은행, 광주은행 | JB금융지주 |
| R3 자산운용 포트폴리오 편입 | JB자산운용 | 없음 | JB금융지주 |
| R4 벤처·전략투자 | JB인베스트먼트 | 조건부 JB우리캐피탈 | JB금융지주 |
| R5 고객계약·공급망금융 | 전북은행, 광주은행, JB우리캐피탈 | 없음 | JB금융지주 |
| R6 금융지주 그룹 배분 | JB금융지주 | R1~R5 사업 계열사 | 없음 |

---

## 8. 라우팅 점수와 route_type

라우터는 Role과 business tag를 기준으로 계열사별 `routing_score`를 계산한다. 이 점수는 승인 가능성이 아니라 “라우팅 적합도”다.

기본 점수 구조는 다음과 같다.

```text
primary_role의 1차 후보: 강한 점수
primary_role의 2차 후보: 중간 점수
secondary_role 후보: 보조 점수
0단계 affiliate_mapping_hint.primary: 보정 점수
0단계 affiliate_mapping_hint.secondary: 보정 점수
business_opportunity_tags: 태그별 보정 점수
복수 사업계열사 활성화: JB금융지주 group coordinator 보정
```

`route_type`은 다음 중 하나다.

| route_type | 의미 |
|---|---|
| `primary` | 해당 Role의 직접적인 1차 검토 후보. |
| `secondary` | 공동검토 또는 보조 후보. |
| `group_coordinator` | 그룹 관제·계열사 배분 후보. |
| `monitor_only` | 직접 실행 후보는 아니지만 관찰 필요. |
| `deferred` | 현재 입력 신호로는 보류. |

R2의 경우 `JB우리캐피탈`은 점수와 무관하게 Role mapping상 primary 책임을 갖기 때문에 score가 있으면 `primary`로 유지된다.

---

## 9. 예시: R2 설비금융·리스 케이스

0단계 입력:

```powershell
python -m deal_role.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --summary "CAPEX 설비투자 장비 도입 리스 잔존가치 검토" `
  --signals "CAPEX,설비투자,장비,리스,잔존가치"
```

1단계 실행:

```powershell
python -m jb_affiliate_router.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체
```

예상 핵심 출력:

```json
{
  "primary_affiliate_candidates": ["JB우리캐피탈"],
  "secondary_affiliate_candidates": ["전북은행", "광주은행"],
  "group_coordinator_candidates": ["JB금융지주"],
  "deferred_affiliates": ["JB자산운용", "JB인베스트먼트"],
  "joint_review_required": true
}
```

이 결과는 다음 의미다.

```text
1. JB우리캐피탈은 설비금융·리스의 1차 검토 후보다.
2. 전북은행과 광주은행은 시설자금 또는 기업여신 공동검토 후보다.
3. JB금융지주는 복수 계열사 공동검토와 그룹 리스크 관제 후보다.
4. JB자산운용과 JB인베스트먼트는 현재 입력 신호에서는 보류된다.
```

---

## 10. Auditor와 Chair 연결

`jb_affiliate_router`는 Auditor와 Chair에 다음 방식으로만 정보를 넘긴다.

### Auditor handoff

```json
{
  "use_in_step_1_data_integrity": false,
  "use_in_step_2_domain_logic": false,
  "use_in_step_3_policy_affiliate_fit": true,
  "use_in_step_4_dma_reconciliation": false,
  "router_output_is_final_decision": false
}
```

의미:

```text
Auditor Step 3 Policy/Affiliate Fit에서만 라우팅 적합성을 참고한다.
Router 출력은 최종 의사결정이 아니다.
```

### Chair handoff

Chair 보고서에는 다음 섹션에 사용된다.

```text
추천 계열사 후보
공동검토 계열사
계열사별 검토 포인트
후속 액션 seed
사후관리 seed
```

허용 표현:

```text
1차 검토 후보
공동검토 가능
그룹 관제 필요
후속 검토 대상
```

금지 표현:

```text
대출 승인
투자 확정
편입 확정
최종 승인
```

---

## 11. pipeline_runner에서 실행

0단계와 1단계를 pipeline에서 함께 실행하려면 다음 옵션을 사용한다.

```powershell
python -m pipeline_runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --run-deal-role `
  --deal-role-summary "CAPEX 설비투자 장비 도입 리스 잔존가치 검토" `
  --deal-role-signals "CAPEX,설비투자,장비,리스,잔존가치" `
  --run-jb-affiliate-router `
  --jb-affiliate-router-compat-copy-to-jb-business
```

이 흐름은 다음 순서로 실행된다.

```text
deal_role
→ jb_affiliate_router
→ 기존 data_intake
→ 기존 11개 Specialist Agent
→ Auditor
→ Chair
```

---

## 12. 파일 구성

```text
src/jb_affiliate_router/
  __init__.py
  prompts.py
  rules.py
  runner.py
  schemas.py
  README.md
```

| 파일 | 역할 |
|---|---|
| `prompts.py` | 1단계 Router 시스템 프롬프트. 승인 판단 금지, 계열사 후보 라우팅 원칙, Chair/Auditor handoff 원칙을 정의한다. |
| `rules.py` | Role-to-affiliate mapping, business tag bonus, route scoring, activation plan 생성 로직을 정의한다. |
| `schemas.py` | `AffiliateRoute`, `JBAffiliateRoutingContext` dataclass를 정의한다. |
| `runner.py` | CLI 실행, deal_role context 자동 탐색, JSON/Markdown 저장, prompt snapshot 저장을 담당한다. |
| `README.md` | 모듈 설명과 실행법을 문서화한다. |

---

## 13. 문제 해결

### `deal_role_policy_context.json을 찾지 못했습니다`

먼저 0단계를 실행한다.

```powershell
python -m deal_role.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --summary "CAPEX 설비투자 장비 도입 리스 잔존가치 검토" `
  --signals "CAPEX,설비투자,장비,리스,잔존가치"
```

또는 경로를 직접 지정한다.

```powershell
python -m jb_affiliate_router.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --deal-role-json data/반도체/nepes/deal_role/deal_role_policy_context.json
```

### `No module named jb_affiliate_router`

프로젝트 루트에서 `PYTHONPATH`를 설정한다.

```powershell
$env:PYTHONPATH = "src"
```

### JB우리캐피탈이 secondary로 나오는 경우

현재 버전에서는 R2 primary_role이면 JB우리캐피탈이 `primary`로 유지되도록 고정되어 있다. 만약 여전히 secondary로 나오면 이전 버전의 `src/jb_affiliate_router/rules.py`가 남아 있는 상태이므로 최신 패치를 다시 덮어쓴다.

### `runpy RuntimeWarning`이 나오는 경우

`src/jb_affiliate_router/__init__.py`에서 runner를 직접 import하는 이전 코드가 남아 있을 수 있다. 최신 버전에서는 해당 import를 제거했다.

---

## 14. 설계상 중요한 문장

발표나 문서에서는 `jb_affiliate_router`를 이렇게 설명하면 된다.

```text
1단계 JB Affiliate Router는 0단계 deal_role이 분류한 금융업무 Role을
전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 후보로 변환한다.
이 단계는 계열사 최종 승인 판단이 아니라,
후속 Intake/Agent 실행 우선순위와 Auditor/Chair가 참고할 계열사 후보 구조를 만드는 라우팅 계층이다.
```
