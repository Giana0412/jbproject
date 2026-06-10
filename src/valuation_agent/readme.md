# Valuation Agent README

## 1. 역할

Valuation Agent는 DCF, WACC, Peer Multiples, Football Field, Reverse DCF, Owner Earnings, EPV/Graham 보조지표, 208개 reference universe ML overlay를 결합해 기업의 내재가치와 상대가치를 평가한다. 단순히 "비싸다/싸다"가 아니라, **현재 주가가 어떤 성장률·마진·할인율을 이미 반영하고 있는지**를 설명하는 것이 핵심이다.

finance_agent 산출물을 읽지 않고 valuation 전용 intake 데이터(DART 재무제표, 주가, 발행주식 수, 피어 데이터, 모델링 가정)만으로 독립 실행된다. Chair 최종 리포트의 보조 가치평가 근거와 대시보드 다운로드용 재무모델 산출물로 사용한다.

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

## 2. 모듈 구성

| 파일 | 역할 |
|---|---|
| `__init__.py` | 패키지 진입점. `run_valuation`, `main` export |
| `runner.py` | 전체 파이프라인 오케스트레이터. intake 자동 실행 → WACC → DCF → Peer → ML → Advanced → Scorecard → Dashboard → 산출물 저장 순서로 실행. `opinion` (승인/부결/유보) 결정 포함 |
| `cli.py` | CLI 진입점. `runner.main` 래핑 |
| `schemas.py` | 데이터 클래스 정의. `ValuationContext` (intake 데이터 컨테이너), `ValuationResult` (산출물 컨테이너), `ValuationPaths` (경로 상수) |
| `data_loader.py` | intake 파일 로딩. `load_context`, `has_required_intake`, `intake_quality` 포함. as-of-date 기반 데이터 컷오프 적용, peer_multiples/dilution/fair_value_range 신규 파일 연동 |
| `normalizer.py` | 재무 데이터 정규화 (`normalize_financials`). WACC/DCF용 비율 자동 계산, net_debt·EBITDA·FCF 자체 계산, `historical_cagr`, `latest_row`, `latest_market_snapshot` 포함 |
| `wacc.py` | CAPM 기반 WACC 산정 (`compute_wacc`). net_debt 우선/총부채 보수적 대체, 시가총액 기반 자본가중치 |
| `dcf.py` | DCF 기업가치·지분가치·내재주가 계산 (`build_dcf`). 성장률 fade, terminal value, 희석 후 implied price 포함. `build_sensitivity`로 WACC×terminal growth 25개 격자 민감도 테이블 생성 |
| `multiples.py` | Peer 배수 계산 (`compute_peer_multiples`). PSR/PER/PBR/EV-EBITDA/P-FCF. intake 수집값(KRX+DART+Naver) 우선, live 계산값 병기 |
| `ml_overlay.py` | 설명가능 보조 가치평가 점수 (`build_ml_overlay`). 208개 반도체 reference universe + PSR/Peer percentile + 변동성/MDD 조합, 결정론적(deterministic) 방식. 미래 수익률 예측 모델이 아닌 의사결정 품질 보조 도구 |
| `advanced_valuation.py` | 다중 교차검증 가치평가 (`build_advanced_valuation`). Football Field (방법별 가치 범위표), Reverse DCF (역산 영구성장률/마진), Owner Earnings/EPV, Market Implied Multiples, 종합 점수 계산 |
| `scorecard.py` | 종합 밸류에이션 스코어카드 (`build_valuation_scorecard`). DCF/PSR/ML/Reference Universe/Advanced/유동성·리스크/검증 상태를 가중합. dilution·fair_value_range 데이터 존재 시 가중치 자동 조정 |
| `reporter.py` | Markdown 리포트 생성 (`build_report`). 8개 섹션 구조: 역할·핵심결과·희석분석·Peer Multiple·적정가범위·워크북구조·Chair원칙·검증 |
| `dashboard_payload.py` | 대시보드용 JSON payload 빌드 (`build_dashboard_payload`). 주가 차트, 피어 비교, reference universe, Football Field, Reverse DCF, 희석 정보, 적정가 범위 등 모든 시각화 데이터 포함 |
| `validator.py` | 데이터·모델 일관성 검증 (`validate_valuation`). HIGH/MEDIUM/LOW severity 이슈 분류, WACC 범위 체크, DCF 상태 체크, 희석 위험 체크, workbook 존재 여부 확인. `PASS` / `PASS_WITH_WARNINGS` / `FAIL` 반환 |
| `workbook.py` | Excel workbook 생성. 31개 시트 구성 (대시보드~발표용 원페이지). 투자자용 요약, 재무제표, 주가 차트, WACC/DCF/Peer/민감도/ML/가치범위표/역산 DCF 등 포함 |
| `final_polish.py` | Workbook 프레젠테이션 개선. 한국어 레이블 정규화, 빈 셀 처리, 208개 universe 상대 위치 시각화 시트, 숫자 포맷 통일. 가치 계산값을 수정하지 않고 표시 품질만 개선 |
| `utils.py` | 공통 유틸리티. `to_float`, `safe_div`, `read_json`, `write_json`, `read_csv`, `write_csv`, `pct`, `money_krw_mm` |
| `chair_section.py` | Chair 최종 리포트 삽입용 가치평가 섹션 생성 (`build_valuation_chair_section`, `inject_valuation_section`). valuation metrics JSON을 읽어 WACC/DCF/ML/Advanced 결과를 요약 텍스트로 변환 |

---

## 3. 실행 흐름

```
run_valuation()
 ├─ intake_quality() 확인 → 필요 시 run_valuation_intake() 자동 실행
 ├─ load_context()         → ValuationContext 로딩 (재무/주가/피어/assumptions 등)
 ├─ normalize_financials() → 비율·성장률 계산
 ├─ compute_wacc()         → CAPM WACC
 ├─ build_dcf()            → 5년 projection + terminal value + equity value
 ├─ build_sensitivity()    → WACC×g 25개 격자 민감도
 ├─ compute_peer_multiples() → PSR/PER/PBR/EV-EBITDA
 ├─ build_ml_overlay()     → peer percentile + 208 reference universe 보조점수
 ├─ build_advanced_valuation() → Football Field / Reverse DCF / Owner Earnings
 ├─ validate_valuation()   → 데이터·모델 검증
 ├─ build_valuation_scorecard() → 종합 스코어카드
 ├─ build_dashboard_payload()   → 대시보드 JSON
 ├─ build_report()              → Markdown 리포트
 └─ write_json() × 4 + write_text() → 산출물 저장
```

### CLI 실행

```bash
python -m valuation_agent \
  --company-dir <company_dir> \
  --company <company_name> \
  --field 반도체 \
  --years 5 \
  [--as-of-date 2025-06-30] \
  [--skip-network] \
  [--no-auto-intake]
```

---

## 4. 입력 (intake)

```text
data/반도체/<회사명>/valuation/intake/
├─ normalized_financials.csv              # DART 기반 연간 재무제표
├─ valuation_price_history.csv            # 일별 종가·거래량
├─ valuation_share_count.csv             # 발행주식 수
├─ valuation_peer_input.csv              # 피어 재무·주가 데이터
├─ valuation_assumptions.json            # WACC/DCF 가정값 (beta, rf, growth 등)
├─ valuation_reference_universe_208.csv  # 208개 반도체 reference universe
├─ valuation_reference_universe_summary.json
├─ valuation_peer_multiples_summary.json # KRX+DART+Naver 수집 배수 (PER/PBR/EV-EBITDA)
├─ valuation_dilution.json               # CB/BW/유상증자 희석 분석
└─ valuation_fair_value_range.json       # Peer 배수 기반 적정가 범위
```

---

## 5. 가치평가 핵심 산식

| 구분 | 산식/로직 | 해석 |
|---|---|---|
| Cost of Equity | `rf + beta × MRP` | CAPM. 기본값: rf=3.5%, MRP=6.0%, beta=1.10 |
| After-tax Cost of Debt | `pre_tax_CoD × (1 - tax)` | 기본: pre-tax 5.5%, tax 24% |
| WACC | `E/(D+E) × CoE + D/(D+E) × CoD_after_tax` | 시가총액 우선, 없으면 장부자본으로 보수적 대체 |
| DCF Revenue | `Rev_t = Rev_(t-1) × (1 + g_t)` | 최근 성장률 → terminal growth로 5년 fade |
| FCF | `Revenue × FCF margin` | 최근 3년 평균, 극단값 clip |
| PV FCF | `FCF_t / (1 + WACC)^t` | 명시예측기간 현금흐름 현재가치 |
| Terminal Value | `FCF_n × (1 + g) / (WACC - g)` | Gordon Growth. WACC > g일 때만 유효 |
| Enterprise Value | `ΣPV(FCF) + PV(TV)` | 영업자산가치 |
| Equity Value | `EV - net_debt` | net_debt 없으면 총부채로 보수적 대체 |
| Implied Price | `Equity Value / Shares Outstanding` | 주당 내재가치 |
| Upside/Downside | `Implied Price / Latest Close - 1` | 현재가 대비 가치 괴리율 |
| P/S | `Market Cap / Revenue` | 이익 변동성이 큰 딥테크 보조 multiple |
| Peer percentile | target metric의 peer distribution 내 분위수 | 방향성(높을수록/낮을수록 우호)에 따라 반전 적용 |

---

## 6. Scorecard 가중치

데이터 가용성에 따라 자동으로 가중치가 조정된다.

| Factor | 기본 | dilution+FVR 있을 때 |
|---|---|---|
| DCF 괴리율 | 25% | 20% |
| Peer P/S 상대 매력도 | 15% | 12% |
| 수익성·현금흐름 ML | 15% | 12% |
| 208개 Universe 위치 | 10% | 8% |
| 가치범위표·역산DCF·OE | 20% | 18% |
| 유동성·변동성 리스크 | 10% | 8% |
| 데이터 검증 상태 | 5% | 4% |
| CB/BW 희석 부담 | — | 8% |
| 적정가 범위 위치 | — | 10% |

---

## 7. Workbook 구성 (31개 시트)

| 시트 | 용도 |
|---|---|
| 30_발표용_원페이지 | 발표·심사용 핵심 요약 원페이지 |
| 00_대시보드 | 투자자용 요약 카드, 가치평가 핵심 결과, 차트 |
| 01_사용안내 | 워크북 구조 및 사용법 안내 |
| 02_출처맵 | 데이터 원천·수집 경로 매핑 |
| 03_원천_DART | DART 원천 재무계정 데이터 |
| 04_주가_데이터 | 종가, 이동평균, 수익률, 드로다운, 롤링 변동성, 거래대금 |
| 05_정규재무제표 | 전처리 완료 연간 재무제표 |
| 06_핵심비율 | 수익성·안정성·현금흐름 비율 |
| 07_WACC | CAPM WACC 계산 내역 |
| 08_FCF_추정 | FCF 추정 및 projection 가정 |
| 09_DCF_가치평가 | 5년 DCF projection + terminal value |
| 10_피어비교 | PSR/PER/PBR/EV-EBITDA 상대가치 비교 |
| 11_ML_보조판단 | ML overlay factor 및 composite 점수 |
| 12_민감도 | WACC × terminal growth 25개 격자 민감도 |
| 13_검증체크 | validation 이슈 목록 및 audit trail |
| 14_대시보드_JSON | 대시보드 연동용 JSON payload |
| 15_감사추적 | 데이터 수집·처리 감사 기록 |
| 16_모델링_설계 | DCF/WACC 가정값 및 모델링 설계 기록 |
| 17_투자자요약 | 투자자 관점 핵심 가치평가 요약 |
| 18_밸류에이션_유니버스 | 208개 반도체 reference universe 전체 |
| 19_가치평가_브릿지 | EV → 지분가치 → 주당가치 브릿지 |
| 20_시나리오_요약 | Bull/Base/Bear 시나리오별 가치 범위 |
| 21_품질_커버리지 | 데이터 수집 품질 및 커버리지 현황 |
| 22_종합가치평가 | 방법별 스코어카드 종합 |
| 23_가치범위표 | Football Field (방법별 low/base/high) |
| 24_역산DCF | Reverse DCF (역산 영구성장률·마진) |
| 25_데이터수집현황 | intake 파일별 수집 현황 |
| 26_투자판단_요약 | opinion(승인/부결/유보) 기반 판단 요약 |
| 27_데이터보강_내역 | intake 보강·업데이트 이력 |
| 28_대시보드_연동키 | 대시보드 UI 연동용 키-값 매핑 |
| 29_시장위치_맵 | 208개 universe 내 상대 위치 시각화 |
| 99_표시개선_점검 | final_polish 처리 결과 점검 |

---

## 8. 산출물

```text
data/반도체/<회사명>/valuation/
├─ <company_dir>_valuation_workbook.xlsx      # Excel workbook (31개 시트)
├─ <company_dir>_valuation_metrics.json       # 전체 계산 결과 (WACC/DCF/Peer/ML/Scorecard 등)
├─ <company_dir>_dashboard_payload.json       # 대시보드 시각화용 JSON
├─ <company_dir>_valuation_validation.json    # 검증 결과 (status + issues + audit_trail)
├─ <company_dir>_valuation_report.md          # Markdown 리포트 (8개 섹션)
└─ <company_dir>_source_map.json              # 데이터 원천 경로 매핑
```

### opinion 결정 로직

| 조건 | opinion |
|---|---|
| validation PASS + upside ≥ 20% | 승인 |
| validation PASS + upside ≤ -20% | 부결 |
| 그 외 | 유보·보완요청 |

---

## 9. 검증 체계

`validator.py`는 finance_agent 등 외부 의존 없이 valuation agent 자체 데이터·모델 일관성만 검증한다.

| severity | 주요 체크 항목 |
|---|---|
| HIGH | 정규화 재무제표 없음, DCF 상태 비정상, workbook 미생성, 희석률 20% 초과 |
| MEDIUM | 주요 재무항목 누락, 연도 3년 미만, FCF 음수, WACC 범위 이탈, EV/지분가치 음수, 순차입금 비율 200% 초과, 희석률 10~20% |
| LOW | 주가 요약만 존재, 주가 1년 미만, 최근 주가 누락, 발행주식 수 없음, 시가총액 미산출, 거래대금 없음, 희석 분석 스킵 |

최종 status: `PASS` / `PASS_WITH_WARNINGS` (MEDIUM 이슈 존재) / `FAIL` (HIGH 이슈 존재)

---

## 10. 포인트

- Valuation Agent는 결과 보고서뿐 아니라 **검산 가능한 Excel workbook**을 생성한다.
- DCF 하나만 믿지 않고 peer multiple, football field, reverse DCF, owner earnings, ML overlay로 교차검증한다.
- 개인투자자 관점에서는 "목표주가 하나"보다 "어떤 가정이 현재 주가를 설명하는가"를 보여주는 것이 더 신뢰도 높다.
- `final_polish.py`는 계산값을 건드리지 않고 표시 품질(한국어 레이블, 숫자 포맷, 빈 셀 처리)만 개선한다.
- workbook은 파이프라인이 자동 덮어쓰지 않는다 (`write_enabled: False`). 기존 파일 보존 정책.