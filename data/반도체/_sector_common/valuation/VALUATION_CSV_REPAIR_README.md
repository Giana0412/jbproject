# Valuation Intake CSV Repair Patch

- 기존 값이 있는 valuation/intake CSV는 `data/반도체/<기업명>/valuation/intake`로 복원했습니다.
- 공식 원천이 없어 0행이던 CSV는 숫자를 임의 생성하지 않고 `NO_SOURCE_DATA_OR_NOT_APPLICABLE` 상태 행으로 채웠습니다.
- 기업별 통합 CSV 3종을 추가했습니다: `<기업명>_밸류에이션_재무.csv`, `<기업명>_밸류에이션_시장.csv`, `<기업명>_밸류에이션_평가.csv`.
- `valuation_intake_manifest.json`에는 `outputs.all_csv_files`, `csv_repair_patch`, `valuation_csv_inventory.csv`가 추가되었습니다.
- 예전 `*_valuation_workbook.xlsx` 파일도 `data/반도체/<기업명>/valuation/` 아래에 복구했습니다.
