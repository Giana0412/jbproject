# Chair Agent README

## 1. 역할

Chair Agent는 0단계 Deal Role, 1단계 JB Affiliate Router, 11개 Specialist Agent, Auditor 결과를 종합해 JB Future Business Deal 최종 보고서를 작성한다. Chair의 목적은 raw JSON을 길게 붙이는 것이 아니라, **서로 충돌하는 근거를 조정하고 최종 승인/조건부 승인/유보·보완요청/부결 의견과 이유를 설명하는 것**이다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다. 심사위원에게 설명할 때는 아래 3개 공통 레이어를 먼저 제시하면 전체 구조가 명확해진다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다. `valuation_intake` 기준으로 legacy duplicate `sfa`를 제외한 30개 공식 기업의 valuation intake manifest가 존재하며, 대부분 2021-01부터 2025-09/10 또는 최신 보강일 기준까지 가격·재무·peer 데이터를 갖는다.

## 2. 입력

```text
data/반도체/<회사명>/deal_role/deal_role_policy_context.json
data/반도체/<회사명>/jb_affiliate_router/jb_affiliate_routing_context.json
data/반도체/<회사명>/finance/<company>_finance_agent_packet.json
data/반도체/<회사명>/market/<company_dir>_market_agent_packet.json
data/반도체/<회사명>/tech/tech_chair_summary.json
data/반도체/<회사명>/valuation/<company_dir>_valuation_metrics.json
data/반도체/<회사명>/issue/<company_dir>_issue_agent_packet.json
data/반도체/<회사명>/macro/<company_dir>_macro_agent_packet.json
data/반도체/<회사명>/auditor/first_auditor/first_auditor_receipt.json
```

## 3. 보고서 작성 정책

| 정책 | 설명 |
|---|---|
| 투자자 친화형 | 내부 JSON key나 stage score를 그대로 노출하지 않고 쉬운 한국어 문장으로 변환 |
| raw packet 불변 | 전문 에이전트가 만든 원본 JSON을 수정하지 않고 Chair 단계에서 재구성만 수행 |
| 0/1단계 라우팅 반영 | deal_role과 jb_affiliate_router 결과를 승인 판단이 아니라 업무 역할·계열사 후보·공동검토 맥락으로만 반영 |
| internal score 비노출 | raw_passed, stage score, confidence 내부값, claim/evidence dump를 최종 보고서에 남발하지 않음 |
| 최종 label 보존 | Auditor/DMA가 제공한 final label hint를 재계산하지 않고 그대로 사용 |
| 유보·보완요청 설명 의무 | 유보·보완요청이라면 “왜 거래하지 않는 선택인지”를 명확히 설명 |
| 충돌 해석 | Finance vs Valuation, Tech vs Valuation, Issue vs Market/Macro 충돌을 별도 섹션에서 설명 |

## Auditor/Chair DMA 핵심 수식과 판단 정책

AlphaProve의 최종 판단은 고정 가중치로 “재무 30%, 시장 25%”처럼 합산하는 구조가 아니라, 가능한 경우 **Dynamic Model Averaging(DMA)** 로 에이전트별 설명력을 업데이트한다.

| 항목 | 산식/정책 | 의미 |
|---|---|---|
| DMA 예측 prior | `π_pred,i = π_prev,i^α / Σj π_prev,j^α` | 이전 posterior를 forgetting factor `α`로 완만하게 갱신. 기본 α는 0.99 |
| DMA posterior | `π_post,i = π_pred,i × predictive_likelihood_i / Σj(π_pred,j × predictive_likelihood_j)` | 과거 실현 방향/수익률 history가 있으면 실제 예측력 기반으로 가중치 조정 |
| history 미존재 시 | `1 / available_agents` | 임의 가중치를 만들지 않고 사용 가능한 에이전트 균등 prior 사용 |
| current label posterior | `P_current(y=c|F_t)=Σi π_i,t × I(label_i,t=c)` | 현재 각 에이전트의 승인/조건부 승인/유보·보완요청/부결 label을 DMA 가중치로 합산 |
| 유보·보완요청 정책 | 유보·보완요청은 중립 점수대가 아니라 `reject/no-trade` | 승인/부결 posterior가 묶이거나, 정보 부족·근거 충돌·비용 대비 edge 부족일 때만 유보·보완요청 |
| weak signal 정책 | 약한 양수는 조건부 승인 방향, 약한 음수는 부결 방향으로 보수적으로 해석 | 기계적 중립 판정을 줄이고 보완요청 사유를 명확히 보존 |

## 4. Chair 보고서 구조

```text
# <회사명> JB Future Business Deal 종합 보고서

## 1. 최종 의견
- 최종 의견: 승인/조건부 승인/유보·보완요청/부결
- 한 줄 결론
- 판단 근거 요약

## 2. 방향성 신호 요약
- DMA label posterior 또는 Auditor 판단
- signal은 보조 지표이며 최종 label 재계산 기준이 아님

## 3. JB 업무 라우팅 요약
- 0단계 Deal Role
- 1단계 JB Affiliate Router
- 1차 계열사 후보
- 2차/공동검토 후보
- 그룹 관제 후보
- 계열사 후보는 승인·투자확정·편입확정이 아니라 후속 검토 경로임

## 4. 투자 판단 핵심

## 5. 핵심 판단 요약

## 6. 분석 영역별 쉬운 해석
- 재무
- 설비금융·리스
- 유동성·자산운용
- 리스크
- 거시
- JB Business/Fit
- 담보·신용보강
- 고객계약·공급망금융
- 기술/IP
- 가치평가
- 시장

## 7. 충돌 지점 및 해석

## 8. 동종기업 대비 해석

## 9. 딥테크·IB 관점에서 꼭 봐야 할 점

## 10. 투자 전 체크포인트

## 11. 성능평가용 라벨 요약

## 12. 종합 의견
```

## 5. Tech/Valuation 특별 처리

| 영역 | Chair에서의 처리 |
|---|---|
| Tech | full appendix를 모두 넣지 않고 `tech_chair_summary.json/md`의 compact summary를 사용. 필요할 때만 IP strength, peer-adjusted bridge, differentiation, evidence confidence를 짧게 언급 |
| Valuation | DCF implied price, upside/downside, scorecard, football field, reverse DCF 결과를 투자자 언어로 요약 |
| Auditor | stage score를 노출하지 않고 “검증된 근거”, “보수 확인 필요”, “데이터 제한”처럼 해석 문장으로 전환 |
| DMA | posterior와 final label은 재계산하지 않고 코드 산출값을 보존 |

## 6. 산출물

```text
data/반도체/<회사명>/chair/<company_dir>_chair.json
data/반도체/<회사명>/chair/<company_dir>_chair_agent_packet.json
data/반도체/<회사명>/chair/<company_dir>_chair_report.md
data/반도체/<회사명>/chair/quality/chair_report_quality.json
data/반도체/<회사명>/chair/quality/chair_report_quality.md
```

## 7. 심사위원에게 강조할 점

- Chair는 단순 요약기가 아니라 0단계 업무 역할, 1단계 JB 계열사 라우팅, 11개 전문 관점의 충돌을 정리하는 의사결정 레이어다.
- 최종 보고서는 개인투자자용으로 내부 검증점수와 복잡한 JSON을 숨기고, “무엇을 확인하고 투자해야 하는가”를 중심으로 작성된다.
- DMA와 Auditor가 결합되어 승인/조건부 승인/유보·보완요청/부결 의견이 기계적 임의 가중치가 아니라 근거 기반 posterior에서 나온다.
