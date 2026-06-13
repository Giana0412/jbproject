# Risk Agent Packet - 원익머트리얼즈

- status: RISK_AGENT_READY
- company_dir: wonik_materials
- stock_code: 
- domain_label: critical
- domain_signal: -1.0
- hard_gate_count: 1
- elevated_count: 6

## Summary
hard-gate 성격의 risk evidence 1건이 확인되었습니다(litigation). Auditor/Chair에서 부결 또는 강한 유보 사유로 재검증해야 합니다.

## Metric Snapshots
| metric | value | label | hard_gate | elevated | purpose |
|---|---:|---|---:|---:|---|
| 감사의견 | 17 | neutral | 0 | 0 | 은행·캐피탈 여신 hard-gate 및 자산운용 편입 제한 여부를 확인하는 감사 신뢰성 지표 |
| 계속기업 불확실성 | 10 | neutral | 0 | 0 | 계속기업 관련 중요한 불확실성 존재 여부를 확인하는 존속가능성 지표 |
| 소송·분쟁·횡령·배임 | 14 | critical | 1 | 4 | 소송·분쟁·횡령·배임 등 평판·법적 손실 가능성을 확인하는 사건 지표 |
| 제재·과징금·벌금 | 4 | neutral | 0 | 0 | 제재·과징금·영업정지 등 규제·준법 리스크를 확인하는 사건 지표 |
| 불성실공시 | 0 | insufficient | 0 | 0 | 불성실공시 지정 여부를 확인하는 공시 신뢰성 지표 |
| 거래정지·관리종목·투자주의/경고/위험 | 0 | insufficient | 0 | 0 | 거래정지·관리종목·투자주의/경고/위험 등 시장조치 지표 |
| 회계오류·정정공시·재무제표 재작성 | 17 | caution | 0 | 2 | 정정공시·재작성 기반 재무보고 신뢰성 및 정보품질 보조 지표 |
| 내부회계관리제도 실제 취약점 | 9 | neutral | 0 | 0 | 실제 내부회계관리제도 비적정·취약점·미비점 기반 정보품질 보조 지표 |
| CB/BW/유상증자 등 투자조건·희석 이벤트 | 12 | neutral | 0 | 0 | CB/BW/유상증자 등 투자조건·희석 이벤트의 source_ref를 Valuation/JB Investment에 넘기는 지표 |

## Hard-gate Events
- [20251106] 소송·분쟁·횡령·배임 / hard_gate / 횡령ㆍ배임혐의발생              

## Elevated Events
- [20260318] 소송·분쟁·횡령·배임 / elevated / 사업보고서 (2025.12) / 소송
- [20260318] 소송·분쟁·횡령·배임 / elevated / 사업보고서 (2025.12) / 피소
- [20260318] 소송·분쟁·횡령·배임 / elevated / 사업보고서 (2025.12) / 배임
- [20260313] 소송·분쟁·횡령·배임 / elevated / [기재정정]주주총회소집공고 / 배임
- [20240312] 회계오류·정정공시·재무제표 재작성 / elevated / [기재정정]연결재무제표기준영업(잠정)실적(공정공시)              
- [20240312] 회계오류·정정공시·재무제표 재작성 / elevated / [기재정정]매출액또는손익구조30%(대규모법인은15%)이상변동              

## Key Findings
- hard-gate 성격의 risk evidence 1건이 확인되었습니다(litigation). Auditor/Chair에서 부결 또는 강한 유보 사유로 재검증해야 합니다.
- DART 공시 120건을 점검하고 document.xml 후보 8건을 본문 snippet 대상으로 사용했습니다.
- KIND/KRX source_ref 2개를 risk source map에 연결했습니다.
- 제재 항목은 실제 제재 사건과 단순 사업보고서 섹션 제목을 구분해, 섹션 제목만 확인된 경우 watch/neutral로 처리했습니다.
- 내부회계관리제도 항목은 비적정 등 여부가 미해당/미기재/-인 표준 확인 문구를 key_risks에서 제외하고 watch로 처리했습니다.
- 정정공시·재무제표 재작성 관련 정보품질 이벤트 17건을 별도 metric으로 수집했습니다. 단순 첨부/표기 정정은 watch, 재무제표·감사·주요사항보고서 핵심 조건 정정은 elevated로 분류합니다.
- 내부회계관리제도 실제 취약점 관련 이벤트 9건을 별도 metric으로 수집했습니다. 표준 확인 문구는 watch, 실제 비적정·중대한 취약점·유의적 미비점은 elevated로 분류합니다.

## Key Risks
- 횡령ㆍ배임혐의발생              
- [기재정정]연결재무제표기준영업(잠정)실적(공정공시)              
- [기재정정]매출액또는손익구조30%(대규모법인은15%)이상변동              
- 사업보고서 (2025.12) / 소송
- 사업보고서 (2025.12) / 피소
- 사업보고서 (2025.12) / 배임
- hard-gate 확인: 소송·분쟁·횡령·배임 / 횡령ㆍ배임혐의발생              

## Condition Candidates
- hard-gate 사건별 원문 공시, 후속 정정공시, 현재 진행상태, 금액·영향 범위를 법무/준법 검토로 확인
- elevated 사건별 source_ref 원문 확인 후 조건부 승인 또는 유보 사유로 반영할지 Auditor Step 3에서 재판정
- 정정공시·재작성 관련 항목은 재무제표 수치, 감사보고서, 주요 투자조건 변경 여부를 원문 기준으로 재검증
- CB/BW/유상증자 등은 Valuation Agent에서 희석률·전환가능주식수·오버행 영향을 계산

## Required Followups
- 직접 evidence가 없는 risk metric 확인 필요: unfaithful_disclosure, trading_halt_warning
- KIND public page는 --fetch-kind-pages로 page snippet을 수집할 수 있습니다.
- KIND 동적 테이블은 --fetch-kind-dynamic 또는 --kind-dynamic-file로 행 단위 Excel/CSV 검증을 수행해야 합니다.
- critical label의 원인이 된 hard-gate 사건 원문과 후속 공시를 Auditor/Chair에서 재검증

## Affiliate Implications
### bank
- hard-gate 사건이 있으면 기업여신 취급 전 법무·준법·상환재원 재검증이 필요합니다.
- 소송·제재 사건은 보완자료 요청, 약정조건, 법무 검토의 핵심 근거입니다.
- 정정공시·내부회계 신호는 여신심사 자료 신뢰성 확인 및 추가 증빙 요청 근거입니다.

### capital
- 직접적인 계열사 제한 신호는 확인되지 않았으며, Auditor/Chair에서 타 Agent 결과와 결합해 판단합니다.

### asset_management
- hard-gate 사건은 포트폴리오 편입 제외 또는 한도 축소 검토 사유입니다.

### investment
- 정정공시·내부회계 취약점 신호는 투자 전 실사에서 재무보고 신뢰성 재검증 항목으로 사용됩니다.

### holding_company
- 그룹 평판·규제 리스크 관점에서 공동검토 및 사후관리 조건이 필요합니다.
- 소송·제재 사건은 JB금융지주의 평판·내부통제 관제 입력으로 사용됩니다.
