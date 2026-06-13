
# Customer Contract Intake README

`data_intake/customer_contract_intake`는 고객사·수주·공급계약·매출채권 회수가능성 데이터를 수집해 Customer Contract Agent가 사용할 normalized payload를 생성하는 Intake 모듈이다. 이 단계는 최종 승인/부결을 판단하지 않고, DART 원천 수집과 계산 가능한 proxy 생성까지만 담당한다.

## 1. 목적

Customer Contract Intake는 JB Future Deal Screening AI에서 다음 질문에 답하기 위한 원천 데이터를 모은다.

| 질문 | 수집 데이터 | 계열사 활용 |
|---|---|---|
| 주요 고객에게 매출이 집중되어 있는가 | 주요 고객/주요 거래처, IFRS 8 10% 고객 공시 여부 | 전북은행·광주은행의 상환재원 안정성, 지주 그룹 리스크 |
| 수주와 매출 전환 가능성이 있는가 | 수주잔고, 반복 발주, 수주현황 미작성 사유 | JB인베스트먼트 사업화 proof, 캐피탈 상환재원 보조 |
| 공식 공급계약 공시가 있는가 | 단일판매·공급계약, 수주·납품 공시 | 고객 채택, 매출 파이프라인, 후속 실사 자료 |
| 매출채권 회수 가능성은 어떤가 | 매출채권, 대손충당금, DSO, DSO 추세 | 은행·캐피탈 여신 보완조건 |
| 계약 기반 매출 전환 근거가 있는가 | 계약자산, 계약부채, 계약잔액, 미이행 수행의무 | 투자·여신·그룹 배분의 정성 보조근거 |

## 2. 전체 구조

```mermaid
flowchart TD
    A["company_dir / company / stock_code"] --> B["corp_code 해석\nOpenDART corp code"]
    B --> C["정기보고서 검색\n사업보고서·반기·1분기·3분기"]
    C --> D["document.xml 다운로드\nZIP → XML → plain text"]
    D --> E["주요고객·수주·매출채권·부문정보 snippet 추출"]

    B --> F["공급계약 공시 검색\nB001 주요사항보고서 + I001 수시공시 + 전체공시명 보조검색"]
    B --> G["전체 재무제표 API\n매출액·매출채권·대손충당금"]

    E --> H["customer_concentration 후보\n확정값은 보수적으로 null"]
    F --> I["supply_contract_search_audit\n검사 건수·미검출 사유"]
    G --> J["receivable_collection_metrics\nDSO·대손/AR"]

    H --> K["research_enhancements\nIFRS8·IFRS15·수주가시성·회수품질·대손위험"]
    I --> K
    J --> K

    K --> L["customer_contract_normalized.json"]
    K --> M["customer_contract_intake_manifest.json"]
    K --> N["customer_contract_source_map.json"]
    K --> O["customer_contract_intake_summary.md"]
    L --> P["Customer Contract Agent"]
```

## 3. 수집 원천

| 원천 | 수집 대상 | 처리 방식 |
|---|---|---|
| OpenDART 공시검색 | 정기보고서, 주요사항보고서, 거래소 수시공시 | `corp_code`, 기간, 공시유형으로 조회 |
| OpenDART document.xml | 사업보고서·분기/반기보고서 원문 | ZIP binary를 받아 XML plain text로 변환 |
| OpenDART 전체 재무제표 | 매출액, 매출채권, 대손충당금 | `fnlttSinglAcntAll` 계정명 후보 매칭 |
| DART 사업보고서 본문 | 주요 매출처, 주요 고객, 수주상황, 영업부문 | keyword window snippet 추출 |
| 수시공시 제목 | 단일판매·공급계약, 수주, 납품 | B001/I001 및 전체공시명 보조검색 |

## 4. 주요 산식과 proxy

| 필드 | 산식 또는 기준 | 의미 |
|---|---|---|
| `top_customer_concentration` | 상위 고객 매출 / 총매출 | 상위 고객 매출액과 총매출액이 명확할 때만 확정값 사용 |
| `major_customer_10pct_disclosure` | IFRS 8 단일 외부고객 10% 이상 공시 여부 | 고객명은 필수 공개가 아닐 수 있으므로 미공시를 오류로 보지 않음 |
| `dso_average_ar_days` | 평균 매출채권 / 매출액 × 기간일수 | 매출채권 회수일수의 기본 proxy |
| `dso_ending_ar_days_proxy` | 기말 매출채권 / 매출액 × 기간일수 | 평균 매출채권이 불완전할 때 보조 proxy |
| `ar_allowance_ratio_to_reported_ar` | 대손충당금 / 보고 매출채권 | 보고 매출채권이 순액인지 총액인지 확인 필요 |
| `ar_allowance_ratio_to_estimated_gross_ar` | 대손충당금 / (보고 매출채권 + 대손충당금) | 순액 매출채권일 가능성을 고려한 보수 proxy |
| `order_backlog_visibility` | 수주잔고 금액, 반복발주 문맥, 미작성 사유 | 미래 매출 가시성 보조 신호 |
| `contract_balance_metrics` | 계약자산·계약부채·계약잔액·미이행 수행의무 | IFRS 15 기반 계약 매출 전환 근거 |
| `receivable_collection_quality` | DSO YoY, 3년 평균/변동성, AR 증가율-매출 증가율 | 회수품질 개선·악화 판단 proxy |
| `bad_debt_risk_indicators` | 충당금 비율, 손실충당금·연체·손상 문맥 | 대손위험 보조 판단 |

## 5. 전처리와 검증 정책

1. `annual`, `half`, `q1`, `q3`는 실제 보고서명과 접수번호가 맞을 때만 매칭한다.
2. 미래 또는 아직 제출되지 않은 보고서는 오류가 아니라 `missing_periods`에 표시한다.
3. 공급계약 공시가 0건이어도 검색 건수와 검색 조건을 `supply_contract_search_audit`에 남긴다.
4. 고객사 집중도는 관계회사 지분율, 자산 비율, 지역·제품 비율 등을 제외하고, 명확한 고객 매출/총매출 구조가 있을 때만 확정한다.
5. 계약잔액 표 금액이 명확히 파싱되지 않으면 `note_detected_value_not_parsed`로 두고 Agent가 확정 수치로 쓰지 않게 한다.
6. 2026년 등 부분기간 데이터는 핵심 판단 연도가 아니라 참고 연도로 넘긴다.

## 6. 산출물 경로

```text
data/반도체/<기업명>/customer_contract/intake/customer_contract_intake_manifest.json
data/반도체/<기업명>/customer_contract/intake/customer_contract_raw.json
data/반도체/<기업명>/customer_contract/intake/customer_contract_normalized.json
data/반도체/<기업명>/customer_contract/intake/customer_contract_source_map.json
data/반도체/<기업명>/customer_contract/intake/customer_contract_intake_summary.md

data/반도체/_sector_common/customer_contract/customer_contract_intake_universe_summary.json
data/반도체/_sector_common/customer_contract/customer_contract_intake_universe_summary.csv
```

## 7. 함수 역할

| 함수 | 역할 |
|---|---|
| `_resolve_stock_code_from_context` | company_dir, 회사명, company.yaml, corp_codes에서 종목코드를 찾는다. |
| `_get_corp_code` | OpenDART 고유번호를 해석한다. |
| `_get_report_rcept_no` | 연도·기간별 정기보고서 접수번호를 찾고 실제 보고서명을 검증한다. |
| `_download_zip_text` | document.xml ZIP 원문을 다운로드하고 plain text로 변환한다. |
| `_extract_note_section` | 주요고객·수주·매출채권·부문정보 keyword window를 추출한다. |
| `_get_supply_contract_disclosures` | B001/I001 및 전체공시명 보조검색으로 공급계약 관련 공시를 찾는다. |
| `_get_receivable_data` | 전체 재무제표 API에서 매출액, 매출채권, 대손충당금 후보를 찾는다. |
| `_parse_customer_concentration` | 주요고객/거래처 문맥에서 고객집중도 후보를 보수적으로 추출한다. |
| `_normalize_customer` | 연도별 metrics, DSO, 대손/AR, research enhancement를 만든다. |
| `_validate_customer` | coverage, warning, missing periods, search audit를 검증한다. |
| `run_customer_contract_intake` | 단일 기업 intake 실행과 산출물 저장을 담당한다. |

## 8. 실행 명령

```powershell
python main.py customer-contract-intake --company-dir nepes --company "네패스" --stock 033640 --years 2021 2022 2023 2024 2025 2026
python main.py customer-contract-intake-all --years 2021 2022 2023 2024 2025 2026 --allow-failures
```

## 9. 후속 연결

`customer_contract_normalized.json`은 Customer Contract Agent가 읽는다. Agent는 `major_customer_dependency`, `order_backlog_visibility`, `supply_contract_signal`, `receivable_collection_risk`, `bad_debt_risk`를 해석해 JB Business의 은행·투자·그룹 배분 bridge로 넘긴다.
