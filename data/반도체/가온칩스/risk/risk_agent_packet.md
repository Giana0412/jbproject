# Risk Agent Packet - 가온칩스

- status: RISK_AGENT_READY
- company_dir: gaochips
- stock_code: 
- domain_label: caution
- domain_signal: -0.65
- hard_gate_count: 0
- elevated_count: 5

## Summary
elevated risk evidence 5건이 확인되었습니다(audit_opinion, litigation, restatement_correction_events, financing_overhang_events). 조건부/유보 판단에서 세부 확인이 필요합니다.

## Metric Snapshots
| metric | value | label | hard_gate | elevated | purpose |
|---|---:|---|---:|---:|---|
| 감사의견 | 12 | caution | 0 | 1 | 은행·캐피탈 여신 hard-gate 및 자산운용 편입 제한 여부를 확인하는 감사 신뢰성 지표 |
| 계속기업 불확실성 | 9 | neutral | 0 | 0 | 계속기업 관련 중요한 불확실성 존재 여부를 확인하는 존속가능성 지표 |
| 소송·분쟁·횡령·배임 | 10 | caution | 0 | 2 | 소송·분쟁·횡령·배임 등 평판·법적 손실 가능성을 확인하는 사건 지표 |
| 제재·과징금·벌금 | 2 | neutral | 0 | 0 | 제재·과징금·영업정지 등 규제·준법 리스크를 확인하는 사건 지표 |
| 불성실공시 | 0 | insufficient | 0 | 0 | 불성실공시 지정 여부를 확인하는 공시 신뢰성 지표 |
| 거래정지·관리종목·투자주의/경고/위험 | 1 | neutral | 0 | 0 | 거래정지·관리종목·투자주의/경고/위험 등 시장조치 지표 |
| 회계오류·정정공시·재무제표 재작성 | 25 | caution | 0 | 1 | 정정공시·재작성 기반 재무보고 신뢰성 및 정보품질 보조 지표 |
| 내부회계관리제도 실제 취약점 | 8 | neutral | 0 | 0 | 실제 내부회계관리제도 비적정·취약점·미비점 기반 정보품질 보조 지표 |
| CB/BW/유상증자 등 투자조건·희석 이벤트 | 14 | caution | 0 | 1 | CB/BW/유상증자 등 투자조건·희석 이벤트의 source_ref를 Valuation/JB Investment에 넘기는 지표 |

## Hard-gate Events
- 없음

## Elevated Events
- [20260319] 감사의견 / elevated / 사업보고서 (2025.12) / 내부회계관리제도
- [20260319] 소송·분쟁·횡령·배임 / elevated / 사업보고서 (2025.12) / 손해배상
- [20250814] 회계오류·정정공시·재무제표 재작성 / elevated / [기재정정]사업보고서 (2024.12)
- [20250814] 소송·분쟁·횡령·배임 / elevated / [기재정정]사업보고서 (2024.12) / 손해배상
- [20250401] CB/BW/유상증자 등 투자조건·희석 이벤트 / elevated / 주요사항보고서(전환사채권발행결정)

## Key Findings
- elevated risk evidence 5건이 확인되었습니다(audit_opinion, litigation, restatement_correction_events, financing_overhang_events). 조건부/유보 판단에서 세부 확인이 필요합니다.
- DART 공시 120건을 점검하고 document.xml 후보 8건을 본문 snippet 대상으로 사용했습니다.
- KIND/KRX source_ref 2개를 risk source map에 연결했습니다.
- 제재 항목은 실제 제재 사건과 단순 사업보고서 섹션 제목을 구분해, 섹션 제목만 확인된 경우 watch/neutral로 처리했습니다.
- 내부회계관리제도 항목은 비적정 등 여부가 미해당/미기재/-인 표준 확인 문구를 key_risks에서 제외하고 watch로 처리했습니다.
- 정정공시·재무제표 재작성 관련 정보품질 이벤트 25건을 별도 metric으로 수집했습니다. 단순 첨부/표기 정정은 watch, 재무제표·감사·주요사항보고서 핵심 조건 정정은 elevated로 분류합니다.
- 내부회계관리제도 실제 취약점 관련 이벤트 8건을 별도 metric으로 수집했습니다. 표준 확인 문구는 watch, 실제 비적정·중대한 취약점·유의적 미비점은 elevated로 분류합니다.

## Key Risks
- [기재정정]사업보고서 (2024.12)
- 주요사항보고서(전환사채권발행결정)
- 사업보고서 (2025.12) / 내부회계관리제도
- 사업보고서 (2025.12) / 손해배상
- [기재정정]사업보고서 (2024.12) / 손해배상
- elevated 확인: 감사의견 / 사업보고서 (2025.12) / 내부회계관리제도
- elevated 확인: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 손해배상
- elevated 확인: 회계오류·정정공시·재무제표 재작성 / [기재정정]사업보고서 (2024.12)
- elevated 확인: 소송·분쟁·횡령·배임 / [기재정정]사업보고서 (2024.12) / 손해배상
- elevated 확인: CB/BW/유상증자 등 투자조건·희석 이벤트 / 주요사항보고서(전환사채권발행결정)

## Condition Candidates
- elevated 사건별 source_ref 원문 확인 후 조건부 승인 또는 유보 사유로 반영할지 Auditor Step 3에서 재판정
- 정정공시·재작성 관련 항목은 재무제표 수치, 감사보고서, 주요 투자조건 변경 여부를 원문 기준으로 재검증
- CB/BW/유상증자 등은 Valuation Agent에서 희석률·전환가능주식수·오버행 영향을 계산

## Required Followups
- 직접 evidence가 없는 risk metric 확인 필요: unfaithful_disclosure
- KIND public page는 --fetch-kind-pages로 page snippet을 수집할 수 있습니다.
- KIND 동적 테이블은 --fetch-kind-dynamic 또는 --kind-dynamic-file로 행 단위 Excel/CSV 검증을 수행해야 합니다.

## Affiliate Implications
### bank
- 감사의견·계속기업 관련 신호는 은행/캐피탈 심사의 자료 신뢰성 및 상환능력 검증 우선순위를 높입니다.
- 소송·제재 사건은 보완자료 요청, 약정조건, 법무 검토의 핵심 근거입니다.
- 정정공시·내부회계 신호는 여신심사 자료 신뢰성 확인 및 추가 증빙 요청 근거입니다.

### capital
- CB/BW/유상증자 등 투자조건 이벤트는 담보·리스·회수조건 검토와 Valuation Agent 희석률 산식의 source_ref로 연결됩니다.

### asset_management
- 직접적인 계열사 제한 신호는 확인되지 않았으며, Auditor/Chair에서 타 Agent 결과와 결합해 판단합니다.

### investment
- 정정공시·내부회계 취약점 신호는 투자 전 실사에서 재무보고 신뢰성 재검증 항목으로 사용됩니다.
- 희석·오버행 이벤트는 투자조건, 전환가격, 회수전략 재검증 항목입니다.

### holding_company
- 소송·제재 사건은 JB금융지주의 평판·내부통제 관제 입력으로 사용됩니다.
