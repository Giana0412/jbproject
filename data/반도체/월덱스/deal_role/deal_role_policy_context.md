# Deal Role & Business Opportunity Lens

- generated_at: 2026-06-14T21:09:52
- primary_role: R1_BANK_CREDIT_SCREENING
- secondary_roles: R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE, R6_GROUP_STRATEGIC_ALLOCATION
- role_confidence: 0.81
- source_policy_version: deal_role_v2.0_dma_role_lens

## Role Reason
입력 routing signal 기준으로 R1_BANK_CREDIT_SCREENING trigger가 가장 강하게 확인되어 primary_role을 R1_BANK_CREDIT_SCREENING(기업여신)로 분류했다. secondary_roles=R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE, R6_GROUP_STRATEGIC_ALLOCATION. 이 단계는 논문·법령에서 도출한 업무 라우팅 원칙을 코드화한 것이며, 최종 승인/조건부 승인/유보/부결 판단은 수행하지 않는다.

## Core Question
이 건은 은행이 상환재원·부도위험·차주 정보비대칭 완화·여신조건을 중심으로 검토해야 하는 기업여신인가?

## Business Opportunity Tags
- bank_credit_opportunity
- working_capital_opportunity
- facility_loan_opportunity
- customer_contract_finance_opportunity
- supply_chain_finance_opportunity
- group_allocation_required
- joint_affiliate_review_required

## Primary Agents
- Finance
- Credit & Collateral

## Supporting Agents
- Risk
- Customer Contract
- Macro
- JB Business/Fit
- Finance
- Credit & Collateral
- Facility & Leasing
- Tech/IP

## Decision Questions
- 자금 목적이 운전자금, 시설자금, 차환, 신용한도, 지급보증 중 어디에 가까운가?
- 상환재원이 영업현금흐름, 매출채권 회수, 담보처분, 보증기관 보강 중 무엇인가?
- 재무비율 기반 부실징후와 관계형 금융으로 완화 가능한 정보비대칭을 구분했는가?
- 금리·수수료·담보·약정조건이 위험 수준과 맞는가?
- 고객사 신용 또는 구매확약이 상환재원·리스료 회수·사업화 검증으로 작동하는가?
- 매출채권의 회수조건과 지급기간이 금융구조와 맞는가?
- 수요예측 공유나 장기계약이 실질적인 금융 리스크 완화로 이어지는가?
- 은행, 캐피탈, 인베스트먼트 중 어떤 계열사와 결합할 때 가장 자연스러운가?
- 복수 계열사 후보가 동시에 활성화되는가?
- 그룹 차원의 자본배분, 익스포저 집중, 위험전이, 이해상충 관리가 필요한가?
- 공동검토 시 고객정보 공유와 내부통제 절차를 분리해서 관리해야 하는가?
- 지주는 승인자가 아니라 주관/공동검토 계열사 배분과 리스크 관제 역할에 머무르는가?

## Scoring Dimensions
- 상환재원 명확성
- 재무비율 안정성
- 정보비대칭 완화
- 담보/보증 보강
- 위험대비 가격조건
- 계약 지속성
- 구매자 신용
- 매출채권 회수성
- 지급조건 안정성
- 공급망 관계 강도
- 계열사 공동검토 필요성
- 위험전이 가능성
- 이해상충 가능성
- 그룹 익스포저 집중
- 내부통제 필요성

## Risk Flags
- 현금흐름 적자 지속
- 이자보상배율 악화
- 단기차입 급증
- 담보가치 불확실
- 관계형 금융 과신
- 고객집중도 과다
- 계약 해지 가능성
- 매출채권 회수 지연
- 구매자 신용 악화
- 수요예측 불일치
- 그룹 익스포저 집중
- 계열사 간 이해상충
- 위험전이
- 고객정보 관리 미비
- 지주 역할 과잉

## Exclusion Rules
- 주가 상승 가능성, 테마성, 기술 기대감만으로 R1을 선택하지 않는다.
- 리스 대상 자산·잔존가치·회수권이 핵심이면 R2를 우선하고 R1은 보조로 둔다.
- 펀드 편입·환매·청산 가능성이 핵심이면 R3를 우선한다.
- 매출채권·구매자 신용·공급망 대금회수가 중심이면 R5를 독립 Role로 고려한다.
- 고객사 이름만 있고 계약·발주·채권·지급조건이 없으면 R5 신뢰도를 낮춘다.
- 설비자산과 회수권이 핵심이면 R2를 우선하고 R5는 보조로 둔다.
- 특허/IP와 투자조건이 핵심이면 R4를 우선한다.
- R6를 개별 계열사의 승인 판단으로 표현하지 않는다.
- 단일 계열사 업무가 명확하고 그룹 이슈가 없으면 R6를 primary로 두지 않는다.
- 고객정보 공유가 필요하다는 이유만으로 정보 제공이 허용된다고 단정하지 않는다.

## Next-Best-Action Focus
- 기업여신 상담 후보 등록
- 운전자금·시설자금 구분
- 상환재원·담보 보강 검토
- 조건부 취급 시 Covenant 후보 정리
- 고객계약 기반 금융 후보
- 매출채권/구매확약 구조 검토
- 공급망금융 가능성 검토
- 은행·캐피탈 공동검토 여부 확인
- 주관 계열사 후보 정리
- 공동검토 계열사 지정
- 그룹 리스크 관제 항목 정리
- 내부통제 검토 경로 분리

## Post-Monitoring Focus
- 차입금 증가
- 이자 부담 확대
- 현금흐름 악화
- 감사의견 변화
- 약정위반
- 신용위험 이벤트
- 계약 갱신/해지
- 매출채권 회수 지연
- 주요 고객사 신용 변화
- 납품 지연
- 수요예측 변동
- 그룹 익스포저
- 위험전이
- 이해상충
- 자본배분 변화
- 내부통제 이슈

## Affiliate Mapping Hint
```json
{
  "primary": [
    "전북은행",
    "광주은행"
  ],
  "secondary": [
    "JB금융지주",
    "JB우리캐피탈",
    "JB인베스트먼트",
    "JB자산운용"
  ]
}
```

## JB Affiliate Alignment
```json
{
  "전북은행": {
    "matched_roles": [
      "R1_BANK_CREDIT_SCREENING",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"
    ],
    "business_scope": "은행 기업여신, 운전자금, 시설자금, 매출채권·구매확약 기반 운전자금, 지역기업 금융지원",
    "router_rule": "상환재원·차입·기업여신이 중심이면 R1, 구매자 신용·매출채권·공급망금융이 중심이면 R5 후보로 둔다."
  },
  "광주은행": {
    "matched_roles": [
      "R1_BANK_CREDIT_SCREENING",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"
    ],
    "business_scope": "은행 기업여신, 지역·중소·중견기업 금융지원, 매출채권·납품계약 기반 운전자금 검토",
    "router_rule": "은행성 신용공여·지역기업 금융·거래관계 기반 여신이면 전북은행과 병렬 후보로 둔다."
  },
  "JB우리캐피탈": {
    "matched_roles": [
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"
    ],
    "business_scope": "설비금융, 리스, 장비금융, 캐피탈성 기업금융, 동산·매출채권 연계 구조화 가능성",
    "router_rule": "설비·장비·리스는 R2 1차 후보, 매출채권·구매확약·SCF와 장비금융이 결합되면 R5 공동 후보로 둔다."
  },
  "JB금융지주": {
    "matched_roles": [
      "R1_BANK_CREDIT_SCREENING",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE",
      "R6_GROUP_STRATEGIC_ALLOCATION"
    ],
    "business_scope": "그룹 포트폴리오 배분, 계열사 공동검토, 위험전이·이해상충·내부통제·자본배분 관제",
    "router_rule": "복수 계열사 후보, 내부자본시장 배분, 그룹 리스크·규제·지배구조 쟁점이 있으면 공동검토·관제 후보로 둔다."
  }
}
```

## Auditor Handoff
```json
{
  "auditor_stage": "4-step",
  "use_in_step_1_data_integrity": false,
  "use_in_step_2_domain_logic": true,
  "use_in_step_3_policy_affiliate_fit": true,
  "use_in_step_4_dma_reconciliation": true,
  "role_codes_for_policy_fit": [
    "R1_BANK_CREDIT_SCREENING",
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE",
    "R6_GROUP_STRATEGIC_ALLOCATION"
  ],
  "role_scores": {
    "R1_BANK_CREDIT_SCREENING": 15,
    "R2_FACILITY_LEASING_FINANCE": 0,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 0,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 6,
    "R6_GROUP_STRATEGIC_ALLOCATION": 2
  },
  "role_trigger_hits": {
    "R1_BANK_CREDIT_SCREENING": [
      "기업여신",
      "운전자금",
      "여신",
      "상환",
      "이자보상",
      "차입",
      "차입금",
      "부채",
      "이자",
      "담보",
      "보증"
    ],
    "R2_FACILITY_LEASING_FINANCE": [],
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": [],
    "R4_VENTURE_STRATEGIC_INVESTMENT": [],
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": [
      "매출채권",
      "고객사"
    ],
    "R6_GROUP_STRATEGIC_ALLOCATION": [
      "복수 Role 공동검토"
    ]
  },
  "policy_fit_focus_by_role": {
    "R1_BANK_CREDIT_SCREENING": {
      "scoring_dimensions": [
        "상환재원 명확성",
        "재무비율 안정성",
        "정보비대칭 완화",
        "담보/보증 보강",
        "위험대비 가격조건"
      ],
      "risk_flags": [
        "현금흐름 적자 지속",
        "이자보상배율 악화",
        "단기차입 급증",
        "담보가치 불확실",
        "관계형 금융 과신"
      ],
      "exclusion_rules": [
        "주가 상승 가능성, 테마성, 기술 기대감만으로 R1을 선택하지 않는다.",
        "리스 대상 자산·잔존가치·회수권이 핵심이면 R2를 우선하고 R1은 보조로 둔다.",
        "펀드 편입·환매·청산 가능성이 핵심이면 R3를 우선한다.",
        "매출채권·구매자 신용·공급망 대금회수가 중심이면 R5를 독립 Role로 고려한다."
      ]
    },
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": {
      "scoring_dimensions": [
        "계약 지속성",
        "구매자 신용",
        "매출채권 회수성",
        "지급조건 안정성",
        "공급망 관계 강도"
      ],
      "risk_flags": [
        "고객집중도 과다",
        "계약 해지 가능성",
        "매출채권 회수 지연",
        "구매자 신용 악화",
        "수요예측 불일치"
      ],
      "exclusion_rules": [
        "고객사 이름만 있고 계약·발주·채권·지급조건이 없으면 R5 신뢰도를 낮춘다.",
        "설비자산과 회수권이 핵심이면 R2를 우선하고 R5는 보조로 둔다.",
        "특허/IP와 투자조건이 핵심이면 R4를 우선한다."
      ]
    },
    "R6_GROUP_STRATEGIC_ALLOCATION": {
      "scoring_dimensions": [
        "계열사 공동검토 필요성",
        "위험전이 가능성",
        "이해상충 가능성",
        "그룹 익스포저 집중",
        "내부통제 필요성"
      ],
      "risk_flags": [
        "그룹 익스포저 집중",
        "계열사 간 이해상충",
        "위험전이",
        "고객정보 관리 미비",
        "지주 역할 과잉"
      ],
      "exclusion_rules": [
        "R6를 개별 계열사의 승인 판단으로 표현하지 않는다.",
        "단일 계열사 업무가 명확하고 그룹 이슈가 없으면 R6를 primary로 두지 않는다.",
        "고객정보 공유가 필요하다는 이유만으로 정보 제공이 허용된다고 단정하지 않는다."
      ]
    }
  },
  "note": "0단계는 업무 역할과 계열사 라우팅 맥락 및 DMA role prior만 제공한다. 세부 도메인 판단과 최종 의사결정은 기존 11개 Agent, Auditor, Chair가 수행한다."
}
```

## Role Scores
```json
{
  "R1_BANK_CREDIT_SCREENING": 15,
  "R2_FACILITY_LEASING_FINANCE": 0,
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0,
  "R4_VENTURE_STRATEGIC_INVESTMENT": 0,
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 6,
  "R6_GROUP_STRATEGIC_ALLOCATION": 2
}
```

## Role Trigger Hits
```json
{
  "R1_BANK_CREDIT_SCREENING": [
    "기업여신",
    "운전자금",
    "여신",
    "상환",
    "이자보상",
    "차입",
    "차입금",
    "부채",
    "이자",
    "담보",
    "보증"
  ],
  "R2_FACILITY_LEASING_FINANCE": [],
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": [],
  "R4_VENTURE_STRATEGIC_INVESTMENT": [],
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": [
    "매출채권",
    "고객사"
  ],
  "R6_GROUP_STRATEGIC_ALLOCATION": [
    "복수 Role 공동검토"
  ]
}
```

## DMA Role Priors
```json
{
  "R1_BANK_CREDIT_SCREENING": 0.6522,
  "R2_FACILITY_LEASING_FINANCE": 0.0,
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.0,
  "R4_VENTURE_STRATEGIC_INVESTMENT": 0.0,
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.2609,
  "R6_GROUP_STRATEGIC_ALLOCATION": 0.087
}
```

## DMA Inputs
```json
{
  "data_coverage": 0.869,
  "source_authority_score": 0.55,
  "recency_score": 0.5,
  "signal_strength": 1.0,
  "conflict_count": 0,
  "missing_critical_count": 0,
  "active_role_count": 3,
  "input_signal_presence": {
    "has_company": true,
    "has_field": true,
    "has_deal_summary": true,
    "has_routing_signals": true,
    "has_seed_basis": false,
    "has_source_refs": false,
    "has_as_of": false,
    "has_any_routing_text": true
  },
  "reset_policy": {
    "forgetting_factor_hint": 0.9,
    "reset_cycle": "quarterly_or_new_financial_statement",
    "reason": "재무제표·차입금·현금흐름 갱신 주기를 반영한다."
  },
  "dynamic_occams_window_hint": {
    "prune_if_prior_below": 0.1,
    "never_prune_if_hard_gate_or_group_risk_triggered": true,
    "note": "0단계는 role prior만 제공한다. downstream Auditor Step 4에서 agent 품질지표와 결합한다."
  }
}
```

## DMA Handoff
```json
{
  "target_stage": "Auditor Step 4 - DMA Reconciliation",
  "purpose": "role routing prior와 데이터 품질 신호를 후속 11개 Specialist Agent의 domain_signal 가중치 계산에 전달",
  "not_decision_label": true,
  "active_roles": [
    "R1_BANK_CREDIT_SCREENING",
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE",
    "R6_GROUP_STRATEGIC_ALLOCATION"
  ],
  "role_priors": {
    "R1_BANK_CREDIT_SCREENING": 0.6522,
    "R2_FACILITY_LEASING_FINANCE": 0.0,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.0,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 0.0,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.2609,
    "R6_GROUP_STRATEGIC_ALLOCATION": 0.087
  },
  "quality_inputs": {
    "data_coverage": 0.869,
    "source_authority_score": 0.55,
    "recency_score": 0.5,
    "conflict_count": 0,
    "missing_critical_count": 0
  },
  "reset_policy": {
    "forgetting_factor_hint": 0.9,
    "reset_cycle": "quarterly_or_new_financial_statement",
    "reason": "재무제표·차입금·현금흐름 갱신 주기를 반영한다."
  },
  "model_space_control": {
    "prune_if_prior_below": 0.1,
    "never_prune_if_hard_gate_or_group_risk_triggered": true,
    "note": "0단계는 role prior만 제공한다. downstream Auditor Step 4에서 agent 품질지표와 결합한다."
  }
}
```

## Next Router Instruction
JB Affiliate Router는 전북은행, 광주은행을 1차 후보로 두고, JB금융지주, JB우리캐피탈, JB인베스트먼트, JB자산운용을 2차/공동검토 후보로 검토한다. 계열사 최종 배정, 조건부 승인, 유보, 부결은 Auditor와 Chair 단계에서만 정리한다.
