# Facility & Leasing Agent Packet - 텔레칩스

- status: `READY_WITH_FACILITY_LEASING_INTAKE`
- company_dir: `telechips`
- stock_code: `054450`
- domain_label: `neutral`
- domain_signal: `0.28`

## Summary
텔레칩스 Facility & Leasing Agent는 최신 Facility Leasing Intake manifest와 output_files CSV/JSON을 읽어 CAPEX, PPE/유형자산, 사용권자산·리스부채, 설비주석 evidence를 평가했습니다. domain_label=neutral, domain_signal=0.28입니다.

## Key findings
- PPE/lease asset metrics found for 144 rows.
- Facility note evidence events found: 144 rows.

## Key risks
- CAPEX 현금흐름/유형자산 취득 계정이 충분히 확인되지 않았습니다.
- 외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다.

## Required follow-ups
- 최근 사업보고서 주석과 현금흐름표에서 설비투자 목적·금액·일정을 확인해야 합니다.

## Metric snapshots
| metric | value | unit | period |
|---|---:|---|---|
| source_event_found_rows | 144 | rows | 2021~latest |
| capex_found_rows | 0 | rows | 2021~latest |
| latest_capex_amount |  | KRW | latest |
| latest_capex_to_revenue_pct |  | % | latest |
| latest_ppe_amount |  | KRW | latest |
| lease_note_year_count | 6 | years | 2021~latest |
