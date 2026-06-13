# JB Group Strategy Results

- client_version: jb_group_strategy_client_v1.1_public_disclosure_text_extraction
- generated_at: 2026-06-10T21:55:06
- status: GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY
- company_dir: wonik_materials
- company: 원익머트리얼즈
- field: 반도체

## JB금융지주 전략성 매핑
- alignment_status: source_ref_available
- group_strategy: 반도체·딥테크 딜을 JB금융지주가 group_coordinator로 관제하고, 실행 계열사는 기업금융/설비금융/자산운용/전략투자 렌즈로 배분한다.
- enterprise_finance_linkage: {'status': 'mapped_active', 'connection': '은행 기업여신, 지역·중소기업 금융지원, 설비금융·리스·기업금융을 반도체·딥테크 딜의 기업금융 실행 축으로 연결', 'affiliates': [{'affiliate': '전북은행', 'route_type': 'primary', 'matched_roles': ['R1_BANK_CREDIT_SCREENING', 'R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE'], 'business_scope': '은행 기업여신, 운전자금, 시설자금, 거래관계 기반 중소·중견기업 금융지원'}, {'affiliate': '광주은행', 'route_type': 'primary', 'matched_roles': ['R1_BANK_CREDIT_SCREENING', 'R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE'], 'business_scope': '은행 기업여신, 지역·중소·중견기업 금융지원, 거래관계 기반 기업금융'}, {'affiliate': 'JB우리캐피탈', 'route_type': 'secondary', 'matched_roles': ['R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE'], 'business_scope': '설비금융, 리스, 장비금융, 캐피탈성 기업금융, 구조화금융 검토'}], 'required_specialist_agents': ['finance', 'credit_collateral', 'facility_leasing', 'customer_contract', 'risk']}
- investment_business_linkage: {'status': 'mapped_active', 'connection': '자산운용 포트폴리오 편입과 전략투자 후보 검토를 반도체·딥테크 투자사업 축으로 연결', 'affiliates': [{'affiliate': 'JB자산운용', 'route_type': 'secondary', 'matched_roles': [], 'business_scope': '상장자산 포트폴리오 편입, 펀드 운용, 유동성·변동성·환매 리스크 관리'}, {'affiliate': 'JB인베스트먼트', 'route_type': 'secondary', 'matched_roles': [], 'business_scope': '벤처·전략투자, 신기술·신성장 사업 발굴, 투자 후 모니터링'}], 'required_specialist_agents': ['liquidity', 'valuation', 'customer_contract', 'tech', 'risk', 'market']}

## Official source refs
- JB금융그룹 Investor Relations / 계열사 사업 방향: https://www.jbfg.com/ko/ir/overview.do
- JB금융그룹 공시자료 / DART 연계 공시: https://www.jbfg.com/ko/ir/disclosure/dart.do
- JB금융그룹 사업보고서 / 영업보고서: https://www.jbfg.com/ko/ir/disclosure/businessReport.do
- JB금융그룹 지배구조 공시: https://www.jbfg.com/ko/governance/disclosure.do
- JB금융그룹 ESG 보고서: https://www.jbfg.com/ko/esg/report.do
- JB금융그룹 ESG 정책 및 가이드라인: https://www.jbfg.com/ko/esg/guideline.do

## Public disclosure text extraction
- extraction_status: SOURCE_REF_ONLY_OR_NO_MATCHING_SNIPPETS
- fetch_pages: False
- fetch_documents: False
- target_count: 6
- snippet_target_count: 0
- detail_source_ref_count: 6
- JB금융그룹 Investor Relations / 계열사 사업 방향: fetch_status=skipped, extraction_level=source_ref_only, page_snippets=0, document_links=0
- JB금융그룹 공시자료 / DART 연계 공시: fetch_status=skipped, extraction_level=source_ref_only, page_snippets=0, document_links=0
- JB금융그룹 사업보고서 / 영업보고서: fetch_status=skipped, extraction_level=source_ref_only, page_snippets=0, document_links=0
- JB금융그룹 지배구조 공시: fetch_status=skipped, extraction_level=source_ref_only, page_snippets=0, document_links=0
- JB금융그룹 ESG 보고서: fetch_status=skipped, extraction_level=source_ref_only, page_snippets=0, document_links=0
- JB금융그룹 ESG 정책 및 가이드라인: fetch_status=skipped, extraction_level=source_ref_only, page_snippets=0, document_links=0

## Data gaps / followups
- JB금융그룹 공개문서 source_ref는 있으나 내부통제·위험관리 문장 단위 snippet 추출이 충분하지 않다.
