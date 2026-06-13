# Deal Role & Business Opportunity Lens

- generated_at: 2026-06-12T16:30:41
- primary_role: R4_VENTURE_STRATEGIC_INVESTMENT
- secondary_roles: 
- role_confidence: 0.82
- source_policy_version: deal_role_v2.0_dma_role_lens

## Role Reason
입력 routing signal 기준으로 R4_VENTURE_STRATEGIC_INVESTMENT trigger가 가장 강하게 확인되어 primary_role을 R4_VENTURE_STRATEGIC_INVESTMENT(벤처·전략투자)로 분류했다. secondary_roles=없음. 이 단계는 논문·법령에서 도출한 업무 라우팅 원칙을 코드화한 것이며, 최종 승인/조건부 승인/유보/부결 판단은 수행하지 않는다.

## Core Question
이 건은 대출이나 리스보다 기술/IP와 사업화 upside를 기반으로 투자 검토해야 하는가?

## Business Opportunity Tags
- strategic_investment_opportunity
- technology_partnership_opportunity

## Primary Agents
- Tech/IP
- Valuation

## Supporting Agents
- Customer Contract
- Market
- Risk
- Liquidity
- JB Business/Fit

## Decision Questions
- 특허/IP가 단순 보유를 넘어 사업화·방어력·시장접근성을 설명하는가?
- 고객채택, PoC, 양산, 파트너 endorsement가 기술 리스크를 낮추는가?
- 거래조건과 투자 후 모니터링 구조가 downside risk를 통제하는가?
- 은행여신보다 지분/전환증권/전략투자 방식이 더 적합한가?

## Scoring Dimensions
- IP 신호의 질
- 사업화·고객채택
- 시장·경쟁 구도
- 거래조건 통제력
- 투자 후 모니터링 가능성

## Risk Flags
- 특허 수량 과신
- PoC 미전환
- 과도한 밸류에이션
- 후속투자 희석
- exit 불확실

## Exclusion Rules
- 특허 수량만으로 R4를 선택하지 않는다.
- 명확한 리스 대상 자산·잔존가치가 핵심이면 R2를 우선한다.
- 상장 포트폴리오 편입의 거래대금·환매 문제가 핵심이면 R3를 우선한다.
- 구매확약·매출채권·공급망금융이 핵심이면 R5를 함께 검토한다.

## Next-Best-Action Focus
- 투자검토 메모 후보
- 기술/IP·고객채택 검토
- 거래조건/전환증권 구조 검토
- 전략적 제휴 가능성 확인

## Post-Monitoring Focus
- 기술사업화 지연
- 고객채택 변화
- 후속투자·희석 이벤트
- 핵심특허 분쟁
- exit 가능성 변화

## Affiliate Mapping Hint
```json
{
  "primary": [
    "JB인베스트먼트"
  ],
  "secondary": [
    "JB금융지주",
    "JB우리캐피탈"
  ]
}
```

## JB Affiliate Alignment
```json
{
  "JB인베스트먼트": {
    "matched_roles": [
      "R4_VENTURE_STRATEGIC_INVESTMENT"
    ],
    "business_scope": "벤처·전략투자, 신기술·신성장 사업 발굴, 투자 후 모니터링, 전환증권·조건부 투자 검토",
    "router_rule": "기술/IP, 고객채택, 전략적 제휴, 투자조건, 성장성·회수 가능성 검토가 핵심이면 1차 후보로 둔다."
  },
  "JB금융지주": {
    "matched_roles": [
      "R4_VENTURE_STRATEGIC_INVESTMENT"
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
    "R4_VENTURE_STRATEGIC_INVESTMENT"
  ],
  "role_scores": {
    "R1_BANK_CREDIT_SCREENING": 0,
    "R2_FACILITY_LEASING_FINANCE": 3,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 6,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 23,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 2,
    "R6_GROUP_STRATEGIC_ALLOCATION": 0
  },
  "role_trigger_hits": {
    "R1_BANK_CREDIT_SCREENING": [],
    "R2_FACILITY_LEASING_FINANCE": [
      "리스"
    ],
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": [
      "포트폴리오",
      "편입"
    ],
    "R4_VENTURE_STRATEGIC_INVESTMENT": [
      "벤처",
      "전략투자",
      "특허",
      "ip",
      "poc",
      "exit",
      "투자",
      "r&d",
      "양산",
      "고객채택",
      "회수"
    ],
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": [
      "양산"
    ],
    "R6_GROUP_STRATEGIC_ALLOCATION": []
  },
  "policy_fit_focus_by_role": {
    "R4_VENTURE_STRATEGIC_INVESTMENT": {
      "scoring_dimensions": [
        "IP 신호의 질",
        "사업화·고객채택",
        "시장·경쟁 구도",
        "거래조건 통제력",
        "투자 후 모니터링 가능성"
      ],
      "risk_flags": [
        "특허 수량 과신",
        "PoC 미전환",
        "과도한 밸류에이션",
        "후속투자 희석",
        "exit 불확실"
      ],
      "exclusion_rules": [
        "특허 수량만으로 R4를 선택하지 않는다.",
        "명확한 리스 대상 자산·잔존가치가 핵심이면 R2를 우선한다.",
        "상장 포트폴리오 편입의 거래대금·환매 문제가 핵심이면 R3를 우선한다.",
        "구매확약·매출채권·공급망금융이 핵심이면 R5를 함께 검토한다."
      ]
    }
  },
  "note": "0단계는 업무 역할과 계열사 라우팅 맥락 및 DMA role prior만 제공한다. 세부 도메인 판단과 최종 의사결정은 기존 11개 Agent, Auditor, Chair가 수행한다."
}
```

## Role Scores
```json
{
  "R1_BANK_CREDIT_SCREENING": 0,
  "R2_FACILITY_LEASING_FINANCE": 3,
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 6,
  "R4_VENTURE_STRATEGIC_INVESTMENT": 23,
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 2,
  "R6_GROUP_STRATEGIC_ALLOCATION": 0
}
```

## Role Trigger Hits
```json
{
  "R1_BANK_CREDIT_SCREENING": [],
  "R2_FACILITY_LEASING_FINANCE": [
    "리스"
  ],
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": [
    "포트폴리오",
    "편입"
  ],
  "R4_VENTURE_STRATEGIC_INVESTMENT": [
    "벤처",
    "전략투자",
    "특허",
    "ip",
    "poc",
    "exit",
    "투자",
    "r&d",
    "양산",
    "고객채택",
    "회수"
  ],
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": [
    "양산"
  ],
  "R6_GROUP_STRATEGIC_ALLOCATION": []
}
```

## DMA Role Priors
```json
{
  "R1_BANK_CREDIT_SCREENING": 0.0,
  "R2_FACILITY_LEASING_FINANCE": 0.0882,
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.1765,
  "R4_VENTURE_STRATEGIC_INVESTMENT": 0.6765,
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.0588,
  "R6_GROUP_STRATEGIC_ALLOCATION": 0.0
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
  "active_role_count": 1,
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
    "forgetting_factor_hint": 0.92,
    "reset_cycle": "quarterly_or_ip_customer_event",
    "reason": "특허/IP·고객채택·회수전략은 비교적 느리게 바뀌지만 이벤트 발생 시 즉시 갱신한다."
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
    "R4_VENTURE_STRATEGIC_INVESTMENT"
  ],
  "role_priors": {
    "R1_BANK_CREDIT_SCREENING": 0.0,
    "R2_FACILITY_LEASING_FINANCE": 0.0882,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.1765,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 0.6765,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.0588,
    "R6_GROUP_STRATEGIC_ALLOCATION": 0.0
  },
  "quality_inputs": {
    "data_coverage": 0.869,
    "source_authority_score": 0.55,
    "recency_score": 0.5,
    "conflict_count": 0,
    "missing_critical_count": 0
  },
  "reset_policy": {
    "forgetting_factor_hint": 0.92,
    "reset_cycle": "quarterly_or_ip_customer_event",
    "reason": "특허/IP·고객채택·회수전략은 비교적 느리게 바뀌지만 이벤트 발생 시 즉시 갱신한다."
  },
  "model_space_control": {
    "prune_if_prior_below": 0.1,
    "never_prune_if_hard_gate_or_group_risk_triggered": true,
    "note": "0단계는 role prior만 제공한다. downstream Auditor Step 4에서 agent 품질지표와 결합한다."
  }
}
```

## Next Router Instruction
JB Affiliate Router는 JB인베스트먼트을 1차 후보로 두고, JB금융지주, JB우리캐피탈을 2차/공동검토 후보로 검토한다. 계열사 최종 배정, 조건부 승인, 유보, 부결은 Auditor와 Chair 단계에서만 정리한다.
