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

---

## 계열사 배분 적합도 2차 고도화: 참고논문 기반 Literature Bridge

이번 보강은 기존 `jb_affiliate_router`와 `jb_business_agent`의 구조를 바꾸지 않고, `affiliate_category_fit` 안에 참고논문 기반 `criteria_blueprint`, `paper_to_system_mapping`, `literature_required_followups`를 추가하는 방식이다. 따라서 기존 `routing_score`, `route_type`, `optimal_allocation`은 유지되며, 참고논문은 점수 직접 보정이 아니라 Auditor가 재검증할 체크리스트와 보완질문을 정교화하는 용도로만 사용된다.

### 1. 적용 위치

```text
src/jb_business_agent/affiliate_fit_literature.py
src/jb_business_agent/rules.py
src/jb_business_agent/prompts.py
src/jb_business_agent/runner.py
src/jb_business_agent/README.md
src/jb_affiliate_router/README.md
README.md
```

생성 packet에서는 다음 위치에서 확인한다.

```text
affiliate_category_fit.bank_fit.literature_basis
affiliate_category_fit.capital_fit.literature_basis
affiliate_category_fit.asset_management_fit.literature_basis
affiliate_category_fit.investment_fit.literature_basis
metric_snapshots[name="affiliate_category_fit_literature_bridge"]
```

### 2. 참고논문별 활용 방식

| 적합도 | 참고논문 | 논문에서 연결한 점 | 시스템 활용 |
|---|---|---|---|
| 은행 적합도 | Roy & Shaw, `A multicriteria credit scoring model for SMEs using hybrid BWM and TOPSIS` | SME 여신에서 `credit history`, `cash liquidity`, `repayment period`, `return on capital`, `financial flexibility`, `integrity`가 중요하며 BWM으로 가중치, TOPSIS로 scoring을 수행 | 은행 적합도에서 신용이력, 현금유동성, 상환기간, 재무유연성, 정성 신뢰성 체크를 `criteria_blueprint`로 추가 |
| 은행 적합도 | Gaganis et al., `A multicriteria decision support tool for modelling bank credit ratings` | 신용등급은 단일 crisp 등급보다 uncertainty와 rating category membership을 함께 보는 구조가 필요 | `fit_confidence`, `missing_required_count`, `source_ref_count`를 통해 확정 등급이 아니라 후보 category와 불확실성으로 기록 |
| 은행 적합도 | Angilella & Mazzù, `The Financing of Innovative SMEs: a multicriteria credit rating model` | 혁신 SME는 재무자료가 부족하므로 soft information, qualitative criteria, veto logic이 필요 | 딥테크 기업의 정보 부족을 임의 보정하지 않고 `missing=true`, `required_followups`로 남김 |
| 캐피탈 적합도 | OCC, `Lease Financing` | lease underwriting에서 상환능력, 장비가치, 잔존가치, documentation, control system, credit review가 중요 | CAPEX, 장비목록, 견적, 잔존가치, 회수가능성, 보험/문서화 항목을 캐피탈 적합도 checklist로 추가 |
| 캐피탈 적합도 | EIF, `The importance of leasing for SME finance` | leasing은 SME finance의 대체 financing tool-set이며 정보비대칭과 시장불완전성 보완 수단 | 은행대출이 아니라 설비금융·리스로 취급 가능한지 별도 category로 분리 |
| 캐피탈 적합도 | Westley, `Equipment Leasing and Lending` | equipment finance에서는 damage risk, residual value risk, second-hand market risk가 핵심 | 장비 회수·처분 가능성, 중고시장, downpayment/collateral, insurance를 followup으로 추가 |
| 자산운용 적합도 | Vásquez et al., `AHP–TOPSIS Methodology for Stock Portfolio Investments` | 주식 포트폴리오 의사결정에서 liquidity, risk, profitability를 통합 평가 | Liquidity Agent, Valuation Agent, Risk Agent 결과를 포트폴리오 편입 가능성으로 연결 |
| 자산운용 적합도 | Pisal et al., `Integrated TOPSIS and ARAS... portfolio optimization` | MCDM ranking만으로는 부족하며 Goal Programming/GA로 투자자 제약, 위험허용도, 섹터 선호, allocation constraint를 반영 | ranking과 실제 편입 가능성을 분리하고, 거래대금·편입한도·섹터 편중을 별도 followup으로 기록 |
| 인베스트먼트 적합도 | Bai & Zhao, `Startup Investment Decision Support: Application of Venture Capital Scorecards Using Machine Learning Approaches` | VC scorecard에서 `planning strategy`와 `team management`가 가장 강한 예측 요인으로 제시되고 qualitative criteria가 중요 | JB인베스트먼트 적합도에 팀 실행력, 계획전략, product quality, marketing strategy, investment thesis fit를 추가 |
| 인베스트먼트 적합도 | Kyrylych & Povstenko, `Multi-Criteria Analysis of Startup Investment Alternatives Using the Hierarchy Method` | startup 투자대안은 financial strength, product/service, marketing, organizational, scientific/technical, staff, time, autonomy, information potential 등 12개 block으로 평가하고 AHP consistency ratio/global priority vector를 계산 | 전략투자 후보를 특허/IP만으로 보지 않고 단계투자, reverse repurchase, investor control, 정보품질, time potential까지 분리 |
| 인베스트먼트 적합도 | Seong & Kim, `Critical Factors Affecting Venture Capital Investment Decision on Innovative Startups: A Case of South Korea` | 한국 혁신 스타트업 투자판단에서 entrepreneur 영역이 가장 높고, business suitability와 reliability가 핵심 | 인베스트먼트 적합도에 창업자/팀 신뢰성, 사업 적합성, market size/growth, product value/innovation, finance/cash flow를 추가 |
| 인베스트먼트 적합도 | Bouzahir & ed-Dafali, `Venture Capitalists' Investment Decision Criteria for New Ventures` | VC process는 deal origination, screening, evaluation, structuring, post-investment, exit로 이어지고 team, market, product, profitability, third-party certification이 중요 | third-party certification, external validation, business plan clarity, exit/cash-out potential을 인베스트먼트 followup으로 추가 |

### 3. 인베스트먼트 적합도 2차 보강 로직

`investment_fit`은 기존처럼 JB인베스트먼트의 전략투자 후보 여부를 다루되, 이번 보강 후에는 다음 항목을 별도 체크한다.

| metric_key | 연결 참고논문 | 확인 데이터 | 담당 Agent |
|---|---|---|---|
| `entrepreneur_reliability_and_business_suitability` | Seong & Kim AHP | 사업 적합성, 고객/시장 정의, 대표·팀 신뢰성, 정보공시 투명성 | Tech/IP, Customer Contract, Risk |
| `team_management_and_planning_strategy` | Bai & Zhao VC scorecard/ML | 사업계획 구체성, 양산/PoC/매출 전환 계획, 팀 실행력 | Tech/IP, Customer Contract |
| `product_service_innovation_and_ip_strength` | Kyrylych & Povstenko AHP, Bouzahir & ed-Dafali VC criteria | 특허/IP, 기술 차별성, 제품/서비스 가치, 모방난이도 | Tech/IP |
| `market_size_growth_and_competition` | Seong & Kim AHP, Bouzahir & ed-Dafali VC criteria | 시장규모, 시장성장률, 경쟁강도, 규제 존재, 신시장 창출 가능성 | Market, Customer Contract |
| `financial_strength_runway_and_tranche_condition` | Kyrylych & Povstenko AHP, Seong & Kim AHP | 현금흐름, 런웨이, 투자단계, 기업가치, 단계별 투자조건 | Valuation, Finance |
| `exit_and_cash_out_potential` | Bouzahir & ed-Dafali VC process, Kyrylych & Povstenko AHP | Peer multiple, exit multiple, IPO/M&A 가능성, 희석/오버행, 회수 구조 | Valuation, Risk, Liquidity |
| `third_party_certification_and_information_asymmetry` | Bouzahir & ed-Dafali VC screening | 외부 인증, 정부지원, 전문가 검증, 주요 고객사 검증, 정보 출처 신뢰성 | Risk, Tech/IP, Customer Contract |

### 4. 점수 반영 원칙

참고논문은 다음 용도로만 사용한다.

```text
1. criteria_blueprint 보강
2. literature_required_followups 생성
3. Auditor Step 3/4 checklist 보강
4. Chair 보고서에서 계열사별 적합도 설명 근거 보강
```

참고논문은 다음 용도로 사용하지 않는다.

```text
1. routing_score 직접 가산/감산
2. route_type 직접 변경
3. 최종 승인/조건부 승인/유보·보완요청/부결 확정
4. 실제 투자확정·대출승인·펀드편입 확정 표현
```

### 5. 확인 명령어

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText((Resolve-Path $packetPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$packet.affiliate_category_fit.investment_fit.literature_basis.reference_group
$packet.affiliate_category_fit.investment_fit.criteria_blueprint | Select-Object metric_key, usage
$packet.affiliate_category_fit.investment_fit.paper_to_system_mapping | Select-Object paper_title, method
$packet.metric_snapshots | Where-Object { $_.name -eq "affiliate_category_fit_literature_bridge" }
```


## JB Business 내부통제 수집 결과와 Router 연결 보강

### 1. Router에서 이 결과를 보는 위치

`jb_affiliate_router`는 계열사 후보를 라우팅하는 모듈이며, 내부통제·법령·감독규정 본문을 직접 판단하지 않는다. 다만 이번 JB Business 보강 결과는 Router가 만든 `JB금융지주 group_coordinator`, `JB우리캐피탈 primary`, `전북은행/광주은행 secondary` 구조가 Auditor Step 3에서 정책·계열사 적합성 검증으로 넘어갈 때 사용된다.

```mermaid
flowchart LR
    A[Deal Role\nR2 설비금융·리스] --> B[JB Affiliate Router\nprimary/secondary/group coordinator]
    B --> C[JB Business Intake\nLaw API 10건 + 공개문서 6건]
    C --> D[JB Business Agent\npolicy precheck]
    D --> E[Auditor Step 3\nPolicy / Affiliate Fit]
    E --> F[Chair\n계열사 배분 설명]
```

### 2. Router 결과와 내부통제 수집 결과의 관계

| Router 산출 | 내부통제/법령 수집 결과에서 확인하는 것 |
|---|---|
| `JB우리캐피탈 = primary` | 여신전문금융업감독규정 및 설비금융·리스 관련 정책 정합성 확인 |
| `전북은행/광주은행 = secondary` | 은행업감독업무시행세칙 제48조 등 은행 기업여신 검토 근거 확인 |
| `JB금융지주 = group_coordinator` | 금융지주회사법 시행령, 금융지주회사감독규정, 금융회사 지배구조 감독규정, 지배구조 공시, ESG 정책, IR/경영공시를 통해 그룹 관제·내부통제·위험관리 필요성 확인 |
| `JB자산운용/JB인베스트먼트 = deferred` | 자산운용·전략투자 후보는 Liquidity, Valuation, Tech/IP, Risk, Customer Contract summary가 들어온 뒤 Auditor가 검증 |

### 3. 정상 수집 기준

Router 관점에서 JB Business 내부통제 보강이 정상이라면 다음 결과가 확인되어야 한다.

```text
Law API source_ref = 10
Law API detail snippet status = detail_snippets_available
JB금융그룹 공개문서 source_ref = 6
JB금융그룹 공개문서 snippet target = 6
manual_reference_resolution = public_disclosure_text_or_source_ref_backed
```

이 조건을 만족하면 Router는 계열사 후보를 다시 바꾸지 않고, 해당 후보 구조를 Auditor Step 3의 검증 대상으로 넘기는 것이 맞다. 즉, 내부통제 수집 결과는 `routing_score`를 직접 바꾸는 근거가 아니라, Router가 만든 후보 배분을 검증 가능한 정책 근거와 연결하는 후속 보강 자료다.

