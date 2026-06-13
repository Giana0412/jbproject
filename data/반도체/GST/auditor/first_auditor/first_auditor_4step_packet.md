# LLM-driven First Auditor 4-Step Packet - GST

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
- GST의 재무 및 기술 지표는 양호하나, Risk 에이전트에서 감사의견 및 계속기업 관련 이벤트 등 critical 신호(-0.65)가 식별되었습니다. 또한 담보·보증, 고객계약, 거시 환경 등에서 유보·보완요청 신호가 다수 존재하여, 계열사 실행 전 리스크 검증 및 보완 자료 확보가 선행되어야 합니다.

## Conditions
- 감사의견 및 계속기업 주석 최신 원문 확인 및 리스크 해소 여부 검증
- 담보제공자산의 순위 및 설정 가능 여부 확인
- 주요 고객사 매출 집중도 및 수주잔고의 실질적 납기·해지조건 확인
- 금리·환율 변동에 따른 스트레스 테스트 결과 반영

## Requested supplementary documents
- 최신 감사보고서 및 계속기업 관련 주석
- 담보물 목록 및 감정평가서
- 주요 고객사와의 공급계약서 및 수주잔고 증빙
- 차입금 만기구조 및 상환계획서

## Boundary
Auditor LLM judgment is evidence-bound and is a Chair handoff candidate, not operational execution approval.
