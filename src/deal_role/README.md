# deal_role

`src/deal_role`은 JB Future Business Deal AI의 **0단계 Deal Role & Business Opportunity Lens** 모듈이다.

이 모듈은 기업이나 딜을 바로 JB 계열사에 배정하지 않고, 먼저 해당 건이 어떤 금융업무 성격을 갖는지 분류한다. 즉, `deal_role`의 목적은 “어느 계열사가 승인해야 하는가”가 아니라 “이 건은 기업여신, 설비금융·리스, 자산운용 편입, 벤처·전략투자, 고객계약·공급망금융, 금융지주 그룹 배분 중 무엇에 가까운가”를 정리하는 것이다.

```text
0. deal_role
   Deal Role & Business Opportunity Lens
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

`deal_role`은 다음 네 가지 일을 한다.

```text
1. primary_role을 하나 선택한다.
2. secondary_roles를 필요한 경우 복수로 선택한다.
3. business_opportunity_tags를 생성한다.
4. jb_affiliate_router가 사용할 affiliate_mapping_hint와 next_router_instruction을 만든다.
```

이 모듈은 다음 일을 하지 않는다.

```text
1. 승인 / 조건부 승인 / 유보·보완요청 / 부결을 결정하지 않는다.
2. 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 중 최종 담당 계열사를 확정하지 않는다.
3. 기존 11개 Specialist Agent의 prompts.py 또는 schemas.py를 수정하지 않는다.
4. evidence 수집 구조를 새로 만들지 않는다.
5. source_catalog, research_basis, required_evidence, missing_evidence를 출력하지 않는다.
6. 내부 비공개 심사기준이라고 표현하지 않는다.
```

`deal_role`은 문헌과 법령에서 도출한 업무 분류 원칙을 코드화하지만, 출력에는 논문별 source catalog나 evidence checklist를 내보내지 않는다. 각 Specialist Agent의 evidence 구조는 기존 Agent 쪽에 고정되어 있다는 전제를 유지한다.

---

## 2. 입력과 출력

### 입력

기본 입력은 CLI 옵션의 `--summary`, `--signals` 또는 `--input` JSON이다.

```powershell
python -m deal_role.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --summary "CAPEX 설비투자 장비 도입 리스 잔존가치 검토" `
  --signals "CAPEX,설비투자,장비,리스,잔존가치"
```

`--signals`는 라우팅용 단서다. 쉼표로 구분한다.

```text
예:
CAPEX, 설비투자, 장비, 리스, 잔존가치
운전자금, 차입금, 이자보상배율, 담보
거래대금, 유동성, 포트폴리오, MDD
특허, R&D, 고객채택, 전략투자, exit
공동검토, 그룹 리스크, 위험전이, 내부통제
```

`--input`을 쓰면 JSON 파일로 더 많은 입력을 줄 수 있다.

```powershell
python -m deal_role.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --input data/반도체/nepes/deal_input.json
```

### 출력

기본 출력 위치는 다음과 같다.

```text
data/<field>/<company_dir>/deal_role/deal_role_policy_context.json
data/<field>/<company_dir>/deal_role/deal_role_policy_context.md
data/<field>/<company_dir>/deal_role/deal_role_prompt_snapshot.md
```

예시:

```text
data/반도체/nepes/deal_role/deal_role_policy_context.json
data/반도체/nepes/deal_role/deal_role_policy_context.md
data/반도체/nepes/deal_role/deal_role_prompt_snapshot.md
```

`deal_role_policy_context.json`은 1단계 `jb_affiliate_router`가 읽는 핵심 산출물이다.

---

## 3. 출력 필드 설명

`deal_role_policy_context`의 주요 필드는 다음과 같다.

| 필드 | 의미 |
|---|---|
| `primary_role` | 가장 강한 금융업무 Role. 반드시 하나만 선택한다. |
| `secondary_roles` | 보조적으로 검토할 금융업무 Role 목록. |
| `business_opportunity_tags` | 후속 계열사 라우팅과 Next-Best-Action에 사용할 업무 기회 태그. |
| `role_reason` | 왜 해당 Role로 분류했는지에 대한 설명. |
| `core_question` | 해당 Role에서 가장 먼저 확인해야 하는 업무 질문. |
| `role_confidence` | 입력 신호 기준 Role 분류의 확신도. 승인 확률이 아니다. |
| `primary_agents` | 해당 Role에서 가장 먼저 봐야 할 Specialist Agent. |
| `supporting_agents` | 보조로 함께 봐야 할 Specialist Agent. |
| `affiliate_mapping_hint` | JB Affiliate Router에 넘길 1차/2차 계열사 후보 힌트. |
| `jb_affiliate_alignment` | Role과 JB 계열사 업무 연결에 대한 요약. |
| `decision_questions` | 후속 Agent, Auditor, Chair가 참고할 업무 판단 질문. |
| `exclusion_rules` | 다른 Role로 넘겨야 하는 조건. |
| `scoring_dimensions` | 해당 Role의 분류 강도를 판단할 축. |
| `risk_flags` | 해당 Role에서 사후 검토해야 할 위험 신호. |
| `next_best_action_focus` | 6단계 Next-Best-Action의 seed가 될 액션 방향. |
| `post_monitoring_focus` | 사후관리 모니터링에서 봐야 할 방향. |
| `next_router_instruction` | 1단계 `jb_affiliate_router`에게 넘기는 자연어 지시. |
| `auditor_handoff` | Auditor 4-step 중 어느 단계에서 참고할지에 대한 handoff. |
| `role_scores` | Role별 routing signal 점수. |
| `role_trigger_hits` | Role별로 실제 매칭된 signal 키워드. |

이 모듈은 아래 필드를 의도적으로 출력하지 않는다.

```text
source_catalog
active_source_basis
research_basis
required_evidence
missing_evidence
evidence_to_collect
commercial_evidence
role_evidence_hits
required_evidence_by_role
risk_flags_by_role
```

이유는 각 Specialist Agent의 evidence 설계를 별도로 고정하고, 0단계는 업무 역할 분류와 계열사 라우팅 맥락만 제공하기 위해서다.

---

## 4. Role Taxonomy

현재 `deal_role`은 다음 6개 Role을 사용한다.

```text
R1_BANK_CREDIT_SCREENING
R2_FACILITY_LEASING_FINANCE
R3_ASSET_MANAGEMENT_PORTFOLIO_FIT
R4_VENTURE_STRATEGIC_INVESTMENT
R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE
R6_GROUP_STRATEGIC_ALLOCATION
```

### R1. Bank Credit Screening

**업무 의미**

기업여신, 운전자금, 시설자금, 신용공여 검토에 해당한다. 핵심 질문은 “이 기업이 빌린 돈을 상환할 수 있는가?”이다.

**연결 논문과 반영 방식**

| 문헌 | `deal_role` 반영 방식 |
|---|---|
| Altman & Saunders, *Credit Risk Measurement: Developments over the Last 20 Years* | 기업여신 판단을 단순 주관 판단이 아니라 회계 기반 신용위험, default probability, portfolio risk 관점으로 봐야 한다는 원칙을 R1의 credit risk lens에 반영했다. |
| Saunders & Allen, *Credit Risk Measurement: New Approaches to Value at Risk and Other Paradigms* | PD, LGD, EAD, expected loss, unexpected loss, stress testing, RAROC 등 신용위험 관리 언어를 R1의 risk-sensitive credit screening 방향으로 반영했다. |
| Berger & Udell, *A More Complete Conceptual Framework for SME Finance* | SME finance에서 financial statement lending, credit scoring, asset-based lending, factoring, trade credit, relationship lending을 구분하는 프레임을 R1의 은행 여신 분류 기준에 반영했다. |
| Berger & Udell, *Lines of Credit and Relationship Lending in Small Firm Finance* | 장기 은행거래 관계가 금리와 담보 조건에 영향을 줄 수 있다는 relationship lending 관점을 R1의 거래관계·상환능력·담보 판단 질문에 반영했다. |
| SME Finance Impact Assessment Framework | 기업금융이 단순 대출 실행이 아니라 기업 성장, 고용, 금융접근성, 사후성과 측정과 연결된다는 관점을 사후관리 focus에 반영했다. |

**Routing signal 예시**

```text
운전자금, 기업여신, 시설자금, 차입금, 이자비용, 이자보상배율, 상환재원,
담보, 보증, 매출채권, 현금흐름, 부채비율, 신용위험, 대출, 금융지원
```

**JB 연결 힌트**

```text
primary affiliate hint: 전북은행, 광주은행
secondary/group hint: JB금융지주
```

**주요 Agent 연결**

```text
Primary: Finance
Supporting: Credit & Collateral, Risk, Customer Contract, Macro
```

---

### R2. Facility & Leasing Finance

**업무 의미**

설비금융, 리스, 장비금융, 자산 회수 기반 금융에 해당한다. 핵심 질문은 “기업 전체 신용보다 설비자산의 사용가치·회수가능성·잔존가치·리스구조가 핵심인가?”이다.

**연결 논문과 반영 방식**

| 문헌 | `deal_role` 반영 방식 |
|---|---|
| Smith & Wakeman, *Determinants of Corporate Leasing Policy* | 리스·구매 의사결정이 세금만이 아니라 유지보수, 잔존가치, 계약비용, 자산특수성, 옵션 조항에 따라 달라진다는 점을 R2의 scoring dimensions에 반영했다. |
| Sharpe & Nguyen, *Capital Market Imperfections and the Incentive to Lease* | 외부자금 조달비용이 높거나 현금이 부족한 기업이 리스를 더 활용할 수 있다는 신용제약 관점을 R2 trigger에 반영했다. |
| Eisfeldt & Rampini, *Leasing, Ability to Repossess, and Debt Capacity* | 리스는 소유권과 회수권이 금융제공자에게 남아 debt capacity를 높일 수 있다는 논리를 `asset_repossession_based_finance` 태그에 반영했다. |
| Ambrose, Emmerling, Huang & Yildirim, *Capital Structure and the Substitutability versus Complementarity Nature of Leases and Debt* | 리스와 부채가 항상 대체재가 아니라 보완재가 될 수 있으므로, R2는 R1 은행여신과 공동검토될 수 있도록 설계했다. |
| OCC, *Comptroller's Handbook: Lease Financing* | underwriting standards, repayment capacity, residual analysis, lease documentation, internal audit, credit review, third-party risk management 관점을 R2의 risk_flags와 post_monitoring_focus에 반영했다. |

**Routing signal 예시**

```text
CAPEX, 설비투자, 장비, 리스, 렌탈, 잔존가치, 회수권, repossession,
재리스, 매각시장, 중고시장, 자산특수성, 구매옵션, 시설투자, 유형자산
```

**JB 연결 힌트**

```text
primary affiliate hint: JB우리캐피탈
secondary affiliate hint: 전북은행, 광주은행
secondary/group hint: JB금융지주
```

**주요 Agent 연결**

```text
Primary: Facility & Leasing
Supporting: Finance, Credit & Collateral, Risk, Valuation, Customer Contract
```

---

### R3. Asset Management Portfolio Fit

**업무 의미**

상장기업이나 유가증권이 포트폴리오 또는 펀드에 편입될 수 있는지를 보는 역할이다. 핵심 질문은 “이 자산을 실제로 사고팔 수 있고, 환매·청산·시장충격 리스크를 관리할 수 있는가?”이다.

**연결 논문과 반영 방식**

| 문헌 | `deal_role` 반영 방식 |
|---|---|
| IOSCO, *Revised Recommendations for Liquidity Risk Management for Collective Investment Schemes* | 집합투자기구의 유동성 리스크, 환매 대응, liquidity management tools, stress scenario 관리 관점을 R3의 core question에 반영했다. |
| Amihud, *Illiquidity and Stock Returns* | 거래대금 대비 가격충격을 유동성 판단의 핵심으로 보는 Amihud illiquidity 관점을 R3 trigger와 scoring dimensions에 반영했다. |
| *Liquidity Constraints for Portfolio Selection Based on Financial Volume* | 포트폴리오 편입 가능 금액이 단순 수익률이 아니라 거래량·거래대금 제약을 받아야 한다는 점을 R3 라우팅 기준에 반영했다. |
| *Volume-Based Liquidity Constraints in Portfolio Optimization* | volume-based liquidity constraint를 통해 position capacity와 days-to-liquidate 관점을 R3의 운용 가능성 판단에 반영했다. |

**Routing signal 예시**

```text
상장, 포트폴리오, 펀드, 자산운용, 거래대금, 거래량, 유동성, 변동성,
MDD, beta, 편입한도, 환매, 시장충격, liquidity, turnover
```

**JB 연결 힌트**

```text
primary affiliate hint: JB자산운용
secondary/group hint: JB금융지주
```

**주요 Agent 연결**

```text
Primary: Liquidity
Supporting: Valuation, Risk, Market, Macro
```

---

### R4. Venture & Strategic Investment

**업무 의미**

벤처투자, 전략투자, 신기술·신성장 사업 검토에 해당한다. 핵심 질문은 “기술이 투자 가능한 사업으로 전환될 수 있고, 투자자가 사후 모니터링과 가치제고를 할 수 있는가?”이다.

**연결 논문과 반영 방식**

| 문헌 | `deal_role` 반영 방식 |
|---|---|
| Conti, Thursby & Thursby, *Patents as Signals for Startup Financing* | 특허가 창업금융에서 정보비대칭을 완화하는 신호로 작동한다는 관점을 R4의 technology/IP trigger에 반영했다. |
| Hall, Jaffe & Trajtenberg, *Market Value and Patent Citations* | 특허 수보다 특허 인용이 지식자산의 경제적 중요성을 더 잘 포착할 수 있다는 관점을 R4의 특허/IP scoring 방향에 반영했다. |
| Kaplan & Strömberg, *Characteristics, Contracts, and Actions: Evidence from Venture Capitalist Analyses* | VC가 시장, 전략, 기술, 고객채택, 경쟁, 경영진, 거래조건, 투자 후 모니터링을 함께 본다는 점을 R4의 decision_questions와 next_best_action_focus에 반영했다. |

**Routing signal 예시**

```text
특허, IP, R&D, 기술사업화, 고객채택, PoC, 양산, 전략투자, 벤처투자,
신기술, 성장성, exit, 후속투자, CB, BW, 희석, 모니터링
```

**JB 연결 힌트**

```text
primary affiliate hint: JB인베스트먼트
secondary/group hint: JB금융지주
conditional secondary hint: 구조화금융·메자닌·신기술금융 신호가 있으면 JB우리캐피탈
```

**주요 Agent 연결**

```text
Primary: Tech/IP
Supporting: Customer Contract, Market, Valuation, Risk, Liquidity
```

---

### R5. Customer Contract & Supply Chain Finance

**업무 의미**

고객계약, 단일판매·공급계약, 매출채권, 구매확약, 공급망금융, 운전자금 연결 가능성을 보는 역할이다.

R5는 별도 신규 Specialist Agent를 추가하기 위한 것이 아니다. 기존 `Customer Contract` Agent와 은행·캐피탈 라우팅을 연결하기 위한 업무 Role이다. R5는 R1의 asset-based lending, factoring, trade credit 관점과 R4의 customer adoption 관점을 함께 활용한다.

**연결 논문과 반영 방식**

| 문헌 | `deal_role` 반영 방식 |
|---|---|
| Berger & Udell, *A More Complete Conceptual Framework for SME Finance* | asset-based lending, factoring, trade credit이 opaque SME에도 자금공급 기술이 될 수 있다는 관점을 R5의 매출채권·구매자 신용 기반 라우팅에 반영했다. |
| Kaplan & Strömberg, *Characteristics, Contracts, and Actions* | 고객채택, 시장검증, 사업화 가능성이 투자 판단에 중요하다는 관점을 R5의 고객계약·상업화 신호에 반영했다. |
| R2 리스 관련 문헌 | 장비금융과 구매확약·매출채권이 결합될 경우 JB우리캐피탈과 은행 공동검토가 가능하도록 R5를 R2와 연결했다. |

**Routing signal 예시**

```text
고객사, 계약, 공급계약, 단일판매, 구매확약, 매출채권, 수주, 납품,
공급망금융, SCF, factoring, trade credit, buyer credit, customer adoption
```

**JB 연결 힌트**

```text
primary affiliate hint: 전북은행, 광주은행, JB우리캐피탈
secondary/group hint: JB금융지주
```

**주요 Agent 연결**

```text
Primary: Customer Contract
Supporting: Finance, Credit & Collateral, Facility & Leasing, Risk, JB Business/Fit
```

---

### R6. Group Strategic Allocation

**업무 의미**

금융지주 관점에서 계열사 배분, 공동검토 필요성, 그룹 리스크, 위험전이, 이해상충, 내부통제, 고객정보 관리 가능성을 보는 역할이다. 핵심 질문은 “이 딜을 어느 계열사가 주관하고 어떤 계열사가 공동검토해야 하며, 그룹 전체 건전성과 내부통제 관점에서 허용 가능한가?”이다.

**연결 법령과 반영 방식**

| 법령 | `deal_role` 반영 방식 |
|---|---|
| 금융지주회사법 제1조 | 금융회사의 대형화·겸업화에 따른 위험전이, 과도한 지배력 확장 방지, 금융지주회사와 자회사 등의 건전경영, 금융소비자와 이해관계자 보호를 R6의 핵심 목적에 반영했다. |
| 금융지주회사법의 자회사 경영관리·편입 관련 조항 | 지주가 개별 승인자가 아니라 자회사 경영관리와 그룹 차원의 건전성을 보는 역할이라는 점을 R6에 반영했다. |
| 금융지주회사법의 업무위탁·고객정보 관리 관련 조항 | 계열사 간 공동검토, 업무위탁, 고객정보 공유가 필요한 경우 위험전이·이해상충·내부통제 관점에서 R6로 라우팅하도록 반영했다. |
| 금융지주회사법의 신용공여한도·대주주 거래제한·감독 관련 조항 | 그룹 익스포저 집중, 내부거래, 대주주·특수관계 리스크를 R6 risk_flags와 post_monitoring_focus에 반영했다. |

**Routing signal 예시**

```text
공동검토, 금융지주, 그룹, 계열사, 위험전이, 이해상충, 내부통제,
고객정보, 자회사, 업무위탁, 익스포저, 자본배분, 그룹 리스크, 지주 관제
```

**JB 연결 힌트**

```text
primary affiliate hint: JB금융지주
secondary affiliate hint: R1~R5 결과에 따른 사업 계열사
```

**주요 Agent 연결**

```text
Primary: JB Business/Fit
Supporting: Risk, Macro, Finance, 전체 Specialist Agent
```

---

## 5. Role 선택 로직

`deal_role`은 입력 텍스트와 signals에서 Role별 trigger를 찾고 `role_scores`를 계산한다.

처리 순서는 다음과 같다.

```text
1. 입력 JSON, summary, signals를 하나의 텍스트로 합친다.
2. Role별 trigger_keywords를 찾는다.
3. Role별 점수를 계산한다.
4. 최고 점수 Role을 primary_role로 둔다.
5. 일정 점수 이상 또는 primary 대비 충분히 가까운 Role을 secondary_roles로 둔다.
6. primary_role에 연결된 business_opportunity_tags를 붙인다.
7. Role에 맞는 primary_agents, supporting_agents, affiliate_mapping_hint를 만든다.
8. jb_affiliate_router가 읽을 next_router_instruction을 생성한다.
```

Role 점수는 승인 가능성이나 투자 매력도가 아니다. 오직 “어떤 금융업무 렌즈로 먼저 봐야 하는가”에 대한 라우팅 점수다.

---

## 6. 예시: R2 설비금융·리스 케이스

입력:

```powershell
python -m deal_role.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --summary "CAPEX 설비투자 장비 도입 리스 잔존가치 검토" `
  --signals "CAPEX,설비투자,장비,리스,잔존가치"
```

예상 핵심 출력:

```json
{
  "primary_role": "R2_FACILITY_LEASING_FINANCE",
  "business_opportunity_tags": [
    "facility_leasing_opportunity",
    "asset_repossession_based_finance"
  ],
  "affiliate_mapping_hint": {
    "primary": ["JB우리캐피탈"],
    "secondary": ["전북은행", "광주은행", "JB금융지주"]
  },
  "primary_agents": ["Facility & Leasing"],
  "supporting_agents": [
    "Finance",
    "Credit & Collateral",
    "Risk",
    "Valuation",
    "Customer Contract"
  ]
}
```

이 결과는 “JB우리캐피탈 승인”이 아니라 “JB우리캐피탈을 1차 검토 후보로 넘겨야 한다”는 의미다. 최종 판단은 11개 Specialist Agent, Auditor, Chair 단계에서 처리한다.

---

## 7. JB Affiliate Router와의 연결

`deal_role` 실행 후 다음 명령으로 1단계 라우터를 실행한다.

```powershell
python -m jb_affiliate_router.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체
```

`jb_affiliate_router`는 기본적으로 아래 파일을 자동으로 찾는다.

```text
data/<field>/<company_dir>/deal_role/deal_role_policy_context.json
```

경로를 직접 지정하려면 다음처럼 실행한다.

```powershell
python -m jb_affiliate_router.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --deal-role-json data/반도체/nepes/deal_role/deal_role_policy_context.json
```

---

## 8. pipeline_runner에서 실행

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

이 방식은 기존 pipeline을 망가뜨리지 않고 옵션으로 0단계와 1단계를 붙인다.

---

## 9. 파일 구성

```text
src/deal_role/
  __init__.py
  prompts.py
  rules.py
  runner.py
  schemas.py
  README.md
```

| 파일 | 역할 |
|---|---|
| `prompts.py` | 0단계 시스템 프롬프트. Role taxonomy, 금지 규칙, 출력 원칙을 정의한다. |
| `rules.py` | Role trigger, RoleDefinition, JB affiliate alignment, role scoring 로직을 정의한다. |
| `schemas.py` | `DealRolePolicyContext`, `RoleDefinition` dataclass를 정의한다. |
| `runner.py` | CLI 실행, JSON/Markdown 저장, prompt snapshot 저장을 담당한다. |
| `README.md` | 모듈 설명과 실행법을 문서화한다. |

---

## 10. 문제 해결

### `No module named deal_role`

프로젝트 루트에서 `PYTHONPATH`를 설정한다.

```powershell
$env:PYTHONPATH = "src"
```

### 결과 파일이 다른 폴더에 생성됨

`common.data_paths.company_agent_dir`가 있으면 해당 경로를 우선 사용한다. 없으면 fallback으로 다음 경로에 저장한다.

```text
data/<field>/<company_dir>/deal_role/
```

### `--signals`가 안 먹는 것처럼 보임

쉼표로 구분해야 한다.

```powershell
--signals "CAPEX,설비투자,장비,리스,잔존가치"
```

### `--flags`는 무엇인가

이전 실행 예시와의 호환용 별칭이다. 내부에서는 `--signals`와 합쳐서 처리한다.

---

## 11. 설계상 중요한 문장

발표나 문서에서는 `deal_role`을 이렇게 설명하면 된다.

```text
0단계 deal_role은 기업을 바로 JB 계열사에 배정하지 않고,
먼저 실제 금융업무 역할을 기업여신, 설비금융·리스, 자산운용 포트폴리오 편입,
벤처·전략투자, 고객계약·공급망금융, 금융지주 그룹 배분으로 분류한다.
이 결과는 1단계 JB Affiliate Router가 계열사 후보를 만들 때 사용하는 policy_context이며,
최종 승인 판단은 11개 Specialist Agent, Auditor, Chair 단계에서 수행한다.
```


---

## v2.0 DMA Role Lens 변경점

이 새 시작용 ZIP에서는 기존 `deal_role`의 deterministic routing 로직을 유지하되, 0단계 산출물이 Auditor Step 4의 DMA 계층에 바로 연결될 수 있도록 다음 필드를 추가했다.

| 필드 | 의미 |
|---|---|
| `dma_role_priors` | `role_scores`를 정규화한 R1~R6 role routing prior. 승인 확률이 아니다. |
| `dma_inputs` | `data_coverage`, `source_authority_score`, `recency_score`, `conflict_count`, `missing_critical_count`, `signal_strength`, `reset_policy` 등 후속 DMA 품질 입력. |
| `dma_handoff` | Auditor Step 4가 role prior와 품질 입력을 11개 Specialist Agent의 domain_signal과 결합할 때 쓰는 handoff block. |
| `decision_label_scope` | 0단계가 승인/조건부 승인/유보/부결을 결정하지 않는다는 안전장치. |

### DMA 해석 주의

- `role_confidence`와 `dma_role_priors`는 **업무 역할 분류 신뢰도**이지, 여신 승인 가능성이나 투자 추천 확률이 아니다.
- 자료가 부족하면 `UNCLASSIFIED_REQUIRES_REVIEW`, 낮은 `data_coverage`, 높은 `missing_critical_count`로 후속 보완을 유도한다.
- `reset_policy`는 기획안의 “에이전트별 데이터 업데이트 주기에 맞춘 리셋 주기 차별화” 요구를 반영한다.
- Dynamic Occam's Window는 후속 단계에서 낮은 prior Role을 pruning하는 힌트로만 제공한다. hard-gate 리스크와 그룹 리스크는 임의 제거하지 않는다.
