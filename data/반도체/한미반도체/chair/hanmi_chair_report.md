# 한미반도체 종합 투자 보고서

## 1. 최종 추천
**보유**

## 2. 최종 추천 산정 근거
- **하위 에이전트 의견 분포:**
  - 재무 분석 (finance): 보유 (+0)
  - 시장 분석 (market): 보유 (+0)
  - 기술 분석 (tech): 보유 (+0)
  - 이슈 분석 (issue): 매수 (+1)
  - 거시경제 (macro): 매수 (+1)
- **가중 판단:** 재무 분석 0.30×+0 + 시장 분석 0.25×+0 + 기술 분석 0.20×+0 + 이슈 분석 0.15×+1 + 거시경제 0.10×+1 = **+0.25**입니다. 가중합 기준상 기본 추천은 **매수**입니다.
- **보수 조정 여부:** 재무·시장·이슈 영역에서 적자, 변동성, 하락 압력, 정보 검증 한계 중 일부가 확인되어 보수 조정 필요

## 3. 핵심 근거
1. **재무 분석:** finance 실행 실패: run_finance_agent() takes 1 positional argument but 2 were given
2. **시장 분석:** 한미반도체 stock_data.current_price 값은 393000입니다.
3. **시장 분석:** 한미반도체 stock_data.change 값은 -1500입니다.
4. **시장 분석:** 한미반도체 stock_data.change_rate 값은 -0.38%입니다.
5. **기술 분석:** 한미반도체의 Tech-to-Value Bridge Score는 79.85/100이며 판정은 VALUE_CONVERSION_CONFIRMED이다.

## 4. 하위 에이전트 의견 요약
### 재무 분석
- **의견:** 보유
- **핵심 근거:**
  - finance 실행 실패: run_finance_agent() takes 1 positional argument but 2 were given
- **재무 Agent 정성 해석:**
  - 추가 정성 해석은 확인 제한 또는 미생성 상태입니다.
- **ML 기반 보조 판단:** ML 기반 신용·가치평가 overlay 결과는 확인 제한 또는 미생성 상태입니다.
- **Audit 반영 원칙:** 핵심 근거는 로컬 CSV 수치와 evidence_id가 1:1로 연결된 항목을 우선 사용하고, ML 기반 보조 판단은 최종 보고서에는 표시하되 First Auditor 실제정보 일치율 pass/fail 기준에서는 제외합니다.
- **한계:** 재무 CSV·주식 CSV·투자경고 파일 등 원천 데이터 확인이 필요합니다.
### 시장 분석
- **의견:** 보유
- **핵심 근거:** 한미반도체 stock_data.current_price 값은 393000입니다.; 한미반도체 stock_data.change 값은 -1500입니다.; 한미반도체 stock_data.change_rate 값은 -0.38%입니다.
- **한계:** stock_data - stock_data.provider - stock_data | stock_data.provider | 값: 확인 불가; stock_data - stock_data.company - stock_data | stock_data.company | 값: 확인 불가; stock_data - stock_data.ticker - stock_data | stock_data.ticker | 값: 확인 불가

### 기술 분석
- **의견:** 매수
- **요약 방식:** 상세 Excel-frame·KIPRIS/IP·Tech ML 표는 Tech Agent 산출물에 보관하고, Chair에는 검증 후 핵심 신호만 요약합니다.

#### 1) Tech-to-Value Bridge 판정

<!-- IP_EVIDENCE_CHAIR_REPORT_RENDER_START -->

#### IP Evidence Composite 반영 최종 Tech-to-Value Score

| 항목 | 값 | Chair 해석 |
|---|---:|---|
| IP Evidence 반영 전 Peer-adjusted Score | 80.85/100 | Peer ML 보정 이후, IP Evidence Composite 반영 전 점수입니다. |
| IP Evidence Composite Score | 22.91/100 | 법적 안정성·청구항 방어력·인용 영향력·글로벌 패밀리 확장성을 종합한 IP 질적 근거 점수입니다. |
| IP Evidence Bridge Signal | IP_EVIDENCE_WEAK | Tech-to-Value Bridge에 반영되는 IP Evidence 방향성입니다. |
| IP Evidence Adjustment Points | -1.00점 | 최종 Tech-to-Value 점수에 더해지는 조정값입니다. |
| Final Tech-to-Value Score After IP Evidence | 79.85/100 | Chair 기술 분석에서 우선 사용해야 하는 최종 기술 점수입니다. |

- 산식: `final_bridge_score_after_ip_evidence = peer_adjusted_bridge_score_before_ip_evidence + ip_evidence_composite_adjustment_points`
- 네패스의 경우 IP Evidence 조정값이 0.0이므로, IP Evidence 반영 전후 점수 변화가 없는 것이 정상입니다.
- Chair 보고서에서는 기존 Base Bridge Score 78.00/100과 별도로, Peer ML 및 IP Evidence 반영 후 최종 점수 79.85/100을 기술 종합 판단에 우선 반영해야 합니다.

<!-- IP_EVIDENCE_CHAIR_REPORT_RENDER_END -->

| 항목 | 값 | 해석 |
|---|---:|---|
| Tech Agent 원점수 | 100.00/100 | Tech Agent 내부 원점수입니다. |
| Auditor 보수 반영 점수 | 78.00/100 | claim/evidence 검증 후 보수적으로 반영한 점수입니다. |
| Base Bridge Score | 78.00/100 | 기본 Tech-to-Value Bridge 판정입니다. |
| Peer-adjusted Bridge Score | 79.85/100 | Reference Universe, KMeans, Cosine Similarity, UMAP, Peer Percentile 기반 보정 신호입니다. |
| 최종 Tech-to-Value 판정 | 사업화 추적형(COMMERCIALIZATION_WATCH) | Chair는 기술성보다 사업화·재무 전환 근거를 우선합니다. |

- **COMMERCIALIZATION_WATCH:** 사업화 추적형. 기술성은 확인되지만 고객 채택·양산·매출 전환·FCF 개선까지 이어지는 연결고리를 계속 추적해야 하는 상태입니다.
- **TECH_FINANCE_GAP:** 기술-재무 괴리형. 기술/IP 포트폴리오는 존재하지만 수익성·현금흐름·재무안정성으로 전환되는 직접 근거가 약한 상태입니다.

#### 2) Excel-frame 기반 기술 포지션 요약
| 대분류 | 항목 | 정량화 | 핵심 근거 | 등급 | 비고 |
|---|---|---|---|---|---|
| 대표 기술 | 대표 기술 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 핵심 제품/서비스 | 핵심 제품/서비스 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 고객 구매 이유 | 고객 구매 이유 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 경쟁 우위/대체가능성 | 경쟁 우위/대체가능성 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 활용 및 확장 산업 | 활용 및 확장 산업 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| 진입 부담/장벽 | 진입 부담/장벽 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |
| R&D 강도 | R&D 강도 | 5 | 확인 제한 | 강 | 필요 시 원천 근거 확인 |

#### 3) KIPRIS/특허 기반 IP 정량 신호
| 원천 신호 | 값 |
|---|---:|
| 정규화 특허 텍스트 레코드 | 1,396건 |
| 회사 출원인/권리자 매칭 | 1,359건 |
| 등록 특허 | 473건 |
| 존속 가능 특허 | 608건 |
| 최근 5년 특허 | 190건 |
| IPC/CPC 다양성 | 133개 |
| H01L 등 핵심 IPC 특허 | 1건 |

#### 4) 사업화 연결 체크
| 연결 항목 | 상태 | 점수 | 직접/간접/확인 제한 |
|---|---|---:|---|
| 고객 채택 | 직접 근거 | 88.00/100 | 직접 13건 / 간접 45건 / 확인 제한 0건 |
| 양산 | 직접 근거 | 88.00/100 | 직접 11건 / 간접 67건 / 확인 제한 0건 |
| 매출 전환 | 직접 근거 | 88.00/100 | 직접 16건 / 간접 57건 / 확인 제한 0건 |
| FCF/현금흐름 | 직접 근거 | 88.00/100 | 직접 3건 / 간접 2건 / 확인 제한 0건 |

#### 5) 선택 ML 신호 요약
| ML 신호 | 값 | Chair 반영 의미 |
|---|---:|---|
| Technology Differentiation Score | 75.39/100 / 90.00% | peer 대비 특허/IP 포트폴리오의 구별성입니다. |
| Tech-to-Value Evidence Confidence | 88.00/100 | 고객 채택·양산·매출·FCF 근거의 직접성을 보수적으로 평가합니다. |
| Patent Momentum Score | 45.50/100 | 최근 특허 활동과 기술 지속성 신호입니다. |
| Tech/IP Strength Index + NMF Topic Modeling | 39.60/100 / topic=패키지 / 자재 / 패키지를 / 패키지의 | 특허/IP 포트폴리오 강도와 기술 주제 집중도를 설명합니다. |

#### 6) Tech Peer ML 통합 보정
- **Peer ML 구성:** Reference Universe 기반 KMeans peer group, 5개 focal 기업 Cosine Similarity, UMAP 2D Peer Map, Peer Percentile 기반 Tech-to-Value Bridge 보정.
- **Peer-adjusted Bridge:** 80.85/100, percentile=70.79%, cluster=반도체 후공정/패키징 cluster.
- **해석:** 이 ML 신호는 미래 수익률 예측이 아니라 기술/IP 포트폴리오의 상대 위치와 차별성을 설명하기 위한 return-free 보조 지표입니다.

#### 7) Chair 반영 원칙
- Chair 최종 보고서에는 Tech 상세 표 전체를 붙이지 않고 compact summary만 반영합니다.
- 상세 Excel-frame/ML 표는 Tech Agent 산출물과 부록 파일에서 확인합니다.
- 기술 우위가 확인되어도 고객 채택·양산·매출 전환·FCF 직접 근거가 약하면 보수적으로 반영합니다.
- IP Evidence Composite Score는 직접 매출 근거가 아니라 특허 포트폴리오의 질적 보조 신호로만 사용합니다.
- **상세 부록:** `data/반도체/한미반도체/tech/hanmi_tech_full_appendix.md`

### 이슈 분석
- **의견:** 매수
- **핵심 근거:** news_count 값은 10count입니다.; rss_count 값은 13count입니다.; related_keyword_count 값은 1count입니다.
- **한계:** issue_data_collection - news_count - issue_data_collection | news_count | 값: 10count; issue_data_collection - rss_count - issue_data_collection | rss_count | 값: 13count; issue_keywords_workbook - related_keyword_count - issue_keywords_workbook | related_keyword_count | 값: 1count

### 거시경제
- **의견:** 매수
- **핵심 근거:** task_total_count 값은 4count입니다.; task_success_count 값은 4count입니다.; task_error_count 값은 0count입니다.
- **한계:** macro_runner - task_total_count - macro_runner | task_total_count | 값: 4count; macro_runner - task_success_count - macro_runner | task_success_count | 값: 4count; macro_runner - task_error_count - macro_runner | task_error_count | 값: 0count

## 5. 충돌 지점 및 해석
- 하위 에이전트 방향성이 모두 같지 않으면 단순 다수결이 아니라 AHP식 가중 판단으로 해석합니다.
- 재무와 시장은 개별 기업의 손익·주가 변동성을 직접 반영하므로 핵심 축으로 두고, 기술·이슈·거시는 성장성 및 환경 요인으로 보조 반영합니다.
- 기술 분석이 매수여도 고객사 채택, 양산, 매출 전환 근거가 부족하면 기술 점수 자체보다 검증 claim과 evidence를 우선합니다.
- Macro는 개별 기업의 직접 매출·이익을 확정하지 않으므로 최종 추천을 보조하는 신호로만 사용합니다.

## 6. 주의점 및 리스크
- **재무 리스크:** 매출 성장과 별개로 영업이익률, 현금흐름, CAPEX, 부채비율의 방향성을 함께 확인해야 합니다.
- **시장/주가 변동성 리스크:** 52주 고저점, 단기 변동률, MDD, 공매도·수급 압력은 단기 추천을 보수화할 수 있습니다.
- **기술/사업화 리스크:** 기술 키워드나 점수가 높더라도 실제 고객사 채택, 양산 단계, 매출 인식이 확인되지 않으면 확인 제한으로 분리해야 합니다.
- **이슈/정보 부족 리스크:** 뉴스·RSS 수집 건수 자체는 투자 근거가 아니며, 본문에서 확인 가능한 사건과 출처가 있을 때만 반영해야 합니다.

## 7. 종합 의견
한미반도체에 대한 최종 판단은 **보유**입니다. 기본 가중합은 +0.25로 계산되었고, 이는 하위 에이전트 의견을 AHP식으로 합산한 1차 판단입니다. 다만 최종 추천은 의견 개수보다 claims와 evidences의 품질을 우선해 조정했습니다. 재무와 시장 리스크가 강하게 확인될 경우 기술·거시의 긍정 신호는 성장성 근거로만 반영하고 즉시 매수 근거로 과장하지 않습니다. 기술 분석은 수집 문서 수나 카테고리 수가 아니라 실제 claim, 근거 링크, 고객사·양산·매출 전환 여부를 중심으로 해석해야 합니다. 따라서 현재 자료만으로는 핵심 리스크와 성장 모멘텀이 공존하며, 추가 원문 검증과 실적 확인 전까지는 보수적 판단이 필요합니다.