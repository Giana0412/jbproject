# Deal Role & Business Opportunity Lens

- generated_at: 2026-06-03T20:24:19
- primary_role: R2_FACILITY_LEASING_FINANCE
- secondary_roles: R4_VENTURE_STRATEGIC_INVESTMENT, R1_BANK_CREDIT_SCREENING, R6_GROUP_STRATEGIC_ALLOCATION
- role_confidence: 0.611

## Role Reason
입력 trigger 기준으로 R2_FACILITY_LEASING_FINANCE hits=['설비', '장비', '리스', '설비금융', 'CAPEX', 'capex', '설비투자', '도입', '장비 도입', '견적', '잔존가치']가 가장 강하게 확인되어 primary_role을 R2_FACILITY_LEASING_FINANCE로 분류했다. secondary_roles=['R4_VENTURE_STRATEGIC_INVESTMENT', 'R1_BANK_CREDIT_SCREENING', 'R6_GROUP_STRATEGIC_ALLOCATION']는 보조 trigger가 확인된 역할이다.

## Core Question
금융 가능한 설비자산이 있고, 리스료·자산가치·잔존가치로 회수 가능한가?

## business_opportunity_tags
- equipment_leasing_opportunity
- facility_loan_opportunity
- joint_affiliate_review_required
- post_monitoring_required
- strategic_investment_opportunity
- technology_partnership_opportunity
- working_capital_opportunity

## primary_agents
- Facility & Leasing

## supporting_agents
- Finance
- Credit & Collateral
- Risk
- Customer Contract
- Macro
- Market
- Valuation
- Liquidity
- All Specialist Agents

## required_evidence
- 장비 목록
- 장비 견적서
- 공급사 자료
- 설비 도입 일정
- 장비 내용연수
- 중고시장 또는 가격 reference
- 보험 자료
- 소유권 또는 담보권 설정 자료
- 리스료 상환재원
- 특허 출원·등록 목록
- 특허 권리상태
- 특허 인용 또는 패밀리
- R&D 지출
- 고객사 채택 자료
- PoC 또는 양산 자료
- 시장 규모 자료
- 경쟁사 자료
- 투자조건
- CB/BW/유상증자 내역
- exit 가능성 자료
- 최근 재무제표
- 현금흐름표
- 차입금 만기구조
- 이자비용
- 담보 가능 자산
- 보증 또는 신용보강 자료
- 매출채권 및 주요 고객사 자료
- 감사의견
- 계열사별 역할 후보
- 계열사별 리스크
- 공동검토 필요 사유
- 정보공유 필요 자료
- 내부통제 필요 사항
- 그룹 차원의 익스포저 집중 여부
- 사후관리 필요 신호

## missing_evidence
- 장비 목록
- 공급사 자료
- 설비 도입 일정
- 장비 내용연수
- 중고시장 또는 가격 reference
- 보험 자료
- 소유권 또는 담보권 설정 자료
- 특허 출원·등록 목록
- 특허 권리상태
- 특허 인용 또는 패밀리
- R&D 지출
- 고객사 채택 자료
- PoC 또는 양산 자료
- 시장 규모 자료
- 경쟁사 자료
- 투자조건
- CB/BW/유상증자 내역
- exit 가능성 자료
- 현금흐름표
- 차입금 만기구조
- 이자비용
- 담보 가능 자산
- 보증 또는 신용보강 자료
- 매출채권 및 주요 고객사 자료
- 감사의견
- 계열사별 역할 후보
- 계열사별 리스크
- 공동검토 필요 사유
- 정보공유 필요 자료
- 내부통제 필요 사항
- 그룹 차원의 익스포저 집중 여부
- 사후관리 필요 신호

## hard_gate_risks
- 장비 견적서 미확인
- 잔존가치 reference 미확인
- 확인필요: 잔존가치 과대 추정
- 확인필요: 장비 담보권 설정 불명확
- 확인필요: 장비 소유권 불명확
- 확인필요: 리스료 상환재원 불명확
- 확인필요: 장비 특수성으로 인한 처분 곤란
- 확인필요: 특허 권리상태 불명확
- 확인필요: 고객사 계약 증빙 부재
- 확인필요: 밸류에이션 과대
- 확인필요: 희석 또는 오버행 위험
- 확인필요: 투자 후 모니터링 필요성 과대
- 확인필요: 감사의견 비적정 또는 계속기업 불확실성
- 확인필요: 현금흐름 악화와 차입금 급증
- 확인필요: 단기차입 집중
- 확인필요: 담보 또는 보증 자료 부재
- 확인필요: 상환재원 불명확
- 확인필요: 계열사 간 이해상충 가능성
- 확인필요: 고객정보 공유 또는 내부통제 미비
- 확인필요: 그룹 차원의 익스포저 집중 가능성
- 확인필요: 위험전이 가능성
- 확인필요: 계열사 간 거래 리스크

## commercial_evidence
- 고객사
- 양산
- 주요 고객사

## post_monitoring_flags
- post_monitoring_required

## affiliate_mapping_hint
```json
{
  "primary": [
    "JB우리캐피탈"
  ],
  "secondary": [
    "전북은행",
    "광주은행",
    "JB금융지주",
    "JB인베스트먼트",
    "JB자산운용"
  ]
}
```

## next_router_instruction
JB Affiliate Router는 JB우리캐피탈을 1차 후보로 두고, 전북은행, 광주은행, JB금융지주, JB인베스트먼트, JB자산운용을 2차/공동검토 후보로 검토한다. 단, 계열사 최종 배정과 승인 판단은 확정하지 않는다.
