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
- JB금융지주 그룹 전략성은 JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG public disclosure source_ref와 deal_role·router·FISIS·law 결과를 1:1 매핑해 보강했다.

#### Conditions
- 계열사 배분
- 리스크 한도
- 공동검토 구조
- 추가 실사 조건
- 기업금융 연결성은 전북은행·광주은행·JB우리캐피탈 active route와 연결하고, 투자사업 연결성은 JB자산운용·JB인베스트먼트 기준으로 보존하되 Liquidity/Risk/Customer Contract summary 확인 후 Auditor가 최종 검증한다.

#### Data Gaps
- JB금융지주: required agent 'risk' summary 없음
- JB금융지주: supporting agent 'credit_collateral' summary 없음
- JB금융지주: supporting agent 'facility_leasing' summary 없음
- JB금융지주: supporting agent 'liquidity' summary 없음

## Affiliate Category Fit
- recommended_primary_affiliate: JB우리캐피탈
- route_type: primary
- routing_score: 100

### 은행 적합도
- fit_key: bank_fit
- category_score: 43
- category_status: secondary_fit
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
- 전북은행: route_type=secondary, routing_score=43, fit_status=secondary_fit, fit_confidence=medium
- 광주은행: route_type=secondary, routing_score=43, fit_status=secondary_fit, fit_confidence=medium

### 캐피탈 적합도
- fit_key: capital_fit
- category_score: 100
- category_status: primary_best_fit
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
- JB우리캐피탈: route_type=primary, routing_score=100, fit_status=primary_best_fit, fit_confidence=high

### 자산운용 적합도
- fit_key: asset_management_fit
- category_score: 0
- category_status: deferred_reference_fit_specialist_pending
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
- JB자산운용: route_type=deferred, routing_score=0, fit_status=deferred_reference_fit_specialist_pending, fit_confidence=low_until_specialist_summary

### 인베스트먼트 적합도
- fit_key: investment_fit
- category_score: 0
- category_status: deferred_reference_fit_specialist_pending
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
- JB인베스트먼트: route_type=deferred, routing_score=0, fit_status=deferred_reference_fit_specialist_pending, fit_confidence=low_until_specialist_summary

## Key Findings
- 전체 계열사 후보 6개에 대해 preliminary candidate opinion을 생성했다.
- active 라우팅 계열사 4개: JB우리캐피탈, 전북은행, 광주은행, JB금융지주
- 법령/API source_ref 10건과 JB금융그룹 공개문서 source_ref 6건을 분리해 정책 정합성 후보 근거로 연결했다.
- 법령/API detail snippet 상태: detail_snippets_available
- JB금융그룹 공개문서 본문 snippet 대상 6건을 내부통제/위험관리 확인 보조근거로 연결했다.
- 금융통계정보시스템/FISIS source_ref 385건을 업권 여력 후보 근거로 연결했다.
- FISIS statisticsInfoSearch compact sample 37건을 metric snapshot으로 정규화했다.
- JB금융지주 그룹 전략성 public disclosure source_ref 6건을 기업금융/투자사업 연결성 근거로 연결했다.
- 계열사 배분 category fit을 bank_fit/capital_fit/asset_management_fit/investment_fit 4개 축으로 정규화했다.
- 최적 담당 계열사 후보는 JB우리캐피탈로 정규화했다.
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
    "group_strategy_alignment",
    "affiliate_category_fit",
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
