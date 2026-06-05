# JB Business Recollection Plan

- audit_version: jb_business_recollection_audit_v1.0
- generated_at: 2026-06-05T01:21:59
- company_dir: nepes
- company: 네패스
- field: 반도체

## Source artifact status
- agent_packet_status: PRELIMINARY_POLICY_PRECHECK_READY
- agent_packet_generated_at: 2026-06-05T09:35:12
- financial_statistics_client_version: jb_business_financial_statistics_api_client_v1.4_official_fallback_and_current_listno_retry
- financial_statistics_network_mode: live_discovery_and_sample_fetch
- specialist_coverage: 0.5
- missing_critical_count: 17

## Summary
- total_items: 36
- recollection_needed_count: 31
- by_priority: `{"P0": 3, "P1": 14, "P2": 10, "P3": 6, "INFO": 3}`
- by_status: `{"planned_but_results_missing": 3, "missing_specialist_summary": 19, "official_fallback_required": 1, "official_source_ref_available_but_sample_empty": 3, "official_api_call_not_usable": 1, "collected_usable_but_truncated": 4, "unsupported_fisis_category": 2, "collected_usable": 2, "manual_agent_output_linkage": 1}`

## First actions
1. P0 항목부터 처리한다. 최신 packet 기준 전북은행·광주은행·JB우리캐피탈 FISIS financial_statistics_results가 missing이면 FISIS를 이 3개 계열사 포함 전체 계열사로 재호출한다.
2. 그다음 Risk, Credit & Collateral, Facility & Leasing, Customer Contract, Liquidity summary를 공식 출처에서 재수집한다.
3. JB자산운용 SG208/SG102/SG002/SG004 sample empty는 FISIS 최신 listNo 재시도 후 KOFIA/DART/JB금융그룹 IR fallback으로 처리한다.
4. JB금융지주 L-D/G-P no rows는 unsupported_fisis_category로 유지하고 SL003/SL004/SL008/SL026 및 DART/JB금융그룹 IR로 보완한다.

## Recollection items
| 우선순위 | 계열사 | 구분 | 항목 | 상태 | 재수집 | 공식 방법 | 담당 |
|---|---|---|---|---|---|---|---|
| P0 | JB우리캐피탈 | fisis_results_missing | 설비금융·리스·기업금융 FISIS result/source_ref 부족 | planned_but_results_missing | 예 | FISIS companySearch(partDiv=T)에서 financeCd=0010267/제이비우리캐피탈㈜를 직접 sample로 선택한다. K/N/C는 직접 sample이 아니라 리스·신기술... | JB Business Agent |
| P0 | 광주은행 | fisis_results_missing | 은행 기업여신·지역/중소기업 금융지원 FISIS result/source_ref 부족 | planned_but_results_missing | 예 | FISIS companySearch(partDiv=A)에서 financeCd=0010019/광주은행을 선택한 뒤 전북은행과 동일한 은행권 listNo 및 account_nm 키워드로 재호출한다. | JB Business Agent |
| P0 | 전북은행 | fisis_results_missing | 은행 기업여신 FISIS result/source_ref 부족 | planned_but_results_missing | 예 | FISIS companySearch(partDiv=A)에서 financeCd=0010022/전북은행을 선택한 뒤 SA003, SA004, SA021, SA022, SA023, SA024, SA... | JB Business Agent |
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
| P2 | JB자산운용 | fisis_sample_empty | SG002 자산운용사 재무상태 | official_source_ref_available_but_sample_empty | 예 | FISIS companySearch(partDiv=G)에서 financeCd=0011974/제이비자산운용을 유지한다. SG202, SG208, SG102, SG002 순으로 재무상태표를 재시도... | JB Business Agent |
| P2 | JB자산운용 | fisis_sample_empty | SG004 자산운용업권 안정성 | official_source_ref_available_but_sample_empty | 예 | FISIS companySearch(partDiv=G)에서 financeCd=0011974/제이비자산운용을 유지한다. SG202, SG208, SG102, SG002 순으로 재무상태표를 재시도... | JB Business Agent |
| P2 | JB자산운용 | fisis_sample_empty | SG102 자산운용사 재무상태 | official_source_ref_available_but_sample_empty | 예 | FISIS companySearch(partDiv=G)에서 financeCd=0011974/제이비자산운용을 유지한다. SG202, SG208, SG102, SG002 순으로 재무상태표를 재시도... | JB Business Agent |
| P2 | JB자산운용 | fisis_sample_empty | SG208 자산운용사 재무상태 | official_api_call_not_usable | 예 | FISIS companySearch(partDiv=G)에서 financeCd=0011974/제이비자산운용을 유지한다. SG202, SG208, SG102, SG002 순으로 재무상태표를 재시도... | JB Business Agent |
| P3 | JB금융지주 | fisis_sample_truncated | SL003 금융지주/그룹 자산 규모 | collected_usable_but_truncated | 예 | 동일 financeCd/listNo로 --max-rows 3000 이상 또는 기간 분할 재조회해 최신 확정 분기 row가 누락되지 않았는지 확인한다. | JB Business Agent |
| P3 | JB금융지주 | fisis_sample_truncated | SL004 금융지주/그룹 자산 규모 | collected_usable_but_truncated | 예 | 동일 financeCd/listNo로 --max-rows 3000 이상 또는 기간 분할 재조회해 최신 확정 분기 row가 누락되지 않았는지 확인한다. | JB Business Agent |
| P3 | JB금융지주 | fisis_sample_truncated | SL006 계열사별 업권 취급 여력 map | collected_usable_but_truncated | 예 | 동일 financeCd/listNo로 --max-rows 3000 이상 또는 기간 분할 재조회해 최신 확정 분기 row가 누락되지 않았는지 확인한다. | JB Business Agent |
| P3 | JB금융지주 | unsupported_fisis_category | JB금융지주: FISIS statisticsListSearch no rows for partDiv=G, smlDiv=P | unsupported_fisis_category | 아니오 | 동일 조합을 반복 재호출하기보다 optional/warning으로 낮추고, 이미 수집된 지원 listNo 및 공식 공시 fallback으로 보완한다. | JB Business Agent |
| P3 | JB금융지주 | unsupported_fisis_category | JB금융지주: FISIS statisticsListSearch no rows for partDiv=L, smlDiv=D | unsupported_fisis_category | 아니오 | 동일 조합을 반복 재호출하기보다 optional/warning으로 낮추고, 이미 수집된 지원 listNo 및 공식 공시 fallback으로 보완한다. | JB Business Agent |
| P3 | JB자산운용 | fisis_sample_truncated | SG202 자산운용사 재무상태 | collected_usable_but_truncated | 예 | 동일 financeCd/listNo로 --max-rows 3000 이상 또는 기간 분할 재조회해 최신 확정 분기 row가 누락되지 않았는지 확인한다. | JB Business Agent |
| INFO | JB금융지주 | fisis_collected | FISIS usable compact sample 7건 | collected_usable | 아니오 | 재수집 우선순위는 낮다. 다만 sample_truncated=true인 표는 필요 시 --max-rows를 늘려 최신 확정 분기 전체 row를 다시 확인한다. | JB Business Agent |
| INFO | JB인베스트먼트 | manual_agent_output_linkage | FISIS 직접 target 아님 | manual_agent_output_linkage | 아니오 | FISIS 직접 target이 아니다. Tech, Customer Contract, Valuation, Liquidity, Risk Agent 결과와 KIPRIS/DART/KRX 공식 출처를 ... | JB Business Agent |
| INFO | JB자산운용 | fisis_collected | FISIS usable compact sample 4건 | collected_usable | 아니오 | 재수집 우선순위는 낮다. 다만 sample_truncated=true인 표는 필요 시 --max-rows를 늘려 최신 확정 분기 전체 row를 다시 확인한다. | JB Business Agent |

## Notes
- JB Business Agent는 최종 판단을 확정하지 않는다.
- 공식 출처에서 비어 있는 값은 임의로 채우지 않고 unsupported/sample_empty/manual_linkage 상태로 넘긴다.
