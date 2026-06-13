# JB Affiliate Router

- generated_at: 2026-06-12T16:30:43
- router_policy_version: jb_affiliate_router_v1.2_dma_connected
- joint_review_required: True

## Primary Affiliate Candidates
- 전북은행
- 광주은행

## Secondary Affiliate Candidates
- JB우리캐피탈
- JB자산운용
- JB인베스트먼트

## Group Coordinator Candidates
- JB금융지주

## Monitor Only Affiliates
- 없음

## Deferred Affiliates
- 없음

## Routing Reason
0단계 primary_role=R1_BANK_CREDIT_SCREENING 기준으로 1차 후보는 전북은행, 광주은행, 2차 후보는 JB우리캐피탈, JB자산운용, JB인베스트먼트, 그룹 관제 후보는 JB금융지주로 라우팅했다. 라우팅 상태는 공동검토 필요이며, 이 결과는 승인 판단이 아니라 후속 Intake/Agent 실행 우선순위와 Chair 보고서의 계열사 후보 설명에 사용된다.

## Affiliate Routing Matrix
```json
{
  "전북은행": {
    "affiliate": "전북은행",
    "route_type": "primary",
    "routing_score": 100,
    "matched_roles": [
      "R1_BANK_CREDIT_SCREENING",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"
    ],
    "matched_business_tags": [
      "working_capital_opportunity",
      "facility_loan_opportunity",
      "customer_contract_finance_opportunity",
      "supply_chain_finance_opportunity"
    ],
    "business_scope": "은행 기업여신, 운전자금, 시설자금, 거래관계 기반 중소·중견기업 금융지원",
    "routing_basis": [
      "R1_BANK_CREDIT_SCREENING primary role primary affiliate rule",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE secondary role primary affiliate rule",
      "deal_role affiliate_mapping_hint.primary",
      "business_opportunity_tag:working_capital_opportunity",
      "business_opportunity_tag:facility_loan_opportunity",
      "business_opportunity_tag:customer_contract_finance_opportunity",
      "business_opportunity_tag:supply_chain_finance_opportunity",
      "dma_role_prior:R1_BANK_CREDIT_SCREENING=0.6522",
      "dma_role_prior:R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE=0.2609"
    ],
    "recommended_intakes": [
      "finance",
      "credit_collateral",
      "customer_contract",
      "risk",
      "macro",
      "jb_business"
    ],
    "recommended_agents": [
      "Finance",
      "Credit & Collateral",
      "Customer Contract",
      "Risk",
      "Macro",
      "JB Business/Fit"
    ],
    "next_action_focus": [
      "기업여신 상담 후보",
      "운전자금/시설자금 공동검토",
      "여신조건 사전검토"
    ],
    "post_monitoring_focus": [
      "현금흐름 변화",
      "차입금 증가",
      "연체·부실 조기경보",
      "주요 거래처 변화"
    ],
    "handoff_note": "계열사 최종 배정 또는 승인 판단이 아니라, 후속 Intake/Agent 실행과 Chair 보고서 작성을 위한 후보 라우팅입니다."
  },
  "광주은행": {
    "affiliate": "광주은행",
    "route_type": "primary",
    "routing_score": 100,
    "matched_roles": [
      "R1_BANK_CREDIT_SCREENING",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"
    ],
    "matched_business_tags": [
      "working_capital_opportunity",
      "facility_loan_opportunity",
      "customer_contract_finance_opportunity",
      "supply_chain_finance_opportunity"
    ],
    "business_scope": "은행 기업여신, 지역·중소·중견기업 금융지원, 거래관계 기반 기업금융",
    "routing_basis": [
      "R1_BANK_CREDIT_SCREENING primary role primary affiliate rule",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE secondary role primary affiliate rule",
      "deal_role affiliate_mapping_hint.primary",
      "business_opportunity_tag:working_capital_opportunity",
      "business_opportunity_tag:facility_loan_opportunity",
      "business_opportunity_tag:customer_contract_finance_opportunity",
      "business_opportunity_tag:supply_chain_finance_opportunity",
      "dma_role_prior:R1_BANK_CREDIT_SCREENING=0.6522",
      "dma_role_prior:R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE=0.2609"
    ],
    "recommended_intakes": [
      "finance",
      "credit_collateral",
      "customer_contract",
      "risk",
      "macro",
      "jb_business"
    ],
    "recommended_agents": [
      "Finance",
      "Credit & Collateral",
      "Customer Contract",
      "Risk",
      "Macro",
      "JB Business/Fit"
    ],
    "next_action_focus": [
      "기업여신 상담 후보",
      "지역/중소기업 금융지원 관점 검토",
      "공동여신 가능성 검토"
    ],
    "post_monitoring_focus": [
      "현금흐름 변화",
      "차입금 증가",
      "연체·부실 조기경보",
      "거래관계 변화"
    ],
    "handoff_note": "계열사 최종 배정 또는 승인 판단이 아니라, 후속 Intake/Agent 실행과 Chair 보고서 작성을 위한 후보 라우팅입니다."
  },
  "JB우리캐피탈": {
    "affiliate": "JB우리캐피탈",
    "route_type": "secondary",
    "routing_score": 81,
    "matched_roles": [
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"
    ],
    "matched_business_tags": [
      "facility_loan_opportunity",
      "customer_contract_finance_opportunity",
      "supply_chain_finance_opportunity"
    ],
    "business_scope": "설비금융, 리스, 장비금융, 캐피탈성 기업금융, 구조화금융 검토",
    "routing_basis": [
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE secondary role primary affiliate rule",
      "deal_role affiliate_mapping_hint.secondary",
      "business_opportunity_tag:facility_loan_opportunity",
      "business_opportunity_tag:customer_contract_finance_opportunity",
      "business_opportunity_tag:supply_chain_finance_opportunity",
      "dma_role_prior:R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE=0.2609"
    ],
    "recommended_intakes": [
      "facility_leasing",
      "finance",
      "credit_collateral",
      "risk",
      "customer_contract",
      "jb_business"
    ],
    "recommended_agents": [
      "Facility & Leasing",
      "Finance",
      "Credit & Collateral",
      "Risk",
      "Customer Contract",
      "JB Business/Fit"
    ],
    "next_action_focus": [
      "설비금융/리스 후보",
      "장비금융 구조 검토",
      "은행 시설자금 공동검토 여부 판단"
    ],
    "post_monitoring_focus": [
      "리스료 연체",
      "설비 가동률",
      "자산가치 변화",
      "차주 신용 변화"
    ],
    "handoff_note": "계열사 최종 배정 또는 승인 판단이 아니라, 후속 Intake/Agent 실행과 Chair 보고서 작성을 위한 후보 라우팅입니다."
  },
  "JB자산운용": {
    "affiliate": "JB자산운용",
    "route_type": "secondary",
    "routing_score": 8,
    "matched_roles": [],
    "matched_business_tags": [],
    "business_scope": "상장자산 포트폴리오 편입, 펀드 운용, 유동성·변동성·환매 리스크 관리",
    "routing_basis": [
      "deal_role affiliate_mapping_hint.secondary"
    ],
    "recommended_intakes": [
      "liquidity",
      "valuation",
      "market",
      "risk",
      "macro",
      "jb_business"
    ],
    "recommended_agents": [
      "Liquidity",
      "Valuation",
      "Market",
      "Risk",
      "Macro",
      "JB Business/Fit"
    ],
    "next_action_focus": [
      "포트폴리오 편입 후보",
      "운용 한도 검토",
      "유동성·변동성 관점 검토"
    ],
    "post_monitoring_focus": [
      "거래대금 변화",
      "변동성 확대",
      "MDD 확대",
      "거래정지·공시 리스크"
    ],
    "handoff_note": "계열사 최종 배정 또는 승인 판단이 아니라, 후속 Intake/Agent 실행과 Chair 보고서 작성을 위한 후보 라우팅입니다."
  },
  "JB인베스트먼트": {
    "affiliate": "JB인베스트먼트",
    "route_type": "secondary",
    "routing_score": 8,
    "matched_roles": [],
    "matched_business_tags": [],
    "business_scope": "벤처·전략투자, 신기술·신성장 사업 발굴, 투자 후 모니터링",
    "routing_basis": [
      "deal_role affiliate_mapping_hint.secondary"
    ],
    "recommended_intakes": [
      "tech",
      "customer_contract",
      "valuation",
      "market",
      "risk",
      "jb_business"
    ],
    "recommended_agents": [
      "Tech/IP",
      "Customer Contract",
      "Valuation",
      "Market",
      "Risk",
      "JB Business/Fit"
    ],
    "next_action_focus": [
      "전략투자 후보",
      "투자검토 메모 후보",
      "기술/IP·사업화 관점 검토"
    ],
    "post_monitoring_focus": [
      "기술사업화 지연",
      "고객채택 변화",
      "후속투자·희석 이벤트",
      "회수 가능성 변화"
    ],
    "handoff_note": "계열사 최종 배정 또는 승인 판단이 아니라, 후속 Intake/Agent 실행과 Chair 보고서 작성을 위한 후보 라우팅입니다."
  },
  "JB금융지주": {
    "affiliate": "JB금융지주",
    "route_type": "group_coordinator",
    "routing_score": 100,
    "matched_roles": [
      "R1_BANK_CREDIT_SCREENING",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE",
      "R6_GROUP_STRATEGIC_ALLOCATION"
    ],
    "matched_business_tags": [
      "group_allocation_required",
      "joint_affiliate_review_required"
    ],
    "business_scope": "그룹 포트폴리오 배분, 계열사 공동검토, 위험전이·이해상충·내부통제 관제",
    "routing_basis": [
      "R1_BANK_CREDIT_SCREENING group coordinator rule",
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE group coordinator rule",
      "R6_GROUP_STRATEGIC_ALLOCATION secondary role primary affiliate rule",
      "deal_role affiliate_mapping_hint.secondary",
      "business_opportunity_tag:group_allocation_required",
      "business_opportunity_tag:joint_affiliate_review_required",
      "dma_role_prior_group:R1_BANK_CREDIT_SCREENING=0.6522",
      "dma_role_prior_group:R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE=0.2609",
      "dma_role_prior:R6_GROUP_STRATEGIC_ALLOCATION=0.0870",
      "multiple business affiliates active, group coordination required"
    ],
    "recommended_intakes": [
      "jb_business",
      "risk",
      "macro"
    ],
    "recommended_agents": [
      "JB Business/Fit",
      "Risk",
      "Macro"
    ],
    "next_action_focus": [
      "그룹 공동검토 관제",
      "주관/공동검토 계열사 배분",
      "그룹 리스크 관제"
    ],
    "post_monitoring_focus": [
      "그룹 익스포저 집중",
      "위험전이",
      "이해상충",
      "내부통제 이슈"
    ],
    "handoff_note": "계열사 최종 배정 또는 승인 판단이 아니라, 후속 Intake/Agent 실행과 Chair 보고서 작성을 위한 후보 라우팅입니다."
  }
}
```

## Specialist Activation Plan
```json
{
  "priority_agents": [
    "Finance",
    "Credit & Collateral",
    "Customer Contract",
    "Risk",
    "Macro",
    "JB Business/Fit"
  ],
  "supporting_agents": [
    "Facility & Leasing",
    "Liquidity",
    "Valuation",
    "Market",
    "Tech/IP"
  ],
  "deferred_agents": []
}
```

## Intake Activation Plan
```json
{
  "priority_intakes": [
    "finance",
    "credit_collateral",
    "customer_contract",
    "risk",
    "macro",
    "jb_business"
  ],
  "supporting_intakes": [
    "facility_leasing",
    "liquidity",
    "valuation",
    "market",
    "tech"
  ],
  "deferred_intakes": []
}
```

## Next-Best-Action Seed
```json
{
  "전북은행": [
    "기업여신 상담 후보",
    "운전자금/시설자금 공동검토",
    "여신조건 사전검토"
  ],
  "광주은행": [
    "기업여신 상담 후보",
    "지역/중소기업 금융지원 관점 검토",
    "공동여신 가능성 검토"
  ],
  "JB우리캐피탈": [
    "설비금융/리스 후보",
    "장비금융 구조 검토",
    "은행 시설자금 공동검토 여부 판단"
  ],
  "JB자산운용": [
    "포트폴리오 편입 후보",
    "운용 한도 검토",
    "유동성·변동성 관점 검토"
  ],
  "JB인베스트먼트": [
    "전략투자 후보",
    "투자검토 메모 후보",
    "기술/IP·사업화 관점 검토"
  ],
  "JB금융지주": [
    "그룹 공동검토 관제",
    "주관/공동검토 계열사 배분",
    "그룹 리스크 관제"
  ]
}
```

## Post-Monitoring Seed
```json
{
  "전북은행": [
    "현금흐름 변화",
    "차입금 증가",
    "연체·부실 조기경보",
    "주요 거래처 변화"
  ],
  "광주은행": [
    "현금흐름 변화",
    "차입금 증가",
    "연체·부실 조기경보",
    "거래관계 변화"
  ],
  "JB우리캐피탈": [
    "리스료 연체",
    "설비 가동률",
    "자산가치 변화",
    "차주 신용 변화"
  ],
  "JB자산운용": [
    "거래대금 변화",
    "변동성 확대",
    "MDD 확대",
    "거래정지·공시 리스크"
  ],
  "JB인베스트먼트": [
    "기술사업화 지연",
    "고객채택 변화",
    "후속투자·희석 이벤트",
    "회수 가능성 변화"
  ],
  "JB금융지주": [
    "그룹 익스포저 집중",
    "위험전이",
    "이해상충",
    "내부통제 이슈"
  ]
}
```

## Auditor Handoff
```json
{
  "use_in_step_1_data_integrity": false,
  "use_in_step_2_domain_logic": false,
  "use_in_step_3_policy_affiliate_fit": true,
  "use_in_step_4_dma_reconciliation": true,
  "router_output_is_final_decision": false,
  "upstream_role_priors": {
    "R1_BANK_CREDIT_SCREENING": 0.6522,
    "R2_FACILITY_LEASING_FINANCE": 0.0,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.0,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 0.0,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.2609,
    "R6_GROUP_STRATEGIC_ALLOCATION": 0.087
  },
  "router_dma_handoff": {
    "target_stage": "Auditor Step 3 Policy/Affiliate Fit + Step 4 DMA Reconciliation",
    "purpose": "0단계 Role prior를 1단계 계열사 routing prior로 연결하여 후속 11개 Intake/Agent 실행 우선순위와 Auditor DMA 조정에 전달",
    "not_decision_label": true,
    "upstream_role_priors": {
      "R1_BANK_CREDIT_SCREENING": 0.6522,
      "R2_FACILITY_LEASING_FINANCE": 0.0,
      "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.0,
      "R4_VENTURE_STRATEGIC_INVESTMENT": 0.0,
      "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.2609,
      "R6_GROUP_STRATEGIC_ALLOCATION": 0.087
    },
    "affiliate_priors": {
      "전북은행": 0.2519,
      "광주은행": 0.2519,
      "JB우리캐피탈": 0.204,
      "JB자산운용": 0.0202,
      "JB인베스트먼트": 0.0202,
      "JB금융지주": 0.2519
    },
    "active_affiliates": [
      "전북은행",
      "광주은행",
      "JB우리캐피탈",
      "JB자산운용",
      "JB인베스트먼트",
      "JB금융지주"
    ],
    "primary_affiliates": [
      "전북은행",
      "광주은행"
    ],
    "secondary_affiliates": [
      "JB우리캐피탈",
      "JB자산운용",
      "JB인베스트먼트"
    ],
    "group_coordinators": [
      "JB금융지주"
    ],
    "quality_inputs": {
      "upstream_data_coverage": 0.869,
      "upstream_source_authority_score": 0.55,
      "router_route_coverage": 1.0,
      "router_primary_strength": 1.0,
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
  },
  "note": "JB Affiliate Router는 계열사 후보와 공동검토 흐름 및 DMA affiliate prior만 제공한다."
}
```

## Chair Handoff
```json
{
  "report_sections": [
    "추천 계열사 후보",
    "공동검토 계열사",
    "계열사별 검토 포인트",
    "후속 액션 seed",
    "사후관리 seed"
  ],
  "allowed_phrases": [
    "1차 검토 후보",
    "공동검토 가능",
    "그룹 관제 필요",
    "후속 검토 대상"
  ],
  "forbidden_phrases": [
    "대출 승인",
    "투자 확정",
    "편입 확정",
    "최종 승인"
  ]
}
```

## Role Inputs
```json
{
  "primary_role": "R1_BANK_CREDIT_SCREENING",
  "secondary_roles": [
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE",
    "R6_GROUP_STRATEGIC_ALLOCATION"
  ],
  "business_opportunity_tags": [
    "bank_credit_opportunity",
    "working_capital_opportunity",
    "facility_loan_opportunity",
    "customer_contract_finance_opportunity",
    "supply_chain_finance_opportunity",
    "group_allocation_required",
    "joint_affiliate_review_required"
  ],
  "role_confidence": 0.81,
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
  "next_router_instruction": "JB Affiliate Router는 전북은행, 광주은행을 1차 후보로 두고, JB금융지주, JB우리캐피탈, JB인베스트먼트, JB자산운용을 2차/공동검토 후보로 검토한다. 계열사 최종 배정, 조건부 승인, 유보, 부결은 Auditor와 Chair 단계에서만 정리한다.",
  "upstream_decision_label_scope": "role_routing_only__approval_labels_reserved_for_auditor_and_chair"
}
```

## Upstream Deal Role DMA
```json
{
  "deal_role_policy_version": "deal_role_v2.0_dma_role_lens",
  "decision_label_scope": "role_routing_only__approval_labels_reserved_for_auditor_and_chair",
  "dma_role_priors": {
    "R1_BANK_CREDIT_SCREENING": 0.6522,
    "R2_FACILITY_LEASING_FINANCE": 0.0,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.0,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 0.0,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.2609,
    "R6_GROUP_STRATEGIC_ALLOCATION": 0.087
  },
  "dma_inputs": {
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
  },
  "dma_handoff": {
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
}
```

## Router DMA Inputs
```json
{
  "upstream_data_coverage": 0.869,
  "upstream_source_authority_score": 0.55,
  "upstream_recency_score": 0.5,
  "router_route_coverage": 1.0,
  "router_primary_strength": 1.0,
  "router_score_total": 397,
  "primary_affiliate_count": 2,
  "group_coordinator_count": 1,
  "joint_review_required": true,
  "missing_critical_count": 0,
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

## Router DMA Handoff
```json
{
  "target_stage": "Auditor Step 3 Policy/Affiliate Fit + Step 4 DMA Reconciliation",
  "purpose": "0단계 Role prior를 1단계 계열사 routing prior로 연결하여 후속 11개 Intake/Agent 실행 우선순위와 Auditor DMA 조정에 전달",
  "not_decision_label": true,
  "upstream_role_priors": {
    "R1_BANK_CREDIT_SCREENING": 0.6522,
    "R2_FACILITY_LEASING_FINANCE": 0.0,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.0,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 0.0,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.2609,
    "R6_GROUP_STRATEGIC_ALLOCATION": 0.087
  },
  "affiliate_priors": {
    "전북은행": 0.2519,
    "광주은행": 0.2519,
    "JB우리캐피탈": 0.204,
    "JB자산운용": 0.0202,
    "JB인베스트먼트": 0.0202,
    "JB금융지주": 0.2519
  },
  "active_affiliates": [
    "전북은행",
    "광주은행",
    "JB우리캐피탈",
    "JB자산운용",
    "JB인베스트먼트",
    "JB금융지주"
  ],
  "primary_affiliates": [
    "전북은행",
    "광주은행"
  ],
  "secondary_affiliates": [
    "JB우리캐피탈",
    "JB자산운용",
    "JB인베스트먼트"
  ],
  "group_coordinators": [
    "JB금융지주"
  ],
  "quality_inputs": {
    "upstream_data_coverage": 0.869,
    "upstream_source_authority_score": 0.55,
    "router_route_coverage": 1.0,
    "router_primary_strength": 1.0,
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
