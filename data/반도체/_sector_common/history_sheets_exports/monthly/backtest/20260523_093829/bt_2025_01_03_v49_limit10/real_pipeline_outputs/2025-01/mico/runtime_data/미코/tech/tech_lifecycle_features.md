# Technology Lifecycle Features

- company: 미코
- status: OK
- overall_lifecycle_stage: GROWTH
- overall_lifecycle_score: 62.81
- source_patent_csv: `C:\Agent_6.8\data\반도체\_sector_common\history_sheets_exports\monthly\backtest\20260523_093829\bt_2025_01_03_v49_limit10\_runtime_project\2025-01\data\반도체\미코\tech\mico_kipris_bibliographic_normalized.csv`

## Summary
power_thermal_efficiency, semiconductor_materials, process_yield_quality 중심의 최근 특허 출원 밀도가 높아 기술 수명주기는 성장기 신호에 가깝습니다. 다만 논문/산업 리포트/고객 채택 속도 데이터가 없으면 확정이 아니라 특허 기반 추정입니다.

## Keyword Trends
| keyword | stage | score | total | recent | baseline | trend_ratio | reason |
|---|---:|---:|---:|---:|---:|---:|---|
| advanced_packaging | INTRODUCTION_OR_SPARSE | 35.0 | 1 | 0 | 0 | None | 출원 수가 적어 도입기 또는 확인 제한으로 분류합니다. |
| hbm_ai_memory | NO_DATA | 0.0 | 0 | 0 | 0 | None | 특허 출원 추세 데이터가 없습니다. |
| fan_out_wlp | NO_DATA | 0.0 | 0 | 0 | 0 | None | 특허 출원 추세 데이터가 없습니다. |
| bump_rdl_interposer | UNCERTAIN | 40.0 | 15 | 0 | 0 | None | 출원 추세만으로 수명주기 단계를 단정하기 어렵습니다. |
| semiconductor_test | UNCERTAIN | 40.0 | 11 | 0 | 1 | 0.0 | 출원 추세만으로 수명주기 단계를 단정하기 어렵습니다. |
| semiconductor_materials | INTRODUCTION_TO_GROWTH | 65.0 | 9 | 3 | 0 | None | 과거 구간 대비 최근 출원이 새로 확인되어 도입기에서 성장기로 넘어가는 신호입니다. |
| process_yield_quality | STABLE_MATURITY | 50.0 | 24 | 1 | 2 | 0.833 | 최근과 과거 출원 밀도가 유사해 안정적 성숙기 신호로 분류합니다. |
| power_thermal_efficiency | GROWTH | 84.44 | 42 | 4 | 3 | 2.222 | 최근 출원 밀도가 과거 구간보다 뚜렷하게 높아 성장기 신호로 분류합니다. |

## External Signals
- status: NOT_PROVIDED
- summary: 논문/보고서 증가 추세, 산업 리포트 채택 단계, 고객 산업 채택 속도는 외부 CSV가 없어 확인 제한입니다.
