# 한미반도체 Tech Chair Compact Summary

## 1. Chair 반영용 핵심 판단
- **의견:** 매수
- **Tech-to-Value:** base 54.00/100 / 기술-재무 괴리형(TECH_FINANCE_GAP)
- **Peer-adjusted:** 80.85/100 / 사업화 추적형(COMMERCIALIZATION_WATCH)
- **IP Evidence Composite:** 39.80/100 / IP 근거 취약형(IP_EVIDENCE_WEAK)
- **ML 우선 반영:** Technology Differentiation Score + Tech-to-Value Evidence Confidence + IP Evidence Composite Score
- **해석:** prompts.py의 공통 루브릭에 맞춰 R&D는 effort, 특허/IP는 intermediate output, 고객 채택·양산·매출·마진·FCF는 commercial outcome으로 분리합니다. 차별화 점수는 peer 대비 기술/IP 포트폴리오의 구별성을, Evidence Confidence는 고객 채택·양산·매출·FCF 연결 근거의 직접성을, IP Evidence Composite는 등록·존속 안정성, 청구항 방어력, 인용 영향력, 해외 패밀리 확장성을 종합해 Chair 요약에 반영합니다.
- **루브릭 원천:** `src/tech_agent/prompts.py`
- **최종 Tech 점수 정책:** 개인투자자용 최종 Tech 점수는 기술-사업화 연결 가능성, IP 품질, Excel/DART 정량 근거, 근거 신뢰도, 딥테크 성장투자 지속성을 하나로 합성한다.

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
| Technology Differentiation Score | 75.39/100 / 90.00%ile | peer 대비 기술/IP 포트폴리오 차별성 |
| Evidence Confidence | 88.00/100 | 고객 채택·양산·매출·FCF 근거의 직접성 |
| Patent Momentum | 45.50/100 | 최근 특허 활동의 현재성·지속성 |
| IP Legal Stability | 56.38/100 | 등록률·존속률·소멸/거절/취하 비중 기반 권리 안정성 |
| IP Claim Defense | 32.12/100 | 청구항 수·독립항 수·수집 커버리지 기반 특허 방어력 |
| IP Citation Impact | 확인 제한 | 피인용·외부인용 기반 기술 영향력/시장 참조 가치 |
| IP Global Extension | 55.00/100 | 해외 패밀리·PCT/WO·미국/일본/유럽/중국 확장성 |
| IP Evidence Composite | 39.80/100 | 법적 안정성·청구항·인용·패밀리 특허를 통합한 종합 IP 근거 점수 |
| IP Evidence Bridge Signal | IP_EVIDENCE_WEAK / -1.00점 | Tech-to-Value Bridge 보수적 보정 신호 |
| Peer-adjusted Bridge | 80.85/100 | Reference Universe, KMeans, Cosine Similarity, UMAP, Peer Percentile 기반 보정 |

## 4. KIPRIS/IP 정량 신호
| 원천 신호 | 값 |
|---|---:|
| 정규화 특허 텍스트 레코드 | 320건 |
| 회사 출원인/권리자 매칭 | 320건 |
| 등록 특허 | 180건 |
| 존속 가능 특허 | 225건 |
| 최근 5년 특허 | 20건 |
| IPC/CPC 다양성 | 20개 |
| H01L 등 핵심 IPC 특허 | 확인 제한 |
| KIPRIS 등록률(추정) | 57.27% |
| 등록특허 중 존속률(추정) | 62.02% |
| 소멸·거절·취하 등 부정 처분 비중(추정) | 51.83% |
| 권리자 정보 반영률 | 100.00% |
| 초록/도면 반영률 | 100.00% / 91.56% |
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
| 등록·존속 안정성 | 0.25 | 56.38/100 | 14.10점 | OK |
| 청구항 방어 범위 | 0.3 | 55.58/100 | 16.67점 | OK |
| 인용 기반 기술 영향력 | 0.25 | 0.00/100 | 0.00점 | OK |
| 해외 패밀리 기반 글로벌 확장성 | 0.2 | 45.17/100 | 9.03점 | OK |

## 6. 사업화 연결 체크
| 연결 항목 | 상태 | 점수 | 직접 | 간접 | 확인 제한 |
|---|---|---:|---:|---:|---:|
| 고객 채택 | 직접 근거 | 88.00/100 | 13건 | 45건 | 0건 |
| 양산 | 직접 근거 | 88.00/100 | 11건 | 67건 | 0건 |
| 매출 전환 | 직접 근거 | 88.00/100 | 16건 | 57건 | 0건 |
| FCF/현금흐름 | 직접 근거 | 88.00/100 | 3건 | 2건 | 0건 |

## 7. Chair 반영 원칙
- Chair 최종 보고서에는 Tech 상세 표 전체를 붙이지 않고 compact summary만 반영합니다.
- 상세 Excel-frame/ML 표는 Tech Agent 산출물과 부록 파일에서 확인합니다.
- 기술 우위가 확인되어도 고객 채택·양산·매출 전환·FCF 직접 근거가 약하면 보수적으로 반영합니다.
- IP Evidence Composite Score는 직접 매출 근거가 아니라 특허 포트폴리오의 질적 보조 신호로만 사용합니다.
- prompts.py 기준에 따라 R&D 투입, 특허/IP 산출, 고객·양산·매출 결과를 분리해 해석합니다.
- CB/BW·유상증자·정부과제·기술이전은 성장투자와 희석/오버행 리스크를 분리한 watch point로만 사용합니다.

## 8. prompts.py 루브릭 연동
- **최종 점수 설명:** 개인투자자용 최종 Tech 점수는 기술-사업화 연결 가능성, IP 품질, Excel/DART 정량 근거, 근거 신뢰도, 딥테크 성장투자 지속성을 하나로 합성한다.
- **가중치:** {'tech_to_value_bridge': 0.4, 'ip_evidence_composite': 0.2, 'excel_quantified_evidence': 0.15, 'evidence_confidence': 0.15, 'commercialization_and_funding_signal': 0.1}
- **판정 임계값:** {'INVESTOR_TECH_CONVICTION': 82, 'TECH_TO_VALUE_READY': 68, 'COMMERCIALIZATION_WATCH': 52, 'EVIDENCE_WEAK_OR_EARLY': 0}
- **적용 원칙:** 특허 수보다 기술-사업화-가치평가 연결성을 우선하고, API/파일 권한 제한은 데이터 품질로 분리합니다.

<!-- IP_EVIDENCE_COMPOSITE_START -->

#### IP Evidence Composite Score

KIPRIS 기반 IP Feature 4종을 통합해 특허 포트폴리오의 질적 근거를 평가했습니다. 이 점수는 특허 수량이 아니라 등록·존속 안정성, 청구항 방어 범위, 인용 기반 기술 영향력, 해외 패밀리 확장성을 종합한 Tech-to-Value Bridge 보조 지표입니다.

- IP Evidence Composite Score: **39.8 / 100**
- Data Coverage Rate: **1.0**
- Bridge Signal: **IP_EVIDENCE_WEAK**
- Bridge Adjustment Points: **-1.0**

| Component | 의미 | Weight | Score | Contribution | Status |
|---|---|---:|---:|---:|---|
| legal_stability | 등록·존속 안정성 | 0.25 | 56.38 | 14.1 | OK |
| claim_defense | 청구항 방어 범위 | 0.3 | 55.58 | 16.67 | OK |
| citation_influence | 인용 기반 기술 영향력 | 0.25 | 0.0 | 0.0 | OK |
| global_extension | 해외 패밀리 기반 글로벌 확장성 | 0.2 | 45.17 | 9.03 | OK |

해석:
- 법적 안정성과 청구항 방어력은 IP 포트폴리오의 방어력을 보여줍니다.
- 인용 영향력과 글로벌 패밀리 확장성은 시장 내 참조 가치와 해외 권리 확장성을 보여줍니다.
- 본 지표는 직접적인 매출·수주 증거가 아니므로, 사업화·고객 채택·양산·FCF 개선 근거와 함께 해석해야 합니다.

<!-- IP_EVIDENCE_COMPOSITE_END -->

<!-- TECH_INVESTOR_SCORECARD_START -->
## 개인투자자용 Tech 최종 점수판

- **대상 기업:** 한미반도체
- **최종 Tech 점수:** 65.12/100
- **최종 판정:** 기술성은 확인되나 양산·고객 채택·재무성과 전환을 계속 추적해야 함 `COMMERCIALIZATION_WATCH`
- **해석 원칙:** 특허 수, 기술 키워드 수, 뉴스 수를 각각 따로 과장하지 않고, 사업화 연결 가능성과 근거 직접성을 하나의 최종 점수로 통합했습니다.

### 1) 최종 점수 구성
| 구성요소 | 점수 | 가중치 | 가중 반영 | 의미 |
|---|---:|---:|---:|---|
| Tech-to-Value Bridge | 79.85 | 0.40 | 31.94 | 기술이 고객 채택·양산·매출 전환으로 이어질 가능성 |
| IP Evidence Composite | 73.38 | 0.20 | 14.68 | 권리 안정성·청구항·인용·패밀리 기반 특허 품질 |
| Excel 기반 정량 근거 | 30.00 | 0.15 | 4.50 | 템플릿/수식 기준에 맞춰 실제 기업별 근거가 얼마나 채워졌는지 |
| 근거 직접성·충분성 | 51.00 | 0.15 | 7.65 | Chair가 개인투자자에게 설명할 수 있는 근거의 직접성 |
| 사업화·성장자금 지속성 | 63.50 | 0.10 | 6.35 | R&D·특허·정부과제·기술이전·CAPEX/희석성 자금조달이 사업화와 연결되는 정도 |

### 2) 핵심 해석
- 한미반도체의 개인투자자용 Tech 최종 점수는 65.12/100이며, 판정은 기술성은 확인되나 양산·고객 채택·재무성과 전환을 계속 추적해야 함입니다.
- 최종 판단은 단순 특허 수보다 Tech-to-Value Bridge(79.85)와 IP Evidence(73.38) 및 Excel 기반 정량 근거(30.0)를 함께 반영했습니다.
- 투자자가 확인할 핵심 근거는 8개로 정리했으며, 중복 뉴스·중복 항목은 제외했습니다.

### 3) 개인투자자가 확인할 근거
| ID | 출처 | 근거 | 값 | 강도 |
|---|---|---|---:|---|
| tech.inv.ev.001 | tech_to_value | **최종 Tech-to-Value Bridge**: 한미반도체의 최종 기술-사업화 연결 점수는 79.85이며, Chair에는 기술성보다 고객 채택·양산·매출 전환 가능성을 우선 반영합니다. | 79.85점 | 상 |
| tech.inv.ev.002 | kipris_ip_evidence | **IP Evidence Composite**: 법적 안정성·청구항 방어력·인용 영향력·해외 패밀리 확장성을 합성한 IP Evidence Composite Score는 73.38입니다. | 73.38점 | 상 |
| tech.inv.ev.003 | kipris_claim | **청구항 방어력**: 청구항 수 0, 독립항 추정 0, claim defense score 32.12입니다. | 32.12점 | 중 |
| tech.inv.ev.004 | kipris_citation | **인용 영향력**: 전방/후방 인용 및 기술 영향력 점수 기준 IP_CITATION_FALLBACK_ESTIMATED입니다. | - | 중 |
| tech.inv.ev.005 | kipris_family | **글로벌 패밀리 확장성**: 해외 패밀리 비중 1.0, 감지 지역 None, global extension score 55.0입니다. | 55.0점 | 중 |
| tech.inv.ev.006 | tech_summary | **Tech Agent 핵심 해석**: 한미반도체의 개인투자자용 Tech 최종 점수는 65.12/100이며, 판정은 기술성은 확인되나 양산·고객 채택·재무성과 전환을 계속 추적해야 함입니다. | - | 중 |
| tech.inv.ev.007 | tech_summary | **Tech Agent 핵심 해석**: 최종 판단은 단순 특허 수보다 Tech-to-Value Bridge(79.85)와 IP Evidence(73.38) 및 Excel 기반 정량 근거(30.0)를 함께 반영했습니다. | - | 중 |
| tech.inv.ev.008 | tech_summary | **Tech Agent 핵심 해석**: 투자자가 확인할 핵심 근거는 5개로 정리했으며, 중복 뉴스·중복 항목은 제외했습니다. | - | 중 |

### 4) 한계와 보완 필요사항
- 이 점수는 투자수익률 예측값이 아니라 기술-사업화 근거의 설명 가능성 점수입니다.
- KIPRIS Plus 유료 endpoint 접근 권한 또는 호출 제한으로 일부 청구항·패밀리·인용 데이터가 부족하면 보수적으로 반영합니다.
- Excel 템플릿 값은 복사 근거가 아니라 정량화 프레임이며, 실제 기업별 자료가 채워진 항목만 점수화합니다.
- CB/BW·유상증자·정부과제·기술이전 신호는 성장자금과 희석/오버행 리스크를 분리해 보조 레이어로만 해석합니다.
- R&D 비용은 effort, 특허/IP는 intermediate output, 고객 채택·양산·매출·마진은 commercial outcome으로 구분합니다.
<!-- TECH_INVESTOR_SCORECARD_END -->

<!-- TECHNOLOGY_LIFECYCLE_SUMMARY_START -->
# Technology Lifecycle Features

- company: 한미반도체
- status: OK
- overall_lifecycle_stage: STABLE_MATURITY
- overall_lifecycle_score: 56.41
- source_patent_csv: `C:\Agent_6.8\data\반도체\_sector_common\history_sheets_exports\monthly\backtest\20260523_093829\bt_2025_01_03_v49_limit10\_runtime_project\2025-01\data\반도체\한미반도체\tech\hanmi_kipris_bibliographic_normalized.csv`

## Summary
process_yield_quality, power_thermal_efficiency, advanced_packaging 관련 출원이 장기간 누적되고 최근에도 유지되어 기술 수명주기는 성숙기 또는 안정화 단계로 해석됩니다. 차별화 강도는 제품 성능·고객 채택 근거와 함께 확인해야 합니다.

## Keyword Trends
| keyword | stage | score | total | recent | baseline | trend_ratio | reason |
|---|---:|---:|---:|---:|---:|---:|---|
| advanced_packaging | STABLE_MATURITY | 50.0 | 32 | 3 | 5 | 1.0 | 최근과 과거 출원 밀도가 유사해 안정적 성숙기 신호로 분류합니다. |
| hbm_ai_memory | INTRODUCTION_OR_SPARSE | 35.0 | 1 | 0 | 0 | None | 출원 수가 적어 도입기 또는 확인 제한으로 분류합니다. |
| fan_out_wlp | INTRODUCTION_OR_SPARSE | 35.0 | 1 | 0 | 0 | None | 출원 수가 적어 도입기 또는 확인 제한으로 분류합니다. |
| bump_rdl_interposer | DECLINE_OR_SHIFT | 30.0 | 6 | 1 | 3 | 0.556 | 과거 대비 최근 출원 밀도가 약해져 쇠퇴 또는 기술 전환 신호로 분류합니다. |
| semiconductor_test | GROWTH | 73.33 | 14 | 3 | 3 | 1.667 | 최근 출원 밀도가 과거 구간보다 뚜렷하게 높아 성장기 신호로 분류합니다. |
| semiconductor_materials | NO_DATA | 0.0 | 0 | 0 | 0 | None | 특허 출원 추세 데이터가 없습니다. |
| process_yield_quality | STABLE_MATURITY | 50.0 | 29 | 4 | 7 | 0.952 | 최근과 과거 출원 밀도가 유사해 안정적 성숙기 신호로 분류합니다. |
| power_thermal_efficiency | GROWTH | 73.33 | 21 | 4 | 4 | 1.667 | 최근 출원 밀도가 과거 구간보다 뚜렷하게 높아 성장기 신호로 분류합니다. |

## External Signals
- status: NOT_PROVIDED
- summary: 논문/보고서 증가 추세, 산업 리포트 채택 단계, 고객 산업 채택 속도는 외부 CSV가 없어 확인 제한입니다.
<!-- TECHNOLOGY_LIFECYCLE_SUMMARY_END -->

<!-- CERTIFICATION_STANDARDS_SUMMARY_START -->
# Certification & Standards Features

- company: 한미반도체
- status: OK
- certification_signal: CERTIFICATION_STRONG
- certification_score: 24.94
- quality_gate_stage: 5 / SEMICONDUCTOR_CUSTOMER_QUALIFICATION_MENTIONED
- evidence_count: 2

## Summary
FDA, SEMICONDUCTOR_QUALIFICATION 관련 근거가 확인되어 고객 품질·상용화 게이트 통과 가능성을 강하게 보강합니다. 단계: SEMICONDUCTOR_CUSTOMER_QUALIFICATION_MENTIONED.

## Confirmed Keys
FDA, SEMICONDUCTOR_QUALIFICATION

## Evidence
| certification | status | confidence | source | evidence |
|---|---:|---:|---|---|
| FDA | MENTIONED | LOW | hanmi_kipris_plus_bibliographic_raw.csv | 관한 것이다. / nan / nan / nan / http://plus.kipris.or.kr/openapi/fileToss.jsp?arg=2ba38663aa11ff0f6ca91af6061a2e0073a7ab2e61a804b20e969463b3d634949c90c53a394442656efdae014eeaac283814f7 |
| SEMICONDUCTOR_QUALIFICATION | CONFIRMED | MEDIUM | hanmi_kipris_plus_bibliographic_raw.csv | N 21/95/G06T 7/00 / nan / nan / 본 발명은 반도체 패키지를 촬영 및 검사하는데 사용되는 비전시스템의 조명 설정 방법에 관한 것으로서, 특히, 반도체 패키지의 검사항목(아웃라인, 볼, 마크)에 따라 최적의 조명을 자동으로 설정할 수 있고, 최소한의 조명으로 높은 퀄리티의 반도체 패키지의 이미지를 획 |
<!-- CERTIFICATION_STANDARDS_SUMMARY_END -->
