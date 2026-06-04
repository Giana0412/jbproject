# JB Business Intake Bundle

- intake_version: jb_business_intake_bundle_v1.0
- created_at: 2026-06-04T21:53:02
- company_dir: nepes
- company: 네패스
- field: 반도체
- status: BUNDLE_READY

## Intake Readiness
- deal_role_found: True
- jb_affiliate_router_found: True
- law_api_results_found: True
- affiliate_policy_reference_ready: True
- law_target_reference_ready: True
- agent_summary_hints_ready: True
- law_api_success_count: 4
- law_api_no_hit_count: 0
- law_api_error_count: 0
- law_api_fetched_target_count: 4
- manual_reference_target_count: 3

## Source Paths
- deal_role_policy_context_json: C:\Agent_6.9\data\반도체\네패스\deal_role\deal_role_policy_context.json
- jb_affiliate_routing_context_json: C:\Agent_6.9\data\반도체\네패스\jb_affiliate_router\jb_affiliate_routing_context.json
- law_api_results_json: C:\Agent_6.9\data\반도체\nepes\jb_business\law_api_results.json

## Routing Affiliates
- JB우리캐피탈
- 전북은행
- 광주은행
- JB금융지주

## Agent Summary File Hints
- finance: found=True path=C:\Agent_6.9\data\반도체\네패스\finance\네패스_finance_agent_packet.json
- credit_collateral: found=False path=NOT_FOUND
- facility_leasing: found=False path=NOT_FOUND
- customer_contract: found=False path=NOT_FOUND
- tech: found=True path=C:\Agent_6.9\data\반도체\네패스\tech\nepes_tech_agent_packet.json
- valuation: found=True path=C:\Agent_6.9\data\반도체\네패스\valuation\nepes_dashboard_payload.json
- market: found=True path=C:\Agent_6.9\data\반도체\네패스\market\nepes_market_agent_packet.json
- liquidity: found=False path=NOT_FOUND
- risk: found=False path=NOT_FOUND
- macro: found=True path=C:\Agent_6.9\data\반도체\네패스\macro\nepes_macro_agent_packet.json
- jb_business: found=True path=C:\Agent_6.9\data\반도체\네패스\jb_business\jb_affiliate_routing_context.json

## Responsibility Boundary
- 이 intake는 판단하지 않는다.
- 계열사별 후보 의견은 jb_business_agent에서 생성한다.
- 최종 승인/조건부 승인/유보·보완요청/부결은 Auditor와 Chair가 수행한다.
