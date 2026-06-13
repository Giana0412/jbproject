# Macro Agent Report - SFA반도체

- 기준일: 20260610
- Macro 신호: **유보·보완요청** (`REVIEW_REQUEST`)
- 점수: **60.0/100**

## 핵심 근거
- SIA/WSTS 기반 글로벌 반도체 TAM은 2025년 7,917억 달러, WSTS Spring 2026 기준 2026년 1.51조 달러 전망으로 업황 배경은 우호적입니다.
- 이자성차입금/자산 비율이 5.9%로 금리 민감도 부담이 상대적으로 낮습니다.
- WSTS 2026 전망에서 Memory는 8,000억 달러 이상, Logic은 37% 성장률이 제시되어 AI/HBM 중심 업황 민감도가 커졌습니다.

## 데이터 갭 / 주의사항
- 최근 연간 SOM 매출 proxy가 전년 대비 -8.9% 감소했습니다.
- 장비·소재·후공정 기업은 WSTS 제품 세그먼트와 직접 1:1 매핑되지 않아 TAM 중심 proxy로 해석합니다.
- 회사별 SOM 분기 파일에서 14개 행은 실제 분기값이 없어 보수적으로 결측 유지했습니다.

## 사용 파일
- `data/반도체/SFA반도체/macro/intake/som_intake_20260610.csv`
- `data/반도체/_sector_common/macro/market_size_summary_20260610.csv`
- `data/반도체/_sector_common/macro/company_macro_sensitivity_template.csv`