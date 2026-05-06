# 네패스 Tech Agent Full Appendix

- **생성 시각:** 2026-05-06T07:07:23
- **Tech 의견:** 매수
- **Tech Agent 원점수:** 35.00/100
- **Tech-to-Value Bridge:** 73.00/100 / 사업화 추적형 (`COMMERCIALIZATION_WATCH`)
- **운영 원칙:** 이 긴 부록은 Tech Agent 산출물입니다. First Auditor는 Tech Agent의 claim/evidence를 검증하고, Chair는 `tech_chair_summary.json`의 compact summary만 요약합니다.

## 1. Excel-frame / KIPRIS / Tech ML 풀버전

#### A. Excel-frame 기반 기술 항목 요약
| 대분류 | 항목 | 정량화 | 핵심 근거 | 등급 | 비고 |
|---|---|---|---|---|---|
| 대표 기술 | 대표 기술 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 핵심 제품/서비스 | 핵심 제품/서비스 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 고객 구매 이유 | 고객 구매 이유 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 경쟁 우위/대체가능성 | 경쟁 우위/대체가능성 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 활용 및 확장 산업 | 활용 및 확장 산업 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 진입 부담/장벽 | 진입 부담/장벽 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| R&D 강도 | R&D 강도 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |

#### B. 사업화 연결 체크
| 연결 항목 | 상태 | 점수 | 직접 근거 | 간접 근거 | 확인 제한 |
|---|---|---:|---:|---:|---:|
| 고객 채택 | 직접 근거 | 88.00/100 | 7건 | 19건 | 0건 |
| 양산 | 직접 근거 | 88.00/100 | 16건 | 63건 | 0건 |
| 매출 전환 | 직접 근거 | 88.00/100 | 7건 | 21건 | 0건 |
| FCF/현금흐름 | 간접 근거 | 42.00/100 | 0건 | 1건 | 0건 |

#### C. Tech/IP Strength Index + NMF Topic Modeling
| 항목 | 값 | 해석 |
|---|---:|---|
| Tech/IP Strength Index | 52.00/100 | 특허 등록률·존속성·최근성·IPC/CPC 다양성·핵심기술 키워드 밀도 점수를 통합한 IP 강도 지표 |
| Reference Universe Percentile | 50.00% | reference universe 안에서의 상대적 기술/IP 위치 |
| Patent Momentum Score | 36.05/100 | 최근 특허 활동과 기술 포트폴리오 지속성 |

| 원천 신호 | 값 |
|---|---:|
| 정규화 특허 텍스트 레코드 | 2,378건 |
| 회사 출원인/권리자 매칭 | 828건 |
| 등록 특허 | 477건 |
| 존속 가능 특허 | 517건 |
| 최근 5년 특허 | 122건 |
| IPC/CPC 다양성 | 102개 |
| H01L 등 핵심 IPC 특허 | 12건 |
| 핵심기술 키워드 매칭 | 1,652회 |

| Topic | 비중/점수 | 대표 키워드 |
|---|---:|---|
| Topic 4: 패키지 / 재배선 / 전기적으로 / 도전성 | 0.931 |  |
| Topic 1: 패키지 / 자재 / 패키지를 / 패키지의 | 0.038 |  |
| Topic 2: 조성물 / 솔더 / 도전성 / 박리액 | 0.014 |  |

#### D. Reference Universe / Peer ML 보정
| 항목 | 값 | 해석 |
|---|---:|---|
| Peer-adjusted Bridge Score | 80.53/100 | peer percentile 기반 Tech-to-Value Bridge 보정 점수 |
| Peer Composite Percentile | 72.05% | reference universe 내 상대 위치 |
| Peer-adjusted Grade | 사업화 추적형 (`COMMERCIALIZATION_WATCH`) | 사업화·기술·peer 위치를 함께 반영한 판정 |
| Cluster | 반도체 후공정/패키징 cluster | company-level KMeans peer group |

- **활용 방식:** Reference Universe KMeans, Cosine Similarity, UMAP 2D Peer Map, Peer Percentile 결과는 Chair에서 긴 표로 반복하지 않고 Tech Agent 부록에 보관합니다.

#### E. Technology Differentiation Score
| 항목 | 값 | 해석 |
|---|---:|---|
| Technology Differentiation Score | 57.59/100 | peer 대비 특허/IP 포트폴리오 차별성 |
| Reference Percentile | 50.00% | 분석 universe 안에서의 상대 차별화 위치 |
| Grade | 보통 차별화형 (`MODERATE_DIFFERENTIATION`) | 차별화 판정 |
| Nearest Tech Peer | 엘티씨 | cosine=0.4257, distance=0.5743 |
| Dominant NMF Topic | 패키지 / 재배선 / 전기적으로 / 도전성 | topic weight=0.9311 |

| 구성 요소 | 값 |
|---|---:|
| Peer uniqueness | 확인 제한 |
| Topic distinctiveness | 확인 제한 |
| IPC specialization | 확인 제한 |
| Keyword uniqueness | 확인 제한 |

- **고유 기술어 / 차별화 키워드:** 재배선, 패키지 재배선, 전기적 연결, 재배치, 재배선 패키지, 실런트, 리드 실런트, 재배선 구조체, 산변성, 패키지 제조방법, 산변성 공중합체, 전극 리드

#### F. Patent Momentum Score + Tech-to-Value Evidence Confidence
| 항목 | 값 | 해석 |
|---|---:|---|
| Patent Momentum Score | 52.64/100 | 최근 특허 활동과 IP 포트폴리오 지속성 |
| Momentum Grade | WATCH_MOMENTUM | 최근성 판정 |
| Evidence Confidence | 78.80/100 | 고객 채택·양산·매출·FCF 연결 근거의 직접성 |
| Confidence Grade | EVIDENCE_STRONG | 근거 직접성 판정 |

| 연결 항목 | 상태 | 점수 | 직접 | 간접 | 확인 제한 |
|---|---|---:|---:|---:|---:|
| 고객 채택 | 직접 근거 | 88.00/100 | 7건 | 19건 | 0건 |
| 양산 | 직접 근거 | 88.00/100 | 16건 | 63건 | 0건 |
| 매출 전환 | 직접 근거 | 88.00/100 | 7건 | 21건 | 0건 |
| FCF/현금흐름 | 간접 근거 | 42.00/100 | 0건 | 1건 | 0건 |

- **보수화 원칙:** DART/IR/공시/재무 CSV 직접 수치만 강한 근거로 인정하고, agent_output·생성 보고서·2차 산출물은 감점합니다.

## 2. Chair 전달용 요약 파일
| 파일 | 경로 |
|---|---|
| chair_summary_json | `data/반도체/네패스/tech/tech_chair_summary.json` |
| chair_summary_md | `data/반도체/네패스/tech/nepes_tech_chair_summary.md` |
| tech_deep_dive_md | `data/반도체/네패스/tech/nepes_tech_deep_dive.md` |

## 3. 상세 산출물 위치
| 구분 | 경로 |
|---|---|
| chair_packet_json | `data/반도체/네패스/tech/tech.json` |
| chair_summary_json | `data/반도체/네패스/tech/tech_chair_summary.json` |
| chair_summary_md | `data/반도체/네패스/tech/nepes_tech_chair_summary.md` |
| evidence_harvest_json | `data/반도체/네패스/tech/nepes_tech_evidence_harvest.json` |
| evidence_harvest_md | `data/반도체/네패스/tech/nepes_tech_evidence_harvest.md` |
| formula_catalog_json | `data/반도체/네패스/tech/nepes_tech_formula_rules.json` |
| formula_catalog_md | `data/반도체/네패스/tech/nepes_tech_formula_rules.md` |
| packet_json | `data/반도체/네패스/tech/nepes_tech_agent_packet.json` |
| patent_csv | `data/반도체/네패스/tech/nepes_tech_patent_normalized.csv` |
| patent_json | `data/반도체/네패스/tech/nepes_tech_patent_evidence.json` |
| patent_md | `data/반도체/네패스/tech/nepes_tech_patent_evidence.md` |
| report_md | `data/반도체/네패스/tech/nepes_tech_high_quality_report.md` |
| tech_deep_dive_md | `data/반도체/네패스/tech/nepes_tech_deep_dive.md` |
| tech_to_value_json | `data/반도체/네패스/tech/nepes_tech_to_value_inputs.json` |
