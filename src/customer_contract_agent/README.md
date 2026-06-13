
# Customer Contract Agent README

`customer_contract_agent`는 Customer Contract Intake가 수집한 고객사·수주·공급계약·매출채권·대손위험 데이터를 읽어 JB Business Agent와 Auditor가 사용할 도메인 packet을 생성한다. 이 Agent는 최종 승인/부결을 결정하지 않고, 고객계약과 회수가능성 관점의 `domain_label`, `domain_signal`, `metric_snapshots`, `key_findings`, `required_followups`를 제공한다.

## 1. 역할 경계

| 담당 | 비담당 |
|---|---|
| 주요고객·고객집중도 문맥 해석 | 최종 여신 승인/부결 결정 |
| 수주잔고·반복발주·공급계약 공시 해석 | 계약서 원문 법률검토 |
| DSO·매출채권 회수품질·대손위험 proxy 해석 | 신용등급 산정, 담보평가 |
| 은행·투자·그룹 배분에 넘길 보조 신호 생성 | 시설담보·보증·CAPEX 실사 대체 |

## 2. 입력 파일

```text
data/반도체/<기업명>/customer_contract/intake/customer_contract_normalized.json
data/반도체/<기업명>/customer_contract/intake/customer_contract_intake_manifest.json
data/반도체/<기업명>/customer_contract/intake/customer_contract_raw.json
data/반도체/<기업명>/customer_contract/intake/customer_contract_source_map.json
```

## 3. 출력 파일

```text
data/반도체/<기업명>/customer_contract/customer_contract_agent_packet.json
data/반도체/<기업명>/customer_contract/customer_contract_agent_summary.json
data/반도체/<기업명>/customer_contract/customer_contract_agent_packet.md
data/반도체/<기업명>/customer_contract/<company_dir>_customer_contract_agent_packet.json

data/반도체/_sector_common/customer_contract/customer_contract_agent_universe_summary.json
data/반도체/_sector_common/customer_contract/customer_contract_agent_universe_summary.csv
```

## 4. 판단 축

| 판단 축 | 입력 필드 | 의미 |
|---|---|---|
| `major_customer` | `major_customer_10pct_disclosure`, `customer_concentration` | IFRS 8 10% 고객 공시 여부, 주요고객 문맥, 확정 고객집중도 여부 |
| `order_backlog_visibility` | `order_backlog_visibility` | 수주잔고 금액, 반복발주, 수주현황 미작성 사유 |
| `supply_contract_signal` | `supply_contract_disclosure_count` | 단일판매·공급계약·수주·납품 공시 수 |
| `contract_balance` | `contract_balance_metrics` | 계약자산·계약부채·계약잔액·미이행 수행의무 문맥 |
| `receivable_collection_quality` | DSO, DSO YoY, AR growth - sales growth | 매출채권 회수품질 개선/악화 |
| `bad_debt_risk` | 대손충당금, 손실충당금, 연체·손상 문맥 | 대손위험 상태 |

## 5. label 정책

| label | 의미 |
|---|---|
| `positive` | 공급계약 또는 반복발주 근거가 있고, 회수품질이 안정·개선되며 대손위험이 낮음 |
| `neutral` | 고객계약·수주 문맥은 있으나 확정 수치가 제한적이거나 일부 보완 필요 |
| `caution` | DSO 악화, 대손위험 moderate 이상, 고객집중도 미확정 등 보완 필요 |
| `critical` | 회수품질 악화와 대손위험 상승, 고객계약 근거 부족이 동시에 나타남 |
| `insufficient` | 핵심 intake가 없거나 주요 지표 대부분이 missing |

## 6. 기간 정책

- 핵심 판단은 가장 최근 완전연도를 우선한다.
- 부분기간 자료는 `partial_latest_year_used_for_reference`로만 둔다.
- packet에는 `latest_full_year_used`, `partial_latest_year_used_for_reference`, `core_signal_period`를 함께 기록해 2026년 같은 부분기간이 핵심 판단연도처럼 오해되지 않게 한다.

## 7. JB Business Bridge 연결

Customer Contract Agent의 summary/packet은 `jb_business_agent/customer_contract_bridge.py`에서 읽어 다음 위치로 들어간다.

```text
customer_contract_bridge
group_customer_contract_bridge
affiliate_category_fit.bank_fit.customer_contract_bridge
affiliate_category_fit.investment_fit.customer_contract_bridge
metric_snapshots[name="customer_contract_bridge"]
```

연결 의미는 다음과 같다.

| 대상 | 의미 |
|---|---|
| 전북은행·광주은행 | 고객계약, 수주, DSO, 대손위험을 상환재원 안정성 보조근거로 사용 |
| JB우리캐피탈 | 설비금융 상환재원과 계약 기반 매출 전환 가능성 보조 |
| JB인베스트먼트 | 고객채택, 반복발주, 공급계약 공시를 사업화 proof로 사용 |
| JB금융지주 | 계열사 배분과 그룹 리스크 보조 신호 |

## 8. 실행 명령

```powershell
python main.py customer-contract --company-dir nepes --company "네패스"
python main.py customer-contract-all --allow-failures
```

## 9. 검증 명령

```powershell
Get-Content "data\반도체\네패스\customer_contract\customer_contract_agent_packet.md" -Encoding UTF8
Get-Content "data\반도체\네패스\customer_contract\customer_contract_agent_summary.json" -Encoding UTF8
Get-Content "data\반도체\_sector_common\customer_contract\customer_contract_agent_universe_summary.json" -Encoding UTF8
```

## 10. 소스 정합성 점검

현재 README는 실제 packet 생성형 Agent를 기준으로 설명한다. 로컬 소스가 아직 connection-only stub이면 다음 항목을 확인하고 Customer Contract Agent 패치를 먼저 적용한다.

```powershell
Select-String .\src\customer_contract_agent\runner.py -Pattern "READY_WITH_CUSTOMER_CONTRACT_INTAKE"
Test-Path .\src\customer_contract_agent\universe_runner.py
Test-Path .\src\customer_contract_agent\prompts.py
```
