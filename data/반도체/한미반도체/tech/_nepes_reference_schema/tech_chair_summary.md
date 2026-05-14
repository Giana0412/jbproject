# 네패스 Tech Chair Compact Summary

## 1. Chair 반영용 핵심 판단
- **의견:** 매수
- **Tech-to-Value:** base 72.00/100 / 사업화 추적형(COMMERCIALIZATION_WATCH)
- **Peer-adjusted:** 80.53/100 / 사업화 추적형(COMMERCIALIZATION_WATCH)
- **IP Evidence Composite:** 46.17/100 / IP 근거 중립형(IP_EVIDENCE_NEUTRAL)
- **ML 우선 반영:** Technology Differentiation Score + Tech-to-Value Evidence Confidence + IP Evidence Composite Score
- **해석:** 차별화 점수는 peer 대비 기술/IP 포트폴리오의 구별성을, Evidence Confidence는 고객 채택·양산·매출·FCF 연결 근거의 직접성을, IP Evidence Composite는 등록·존속 안정성, 청구항 방어력, 인용 영향력, 해외 패밀리 확장성을 종합해 Chair 요약에 반영합니다.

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

## 3. 선택 ML/IP 요약
| ML/IP 신호 | 값 | Chair 해석 |
|---|---:|---|
| Technology Differentiation Score | 57.59/100 / 50.00%ile | peer 대비 기술/IP 포트폴리오 차별성 |
| Evidence Confidence | 79.70/100 | 고객 채택·양산·매출·FCF 근거의 직접성 |
| Patent Momentum | 52.64/100 | 최근 특허 활동의 현재성·지속성 |
| IP Legal Stability | 70.47/100 | 등록률·존속률·소멸/거절/취하 비중 기반 권리 안정성 |
| IP Claim Defense | 29.09/100 | 청구항 수·독립항 수·수집 커버리지 기반 특허 방어력 |
| IP Citation Impact | 확인 제한 | 피인용·외부인용 기반 기술 영향력/시장 참조 가치 |
| IP Global Extension | 55.00/100 | 해외 패밀리·PCT/WO·미국/일본/유럽/중국 확장성 |
| IP Evidence Composite | 46.17/100 | 법적 안정성·청구항·인용·패밀리 특허를 통합한 종합 IP 근거 점수 |
| IP Evidence Bridge Signal | IP_EVIDENCE_NEUTRAL / 0.00점 | Tech-to-Value Bridge 보수적 보정 신호 |
| Peer-adjusted Bridge | 80.53/100 | Reference Universe, KMeans, Cosine Similarity, UMAP, Peer Percentile 기반 보정 |

## 4. KIPRIS/IP 정량 신호
| 원천 신호 | 값 |
|---|---:|
| 정규화 특허 텍스트 레코드 | 8,602건 |
| 회사 출원인/권리자 매칭 | 7,733건 |
| 등록 특허 | 4,588건 |
| 존속 가능 특허 | 4,981건 |
| 최근 5년 특허 | 382건 |
| IPC/CPC 다양성 | 126개 |
| H01L 등 핵심 IPC 특허 | 36건 |
| KIPRIS 등록률(추정) | 73.81% |
| 등록특허 중 존속률(추정) | 77.74% |
| 소멸·거절·취하 등 부정 처분 비중(추정) | 37.86% |
| 권리자 정보 반영률 | 100.00% |
| 초록/도면 반영률 | 100.00% / 96.43% |
| 청구항 수집 커버리지 | 0.00% |
| 수집 청구항 / 독립항(추정) | 0항 / 0항 |
| 특허당 평균 청구항 / 독립항 비중 | 확인 제한 / 확인 제한 |
| 피인용 총합 / 외부 피인용 | 확인 제한 / 확인 제한 |
| 외부 피인용률 | 확인 제한 |
| 해외 패밀리 보유율 | 100.00% |
| PCT/WO / US / JP / EP / CN | 확인 제한 / 확인 제한 / 확인 제한 / 확인 제한 / 확인 제한 |

## 5. IP Evidence Composite 세부 구성
| 구성 요소 | Weight | Score | Contribution | Status |
|---|---:|---:|---:|---|
| 등록·존속 안정성 | 0.25 | 70.47/100 | 17.62점 | OK |
| 청구항 방어 범위 | 0.3 | 29.09/100 | 8.73점 | OK |
| 인용 기반 기술 영향력 | 0.25 | 35.29/100 | 8.82점 | OK |
| 해외 패밀리 기반 글로벌 확장성 | 0.2 | 55.00/100 | 11.00점 | OK |

## 6. 사업화 연결 체크
| 연결 항목 | 상태 | 점수 | 직접 | 간접 | 확인 제한 |
|---|---|---:|---:|---:|---:|
| 고객 채택 | 직접 근거 | 88.00/100 | 8건 | 12건 | 0건 |
| 양산 | 직접 근거 | 88.00/100 | 17건 | 63건 | 0건 |
| 매출 전환 | 직접 근거 | 88.00/100 | 9건 | 16건 | 0건 |
| FCF/현금흐름 | 간접 근거 | 46.50/100 | 0건 | 2건 | 0건 |

## 7. Chair 반영 원칙
- Chair 최종 보고서에는 Tech 상세 표 전체를 붙이지 않고 compact summary만 반영합니다.
- 상세 Excel-frame/ML 표는 Tech Agent 산출물과 부록 파일에서 확인합니다.
- 기술 우위가 확인되어도 고객 채택·양산·매출 전환·FCF 직접 근거가 약하면 보수적으로 반영합니다.
- IP Evidence Composite Score는 직접 매출 근거가 아니라 특허 포트폴리오의 질적 보조 신호로만 사용합니다.

<!-- IP_EVIDENCE_COMPOSITE_START -->

#### IP Evidence Composite Score

KIPRIS 기반 IP Feature 4종을 통합해 특허 포트폴리오의 질적 근거를 평가했습니다. 이 점수는 특허 수량이 아니라 등록·존속 안정성, 청구항 방어 범위, 인용 기반 기술 영향력, 해외 패밀리 확장성을 종합한 Tech-to-Value Bridge 보조 지표입니다.

- IP Evidence Composite Score: **46.17 / 100**
- Data Coverage Rate: **1.0**
- Bridge Signal: **IP_EVIDENCE_NEUTRAL**
- Bridge Adjustment Points: **0.0**

| Component | 의미 | Weight | Score | Contribution | Status |
|---|---|---:|---:|---:|---|
| legal_stability | 등록·존속 안정성 | 0.25 | 70.47 | 17.62 | OK |
| claim_defense | 청구항 방어 범위 | 0.3 | 29.09 | 8.73 | OK |
| citation_influence | 인용 기반 기술 영향력 | 0.25 | 35.29 | 8.82 | OK |
| global_extension | 해외 패밀리 기반 글로벌 확장성 | 0.2 | 55.0 | 11.0 | OK |

해석:
- 법적 안정성과 청구항 방어력은 IP 포트폴리오의 방어력을 보여줍니다.
- 인용 영향력과 글로벌 패밀리 확장성은 시장 내 참조 가치와 해외 권리 확장성을 보여줍니다.
- 본 지표는 직접적인 매출·수주 증거가 아니므로, 사업화·고객 채택·양산·FCF 개선 근거와 함께 해석해야 합니다.

<!-- IP_EVIDENCE_COMPOSITE_END -->

<!-- IP_EVIDENCE_BRIDGE_ADJUSTMENT_START -->
## IP Evidence Composite → Tech-to-Value Bridge 반영

- 의미: KIPRIS 기반 IP Evidence Composite를 Tech-to-Value Bridge 최종 점수 산식에 정식 반영합니다.
- 산식: final_bridge_score_after_ip_evidence = peer_adjusted_bridge_score_before_ip_evidence + ip_evidence_composite_adjustment_points

- IP Evidence Composite Score: 53.56
- IP Evidence Bridge Signal: IP_EVIDENCE_NEUTRAL
- IP Evidence Adjustment Points: 0.0
- Peer-adjusted Score Before IP Evidence: 80.53
- Final Bridge Score After IP Evidence: 80.53
- Source: `C:/Agent_6.8/data/반도체/네패스/tech/tech_ip_evidence_composite.json`

해석:
- 네패스처럼 IP Evidence 조정값이 0.0이면 최종 점수 변화가 없는 것이 정상입니다.
- 다른 기업에서 +1.0, +2.0, -1.0이 나오면 이 구간에서 Tech-to-Value Bridge 최종 점수가 자동 조정됩니다.
<!-- IP_EVIDENCE_BRIDGE_ADJUSTMENT_END -->

<!-- INVESTOR_TECH_SCORE_START -->

## 개인투자자용 최종 Tech Scorecard

- **Final Investor Tech Score:** 75.95/100
- **등급/신호:** B+ / 사업화 근거 우수
- **해석:** 개인투자자 관점에서 기술 근거와 전환 가능성이 비교적 설득력 있습니다.
- **산식:** `0.35*Tech-to-Value + 0.20*Evidence Confidence + 0.15*IP Evidence + 0.15*Differentiation + 0.10*Patent Momentum + 0.05*Excel-frame`

| 구성요소 | 점수 | 비중 | 해석 |
|---|---:|---:|---|
| Tech-to-Value Bridge | 80.53/100 | 35% | 기술이 고객·양산·매출로 이어질 가능성 |
| Evidence Confidence | 100.00/100 | 20% | 근거-주장 연결의 신뢰도 |
| IP Evidence Composite | 46.17/100 | 15% | 법적 안정성·청구항·인용·패밀리 종합 |
| Technology Differentiation | 79.19/100 | 15% | peer 대비 기술 차별성 |
| Patent Momentum | 50.00/100 | 10% | 최근 특허/IP 활동성 |
| Excel-frame Evidence | 79.19/100 | 5% | 템플릿 기반 정량·정성 근거 충실도 |

### 핵심 근거 카드

| 구분 | 제목 | 값 | 근거 | 투자자 관점 의미 |
|---|---|---:|---|---|
| 고객 구매 이유 | IR: Investment Highlights / 제품 경쟁력 / 고객사 채택 배경 / 고객 효익 설명 슬라이드 / 양산 적용 사례 제품 홍보 ... | 1, 2, 3 | 1) IR 2) 제품 홍보 자료 3) 인터뷰 기사 | 엑셀 프레임 기반 기술 포지션을 점수와 별개로 확인할 수 있는 근거입니다. |
| 경쟁 우위 요소/대체가능성 | 사업보고서: 시장 경쟁상황 / 진입장벽 / 기술 경쟁력 / 주요 원재료·공정 우위 / 위험요인 / 신규 경쟁사 언급 특허: 등록특허 수 / 핵심... | 정성 근거 중심 | 사업보고서 / 특허 / 기사 | 엑셀 프레임 기반 기술 포지션을 점수와 별개로 확인할 수 있는 근거입니다. |
| 기술 경쟁력 종합 판단 | 내부 종합 로직: ① 기술 독창성 ② 양산성 ③ 고객 채택도 ④ 수익성 기여 ⑤ 확장성 ⑥ 진입장벽 ⑦ 투자 지속성 점수화 후 총점 산출 | 1, 7, 5 | 내부 종합 | 엑셀 프레임 기반 기술 포지션을 점수와 별개로 확인할 수 있는 근거입니다. |
| 신규 산업 진입 시 추가 인증/개발 부담 | 사업보고서: 신규시장 진입 계획 / 개발 일정 / 품질 요구 / 고객 승인 절차 / 시험평가 / 리스크 요인 규제자료: 산업별 필수 인증 / 시... | 정성 근거 중심 | 사업보고서 / 규제자료 / 기사 | 엑셀 프레임 기반 기술 포지션을 점수와 별개로 확인할 수 있는 근거입니다. |
| 대표 기술 | 사업보고서: 사업의 내용 → 주요 제품 및 서비스 / 연구개발활동 / 생산공정·기술설명 / 원재료 및 전구체 설명 / 신규사업 내용 기업 홈페이... | 정성 근거 중심 | 사업 보고서, 기업 홈페이지, 특허 사이트 | 엑셀 프레임 기반 기술 포지션을 점수와 별개로 확인할 수 있는 근거입니다. |
| 핵심 제품/서비스 | 사업보고서: 사업부문별 매출 / 제품별 매출 / 주요 제품 매출 비중 / 수출 비중 / 사업부별 실적 홈페이지: 제품 포트폴리오 / 제품 카테고... | 정성 근거 중심 | 사업 보고서 - 매출 구성 홈페이지 매출구성 IR 발표자료 | 엑셀 프레임 기반 기술 포지션을 점수와 별개로 확인할 수 있는 근거입니다. |
| 현재 활용 산업 + 확장 산업 | 사업보고서: 사업의 내용 → 주요 수요처 / 전방산업 / 응용처 / 고객 산업 / 신규 적용처 / 중장기 성장전략 / 시장전망 / 신규사업 계획 | 정성 근거 중심 | 사업 보고서 | 엑셀 프레임 기반 기술 포지션을 점수와 별개로 확인할 수 있는 근거입니다. |
| Tech-to-Value | 최종 기술가치 전환 점수 | 80.53/100 | Peer-adjusted Bridge와 IP Evidence Composite 조정을 반영한 최종 전환 점수입니다. 현재 값: 80.53/100. | 기술이 매출·양산·고객 채택으로 이어질 가능성을 보는 핵심 축입니다. |
| IP Evidence | IP Evidence Composite | 46.17/100 | 현재 Composite Score는 46.17/100입니다. | 특허 수 자체보다 방어력·영향력·글로벌 확장성까지 같이 보는 축입니다. |
| Differentiation | 기술 차별화 점수 | 79.19/100 | 현재 기술 차별화 점수는 79.19/100입니다. | 비슷한 반도체 peer 안에서 얼마나 차별적인지 판단하는 축입니다. |

### 데이터 품질 메모

- Excel-frame 행 수: 8개
- 숫자 근거 포함 행 수: 8개
- Fallback/추정 구성요소: technology_differentiation_score, patent_momentum_score, evidence_confidence_score

<!-- INVESTOR_TECH_SCORE_END -->
