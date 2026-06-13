# Macro Agent README

## 1. 역할

Macro Agent는 금리, 환율, 업황, 공급망, 원자재, 정책 환경을 분석해 회사별 투자 판단의 외부 배경을 제공한다. Macro는 보조 맥락이지만, Valuation의 WACC, Market의 가격 흐름, Finance의 자금조달 부담 해석에 모두 영향을 준다.

2026-06-08 패치부터 **반도체 업황 직접 지표**와 **TAM/SAM/SOM 시장 규모 데이터**가 분석 흐름에 통합되었다. 이를 통해 거시 환경뿐 아니라 반도체 섹터 경기의 현재 위치와 개별 기업의 시장 내 상대적 위치를 정량적으로 보정할 수 있다.

---

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다.

---

## 2. 입력

```text
# 기존 거시지표
data/반도체/<회사명>/macro/intake/macro_intake_manifest.json
data/반도체/_sector_common/macro/company_macro_sensitivity_template.csv
data/반도체/_sector_common/market/semiconductor_cycle_monthly.csv
data/_global_common/macro/macro_일별_YYYYMMDD.csv
data/_global_common/macro/macro_월별_YYYYMMDD.csv
data/_global_common/macro/macro_공통_YYYYMMDD.csv

# 2026-06-08 추가: 반도체 업황 직접 지표 (macro_일별/macro_월별에 자동 포함)
# macro_일별: 엔비디아, TSMC, AMAT, ASML, 삼성전자, SK하이닉스, SOXX_ETF
#             반도체장비주_평균, HBM_수혜주_평균 (파생)
# macro_월별: 미국_반도체생산지수, 미국_반도체PPI, 반도체_수출금액지수, OECD_CLI_중국

# 2026-06-08 추가: TAM/SAM/SOM 시장 규모
data/반도체/_sector_common/macro/market_size_summary_YYYYMMDD.csv
data/반도체/<회사명>/macro/intake/som_intake_YYYYMMDD.csv
```

---

## 3. 모듈 구성 및 역할

| 파일 | 역할 | 2026-06-08 변경 |
|---|---|---|
| `loader.py` | macro raw CSV 탐색·로드, data_dict 구성 | `market_size_summary`, `som_intake` 키 추가; `_try_load_market_size`, `_try_load_som_intake` 보조 로드 추가 |
| `preprocessor.py` | date 통일, 중복 제거, 숫자 변환, 결측 보정 | `market_size_summary` 점유율 파생 컬럼, Q4 누적→분기 차분(`som_intake`), 반도체 업황 방향성 플래그(`semicon_cycle_signal`) 추가 |
| `feature_builder.py` | rolling 피처 생성 | TAM/SAM/SOM 전용 피처(`som_share_momentum`, `market_position_score`), SOM 분기 모멘텀, 반도체 종목 20d/60d 수익률, `semicon_cycle_regime` 추가 |
| `rolling_criteria.py` | 변화율·z-score·급등급락 cutoff 피처 | 변경 없음 (신규 지표 자동 처리) |
| `company_sensitivity.py` | 기업별 macro 민감도 점수 | `MACRO_INDICATOR_ALIASES` 6개 그룹 추가; 7번 축(반도체 업황), 8번 축(TAM/SAM/SOM) 추가 |
| `llm_analyzer.py` | LLM 보조 분석 프롬프트 생성 및 호출 | `semicon_업황`·`market_size_summary`·`som_intake` 섹션 breakdown 추가; 조건부 컨텍스트 블록 주입; `semiconductor_cycle_assessment`, `market_position_assessment` 출력 추가 |
| `decision.py` | 최종 신호(APPROVE/REJECT/REVIEW_REQUEST) 판단 | `semicon_cycle_summary`, `market_size_flag` 추출·주입; `build_summary`에 업황 국면·점유율 문구 반영 |
| `reporter.py` | Markdown·JSON·CSV 리포트 저장 | score_breakdown에 반도체 업황·TAM/SAM/SOM 섹션 레이블 추가; LLM 분석 블록에 `🔭 반도체 업황 사이클 평가`, `📐 시장 내 기업 위치` 섹션 추가 |
| `config.yaml` | 임계값·섹터별 가중치 관리 | `thresholds` 19개 신규 항목; `sector_weights.반도체` 5개 신규 항목 |


## 3-A. Prompt 구조 및 CLI 연동 (2026-06-10)

Macro Agent의 canonical prompt는 `src/macro_agent/prompts.py`에 둔다. 기존처럼 `llm_analyzer.py` 내부에 긴 프롬프트를 직접 보관하지 않고, 다음 흐름으로 공통 프롬프트를 재사용한다.

```text
main.py macro → macro_agent.cli.main
  → --show-prompt / --show-schema 로 prompt 점검 가능
  → runner.run
  → llm_analyzer.analyze_with_llm
  → prompts.build_macro_llm_user_prompt
```

핵심 원칙은 다음과 같다.

- Macro Agent는 금리·환율·유동성·신용스프레드·정책/규제·반도체 경기 사이클·TAM/SAM/SOM 시장성 보조 신호를 담당한다.
- Macro Agent는 최종 승인/조건부 승인/유보·보완요청/부결을 확정하지 않는다. `domain_label`, `domain_signal`, `affiliate_implications`만 제공하고 최종 판단은 Auditor Step 3~4와 Chair가 수행한다.
- BUY/HOLD/SELL, 매수/보유/매도, 투자의견, 목표주가, 적정주가 표현은 금지한다.
- JB Business 연계를 위해 은행, 캐피탈, 자산운용, 인베스트먼트, 금융지주 관점의 macro implication을 분리해서 남긴다.

점검 명령 예시는 다음과 같다.

```bash
python main.py macro --show-prompt --company-dir nepes --company 네패스
python main.py macro --show-schema
python main.py macro --company-dir nepes --company 네패스 --no-llm
```

---

## 4. 분석 과정

1. **거시지표 로딩** (`loader.py`): 금리, 환율, 경기, 반도체 cycle, supply chain proxy를 읽는다. 신규 파일(`market_size_summary`, `som_intake`)은 메인 루프 이후 보조 로드로 자동 탐색한다.

2. **전처리** (`preprocessor.py`):
   - 기존: date 통일, 중복 제거, 숫자 변환, 결측 보정
   - 추가: `market_size_summary` → year→date 변환, `som_share_of_tam_pct`·`competitiveness_flag` 생성
   - 추가: `som_intake` → Q4 누적값 분기 차분, USD 환산
   - 추가: `macro_일별` → `semicon_cycle_signal`(수요 60% + 장비 40% 종합 업황 신호) 생성

3. **피처 생성** (`feature_builder.py`):
   - 기존: diff, pct_change, ma5/ma20, rolling z-score, 급등급락 cutoff
   - 추가: `semicon_cycle_regime`(downturn/neutral/recovery), 종목별 20d/60d 수익률
   - 추가: `som_share_momentum`, `market_position_score`(0~1), `tam_growth_vs_som_growth`
   - 추가: 분기 매출 QoQ/YoY, `op_margin_pct`

4. **회사 민감도 적용** (`company_sensitivity.py`): 장비/소재/팹리스/후공정 등 비즈니스 모델에 따라 영향 방향을 달리 본다. 2026-06-08부터 반도체 업황 직접 지표 축(7번)과 TAM/SAM/SOM 시장 위치 축(8번)이 추가되었다.

5. **단기/중기 구분**: 단기 뉴스성 충격과 중기 업황/금리 regime을 분리한다. `semicon_cycle_signal_ma20`(단기)과 `semicon_cycle_signal_ma60`(중기)의 방향 불일치는 "단기 반등이나 중기 추세 확인 필요"로 해석한다.

6. **LLM 보조 분석** (`llm_analyzer.py`): Rule-based 점수를 보조 설명으로만 해석한다. `semicon_업황` 섹션이 있으면 업황 사이클 평가(`semiconductor_cycle_assessment`)를, `market_size_summary`/`som_intake` 섹션이 있으면 시장 위치 평가(`market_position_assessment`)를 추가로 생성한다.

7. **최종 판단** (`decision.py`): APPROVE / REJECT / REVIEW_REQUEST 신호와 함께 `semicon_cycle_summary`, `market_size_flag`를 details에 주입하고, 업황 국면·점유율 신호를 `summary` 문장에 반영한다.

8. **다른 에이전트와 연결**: WACC, valuation multiple, market volatility, issue risk와 연결될 수 있는 문장으로 요약한다.

---

## 5. 산출물

```text
# 기존
data/반도체/<회사명>/macro/<company_dir>_macro.json
data/반도체/<회사명>/macro/<company_dir>_macro_agent_packet.json
data/반도체/<회사명>/macro/macro_signal_YYYYMMDD.csv
data/반도체/<회사명>/macro/macro_report_YYYYMMDD.md

# macro_report_YYYYMMDD.md 신규 섹션 (2026-06-08)
# - 📊 항목별 핵심 수치: 🔭 반도체 업황 직접 지표, 📐 TAM/SAM/SOM 시장 규모, 💼 기업별 분기 SOM
# - 🤖 LLM 보조 분석: 🔭 반도체 업황 사이클 평가, 📐 시장 내 기업 위치(TAM/SAM/SOM)
```

---

## 6. 반도체 업황 직접 지표 (2026-06-08 추가)

`macro_intake/runner.py`에서 수집된 지표가 `macro_일별`·`macro_월별` CSV에 자동 포함되며, `preprocessor.py` → `feature_builder.py`를 거쳐 아래 파생 지표로 변환된다.

| 파생 지표 | 계산 | 의미 |
|---|---|---|
| `semicon_demand_score` | 수요 종목 ma5>ma20 비율 | 엔비디아·TSMC·SK하이닉스 등 수요 선행 신호 (0~1) |
| `semicon_equipment_score` | 장비 종목 ma5>ma20 비율 | AMAT·ASML 전공정 투자 사이클 (0~1) |
| `semicon_cycle_signal` | demand×0.6 + equipment×0.4 | 종합 업황 신호 (0~1) |
| `semicon_cycle_signal_ma20` | semicon_cycle_signal 20일 평균 | 단기 노이즈 제거 |
| `semicon_cycle_signal_ma60` | semicon_cycle_signal 60일 평균 | 중기 업황 추세 |
| `semicon_cycle_regime` | ma20 기준 3단계 분류 | recovery(≥0.6) / neutral(0.4~0.6) / downturn(<0.4) |
| `{종목}_20d_pct` | 20일 수익률 | 단기 수급 강도 |
| `{종목}_60d_pct` | 60일 수익률 | 중기 추세 확인 |

---

## 7. TAM/SAM/SOM 파생 지표 (2026-06-08 추가)

`macro_intake`의 `run_market_size_pipeline.py`가 생성한 CSV를 `loader.py`가 자동 로드하며, `preprocessor.py` → `feature_builder.py`를 거쳐 아래 파생 지표로 변환된다.

| 파생 지표 | 계산 | 의미 |
|---|---|---|
| `som_share_of_tam_pct` | SOM / TAM × 100 | 글로벌 반도체 시장 내 기업 점유율 |
| `som_share_of_tam_diff` | 점유율 전년 변화 (pp) | 점유율 방향성 |
| `som_share_of_tam_3y_avg` | 3개년 점유율 평균 | 추세 기준선 |
| `som_share_momentum` | 최근 점유율 - 3개년 평균 | 양수=점유율 확장, 음수=수축 |
| `tam_growth_vs_som_growth` | TAM 성장률 - SOM 성장률 | 양수=기업이 시장보다 느리게 성장 |
| `competitiveness_flag` | som_yoy < tam_yoy → 1 | 1=경쟁력 약화, 0=유지/개선 |
| `market_position_score` | som_share_momentum min-max 정규화 | 0~1, 높을수록 시장 위치 양호 |
| `revenue_qoq_pct` | 분기 매출 QoQ | 단기 매출 모멘텀 |
| `revenue_yoy_pct` | 분기 매출 YoY | 연간 성장 추세 |
| `op_margin_pct` | 영업이익 / 매출 | 수익성 추이 |

> ⚠️ DART `som_intake`의 Q4는 연간 누적값이므로 `preprocessor.py`에서 자동으로 분기 차분 처리된다.

---

## 8. company_sensitivity.py 민감도 축 구성

| 축 | 트리거 조건 | 점수 범위 |
|---|---|---|
| 1. `export_fx_sensitivity` | 수출 비중 높거나 export_keyword | ±1 |
| 2. `raw_material_sensitivity` | 소재/화학 역할 또는 원재료 비중 높음 | ±1 |
| 3. `equipment_regulation_sensitivity` | 반도체 장비 역할 + 규제 키워드 | ±1~2 |
| 4. `backend_hbm_memory_demand_sensitivity` | 후공정/HBM 연계 역할 | ±1 |
| 5. `deeptech_loss_rate_sensitivity` | 딥테크·적자·FCF 음수 | ±1~2 |
| 6. `high_debt_credit_spread_sensitivity` | 부채비율 상위 20% | ±1~2 |
| 7. `semicon_cycle_direct_sensitivity` *(신규)* | HBM·후공정·장비·소재 역할 중 하나 이상 | ±1 |
| 8. `market_size_position_sensitivity` *(신규)* | market_size_summary 또는 som_intake 데이터 있을 때 | ±1 |

전체 합산 후 `max(-4, min(4, raw_score))`로 cap.

---

## 9. 포인트

- Macro는 직접 승인/부결를 남발하지 않고, 다른 에이전트 판단의 외부 환경을 보정한다.
- 개인투자자 보고서에서 "왜 valuation 매력에도 보수적이어야 하는지" 또는 "왜 업황 회복이 기술/재무에 우호적인지" 설명하는 근거가 된다.
- **반도체 업황 직접 지표**: `semicon_cycle_regime`이 downturn이면 재고 조정·CAPEX 축소 리스크, recovery이면 AI Capex 수요 강세 수혜 가능성을 Finance/Valuation 해석의 배경으로 제공한다.
- **TAM/SAM/SOM**: `competitiveness_flag=1`이 2년 연속 지속되거나 `som_share_momentum`이 지속 음수이면 구조적 경쟁력 약화 신호로 해석한다. 단독으로 매수/매도를 시사하지 않고 Chair가 "왜 지금 보수적이어야 하는지"를 설명하는 배경으로 사용한다.
- **보조 맥락 원칙**: 반도체 업황 지표와 TAM/SAM/SOM 지표 모두 ±1로 cap되어 있어 단일 지표가 전체 판단을 지배하지 않는다.

---

## 변경 이력

| 날짜 | 변경 파일 | 변경 내용 |
|---|---|---|
| 2026-06-08 | `loader.py` | `market_size_summary`, `som_intake` 키 추가; 보조 로드 함수 2개 추가 |
| 2026-06-08 | `preprocessor.py` | TAM/SAM/SOM 전처리, Q4 차분, 반도체 업황 방향성 플래그 추가 |
| 2026-06-08 | `feature_builder.py` | TAM/SAM/SOM 피처, SOM 분기 모멘텀, semicon_cycle_regime, 종목 수익률 피처 추가 |
| 2026-06-08 | `llm_analyzer.py` | 신규 섹션 breakdown, 조건부 컨텍스트 블록, 출력 키 2개 추가 |
| 2026-06-08 | `decision.py` | semicon_cycle_summary·market_size_flag 추출·주입, summary 문구 보강 |
| 2026-06-08 | `reporter.py` | score_breakdown 섹션 레이블, LLM 분석 섹션 2개 추가 |
| 2026-06-08 | `company_sensitivity.py` | MACRO_INDICATOR_ALIASES 6개 그룹, 민감도 축 2개 추가 |
| 2026-06-08 | `config.yaml` | thresholds 19개, sector_weights.반도체 5개 신규 항목 추가 |