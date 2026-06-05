# JB Business Recollection Plan

- audit_version: jb_business_recollection_audit_v1.1.1_precise_specialist_first_actions
- generated_at: 2026-06-05T19:48:23
- company_dir: nepes
- company: 네패스
- field: 반도체

## Source artifact status
- agent_packet_status: PRELIMINARY_POLICY_PRECHECK_READY
- agent_packet_generated_at: 2026-06-05T19:47:33
- financial_statistics_client_version: jb_business_financial_statistics_api_client_v1.4.4_targeted_truncation_retry
- financial_statistics_network_mode: live_discovery_and_sample_fetch
- specialist_coverage: 0.5
- missing_critical_count: 14

## Summary
- total_items: 27
- recollection_needed_count: 20
- by_priority: `{"P1": 14, "P2": 6, "P3": 1, "INFO": 6}`
- by_status: `{"missing_specialist_summary": 19, "official_fallback_required": 1, "unsupported_fisis_category": 1, "collected_usable": 5, "manual_agent_output_linkage": 1}`

## First actions
1. P0 긴급 FISIS missing 항목은 현재 없다. 최신 v1.4.3 결과 기준 전북은행·광주은행·JB우리캐피탈·JB자산운용·JB금융지주의 핵심 FISIS compact sample은 수집 완료로 보고, P1 Specialist summary 보강부터 진행한다.
2. P1 required missing_specialist_summary 14건을 먼저 공식 출처로 재수집한다. 우선순위는 Risk → Credit & Collateral → Facility & Leasing → Customer Contract → Liquidity 순이며, 현재 P1 주요 누락은 Risk Agent 6건, Credit & Collateral Agent 3건, Customer Contract Agent 3건, Facility & Leasing Agent 1건, Liquidity Agent 1건이다. 이후 P2 supporting missing_specialist_summary 5건을 후속 보강한다. P2 세부 누락은 Liquidity Agent 2건, Credit & Collateral Agent 1건, Customer Contract Agent 1건, Facility & Leasing Agent 1건.
3. official_fallback_required 1건은 JB Business Agent가 직접 보강한다. 대상: JB금융지주: 내부통제·지배구조·금융소비자보호 보강 target. 국가법령정보센터, 금융위/금감원 규정, JB금융그룹 IR/지배구조/ESG 문서로 보완한 뒤 law_targets.py와 law_api_client 산출물을 갱신한다.
4. unsupported_fisis_category 1건은 반복 재호출하지 않는다. FISIS 공식 미지원 조합은 notes/INFO로 보존하고, 이미 수집된 지원 listNo와 DART/OpenDART·JB금융그룹 IR fallback으로만 보완한다.
5. INFO 항목은 재수집 대상이 아니다. collected_usable 5건과 manual_agent_output_linkage 1건은 현재 JB Business Intake 연결 상태를 유지하되, 다른 Specialist summary가 들어온 뒤 packet만 재생성한다.

## Recollection items
| 우선순위 | 계열사 | 구분 | 항목 | 상태 | 재수집 | 공식 방법 | 담당 |
|---|---|---|---|---|---|---|---|
| P1 | JB금융지주 | missing_specialist_summary | risk summary 없음 (required) | missing_specialist_summary | 예 | DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시에서 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시를 수... | risk |
| P1 | JB우리캐피탈 | missing_specialist_summary | credit_collateral summary 없음 (required) | missing_specialist_summary | 예 | DART 사업보고서·분기보고서 주석의 담보제공자산, 지급보증, 우발부채, 차입약정에서 담보제공자산, 지급보증, 우발부채, 차입약정, 담보권 설정 가능성을 수집해 Credit & Collater... | credit_collateral |
| P1 | JB우리캐피탈 | missing_specialist_summary | facility_leasing summary 없음 (required) | missing_specialist_summary | 예 | DART CAPEX·유형자산·주요사항보고서, 조달청 나라장터/G2B 가격정보·입찰공고, 회사 IR에서 CAPEX 계획, 장비 목록, 설비투자 목적, G2B 가격/입찰 참고자료, 잔존가치 pro... | facility_leasing |
| P1 | JB우리캐피탈 | missing_specialist_summary | risk summary 없음 (required) | missing_specialist_summary | 예 | DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시에서 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시를 수... | risk |
| P1 | JB인베스트먼트 | missing_specialist_summary | customer_contract summary 없음 (required) | missing_specialist_summary | 예 | DART 사업보고서 주요 고객/수주/매출채권 주석, 단일판매·공급계약 공시, 수주잔고 공시에서 주요 고객, 수주잔고, 단일판매·공급계약, 매출채권 회수위험을 수집해 Customer Contra... | customer_contract |
| P1 | JB인베스트먼트 | missing_specialist_summary | risk summary 없음 (required) | missing_specialist_summary | 예 | DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시에서 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시를 수... | risk |
| P1 | JB자산운용 | missing_specialist_summary | liquidity summary 없음 (required) | missing_specialist_summary | 예 | KRX 일별 시세·거래대금·거래량·상장주식수·시가총액, KRX 공식 데이터 기반 pykrx 수집에서 일평균 거래대금, 거래량, 회전율, 시가총액, 상장주식수, 변동성, 편입 가능 한도를 수집해... | liquidity |
| P1 | JB자산운용 | missing_specialist_summary | risk summary 없음 (required) | missing_specialist_summary | 예 | DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시에서 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시를 수... | risk |
| P1 | 광주은행 | missing_specialist_summary | credit_collateral summary 없음 (required) | missing_specialist_summary | 예 | DART 사업보고서·분기보고서 주석의 담보제공자산, 지급보증, 우발부채, 차입약정에서 담보제공자산, 지급보증, 우발부채, 차입약정, 담보권 설정 가능성을 수집해 Credit & Collater... | credit_collateral |
| P1 | 광주은행 | missing_specialist_summary | customer_contract summary 없음 (required) | missing_specialist_summary | 예 | DART 사업보고서 주요 고객/수주/매출채권 주석, 단일판매·공급계약 공시, 수주잔고 공시에서 주요 고객, 수주잔고, 단일판매·공급계약, 매출채권 회수위험을 수집해 Customer Contra... | customer_contract |
| P1 | 광주은행 | missing_specialist_summary | risk summary 없음 (required) | missing_specialist_summary | 예 | DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시에서 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시를 수... | risk |
| P1 | 전북은행 | missing_specialist_summary | credit_collateral summary 없음 (required) | missing_specialist_summary | 예 | DART 사업보고서·분기보고서 주석의 담보제공자산, 지급보증, 우발부채, 차입약정에서 담보제공자산, 지급보증, 우발부채, 차입약정, 담보권 설정 가능성을 수집해 Credit & Collater... | credit_collateral |
| P1 | 전북은행 | missing_specialist_summary | customer_contract summary 없음 (required) | missing_specialist_summary | 예 | DART 사업보고서 주요 고객/수주/매출채권 주석, 단일판매·공급계약 공시, 수주잔고 공시에서 주요 고객, 수주잔고, 단일판매·공급계약, 매출채권 회수위험을 수집해 Customer Contra... | customer_contract |
| P1 | 전북은행 | missing_specialist_summary | risk summary 없음 (required) | missing_specialist_summary | 예 | DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시에서 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시를 수... | risk |
| P2 | JB금융지주 | internal_control_policy_gap | 내부통제·지배구조·금융소비자보호 보강 target | official_fallback_required | 예 | law_targets.py에 금융지주회사감독규정, 금융회사의 지배구조에 관한 법률, 금융소비자보호 관련 내부통제 기준, JB금융그룹 ESG/환경·사회 리스크 관리 기준을 보강하고 law_api... | JB Business Agent |
| P2 | JB금융지주 | missing_specialist_summary | credit_collateral summary 없음 (supporting) | missing_specialist_summary | 예 | DART 사업보고서·분기보고서 주석의 담보제공자산, 지급보증, 우발부채, 차입약정에서 담보제공자산, 지급보증, 우발부채, 차입약정, 담보권 설정 가능성을 수집해 Credit & Collater... | credit_collateral |
| P2 | JB금융지주 | missing_specialist_summary | facility_leasing summary 없음 (supporting) | missing_specialist_summary | 예 | DART CAPEX·유형자산·주요사항보고서, 조달청 나라장터/G2B 가격정보·입찰공고, 회사 IR에서 CAPEX 계획, 장비 목록, 설비투자 목적, G2B 가격/입찰 참고자료, 잔존가치 pro... | facility_leasing |
| P2 | JB금융지주 | missing_specialist_summary | liquidity summary 없음 (supporting) | missing_specialist_summary | 예 | KRX 일별 시세·거래대금·거래량·상장주식수·시가총액, KRX 공식 데이터 기반 pykrx 수집에서 일평균 거래대금, 거래량, 회전율, 시가총액, 상장주식수, 변동성, 편입 가능 한도를 수집해... | liquidity |
| P2 | JB우리캐피탈 | missing_specialist_summary | customer_contract summary 없음 (supporting) | missing_specialist_summary | 예 | DART 사업보고서 주요 고객/수주/매출채권 주석, 단일판매·공급계약 공시, 수주잔고 공시에서 주요 고객, 수주잔고, 단일판매·공급계약, 매출채권 회수위험을 수집해 Customer Contra... | customer_contract |
| P2 | JB인베스트먼트 | missing_specialist_summary | liquidity summary 없음 (supporting) | missing_specialist_summary | 예 | KRX 일별 시세·거래대금·거래량·상장주식수·시가총액, KRX 공식 데이터 기반 pykrx 수집에서 일평균 거래대금, 거래량, 회전율, 시가총액, 상장주식수, 변동성, 편입 가능 한도를 수집해... | liquidity |
| P3 | JB금융지주 | unsupported_fisis_category | JB금융지주: FISIS statisticsListSearch no rows for partDiv=L, smlDiv=C | unsupported_fisis_category | 아니오 | 동일 조합을 반복 재호출하기보다 optional/warning으로 낮추고, 이미 수집된 지원 listNo 및 공식 공시 fallback으로 보완한다. | JB Business Agent |
| INFO | JB금융지주 | fisis_collected | FISIS usable compact sample 5건 | collected_usable | 아니오 | 재수집 우선순위는 낮다. 다만 sample_truncated=true인 표는 필요 시 --max-rows를 늘려 최신 확정 분기 전체 row를 다시 확인한다. | JB Business Agent |
| INFO | JB우리캐피탈 | fisis_collected | FISIS usable compact sample 1건 | collected_usable | 아니오 | 재수집 우선순위는 낮다. 다만 sample_truncated=true인 표는 필요 시 --max-rows를 늘려 최신 확정 분기 전체 row를 다시 확인한다. | JB Business Agent |
| INFO | JB인베스트먼트 | manual_agent_output_linkage | FISIS 직접 target 아님 | manual_agent_output_linkage | 아니오 | FISIS 직접 target이 아니다. Tech, Customer Contract, Valuation, Liquidity, Risk Agent 결과와 KIPRIS/DART/KRX 공식 출처를 ... | JB Business Agent |
| INFO | JB자산운용 | fisis_collected | FISIS usable compact sample 4건 | collected_usable | 아니오 | 재수집 우선순위는 낮다. 다만 sample_truncated=true인 표는 필요 시 --max-rows를 늘려 최신 확정 분기 전체 row를 다시 확인한다. | JB Business Agent |
| INFO | 광주은행 | fisis_collected | FISIS usable compact sample 10건 | collected_usable | 아니오 | 재수집 우선순위는 낮다. 다만 sample_truncated=true인 표는 필요 시 --max-rows를 늘려 최신 확정 분기 전체 row를 다시 확인한다. | JB Business Agent |
| INFO | 전북은행 | fisis_collected | FISIS usable compact sample 10건 | collected_usable | 아니오 | 재수집 우선순위는 낮다. 다만 sample_truncated=true인 표는 필요 시 --max-rows를 늘려 최신 확정 분기 전체 row를 다시 확인한다. | JB Business Agent |

## Notes
- JB Business Agent는 최종 판단을 확정하지 않는다.
- 공식 출처에서 비어 있는 값은 임의로 채우지 않고 unsupported/sample_empty/manual_linkage 상태로 넘긴다.
