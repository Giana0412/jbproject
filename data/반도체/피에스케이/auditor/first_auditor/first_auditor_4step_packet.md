# LLM-driven First Auditor 4-Step Packet - 피에스케이

- status: FIRST_AUDITOR_4STEP_READY
- field: 반도체
- packet_status: FIRST_AUDITOR_4STEP_READY
- auditor_llm_model: gemini-3.1-flash-lite
- best_affiliate_fit: JB우리캐피탈
- auditor_recommendation: 유보·보완요청

## Four-step LLM Auditor loop
### Step 1. format_scope_numeric_verification
- status: PASS
- llm_generated: True
- bidirectional_agent_count: 11
- all_11_agent_interactions_llm_reported: True

### Step 2. source_scope_official_reference_verification
- status: PASS
- llm_generated: True
- bidirectional_agent_count: 11
- all_11_agent_interactions_llm_reported: True

### Step 3. domain_logic_bidirectional_repair_loop
- status: PASS
- llm_generated: True
- bidirectional_agent_count: 11
- all_11_agent_interactions_llm_reported: True

### Step 4. llm_dma_evidence_weighted_recommendation
- status: PASS
- llm_generated: True
- bidirectional_agent_count: 
- all_11_agent_interactions_llm_reported: 

## Why
- 재무적 지표(finance, tech, market)는 양호하나, risk 에이전트에서 감사의견 관련 이벤트 및 계속기업 관련 표현 등 critical 신호(-0.65)가 식별되었습니다. 또한, credit_collateral 및 customer_contract 에이전트에서 담보/보증 및 수주잔고 관련 보완 필요성이 제기되어, 리스크 관리 차원에서 추가적인 실사 및 보완 자료 확인이 선행되어야 합니다.

## Conditions
- 감사의견 및 계속기업 주석 최신 원문 확인
- 거래정지·관리종목·불성실공시 지정 여부 및 소송·제재 이벤트 상세 소명
- 주요 고객별 매출 비중 및 수주잔고의 납기·해지조건 확인
- 담보 금액·순위·설정 가능 여부 및 우발채무 현실화 가능성 검토

## Requested supplementary documents
- 최신 감사보고서 및 주석 원문
- 주요 고객사 공급계약서 및 수주잔고 증빙
- 담보 설정 관련 등기부등본 및 보증 계약서
- 소송 및 제재 관련 법률 의견서

## Boundary
Auditor LLM judgment is evidence-bound and is a Chair handoff candidate, not operational execution approval.
