# Macro Intake / Macro Agent 보강 리포트 (2026-06-10)

## 목적
기획안 Step 2의 Macro 담당 항목인 시장성(TAM/SAM/SOM, 반도체 세부시장 성장성)과 반도체 경기 민감도를 zip 내부 데이터 구조에 실제로 연결하기 위해 보강했다.

## 보강 원칙
- 원본 `som_intake_20260608.csv`는 삭제하지 않고 유지했다.
- 수치가 없는 Q2/Q3 분기값은 임의 추정하지 않았다.
- SOM 보강은 zip 내부 Finance DART 재무 CSV의 연간 사업보고서(Q4 누적)와 2026년 1분기보고서(Q1) 값만 재사용했다.
- TAM/SAM은 WSTS/SIA 공개 보도자료 기반 수동 CSV로 저장했다.
- BUY/HOLD/SELL 투자추천형 레거시 라벨은 Macro compact packet 및 신규 Macro Agent 산출물에서 제거했다.

## 새로 생성/갱신한 핵심 파일

### Sector common macro
- `data/반도체/_sector_common/macro/tam_global_manual.csv`
- `data/반도체/_sector_common/macro/sam_global_manual.csv`
- `data/반도체/_sector_common/macro/tam_raw_20260610.csv`
- `data/반도체/_sector_common/macro/sam_raw_20260610.csv`
- `data/반도체/_sector_common/macro/som_raw_20260610.csv`
- `data/반도체/_sector_common/macro/market_size_summary_20260610.csv`
- `data/반도체/_sector_common/macro/market_size_summary_20260610.json`
- `data/반도체/_sector_common/macro/company_macro_sensitivity_template.csv`
- `data/반도체/_sector_common/macro/company_sensitivity_external.csv`
- `data/반도체/_sector_common/macro/semiconductor_cycle_daily_20260610.csv`
- `data/반도체/_sector_common/macro/semiconductor_cycle_data_20260610.csv`
- `data/반도체/_sector_common/macro/macro_som_qc_20260610.csv`
- `data/반도체/_sector_common/macro/macro_fix_qc_20260610.json`
- `data/반도체/_sector_common/macro/macro_agent_run_summary_20260610.csv`

### Company-level macro intake
각 30개 기업에 다음 파일을 생성했다.
- `data/반도체/<기업명>/macro/intake/som_intake_20260610.csv`
- `data/반도체/<기업명>/macro/intake/macro_intake_manifest.json` QC 필드 갱신

### Company-level macro agent output
각 30개 기업에 다음 파일을 생성했다.
- `data/반도체/<기업명>/macro/macro_signal_20260610.json`
- `data/반도체/<기업명>/macro/macro_signal_20260610.csv`
- `data/반도체/<기업명>/macro/macro_report_20260610.md`
- `data/반도체/<기업명>/macro/<company_dir>_macro.json`
- `data/반도체/<기업명>/macro/<company_dir>_macro_agent_packet.json`

## QC 요약
- 30개사 `som_intake_20260610.csv` 생성 완료.
- 전체 SOM 600행 중 수치가 하나 이상 존재하는 행은 221행으로 증가했다.
- 27개사의 완전 결측 상태를 해소했으며, 각 결측 회사는 연간 Q4 누적값 2021~2025와 2026Q1 값을 보강했다.
- 남은 379행은 대부분 Q2/Q3 분기 누적 공시값이 없어 보수적으로 결측 유지했다.
- `company_macro_sensitivity_template.csv`는 30개사 전체로 확장했다.
- `company_sensitivity_external.csv`는 30개사 전체에 대해 이자성차입금/자산 비율을 Finance DART CSV에서 계산해 채웠다. 수출비중, 원재료비중, 중국매출비중, 외화부채비중은 명시 근거가 없어 비워두었다.
- `market_size_summary_20260610.csv`는 2024~2025 연간 기준 30개사 × 2개년 = 60행으로 생성했다.
- Macro Agent 신규 산출물은 30개사 모두 생성했고, 신호 분포는 APPROVE 7개, REVIEW_REQUEST 23개다.
- 신규 산출물과 compact packet에서 BUY/HOLD/SELL 기본 라벨을 제거했다.

## 코드 보강
- `src/macro_agent/loader.py`: `market_size_summary`와 회사별 `som_intake`를 company-aware 방식으로 로드하도록 보강했다.
- `src/macro_agent/runner.py`: 회사별 실행 시 `MACRO_COMPANY_DIR`, `MACRO_COMPANY_NAME` 환경 변수를 세팅하도록 보강했다.
- `src/macro_agent/company_sensitivity.py`: 실제 위치인 `data/반도체/_sector_common/macro/company_sensitivity_external.csv`를 읽도록 경로를 추가했다.
- `src/macro_agent/llm_analyzer.py`: `use_llm=False` 실행 시 openai 패키지가 없어도 import 단계에서 죽지 않도록 optional import 처리했다.
- `src/macro_agent/preprocessor.py`: `Q1`, `Q2`, `Q3`, `Q4` 문자열 quarter를 안전하게 파싱하도록 수정했다.

## 남겨둔 한계
- Q2/Q3 분기별 SOM은 로컬 DART 분기 누적값이 없는 기업에서는 임의 배분하지 않았다.
- WSTS/SIA 공개 텍스트에서 절대값이 공개되지 않은 SAM 세그먼트는 성장률만 저장했다.
- 장비·소재·후공정 기업은 WSTS 제품 세그먼트와 직접 1:1 매핑되지 않으므로 `sam_mapping_quality=tam_only_value_chain_proxy_no_direct_wsts_sam`으로 표시했다.
