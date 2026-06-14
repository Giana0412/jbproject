# Deal Role & Business Opportunity Lens

- generated_at: 2026-06-14T21:09:52
- primary_role: R2_FACILITY_LEASING_FINANCE
- secondary_roles: 
- role_confidence: 0.82
- source_policy_version: deal_role_v2.0_dma_role_lens

## Role Reason
입력 routing signal 기준으로 R2_FACILITY_LEASING_FINANCE trigger가 가장 강하게 확인되어 primary_role을 R2_FACILITY_LEASING_FINANCE(설비금융·리스)로 분류했다. secondary_roles=없음. 이 단계는 논문·법령에서 도출한 업무 라우팅 원칙을 코드화한 것이며, 최종 승인/조건부 승인/유보/부결 판단은 수행하지 않는다.

## Core Question
이 건은 기업 자체 신용보다 설비자산의 사용가치·회수가능성·잔존가치·리스구조가 핵심인가?

## Business Opportunity Tags
- facility_leasing_opportunity
- asset_repossession_based_finance

## Primary Agents
- Facility & Leasing

## Supporting Agents
- Finance
- Credit & Collateral
- Risk
- Valuation
- Customer Contract

## Decision Questions
- 금융대상이 기업 전체 신용인가, 특정 장비·설비자산인가?
- 리스제공자가 회수·재리스·매각할 수 있는 범용성과 법적 권리가 있는가?
- 차주는 신용제약 때문에 리스를 선택하는가, 경제적으로 리스가 더 효율적인가?
- 리스와 기존 부채가 대체인지 보완인지, 총 고정지급 부담은 얼마인가?

## Scoring Dimensions
- 자산 범용성
- 회수권 실행가능성
- 잔존가치 안정성
- 리스료 상환능력
- 부채/리스 보완위험

## Risk Flags
- 자산특수성 과다
- 잔존가치 불확실
- 유지보수 책임 불명확
- 리스부채 은폐
- 총고정비 부담 증가

## Exclusion Rules
- 단순 운전자금·신용공여가 핵심이고 특정 설비자산이 없으면 R1을 우선한다.
- 상장 포트폴리오 편입·거래비용 문제가 핵심이면 R3를 우선한다.
- 계약·매출채권이 핵심이고 설비가 부차적이면 R5를 우선한다.

## Next-Best-Action Focus
- 리스/설비금융 후보 등록
- 자산명세·잔존가치 검토
- 회수권·보험·정비 조건 검토
- 은행여신 병행 여부 확인

## Post-Monitoring Focus
- 설비 가동률
- 리스료 연체
- 자산 훼손
- 중고가 하락
- CAPEX 지연
- 차주 신용악화

## Affiliate Mapping Hint
```json
{
  "primary": [
    "JB우리캐피탈"
  ],
  "secondary": [
    "전북은행",
    "광주은행",
    "JB금융지주"
  ]
}
```

## JB Affiliate Alignment
```json
{
  "JB우리캐피탈": {
    "matched_roles": [
      "R2_FACILITY_LEASING_FINANCE"
    ],
    "business_scope": "설비금융, 리스, 장비금융, 캐피탈성 기업금융, 동산·매출채권 연계 구조화 가능성",
    "router_rule": "설비·장비·리스는 R2 1차 후보, 매출채권·구매확약·SCF와 장비금융이 결합되면 R5 공동 후보로 둔다."
  },
  "JB금융지주": {
    "matched_roles": [
      "R2_FACILITY_LEASING_FINANCE"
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
    "R2_FACILITY_LEASING_FINANCE"
  ],
  "role_scores": {
    "R1_BANK_CREDIT_SCREENING": 0,
    "R2_FACILITY_LEASING_FINANCE": 22,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 6,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 5,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0,
    "R6_GROUP_STRATEGIC_ALLOCATION": 0
  },
  "role_trigger_hits": {
    "R1_BANK_CREDIT_SCREENING": [],
    "R2_FACILITY_LEASING_FINANCE": [
      "capex",
      "리스",
      "장비",
      "설비",
      "잔존가치",
      "회수권",
      "설비금융",
      "시설투자",
      "유형자산",
      "반도체 장비"
    ],
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": [
      "포트폴리오",
      "편입"
    ],
    "R4_VENTURE_STRATEGIC_INVESTMENT": [
      "ip",
      "투자",
      "회수"
    ],
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": [],
    "R6_GROUP_STRATEGIC_ALLOCATION": []
  },
  "policy_fit_focus_by_role": {
    "R2_FACILITY_LEASING_FINANCE": {
      "scoring_dimensions": [
        "자산 범용성",
        "회수권 실행가능성",
        "잔존가치 안정성",
        "리스료 상환능력",
        "부채/리스 보완위험"
      ],
      "risk_flags": [
        "자산특수성 과다",
        "잔존가치 불확실",
        "유지보수 책임 불명확",
        "리스부채 은폐",
        "총고정비 부담 증가"
      ],
      "exclusion_rules": [
        "단순 운전자금·신용공여가 핵심이고 특정 설비자산이 없으면 R1을 우선한다.",
        "상장 포트폴리오 편입·거래비용 문제가 핵심이면 R3를 우선한다.",
        "계약·매출채권이 핵심이고 설비가 부차적이면 R5를 우선한다."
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
  "R2_FACILITY_LEASING_FINANCE": 22,
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 6,
  "R4_VENTURE_STRATEGIC_INVESTMENT": 5,
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0,
  "R6_GROUP_STRATEGIC_ALLOCATION": 0
}
```

## Role Trigger Hits
```json
{
  "R1_BANK_CREDIT_SCREENING": [],
  "R2_FACILITY_LEASING_FINANCE": [
    "capex",
    "리스",
    "장비",
    "설비",
    "잔존가치",
    "회수권",
    "설비금융",
    "시설투자",
    "유형자산",
    "반도체 장비"
  ],
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": [
    "포트폴리오",
    "편입"
  ],
  "R4_VENTURE_STRATEGIC_INVESTMENT": [
    "ip",
    "투자",
    "회수"
  ],
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": [],
  "R6_GROUP_STRATEGIC_ALLOCATION": []
}
```

## DMA Role Priors
```json
{
  "R1_BANK_CREDIT_SCREENING": 0.0,
  "R2_FACILITY_LEASING_FINANCE": 0.6667,
  "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.1818,
  "R4_VENTURE_STRATEGIC_INVESTMENT": 0.1515,
  "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.0,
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
    "forgetting_factor_hint": 0.9,
    "reset_cycle": "quarterly_or_major_capex_disclosure",
    "reason": "CAPEX·설비투자·장비 공시가 나오면 role prior를 재평가한다."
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
    "R2_FACILITY_LEASING_FINANCE"
  ],
  "role_priors": {
    "R1_BANK_CREDIT_SCREENING": 0.0,
    "R2_FACILITY_LEASING_FINANCE": 0.6667,
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.1818,
    "R4_VENTURE_STRATEGIC_INVESTMENT": 0.1515,
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": 0.0,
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
    "forgetting_factor_hint": 0.9,
    "reset_cycle": "quarterly_or_major_capex_disclosure",
    "reason": "CAPEX·설비투자·장비 공시가 나오면 role prior를 재평가한다."
  },
  "model_space_control": {
    "prune_if_prior_below": 0.1,
    "never_prune_if_hard_gate_or_group_risk_triggered": true,
    "note": "0단계는 role prior만 제공한다. downstream Auditor Step 4에서 agent 품질지표와 결합한다."
  }
}
```

## Next Router Instruction
JB Affiliate Router는 JB우리캐피탈을 1차 후보로 두고, 전북은행, 광주은행, JB금융지주을 2차/공동검토 후보로 검토한다. 계열사 최종 배정, 조건부 승인, 유보, 부결은 Auditor와 Chair 단계에서만 정리한다.
