# Chair 최종 보고서 품질평가 결과 - 네패스

- **company_dir:** nepes
- **report_path:** `C:\Agent_6.9\data\반도체\네패스\chair\nepes_chair_report.md`
- **evaluated_at:** 2026-05-28T00:50:18
- **total_score:** **55.29/100**
- **status:** **FAIL**

## 1. 파싱 요약

| 항목 | 값 |
|---|---|
| 최종 추천 | 보유 |
| 가중합 | None |
| 가중합 기준 추천 | 산출 불가 |
| Tech-to-Value 관련 점수 | [] |
| 보고서 길이 | 8,819자 / 183줄 |

## 2. 하위 에이전트 의견 파싱

| Agent | Opinion |
|---|---|
| finance | 파싱 실패 |
| market | 파싱 실패 |
| tech | 보유 |
| issue | 파싱 실패 |
| macro | 파싱 실패 |

## 3. 세부 점수

| 평가영역 | 점수 | 상태 | 세부내용 |
|---|---:|---|---|
| 보고서 기본 구조 | 0.00/15 | FAIL | 필수 섹션 0/7개 확인<br>누락: ## 1. 최종 추천, ## 2. 최종 추천 산정 근거, ## 3. 핵심 근거, ## 4. 하위 에이전트 의견 요약, ## 5. 충돌 지점 및 해석, ## 6. 주의점 및 리스크, ## 7. 종합 의견 |
| 하위 에이전트 커버리지 | 3.00/15 | FAIL | 하위 에이전트 의견 1/5개 확인<br>의견 누락: 재무 분석, 시장 분석, 이슈 분석, 거시경제 |
| 최종 추천 논리 일관성 | 15.00/15 | PASS | 최종 추천=보유<br>가중합=파싱 실패<br>가중합 기준 추천=산출 불가 |
| 근거/링크 위생 | 15.00/15 | PASS | 깨진 URL/unverified/self_generated 주요 문제 미탐지 |
| 재무 분석 근거 충분성 | 0.43/10 | FAIL | 재무 필수 지표 1/7개 확인<br>누락: Sales Growth, Operating Margin, FCF, Debt Ratio, Annual Return, MDD<br>ML 기반 보조 판단 문구 미확인 |
| 기술/Peer ML 분석 완성도 | 6.86/20 | FAIL | 기술 필수 해석 키워드 4/7개 확인<br>Peer ML 블록 키워드 0/7개 확인<br>기술 해석 누락: Tech-to-Value, KIPRIS, FCF<br>Peer ML 누락: Tech Peer ML 통합 보정, Reference Universe, KMeans, Cosine Similarity, UMAP, Peer Percentile, Peer-adjusted |
| 리스크/한계 고지 | 5.00/10 | FAIL | 리스크/한계 관련 키워드 3/6개 확인<br>누락: 한계, 과장하지, 고객사 |
| 가독성/노이즈 관리 | 10.00/10 | PASS | 문자 수=8,819, 줄 수=183 |

## 4. 발견 이슈

| 심각도 | 범주 | 내용 | 근거 | 수정 권고 |
|---|---|---|---|---|
| high | structure | Chair 최종 보고서의 필수 섹션이 누락되었습니다. | ## 1. 최종 추천, ## 2. 최종 추천 산정 근거, ## 3. 핵심 근거, ## 4. 하위 에이전트 의견 요약, ## 5. 충돌 지점 및 해석, ## 6. 주의점 및 리스크, ## 7. 종합 의견 | 최종 추천, 산정 근거, 핵심 근거, 하위 에이전트 요약, 리스크, 종합 의견을 모두 포함하세요. |
| high | agent_coverage | 하위 에이전트 의견 섹션 일부가 누락되거나 의견값이 파싱되지 않았습니다. | 재무 분석, 시장 분석, 이슈 분석, 거시경제 | 각 섹션에 '- **의견:** 매수/보유/매도' 형식으로 표시하세요. |
| medium | finance | 재무 분석 핵심 근거가 부족합니다. | Sales Growth, Operating Margin, FCF, Debt Ratio, Annual Return, MDD | prompts.py의 필수 지표를 핵심 근거에 포함하세요. |
| high | tech_peer_ml | Chair 기술 분석 섹션에 7단계 Peer ML 결과가 충분히 삽입되지 않았습니다. | Tech Peer ML 통합 보정, Reference Universe, KMeans, Cosine Similarity, UMAP, Peer Percentile, Peer-adjusted | tech_section.py에서 tech_peer_section.py 호출 결과가 기술 분석 섹션에 삽입되는지 확인하세요. |

## 5. 판정 기준

- **PASS:** 85점 이상이며 critical 이슈가 없고 high 이슈가 과도하지 않은 상태
- **REVIEW:** 70점 이상이지만 보강이 필요한 상태
- **FAIL:** 70점 미만 또는 critical 이슈가 있는 상태

## 6. 활용 방법

- 이 평가는 수익률이나 미래 성과를 사용하지 않는 return-free 품질평가입니다.
- 최종 추천의 논리 일관성, 하위 에이전트 근거 충분성, Tech Peer ML 반영 여부, URL·근거 위생, 리스크 고지를 자동 채점합니다.
- First Auditor 통과 여부와 별개로, 발표/사용자 관점에서 보고서 품질을 사후 검수하는 용도로 사용합니다.
