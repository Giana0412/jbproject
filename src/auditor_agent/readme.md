# Auditor Agent README

## 1. 역할

Auditor Agent는 AlphaProve의 품질 게이트다. 각 전문 에이전트가 만든 packet을 Chair가 그대로 요약하기 전에, 형식·수치·근거·도메인 프레임·정량 판단 가능성을 검증한다. 즉, Auditor는 “AI가 그럴듯하게 말한 내용”을 “근거와 수치가 맞는 투자 판단 입력”으로 걸러내는 단계다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다. 심사위원에게 설명할 때는 아래 3개 공통 레이어를 먼저 제시하면 전체 구조가 명확해진다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다. `valuation_intake` 기준으로 legacy duplicate `sfa`를 제외한 30개 공식 기업의 valuation intake manifest가 존재하며, 대부분 2021-01부터 2025-09/10 또는 최신 보강일 기준까지 가격·재무·peer 데이터를 갖는다.

## 2. 3단계 검증 과정

Auditor는 크게 3단계 품질 게이트로 설명할 수 있다. 기존 표를 보강해 실제 설계 의도를 포함하면 아래와 같다.

| 단계 | 검증 내용 | 예시 | 산출 |
|---|---|---|---|
| Stage 1. 형식/구조·수치·범위 검증 | agent, company, claims/evidences, source_id/evidence_id 존재 여부, 숫자 단위/기간/스케일 확인 | evidence_id 누락, company mismatch, FCF 단위가 100배 차이, 최신일 이후 데이터 사용 | `stage1_basic_consistency` score, numeric/source/consistency issues |
| Stage 2. 도메인 프레임 검증 | Finance/Market/Tech/Valuation/Issue/Macro별 필수 분석 축이 보이는지 확인 | Tech packet에 특허는 있지만 고객/양산/사업화 근거가 없음, Valuation에 DCF는 있지만 WACC/sensitivity 없음 | `stage2_framework` score, 누락 criterion |
| Stage 3. 정량 판단 준비도 검증 | 각 agent packet에서 DMA에 넣을 수 있는 signal, recommendation, basis, components가 있는지 확인 | “좋아 보임”만 있고 signal/basis가 없으면 Chair 입력 부적합 | `stage3_decision_readiness`, agent decision |

## 3. 에이전트별 검증 축

| 에이전트 | Stage 2에서 보는 핵심 축 |
|---|---|
| Finance | growth, profitability, cash-flow, leverage, liquidity, volatility, capital dilution/overhang |
| Market | return, drawdown, liquidity, volatility, market momentum |
| Tech | technology, commercialization, IP quality, R&D, Tech-to-Value Bridge |
| Valuation | DCF, WACC, peer comps, sensitivity, reverse valuation |
| Issue | source, impact path, watch point, relevance filtering |
| Macro | rates/FX, semiconductor cycle, supply chain, policy/risk context |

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

## 4. DMA 기반 판단 흐름

1. **각 agent signal 산출**: Finance/Tech/Valuation/Market/Issue/Macro의 packet에서 -1~+1 연속 signal을 가져온다.  
2. **component DMA**: agent 내부에서도 sales growth, margin, leverage처럼 여러 component가 있으면 history가 있는 경우 component별 DMA를 적용한다.  
3. **agent DMA**: history CSV가 있으면 agent별 예측 성능으로 posterior weight를 계산한다. 없으면 균등 prior를 사용한다.  
4. **label posterior 계산**: 각 agent label을 DMA weight로 합산해 승인/조건부 승인/유보·보완요청/부결 posterior를 만든다.  
5. **Reject/no-trade Review Request**: 유보·보완요청은 중립이 아니라 정보 부족·충돌·tie·비용 대비 edge 부족일 때만 선택한다.  
6. **Chair 전달**: Chair에는 raw 검증 점수 전체를 노출하지 않고, compact packet과 final label hint, 충돌 지점만 전달한다.

## 5. 산출물

```text
data/반도체/<회사명>/auditor/first_auditor/first_auditor_receipt.json
data/반도체/<회사명>/auditor/first_auditor/first_auditor_log.jsonl
data/반도체/<회사명>/auditor/first_auditor/tech_to_value_bridge.json
data/반도체/<회사명>/auditor/first_auditor/valuation_credit_overlay.json
data/반도체/<회사명>/first_auditor/agent_repair_inbox/<agent>_repair_request.json
```

## 6. 심사위원에게 강조할 점

- Auditor는 단순 후처리 요약기가 아니라 **3단계 품질 게이트 + DMA 의사결정 계층**이다.
- 수치/단위/기간/회사 불일치를 Chair 이전에 잡아 LLM 환각을 줄인다.
- 고정 가중치를 임의로 쓰지 않고, history가 있으면 DMA로 업데이트하고 없으면 균등 prior라는 객관적 fallback을 사용한다.
- Review Request를 남발하지 않기 위해 reject/no-trade 정책을 명시했다.
