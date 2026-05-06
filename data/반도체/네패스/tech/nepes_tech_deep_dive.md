# 네패스 Tech Deep-Dive Appendix

이 파일은 Chair 최종 보고서에 길게 삽입하지 않고, Tech Agent 상세 산출물로 별도 보관합니다.

## 1. Chair Compact Summary
# 네패스 Tech Chair Compact Summary

## 1. Chair 반영용 핵심 판단
- **의견:** 매수
- **Tech-to-Value:** base 73.00/100 / 사업화 추적형(COMMERCIALIZATION_WATCH)
- **Peer-adjusted:** 80.53/100 / 사업화 추적형(COMMERCIALIZATION_WATCH)
- **ML 우선 반영:** Technology Differentiation Score + Tech-to-Value Evidence Confidence
- **해석:** 차별화 점수는 peer 대비 기술/IP 포트폴리오의 구별성을, Evidence Confidence는 고객 채택·양산·매출·FCF 연결 근거의 직접성을 보수적으로 확인하므로 Chair 요약에 가장 적합합니다.

## 2. Excel-frame 핵심 요약
| 대분류 | 항목 | 정량화 | 근거 | 등급 | 비고 |
|---|---|---|---|---|---|
| 대표 기술 | 대표 기술 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 핵심 제품/서비스 | 핵심 제품/서비스 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 고객 구매 이유 | 고객 구매 이유 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 경쟁 우위/대체가능성 | 경쟁 우위/대체가능성 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 활용 및 확장 산업 | 활용 및 확장 산업 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 진입 부담/장벽 | 진입 부담/장벽 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| R&D 강도 | R&D 강도 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |

## 3. 선택 ML 요약
| ML 신호 | 값 | Chair 해석 |
|---|---:|---|
| Technology Differentiation Score | 57.59/100 / 50.00%ile | peer 대비 기술/IP 포트폴리오 차별성 |
| Evidence Confidence | 78.80/100 | 고객 채택·양산·매출·FCF 근거의 직접성 |
| Patent Momentum | 52.64/100 | 최근 특허 활동의 현재성·지속성 |
| Peer-adjusted Bridge | 80.53/100 | Reference Universe, KMeans, Cosine Similarity, UMAP, Peer Percentile 기반 보정 |

## 4. KIPRIS/IP 정량 신호
| 원천 신호 | 값 |
|---|---:|
| 정규화 특허 텍스트 레코드 | 2,378건 |
| 회사 출원인/권리자 매칭 | 828건 |
| 등록 특허 | 477건 |
| 존속 가능 특허 | 517건 |
| 최근 5년 특허 | 122건 |
| IPC/CPC 다양성 | 102개 |
| H01L 등 핵심 IPC 특허 | 12건 |

## 5. 사업화 연결 체크
| 연결 항목 | 상태 | 점수 | 직접 | 간접 | 확인 제한 |
|---|---|---:|---:|---:|---:|
| 고객 채택 | 직접 근거 | 88.00/100 | 7건 | 19건 | 0건 |
| 양산 | 직접 근거 | 88.00/100 | 16건 | 63건 | 0건 |
| 매출 전환 | 직접 근거 | 88.00/100 | 7건 | 21건 | 0건 |
| FCF/현금흐름 | 간접 근거 | 42.00/100 | 0건 | 1건 | 0건 |

## 6. Chair 반영 원칙
- Chair 최종 보고서에는 Tech 상세 표 전체를 붙이지 않고 compact summary만 반영합니다.
- 상세 Excel-frame/ML 표는 Tech Agent 산출물과 부록 파일에서 확인합니다.
- 기술 우위가 확인되어도 고객 채택·양산·매출 전환·FCF 직접 근거가 약하면 보수적으로 반영합니다.


## 2. 원천 상세 파일 위치
| 구분 | 경로 |
|---|---|
| report_md | `data/반도체/네패스/tech/nepes_tech_high_quality_report.md` |
| packet_json | `data/반도체/네패스/tech/nepes_tech_agent_packet.json` |
| chair_packet_json | `data/반도체/네패스/tech/tech.json` |
| tech_to_value_json | `data/반도체/네패스/tech/nepes_tech_to_value_inputs.json` |
| formula_catalog_json | `data/반도체/네패스/tech/nepes_tech_formula_rules.json` |
| formula_catalog_md | `data/반도체/네패스/tech/nepes_tech_formula_rules.md` |
| evidence_harvest_json | `data/반도체/네패스/tech/nepes_tech_evidence_harvest.json` |
| evidence_harvest_md | `data/반도체/네패스/tech/nepes_tech_evidence_harvest.md` |
| patent_json | `data/반도체/네패스/tech/nepes_tech_patent_evidence.json` |
| patent_md | `data/반도체/네패스/tech/nepes_tech_patent_evidence.md` |
| patent_csv | `data/반도체/네패스/tech/nepes_tech_patent_normalized.csv` |

## 3. 운영 원칙
- Tech의 상세 Excel-frame, KIPRIS/IP, Peer ML, NMF, Differentiation, Momentum, Evidence Confidence는 Tech Agent 쪽에서 산출합니다.
- First Auditor는 Tech Agent가 Chair에 넘긴 claim/evidence를 검증합니다.
- Chair는 상세 부록을 반복 삽입하지 않고, 요약·충돌·최종 판단만 수행합니다.
