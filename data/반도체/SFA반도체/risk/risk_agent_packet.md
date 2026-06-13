# Risk Agent Packet - SFA반도체

- status: RISK_AGENT_READY
- company_dir: sfa_semicon
- stock_code: 
- domain_label: caution
- domain_signal: -0.65
- hard_gate_count: 0
- elevated_count: 8

## Summary
elevated risk evidence 8건이 확인되었습니다(litigation, trading_halt_warning, restatement_correction_events). 조건부/유보 판단에서 세부 확인이 필요합니다.

## Metric Snapshots
| metric | value | label | hard_gate | elevated | purpose |
|---|---:|---|---:|---:|---|
| 감사의견 | 15 | neutral | 0 | 0 | 은행·캐피탈 여신 hard-gate 및 자산운용 편입 제한 여부를 확인하는 감사 신뢰성 지표 |
| 계속기업 불확실성 | 10 | neutral | 0 | 0 | 계속기업 관련 중요한 불확실성 존재 여부를 확인하는 존속가능성 지표 |
| 소송·분쟁·횡령·배임 | 6 | caution | 0 | 2 | 소송·분쟁·횡령·배임 등 평판·법적 손실 가능성을 확인하는 사건 지표 |
| 제재·과징금·벌금 | 2 | neutral | 0 | 0 | 제재·과징금·영업정지 등 규제·준법 리스크를 확인하는 사건 지표 |
| 불성실공시 | 0 | insufficient | 0 | 0 | 불성실공시 지정 여부를 확인하는 공시 신뢰성 지표 |
| 거래정지·관리종목·투자주의/경고/위험 | 5 | caution | 0 | 3 | 거래정지·관리종목·투자주의/경고/위험 등 시장조치 지표 |
| 회계오류·정정공시·재무제표 재작성 | 19 | caution | 0 | 3 | 정정공시·재작성 기반 재무보고 신뢰성 및 정보품질 보조 지표 |
| 내부회계관리제도 실제 취약점 | 8 | neutral | 0 | 0 | 실제 내부회계관리제도 비적정·취약점·미비점 기반 정보품질 보조 지표 |
| CB/BW/유상증자 등 투자조건·희석 이벤트 | 16 | neutral | 0 | 0 | CB/BW/유상증자 등 투자조건·희석 이벤트의 source_ref를 Valuation/JB Investment에 넘기는 지표 |

## Hard-gate Events
- 없음

## Elevated Events
- [20260323] 소송·분쟁·횡령·배임 / elevated / 사업보고서 (2025.12) / 소송
- [20250321] 소송·분쟁·횡령·배임 / elevated / 사업보고서 (2024.12) / 소송
- [20241209] 거래정지·관리종목·투자주의/경고/위험 / elevated / 해외증권시장주권등상장폐지(종속회사의주요경영사항)              
- [20241122] 회계오류·정정공시·재무제표 재작성 / elevated / [기재정정]해외증권시장주권등상장폐지결정(종속회사의주요경영사항)              
- [20241122] 거래정지·관리종목·투자주의/경고/위험 / elevated / [기재정정]해외증권시장주권등상장폐지결정(종속회사의주요경영사항)              
- [20240822] 거래정지·관리종목·투자주의/경고/위험 / elevated / 해외증권시장주권등상장폐지결정(종속회사의주요경영사항)              
- [20220524] 회계오류·정정공시·재무제표 재작성 / elevated / [기재정정]분기보고서 (2022.03)
- [20220314] 회계오류·정정공시·재무제표 재작성 / elevated / [첨부정정]감사보고서제출

## Key Findings
- elevated risk evidence 8건이 확인되었습니다(litigation, trading_halt_warning, restatement_correction_events). 조건부/유보 판단에서 세부 확인이 필요합니다.
- DART 공시 115건을 점검하고 document.xml 후보 8건을 본문 snippet 대상으로 사용했습니다.
- KIND/KRX source_ref 2개를 risk source map에 연결했습니다.
- 제재 항목은 실제 제재 사건과 단순 사업보고서 섹션 제목을 구분해, 섹션 제목만 확인된 경우 watch/neutral로 처리했습니다.
- 내부회계관리제도 항목은 비적정 등 여부가 미해당/미기재/-인 표준 확인 문구를 key_risks에서 제외하고 watch로 처리했습니다.
- 정정공시·재무제표 재작성 관련 정보품질 이벤트 19건을 별도 metric으로 수집했습니다. 단순 첨부/표기 정정은 watch, 재무제표·감사·주요사항보고서 핵심 조건 정정은 elevated로 분류합니다.
- 내부회계관리제도 실제 취약점 관련 이벤트 8건을 별도 metric으로 수집했습니다. 표준 확인 문구는 watch, 실제 비적정·중대한 취약점·유의적 미비점은 elevated로 분류합니다.

## Key Risks
- 해외증권시장주권등상장폐지(종속회사의주요경영사항)              
- [기재정정]해외증권시장주권등상장폐지결정(종속회사의주요경영사항)              
- 해외증권시장주권등상장폐지결정(종속회사의주요경영사항)              
- [기재정정]분기보고서 (2022.03)
- elevated 확인: 소송·분쟁·횡령·배임 / 사업보고서 (2025.12) / 소송
- elevated 확인: 소송·분쟁·횡령·배임 / 사업보고서 (2024.12) / 소송
- elevated 확인: 거래정지·관리종목·투자주의/경고/위험 / 해외증권시장주권등상장폐지(종속회사의주요경영사항)              
- elevated 확인: 회계오류·정정공시·재무제표 재작성 / [기재정정]해외증권시장주권등상장폐지결정(종속회사의주요경영사항)              
- elevated 확인: 거래정지·관리종목·투자주의/경고/위험 / [기재정정]해외증권시장주권등상장폐지결정(종속회사의주요경영사항)              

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
- 소송·제재 사건은 보완자료 요청, 약정조건, 법무 검토의 핵심 근거입니다.
- 정정공시·내부회계 신호는 여신심사 자료 신뢰성 확인 및 추가 증빙 요청 근거입니다.

### capital
- 직접적인 계열사 제한 신호는 확인되지 않았으며, Auditor/Chair에서 타 Agent 결과와 결합해 판단합니다.

### asset_management
- 시장조치·불성실공시 신호는 유동성, 환매 가능성, 편입 가능성 검토에 직접 연결됩니다.

### investment
- 정정공시·내부회계 취약점 신호는 투자 전 실사에서 재무보고 신뢰성 재검증 항목으로 사용됩니다.

### holding_company
- 소송·제재 사건은 JB금융지주의 평판·내부통제 관제 입력으로 사용됩니다.
