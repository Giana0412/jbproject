# Facility & Leasing Intake

JB우리캐피탈 관점의 설비금융·리스 사전심사용 데이터 수집 Intake입니다.

기존 기업별 산출물은 포함하지 않고, 실행 시 30개 기업에 대해 새로 수집합니다.

## 수집 대상
- CAPEX: 유형자산 취득, 설비투자 현금흐름 후보
- 유형자산/PPE: 유형자산, 기계장치, 건설중인자산, 감가상각, 손상, 처분
- 리스: 사용권자산, 리스부채, 리스료, 단기리스/소액리스, 만기분석
- 공시: 신규시설투자, 유형자산 취득/양수, 공장 증설, 투자판단 관련 주요경영사항

## 산출물
`data/반도체/<기업명>/facility_leasing/intake/` 아래에 raw, manifest, source_events, capex_metrics, asset_lease_metrics CSV를 생성합니다.
