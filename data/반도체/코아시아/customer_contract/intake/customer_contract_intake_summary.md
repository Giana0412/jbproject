# Customer Contract Intake Summary - 코아시아

## 1. 수집 목적

- 주요 매출처, 고객사 계약, 수주잔고, 주요 거래처, 매출채권, 대손충당금, 회수가능성 데이터를 DART 기반으로 수집한다.

- Agent 판단이 아니라 원천 수집과 계산 가능한 proxy 생성까지만 수행한다.

## 2. 상태

- status: `OK`
- years: `[2021, 2022, 2023, 2024, 2025, 2026]`
- stock_code: `045970`
- corp_code: `00271501`
- coverage_ratio: `0.9167`
- warnings/errors: `1` / `0`

## 3. 연도별 핵심 수집 결과

| 연도 | 보고서 | 누락보고서 | 주요고객 | 수주 | 매출채권주석 | 부문정보 | 공급계약공시 | 공급계약검색검증 | IFRS8 10%고객 | 수주가시성 | 계약잔액 | 회수품질 | 대손위험 | DSO(avg) | DSO(proxy) | 대손/AR |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|---|---|---:|---:|---:|
| 2021 | annual,half,q1,q3 | - | True | True | True | True | 0 | 60건 검사 | major_customer_section_detected_no_10pct_value | order_note_found_without_amount | note_detected_value_not_parsed | stable | low | 31.94 | 29.67 | None |
| 2022 | annual,half,q1,q3 | - | True | True | True | True | 0 | 58건 검사 | major_customer_section_detected_no_10pct_value | order_note_found_without_amount | note_detected_value_candidates_only | deteriorating | low | 29.42 | 34.27 | None |
| 2023 | annual,half,q1,q3 | - | True | True | True | True | 0 | 49건 검사 | major_customer_section_detected_no_10pct_value | order_note_found_without_amount | note_detected_value_candidates_only | insufficient | insufficient | None | None | None |
| 2024 | annual,half,q1,q3 | - | True | True | True | True | 0 | 49건 검사 | major_customer_section_detected_no_10pct_value | order_note_found_without_amount | note_detected_value_candidates_only | insufficient | insufficient | None | None | None |
| 2025 | annual,half,q1,q3 | - | True | True | True | True | 0 | 27건 검사 | major_customer_section_detected_no_10pct_value | order_note_found_without_amount | note_detected_value_not_parsed | stable | low | 22.77 | 26.03 | None |
| 2026 | q1 | annual,half,q3 | True | True | True | True | 0 | 19건 검사 | major_customer_section_detected_no_10pct_value | order_note_found_without_amount | note_detected_value_not_parsed | deteriorating | low | 26.89 | 34.01 | None |

## 4. 검증 이슈

- 주요 검증 이슈 없음

## 5. 추가 품질 메모

- `report_integrity`: annual/half/q1/q3가 실제 보고서명과 접수번호 기준으로 맞게 매칭되었는지 기록한다.
- `supply_contract_search_audit`: 단일판매·공급계약 공시가 0건이어도 몇 건의 공시명을 검사했는지 저장한다.
- `customer_concentration.confirmed_value_pct`: 상위 고객 매출액과 총매출액이 명확히 매칭될 때만 채운다. 후보값은 Agent가 확정 지표로 쓰면 안 된다.
- `customer_contract_research_enhancements`: IFRS 8/IFRS 15, 수주잔고 선행지표, DSO 추세, 대손위험 키워드를 intake proxy로 저장한다. 최종 판단은 Agent/Auditor에서 수행한다.

## 6. 연구·공식 기준 기반 추가 필드

- `major_customer_10pct_disclosure`: 단일 외부고객 10% 이상 공시/문맥 탐지. 고객명은 필수 공시가 아닐 수 있으므로 미공시를 오류로 보지 않는다.
- `order_backlog_visibility`: 수주잔고 금액, 수주잔고 미작성 사유, 반복발주 문맥을 분리해 미래 매출 가시성 proxy로 저장한다.
- `contract_balance_metrics`: 계약자산·계약부채·계약잔액·미이행 수행의무 주석과 후보 금액을 저장한다.
- `receivable_collection_quality`: DSO YoY, DSO 3년 평균/변동성, AR 증가율과 매출 증가율 차이를 저장한다.
- `bad_debt_risk_indicators`: 대손충당금/손실충당금/기대신용손실/연령분석/연체 문맥과 대손위험 상태를 저장한다.

## 7. 산식 메모

- `top_customer_concentration`: 상위 고객 매출 / 총매출. 상위 고객 매출액이 명확할 때만 confirmed value로 사용.
- `ar_allowance_ratio`: 대손충당금 / 매출채권. 총액/순액 불확실성을 고려해 reported AR 기준과 estimated gross AR 기준을 함께 저장.
- `dso_average_ar_days`: 평균 매출채권 / 매출액 * 기간일수. 신용매출이 없으면 총매출액 proxy.
- `dso_ending_ar_days_proxy`: 기말 매출채권 / 매출액 * 기간일수. 평균 매출채권이 없을 때 보조 proxy.
- `major_customer_10pct_disclosure`: IFRS 8 기준 단일 외부고객 매출 10% 이상 공시/문맥 탐지. 고객명은 필수 공개가 아닐 수 있음.
- `order_backlog_visibility`: 수주잔고 금액, 수주잔고 미작성 사유, 반복발주 문맥을 분리 저장해 미래 매출 가시성 proxy로 사용.
- `contract_balance_metrics`: IFRS 15 기준 계약자산·계약부채·계약잔액·미이행 수행의무 문맥 및 후보 금액 저장.
- `receivable_collection_quality`: DSO 전년 대비 변화, 3년 평균/변동성, 매출채권 증가율과 매출 증가율 차이로 회수 품질 proxy 생성.
- `bad_debt_risk_indicators`: 대손충당금/손실충당금/기대신용손실/연령분석/연체 문맥과 충당금 추세를 저장.
