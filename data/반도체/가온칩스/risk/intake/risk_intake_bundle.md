# Risk Intake Bundle - 가온칩스

- status: RISK_INTAKE_READY
- intake_version: risk_intake_v1.20_internal_control_no_weakness_guard
- company_dir: gaochips
- stock_code: 399720
- collection_window: 20210101 ~ 20260612
- domain_label_preview: caution
- domain_signal_preview: -0.65

## Source Location 판단
### 감사의견 / `audit_opinion`
- source_family: DART 감사보고서 / 연결감사보고서 / 사업보고서
  - OpenDART list.json에서 report_nm에 '감사보고서', '연결감사보고서', '사업보고서'가 포함된 공시
  - OpenDART document.xml 원문 내 '감사의견', '감사인의 의견', '독립된 감사인의 감사보고서' 주변 본문
  - 사업보고서 본문 내 감사인의 감사의견, 내부회계관리제도 관련 단락
### 계속기업 불확실성 / `going_concern`
- source_family: DART 감사보고서 / 사업보고서
  - 감사보고서 본문 내 '계속기업', '계속기업 관련 중요한 불확실성', '중요한 불확실성' 단락
  - 사업보고서 재무제표 주석 중 계속기업 가정 또는 유동성 위험 관련 주석
### 소송·분쟁 / `litigation`
- source_family: DART 사업보고서 / 주요사항보고서 / 수시공시
  - 사업보고서 주석 및 본문 내 '우발부채와 약정사항', '소송', '분쟁', '피소', '우발채무' 단락
  - DART 공시목록 report_nm 중 '소송', '분쟁', '손해배상', '횡령', '배임' 관련 공시
### 제재·과징금·벌금 / `sanction`
- source_family: DART 사업보고서 / 수시공시 / KRX 공시
  - 사업보고서 본문 내 '제재현황', '제재', '과징금', '벌금', '행정처분' 단락
  - DART 공시목록 report_nm 중 '제재', '과징금', '벌금', '행정처분', '불성실공시법인지정' 관련 공시
### 불성실공시 / `unfaithful_disclosure`
- source_family: KRX/KIND 불성실공시법인 지정 / DART·KIND 공시
  - KIND 공시/시장조치 페이지의 '불성실공시법인지정' 관련 게시물
  - DART list.json 전체 공시목록 report_nm 중 '불성실공시법인지정' 또는 '공시불이행/공시번복/공시변경' 관련 항목
### 거래정지·관리종목·투자주의/경고/위험 / `trading_halt_warning`
- source_family: KRX/KIND 시장조치 / finance warning CSV
  - KIND 투자주의/경고/위험종목 화면: https://kind.krx.co.kr/investwarn/investattentwarnrisky.do?method=investattentwarnriskyMain
  - KIND/KRX 시장조치 화면의 관리종목 지정, 매매거래정지 및 재개, 상장폐지 관련 게시물
  - 프로젝트 로컬 data/_global_common/warning_data.csv 또는 사용자가 지정한 warning CSV
### 회계오류·정정공시·재무제표 재작성 / `restatement_correction_events`
- source_family: DART 정정공시 / 정기보고서 정정 / 감사보고서 정정 / 주요사항보고서 정정
  - OpenDART list.json에서 report_nm에 '[기재정정]', '[첨부정정]', '정정신고', '재무제표 정정', '사업보고서 정정', '감사보고서 정정'이 포함된 공시
  - 정기보고서·감사보고서·재무제표·주요사항보고서 핵심 조건이 정정된 경우 해당 공시 제목과 document.xml 본문
  - 전환사채권 발행결정, 신주인수권부사채권 발행결정, 유상증자 결정 등 투자조건 공시가 정정된 경우 정정공시 제목 및 본문
### 내부회계관리제도 실제 취약점 / `internal_control_weakness_events`
- source_family: DART 감사보고서 / 사업보고서 / 내부회계관리제도 운영실태보고서
  - OpenDART list.json에서 report_nm에 '사업보고서', '감사보고서제출', '내부회계관리제도 운영실태보고서'가 포함된 공시
  - OpenDART document.xml 원문 내 '내부회계관리제도', '내부통제', '중대한 취약점', '유의적 미비점', '비적정' 주변 본문
  - 감사보고서·사업보고서의 내부회계관리제도 감사(검토)의견, 운영실태보고서, 내부통제 취약점 관련 단락
### CB/BW/유상증자 등 투자조건·희석 이벤트 / `financing_overhang_events`
- source_family: DART 주요사항보고서
  - DART list.json report_nm 중 '전환사채권 발행결정', '신주인수권부사채권 발행결정', '유상증자 결정', '주식매수선택권부여'
  - 주식의 총수 현황은 Valuation Agent가 희석률 산식에 활용하므로 Risk Intake는 이벤트 존재와 source_ref를 저장한다.

## Metric Snapshots
### audit_opinion
- value: 12 events_or_snippets
- missing: False
- risk_label: caution
- interpretation: elevated_risk_evidence_found
- matched_keywords: 감사의견, 내부회계관리제도, 적정의견
### going_concern
- value: 9 events_or_snippets
- missing: False
- risk_label: neutral
- interpretation: watch_keyword_or_source_ref_found
- matched_keywords: 계속기업, 유동성 위험, 중요한 불확실성
### litigation
- value: 10 events_or_snippets
- missing: False
- risk_label: caution
- interpretation: elevated_risk_evidence_found
- matched_keywords: 소송, 손해배상, 우발부채, 우발채무, 피소
### sanction
- value: 2 events_or_snippets
- missing: False
- risk_label: neutral
- interpretation: watch_keyword_or_source_ref_found
- matched_keywords: 제재
### unfaithful_disclosure
- value: 0 events_or_snippets
- missing: True
- risk_label: insufficient
- interpretation: no_direct_evidence_in_collected_sources
### trading_halt_warning
- value: 1 events_or_snippets
- missing: False
- risk_label: neutral
- interpretation: watch_keyword_or_source_ref_found
- matched_keywords: 거래정지, 매매거래정지
### restatement_correction_events
- value: 25 events_or_snippets
- missing: False
- risk_label: caution
- interpretation: elevated_risk_evidence_found
- matched_keywords: 기재정정, 재작성, 정정 전, 정정 후, 정정신고
### internal_control_weakness_events
- value: 8 events_or_snippets
- missing: False
- risk_label: neutral
- interpretation: watch_keyword_or_source_ref_found
- matched_keywords: 내부통제, 내부회계관리제도, 내부회계관리제도 운영실태보고서
### financing_overhang_events
- value: 14 events_or_snippets
- missing: False
- risk_label: caution
- interpretation: elevated_risk_evidence_found
- matched_keywords: 신주인수권부사채, 유상증자, 전환가액, 전환사채, 제3자배정, 주식매수선택권, 행사가액

## Quality Checks
- overall_collection_pipeline: 정상
- dart_corp_code_mapping: 정상
- dart_disclosure_list_collection: 정상
- dart_document_text_extraction: 정상
- risk_source_ref_collection: 정상
- restatement_correction_event_collection: 정상_정보품질_정정공시_evidence_확인
- internal_control_weakness_event_collection: 정상_내부회계_실제취약점_evidence_확인
- unfaithful_disclosure_direct_evidence: 정상_직접_evidence_미검출
- trading_halt_warning_direct_evidence: 직접_evidence_확인
- kind_dynamic_table_collection: 미실행
- sanction_actual_case_filter: 정상_섹션제목은_watch_처리
- audit_internal_control_standard_phrase_filter: 정상_표준문구는_watch_처리
- regular_disclosure_noise_filter: 정상_정기공시_단어내부오탐_watch처리
- hard_gate_precision_filter: 정상_기술적거래정지_확정사건분리

## Key Findings
- elevated risk evidence 5건이 확인되었습니다(audit_opinion, litigation, restatement_correction_events, financing_overhang_events). 조건부/유보 판단에서 세부 확인이 필요합니다.
- DART 공시 120건을 점검하고 document.xml 후보 8건을 본문 snippet 대상으로 사용했습니다.
- KIND/KRX source_ref 2개를 risk source map에 연결했습니다.
- 제재 항목은 실제 제재 사건과 단순 사업보고서 섹션 제목을 구분해, 섹션 제목만 확인된 경우 watch/neutral로 처리했습니다.
- 내부회계관리제도 항목은 비적정 등 여부가 미해당/미기재/-인 표준 확인 문구를 key_risks에서 제외하고 watch로 처리했습니다.
- 정정공시·재무제표 재작성 관련 정보품질 이벤트 25건을 별도 metric으로 수집했습니다. 단순 첨부/표기 정정은 watch, 재무제표·감사·주요사항보고서 핵심 조건 정정은 elevated로 분류합니다.
- 내부회계관리제도 실제 취약점 관련 이벤트 8건을 별도 metric으로 수집했습니다. 표준 확인 문구는 watch, 실제 비적정·중대한 취약점·유의적 미비점은 elevated로 분류합니다.

## Data Gaps / Followups
- 직접 evidence가 없는 risk metric 확인 필요: unfaithful_disclosure
- KIND public page는 --fetch-kind-pages로 page snippet을 수집할 수 있습니다.
- KIND 동적 테이블은 --fetch-kind-dynamic 또는 --kind-dynamic-file로 행 단위 Excel/CSV 검증을 수행해야 합니다.
