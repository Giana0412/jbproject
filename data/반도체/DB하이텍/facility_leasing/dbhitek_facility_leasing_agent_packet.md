# Facility & Leasing Agent Packet - DB하이텍

- status: `READY_WITH_FACILITY_LEASING_INTAKE`
- company_dir: `dbhitek`
- stock_code: `000990`
- domain_label: `positive`
- domain_signal: `0.65`

## Summary
DB하이텍 Facility & Leasing Agent는 최신 Facility Leasing Intake manifest와 output_files CSV/JSON을 읽어 CAPEX, PPE/유형자산, 사용권자산·리스부채, 설비주석 evidence를 평가했습니다. domain_label=positive, domain_signal=0.65입니다.

## Key findings
- CAPEX metrics found for 6 rows; latest_capex_to_revenue_pct=10.7.
- PPE/lease asset metrics found for 105 rows.
- Facility note evidence events found: 144 rows.

## Key risks
- 외부 설비 가격/G2B reference는 제외되어 잔존가치·회수가능성은 DART proxy 기반입니다.

## Required follow-ups
- 없음

## Metric snapshots
| metric | value | unit | period |
|---|---:|---|---|
| source_event_found_rows | 144 | rows | 2021~latest |
| capex_found_rows | 6 | rows | 2021~latest |
| latest_capex_amount | 40102306032.0 | KRW | 2026 |
| latest_capex_to_revenue_pct | 10.7 | % | 2026 |
| latest_ppe_amount | 1224657920258.0 | KRW | 2026 |
| lease_note_year_count | 6 | years | 2021~latest |
