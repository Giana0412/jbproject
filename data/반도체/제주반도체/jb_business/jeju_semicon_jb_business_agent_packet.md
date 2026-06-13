# JB Business Agent Packet

- agent: jb_business
- agent_display_name: JB Business Agent
- status: PRELIMINARY_POLICY_PRECHECK_READY
- company_dir: jeju_semicon
- company: 제주반도체
- field: 반도체
- domain_label: neutral
- domain_signal: 0.47
- post_bridge_domain_label: neutral
- post_bridge_domain_signal: 0.1203
- specialist_bridge_ready_count: 10 / 10

## Summary
JB Business Agent는 계열사별 preliminary candidate opinion을 생성했습니다. 전북은행: 승인 후보(monitor_only); 광주은행: 승인 후보(monitor_only); JB우리캐피탈: 승인 후보(secondary); JB자산운용: 승인 후보(monitor_only); JB인베스트먼트: 승인 후보(primary); JB금융지주: 승인 후보(group_coordinator). Router 기준 공동검토 필요.

## Routing Alignment
- primary_affiliate_candidates: JB인베스트먼트
- secondary_affiliate_candidates: JB우리캐피탈
- group_coordinator_candidates: JB금융지주
- joint_review_required: True

## Affiliate Policy Precheck
### 전북은행
- candidate_label: conditional_candidate
- korean_label: 조건부 승인 후보
- route_type: monitor_only
- matched_roles: R2_FACILITY_LEASING_FINANCE, R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE
- is_final_decision: False

#### Basis
- 신용기록, 재무제표, 상환재원, 자금목적, 여신조건, 신용보강, 법규 준수 여부가 대체로 충족되고 기업여신 취급 가능
- Finance Agent가 재무 안정성·상환능력·차입금 만기구조를 은행 기업여신 검토 신호로 제공했다.
- Customer Contract Agent가 주요고객·수주·매출채권 회수가능성·대손위험 신호를 제공했다.
- Credit & Collateral Agent가 담보·보증·질권·우발부채·특수관계자 신용보강 evidence를 제공했다.

#### Conditions
- 재무 리스크 수준에 따라 한도·만기·담보·보증 조건을 보수적으로 조정한다.
- 최신 사업보고서 기준 부채비율·유동비율·이자보상능력의 내부 기준 충족 여부 확인
- 차입금 만기구조와 1년 내 상환 부담에 대한 차환 가능성 점검
- FCF와 OCF Coverage를 기준으로 상환재원 지속성 확인
- 금액 후보의 통화·단위·상대방·만기·실행여부를 수동 검증
- 담보/약정/특수관계자 evidence의 최신 사업보고서 유지 여부 확인
- Macro: 다른 Specialist Agent 결과와 충돌 여부 확인

#### Followups
- 그룹 재무 리스크 반영: 은행 여신 검토 시 차입금 만기구조, 차환 가능성, OCF coverage, 담보/보증 보강 조건을 확인한다.
- 전북은행·광주은행/Finance: 이자비용, 차입금 만기별 잔액, 약정/담보 조건 확인
- 전북은행·광주은행/Finance: missing=true 지표의 원천 계정 또는 DART 주석 재확인
- 담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조
- amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인

#### Risk Notes
- 그룹 재무 리스크 watch: debt_due_within_1y_missing, finance_missing_critical_metric_exists
- 연간 MDD -31.04%로 주가 낙폭 리스크를 확인해야 합니다.
- 단기 차입금 및 만기 구조 데이터 부재로 인한 단기 유동성 위험 파악의 어려움이 있습니다.
- 2026년 1분기 기준 부채 비율 상승은 재무 레버리지 부담 증가를 시사합니다.
- 담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다.
- Market Agent 결과는 은행/캐피탈 판단에서 업황·시장 반응 보조 risk note로만 사용한다.
- Valuation Agent 결과는 은행/캐피탈 판단에서 가격부담·희석률 보조 risk note로만 사용한다.

### 광주은행
- candidate_label: conditional_candidate
- korean_label: 조건부 승인 후보
- route_type: monitor_only
- matched_roles: R2_FACILITY_LEASING_FINANCE, R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE
- is_final_decision: False

#### Basis
- 신용기록, 재무제표, 상환재원, 자금목적, 여신조건, 신용보강, 법규 준수 여부가 대체로 충족되고 기업여신 취급 가능
- Finance Agent가 재무 안정성·상환능력·차입금 만기구조를 은행 기업여신 검토 신호로 제공했다.
- Customer Contract Agent가 주요고객·수주·매출채권 회수가능성·대손위험 신호를 제공했다.
- Credit & Collateral Agent가 담보·보증·질권·우발부채·특수관계자 신용보강 evidence를 제공했다.

#### Conditions
- 재무 리스크 수준에 따라 한도·만기·담보·보증 조건을 보수적으로 조정한다.
- 최신 사업보고서 기준 부채비율·유동비율·이자보상능력의 내부 기준 충족 여부 확인
- 차입금 만기구조와 1년 내 상환 부담에 대한 차환 가능성 점검
- FCF와 OCF Coverage를 기준으로 상환재원 지속성 확인
- 금액 후보의 통화·단위·상대방·만기·실행여부를 수동 검증
- 담보/약정/특수관계자 evidence의 최신 사업보고서 유지 여부 확인
- Macro: 다른 Specialist Agent 결과와 충돌 여부 확인

#### Followups
- 그룹 재무 리스크 반영: 은행 여신 검토 시 차입금 만기구조, 차환 가능성, OCF coverage, 담보/보증 보강 조건을 확인한다.
- 전북은행·광주은행/Finance: 이자비용, 차입금 만기별 잔액, 약정/담보 조건 확인
- 전북은행·광주은행/Finance: missing=true 지표의 원천 계정 또는 DART 주석 재확인
- 담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조
- amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인

#### Risk Notes
- 그룹 재무 리스크 watch: debt_due_within_1y_missing, finance_missing_critical_metric_exists
- 연간 MDD -31.04%로 주가 낙폭 리스크를 확인해야 합니다.
- 단기 차입금 및 만기 구조 데이터 부재로 인한 단기 유동성 위험 파악의 어려움이 있습니다.
- 2026년 1분기 기준 부채 비율 상승은 재무 레버리지 부담 증가를 시사합니다.
- 담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다.
- Market Agent 결과는 은행/캐피탈 판단에서 업황·시장 반응 보조 risk note로만 사용한다.
- Valuation Agent 결과는 은행/캐피탈 판단에서 가격부담·희석률 보조 risk note로만 사용한다.

### JB우리캐피탈
- candidate_label: conditional_candidate
- korean_label: 조건부 승인 후보
- route_type: secondary
- matched_roles: R2_FACILITY_LEASING_FINANCE, R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE
- is_final_decision: False

#### Basis
- 설비 투자 목적이 명확하고 해당 설비의 사업 관련성 및 담보성, 리스 가능성, 현금흐름 상환능력이 확인됨
- Finance Agent가 CAPEX 회계금액·FCF·차입금 만기·상환능력을 JB우리캐피탈 설비금융/리스 보조 신호로 제공했다.
- Customer Contract Agent가 고객계약·수주·매출채권 회수가능성 신호를 캐피탈 상환재원 보조자료로 제공했다.
- Credit & Collateral Agent가 담보·보증·질권·우발부채·특수관계자 신용보강 evidence를 제공했다.
- Facility & Leasing Agent가 설비금융·리스 회수가능성·장비 범용성·CAPEX/리스 evidence를 제공했다.

#### Conditions
- 설비금융 조건에 담보권 설정, 보험, 소유권, 잔존가치, 선수금 또는 보증 조건을 반영한다.
- 최신 사업보고서 기준 부채비율·유동비율·이자보상능력의 내부 기준 충족 여부 확인
- 차입금 만기구조와 1년 내 상환 부담에 대한 차환 가능성 점검
- FCF와 OCF Coverage를 기준으로 상환재원 지속성 확인
- 금액 후보의 통화·단위·상대방·만기·실행여부를 수동 검증
- 담보/약정/특수관계자 evidence의 최신 사업보고서 유지 여부 확인
- Macro: 다른 Specialist Agent 결과와 충돌 여부 확인

#### Followups
- 그룹 재무 리스크 반영: 캐피탈 설비금융 검토 시 한도 축소, 담보권/보험/소유권, 장비 회수가능성 조건을 확인한다.
- JB우리캐피탈/Finance: 이자비용, 차입금 만기별 잔액, 약정/담보 조건 확인
- JB우리캐피탈/Finance: missing=true 지표의 원천 계정 또는 DART 주석 재확인
- 담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조
- amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인

#### Risk Notes
- 그룹 재무 리스크 watch: debt_due_within_1y_missing, finance_missing_critical_metric_exists
- 연간 MDD -31.04%로 주가 낙폭 리스크를 확인해야 합니다.
- 단기 차입금 및 만기 구조 데이터 부재로 인한 단기 유동성 위험 파악의 어려움이 있습니다.
- 2026년 1분기 기준 부채 비율 상승은 재무 레버리지 부담 증가를 시사합니다.
- 담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다.
- 외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다.
- Market Agent 결과는 은행/캐피탈 판단에서 업황·시장 반응 보조 risk note로만 사용한다.
- Valuation Agent 결과는 은행/캐피탈 판단에서 가격부담·희석률 보조 risk note로만 사용한다.

### JB자산운용
- candidate_label: reject_candidate
- korean_label: 부결 후보
- route_type: monitor_only
- matched_roles: R3_ASSET_MANAGEMENT_PORTFOLIO_FIT
- is_final_decision: False

#### Basis
- 시가총액 및 거래대금, 유동성, 변동성, 밸류에이션이 포트폴리오 편입 기준에 부합하고 중대 리스크가 낮음
- Liquidity Agent가 ADV, 편입한도, 스프레드 proxy, 비유동성 proxy, universe rank를 제공했다.
- Risk Agent가 관리종목/거래정지, 불성실공시, 감사의견, 계속기업, 소송·제재, 내부통제 리스크를 제공했다.
- Market Agent가 시장 반응·상대모멘텀·SOX 민감도·과열/소외 후보를 제공했다.
- Valuation Agent가 포트폴리오 편입 가격부담·fair value range·희석률 보조 신호를 제공했다.
- Liquidity Agent, Risk Agent, Market Agent 결합으로 포트폴리오 편입 가능성 2차 힌트를 생성했다.

#### Conditions
- 편입 비중 제한 또는 분할 편입 조건 검토
- elevated risk 사건별 원문 확인 후 편입 비중 제한, 관찰기간, 리밸런싱 조건 설정
- Market Agent 신호는 최종 의사결정이 아니라 시장 반응 보조 신호로만 사용한다.
- Macro: 다른 Specialist Agent 결과와 충돌 여부 확인
- Risk caution/elevated 신호 확인 필요(elevated_count=24)
- Liquidity caution 또는 유동성 소화 압력 확인 필요
- Market Agent가 최근 시장 반응과 상대모멘텀 보조 신호를 제공하므로 Liquidity/Risk와 함께 포트폴리오 검토에 반영한다.
- Valuation Agent가 fair value range 대비 가격부담 또는 희석 부담을 제시하여 편입 비중·진입 시점 조건을 보수적으로 조정한다.
- Risk caution과 유동성 제약이 동시에 있어 보완자료 및 편입한도 재검토 필요

#### Followups
- 거래대금은 close × volume proxy로 계산되었으므로 공식 KRX 거래대금 컬럼 확보 시 재검증 권장
- 직접 evidence가 없는 risk metric 확인 필요: unfaithful_disclosure
- KIND public page는 --fetch-kind-pages로 page snippet을 수집할 수 있습니다.
- KIND 동적 테이블은 --fetch-kind-dynamic 또는 --kind-dynamic-file로 행 단위 Excel/CSV 검증을 수행해야 합니다.

#### Risk Notes
- 유동성 소화 압력지수 52.47로 단기 편입 부담을 점검해야 합니다.
- Risk elevated: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)
- Risk elevated: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(전환사채 콜옵션행사자지정)
- Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 소송
- Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 분쟁
- Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 횡령
- [기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)
- [기재정정]주요사항보고서(전환사채 콜옵션행사자지정)
- 주요사항보고서(신주인수권부사채권발행결정)
- 주요사항보고서(전환사채권발행결정)
- elevated 확인: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)
- elevated 확인: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(전환사채 콜옵션행사자지정)
- elevated 확인: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 소송

### JB인베스트먼트
- candidate_label: reject_candidate
- korean_label: 부결 후보
- route_type: primary
- matched_roles: R4_VENTURE_STRATEGIC_INVESTMENT
- is_final_decision: False

#### Basis
- 기술/IP, 시장성, 사업화 근거, 고객사 채택, 성장 잠재력, 회수 가능성이 확인되어 전략투자 검토 가능
- Customer Contract Agent가 고객채택·공급계약·반복발주·매출전환 근거를 제공했다.
- Market Agent가 시장성·exit 환경·섹터 동조화 보조 신호를 제공했다.
- 특허/IP, KIPRIS Plus 인용 영향력, 기술 차별성, 사업화 후속확인 자료를 전략투자·벤처투자 검토의 specialist evidence로 제공한다.
- Valuation Agent가 전략투자 조건·희석률·exit multiple 보조 신호를 제공했다.

#### Conditions
- Market Agent 신호는 최종 의사결정이 아니라 시장 반응 보조 신호로만 사용한다.
- Macro: 다른 Specialist Agent 결과와 충돌 여부 확인

#### Followups
- Tech bridge cross-check: Customer Contract Agent: 고객사 채택, PoC, 수주, 매출 전환 근거
- Tech bridge cross-check: Valuation Agent: 투자조건, 희석, peer multiple, 회수 가능성
- Tech bridge cross-check: Risk Agent: 특허분쟁, 소송, 제재, 공시 hard-gate
- Tech: 핵심 특허의 권리상태, 등록 유지 여부, 청구항 범위, 소유권/전용실시권 변동을 확인한다.
- Tech: 고객사 채택, 양산 이력, PoC, 제품 적용처, 매출 전환 자료를 Customer Contract 및 Finance 산출물과 교차검증한다.
- Tech: Valuation Agent와 연계해 특허/IP 강도가 회수 가능성, peer multiple, exit scenario에 어떻게 반영되는지 확인한다.
- Tech: dict_keys(['customer_contract', 'finance', 'valuation', 'risk', 'facility_leasing'])

#### Risk Notes
- Tech bridge: 기술/IP 신호는 상환능력, 담보, 유동성, 밸류에이션, 공시 hard-gate 리스크를 대체하지 않는다.
- Tech bridge: 특허 인용 수는 기술가치 proxy일 뿐이며 권리범위, 청구항 품질, 권리상태, 사업화 단계와 함께 해석해야 한다.
- Tech bridge: Tech/IP specialist signal이 보수적이므로 특허 권리상태와 사업화 자료 보강 없이는 전략투자 fit을 높게 해석하면 안 된다.

### JB금융지주
- candidate_label: conditional_candidate
- korean_label: 조건부 승인 후보
- route_type: group_coordinator
- matched_roles: R4_VENTURE_STRATEGIC_INVESTMENT, R2_FACILITY_LEASING_FINANCE, R3_ASSET_MANAGEMENT_PORTFOLIO_FIT, R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE
- is_final_decision: False

#### Basis
- 그룹 미래사업 방향과 맞고, 1개 이상 실행 계열사와 명확히 연결되면, 그룹 차원의 전략 및 리스크 관점에서 검토 가치 높음
- JB금융지주 그룹 전략성은 JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG public disclosure source_ref와 deal_role·router·FISIS·law 결과를 1:1 매핑해 보강했다.
- Finance Agent가 그룹 차원의 재무 리스크와 계열사 배분 보조 신호를 제공했다.
- Customer Contract Agent 결과를 계열사 배분 및 그룹 리스크 보조 신호로 연결했다.
- Credit & Collateral Agent가 담보·보증·질권·우발부채·특수관계자 신용보강 evidence를 제공했다.
- Facility & Leasing Agent가 설비금융·리스 회수가능성·장비 범용성·CAPEX/리스 evidence를 제공했다.
- Market Agent 결과를 그룹 차원의 반도체 시장국면·업종 exposure 보조 신호로 연결했다.
- 그룹 미래사업 후보 발굴과 계열사 공동검토에서 기술/IP 축의 전략성 판단 자료로 활용 가능하다.
- Valuation Agent 결과를 그룹 계열사 배분과 공동검토 조건 보조 신호로 연결했다.

#### Conditions
- 기업금융 연결성은 전북은행·광주은행·JB우리캐피탈 active route와 연결하고, 투자사업 연결성은 JB자산운용·JB인베스트먼트 기준으로 보존하되 Liquidity/Risk/Customer Contract summary 확인 후 Auditor가 최종 검증한다.
- 그룹 평판·규제·재무 리스크를 함께 본 뒤 주관 계열사와 공동검토 구조를 확정한다.
- 최신 사업보고서 기준 부채비율·유동비율·이자보상능력의 내부 기준 충족 여부 확인
- 차입금 만기구조와 1년 내 상환 부담에 대한 차환 가능성 점검
- FCF와 OCF Coverage를 기준으로 상환재원 지속성 확인
- 금액 후보의 통화·단위·상대방·만기·실행여부를 수동 검증
- 담보/약정/특수관계자 evidence의 최신 사업보고서 유지 여부 확인
- Market Agent 신호는 최종 의사결정이 아니라 시장 반응 보조 신호로만 사용한다.
- Macro: 다른 Specialist Agent 결과와 충돌 여부 확인

#### Followups
- 그룹 재무 리스크 반영: JB금융지주 관점에서 공동검토·리스크위원회 review 필요 여부를 확인한다.
- JB금융지주/Finance: 이자비용, 차입금 만기별 잔액, 약정/담보 조건 확인
- JB금융지주/Finance: missing=true 지표의 원천 계정 또는 DART 주석 재확인
- 담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조
- amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인
- Tech bridge cross-check: JB Business Agent: 그룹 전략성, 계열사 배분, 내부통제·규제 정합성
- Tech bridge cross-check: Risk Agent: 평판·규제·공시 리스크
- Tech: 핵심 특허의 권리상태, 등록 유지 여부, 청구항 범위, 소유권/전용실시권 변동을 확인한다.
- Tech: 고객사 채택, 양산 이력, PoC, 제품 적용처, 매출 전환 자료를 Customer Contract 및 Finance 산출물과 교차검증한다.
- Tech: Valuation Agent와 연계해 특허/IP 강도가 회수 가능성, peer multiple, exit scenario에 어떻게 반영되는지 확인한다.
- Tech: dict_keys(['customer_contract', 'finance', 'valuation', 'risk', 'facility_leasing'])

#### Risk Notes
- 그룹 재무 리스크 watch: debt_due_within_1y_missing, finance_missing_critical_metric_exists
- 연간 MDD -31.04%로 주가 낙폭 리스크를 확인해야 합니다.
- 단기 차입금 및 만기 구조 데이터 부재로 인한 단기 유동성 위험 파악의 어려움이 있습니다.
- 2026년 1분기 기준 부채 비율 상승은 재무 레버리지 부담 증가를 시사합니다.
- 담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다.
- 외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다.
- Tech bridge: 기술/IP 신호는 상환능력, 담보, 유동성, 밸류에이션, 공시 hard-gate 리스크를 대체하지 않는다.
- Tech bridge: 특허 인용 수는 기술가치 proxy일 뿐이며 권리범위, 청구항 품질, 권리상태, 사업화 단계와 함께 해석해야 한다.
- Tech bridge: Tech/IP specialist signal이 보수적이므로 특허 권리상태와 사업화 자료 보강 없이는 전략투자 fit을 높게 해석하면 안 된다.

## Affiliate Category Fit
- recommended_primary_affiliate: JB인베스트먼트
- route_type: primary
- routing_score: 100

### 은행 적합도
- fit_key: bank_fit
- category_score: 91
- category_status: customer_contract_connected_credit_check_required
- best_affiliate: 전북은행
- strategy_linkage_status: mapped_active
- strategy_connection: 은행 기업여신, 지역·중소기업 금융지원, 설비금융·리스·기업금융을 반도체·딥테크 딜의 기업금융 실행 축으로 연결

#### 참고논문 기반 Literature Bridge
- reference_group: bank_fit_reference_papers_credit_scoring_and_bank_risk
- score_adjustment_policy: no_direct_score_adjustment: 참고논문은 routing_score/route_type을 직접 보정하지 않고, criteria_blueprint·required_followups·auditor_checklist로만 연결한다. 최종 승인/조건부 승인/유보·보완요청/부결은 Auditor Step 4와 Chair가 결정한다.
##### 참고논문 및 활용
- A multicriteria credit scoring model for SMEs using hybrid BWM and TOPSIS
  - 활용 방법: BWM으로 기준 가중치를 산정하고 TOPSIS로 SME credit score를 산출
  - 연결점: credit history, cash liquidity, repayment period를 은행 적합도 핵심 체크로 연결
  - 연결점: return on capital, financial flexibility, integrity를 보조 정성/정량 체크로 연결
  - 연결점: sensitivity analysis를 Auditor의 weight/review 안정성 점검으로 연결
- A multicriteria decision support tool for modelling bank credit ratings
  - 활용 방법: SMAA-Fuzzy-FlowSort 기반 bank credit rating category membership
  - 연결점: crisp 등급 하나가 아니라 membership/uncertainty를 같이 기록
  - 연결점: heterogeneous financial fundamentals를 다기준 rating bucket으로 해석
  - 연결점: 확정 판단 전 Auditor가 category boundary와 uncertainty를 재검증
- The Financing of Innovative SMEs: a multicriteria credit rating model
  - 활용 방법: ELECTRE-TRI + SMAA-TRI를 활용한 innovative SME judgmental rating
  - 연결점: 혁신 SME는 track record가 부족해 soft information과 qualitative criteria가 필요
  - 연결점: 관계금융, 담보, 정성 판단, veto criteria를 은행 적합도 보완 체크로 연결
  - 연결점: 딥테크/반도체 기업의 불완전 재무자료를 missing/followup으로 명시
- Examining the Impact of Credit Risk Management Challenges on Bank Performance: The Mediating Role of Best Practices
  - 활용 방법: CRM challenges, CRM best practices, bank performance relationship analysis
  - 연결점: operational/regulatory/technological CRM challenge를 은행 적합도 risk note로 연결
  - 연결점: best-practice 기반 정책·내부통제 점검을 Auditor Step 3로 연결
##### Criteria Blueprint
- credit_history_and_integrity: 은행 적합도에서 hard credit data와 soft integrity signal을 함께 확인
- cash_liquidity_and_repayment_capacity: '빌려줘도 갚을 수 있는가'를 수치와 계약 기반으로 검증
- bank_rating_uncertainty_membership: 확정 등급 대신 후보 category와 불확실성 표시
##### 참고논문 기반 보완질문
- 은행 적합도는 Finance·Credit & Collateral·Customer Contract·Risk summary가 없으면 확정 해석하지 않는다.
- cash liquidity와 repayment period 관련 수치가 없으면 임의 점수를 만들지 않고 missing=true/followup으로 남긴다.

#### Category Affiliates
- 전북은행: route_type=monitor_only, routing_score=2, fit_status=customer_contract_connected_specialist_ready, fit_confidence=medium_with_customer_contract
- 광주은행: route_type=monitor_only, routing_score=2, fit_status=customer_contract_connected_specialist_ready, fit_confidence=medium_with_customer_contract

### 캐피탈 적합도
- fit_key: capital_fit
- category_score: 91
- category_status: finance_connected_credit_check_required
- best_affiliate: JB우리캐피탈
- strategy_linkage_status: mapped_active
- strategy_connection: 은행 기업여신, 지역·중소기업 금융지원, 설비금융·리스·기업금융을 반도체·딥테크 딜의 기업금융 실행 축으로 연결

#### 참고논문 기반 Literature Bridge
- reference_group: capital_fit_reference_papers_lease_financing_and_equipment_risk
- score_adjustment_policy: no_direct_score_adjustment: 참고논문은 routing_score/route_type을 직접 보정하지 않고, criteria_blueprint·required_followups·auditor_checklist로만 연결한다. 최종 승인/조건부 승인/유보·보완요청/부결은 Auditor Step 4와 Chair가 결정한다.
##### 참고논문 및 활용
- Lease Financing, Comptroller's Handbook
  - 활용 방법: lease underwriting, residual analysis, documentation, risk management checklist
  - 연결점: financial and repayment capacity analysis를 캐피탈 적합도 핵심 체크로 연결
  - 연결점: valuation and residual analysis를 장비 회수 가능성/잔존가치로 연결
  - 연결점: lease documentation standards, control systems, credit review를 보완 체크로 연결
- Making the Case for an Enterprise Risk Management Program
  - 활용 방법: equipment leasing/finance company ERM perspective
  - 연결점: transaction-level credit risk와 portfolio-level residual/asset risk를 분리
  - 연결점: silo 방식이 아니라 ERM 관점으로 장비금융 리스크를 통합 관리
- The importance of leasing for SME finance
  - 활용 방법: SME finance에서 leasing의 역할과 credit enhancement 사례
  - 연결점: 은행대출 외 leasing/factoring 같은 alternative finance를 SME financing tool-set으로 연결
  - 연결점: market imperfections/asymmetric information을 보완하는 구조로 리스 적합도 해석
  - 연결점: credit enhancement를 보증·담보·구조화 followup으로 연결
- Equipment Leasing and Lending: A Guide for Microfinance
  - 활용 방법: equipment loan vs lease risk/best-practice comparison
  - 연결점: damage risk, residual value risk, second-hand market risk를 장비금융 특유 리스크로 연결
  - 연결점: downpayment/collateral/term/insurance/property tax를 followup checklist로 연결
##### Criteria Blueprint
- capex_equipment_and_use_of_funds: 리스/설비금융 목적과 asset-backed structure 여부 확인
- residual_value_and_recovery_market: 차주 부실 시 장비 회수로 손실을 줄일 수 있는지 점검
- lease_repayment_capacity_and_alm: 캐피탈성 취급의 현금흐름·금리·유동성 부담 확인
##### 참고논문 기반 보완질문
- 장비 목록·견적·잔존가치·회수 가능성 중 하나라도 없으면 캐피탈 적합도는 조건/보완 중심으로 유지한다.
- 리스 documentation, insurance, tax, ownership/control 관련 항목은 최종 전 Auditor가 재확인한다.

#### Category Affiliates
- JB우리캐피탈: route_type=secondary, routing_score=11, fit_status=finance_connected_specialist_check_remaining, fit_confidence=medium_with_finance

### 자산운용 적합도
- fit_key: asset_management_fit
- category_score: 35
- category_status: portfolio_fit_defer_followup_required
- best_affiliate: JB자산운용
- strategy_linkage_status: mapped_reference_available_specialist_summary_pending
- strategy_connection: 자산운용 포트폴리오 편입과 전략투자 후보 검토를 반도체·딥테크 투자사업 축으로 연결

#### 참고논문 기반 Literature Bridge
- reference_group: asset_management_fit_reference_papers_portfolio_mcdm
- score_adjustment_policy: no_direct_score_adjustment: 참고논문은 routing_score/route_type을 직접 보정하지 않고, criteria_blueprint·required_followups·auditor_checklist로만 연결한다. 최종 승인/조건부 승인/유보·보완요청/부결은 Auditor Step 4와 Chair가 결정한다.
##### 참고논문 및 활용
- AHP-TOPSIS Methodology for Stock Portfolio Investments
  - 활용 방법: AHP-TOPSIS로 liquidity, risk, profitability를 통합 평가
  - 연결점: liquidity·risk·profitability를 자산운용 적합도 핵심 축으로 연결
  - 연결점: 정량/정성 기준을 계층적으로 평가하는 구조를 Auditor check로 연결
- An integrated TOPSIS and ARAS method multi-criteria decision-making approach for optimizing investment portfolios using goal programming and genetic algorithm model
  - 활용 방법: TOPSIS-ARAS ranking + Goal Programming/Genetic Algorithm allocation
  - 연결점: ranking만으로는 부족하고 allocation constraints가 필요하다는 점을 portfolio fit에 연결
  - 연결점: risk tolerance, return target, liquidity, sector preference, capacity를 편입 제약으로 연결
  - 연결점: TOPSIS와 ARAS 결합을 rank stability/normalization sensitivity 보완 체크로 연결
##### Criteria Blueprint
- portfolio_liquidity_capacity: 펀드가 실제로 사고팔 수 있는 규모인지 확인
- risk_profitability_balance: 수익성·밸류에이션 매력과 손실/변동성 리스크의 균형 확인
- portfolio_constraint_fit: ranking 후 실제 편입 가능 제약을 분리 기록
##### 참고논문 기반 보완질문
- 자산운용 적합도는 Liquidity Agent가 없으면 포트폴리오 편입 가능성을 확정하지 않는다.
- rank 결과와 allocation 가능성은 분리해 기록하고, 거래비용·편입한도·섹터 편중은 Auditor가 재확인한다.

#### Category Affiliates
- JB자산운용: route_type=monitor_only, routing_score=4, fit_status=portfolio_fit_defer_followup_required, fit_confidence=medium_low_until_followup

### 인베스트먼트 적합도
- fit_key: investment_fit
- category_score: 100
- category_status: tech_ip_bridge_connected_investment_cross_check_required
- best_affiliate: JB인베스트먼트
- strategy_linkage_status: mapped_reference_available_specialist_summary_pending
- strategy_connection: 자산운용 포트폴리오 편입과 전략투자 후보 검토를 반도체·딥테크 투자사업 축으로 연결

#### 참고논문 기반 Literature Bridge
- reference_group: investment_fit_reference_papers_venture_capital_startup_screening
- score_adjustment_policy: no_direct_score_adjustment: 참고논문은 routing_score/route_type을 직접 보정하지 않고, criteria_blueprint·required_followups·auditor_checklist로만 연결한다. 최종 승인/조건부 승인/유보·보완요청/부결은 Auditor Step 4와 Chair가 결정한다.
##### 참고논문 및 활용
- Startup Investment Decision Support: Application of Venture Capital Scorecards Using Machine Learning Approaches
  - 활용 방법: VC scorecard + six machine-learning classifiers + feature selection
  - 연결점: planning strategy와 team management를 인베스트먼트 적합도 핵심 qualitative criteria로 연결
  - 연결점: founding team, product quality, marketing strategy, sector/thesis fit를 scorecard blueprint로 연결
  - 연결점: ML 결과는 Focus of Attention 도구로만 쓰고 최종 투자확정으로 쓰지 않음
- Multi-Criteria Analysis of Startup Investment Alternatives Using the Hierarchy Method
  - 활용 방법: Saaty AHP 기반 startup investment alternatives 비교
  - 연결점: financial strength, product/service, marketing, organizational, scientific/technical, staff, political/economic, time, autonomy, ecological, social, information potential을 투자대안 체크리스트로 연결
  - 연결점: consistency ratio와 global priority vector를 Auditor의 기준 일관성 검증으로 연결
  - 연결점: tranche-funding, reverse repurchase, investor control을 투자조건/회수 가능성 체크로 연결
- Critical Factors Affecting Venture Capital Investment Decision on Innovative Startups: A Case of South Korea
  - 활용 방법: AHP로 entrepreneur, product/service, market, finance 4개 영역과 19개 평가항목의 중요도 산정
  - 연결점: entrepreneur 영역, business suitability, reliability를 인베스트먼트 적합도 핵심 gate로 연결
  - 연결점: market size/growth, product value/innovation, finance/cash flow를 후속 체크로 연결
  - 연결점: 초기기업은 financial factor가 일반기업과 다르게 작동하므로 재무 부족은 바로 부결이 아니라 followup/missing으로 기록
- Venture Capitalists' Investment Decision Criteria for New Ventures: An Exploratory Study in Morocco
  - 활용 방법: VC 및 제3자 컨설턴트 심층 인터뷰 기반 screening/evaluation criteria 분석
  - 연결점: deal origination, screening, evaluation, structuring, post-investment, exit 단계 구분을 투자 프로세스 체크로 연결
  - 연결점: team quality, market, product/service, profitability, business plan clarity를 초기 screening checklist로 연결
  - 연결점: third-party recommendation, expert validation, external certification을 정보비대칭 완화 장치로 연결
##### Criteria Blueprint
- entrepreneur_reliability_and_business_suitability: JB인베스트먼트 전략투자 후보에서 사람/팀/사업 적합성을 핵심 gate로 둔다.
- team_management_and_planning_strategy: 기술력만이 아니라 실행 계획과 팀 역량을 투자 적합도 설명에 포함한다.
- product_service_innovation_and_ip_strength: 딥테크·반도체 전략투자 후보의 기술/IP 강점과 제품화 가능성을 연결한다.
- market_size_growth_and_competition: 기술기업이 투자대상 시장에서 성장할 수 있는지와 경쟁/규제 부담을 함께 확인한다.
- financial_strength_runway_and_tranche_condition: 초기기업 재무정보 부족은 바로 부정판단이 아니라 단계투자·조건부 검토 항목으로 기록한다.
- exit_and_cash_out_potential: 전략투자 후 회수 가능성과 투자조건을 분리해 Auditor/Chair에 전달한다.
- third_party_certification_and_information_asymmetry: 정보비대칭이 큰 딥테크 기업에서 제3자 검증을 신뢰도 보완 근거로 남긴다.
##### 참고논문 기반 보완질문
- JB인베스트먼트 적합도는 Tech/IP, Customer Contract, Valuation, Risk summary가 없으면 전략투자 후보를 확정하지 않는다.
- 인베스트먼트 적합도에서는 entrepreneur/team, product/service, market, finance, exit, third-party certification을 분리해서 확인한다.
- 참고논문은 투자확정 근거가 아니라 Auditor가 확인할 checklist와 Focus of Attention 기준으로만 사용한다.

#### Category Affiliates
- JB인베스트먼트: route_type=primary, routing_score=100, fit_status=customer_contract_connected_specialist_ready, fit_confidence=medium_with_customer_contract

## Customer Contract Bridge
- status: ready
- domain_label: positive
- domain_signal: 0.57
- bank_candidate_label_hint: 조건부 승인 후보
- investment_candidate_label_hint: 유보·보완요청 후보
- packet_path: data/반도체/제주반도체/customer_contract/customer_contract_agent_summary.json
```json
{
  "domain_label": "positive",
  "domain_signal": 0.57,
  "customer_contract_score": 78.5,
  "latest_full_year_used": null,
  "partial_latest_year_used_for_reference": null,
  "core_signal_period": "",
  "major_customer_status": "insufficient",
  "customer_concentration_confirmed": false,
  "supply_contract_count": 0,
  "order_visibility_status": "insufficient",
  "contract_balance_status": "insufficient",
  "receivable_collection_status": "insufficient",
  "dso_days": null,
  "dso_interpretation": null,
  "bad_debt_status": "insufficient",
  "data_coverage": null,
  "missing_critical_count": 0
}
```

## Macro Bridge
- status: ready
- domain_label: neutral
- domain_signal: 0.48
- candidate_label_hint: 조건부 승인 후보
- packet_path: data/반도체/제주반도체/macro/jeju_semicon_macro_agent_packet.json
- not_final_decision: True
```json
{
  "macro_signal": "NEUTRAL",
  "score": 0.48,
  "risk_level": null,
  "confidence": 0.48,
  "coverage_ratio": 1.0,
  "semicon_cycle_summary": null,
  "market_size_flag": null,
  "macro_numeric_criteria": null,
  "company_macro_sensitivity": null,
  "sector_impact": null,
  "watch_points": [
    "원달러=1522.40: 환율/수입원가 부담",
    "BSI_전산업_전망=76.00: 경기 심리 둔화",
    "KRX_반도체_지수_수익률_1일=2.137: 반도체 사이클 우호"
  ]
}
```

## Market Bridge
- status: ready
- domain_label: positive
- domain_signal: 0.37
- market_strength_hint: 시장 반응 보조 긍정
- packet_path: data/반도체/제주반도체/market/market_agent_summary.json
```json
{
  "price_momentum_signal": 0.15,
  "relative_sector_momentum_signal": 0.18,
  "market_sensitivity_signal": 0.09,
  "lead_lag_signal": 0.05,
  "sentiment_overheating_signal": -0.1,
  "price_status": "strong_positive",
  "relative_status": "outperform",
  "sensitivity_status": "interpretable_market_sensitivity",
  "lead_lag_status": "positive_lag_response",
  "sentiment_status": "attention_limited_overheating_candidate",
  "return_3m": null,
  "return_3m_pct_display": null,
  "relative_return_vs_peer_3m": null,
  "relative_return_vs_sox_3m": null,
  "peer_rank_return_3m": null,
  "beta_semiconductor_peer_252d": null,
  "correlation_semiconductor_peer_252d": null,
  "beta_sox_252d": null,
  "correlation_sox_252d": null,
  "attention_source_status": null,
  "search_interest_status": null,
  "overheating_warning_flag": false,
  "neglected_stock_flag": false,
  "corporate_action_review_recommended": false,
  "data_coverage": 0.95,
  "missing_critical_count": 1
}
```

## Tech Bridge
- status: ready
- domain_label: caution
- domain_signal: -0.1206
- ip_evidence_score: 43.97
- ip_bridge_signal: IP_EVIDENCE_NEUTRAL
- citation_feature_status: BACKFILLED_FROM_KIPRIS_PLUS
- jb_investment_fit_signal: caution
- jb_financial_holding_fit_signal: caution
- bridge_input_path: data/반도체/제주반도체/tech/tech_jb_bridge_input_backfilled.json
- not_final_decision: True
```json
{
  "ip_evidence_score": 43.97,
  "ip_bridge_signal": "IP_EVIDENCE_NEUTRAL",
  "citation_feature_status": "BACKFILLED_FROM_KIPRIS_PLUS",
  "citation_record_count": 95,
  "citation_coverage_ratio": 0.807692,
  "country_diversity_count": 3,
  "citation_score": 57.27,
  "cited_application_count": 21,
  "avg_citation_per_patent": 4.52381
}
```

## Group Tech Bridge
- status: ready
- domain_label: caution
- domain_signal: -0.1206
- jb_financial_holding_fit_signal: caution
- not_final_decision: True
```json
{
  "ip_evidence_score": 43.97,
  "ip_bridge_signal": "IP_EVIDENCE_NEUTRAL",
  "citation_feature_status": "BACKFILLED_FROM_KIPRIS_PLUS",
  "citation_record_count": 95,
  "citation_coverage_ratio": 0.807692,
  "country_diversity_count": 3,
  "citation_score": 57.27,
  "cited_application_count": 21,
  "avg_citation_per_patent": 4.52381
}
```

## Asset Management Liquidity Bridge
- status: ready
- domain_label: caution
- domain_signal: -0.45
- candidate_label_hint: 유보·보완요청 후보
- packet_path: data/반도체/제주반도체/liquidity/liquidity_agent_packet.json
```json
{
  "adv_20d_krw": 443378133095.0,
  "adv_60d_krw": 241322994892.5,
  "turnover_20d": 0.13199230882082202,
  "market_cap_krw": 3530390382500.0,
  "market": "KOSDAQ",
  "ticker": "080220",
  "shares_outstanding": null,
  "spread_proxy_20d": 0.15297637455172514,
  "position_capacity_20d_krw": 22168906654.75,
  "position_capacity_60d_krw": 12066149744.625,
  "capacity_to_market_cap_20d": 0.006279449084339329,
  "liquidity_absorption_pressure_index": 52.4747,
  "days_to_trade_1pct_market_cap_at_adv20_limit": 1.5924963903186287,
  "zero_return_ratio_1y": 0.0,
  "zero_volume_ratio_1y": 0.0,
  "liu_liquidity_measure_1y": null,
  "amihud_illiquidity_1y": 0.00019224595260254742,
  "liquidity_stress_flag": false,
  "liquidity_stress_level": "normal",
  "liquidity_composite_percentile": null,
  "liquidity_composite_rank": null
}
```

## Asset Management Risk Bridge
- status: ready
- domain_label: caution
- domain_signal: -0.65
- hard_gate_count: 0
- elevated_count: 24
- candidate_label_hint: 유보·보완요청 후보
- packet_path: data/반도체/제주반도체/risk/risk_agent_packet.json
```json
{
  "hard_gate_count": 0,
  "elevated_count": 24,
  "watch_event_count": 72,
  "trading_halt_warning": {
    "display_name": "거래정지·관리종목·투자주의/경고/위험",
    "value": 2,
    "risk_label": "neutral",
    "risk_signal": -0.2,
    "hard_gate_count": 0,
    "elevated_count": 0,
    "missing": false,
    "interpretation": "거래정지·관리종목·투자주의/경고/위험은 포트폴리오 편입 가능성의 직접 제약 신호다."
  },
  "unfaithful_disclosure": {
    "display_name": "불성실공시",
    "value": 0,
    "risk_label": "insufficient",
    "risk_signal": 0.0,
    "hard_gate_count": 0,
    "elevated_count": 0,
    "missing": true,
    "interpretation": "불성실공시는 공시 신뢰성과 시장무결성 측면에서 자산운용 편입 제약 또는 보완검토 사유다."
  },
  "audit_opinion": {
    "display_name": "감사의견",
    "value": 14,
    "risk_label": "neutral",
    "risk_signal": -0.2,
    "hard_gate_count": 0,
    "elevated_count": 0,
    "missing": false,
    "interpretation": "감사의견은 재무보고 신뢰성의 hard-gate 성격을 가지며, 비적정·의견거절 등은 편입 부적합 신호다."
  },
  "going_concern": {
    "display_name": "계속기업 불확실성",
    "value": 9,
    "risk_label": "neutral",
    "risk_signal": -0.2,
    "hard_gate_count": 0,
    "elevated_count": 0,
    "missing": false,
    "interpretation": "계속기업 불확실성은 투자대상 존속가능성과 환매·회수 리스크 관점의 핵심 위험 신호다."
  },
  "litigation": {
    "display_name": "소송·분쟁·횡령·배임",
    "value": 11,
    "risk_label": "caution",
    "risk_signal": -0.6,
    "hard_gate_count": 0,
    "elevated_count": 6,
    "missing": false,
    "interpretation": "소송·분쟁·횡령·배임은 평판·법적 손실·거래정지 가능성과 연결되는 포트폴리오 리스크다."
  },
  "sanction": {
    "display_name": "제재·과징금·벌금",
    "value": 2,
    "risk_label": "neutral",
    "risk_signal": -0.2,
    "hard_gate_count": 0,
    "elevated_count": 0,
    "missing": false,
    "interpretation": "제재·과징금·영업정지는 규제·준법 리스크 및 포트폴리오 편입 제한 검토 대상이다."
  },
  "restatement_correction_events": {
    "display_name": "회계오류·정정공시·재무제표 재작성",
    "value": 22,
    "risk_label": "caution",
    "risk_signal": -0.6,
    "hard_gate_count": 0,
    "elevated_count": 13,
    "missing": false,
    "interpretation": "정정공시·재작성은 정보품질과 reporting credibility 저하 가능성을 나타내는 보조 리스크다."
  },
  "internal_control_weakness_events": {
    "display_name": "내부회계관리제도 실제 취약점",
    "value": 8,
    "risk_label": "neutral",
    "risk_signal": -0.2,
    "hard_gate_count": 0,
    "elevated_count": 0,
    "missing": false,
    "interpretation": "내부회계관리제도 실제 취약점은 내부통제·정보품질·재무보고 신뢰성 점검 대상이다."
  }
}
```

## Asset Management Portfolio Fit
- status: ready
- recommended_action_hint: 유보·보완요청
- portfolio_fit_score: 35.07
- portfolio_fit_signal: -0.2986
- liquidity_label: caution
- risk_label: caution
- market_integrity_risk: False
- trading_halt_or_management_issue: False
```json
{
  "key_inputs": {
    "adv_20d_krw": 443378133095.0,
    "adv_60d_krw": 241322994892.5,
    "position_capacity_20d_krw": 22168906654.75,
    "capacity_to_market_cap_20d": 0.006279449084339329,
    "liquidity_absorption_pressure_index": 52.4747,
    "liquidity_composite_percentile": null,
    "liquidity_stress_flag": false,
    "risk_trading_halt_warning": {
      "display_name": "거래정지·관리종목·투자주의/경고/위험",
      "value": 2,
      "risk_label": "neutral",
      "risk_signal": -0.2,
      "hard_gate_count": 0,
      "elevated_count": 0,
      "missing": false,
      "interpretation": "거래정지·관리종목·투자주의/경고/위험은 포트폴리오 편입 가능성의 직접 제약 신호다."
    },
    "risk_unfaithful_disclosure": {
      "display_name": "불성실공시",
      "value": 0,
      "risk_label": "insufficient",
      "risk_signal": 0.0,
      "hard_gate_count": 0,
      "elevated_count": 0,
      "missing": true,
      "interpretation": "불성실공시는 공시 신뢰성과 시장무결성 측면에서 자산운용 편입 제약 또는 보완검토 사유다."
    },
    "risk_audit_opinion": {
      "display_name": "감사의견",
      "value": 14,
      "risk_label": "neutral",
      "risk_signal": -0.2,
      "hard_gate_count": 0,
      "elevated_count": 0,
      "missing": false,
      "interpretation": "감사의견은 재무보고 신뢰성의 hard-gate 성격을 가지며, 비적정·의견거절 등은 편입 부적합 신호다."
    },
    "risk_going_concern": {
      "display_name": "계속기업 불확실성",
      "value": 9,
      "risk_label": "neutral",
      "risk_signal": -0.2,
      "hard_gate_count": 0,
      "elevated_count": 0,
      "missing": false,
      "interpretation": "계속기업 불확실성은 투자대상 존속가능성과 환매·회수 리스크 관점의 핵심 위험 신호다."
    },
    "risk_litigation": {
      "display_name": "소송·분쟁·횡령·배임",
      "value": 11,
      "risk_label": "caution",
      "risk_signal": -0.6,
      "hard_gate_count": 0,
      "elevated_count": 6,
      "missing": false,
      "interpretation": "소송·분쟁·횡령·배임은 평판·법적 손실·거래정지 가능성과 연결되는 포트폴리오 리스크다."
    },
    "risk_sanction": {
      "display_name": "제재·과징금·벌금",
      "value": 2,
      "risk_label": "neutral",
      "risk_signal": -0.2,
      "hard_gate_count": 0,
      "elevated_count": 0,
      "missing": false,
      "interpretation": "제재·과징금·영업정지는 규제·준법 리스크 및 포트폴리오 편입 제한 검토 대상이다."
    },
    "risk_restatement_correction_events": {
      "display_name": "회계오류·정정공시·재무제표 재작성",
      "value": 22,
      "risk_label": "caution",
      "risk_signal": -0.6,
      "hard_gate_count": 0,
      "elevated_count": 13,
      "missing": false,
      "interpretation": "정정공시·재작성은 정보품질과 reporting credibility 저하 가능성을 나타내는 보조 리스크다."
    },
    "risk_internal_control_weakness_events": {
      "display_name": "내부회계관리제도 실제 취약점",
      "value": 8,
      "risk_label": "neutral",
      "risk_signal": -0.2,
      "hard_gate_count": 0,
      "elevated_count": 0,
      "missing": false,
      "interpretation": "내부회계관리제도 실제 취약점은 내부통제·정보품질·재무보고 신뢰성 점검 대상이다."
    },
    "market_return_3m_pct_display": null,
    "market_relative_return_vs_peer_3m": null,
    "market_relative_return_vs_sox_3m": null,
    "market_beta_sox_252d": null,
    "market_correlation_sox_252d": null,
    "market_attention_source_status": null,
    "market_overheating_warning_flag": false,
    "market_neglected_stock_flag": false,
    "valuation_score": 49.58,
    "valuation_current_price_position": "below_floor",
    "valuation_fair_value_low": 170801.75524412643,
    "valuation_fair_value_high": 213502.194055158,
    "valuation_overhang_ratio_pct": null,
    "valuation_impact_pct": null
  },
  "blockers": [],
  "conditions": [
    "Risk caution/elevated 신호 확인 필요(elevated_count=24)",
    "Liquidity caution 또는 유동성 소화 압력 확인 필요",
    "Market Agent가 최근 시장 반응과 상대모멘텀 보조 신호를 제공하므로 Liquidity/Risk와 함께 포트폴리오 검토에 반영한다.",
    "Valuation Agent가 fair value range 대비 가격부담 또는 희석 부담을 제시하여 편입 비중·진입 시점 조건을 보수적으로 조정한다.",
    "Risk caution과 유동성 제약이 동시에 있어 보완자료 및 편입한도 재검토 필요"
  ],
  "required_followups": [],
  "literature_policy_basis": [
    {
      "key": "amihud_2002_illiquidity",
      "title": "Amihud (2002), Illiquidity and Stock Returns",
      "portfolio_use": "Amihud ILLIQ, ADV, dollar-volume based capacity, and price-impact proxies are treated as portfolio trading-friction inputs.",
      "connected_fields": [
        "adv_20d_krw",
        "adv_60d_krw",
        "amihud_illiquidity",
        "position_capacity"
      ]
    },
    {
      "key": "pastor_stambaugh_2003_liquidity_risk",
      "title": "Pastor and Stambaugh (2003), Liquidity Risk and Expected Stock Returns",
      "portfolio_use": "Universe-relative liquidity percentile and liquidity-stress flags are treated as systematic/liquidity-risk screens, not simple descriptive statistics.",
      "connected_fields": [
        "liquidity_composite_percentile",
        "liquidity_stress_flag",
        "domain_signal"
      ]
    },
    {
      "key": "brunnermeier_pedersen_2009_market_funding_liquidity",
      "title": "Brunnermeier and Pedersen (2009), Market Liquidity and Funding Liquidity",
      "portfolio_use": "High liquidity-pressure or stress is treated conservatively because market liquidity can deteriorate with funding conditions and margin constraints.",
      "connected_fields": [
        "liquidity_absorption_pressure_index",
        "days_to_trade_1pct_market_cap_at_adv20_limit",
        "liquidity_stress_level"
      ]
    },
    {
      "key": "karpoff_lee_martin_2008_misrepresentation_costs",
      "title": "Karpoff, Lee, and Martin (2008), The Cost to Firms of Cooking the Books",
      "portfolio_use": "Disclosure/enforcement-related hard-gate events override attractive liquidity because market and reputational penalties can dominate legal penalties.",
      "connected_fields": [
        "unfaithful_disclosure",
        "audit_opinion",
        "internal_control_weakness_events",
        "restatement_correction_events"
      ]
    }
  ]
}
```

## Key Findings
- 전체 계열사 후보 6개에 대해 preliminary candidate opinion을 생성했다.
- active 라우팅 계열사 3개: JB인베스트먼트, JB우리캐피탈, JB금융지주
- 법령/API source_ref 10건과 JB금융그룹 공개문서 source_ref 6건을 분리해 정책 정합성 후보 근거로 연결했다.
- 법령/API detail snippet 상태: detail_snippets_available
- JB금융그룹 공개문서 본문 snippet 대상 0건을 내부통제/위험관리 확인 보조근거로 연결했다.
- 금융통계정보시스템/FISIS source_ref 385건을 업권 여력 후보 근거로 연결했다.
- FISIS statisticsInfoSearch compact sample 37건을 metric snapshot으로 정규화했다.
- JB금융지주 그룹 전략성 public disclosure source_ref 6건을 기업금융/투자사업 연결성 근거로 연결했다.
- 그룹 평판 리스크는 neutral로 1차 연결했다.
- 그룹 규제 리스크는 watch로 1차 연결했다.
- 그룹 재무 리스크는 watch로 Finance + Risk 결과를 결합해 연결했다.
- Risk Agent만으로 산출한 추가 그룹 리스크 5개를 문헌 근거형 KRI로 추가했다.
- 계열사 배분 category fit을 bank_fit/capital_fit/asset_management_fit/investment_fit 4개 축으로 정규화했다.
- 최적 담당 계열사 후보는 JB인베스트먼트로 정규화했다.
- Specialist Agent summary coverage는 10/10이다.
- 1차 라우팅 후보: JB인베스트먼트
- 그룹 관제 후보: JB금융지주
- 그룹 재무 리스크 효과는 watch이며 은행=watch_candidate, 캐피탈=watch_candidate, 지주=group_monitoring_required로 후보조건에 반영했다.
- 전북은행·광주은행/JB우리캐피탈/JB금융지주 판단에 Finance Agent 결과를 연결했다: label=positive, signal=0.91.
- Finance bridge: 매출성장률: 제주반도체 2025 기준 매출성장률 값은 86.16%이며, 성장성 방향을 보여주는 핵심 재무 지표입니다.
- Finance bridge: 영업이익률: 제주반도체 2025 기준 영업이익률 값은 11.87%이며, 영업 단계 수익성 부담 여부를 판단하는 핵심 지표입니다.
- Finance bridge: ROE: 제주반도체 2025 기준 ROE 값은 17.39%이며, 자기자본 대비 수익성 수준을 확인하는 지표입니다.
- Finance bridge: FCF: 제주반도체 2025 기준 FCF 값은 22,830,145,551원이며, 투자·운전자본 변동을 반영한 현금창출력을 확인하는 지표입니다.
- Finance bridge: 부채비율: 제주반도체 2025 기준 부채비율 값은 47.94%이며, 재무 레버리지와 안정성 부담을 확인하는 지표입니다.
- JB자산운용 자산운용 적합도에 Liquidity Agent 결과를 연결했다: label=caution, signal=-0.45.
- Liquidity bridge: Liquidity Intake와 universe rank 기반 유동성 지표가 Agent packet으로 변환되었습니다.
- JB자산운용 자산운용 적합도에 Risk Agent 결과를 연결했다: label=caution, signal=-0.65, hard_gate=0, elevated=24.
- Risk bridge: elevated risk evidence 24건이 확인되었습니다(litigation, restatement_correction_events, financing_overhang_events). 조건부/유보 판단에서 세부 확인이 필요합니다.
- Risk bridge: DART 공시 120건을 점검하고 document.xml 후보 8건을 본문 snippet 대상으로 사용했습니다.
- Risk bridge: KIND/KRX source_ref 2개를 risk source map에 연결했습니다.
- 전북은행·광주은행/JB인베스트먼트/JB금융지주 판단에 Customer Contract Agent 결과를 연결했다: label=positive, signal=0.57.
- Credit & Collateral Agent 결과를 JB Business에 연결했다: label=caution, signal=-0.35.
- Facility & Leasing Agent 결과를 JB Business에 연결했다: label=positive, signal=0.65.
- JB자산운용/JB인베스트먼트/JB금융지주 판단에 Market Agent 결과를 연결했다: label=positive, signal=0.37.
- 전 계열사 판단에 Macro Agent 결과를 연결했다: label=neutral, signal=0.48.
- JB인베스트먼트/JB금융지주 판단에 Tech backfilled bridge를 연결했다: label=caution, signal=-0.1206, IP score=43.97.
- Tech bridge: 제주반도체의 backfilled IP evidence composite score는 43.97이며 bridge_signal은 IP_EVIDENCE_NEUTRAL이다.
- Tech bridge: 특허 인용 영향력은 KIPRIS Plus citationInfoV3 기반으로 보강되었고 citation record 95건이 확인되었다.
- Tech bridge: citation coverage ratio는 0.8077로, backfill 대상 특허 중 인용문헌 확인 범위를 보여준다.
- Tech bridge: 평균 인용문헌 수는 특허당 4.5238건으로 계산되었다.
- JB자산운용/JB인베스트먼트/JB금융지주 판단에 Valuation Agent 결과를 연결했다: label=critical, signal=-0.35, score=49.58.
- Valuation bridge: Valuation fair value range 산출 완료: method=PER, current_position=below_floor.
- Valuation bridge: 현재 가격이 fair value floor 이하 또는 하단 여력 구간으로 표시되어 추가 검토 여지가 있다.
- JB자산운용 portfolio fit 결합 판단: 유보·보완요청 (score=35.07, liquidity=caution, risk=caution, market=positive).

## Key Risks
- 그룹 재무 리스크 watch: debt_due_within_1y_missing, finance_missing_critical_metric_exists
- 평판 리스크 neutral: hard_gate 0건, elevated 0건, watch 0건
- 규제 리스크 watch: hard_gate 0건, elevated 0건, watch 0건, law_source_ref 58건
- 재무 리스크 watch: finance_points=2.0, hard_gate 0건, elevated 0건, watch 0건
- Finance ratio signal: debt_due_within_1y_missing
- Finance ratio signal: finance_missing_critical_metric_exists
- 운영 리스크 이벤트 neutral: hard_gate 0건, elevated 0건, watch 0건
- 재무보고·내부통제 리스크 neutral: hard_gate 0건, elevated 0건, watch 0건
- 법적·제재 집행 리스크 neutral: hard_gate 0건, elevated 0건, watch 0건
- 시장건전성·공시 신뢰 리스크 neutral: hard_gate 0건, elevated 0건, watch 0건
- 자본시장 자금조달·희석 이벤트 리스크 neutral: hard_gate 0건, elevated 0건, watch 0건
- Finance bridge: 연간 MDD -31.04%로 주가 낙폭 리스크를 확인해야 합니다.
- Finance bridge: 단기 차입금 및 만기 구조 데이터 부재로 인한 단기 유동성 위험 파악의 어려움이 있습니다.
- Finance bridge: 2026년 1분기 기준 부채 비율 상승은 재무 레버리지 부담 증가를 시사합니다.
- Liquidity bridge: 유동성 소화 압력지수 52.47로 단기 편입 부담을 점검해야 합니다.
- Risk bridge: Risk elevated: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)
- Risk bridge: Risk elevated: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(전환사채 콜옵션행사자지정)
- Risk bridge: Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 소송
- Risk bridge: Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 분쟁
- Risk bridge: Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 횡령
- Risk bridge: [기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)
- Risk bridge: [기재정정]주요사항보고서(전환사채 콜옵션행사자지정)
- Risk bridge: 주요사항보고서(신주인수권부사채권발행결정)
- Risk bridge: 주요사항보고서(전환사채권발행결정)
- Risk bridge: elevated 확인: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)
- Risk bridge: elevated 확인: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(전환사채 콜옵션행사자지정)
- Risk bridge: elevated 확인: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 소송
- Credit & Collateral bridge: 담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다.
- Facility & Leasing bridge: 외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다.
- Macro bridge: 원달러=1522.40: 환율/수입원가 부담
- Macro bridge: BSI_전산업_전망=76.00: 경기 심리 둔화
- Tech bridge: 기술/IP 신호는 상환능력, 담보, 유동성, 밸류에이션, 공시 hard-gate 리스크를 대체하지 않는다.
- Tech bridge: 특허 인용 수는 기술가치 proxy일 뿐이며 권리범위, 청구항 품질, 권리상태, 사업화 단계와 함께 해석해야 한다.
- Tech bridge: Tech/IP specialist signal이 보수적이므로 특허 권리상태와 사업화 자료 보강 없이는 전략투자 fit을 높게 해석하면 안 된다.
- Valuation bridge: valuation_domain_critical_or_reject_hint

## Required Followups
- 그룹 재무 리스크 반영: 은행 여신 검토 시 차입금 만기구조, 차환 가능성, OCF coverage, 담보/보증 보강 조건을 확인한다.
- 그룹 재무 리스크 반영: 캐피탈 설비금융 검토 시 한도 축소, 담보권/보험/소유권, 장비 회수가능성 조건을 확인한다.
- 그룹 재무 리스크 반영: JB금융지주 관점에서 공동검토·리스크위원회 review 필요 여부를 확인한다.
- JB금융그룹 공개문서 source_ref는 있으나 내부통제/위험관리 관련 문장 snippet이 충분하지 않다.
- Risk Agent 수집 범위 내 중대 평판 사건은 직접 확인되지 않았으나, Chair 단계에서 최근 공시·뉴스와 교차 확인한다.
- Risk Agent의 제재·공시·시장조치 evidence와 JB Business 법령/API alignment를 함께 검증한다.
- JB금융지주 관점에서 금융지주회사법·감독규정·지배구조·소비자보호·내부통제 기준과 충돌 여부를 Auditor가 확인한다.
- 운영 리스크 이벤트: Risk Agent 수집 범위 내 중대 사건은 직접 확인되지 않았으나, Auditor 단계에서 최신 공시와 교차 확인한다.
- 재무보고·내부통제 리스크: Risk Agent 수집 범위 내 중대 사건은 직접 확인되지 않았으나, Auditor 단계에서 최신 공시와 교차 확인한다.
- 법적·제재 집행 리스크: Risk Agent 수집 범위 내 중대 사건은 직접 확인되지 않았으나, Auditor 단계에서 최신 공시와 교차 확인한다.
- 시장건전성·공시 신뢰 리스크: Risk Agent 수집 범위 내 중대 사건은 직접 확인되지 않았으나, Auditor 단계에서 최신 공시와 교차 확인한다.
- 자본시장 자금조달·희석 이벤트 리스크: Risk Agent 수집 범위 내 중대 사건은 직접 확인되지 않았으나, Auditor 단계에서 최신 공시와 교차 확인한다.
- Finance Agent의 상환능력·차입금 구조와 Risk Agent의 재무보고/자금조달/시장조치 사건을 Auditor가 교차 검증한다.
- JB금융지주 관점에서 해당 기업의 재무 리스크가 전북은행·광주은행·JB우리캐피탈 공동검토 조건에 미치는 영향을 확인한다.
- 재무 리스크 세부 확인: debt_due_within_1y_missing
- 재무 리스크 세부 확인: finance_missing_critical_metric_exists
- Auditor group-risk rule 확인: GFR_CORE_FINANCE_METRICS_NOT_NULL -> 핵심 재무지표 결측 시 Finance 재수집/재실행
- JB금융그룹 공개문서 source_ref는 있으나 내부통제·위험관리 문장 단위 snippet 추출이 충분하지 않다.
- Finance: 이자비용, 차입금 만기별 잔액, 약정/담보 조건 확인
- Finance: missing=true 지표의 원천 계정 또는 DART 주석 재확인
- JB자산운용/Liquidity: 거래대금은 close × volume proxy로 계산되었으므로 공식 KRX 거래대금 컬럼 확보 시 재검증 권장
- JB자산운용/Risk: 직접 evidence가 없는 risk metric 확인 필요: unfaithful_disclosure
- JB자산운용/Risk: KIND public page는 --fetch-kind-pages로 page snippet을 수집할 수 있습니다.
- JB자산운용/Risk: KIND 동적 테이블은 --fetch-kind-dynamic 또는 --kind-dynamic-file로 행 단위 Excel/CSV 검증을 수행해야 합니다.
- 담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조
- amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인
- Tech bridge는 tech_chair_summary.json이 아니라 tech_jb_bridge_input_backfilled.json을 기준으로 연결되었으므로, Chair 재생성은 Auditor/Chair 최신화 후 수행한다.
- Tech: 핵심 특허의 권리상태, 등록 유지 여부, 청구항 범위, 소유권/전용실시권 변동을 확인한다.
- Tech: 고객사 채택, 양산 이력, PoC, 제품 적용처, 매출 전환 자료를 Customer Contract 및 Finance 산출물과 교차검증한다.
- Tech: Valuation Agent와 연계해 특허/IP 강도가 회수 가능성, peer multiple, exit scenario에 어떻게 반영되는지 확인한다.
- Tech: dict_keys(['customer_contract', 'finance', 'valuation', 'risk', 'facility_leasing'])

## Data Gaps
- JB금융그룹 공개문서 source_ref는 있으나 내부통제·위험관리 문장 단위 snippet 추출이 충분하지 않다.
- JB금융그룹 공개문서 source_ref는 있으나 내부통제/위험관리 관련 문장 snippet이 충분하지 않다.

## DMA Inputs
```json
{
  "data_coverage": 1.0,
  "source_authority_score": 1.0,
  "recency_score": 1.0,
  "conflict_count": 0,
  "missing_critical_count": 1,
  "notes": [
    "JB Business Agent는 최종 판단을 하지 않는다.",
    "그룹 평판/규제/재무 리스크와 추가 Risk-only 그룹 리스크는 Auditor/Chair로 넘기는 후보 KRI이며 최종 판단이 아니다.",
    "Finance + Risk 기반 재무 리스크는 Finance Agent 재무비율·상환능력과 Risk Agent 재무보고/자금조달 이벤트를 결합한 그룹 관제 신호다.",
    "missing_critical_count는 법령/FISIS source_ref 및 required agent summary 부족 기준으로 산정했다. JB Business Agent 자기 자신은 coverage/missing check에서 제외했다.",
    "Finance Agent packet을 bank_fit, capital_fit, group allocation handoff에 post-run bridge로 연결했다.",
    "Liquidity Agent packet을 JB자산운용 asset_management_fit에 post-run bridge로 연결했다.",
    "Risk Agent packet을 JB자산운용 asset_management_fit에 post-run bridge로 연결했다.",
    "Customer Contract Agent packet을 bank_fit, investment_fit, group allocation handoff에 post-run bridge로 연결했다.",
    "Market Agent packet을 asset_management_fit, investment_fit, group_holding_fit, group allocation handoff에 post-run bridge로 연결했다.",
    "Macro Agent packet을 bank/capital/asset_management/investment/group holding fit에 post-run bridge로 연결했다.",
    "Tech Agent backfilled bridge를 investment_fit과 group allocation handoff에 post-run bridge로 연결했다.",
    "Valuation Agent packet을 asset_management_fit, investment_fit, group_holding_fit, group allocation handoff에 post-run bridge로 연결했다.",
    "Liquidity+Risk 결합 asset_management_portfolio_fit을 JB자산운용 판단 힌트로 추가했다."
  ],
  "specialist_bridge_inputs": {
    "finance": {
      "status": "ready",
      "found": true,
      "agent": "finance",
      "packet_path": "data/반도체/제주반도체/finance/제주반도체_finance_agent_packet.json",
      "domain_label": "positive",
      "domain_signal": 0.91,
      "finance_credit_score": 91.0,
      "bank_candidate_label_hint": "conditional_candidate",
      "bank_candidate_label_hint_ko": "조건부 승인 후보",
      "bank_candidate_label_hint_reason": "Finance Agent 재무 안정성·상환능력 지표가 조건부 검토 가능한 수준으로 확인됨",
      "capital_candidate_label_hint": "conditional_candidate",
      "capital_candidate_label_hint_ko": "조건부 승인 후보",
      "capital_candidate_label_hint_reason": "Finance Agent 재무 안정성·상환능력 지표가 조건부 검토 가능한 수준으로 확인됨",
      "group_candidate_label_hint": "conditional_candidate",
      "group_candidate_label_hint_ko": "조건부 승인 후보",
      "summary": "제주반도체는 2025 사업보고서 기준 매출성장률 86.16%, 영업이익률 11.87%, 부채비율 47.94%를 보입니다. 상환능력 측면에서는 OCF Coverage 4.61배, Net Debt/EBITDA -2.00배, EBITDA 이자보상배율 23.72배를 함께 확인합니다. 만기구조 측면에서는 1년 내 만기도래 비중은 확인 제한, 유동비율은 283.28%로 확인되며, 차환 부담과 단기 지급능력의 추가 확인이 필요합니다. 2026 1분기보고서 데이터는 최신 분기 참고용으로 보존하되, 핵심 심사용 재무지표는 2025 사업보고서 기준으로 해석합니다.",
      "key_metrics": {
        "domain_label": "positive",
        "domain_signal": 0.91,
        "finance_credit_score": 91.0,
        "annual_screening_period": "2025 사업보고서",
        "interim_reference_period": "2026 1분기보고서",
        "finance_metric_policy": "core_finance_metrics_use_latest_annual_report; interim_report_is_reference_only",
        "debt_ratio": 47.944270768614295,
        "current_ratio": 283.2817746792304,
        "ocf_coverage": 4.610647085737145,
        "net_debt_to_ebitda": -1.998308019879368,
        "ebitda_interest_coverage": 23.71839929005277,
        "debt_due_within_1y_ratio": null,
        "fcf": 22830145551.0,
        "sales_growth": 86.15994624388216,
        "operating_margin": 11.86973646353012,
        "rnd_intensity": null,
        "data_coverage": 0.8,
        "missing_critical_count": 1,
        "domain_signal_policy": {
          "policy_name": "conservative_credit_risk_ratio_rulebook",
          "role": "finance_only_domain_signal_not_final_approval",
          "score_reasons": [
            "debt_ratio_lt_100",
            "current_ratio_ge_120",
            "ocf_coverage_ge_1",
            "debt_due_within_1y_missing",
            "ebitda_interest_coverage_ge_8",
            "net_debt_to_ebitda_le_2",
            "operating_margin_ge_5",
            "fcf_positive"
          ],
          "literature_basis": [
            "Basel Committee Principles for the Management of Credit Risk: sound credit-granting, measurement, monitoring and control process",
            "Beaver 1966: financial ratios as predictors of failure",
            "Altman 1968: financial ratios and discriminant analysis for bankruptcy prediction",
            "Ohlson 1980: financial ratios and probabilistic prediction of bankruptcy"
          ]
        }
      },
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Finance Agent packet",
          "path": "data/반도체/제주반도체/finance/제주반도체_finance_agent_packet.json",
          "agent": "finance",
          "status": "positive"
        },
        {
          "source_type": "financial_csv",
          "source_name": "제주반도체_재무.csv",
          "evidence_id": "finance.ev.001",
          "metric": "sales_growth",
          "period": "2025",
          "agent": "finance"
        },
        {
          "source_type": "financial_csv",
          "source_name": "제주반도체_재무.csv",
          "evidence_id": "finance.ev.002",
          "metric": "operating_margin",
          "period": "2025",
          "agent": "finance"
        },
        {
          "source_type": "financial_csv",
          "source_name": "제주반도체_재무.csv",
          "evidence_id": "finance.ev.003",
          "metric": "roe",
          "period": "2025",
          "agent": "finance"
        },
        {
          "source_type": "financial_csv",
          "source_name": "제주반도체_재무.csv",
          "evidence_id": "finance.ev.004",
          "metric": "fcf",
          "period": "2025",
          "agent": "finance"
        },
        {
          "source_type": "financial_csv",
          "source_name": "제주반도체_재무.csv",
          "evidence_id": "finance.ev.005",
          "metric": "debt_ratio",
          "period": "2025",
          "agent": "finance"
        },
        {
          "source_type": "financial_csv",
          "source_name": "제주반도체_재무.csv",
          "evidence_id": "finance.ev.006",
          "metric": "current_ratio_%",
          "period": "2025",
          "agent": "finance"
        },
        {
          "source_type": "financial_csv",
          "source_name": "제주반도체_재무.csv",
          "evidence_id": "finance.ev.014",
          "metric": "ocf_coverage",
          "period": "2025",
          "agent": "finance"
        },
        {
          "source_type": "financial_csv",
          "source_name": "제주반도체_재무.csv",
          "evidence_id": "finance.ev.015",
          "metric": "net_debt_to_ebitda",
          "period": "2025",
          "agent": "finance"
        }
      ],
      "key_findings": [
        "매출성장률: 제주반도체 2025 기준 매출성장률 값은 86.16%이며, 성장성 방향을 보여주는 핵심 재무 지표입니다.",
        "영업이익률: 제주반도체 2025 기준 영업이익률 값은 11.87%이며, 영업 단계 수익성 부담 여부를 판단하는 핵심 지표입니다.",
        "ROE: 제주반도체 2025 기준 ROE 값은 17.39%이며, 자기자본 대비 수익성 수준을 확인하는 지표입니다.",
        "FCF: 제주반도체 2025 기준 FCF 값은 22,830,145,551원이며, 투자·운전자본 변동을 반영한 현금창출력을 확인하는 지표입니다.",
        "부채비율: 제주반도체 2025 기준 부채비율 값은 47.94%이며, 재무 레버리지와 안정성 부담을 확인하는 지표입니다."
      ],
      "key_risks": [
        "연간 MDD -31.04%로 주가 낙폭 리스크를 확인해야 합니다.",
        "단기 차입금 및 만기 구조 데이터 부재로 인한 단기 유동성 위험 파악의 어려움이 있습니다.",
        "2026년 1분기 기준 부채 비율 상승은 재무 레버리지 부담 증가를 시사합니다."
      ],
      "conditions": [
        "최신 사업보고서 기준 부채비율·유동비율·이자보상능력의 내부 기준 충족 여부 확인",
        "차입금 만기구조와 1년 내 상환 부담에 대한 차환 가능성 점검",
        "FCF와 OCF Coverage를 기준으로 상환재원 지속성 확인"
      ],
      "required_followups": [
        "이자비용, 차입금 만기별 잔액, 약정/담보 조건 확인",
        "missing=true 지표의 원천 계정 또는 DART 주석 재확인"
      ],
      "data_gaps": [
        "debt_maturity_structure 산출을 위한 (short_term_borrowings + current_portion_lt_debt) / total_interest_bearing_debt * 100 데이터 확인 필요",
        "rnd_intensity 산출을 위한 rnd / sales * 100 데이터 확인 필요"
      ],
      "methodology_basis": [
        {
          "id": "BASEL_CREDIT_RISK_MANAGEMENT",
          "title": "Basel Committee principles for credit risk management",
          "bridge_use": "건전한 신용공여·측정·모니터링 원칙에 맞춰 재무 안정성, 상환능력, 차입금 구조를 은행/캐피탈 검토 신호로 연결한다."
        },
        {
          "id": "BEAVER_1966_FINANCIAL_RATIOS",
          "title": "Beaver 1966 financial ratios as predictors of failure",
          "bridge_use": "현금흐름·부채상환능력·유동성 비율을 부실위험 조기 신호로 사용한다."
        },
        {
          "id": "ALTMAN_1968_Z_SCORE",
          "title": "Altman 1968 financial ratios and discriminant analysis",
          "bridge_use": "수익성, 레버리지, 유동성 축을 종합한 재무위험 해석 근거로 사용한다."
        },
        {
          "id": "OHLSON_1980_O_SCORE",
          "title": "Ohlson 1980 probabilistic bankruptcy prediction",
          "bridge_use": "규모, 부채비율, 운전자본, 이익/현금흐름 부진 신호를 보수적으로 반영한다."
        }
      ],
      "decision_boundary": "Finance Agent는 재무 안정성·상환능력·차입금 구조 전문 신호만 제공하며 최종 승인/부결은 Auditor/Chair가 수행한다.",
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\finance\\제주반도체_finance_agent_packet.json"
    },
    "customer_contract": {
      "status": "ready",
      "found": true,
      "agent": "customer_contract",
      "packet_status": "READY_WITH_CUSTOMER_CONTRACT_INTAKE",
      "packet_path": "data/반도체/제주반도체/customer_contract/customer_contract_agent_summary.json",
      "domain_label": "positive",
      "domain_signal": 0.57,
      "customer_contract_score": 78.5,
      "bank_candidate_label_hint": "conditional_candidate",
      "bank_candidate_label_hint_ko": "조건부 승인 후보",
      "bank_candidate_label_hint_reason": "고객계약·수주·회수가능성 보조 신호가 은행 여신 검토에 활용 가능",
      "investment_candidate_label_hint": "supplement_request_candidate",
      "investment_candidate_label_hint_ko": "유보·보완요청 후보",
      "investment_candidate_label_hint_reason": "고객 채택·매출 전환 근거가 제한적이므로 추가 계약/IR/수주자료 확인 필요",
      "summary": null,
      "key_metrics": {
        "domain_label": "positive",
        "domain_signal": 0.57,
        "customer_contract_score": 78.5,
        "latest_full_year_used": null,
        "partial_latest_year_used_for_reference": null,
        "core_signal_period": "",
        "major_customer_status": "insufficient",
        "customer_concentration_confirmed": false,
        "supply_contract_count": 0,
        "order_visibility_status": "insufficient",
        "contract_balance_status": "insufficient",
        "receivable_collection_status": "insufficient",
        "dso_days": null,
        "dso_interpretation": null,
        "bad_debt_status": "insufficient",
        "data_coverage": null,
        "missing_critical_count": 0
      },
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Customer Contract Agent packet/summary",
          "path": "data/반도체/제주반도체/customer_contract/customer_contract_agent_summary.json",
          "agent": "customer_contract",
          "status": "READY_WITH_CUSTOMER_CONTRACT_INTAKE"
        }
      ],
      "key_findings": [],
      "key_risks": [],
      "conditions": [],
      "required_followups": [],
      "data_gaps": [],
      "quality_flags": {},
      "methodology_basis": [
        {
          "id": "IFRS8_MAJOR_CUSTOMER_10PCT",
          "title": "IFRS 8 Operating Segments - major customer disclosure threshold",
          "bridge_use": "단일 외부고객 10% 이상 공시/문맥은 고객의존도 flag로 사용하되, 확정 비율이 없으면 정성 신호로만 반영한다."
        },
        {
          "id": "CUSTOMER_CONCENTRATION_RISK",
          "title": "Customer concentration risk and supplier firm risk/cost of capital literature",
          "bridge_use": "상위 고객 의존도는 은행 여신의 사업안정성 리스크와 투자 관점의 고객상실 리스크를 동시에 보조한다."
        },
        {
          "id": "ORDER_BACKLOG_REVENUE_VISIBILITY",
          "title": "Order backlog as non-GAAP future revenue visibility indicator",
          "bridge_use": "수주잔고 금액, 공급계약 공시, 반복발주 문맥, 수주현황 미작성 사유를 분리하여 미래 매출 가시성 proxy로 연결한다."
        },
        {
          "id": "IFRS15_CONTRACT_BALANCES_RPO",
          "title": "IFRS 15 contract assets, contract liabilities, and performance obligations",
          "bridge_use": "계약자산·계약부채·미이행 수행의무 문맥은 계약 기반 매출 전환 가능성의 보조근거로 사용한다."
        },
        {
          "id": "DSO_AND_BAD_DEBT_RISK",
          "title": "DSO, receivables collection quality, allowance for doubtful accounts / expected credit loss",
          "bridge_use": "DSO 추세와 대손위험은 전북은행·광주은행의 상환가능성·회수가능성 보조 신호로 연결한다."
        }
      ],
      "decision_boundary": "Customer Contract Agent는 고객계약·수주·매출채권 회수가능성 전문 신호만 제공하며 최종 승인/부결은 Auditor/Chair가 수행한다.",
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\customer_contract\\customer_contract_agent_packet.json"
    },
    "credit_collateral": {
      "status": "ready",
      "found": true,
      "agent": "credit_collateral",
      "packet_path": "data/반도체/제주반도체/credit_collateral/credit_collateral_agent_packet.json",
      "packet_status": "READY_WITH_CREDIT_COLLATERAL_INTAKE",
      "company": "제주반도체",
      "company_dir": "jeju_semicon",
      "domain_label": "caution",
      "domain_signal": -0.35,
      "credit_collateral_score": 32.5,
      "bank_candidate_label_hint": "supplement_request_candidate",
      "capital_candidate_label_hint": "supplement_request_candidate",
      "group_candidate_label_hint": "supplement_request_candidate",
      "summary": "제주반도체 Credit & Collateral Agent는 credit_collateral_intake_manifest.json과 output_files의 source_events/amount_candidates/raw/source_map을 읽어 담보·보증·우발채무·특수관계자 evidence를 평가했습니다. domain_label=caution, domain_signal=-0.3500, reason=amount_candidates_require_exposure_validation. 이는 최종 승인/조건부 승인/유보/부결이 아니라 Auditor/Chair에 전달되는 신용보강·담보 도메인 신호입니다.",
      "key_metrics": {
        "domain_label": "caution",
        "domain_signal": -0.35,
        "credit_collateral_score": 32.5,
        "evidence_quality_score": null,
        "quality_check_label": null,
        "quality_check_score": null,
        "data_coverage": null,
        "guarantee_amount_candidate_years": null,
        "related_party_evidence_years": null,
        "missing_critical_count": 0,
        "conflict_count": 0
      },
      "key_findings": [
        "credit_collateral_intake_manifest: FOUND",
        "source_event_rows=54",
        "amount_candidate_rows=378"
      ],
      "key_risks": [
        "담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다."
      ],
      "conditions": [
        "금액 후보의 통화·단위·상대방·만기·실행여부를 수동 검증",
        "담보/약정/특수관계자 evidence의 최신 사업보고서 유지 여부 확인"
      ],
      "required_followups": [
        "담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조",
        "amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인"
      ],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Credit & Collateral Agent packet",
          "path": "data/반도체/제주반도체/credit_collateral/credit_collateral_agent_packet.json",
          "agent": "credit_collateral",
          "status": "READY_WITH_CREDIT_COLLATERAL_INTAKE"
        }
      ],
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\credit_collateral\\credit_collateral_agent_packet.json"
    },
    "facility_leasing": {
      "status": "ready",
      "found": true,
      "agent": "facility_leasing",
      "packet_path": "data/반도체/제주반도체/facility_leasing/facility_leasing_agent_packet.json",
      "packet_status": "READY_WITH_FACILITY_LEASING_INTAKE",
      "company": "제주반도체",
      "company_dir": "jeju_semicon",
      "domain_label": "positive",
      "domain_signal": 0.65,
      "facility_leasing_score": 82.5,
      "lease_recoverability_percentile": null,
      "capital_candidate_label_hint": "conditional_candidate",
      "group_candidate_label_hint": "conditional_candidate",
      "summary": "제주반도체 Facility & Leasing Agent는 최신 Facility Leasing Intake manifest와 output_files CSV/JSON을 읽어 CAPEX, PPE/유형자산, 사용권자산·리스부채, 설비주석 evidence를 평가했습니다. domain_label=positive, domain_signal=0.65입니다.",
      "key_metrics": {
        "domain_label": "positive",
        "domain_signal": 0.65,
        "facility_leasing_score": 82.5,
        "lease_recoverability_percentile": null,
        "equipment_generality_score": null,
        "data_coverage": 1.0,
        "missing_critical_count": 0
      },
      "key_findings": [
        "CAPEX metrics found for 6 rows; latest_capex_to_revenue_pct=0.23.",
        "PPE/lease asset metrics found for 84 rows.",
        "Facility note evidence events found: 144 rows."
      ],
      "key_risks": [
        "외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다."
      ],
      "conditions": [],
      "required_followups": [],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Facility & Leasing Agent packet",
          "path": "data/반도체/제주반도체/facility_leasing/facility_leasing_agent_packet.json",
          "agent": "facility_leasing",
          "status": "READY_WITH_FACILITY_LEASING_INTAKE"
        }
      ],
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\facility_leasing\\facility_leasing_agent_packet.json"
    },
    "market": {
      "bridge": "market_bridge",
      "status": "ready",
      "company_dir": "jeju_semicon",
      "company": "제주반도체",
      "field": "반도체",
      "packet_path": "data/반도체/제주반도체/market/market_agent_summary.json",
      "source_paths": {
        "summary": "data/반도체/제주반도체/market/market_agent_summary.json",
        "packet": "data/반도체/제주반도체/market/market_agent_packet.json",
        "slug_packet": "data/반도체/제주반도체/market/jeju_semicon_market_agent_packet.json",
        "normalized": "data/반도체/제주반도체/market/intake/market_normalized.json",
        "source_map": "data/반도체/제주반도체/market/intake/market_source_map.json",
        "selected": "data/반도체/제주반도체/market/market_agent_summary.json"
      },
      "metric_resolution": {
        "strategy": "market_agent_summary -> market_agent_packet -> market_normalized fallback",
        "used_normalized_fallback": true,
        "used_full_packet_fallback": true
      },
      "domain_label": "positive",
      "domain_signal": 0.37,
      "market_strength_hint": "market_supportive",
      "market_strength_hint_ko": "시장 반응 보조 긍정",
      "summary": "Market Agent 결과를 JB Business에 연결했다: label=positive, signal=0.37, 3M return=None%, peer-relative=None, SOX-relative=None.",
      "key_metrics": {
        "price_momentum_signal": 0.15,
        "relative_sector_momentum_signal": 0.18,
        "market_sensitivity_signal": 0.09,
        "lead_lag_signal": 0.05,
        "sentiment_overheating_signal": -0.1,
        "price_status": "strong_positive",
        "relative_status": "outperform",
        "sensitivity_status": "interpretable_market_sensitivity",
        "lead_lag_status": "positive_lag_response",
        "sentiment_status": "attention_limited_overheating_candidate",
        "return_3m": null,
        "return_3m_pct_display": null,
        "relative_return_vs_peer_3m": null,
        "relative_return_vs_sox_3m": null,
        "peer_rank_return_3m": null,
        "beta_semiconductor_peer_252d": null,
        "correlation_semiconductor_peer_252d": null,
        "beta_sox_252d": null,
        "correlation_sox_252d": null,
        "attention_source_status": null,
        "search_interest_status": null,
        "overheating_warning_flag": false,
        "neglected_stock_flag": false,
        "corporate_action_review_recommended": false,
        "data_coverage": 0.95,
        "missing_critical_count": 1
      },
      "conditions": [
        "Market Agent 신호는 최종 의사결정이 아니라 시장 반응 보조 신호로만 사용한다."
      ],
      "key_risks": [],
      "required_followups": [],
      "methodology_basis": [
        {
          "id": "JEGADEESH_TITMAN_MOMENTUM",
          "title": "Jegadeesh and Titman - price momentum",
          "bridge_use": "3~12개월 가격 모멘텀은 시장이 기업을 최근 어떻게 재평가했는지 보여주는 market-reaction proxy로 사용한다."
        },
        {
          "id": "MOSKOWITZ_GRINBLATT_INDUSTRY_MOMENTUM",
          "title": "Moskowitz and Grinblatt - industry momentum",
          "bridge_use": "반도체 peer basket 및 SOX 대비 상대수익률은 산업 모멘텀과 개별 종목 시장반응을 구분하는 보조 근거로 사용한다."
        },
        {
          "id": "FAMA_FRENCH_COMMON_RISK_FACTOR_PROXY",
          "title": "Fama and French - common risk factors / market model proxy",
          "bridge_use": "peer/KOSPI/KOSDAQ/SOX beta와 correlation은 시장·섹터 공통요인에 대한 민감도와 해석 가능성을 나타내는 proxy로 사용한다."
        },
        {
          "id": "HOU_INDUSTRY_INFORMATION_DIFFUSION",
          "title": "Hou - industry information diffusion and lead-lag",
          "bridge_use": "대형/시장그룹 선행수익률과 기업 후행반응의 차이는 산업 내 정보확산·lead-lag 신호로 사용한다."
        },
        {
          "id": "TETLOCK_DA_HIRSHLEIFER_TEOH_BAKER_WURGLER_ATTENTION_SENTIMENT",
          "title": "Tetlock, Da-Engelberg-Gao, Hirshleifer-Teoh, Baker-Wurgler attention/sentiment literature",
          "bridge_use": "뉴스·검색 attention source가 있을 때는 관심도 proxy로 사용하고, source가 없을 때는 not_found/zero-fill 상태를 보수적으로 표시한다. 과열/소외 proxy는 valuation 판단이 아니라 market-attention 후보 신호로만 연결한다."
        }
      ],
      "source_agent_status": "READY_WITH_MARKET_INTAKE",
      "data_gaps": [
        "가격조정 여부 미검증: corporate_action_review_recommended=true",
        "SOX 외부지수 CSV 미사용 또는 관측치 부족"
      ],
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\market\\market_agent_packet.json"
    },
    "macro": {
      "status": "ready",
      "found": true,
      "agent": "macro",
      "packet_path": "data/반도체/제주반도체/macro/jeju_semicon_macro_agent_packet.json",
      "domain_label": "neutral",
      "domain_signal": 0.48,
      "candidate_label_hint": "conditional_candidate",
      "candidate_label_hint_ko": "조건부 승인 후보",
      "macro_candidate_note": "매크로 환경은 중립으로, 다른 전문 Agent와 함께 조건부 검토 가능",
      "prompt_version": "macro_prompt_jb_v20260610",
      "key_metrics": {
        "macro_signal": "NEUTRAL",
        "score": 0.48,
        "risk_level": null,
        "confidence": 0.48,
        "coverage_ratio": 1.0,
        "semicon_cycle_summary": null,
        "market_size_flag": null,
        "macro_numeric_criteria": null,
        "company_macro_sensitivity": null,
        "sector_impact": null,
        "watch_points": [
          "원달러=1522.40: 환율/수입원가 부담",
          "BSI_전산업_전망=76.00: 경기 심리 둔화",
          "KRX_반도체_지수_수익률_1일=2.137: 반도체 사이클 우호"
        ]
      },
      "affiliate_implications": {},
      "key_risks": [
        "원달러=1522.40: 환율/수입원가 부담",
        "BSI_전산업_전망=76.00: 경기 심리 둔화"
      ],
      "conditions": [
        "다른 Specialist Agent 결과와 충돌 여부 확인"
      ],
      "required_followups": [],
      "source_refs": [
        {
          "source_type": "macro_agent_packet",
          "path": "data/반도체/제주반도체/macro/jeju_semicon_macro_agent_packet.json"
        }
      ],
      "not_final_decision": true,
      "final_decision_owner": "Auditor Step 3~4 and Chair",
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\macro\\macro_agent_packet.json"
    },
    "tech": {
      "status": "ready",
      "found": true,
      "agent": "tech",
      "packet_path": "data/반도체/제주반도체/tech/tech_agent_packet_backfilled.json",
      "bridge_input_path": "data/반도체/제주반도체/tech/tech_jb_bridge_input_backfilled.json",
      "domain_label": "caution",
      "domain_signal": -0.1206,
      "tech_specialist_score": 43.97,
      "ip_evidence_score": 43.97,
      "ip_bridge_signal": "IP_EVIDENCE_NEUTRAL",
      "citation_feature_status": "BACKFILLED_FROM_KIPRIS_PLUS",
      "citation_record_count": 95,
      "citation_coverage_ratio": 0.807692,
      "country_diversity_count": 3,
      "jb_investment_fit_signal": "caution",
      "jb_financial_holding_fit_signal": "caution",
      "investment_candidate_label_hint": "supplement_request_candidate",
      "investment_candidate_label_hint_ko": "유보·보완요청 후보",
      "group_candidate_label_hint": "supplement_request_candidate",
      "group_candidate_label_hint_ko": "유보·보완요청 후보",
      "key_metrics": {
        "ip_evidence_score": 43.97,
        "ip_bridge_signal": "IP_EVIDENCE_NEUTRAL",
        "citation_feature_status": "BACKFILLED_FROM_KIPRIS_PLUS",
        "citation_record_count": 95,
        "citation_coverage_ratio": 0.807692,
        "country_diversity_count": 3,
        "citation_score": 57.27,
        "cited_application_count": 21,
        "avg_citation_per_patent": 4.52381
      },
      "key_findings": [
        "제주반도체의 backfilled IP evidence composite score는 43.97이며 bridge_signal은 IP_EVIDENCE_NEUTRAL이다.",
        "특허 인용 영향력은 KIPRIS Plus citationInfoV3 기반으로 보강되었고 citation record 95건이 확인되었다.",
        "citation coverage ratio는 0.8077로, backfill 대상 특허 중 인용문헌 확인 범위를 보여준다.",
        "평균 인용문헌 수는 특허당 4.5238건으로 계산되었다."
      ],
      "key_risks": [
        "기술/IP 신호는 상환능력, 담보, 유동성, 밸류에이션, 공시 hard-gate 리스크를 대체하지 않는다.",
        "특허 인용 수는 기술가치 proxy일 뿐이며 권리범위, 청구항 품질, 권리상태, 사업화 단계와 함께 해석해야 한다.",
        "Tech/IP specialist signal이 보수적이므로 특허 권리상태와 사업화 자료 보강 없이는 전략투자 fit을 높게 해석하면 안 된다."
      ],
      "conditions": [
        "특허 권리상태 및 핵심 청구항 안정성 확인",
        "고객사 채택, PoC, 양산, 제품 적용처, 매출 전환 근거 확인",
        "투자조건, 희석, 회수 가능성, peer multiple과의 연결 확인"
      ],
      "required_followups": [
        "핵심 특허의 권리상태, 등록 유지 여부, 청구항 범위, 소유권/전용실시권 변동을 확인한다.",
        "고객사 채택, 양산 이력, PoC, 제품 적용처, 매출 전환 자료를 Customer Contract 및 Finance 산출물과 교차검증한다.",
        "Valuation Agent와 연계해 특허/IP 강도가 회수 가능성, peer multiple, exit scenario에 어떻게 반영되는지 확인한다.",
        "dict_keys(['customer_contract', 'finance', 'valuation', 'risk', 'facility_leasing'])"
      ],
      "data_gaps": [],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Tech-to-JB bridge input backfilled",
          "path": "data/반도체/제주반도체/tech/tech_jb_bridge_input_backfilled.json",
          "agent": "tech",
          "status": "ready"
        },
        {
          "source_type": "local_json",
          "source_name": "Tech Agent backfilled packet",
          "path": "data/반도체/제주반도체/tech/tech_agent_packet_backfilled.json",
          "agent": "tech",
          "status": "tech_agent_backfilled_packet"
        },
        {
          "source_type": "KIPRIS_PLUS_BACKFILL_DERIVED_FEATURE",
          "source_name": "kipris_plus_citation_backfilled_feature",
          "path": "data/반도체/제주반도체/tech/tech_ip_citation_features_backfilled.json",
          "agent": "tech",
          "status": "BACKFILLED_FROM_KIPRIS_PLUS"
        },
        {
          "source_type": "TECH_DERIVED_COMPOSITE",
          "source_name": "ip_evidence_composite_backfilled",
          "path": "data/반도체/제주반도체/tech/tech_ip_evidence_composite_backfilled.json",
          "agent": "tech",
          "status": null
        }
      ],
      "affiliate_implications": {
        "primary_affiliate_implications": {
          "jb_investment": {
            "fit_signal": "caution",
            "domain_signal_input": -0.1206,
            "reason": "특허/IP, KIPRIS Plus 인용 영향력, 기술 차별성, 사업화 후속확인 자료를 전략투자·벤처투자 검토의 specialist evidence로 제공한다.",
            "required_cross_checks": [
              "Customer Contract Agent: 고객사 채택, PoC, 수주, 매출 전환 근거",
              "Valuation Agent: 투자조건, 희석, peer multiple, 회수 가능성",
              "Risk Agent: 특허분쟁, 소송, 제재, 공시 hard-gate"
            ]
          },
          "jb_financial_holding": {
            "fit_signal": "caution",
            "domain_signal_input": -0.1206,
            "reason": "그룹 미래사업 후보 발굴과 계열사 공동검토에서 기술/IP 축의 전략성 판단 자료로 활용 가능하다.",
            "required_cross_checks": [
              "JB Business Agent: 그룹 전략성, 계열사 배분, 내부통제·규제 정합성",
              "Risk Agent: 평판·규제·공시 리스크"
            ]
          }
        },
        "secondary_affiliate_implications": {
          "jeonbuk_bank_gwangju_bank": {
            "fit_signal": "supplementary_evidence_only",
            "reason": "기술성은 기업여신의 보조 자료이며, 상환능력·담보·신용보강은 Finance/Credit/Risk가 판단한다."
          },
          "jb_woori_capital": {
            "fit_signal": "supplementary_evidence_only",
            "reason": "기술 적용처와 장비·공정 관련성은 보조 자료이며, 설비금융·리스 가능성은 Facility & Leasing/Finance가 판단한다."
          },
          "jb_asset_management": {
            "fit_signal": "supplementary_evidence_only",
            "reason": "기술/IP 신호는 포트폴리오 편입의 보조 thesis이며, 유동성·밸류에이션·변동성·리스크는 Liquidity/Valuation/Market/Risk가 판단한다."
          }
        }
      },
      "required_cross_agent_inputs": {
        "customer_contract": [
          "고객사 채택",
          "수주",
          "PoC",
          "매출 전환"
        ],
        "finance": [
          "성장성",
          "R&D intensity",
          "상환재원 보조 확인"
        ],
        "valuation": [
          "회수 가능성",
          "희석/overhang",
          "peer multiple"
        ],
        "risk": [
          "특허분쟁",
          "소송/제재",
          "공시 hard-gate"
        ],
        "facility_leasing": [
          "기술 적용 설비",
          "CAPEX 계획",
          "장비·공정 관련성"
        ]
      },
      "methodology_basis": [
        {
          "id": "HARHOFF_SCHERER_VOPEL_PATENT_VALUE",
          "bridge_use": "특허 인용, 패밀리, 권리 이벤트를 patent value proxy로 해석하되 단일 지표로 최종 판단하지 않는다."
        },
        {
          "id": "OECD_PATENT_QUALITY_INDICATORS",
          "bridge_use": "citation, family size, claims 등 patent quality 지표를 다차원 IP evidence로 사용한다."
        },
        {
          "id": "TESTONI_PATENT_TEXT_ACQUISITION_TECH_RELATEDNESS",
          "bridge_use": "특허 텍스트/기술 포트폴리오 유사성은 전략투자와 M&A/회수 가능성의 보조근거로만 연결한다."
        },
        {
          "id": "IFC_BPI_FRANCE_DEEP_TECH_FINANCING_STAGE_GATES",
          "bridge_use": "기술검증, PoC, 첫 상업계약, 초기 상업화, scale-up 근거는 Customer/Finance/Valuation과 교차확인한다."
        }
      ],
      "decision_boundary_note": "Tech Agent는 최종 승인/조건부 승인/유보·보완요청/부결을 결정하지 않는다. 본 산출물은 JB인베스트먼트, JB금융지주 및 타 계열사가 기술·IP·사업화 측면을 검토할 때 사용하는 specialist evidence packet이며, 최종 계열사 판단은 JB Business/JB Agent, Auditor, Chair가 수행한다.",
      "not_final_decision": true,
      "legacy_chair_dependency_used": false,
      "legacy_chair_summary_dependency_replaced_by": "tech_agent_packet_backfilled.json + tech_jb_bridge_input_backfilled.json",
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\tech\\tech_agent_packet.json"
    },
    "valuation": {
      "status": "ready",
      "agent": "valuation",
      "metric_name": "valuation_bridge",
      "company_dir": "jeju_semicon",
      "company": "제주반도체",
      "source_path": "data/반도체/제주반도체/valuation/jeju_semicon_valuation_metrics.json",
      "domain_label": "critical",
      "domain_signal": -0.35,
      "valuation_score": 49.58,
      "candidate_label_hint": "reject_candidate",
      "candidate_label_hint_ko": "부결 후보",
      "asset_management_candidate_label_hint": "reject_candidate",
      "asset_management_candidate_label_hint_ko": "부결 후보",
      "investment_candidate_label_hint": "reject_candidate",
      "investment_candidate_label_hint_ko": "부결 후보",
      "group_candidate_label_hint": "reject_candidate",
      "group_candidate_label_hint_ko": "부결 후보",
      "key_metrics": {
        "valuation_score": 49.58,
        "scorecard_label": "VALUATION_NEUTRAL",
        "scorecard_label_kr": "중립",
        "scorecard_method": "DCF+PSR+ML+Ref+Adv+Liq+Val+Dilution+FVR",
        "target_per": null,
        "target_pbr": null,
        "target_psr": null,
        "target_ev_ebitda": null,
        "peer_median_per": 81.195,
        "peer_median_pbr": null,
        "peer_median_ev_ebitda_proxy": null,
        "peer_count": 5,
        "valid_per_count": null,
        "valid_pbr_count": null,
        "valid_ev_ebitda_proxy_count": null,
        "fair_value_primary_method": "PER",
        "fair_value_low": 170801.75524412643,
        "fair_value_high": 213502.194055158,
        "fair_value_basic": null,
        "fair_value_diluted": null,
        "current_price": 102500.0,
        "current_price_position": "below_floor",
        "upside_to_floor_pct": 66.63585877475748,
        "upside_to_ceiling_pct": 108.29482346844684,
        "current_shares": 34442833.0,
        "potential_new_shares": 0.0,
        "fully_diluted_shares": null,
        "overhang_ratio_pct": null,
        "post_issuance_dilution_pct": null,
        "valuation_impact_pct": null,
        "exit_multiple_used": null,
        "exit_equity_value_via_per": null,
        "uses_ebitda_proxy": false,
        "uses_net_debt_proxy": false,
        "validation_status": "PASS_WITH_WARNINGS"
      },
      "key_findings": [
        "Valuation fair value range 산출 완료: method=PER, current_position=below_floor.",
        "현재 가격이 fair value floor 이하 또는 하단 여력 구간으로 표시되어 추가 검토 여지가 있다."
      ],
      "key_risks": [
        "valuation_domain_critical_or_reject_hint"
      ],
      "conditions": [],
      "required_followups": [],
      "data_gaps": [],
      "proxy_warnings": [],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Valuation Agent metrics",
          "path": "data/반도체/제주반도체/valuation/jeju_semicon_valuation_metrics.json",
          "agent": "valuation",
          "status": "critical"
        }
      ],
      "affiliate_implications": {
        "jb_asset_management": [
          "PER/PBR/EV_EBITDA와 fair value range는 포트폴리오 편입 가격 부담 및 비중 제한 검토의 보조 신호입니다.",
          "유동성·리스크 최종 판단은 Liquidity/Risk Agent와 Auditor가 함께 검토합니다."
        ],
        "jb_investment": [
          "희석률·overhang·exit multiple은 전략투자 회수 가능성 및 투자조건 조정의 보조 신호입니다.",
          "기술성·사업화 최종 판단은 Tech/Customer/Macro 결과와 결합해야 합니다."
        ],
        "jb_financial_group": [
          "밸류에이션 부담 또는 데이터 공백은 그룹 배분 및 공동검토 조건으로 전달됩니다."
        ]
      },
      "methodology_basis": [
        {
          "id": "PEER_MULTIPLE_RELATIVE_VALUATION",
          "title": "Peer multiple relative valuation",
          "bridge_use": "PER/PBR/EV_EBITDA proxy와 peer median을 포트폴리오 가격부담·전략투자 회수가능성 보조 신호로만 사용한다."
        },
        {
          "id": "DILUTION_OVERHANG_CHECK",
          "title": "Dilution and overhang check",
          "bridge_use": "CB/BW/유상증자/스톡옵션 잠재신주수와 overhang은 투자조건 조정·보완자료 요청 신호로 연결한다."
        },
        {
          "id": "FAIR_VALUE_RANGE_PROXY",
          "title": "Fair value range proxy",
          "bridge_use": "하단/상단 fair value range는 비중 제한·가격부담 점검용이며 최종 가격 판단이나 투자 권유로 사용하지 않는다."
        }
      ],
      "is_final_decision": false,
      "final_decision_owner": "Auditor Step 4 and Chair",
      "decision_boundary": "Valuation bridge는 JB자산운용·JB인베스트먼트·JB금융지주에 넘기는 보조 신호이며 최종 승인/부결 판단이 아니다.",
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\valuation\\valuation_agent_packet.json"
    },
    "facility": {
      "status": "ready",
      "found": true,
      "agent": "facility_leasing",
      "packet_path": "data/반도체/제주반도체/facility_leasing/facility_leasing_agent_packet.json",
      "packet_status": "READY_WITH_FACILITY_LEASING_INTAKE",
      "company": "제주반도체",
      "company_dir": "jeju_semicon",
      "domain_label": "positive",
      "domain_signal": 0.65,
      "facility_leasing_score": 82.5,
      "lease_recoverability_percentile": null,
      "capital_candidate_label_hint": "conditional_candidate",
      "group_candidate_label_hint": "conditional_candidate",
      "summary": "제주반도체 Facility & Leasing Agent는 최신 Facility Leasing Intake manifest와 output_files CSV/JSON을 읽어 CAPEX, PPE/유형자산, 사용권자산·리스부채, 설비주석 evidence를 평가했습니다. domain_label=positive, domain_signal=0.65입니다.",
      "key_metrics": {
        "domain_label": "positive",
        "domain_signal": 0.65,
        "facility_leasing_score": 82.5,
        "lease_recoverability_percentile": null,
        "equipment_generality_score": null,
        "data_coverage": 1.0,
        "missing_critical_count": 0
      },
      "key_findings": [
        "CAPEX metrics found for 6 rows; latest_capex_to_revenue_pct=0.23.",
        "PPE/lease asset metrics found for 84 rows.",
        "Facility note evidence events found: 144 rows."
      ],
      "key_risks": [
        "외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다."
      ],
      "conditions": [],
      "required_followups": [],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Facility & Leasing Agent packet",
          "path": "data/반도체/제주반도체/facility_leasing/facility_leasing_agent_packet.json",
          "agent": "facility_leasing",
          "status": "READY_WITH_FACILITY_LEASING_INTAKE"
        }
      ],
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\facility_leasing\\facility_leasing_agent_packet.json"
    },
    "leasing": {
      "status": "ready",
      "found": true,
      "agent": "facility_leasing",
      "packet_path": "data/반도체/제주반도체/facility_leasing/facility_leasing_agent_packet.json",
      "packet_status": "READY_WITH_FACILITY_LEASING_INTAKE",
      "company": "제주반도체",
      "company_dir": "jeju_semicon",
      "domain_label": "positive",
      "domain_signal": 0.65,
      "facility_leasing_score": 82.5,
      "lease_recoverability_percentile": null,
      "capital_candidate_label_hint": "conditional_candidate",
      "group_candidate_label_hint": "conditional_candidate",
      "summary": "제주반도체 Facility & Leasing Agent는 최신 Facility Leasing Intake manifest와 output_files CSV/JSON을 읽어 CAPEX, PPE/유형자산, 사용권자산·리스부채, 설비주석 evidence를 평가했습니다. domain_label=positive, domain_signal=0.65입니다.",
      "key_metrics": {
        "domain_label": "positive",
        "domain_signal": 0.65,
        "facility_leasing_score": 82.5,
        "lease_recoverability_percentile": null,
        "equipment_generality_score": null,
        "data_coverage": 1.0,
        "missing_critical_count": 0
      },
      "key_findings": [
        "CAPEX metrics found for 6 rows; latest_capex_to_revenue_pct=0.23.",
        "PPE/lease asset metrics found for 84 rows.",
        "Facility note evidence events found: 144 rows."
      ],
      "key_risks": [
        "외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다."
      ],
      "conditions": [],
      "required_followups": [],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Facility & Leasing Agent packet",
          "path": "data/반도체/제주반도체/facility_leasing/facility_leasing_agent_packet.json",
          "agent": "facility_leasing",
          "status": "READY_WITH_FACILITY_LEASING_INTAKE"
        }
      ],
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\facility_leasing\\facility_leasing_agent_packet.json"
    },
    "liquidity": {
      "status": "ready",
      "found": true,
      "agent": "liquidity",
      "packet_status": "LIQUIDITY_AGENT_READY",
      "packet_path": "data/반도체/제주반도체/liquidity/liquidity_agent_packet.json",
      "domain_label": "caution",
      "domain_signal": -0.45,
      "asset_management_liquidity_score": 27.500000000000004,
      "candidate_label_hint": "supplement_request_candidate",
      "candidate_label_hint_ko": "유보·보완요청 후보",
      "candidate_label_hint_reason": "유동성/편입한도 보완 확인 후 자산운용 판단 필요",
      "summary": "제주반도체의 Liquidity Agent 판단은 caution입니다. 20일 평균 거래대금은 4,433.8억원, 20일 참여율 기준 편입 가능 금액은 221.7억원, 유동성 소화 압력지수는 52.47입니다. Universe percentile은 확인 필요입니다.",
      "key_metrics": {
        "adv_20d_krw": 443378133095.0,
        "adv_60d_krw": 241322994892.5,
        "turnover_20d": 0.13199230882082202,
        "market_cap_krw": 3530390382500.0,
        "market": "KOSDAQ",
        "ticker": "080220",
        "shares_outstanding": null,
        "spread_proxy_20d": 0.15297637455172514,
        "position_capacity_20d_krw": 22168906654.75,
        "position_capacity_60d_krw": 12066149744.625,
        "capacity_to_market_cap_20d": 0.006279449084339329,
        "liquidity_absorption_pressure_index": 52.4747,
        "days_to_trade_1pct_market_cap_at_adv20_limit": 1.5924963903186287,
        "zero_return_ratio_1y": 0.0,
        "zero_volume_ratio_1y": 0.0,
        "liu_liquidity_measure_1y": null,
        "amihud_illiquidity_1y": 0.00019224595260254742,
        "liquidity_stress_flag": false,
        "liquidity_stress_level": "normal",
        "liquidity_composite_percentile": null,
        "liquidity_composite_rank": null
      },
      "quality_checks": {
        "intake_status_ok": true,
        "has_adv": true,
        "has_position_capacity": true,
        "has_liquidity_absorption": true,
        "has_literature_liquidity": true,
        "has_universe_rank": false,
        "trading_value_proxy_used": true
      },
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Liquidity Agent packet",
          "path": "data/반도체/제주반도체/liquidity/liquidity_agent_packet.json",
          "agent": "liquidity",
          "status": "LIQUIDITY_AGENT_READY"
        },
        {
          "source_type": "local_json",
          "source_name": "liquidity_intake_manifest",
          "path": "data/반도체/제주반도체/liquidity/intake/liquidity_intake_manifest.json",
          "agent": "liquidity"
        },
        {
          "source_type": "local_json",
          "source_name": "liquidity_raw",
          "path": "C:\\Agent_6.9\\data\\반도체\\제주반도체\\liquidity\\intake\\liquidity_raw.json",
          "agent": "liquidity"
        }
      ],
      "key_findings": [
        "Liquidity Intake와 universe rank 기반 유동성 지표가 Agent packet으로 변환되었습니다."
      ],
      "key_risks": [
        "유동성 소화 압력지수 52.47로 단기 편입 부담을 점검해야 합니다."
      ],
      "conditions": [
        "편입 비중 제한 또는 분할 편입 조건 검토"
      ],
      "required_followups": [
        "거래대금은 close × volume proxy로 계산되었으므로 공식 KRX 거래대금 컬럼 확보 시 재검증 권장"
      ],
      "data_gaps": [],
      "decision_boundary": "Liquidity Agent는 포트폴리오 편입 가능성의 유동성 조건만 해석하며 최종 승인/부결은 Auditor/Chair가 수행한다.",
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\liquidity\\liquidity_agent_packet.json"
    },
    "risk": {
      "status": "ready",
      "found": true,
      "source_agent": "risk",
      "source_mode": "risk_packet_direct_or_fuzzy_match",
      "packet_path": "data/반도체/제주반도체/risk/risk_agent_packet.json",
      "risk_agent_status": "RISK_AGENT_READY",
      "domain_label": "caution",
      "domain_signal": -0.65,
      "asset_management_risk_score": 17.5,
      "candidate_label_hint": "supplement_request_candidate",
      "candidate_label_hint_ko": "유보·보완요청 후보",
      "candidate_label_hint_reason": "Risk caution 후보: 편입 전 관리종목·공시·소송·감사의견 원문 확인 필요",
      "summary": "elevated risk evidence 24건이 확인되었습니다(litigation, restatement_correction_events, financing_overhang_events). 조건부/유보 판단에서 세부 확인이 필요합니다.",
      "key_metrics": {
        "hard_gate_count": 0,
        "elevated_count": 24,
        "watch_event_count": 72,
        "trading_halt_warning": {
          "display_name": "거래정지·관리종목·투자주의/경고/위험",
          "value": 2,
          "risk_label": "neutral",
          "risk_signal": -0.2,
          "hard_gate_count": 0,
          "elevated_count": 0,
          "missing": false,
          "interpretation": "거래정지·관리종목·투자주의/경고/위험은 포트폴리오 편입 가능성의 직접 제약 신호다."
        },
        "unfaithful_disclosure": {
          "display_name": "불성실공시",
          "value": 0,
          "risk_label": "insufficient",
          "risk_signal": 0.0,
          "hard_gate_count": 0,
          "elevated_count": 0,
          "missing": true,
          "interpretation": "불성실공시는 공시 신뢰성과 시장무결성 측면에서 자산운용 편입 제약 또는 보완검토 사유다."
        },
        "audit_opinion": {
          "display_name": "감사의견",
          "value": 14,
          "risk_label": "neutral",
          "risk_signal": -0.2,
          "hard_gate_count": 0,
          "elevated_count": 0,
          "missing": false,
          "interpretation": "감사의견은 재무보고 신뢰성의 hard-gate 성격을 가지며, 비적정·의견거절 등은 편입 부적합 신호다."
        },
        "going_concern": {
          "display_name": "계속기업 불확실성",
          "value": 9,
          "risk_label": "neutral",
          "risk_signal": -0.2,
          "hard_gate_count": 0,
          "elevated_count": 0,
          "missing": false,
          "interpretation": "계속기업 불확실성은 투자대상 존속가능성과 환매·회수 리스크 관점의 핵심 위험 신호다."
        },
        "litigation": {
          "display_name": "소송·분쟁·횡령·배임",
          "value": 11,
          "risk_label": "caution",
          "risk_signal": -0.6,
          "hard_gate_count": 0,
          "elevated_count": 6,
          "missing": false,
          "interpretation": "소송·분쟁·횡령·배임은 평판·법적 손실·거래정지 가능성과 연결되는 포트폴리오 리스크다."
        },
        "sanction": {
          "display_name": "제재·과징금·벌금",
          "value": 2,
          "risk_label": "neutral",
          "risk_signal": -0.2,
          "hard_gate_count": 0,
          "elevated_count": 0,
          "missing": false,
          "interpretation": "제재·과징금·영업정지는 규제·준법 리스크 및 포트폴리오 편입 제한 검토 대상이다."
        },
        "restatement_correction_events": {
          "display_name": "회계오류·정정공시·재무제표 재작성",
          "value": 22,
          "risk_label": "caution",
          "risk_signal": -0.6,
          "hard_gate_count": 0,
          "elevated_count": 13,
          "missing": false,
          "interpretation": "정정공시·재작성은 정보품질과 reporting credibility 저하 가능성을 나타내는 보조 리스크다."
        },
        "internal_control_weakness_events": {
          "display_name": "내부회계관리제도 실제 취약점",
          "value": 8,
          "risk_label": "neutral",
          "risk_signal": -0.2,
          "hard_gate_count": 0,
          "elevated_count": 0,
          "missing": false,
          "interpretation": "내부회계관리제도 실제 취약점은 내부통제·정보품질·재무보고 신뢰성 점검 대상이다."
        }
      },
      "metric_interpretation": {
        "trading_halt_warning": "거래정지·관리종목·투자주의/경고/위험은 포트폴리오 편입 가능성의 직접 제약 신호다.",
        "unfaithful_disclosure": "불성실공시는 공시 신뢰성과 시장무결성 측면에서 자산운용 편입 제약 또는 보완검토 사유다.",
        "audit_opinion": "감사의견은 재무보고 신뢰성의 hard-gate 성격을 가지며, 비적정·의견거절 등은 편입 부적합 신호다.",
        "going_concern": "계속기업 불확실성은 투자대상 존속가능성과 환매·회수 리스크 관점의 핵심 위험 신호다.",
        "litigation": "소송·분쟁·횡령·배임은 평판·법적 손실·거래정지 가능성과 연결되는 포트폴리오 리스크다.",
        "sanction": "제재·과징금·영업정지는 규제·준법 리스크 및 포트폴리오 편입 제한 검토 대상이다.",
        "restatement_correction_events": "정정공시·재작성은 정보품질과 reporting credibility 저하 가능성을 나타내는 보조 리스크다.",
        "internal_control_weakness_events": "내부회계관리제도 실제 취약점은 내부통제·정보품질·재무보고 신뢰성 점검 대상이다."
      },
      "representative_events": [
        {
          "metric_key": "restatement_correction_events",
          "metric_name": "회계오류·정정공시·재무제표 재작성",
          "risk_level": "elevated",
          "event_type": "disclosure_title_keyword",
          "event_scope": "issuer_direct_or_market_event",
          "title": "[기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)",
          "date": "20260521",
          "rcept_no": "20260521000378",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260521000378"
        },
        {
          "metric_key": "restatement_correction_events",
          "metric_name": "회계오류·정정공시·재무제표 재작성",
          "risk_level": "elevated",
          "event_type": "disclosure_title_keyword",
          "event_scope": "issuer_direct_or_market_event",
          "title": "[기재정정]주요사항보고서(전환사채 콜옵션행사자지정)",
          "date": "20260521",
          "rcept_no": "20260521000324",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260521000324"
        },
        {
          "metric_key": "litigation",
          "metric_name": "소송·분쟁·횡령·배임",
          "risk_level": "elevated",
          "event_type": "document_text_snippet",
          "event_scope": "document_context",
          "title": "사업보고서 (2025.12) / 소송",
          "date": "20260323",
          "rcept_no": "20260323001029",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260323001029"
        },
        {
          "metric_key": "litigation",
          "metric_name": "소송·분쟁·횡령·배임",
          "risk_level": "elevated",
          "event_type": "document_text_snippet",
          "event_scope": "document_context",
          "title": "사업보고서 (2025.12) / 분쟁",
          "date": "20260323",
          "rcept_no": "20260323001029",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260323001029"
        },
        {
          "metric_key": "litigation",
          "metric_name": "소송·분쟁·횡령·배임",
          "risk_level": "elevated",
          "event_type": "document_text_snippet",
          "event_scope": "document_context",
          "title": "사업보고서 (2025.12) / 횡령",
          "date": "20260323",
          "rcept_no": "20260323001029",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260323001029"
        },
        {
          "metric_key": "litigation",
          "metric_name": "소송·분쟁·횡령·배임",
          "risk_level": "elevated",
          "event_type": "document_text_snippet",
          "event_scope": "document_context",
          "title": "사업보고서 (2024.12) / 소송",
          "date": "20250318",
          "rcept_no": "20250318001359",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250318001359"
        },
        {
          "metric_key": "litigation",
          "metric_name": "소송·분쟁·횡령·배임",
          "risk_level": "elevated",
          "event_type": "document_text_snippet",
          "event_scope": "document_context",
          "title": "사업보고서 (2024.12) / 분쟁",
          "date": "20250318",
          "rcept_no": "20250318001359",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250318001359"
        },
        {
          "metric_key": "litigation",
          "metric_name": "소송·분쟁·횡령·배임",
          "risk_level": "elevated",
          "event_type": "document_text_snippet",
          "event_scope": "document_context",
          "title": "사업보고서 (2024.12) / 손해배상",
          "date": "20250318",
          "rcept_no": "20250318001359",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250318001359"
        },
        {
          "metric_key": "restatement_correction_events",
          "metric_name": "회계오류·정정공시·재무제표 재작성",
          "risk_level": "elevated",
          "event_type": "disclosure_title_keyword",
          "event_scope": "issuer_direct_or_market_event",
          "title": "[기재정정]매출액또는손익구조30%(대규모법인은15%)이상변동              ",
          "date": "20250314",
          "rcept_no": "20250314901627",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250314901627"
        },
        {
          "metric_key": "restatement_correction_events",
          "metric_name": "회계오류·정정공시·재무제표 재작성",
          "risk_level": "elevated",
          "event_type": "disclosure_title_keyword",
          "event_scope": "issuer_direct_or_market_event",
          "title": "[기재정정]주요사항보고서(전환사채권발행결정)",
          "date": "20250224",
          "rcept_no": "20250224003927",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250224003927"
        },
        {
          "metric_key": "restatement_correction_events",
          "metric_name": "회계오류·정정공시·재무제표 재작성",
          "risk_level": "elevated",
          "event_type": "disclosure_title_keyword",
          "event_scope": "issuer_direct_or_market_event",
          "title": "[기재정정]사업보고서 (2023.12)",
          "date": "20240328",
          "rcept_no": "20240328001541",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20240328001541"
        },
        {
          "metric_key": "restatement_correction_events",
          "metric_name": "회계오류·정정공시·재무제표 재작성",
          "risk_level": "elevated",
          "event_type": "disclosure_title_keyword",
          "event_scope": "issuer_direct_or_market_event",
          "title": "[기재정정]사업보고서 (2022.12)",
          "date": "20230329",
          "rcept_no": "20230329001377",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20230329001377"
        }
      ],
      "source_refs": [
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)",
          "date": "20260521",
          "rcept_no": "20260521000378",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260521000378"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]주요사항보고서(전환사채 콜옵션행사자지정)",
          "date": "20260521",
          "rcept_no": "20260521000324",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260521000324"
        },
        {
          "source_type": "dart_api_document",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "litigation",
          "risk_level": "elevated",
          "title": "사업보고서 (2025.12) / 소송",
          "date": "20260323",
          "rcept_no": "20260323001029",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260323001029"
        },
        {
          "source_type": "dart_api_document",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "litigation",
          "risk_level": "elevated",
          "title": "사업보고서 (2025.12) / 분쟁",
          "date": "20260323",
          "rcept_no": "20260323001029",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260323001029"
        },
        {
          "source_type": "dart_api_document",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "litigation",
          "risk_level": "elevated",
          "title": "사업보고서 (2025.12) / 횡령",
          "date": "20260323",
          "rcept_no": "20260323001029",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260323001029"
        },
        {
          "source_type": "dart_api_document",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "litigation",
          "risk_level": "elevated",
          "title": "사업보고서 (2024.12) / 소송",
          "date": "20250318",
          "rcept_no": "20250318001359",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250318001359"
        },
        {
          "source_type": "dart_api_document",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "litigation",
          "risk_level": "elevated",
          "title": "사업보고서 (2024.12) / 분쟁",
          "date": "20250318",
          "rcept_no": "20250318001359",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250318001359"
        },
        {
          "source_type": "dart_api_document",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "litigation",
          "risk_level": "elevated",
          "title": "사업보고서 (2024.12) / 손해배상",
          "date": "20250318",
          "rcept_no": "20250318001359",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250318001359"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]매출액또는손익구조30%(대규모법인은15%)이상변동              ",
          "date": "20250314",
          "rcept_no": "20250314901627",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250314901627"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]주요사항보고서(전환사채권발행결정)",
          "date": "20250224",
          "rcept_no": "20250224003927",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20250224003927"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]사업보고서 (2023.12)",
          "date": "20240328",
          "rcept_no": "20240328001541",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20240328001541"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]사업보고서 (2022.12)",
          "date": "20230329",
          "rcept_no": "20230329001377",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20230329001377"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]사업보고서 (2020.12)",
          "date": "20221111",
          "rcept_no": "20221111000681",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20221111000681"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]반기보고서 (2020.06)",
          "date": "20221111",
          "rcept_no": "20221111000666",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20221111000666"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]사업보고서 (2019.12)",
          "date": "20221111",
          "rcept_no": "20221111000655",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20221111000655"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]반기보고서 (2019.06)",
          "date": "20221111",
          "rcept_no": "20221111000636",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20221111000636"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]사업보고서 (2018.12)",
          "date": "20221111",
          "rcept_no": "20221111000630",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20221111000630"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]반기보고서 (2018.06)",
          "date": "20221111",
          "rcept_no": "20221111000616",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20221111000616"
        },
        {
          "source_type": "dart_api_list",
          "source_agent": "risk",
          "source_packet": "data/반도체/제주반도체/risk/risk_agent_packet.json",
          "metric_key": "restatement_correction_events",
          "risk_level": "elevated",
          "title": "[기재정정]감사보고서제출(2020사업연도)",
          "date": "20221104",
          "rcept_no": "20221104900533",
          "official_url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20221104900533"
        }
      ],
      "key_findings": [
        "elevated risk evidence 24건이 확인되었습니다(litigation, restatement_correction_events, financing_overhang_events). 조건부/유보 판단에서 세부 확인이 필요합니다.",
        "DART 공시 120건을 점검하고 document.xml 후보 8건을 본문 snippet 대상으로 사용했습니다.",
        "KIND/KRX source_ref 2개를 risk source map에 연결했습니다.",
        "제재 항목은 실제 제재 사건과 단순 사업보고서 섹션 제목을 구분해, 섹션 제목만 확인된 경우 watch/neutral로 처리했습니다.",
        "내부회계관리제도 항목은 비적정 등 여부가 미해당/미기재/-인 표준 확인 문구를 key_risks에서 제외하고 watch로 처리했습니다."
      ],
      "key_risks": [
        "Risk elevated: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)",
        "Risk elevated: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(전환사채 콜옵션행사자지정)",
        "Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 소송",
        "Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 분쟁",
        "Risk elevated: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 횡령",
        "[기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)",
        "[기재정정]주요사항보고서(전환사채 콜옵션행사자지정)",
        "주요사항보고서(신주인수권부사채권발행결정)",
        "주요사항보고서(전환사채권발행결정)",
        "elevated 확인: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(신주인수권부사채 콜옵션행사자지정)",
        "elevated 확인: 회계오류·정정공시·재무제표 재작성 / [기재정정]주요사항보고서(전환사채 콜옵션행사자지정)",
        "elevated 확인: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 소송"
      ],
      "conditions": [
        "elevated risk 사건별 원문 확인 후 편입 비중 제한, 관찰기간, 리밸런싱 조건 설정"
      ],
      "required_followups": [
        "직접 evidence가 없는 risk metric 확인 필요: unfaithful_disclosure",
        "KIND public page는 --fetch-kind-pages로 page snippet을 수집할 수 있습니다.",
        "KIND 동적 테이블은 --fetch-kind-dynamic 또는 --kind-dynamic-file로 행 단위 Excel/CSV 검증을 수행해야 합니다."
      ],
      "data_gaps": [
        "unfaithful_disclosure",
        "직접 evidence 미검출 또는 missing metric: 불성실공시"
      ],
      "decision_boundary": "Risk Agent는 자산운용 편입 리스크 조건만 해석하며 최종 승인/부결은 Auditor/Chair가 수행한다.",
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\risk\\risk_agent_packet.json"
    },
    "credit": {
      "status": "ready",
      "found": true,
      "agent": "credit_collateral",
      "packet_path": "data/반도체/제주반도체/credit_collateral/credit_collateral_agent_packet.json",
      "packet_status": "READY_WITH_CREDIT_COLLATERAL_INTAKE",
      "company": "제주반도체",
      "company_dir": "jeju_semicon",
      "domain_label": "caution",
      "domain_signal": -0.35,
      "credit_collateral_score": 32.5,
      "bank_candidate_label_hint": "supplement_request_candidate",
      "capital_candidate_label_hint": "supplement_request_candidate",
      "group_candidate_label_hint": "supplement_request_candidate",
      "summary": "제주반도체 Credit & Collateral Agent는 credit_collateral_intake_manifest.json과 output_files의 source_events/amount_candidates/raw/source_map을 읽어 담보·보증·우발채무·특수관계자 evidence를 평가했습니다. domain_label=caution, domain_signal=-0.3500, reason=amount_candidates_require_exposure_validation. 이는 최종 승인/조건부 승인/유보/부결이 아니라 Auditor/Chair에 전달되는 신용보강·담보 도메인 신호입니다.",
      "key_metrics": {
        "domain_label": "caution",
        "domain_signal": -0.35,
        "credit_collateral_score": 32.5,
        "evidence_quality_score": null,
        "quality_check_label": null,
        "quality_check_score": null,
        "data_coverage": null,
        "guarantee_amount_candidate_years": null,
        "related_party_evidence_years": null,
        "missing_critical_count": 0,
        "conflict_count": 0
      },
      "key_findings": [
        "credit_collateral_intake_manifest: FOUND",
        "source_event_rows=54",
        "amount_candidate_rows=378"
      ],
      "key_risks": [
        "담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다."
      ],
      "conditions": [
        "금액 후보의 통화·단위·상대방·만기·실행여부를 수동 검증",
        "담보/약정/특수관계자 evidence의 최신 사업보고서 유지 여부 확인"
      ],
      "required_followups": [
        "담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조",
        "amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인"
      ],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Credit & Collateral Agent packet",
          "path": "data/반도체/제주반도체/credit_collateral/credit_collateral_agent_packet.json",
          "agent": "credit_collateral",
          "status": "READY_WITH_CREDIT_COLLATERAL_INTAKE"
        }
      ],
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\credit_collateral\\credit_collateral_agent_packet.json"
    },
    "collateral": {
      "status": "ready",
      "found": true,
      "agent": "credit_collateral",
      "packet_path": "data/반도체/제주반도체/credit_collateral/credit_collateral_agent_packet.json",
      "packet_status": "READY_WITH_CREDIT_COLLATERAL_INTAKE",
      "company": "제주반도체",
      "company_dir": "jeju_semicon",
      "domain_label": "caution",
      "domain_signal": -0.35,
      "credit_collateral_score": 32.5,
      "bank_candidate_label_hint": "supplement_request_candidate",
      "capital_candidate_label_hint": "supplement_request_candidate",
      "group_candidate_label_hint": "supplement_request_candidate",
      "summary": "제주반도체 Credit & Collateral Agent는 credit_collateral_intake_manifest.json과 output_files의 source_events/amount_candidates/raw/source_map을 읽어 담보·보증·우발채무·특수관계자 evidence를 평가했습니다. domain_label=caution, domain_signal=-0.3500, reason=amount_candidates_require_exposure_validation. 이는 최종 승인/조건부 승인/유보/부결이 아니라 Auditor/Chair에 전달되는 신용보강·담보 도메인 신호입니다.",
      "key_metrics": {
        "domain_label": "caution",
        "domain_signal": -0.35,
        "credit_collateral_score": 32.5,
        "evidence_quality_score": null,
        "quality_check_label": null,
        "quality_check_score": null,
        "data_coverage": null,
        "guarantee_amount_candidate_years": null,
        "related_party_evidence_years": null,
        "missing_critical_count": 0,
        "conflict_count": 0
      },
      "key_findings": [
        "credit_collateral_intake_manifest: FOUND",
        "source_event_rows=54",
        "amount_candidate_rows=378"
      ],
      "key_risks": [
        "담보·우발·특수관계자 evidence는 금액 단위와 상대방 확인 전까지 확정 익스포저로 사용하지 않는다."
      ],
      "conditions": [
        "금액 후보의 통화·단위·상대방·만기·실행여부를 수동 검증",
        "담보/약정/특수관계자 evidence의 최신 사업보고서 유지 여부 확인"
      ],
      "required_followups": [
        "담보제공자산·우발채무·지급보증·특수관계자 주석의 최신 사업보고서 원문 대조",
        "amount_candidates_csv 금액 후보의 통화/단위/상대방/만기 확인"
      ],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Credit & Collateral Agent packet",
          "path": "data/반도체/제주반도체/credit_collateral/credit_collateral_agent_packet.json",
          "agent": "credit_collateral",
          "status": "READY_WITH_CREDIT_COLLATERAL_INTAKE"
        }
      ],
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\credit_collateral\\credit_collateral_agent_packet.json"
    },
    "tech_ip": {
      "status": "ready",
      "found": true,
      "agent": "tech",
      "packet_path": "data/반도체/제주반도체/tech/tech_agent_packet_backfilled.json",
      "bridge_input_path": "data/반도체/제주반도체/tech/tech_jb_bridge_input_backfilled.json",
      "domain_label": "caution",
      "domain_signal": -0.1206,
      "tech_specialist_score": 43.97,
      "ip_evidence_score": 43.97,
      "ip_bridge_signal": "IP_EVIDENCE_NEUTRAL",
      "citation_feature_status": "BACKFILLED_FROM_KIPRIS_PLUS",
      "citation_record_count": 95,
      "citation_coverage_ratio": 0.807692,
      "country_diversity_count": 3,
      "jb_investment_fit_signal": "caution",
      "jb_financial_holding_fit_signal": "caution",
      "investment_candidate_label_hint": "supplement_request_candidate",
      "investment_candidate_label_hint_ko": "유보·보완요청 후보",
      "group_candidate_label_hint": "supplement_request_candidate",
      "group_candidate_label_hint_ko": "유보·보완요청 후보",
      "key_metrics": {
        "ip_evidence_score": 43.97,
        "ip_bridge_signal": "IP_EVIDENCE_NEUTRAL",
        "citation_feature_status": "BACKFILLED_FROM_KIPRIS_PLUS",
        "citation_record_count": 95,
        "citation_coverage_ratio": 0.807692,
        "country_diversity_count": 3,
        "citation_score": 57.27,
        "cited_application_count": 21,
        "avg_citation_per_patent": 4.52381
      },
      "key_findings": [
        "제주반도체의 backfilled IP evidence composite score는 43.97이며 bridge_signal은 IP_EVIDENCE_NEUTRAL이다.",
        "특허 인용 영향력은 KIPRIS Plus citationInfoV3 기반으로 보강되었고 citation record 95건이 확인되었다.",
        "citation coverage ratio는 0.8077로, backfill 대상 특허 중 인용문헌 확인 범위를 보여준다.",
        "평균 인용문헌 수는 특허당 4.5238건으로 계산되었다."
      ],
      "key_risks": [
        "기술/IP 신호는 상환능력, 담보, 유동성, 밸류에이션, 공시 hard-gate 리스크를 대체하지 않는다.",
        "특허 인용 수는 기술가치 proxy일 뿐이며 권리범위, 청구항 품질, 권리상태, 사업화 단계와 함께 해석해야 한다.",
        "Tech/IP specialist signal이 보수적이므로 특허 권리상태와 사업화 자료 보강 없이는 전략투자 fit을 높게 해석하면 안 된다."
      ],
      "conditions": [
        "특허 권리상태 및 핵심 청구항 안정성 확인",
        "고객사 채택, PoC, 양산, 제품 적용처, 매출 전환 근거 확인",
        "투자조건, 희석, 회수 가능성, peer multiple과의 연결 확인"
      ],
      "required_followups": [
        "핵심 특허의 권리상태, 등록 유지 여부, 청구항 범위, 소유권/전용실시권 변동을 확인한다.",
        "고객사 채택, 양산 이력, PoC, 제품 적용처, 매출 전환 자료를 Customer Contract 및 Finance 산출물과 교차검증한다.",
        "Valuation Agent와 연계해 특허/IP 강도가 회수 가능성, peer multiple, exit scenario에 어떻게 반영되는지 확인한다.",
        "dict_keys(['customer_contract', 'finance', 'valuation', 'risk', 'facility_leasing'])"
      ],
      "data_gaps": [],
      "source_refs": [
        {
          "source_type": "local_json",
          "source_name": "Tech-to-JB bridge input backfilled",
          "path": "data/반도체/제주반도체/tech/tech_jb_bridge_input_backfilled.json",
          "agent": "tech",
          "status": "ready"
        },
        {
          "source_type": "local_json",
          "source_name": "Tech Agent backfilled packet",
          "path": "data/반도체/제주반도체/tech/tech_agent_packet_backfilled.json",
          "agent": "tech",
          "status": "tech_agent_backfilled_packet"
        },
        {
          "source_type": "KIPRIS_PLUS_BACKFILL_DERIVED_FEATURE",
          "source_name": "kipris_plus_citation_backfilled_feature",
          "path": "data/반도체/제주반도체/tech/tech_ip_citation_features_backfilled.json",
          "agent": "tech",
          "status": "BACKFILLED_FROM_KIPRIS_PLUS"
        },
        {
          "source_type": "TECH_DERIVED_COMPOSITE",
          "source_name": "ip_evidence_composite_backfilled",
          "path": "data/반도체/제주반도체/tech/tech_ip_evidence_composite_backfilled.json",
          "agent": "tech",
          "status": null
        }
      ],
      "affiliate_implications": {
        "primary_affiliate_implications": {
          "jb_investment": {
            "fit_signal": "caution",
            "domain_signal_input": -0.1206,
            "reason": "특허/IP, KIPRIS Plus 인용 영향력, 기술 차별성, 사업화 후속확인 자료를 전략투자·벤처투자 검토의 specialist evidence로 제공한다.",
            "required_cross_checks": [
              "Customer Contract Agent: 고객사 채택, PoC, 수주, 매출 전환 근거",
              "Valuation Agent: 투자조건, 희석, peer multiple, 회수 가능성",
              "Risk Agent: 특허분쟁, 소송, 제재, 공시 hard-gate"
            ]
          },
          "jb_financial_holding": {
            "fit_signal": "caution",
            "domain_signal_input": -0.1206,
            "reason": "그룹 미래사업 후보 발굴과 계열사 공동검토에서 기술/IP 축의 전략성 판단 자료로 활용 가능하다.",
            "required_cross_checks": [
              "JB Business Agent: 그룹 전략성, 계열사 배분, 내부통제·규제 정합성",
              "Risk Agent: 평판·규제·공시 리스크"
            ]
          }
        },
        "secondary_affiliate_implications": {
          "jeonbuk_bank_gwangju_bank": {
            "fit_signal": "supplementary_evidence_only",
            "reason": "기술성은 기업여신의 보조 자료이며, 상환능력·담보·신용보강은 Finance/Credit/Risk가 판단한다."
          },
          "jb_woori_capital": {
            "fit_signal": "supplementary_evidence_only",
            "reason": "기술 적용처와 장비·공정 관련성은 보조 자료이며, 설비금융·리스 가능성은 Facility & Leasing/Finance가 판단한다."
          },
          "jb_asset_management": {
            "fit_signal": "supplementary_evidence_only",
            "reason": "기술/IP 신호는 포트폴리오 편입의 보조 thesis이며, 유동성·밸류에이션·변동성·리스크는 Liquidity/Valuation/Market/Risk가 판단한다."
          }
        }
      },
      "required_cross_agent_inputs": {
        "customer_contract": [
          "고객사 채택",
          "수주",
          "PoC",
          "매출 전환"
        ],
        "finance": [
          "성장성",
          "R&D intensity",
          "상환재원 보조 확인"
        ],
        "valuation": [
          "회수 가능성",
          "희석/overhang",
          "peer multiple"
        ],
        "risk": [
          "특허분쟁",
          "소송/제재",
          "공시 hard-gate"
        ],
        "facility_leasing": [
          "기술 적용 설비",
          "CAPEX 계획",
          "장비·공정 관련성"
        ]
      },
      "methodology_basis": [
        {
          "id": "HARHOFF_SCHERER_VOPEL_PATENT_VALUE",
          "bridge_use": "특허 인용, 패밀리, 권리 이벤트를 patent value proxy로 해석하되 단일 지표로 최종 판단하지 않는다."
        },
        {
          "id": "OECD_PATENT_QUALITY_INDICATORS",
          "bridge_use": "citation, family size, claims 등 patent quality 지표를 다차원 IP evidence로 사용한다."
        },
        {
          "id": "TESTONI_PATENT_TEXT_ACQUISITION_TECH_RELATEDNESS",
          "bridge_use": "특허 텍스트/기술 포트폴리오 유사성은 전략투자와 M&A/회수 가능성의 보조근거로만 연결한다."
        },
        {
          "id": "IFC_BPI_FRANCE_DEEP_TECH_FINANCING_STAGE_GATES",
          "bridge_use": "기술검증, PoC, 첫 상업계약, 초기 상업화, scale-up 근거는 Customer/Finance/Valuation과 교차확인한다."
        }
      ],
      "decision_boundary_note": "Tech Agent는 최종 승인/조건부 승인/유보·보완요청/부결을 결정하지 않는다. 본 산출물은 JB인베스트먼트, JB금융지주 및 타 계열사가 기술·IP·사업화 측면을 검토할 때 사용하는 specialist evidence packet이며, 최종 계열사 판단은 JB Business/JB Agent, Auditor, Chair가 수행한다.",
      "not_final_decision": true,
      "legacy_chair_dependency_used": false,
      "legacy_chair_summary_dependency_replaced_by": "tech_agent_packet_backfilled.json + tech_jb_bridge_input_backfilled.json",
      "actual_agent_packet_ready": true,
      "actual_agent_packet_status": "ready",
      "actual_agent_packet_path": "data\\반도체\\제주반도체\\tech\\tech_agent_packet.json"
    }
  },
  "specialist_bridge_normalization_status": {
    "finance": "normalized_from:finance_bridge",
    "facility_leasing": "normalized_from:facility_leasing_bridge",
    "liquidity": "normalized_from:asset_management_liquidity_bridge",
    "risk": "normalized_from:asset_management_risk_bridge",
    "macro": "normalized_from:macro_bridge",
    "credit_collateral": "normalized_from:credit_collateral_bridge",
    "customer_contract": "normalized_from:customer_contract_bridge",
    "tech": "normalized_from:tech_bridge",
    "valuation": "normalized_from:valuation_bridge",
    "market": "normalized_from:market_bridge"
  },
  "specialist_bridge_ready_count": 10,
  "specialist_bridge_expected_count": 10,
  "specialist_bridge_all_ready": true,
  "specialist_bridge_normalized_ready_count": 10,
  "specialist_bridge_packet_matrix": {
    "finance": {
      "agent": "finance",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\finance\\제주반도체_finance_agent_packet.json",
      "packet_status": null,
      "bridge_status": "ready",
      "domain_label": "positive",
      "domain_signal": 0.91,
      "weight": 0.14,
      "source": "actual_agent_packet"
    },
    "credit_collateral": {
      "agent": "credit_collateral",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\credit_collateral\\credit_collateral_agent_packet.json",
      "packet_status": "READY_WITH_CREDIT_COLLATERAL_INTAKE",
      "bridge_status": "ready",
      "domain_label": "caution",
      "domain_signal": -0.35,
      "weight": 0.1,
      "source": "actual_agent_packet"
    },
    "facility_leasing": {
      "agent": "facility_leasing",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\facility_leasing\\facility_leasing_agent_packet.json",
      "packet_status": "READY_WITH_FACILITY_LEASING_INTAKE",
      "bridge_status": "ready",
      "domain_label": "positive",
      "domain_signal": 0.65,
      "weight": 0.1,
      "source": "actual_agent_packet"
    },
    "customer_contract": {
      "agent": "customer_contract",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\customer_contract\\customer_contract_agent_packet.json",
      "packet_status": "READY_WITH_CUSTOMER_CONTRACT_INTAKE",
      "bridge_status": "ready",
      "domain_label": "positive",
      "domain_signal": 0.57,
      "weight": 0.1,
      "source": "actual_agent_packet"
    },
    "liquidity": {
      "agent": "liquidity",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\liquidity\\liquidity_agent_packet.json",
      "packet_status": "LIQUIDITY_AGENT_READY",
      "bridge_status": "ready",
      "domain_label": "caution",
      "domain_signal": -0.45,
      "weight": 0.09,
      "source": "actual_agent_packet"
    },
    "risk": {
      "agent": "risk",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\risk\\risk_agent_packet.json",
      "packet_status": "RISK_AGENT_READY",
      "bridge_status": "ready",
      "domain_label": "caution",
      "domain_signal": -0.65,
      "weight": 0.12,
      "source": "actual_agent_packet"
    },
    "macro": {
      "agent": "macro",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\macro\\macro_agent_packet.json",
      "packet_status": null,
      "bridge_status": "ready",
      "domain_label": "neutral",
      "domain_signal": 0.48,
      "weight": 0.08,
      "source": "actual_agent_packet"
    },
    "market": {
      "agent": "market",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\market\\market_agent_packet.json",
      "packet_status": "READY_WITH_MARKET_INTAKE",
      "bridge_status": "ready",
      "domain_label": "positive",
      "domain_signal": 0.37,
      "weight": 0.08,
      "source": "actual_agent_packet"
    },
    "tech": {
      "agent": "tech",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\tech\\tech_agent_packet.json",
      "packet_status": "READY_WITH_TECH_INTAKE_LIMITED",
      "bridge_status": "ready",
      "domain_label": "caution",
      "domain_signal": -0.1206,
      "weight": 0.1,
      "source": "actual_agent_packet"
    },
    "valuation": {
      "agent": "valuation",
      "actual_agent_packet_ready": true,
      "status": "ready",
      "path": "data\\반도체\\제주반도체\\valuation\\valuation_agent_packet.json",
      "packet_status": "PASS_WITH_WARNINGS",
      "bridge_status": "ready",
      "domain_label": "critical",
      "domain_signal": -0.35,
      "weight": 0.09,
      "source": "actual_agent_packet"
    }
  },
  "specialist_bridge_actual_all_ready": true,
  "specialist_bridge_compatibility_stub_count": 0,
  "specialist_bridge_intake_found_only_count": 0,
  "specialist_bridge_missing_count": 0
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
    "Risk Agent 결과를 활용한 JB금융지주 평판 리스크 1차 연결 검증",
    "Risk Agent + JB Business 법령/API alignment 기반 규제 리스크 1차 연결 검증",
    "Finance Agent + Risk Agent 결과를 결합한 JB금융지주 재무 리스크 검증",
    "다른 Specialist Agent summary와 충돌 여부 확인",
    "DMA Reconciliation으로 넘길 data_gaps와 missing_critical_count 확인",
    "Tech Agent backfilled bridge 기반 JB인베스트먼트 기술/IP fit 및 JB금융지주 그룹전략 보조근거 검증"
  ],
  "required_inputs": [
    "jb_business_intake_bundle",
    "affiliate_policy_precheck",
    "law_policy_alignment",
    "financial_statistics_alignment",
    "group_strategy_alignment",
    "affiliate_category_fit",
    "group_reputation_risk",
    "group_regulatory_risk",
    "group_financial_risk",
    "agent_summary_file_hints",
    "tech_jb_bridge_input_backfilled",
    "tech_agent_packet_backfilled"
  ],
  "validation_rules": [
    {
      "rule_id": "GFR_CONFLICT_FINANCE_POSITIVE_BUT_GROUP_CRITICAL",
      "description": "group_financial_risk가 critical인데 Finance domain_label이 positive이면 원인 충돌을 검증한다.",
      "target": "group_financial_risk + finance_bridge",
      "failure_action": "Auditor Step 3~4에서 충돌 사유를 Chair 주요 리스크 또는 보완요청으로 전달"
    },
    {
      "rule_id": "GFR_CRITICAL_REQUIRES_SOURCE_REFS",
      "description": "재무 리스크 critical/caution 사유는 source_refs 없이 통과시키지 않는다.",
      "target": "group_financial_risk.source_refs",
      "failure_action": "source_refs 보완 전까지 insufficient 또는 보완요청 후보"
    },
    {
      "rule_id": "GFR_CORE_FINANCE_METRICS_NOT_NULL",
      "description": "debt_ratio, current_ratio, ocf_coverage, debt_due_within_1y_ratio 핵심값 결측 여부를 검증한다.",
      "target": "group_financial_risk.finance_metric_overview",
      "failure_action": "핵심 결측값이 있으면 Finance 재수집/재실행 follow-up"
    },
    {
      "rule_id": "GFR_RISK_EVENT_REQUIRES_EVENT_SOURCE",
      "description": "Risk event 기반 critical/caution이면 event_id 또는 risk_packet_path/source_ref를 확인한다.",
      "target": "group_financial_risk.representative_events",
      "failure_action": "event evidence 없으면 Risk Agent packet 재검증"
    },
    {
      "rule_id": "Chair report must include group_financial_risk when critical",
      "description": "group_financial_risk critical이면 Chair 주요 리스크 3개 안에 재무 리스크 문단을 포함한다.",
      "target": "chair_report",
      "failure_action": "Chair JB금융지주 그룹 리스크 관제 섹션 강제 삽입"
    }
  ],
  "notes": "JB Business Agent output은 Auditor Step 3의 정책·계열사 정합성 검증 재료이며 최종 승인/조건부 승인/유보·보완요청/부결 판단 그 자체가 아니다.",
  "preferred_jb_business_domain_label": "neutral",
  "preferred_jb_business_domain_signal": 0.1203,
  "preferred_signal_source": "post_bridge_domain_signal"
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
