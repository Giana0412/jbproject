# Valuation Intake README

## 1. 목적

`valuation_intake`는 AlphaProve Valuation Agent의 원천 데이터 계층이다. DART 재무제표, 주가, 발행주식수, peer multiple, CB/BW 희석 분석, 적정가 범위, 208개 reference universe, market snapshot을 결합해 DCF/WACC/Peer/Football Field/Reverse DCF/Owner Earnings가 돌아갈 수 있는 정형 입력을 만든다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체 공통 거시·시장 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 전체 공유 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트 공유 식별자 | `company.yaml`, ticker, corp_code, company_dir |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트 산출물 | `finance/`, `valuation/`, `market/`, `tech/`, `issue/`, `macro/`, `auditor/`, `chair/` |

## 2. 현재 30개 기업 적용 범위

아래 표는 official 30개 기업의 valuation intake manifest 기준이다. legacy duplicate `sfa`는 제외했다.

| 기업               | company_dir      | status   |   재무연도 |   가격행 | 가격기간              |   peer |   reference |   focus |   DART계정 |
|:-------------------|:-----------------|:---------|-----------:|---------:|:----------------------|-------:|------------:|--------:|-----------:|
| DB하이텍           | dbhitek          | OK       |          4 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| GST                | gst              | OK       |          4 |     1164 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| ISC                | isc              | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| LX세미콘           | lxsemicon        | OK       |          4 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| SFA반도체          | sfa_semicon      | OK       |          5 |     1320 | 2021-01-04~2026-05-27 |      5 |         208 |      40 |        765 |
| 가온칩스           | gaochips         | OK       |          3 |      824 | 2022-05-20~2025-09-30 |      5 |         208 |      40 |          0 |
| 네패스             | nepes            | OK       |          4 |     1097 | 2021-01-04~2025-06-30 |      5 |         208 |      40 |          0 |
| 넥스틴             | nextin           | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 덕산테코피아       | duksan           | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 동진쎄미켐         | dongjin_semichem | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 두산테스나         | doosan_tesna     | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 리노공업           | leeno            | OK       |          4 |     1153 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 미코               | mico             | OK       |          4 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 솔브레인           | soulbrain        | OK       |          5 |     1318 | 2021-01-04~2026-05-27 |      5 |         208 |      40 |        771 |
| 어보브반도체       | abov             | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 에스티아이         | sti              | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 엘티씨             | ltc              | OK       |          3 |     1161 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 원익IPS            | wonik_ips        | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 원익머트리얼즈     | wonik_materials  | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 월덱스             | woldex           | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 유진테크           | eugene_tech      | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 이엔에프테크놀로지 | enf_tech         | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 제주반도체         | jeju_semicon     | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 코아시아           | coasia           | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 테스               | tes              | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 텔레칩스           | telechips        | OK       |          5 |     1162 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 티씨케이           | tck              | OK       |          5 |     1161 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 피에스케이         | psk              | OK       |          5 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 한미반도체         | hanmi            | OK       |          3 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |
| 한솔케미칼         | hansol           | OK       |          3 |     1163 | 2021-01-04~2025-09-30 |      5 |         208 |      40 |          0 |

## 3. 수집 데이터 및 산출 파일

### 3-1. 기존 데이터 (runner.py 기본)

| 데이터 | 파일 | 사용 목적 |
|---|---|---|
| raw DART accounts | `valuation_raw_dart_accounts.csv` | 계정 원문 보존, 전처리 추적 |
| normalized financials | `valuation_normalized_financials.csv` | DCF base year, revenue growth, margin, FCF, balance sheet |
| price history | `valuation_price_history.csv` | latest close, return, volatility, MDD, market cap, liquidity |
| share count | `valuation_share_count.csv` | 주당가치, market cap, WACC equity weight |
| market snapshot | `valuation_market_snapshot.csv/json` | Naver PER/PBR/EPS/BPS + DART 보완 derived metrics |
| peer input | `valuation_peer_input.csv` | DART/가격 기반 peer 5개 기본 재무/가격 데이터 |
| reference universe 208 | `valuation_reference_universe_208.csv` | 208개 반도체 비교군 valuation/credit proxy 위치 |
| focus universe 40 | `valuation_reference_universe_focus.csv` | 가까운 peer group 비교 (target + 동일 peer group + focal 5) |
| assumptions | `valuation_assumptions.json` | WACC, terminal growth, projection years, tax rate 등 기본값 |

### 3-2. 신규 추가 데이터 (peer_multiples · dilution · fair_value_range)

| 데이터 | 파일 | 출처 | 사용 목적 |
|---|---|---|---|
| peer multiples (PER/PBR/EV/EBITDA) | `valuation_peer_multiples.csv` | KRX + DART + Naver | peer 30개 배수 수집 및 대상기업 배수 산출 |
| peer multiples summary | `valuation_peer_multiples_summary.json` | 위 기반 계산 | peer 평균 배수, 적정 EV/시총, exit multiple |
| CB/BW/유상증자/SO 명세 | `valuation_dilution_securities.csv` | DART 주요사항보고서 | 전환·행사 가능 주식수 원천 명세 |
| 희석률 + 밸류에이션 영향 | `valuation_dilution.json` | 위 기반 계산 | 잠재신주수, 희석률, EPS 희석, 희석 PER |
| 적정가 범위 | `valuation_fair_value_range.json` | peer_multiples + dilution | 하단(보수적) ~ 상단(낙관적) 적정 주가 범위 |

### 3-3. eval_enhancer 생성 파일 (enhance_valuation_intake_outputs)

| 파일 | 내용 |
|---|---|
| `financials_normalized.csv` | Valuation Agent 공통 컬럼 기준 정규화 재무제표 |
| `price_history.csv` | as_of_date 필터 적용 가격 history |
| `shares_outstanding.csv` | CB/BW 잠재신주 포함 희석 주식수 (dilution.json 연동) |
| `dilution_events.csv` | CB/BW/유상증자 이벤트 명세 (dilution_securities 기반) |
| `peer_multiples.csv` | valuation_peer_multiples.csv 우선 참조로 통일 |
| `valuation_assumptions.csv` | WACC/terminal growth 가정값 테이블 |
| `dcf_inputs.json` | FCF 기반 단순 DCF fallback 입력값 |
| `relative_valuation_inputs.json` | peer median 배수 기반 상대가치 입력값 |
| `company_profile.json` | 회사 식별자, field, sector, as_of_date |

## 4. 전처리 상세

1. **DART 계정 정규화**: 계정명이 회사별로 달라도 매출, 영업이익, 순이익, 자산, 부채, 자본, 현금, 단기/장기차입금, 영업현금흐름, CAPEX, FCF, EBITDA 필드로 통일한다. *(단기차입금·장기차입금 파싱 추가됨)*
2. **재무연도 정렬**: 최신 가용 사업연도를 DCF base year로 사용하고, 최근 3년 평균 성장률/마진을 forecast assumption 기본값으로 사용한다.
3. **가격 history 절단**: 평가 기준일 이후 가격을 제거해 look-ahead bias를 방지한다.
4. **발행주식수 정합성**: share count가 있으면 market cap과 implied price를 계산하고, 없으면 workbook/validation에서 경고를 남긴다.
5. **peer multiple 수집**: KRX REST API → DART fnlttSinglAcntAll → Naver Finance 순서로 최대 30개 peer의 PER/PBR/EV/EBITDA를 수집한다.
6. **CB/BW 희석 분석**: DART 주요사항보고서(전환사채, 신주인수권부사채, 신주발행)를 파싱해 잠재신주수를 계산한다. 희석률은 기존 주식수 대비/희석 후 지분 두 가지로 표기한다.
7. **적정가 범위 산출**: Peer 평균 EV/EBITDA(주) 또는 PER(보조) 기준으로 보수적 하단(Peer × 80%, fully diluted)과 낙관적 상단(Peer × 100~120%, basic shares)을 산출한다.
8. **enterprise value 계산**: market cap + (단기차입금 + 장기차입금 − 현금). market cap이 None이면 enterprise_value도 None으로 처리해 NameError/TypeError를 방지한다. *(버그 수정)*
9. **reference universe 연결**: 208개 feature matrix와 overlay candidate를 읽어 valuation proxy score, credit risk score를 workbook에 연결한다.
10. **품질 진단**: 가격행 0, share count 결측, WACC 수학 불능, terminal growth ≥ WACC 같은 치명 조건을 validation JSON에 남긴다.

## 5. 가치평가 핵심 산식

| 구분 | 산식 | 해석 |
|---|---|---|
| Cost of Equity | `rf + β × MRP` | CAPM. 기본값 rf=3.5%, MRP=6.0%, β=1.10 |
| After-tax Cost of Debt | `kd × (1 − t)` | 기본 pre-tax kd=5.5%, t=24% |
| WACC | `E/(D+E) × CoE + D/(D+E) × CoD` | market cap 우선, 없으면 장부자본 |
| EBITDA | `영업이익 + 감가상각비 + 무형자산상각비` | DART CFS에서 직접 파싱 |
| Net Debt | `단기차입금 + 장기차입금 − 현금` | DART BS 계정 직접 파싱 |
| Enterprise Value | `Market Cap + Net Debt` | EV/EBITDA 배수 기반 |
| DCF FCF | `Revenue × FCF margin` | 최근 3년 FCF margin fade |
| Terminal Value | `FCF_n × (1+g) / (WACC−g)` | Gordon Growth. WACC > g 조건 필수 |
| Equity Value | `ΣPV(FCF) + PV(TV) + Cash − Debt` | |
| Implied Price (Basic) | `Equity Value / 현재 발행주식수` | 상단 산출 기준 |
| Implied Price (Diluted) | `Equity Value / (현재주식 + 잠재신주)` | 하단 산출 기준 |
| EPS Dilution | `(Diluted EPS / Basic EPS − 1) × 100` | CB/BW/SO 전환 시 EPS 감소율 |
| Diluted PER | `현재주가 / Diluted EPS` | 희석 후 실질 PER |
| Peer Avg EV/EBITDA | `Σ(peer EV) / Σ(peer EBITDA)` | 동종기업 배수 평균 |
| Implied EV (Peer) | `대상 EBITDA × Peer avg EV/EBITDA` | 피어 배수 기반 적정 EV |
| Floor Price | `(Implied EV − Net Debt) × 80% / Diluted shares` | 보수적 하단 주가 |
| Ceiling Price | `(Implied EV − Net Debt) × 100~120% / Basic shares` | 낙관적 상단 주가 |
| Exit Multiple | `예상 순이익 × (1+g)^n × Peer avg PER` | n년 후 상장/회수 시점 가치 |

## 6. 환경변수

| 변수 | 기본값 | 설명 |
|---|---|---|
| `DART_API_KEY` | (필수) | OpenDART API 키. 없으면 재무/희석 수집 스킵 |
| `VALUATION_RISK_FREE_RATE` | `0.035` | 무위험수익률 |
| `VALUATION_MARKET_RISK_PREMIUM` | `0.060` | 시장위험프리미엄 |
| `VALUATION_DEFAULT_BETA` | `1.10` | 기본 베타 (가격 변동성으로 대체 가능) |
| `VALUATION_PRETAX_COST_OF_DEBT` | `0.055` | 세전 차입비용 |
| `VALUATION_TAX_RATE` | `0.24` | 법인세율 |
| `VALUATION_TERMINAL_GROWTH` | `0.015` | 영구 성장률 |
| `VALUATION_PROJECTION_YEARS` | `5` | DCF 명시예측기간 |
| `VALUATION_FLOOR_DISCOUNT` | `0.20` | 적정가 하단 할인율 (20%) |
| `VALUATION_CEILING_PREMIUM` | `0.0` | 적정가 상단 할증률 (기술력 우수 기업은 0.10~0.20) |
| `VALUATION_PEER_WORKERS` | `4` | peer 병렬 수집 worker 수 |
| `VALUATION_AS_OF_DATE` | (없으면 오늘) | eval 기준일. 이후 데이터 cut |
| `VALUATION_START_DATE` | `2021-01-01` | 수집 시작일 |

## 7. 실행 방법

```bash
# 기본 실행
python -m data_intake.valuation_intake.runner \
  --company-dir hanmi \
  --company 한미반도체

# 네트워크 없이 로컬 fallback만 사용
python -m data_intake.valuation_intake.runner \
  --company-dir hanmi \
  --company 한미반도체 \
  --skip-network

# 적정가 상단에 기술력 할증 10% 적용
VALUATION_CEILING_PREMIUM=0.10 \
python -m data_intake.valuation_intake.runner \
  --company-dir hanmi \
  --company 한미반도체
```

## 8. valuation workbook 시트 구조

| 시트 | 용도 |
|:---|:---|
| 00_대시보드 | 핵심 가치평가 지표 요약 |
| 01_사용안내 | 파일 구조 및 사용법 |
| 02_출처맵 | intake 파일 → 시트 연결 맵 |
| 03_원천_DART | raw DART 계정 원문 |
| 04_주가_데이터 | 가격 history, MA, 변동성 |
| 05_정규재무제표 | normalized FS |
| 06_핵심비율 | PER/PBR/PSR/ROE/ROA/부채비율 |
| 07_WACC | CAPM CoE, CoD, WACC 계산 |
| 08_FCF_추정 | FCF projection 5개년 |
| 09_DCF_가치평가 | DCF/TV/Equity Value/Implied Price |
| 10_피어비교 | Peer PER/PBR/EV/EBITDA 수집값 + 평균 |
| 11_ML_보조판단 | 208개 universe proxy score 위치 |
| 12_민감도 | WACC × g 2D sensitivity table |
| 13_검증체크 | 수식 오류, 극단값, 데이터 공백 체크 |
| 14_대시보드_JSON | dashboard_payload.json 원문 |
| 15_감사추적 | 수집/계산 이력 log |
| 16_모델링_설계 | workbook archetype 설계 기록 |
| 17_투자자요약 | 1-page 투자자 요약 |
| 18_밸류에이션_유니버스 | reference universe 208 |
| 19_가치평가_브릿지 | Basic → Diluted 가치 브릿지 |
| 20_시나리오_요약 | Bear/Base/Bull 시나리오 |
| 21_품질_커버리지 | 데이터 수집 현황 및 커버리지 |

## 9. 산출물 경로

```text
data/반도체/<회사명>/valuation/intake/
  valuation_intake_manifest.json          ← 전체 파이프라인 결과 요약
  valuation_raw_dart_accounts.csv
  valuation_normalized_financials.csv
  valuation_price_history.csv
  valuation_share_count.csv
  valuation_market_snapshot.csv / .json
  valuation_peer_input.csv                ← 기본 peer 재무/가격 데이터
  valuation_peer_multiples.csv            ← PER/PBR/EV/EBITDA 수집값 (신규)
  valuation_peer_multiples_summary.json   ← peer 평균 배수 + 적정 시총 (신규)
  valuation_dilution_securities.csv       ← CB/BW/유상증자 개별 명세 (신규)
  valuation_dilution.json                 ← 희석률 + EPS 희석 + 희석 PER (신규)
  valuation_fair_value_range.json         ← 하단/상단 적정가 범위 (신규)
  valuation_assumptions.json
  valuation_source_map.json
  valuation_reference_universe_208.csv
  valuation_reference_universe_focus.csv
  valuation_reference_universe_summary.json
  financials_normalized.csv               ← eval_enhancer 정규화
  price_history.csv
  shares_outstanding.csv                  ← dilution.json 연동 희석 주식수
  dilution_events.csv
  peer_multiples.csv
  valuation_assumptions.csv
  dcf_inputs.json
  relative_valuation_inputs.json
  company_profile.json

data/반도체/<회사명>/valuation/
  <company_dir>_valuation_workbook.xlsx
  <company_dir>_valuation_metrics.json
  <company_dir>_dashboard_payload.json
  <company_dir>_valuation_validation.json
  <company_dir>_valuation_report.md
```

## 10. 핵심 포인트

- Valuation Intake는 단순 숫자 수집이 아니라 **DCF를 실제로 돌릴 수 있는 데이터 모델**을 만든다.
- 30개 기업 전체에 적용되어 발표용 5개 기업에만 최적화된 구조가 아니다.
- 208개 reference universe + live peer 30개 + CB/BW 희석 + 적정가 범위를 결합해 **"상대가치 + 내재가치 + 희석 위험 + ML 보조점검"** 을 동시에 수행한다.
- `sources.py`의 `enrich_market_snapshot_with_derived_metrics`는 `market_cap=None` 시에도 안전하게 처리된다. *(버그 수정)*
- `eval_enhancer.py`의 `shares_outstanding.csv`는 `valuation_dilution.json`에서 CB/BW 잠재신주수를 자동으로 보완한다.