# LLM-driven First Auditor 4-Step Packet - 네패스

- status: FIRST_AUDITOR_4STEP_READY
- field: 반도체
- packet_status: FIRST_AUDITOR_4STEP_READY
- auditor_llm_model: gemini-3.1-flash-lite
- best_affiliate_fit: JB인베스트먼트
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
- 리스크 에이전트의 critical 신호(-0.65)와 재무/거시/계약 도메인의 유보 신호가 결합되어, 기술적 우위(tech 0.85)에도 불구하고 즉각적인 승인이 불가능합니다. 특히 공시·감사 관련 리스크 이벤트가 다수 확인되어, 계열사별 조건부 검토를 위한 추가 자료 확보가 선행되어야 합니다.

## Conditions
- 감사의견 및 계속기업 주석 최신 원문 확인
- 주요 고객사 매출 집중도 및 수주잔고의 납기·해지조건 검토
- 담보제공자산의 설정 순위 및 보증 상대방 만기 확인
- 공정가치 산정 로직(상·하단 역전 현상) 재검토

## Requested supplementary documents
- 최신 감사보고서 및 계속기업 관련 주석
- 주요 고객사와의 공급계약서 및 수주잔고 증빙
- 담보권 설정 계약서 및 보증 관련 약정서
- 특허 권리상태 확인서 및 사업화 연결 증빙 자료

## Boundary
Auditor LLM judgment is evidence-bound and is a Chair handoff candidate, not operational execution approval.
