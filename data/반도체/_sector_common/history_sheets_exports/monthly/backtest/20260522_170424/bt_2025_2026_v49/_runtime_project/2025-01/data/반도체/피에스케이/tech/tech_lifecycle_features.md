# Technology Lifecycle Features

- company: 피에스케이
- status: OK
- overall_lifecycle_stage: GROWTH
- overall_lifecycle_score: 81.25
- source_patent_csv: `C:\Agent_6.8\data\반도체\_sector_common\history_sheets_exports\monthly\backtest\20260522_170424\bt_2025_2026_v49\_runtime_project\2025-01\data\반도체\피에스케이\tech\psk_kipris_bibliographic_normalized.csv`

## Summary
bump_rdl_interposer, process_yield_quality, power_thermal_efficiency 중심의 최근 특허 출원 밀도가 높아 기술 수명주기는 성장기 신호에 가깝습니다. 다만 논문/산업 리포트/고객 채택 속도 데이터가 없으면 확정이 아니라 특허 기반 추정입니다.

## Keyword Trends
| keyword | stage | score | total | recent | baseline | trend_ratio | reason |
|---|---:|---:|---:|---:|---:|---:|---|
| advanced_packaging | NO_DATA | 0.0 | 0 | 0 | 0 | None | 특허 출원 추세 데이터가 없습니다. |
| hbm_ai_memory | NO_DATA | 0.0 | 0 | 0 | 0 | None | 특허 출원 추세 데이터가 없습니다. |
| fan_out_wlp | NO_DATA | 0.0 | 0 | 0 | 0 | None | 특허 출원 추세 데이터가 없습니다. |
| bump_rdl_interposer | GROWTH | 90.0 | 21 | 14 | 6 | 3.889 | 최근 출원 밀도가 과거 구간보다 뚜렷하게 높아 성장기 신호로 분류합니다. |
| semiconductor_test | INTRODUCTION_OR_SPARSE | 35.0 | 1 | 1 | 0 | None | 출원 수가 적어 도입기 또는 확인 제한으로 분류합니다. |
| semiconductor_materials | INTRODUCTION_OR_SPARSE | 35.0 | 1 | 1 | 0 | None | 출원 수가 적어 도입기 또는 확인 제한으로 분류합니다. |
| process_yield_quality | GROWTH | 90.0 | 13 | 8 | 5 | 2.667 | 최근 출원 밀도가 과거 구간보다 뚜렷하게 높아 성장기 신호로 분류합니다. |
| power_thermal_efficiency | DECLINE_OR_SHIFT | 30.0 | 4 | 1 | 3 | 0.556 | 과거 대비 최근 출원 밀도가 약해져 쇠퇴 또는 기술 전환 신호로 분류합니다. |

## External Signals
- status: NOT_PROVIDED
- summary: 논문/보고서 증가 추세, 산업 리포트 채택 단계, 고객 산업 채택 속도는 외부 CSV가 없어 확인 제한입니다.
