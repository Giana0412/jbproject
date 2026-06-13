# JB Business Financial Statistics Reference

이 문서는 금융통계정보시스템/FISIS Open API 기반 업권 여력 target 요약이다.
최종 승인/조건부 승인/유보·보완요청/부결 판단을 수행하지 않는다.

## API Lookup Targets
- JB우리캐피탈: 설비금융·리스·기업금융 / specialized_credit_finance_statistics
  - metrics: 비카드여전사 재무상태표, 신용카드사 재무상태표 참고, 여전업권 자산건전성, 여전업권 대출·리스 운용 현황
- 전북은행: 은행 기업여신 / banking_sector_statistics
  - metrics: 은행권 재무상태표, 은행권 손익계산서·부문별 손익, 은행권 자본적정성, 은행권 유동성, 은행권 연체율, 고정이하여신 비율, 유형별 대출채권
- 광주은행: 은행 기업여신·지역/중소기업 금융지원 / banking_sector_statistics
  - metrics: 은행권 재무상태표, 은행권 손익계산서·부문별 손익, 은행권 자본적정성, 은행권 유동성, 은행권 연체율, 고정이하여신 비율, 유형별 대출채권
- JB금융지주: 그룹 전략·계열사 배분·공동검토 / financial_holding_group_statistics
  - metrics: 금융지주/그룹 자산 규모, 금융지주 자본 구조, 연결 재무 안정성, 계열사별 업권 취급 여력 map
- JB자산운용: 자산운용 포트폴리오 편입 / asset_management_sector_statistics
  - metrics: 자산운용사 재무상태, 자산운용업권 안정성

## Manual / Agent Output Linkage
- JB인베스트먼트: 전략투자 판단은 FISIS 직접 수치보다 KIPRIS/DART/Agent 결과가 중심이며, FISIS는 직접 target을 두지 않는다.
  - linked_agent_outputs: tech, customer_contract, valuation, liquidity, risk, market, macro
