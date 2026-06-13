# Customer Contract Agent Packet - 이엔에프테크놀로지

- status: READY_WITH_CUSTOMER_CONTRACT_INTAKE
- domain_label: positive
- domain_signal: 0.44
- decision_label_scope: customer_contract_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair

## Summary
이엔에프테크놀로지 Customer Contract Agent는 customer_contract_intake_manifest.json과 output_files의 yearly/receivable/supply/snippet/source CSV 및 raw/normalized/source_map JSON을 읽어 고객계약·수주잔고·매출채권 회수가능성 신호를 평가했습니다. domain_label=positive, domain_signal=0.4400, reason=customer_contract_and_receivable_evidence_available. 이는 최종 승인/조건부 승인/유보/부결이 아니라 Auditor/Chair에 전달되는 Customer Contract 도메인 신호입니다.

## CSV input context
- yearly_metrics_csv: `data/반도체/이엔에프테크놀로지/customer_contract/intake/customer_contract_yearly_metrics.csv`
- receivable_metrics_csv: `data/반도체/이엔에프테크놀로지/customer_contract/intake/customer_contract_receivable_metrics.csv`
- supply_contracts_csv: `data/반도체/이엔에프테크놀로지/customer_contract/intake/customer_contract_supply_contracts.csv`
- snippets_csv: `data/반도체/이엔에프테크놀로지/customer_contract/intake/customer_contract_snippets.csv`
- source_events_csv: `data/반도체/이엔에프테크놀로지/customer_contract/intake/customer_contract_source_events.csv`
- normalized_json: `data/반도체/이엔에프테크놀로지/customer_contract/intake/customer_contract_normalized.json`
- raw_json: `data/반도체/이엔에프테크놀로지/customer_contract/intake/customer_contract_raw.json`
- source_map_json: `data/반도체/이엔에프테크놀로지/customer_contract/intake/customer_contract_source_map.json`

## Key findings
- customer_contract_intake_manifest: FOUND
- real_supply_contract_rows=0
- real_receivable_rows=6
- coverage_ratio_proxy=0.6

## Required followups
- 주요 고객 10% 이상 공시 여부 및 상위 고객 매출 비중 확인
- 공급계약/수주잔고의 계약금액·계약기간·상대방·해지조건 확인
- 매출채권 연령분석·DSO·대손충당금/손실충당금 추이 확인
- IFRS15 계약자산·계약부채·미이행 수행의무 주석 확인
