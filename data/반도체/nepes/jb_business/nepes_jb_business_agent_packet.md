# JB Business Agent Packet

- agent: jb_business
- agent_display_name: JB Business Agent
- status: PRELIMINARY_POLICY_PRECHECK_READY
- company_dir: nepes
- company: 네패스
- field: 반도체
- domain_label: caution
- domain_signal: -0.35

## Summary
JB Business Agent는 계열사별 preliminary candidate opinion을 생성했습니다. 전북은행: 유보·보완요청 후보(secondary); 광주은행: 유보·보완요청 후보(secondary); JB우리캐피탈: 유보·보완요청 후보(primary); JB자산운용: 유보·보완요청 후보(deferred); JB인베스트먼트: 유보·보완요청 후보(deferred); JB금융지주: 조건부 승인 후보(group_coordinator). Router 기준 공동검토 필요.

## Routing Alignment
- primary_affiliate_candidates: JB우리캐피탈
- secondary_affiliate_candidates: 전북은행, 광주은행
- group_coordinator_candidates: JB금융지주
- joint_review_required: True

## Affiliate Policy Precheck
### 전북은행
- candidate_label: supplement_request_candidate
- korean_label: 유보·보완요청 후보
- route_type: secondary
- matched_roles: R2_FACILITY_LEASING_FINANCE
- is_final_decision: False

#### Basis
- 최근 재무제표, 현금흐름, 차입금 만기구조, 매출채권 회수 가능성, 주요 고객사 계약, 담보자료가 부족하여 판단 보류

#### Followups
- 최근 재무제표
- 현금흐름
- 차입금 만기구조
- 매출채권 회수 가능성
- 주요 고객사 계약
- 담보자료

#### Data Gaps
- 전북은행: required agent 'credit_collateral' summary 없음
- 전북은행: required agent 'customer_contract' summary 없음
- 전북은행: required agent 'risk' summary 없음

### 광주은행
- candidate_label: supplement_request_candidate
- korean_label: 유보·보완요청 후보
- route_type: secondary
- matched_roles: R2_FACILITY_LEASING_FINANCE
- is_final_decision: False

#### Basis
- 최근 재무제표, 현금흐름, 차입금 만기구조, 매출채권 회수 가능성, 주요 고객사 계약, 담보자료가 부족하여 판단 보류

#### Followups
- 최근 재무제표
- 현금흐름
- 차입금 만기구조
- 매출채권 회수 가능성
- 주요 고객사 계약
- 담보자료

#### Data Gaps
- 광주은행: required agent 'credit_collateral' summary 없음
- 광주은행: required agent 'customer_contract' summary 없음
- 광주은행: required agent 'risk' summary 없음

### JB우리캐피탈
- candidate_label: supplement_request_candidate
- korean_label: 유보·보완요청 후보
- route_type: primary
- matched_roles: R2_FACILITY_LEASING_FINANCE
- is_final_decision: False

#### Basis
- CAPEX 계획, 장비 견적서, 설비 도입 일정, 담보 가능성, 보험 및 소유권 자료, 상환재원 자료가 부족

#### Followups
- CAPEX 계획
- 장비 견적서
- 설비 도입 일정
- 담보 가능성
- 보험 및 소유권 자료
- 상환재원 자료

#### Data Gaps
- JB우리캐피탈: required agent 'facility_leasing' summary 없음
- JB우리캐피탈: required agent 'credit_collateral' summary 없음
- JB우리캐피탈: required agent 'risk' summary 없음
- JB우리캐피탈: supporting agent 'customer_contract' summary 없음

### JB자산운용
- candidate_label: supplement_request_candidate
- korean_label: 유보·보완요청 후보
- route_type: deferred
- matched_roles: R2_FACILITY_LEASING_FINANCE
- is_final_decision: False

#### Basis
- 밸류에이션 근거, 유동성 검증, 최근 주가 급등락 사유, 공시 및 이슈 확인, 리스크 한도 자료가 부족

#### Followups
- 밸류에이션 근거
- 유동성 검증
- 최근 주가 급등락 사유
- 공시 및 이슈 확인
- 리스크 한도 자료

#### Data Gaps
- JB자산운용: JB Affiliate Router에서 active route로 지정되지 않음
- JB자산운용: required agent 'liquidity' summary 없음
- JB자산운용: required agent 'risk' summary 없음

### JB인베스트먼트
- candidate_label: supplement_request_candidate
- korean_label: 유보·보완요청 후보
- route_type: deferred
- matched_roles: R2_FACILITY_LEASING_FINANCE
- is_final_decision: False

#### Basis
- 특허/IP 근거, PoC/양산 자료, 고객사 검증, 매출 파이프라인, 투자조건, 회수전략 자료 부족

#### Followups
- 특허/IP 근거
- PoC/양산 자료
- 고객사 검증
- 매출 파이프라인
- 투자조건
- 회수전략 자료

#### Data Gaps
- JB인베스트먼트: JB Affiliate Router에서 active route로 지정되지 않음
- JB인베스트먼트: required agent 'customer_contract' summary 없음
- JB인베스트먼트: required agent 'risk' summary 없음
- JB인베스트먼트: supporting agent 'liquidity' summary 없음

### JB금융지주
- candidate_label: conditional_candidate
- korean_label: 조건부 승인 후보
- route_type: group_coordinator
- matched_roles: R2_FACILITY_LEASING_FINANCE
- is_final_decision: False

#### Basis
- 전략성은 존재하나 계열사 배분, 리스크 한도, 공동검토 구조, 추가 실사 조건을 정해야 함

#### Conditions
- 계열사 배분
- 리스크 한도
- 공동검토 구조
- 추가 실사 조건

#### Data Gaps
- JB금융지주: required agent 'risk' summary 없음
- JB금융지주: supporting agent 'credit_collateral' summary 없음
- JB금융지주: supporting agent 'facility_leasing' summary 없음
- JB금융지주: supporting agent 'liquidity' summary 없음

## Key Findings
- 전체 계열사 후보 6개에 대해 preliminary candidate opinion을 생성했다.
- active 라우팅 계열사 4개: JB우리캐피탈, 전북은행, 광주은행, JB금융지주
- 법령/API source_ref 4건을 계열사 정책 정합성 후보 근거로 연결했다.
- 금융통계정보시스템/FISIS source_ref 213건을 업권 여력 후보 근거로 연결했다.
- Specialist Agent summary coverage는 5/10이다.
- deferred/unrouted 계열사 후보: JB자산운용, JB인베스트먼트
- 1차 라우팅 후보: JB우리캐피탈
- 그룹 관제 후보: JB금융지주

## Key Risks

## Required Followups
- 최근 재무제표
- 현금흐름
- 차입금 만기구조
- 매출채권 회수 가능성
- 주요 고객사 계약
- 담보자료
- CAPEX 계획
- 장비 견적서
- 설비 도입 일정
- 담보 가능성
- 보험 및 소유권 자료
- 상환재원 자료
- 밸류에이션 근거
- 유동성 검증
- 최근 주가 급등락 사유
- 공시 및 이슈 확인
- 리스크 한도 자료
- 특허/IP 근거
- PoC/양산 자료
- 고객사 검증
- 매출 파이프라인
- 투자조건
- 회수전략 자료
- 전북은행: required agent 'credit_collateral' summary 없음
- 전북은행: required agent 'customer_contract' summary 없음
- 전북은행: required agent 'risk' summary 없음
- 광주은행: required agent 'credit_collateral' summary 없음
- 광주은행: required agent 'customer_contract' summary 없음
- 광주은행: required agent 'risk' summary 없음
- JB우리캐피탈: required agent 'facility_leasing' summary 없음
- JB우리캐피탈: required agent 'credit_collateral' summary 없음
- JB우리캐피탈: required agent 'risk' summary 없음
- JB우리캐피탈: supporting agent 'customer_contract' summary 없음
- JB자산운용: JB Affiliate Router에서 active route로 지정되지 않음
- JB자산운용: required agent 'liquidity' summary 없음
- JB자산운용: required agent 'risk' summary 없음
- JB인베스트먼트: JB Affiliate Router에서 active route로 지정되지 않음
- JB인베스트먼트: required agent 'customer_contract' summary 없음
- JB인베스트먼트: required agent 'risk' summary 없음
- JB인베스트먼트: supporting agent 'liquidity' summary 없음
- JB금융지주: required agent 'risk' summary 없음
- JB금융지주: supporting agent 'credit_collateral' summary 없음
- JB금융지주: supporting agent 'facility_leasing' summary 없음
- JB금융지주: supporting agent 'liquidity' summary 없음
- 전북은행: FISIS matched statistics list 없음 - 유형별 대출채권
- 광주은행: FISIS matched statistics list 없음 - 유형별 대출채권
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK003
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK004
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SC003
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SC004
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK117
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=ST117
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK021
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=ST021
- JB자산운용: statisticsInfoSearch sample no rows for financeCd=0020349, listNo=SG002
- JB자산운용: statisticsInfoSearch sample no rows for financeCd=0020349, listNo=SG004
- JB금융지주: FISIS statisticsListSearch no rows for partDiv=L, smlDiv=D
- JB금융지주: FISIS statisticsListSearch no rows for partDiv=G, smlDiv=P
- JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL003
- JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL004
- JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL008
- JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL026

## Data Gaps
- 전북은행: required agent 'credit_collateral' summary 없음
- 전북은행: required agent 'customer_contract' summary 없음
- 전북은행: required agent 'risk' summary 없음
- 광주은행: required agent 'credit_collateral' summary 없음
- 광주은행: required agent 'customer_contract' summary 없음
- 광주은행: required agent 'risk' summary 없음
- JB우리캐피탈: required agent 'facility_leasing' summary 없음
- JB우리캐피탈: required agent 'credit_collateral' summary 없음
- JB우리캐피탈: required agent 'risk' summary 없음
- JB우리캐피탈: supporting agent 'customer_contract' summary 없음
- JB자산운용: JB Affiliate Router에서 active route로 지정되지 않음
- JB자산운용: required agent 'liquidity' summary 없음
- JB자산운용: required agent 'risk' summary 없음
- JB인베스트먼트: JB Affiliate Router에서 active route로 지정되지 않음
- JB인베스트먼트: required agent 'customer_contract' summary 없음
- JB인베스트먼트: required agent 'risk' summary 없음
- JB인베스트먼트: supporting agent 'liquidity' summary 없음
- JB금융지주: required agent 'risk' summary 없음
- JB금융지주: supporting agent 'credit_collateral' summary 없음
- JB금융지주: supporting agent 'facility_leasing' summary 없음
- JB금융지주: supporting agent 'liquidity' summary 없음
- 전북은행: FISIS matched statistics list 없음 - 유형별 대출채권
- 광주은행: FISIS matched statistics list 없음 - 유형별 대출채권
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK003
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK004
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SC003
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SC004
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK117
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=ST117
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK021
- JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=ST021
- JB자산운용: statisticsInfoSearch sample no rows for financeCd=0020349, listNo=SG002
- JB자산운용: statisticsInfoSearch sample no rows for financeCd=0020349, listNo=SG004
- JB금융지주: FISIS statisticsListSearch no rows for partDiv=L, smlDiv=D
- JB금융지주: FISIS statisticsListSearch no rows for partDiv=G, smlDiv=P
- JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL003
- JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL004
- JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL008
- JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL026

## DMA Inputs
```json
{
  "data_coverage": 0.5,
  "source_authority_score": 1.0,
  "recency_score": 1.0,
  "conflict_count": 0,
  "missing_critical_count": 14,
  "notes": [
    "JB Business Agent는 최종 판단을 하지 않는다.",
    "missing_critical_count는 법령/FISIS source_ref 및 required agent summary 부족 기준으로 산정했다. JB Business Agent 자기 자신은 coverage/missing check에서 제외했다."
  ]
}
```

## Auditor Step 3 Handoff
```json
{
  "auditor_stage": "Step 3. Policy/Affiliate Fit",
  "final_decision_allowed": false,
  "use_for": [
    "deal_role과 계열사 라우팅 정합성 확인",
    "법령/API source_refs 존재 여부 확인",
    "금융통계정보시스템/FISIS 업권 여력 source_refs 존재 여부 확인",
    "계열사별 preliminary candidate opinion 검증",
    "다른 Specialist Agent summary와 충돌 여부 확인",
    "DMA Reconciliation으로 넘길 data_gaps와 missing_critical_count 확인"
  ],
  "required_inputs": [
    "jb_business_intake_bundle",
    "affiliate_policy_precheck",
    "law_policy_alignment",
    "financial_statistics_alignment",
    "agent_summary_file_hints"
  ],
  "notes": "JB Business Agent output은 Auditor Step 3의 정책·계열사 정합성 검증 재료이며 최종 승인/조건부 승인/유보·보완요청/부결 판단 그 자체가 아니다."
}
```

## Decision Boundary
```json
{
  "agent_makes_final_decision": false,
  "preliminary_candidate_opinion_only": true,
  "auditor_final_decision_owner": true,
  "chair_final_report_owner": true,
  "forbidden_phrases": [
    "대출 승인 확정",
    "여신 승인 확정",
    "투자 확정",
    "편입 확정",
    "리스 승인 확정",
    "최종 승인",
    "최종 부결"
  ],
  "allowed_candidate_labels": {
    "approve_candidate": "승인 후보",
    "conditional_candidate": "조건부 승인 후보",
    "supplement_request_candidate": "유보·보완요청 후보",
    "reject_candidate": "부결 후보"
  }
}
```
