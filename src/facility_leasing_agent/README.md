# Facility & Leasing Agent README

## 1. 역할

`facility_leasing_agent`는 `facility_leasing_intake`와 `facility_leasing_evidence_bundle`의 결과를 읽어 **JB우리캐피탈 관점의 설비금융·리스 가능성 domain signal**을 만든다.

이 Agent는 최종 승인, 조건부 승인, 유보·보완요청, 부결을 결정하지 않는다. 최종 판단은 Auditor, Chair, JB Fit 계층이 수행한다. 본 Agent는 다음 정보를 구조화해서 넘긴다.

| 출력 축 | 의미 |
|---|---|
| `domain_label` | `positive`, `neutral`, `caution`, `insufficient` 중 Facility & Leasing 관점 신호 |
| `domain_signal` | Auditor/Chair가 사용할 정량 방향성 |
| `lease_recoverability_rule_score` | DART-only rule evidence 기반 회수가능성 종합 점수 |
| `lease_recoverability_percentile` | 30개 기업 내 상대 위치 |
| `metric_snapshots` | 각 핵심 metric의 value, unit, period, formula, source_refs, missing 여부 |
| `key_findings` | 설비금융 관점의 핵심 긍정·중립 근거 |
| `key_risks` | 자료 공백, G2B 제외, CAPEX 변동성, 수시공시 부재 등 위험 |
| `condition_candidates` | 조건부 검토 시 요구 가능한 조건 후보 |
| `required_followups` | 장비 견적서, 보험, 담보권, 소유권, DART 원문 대조 등 후속 확인 항목 |
| `dma_inputs` | Auditor의 Dynamic Model Averaging 입력값 |

---

## 2. 전체 구조도

```mermaid
flowchart TD
    A[facility_leasing_raw.json<br/>DART 원천 수집] --> B[quality_check.py]
    A --> C[evidence_builder.py]
    B --> C
    C --> D[facility_leasing_evidence_bundle.json/md]
    C --> E[facility_leasing_evidence_summary.json/csv]

    D --> F[facility_leasing_agent/runner.py]
    E --> F
    G[facility_leasing_agent/prompts.py<br/>기획안 기반 프롬프트 + 논문 근거] --> F

    F --> H[facility_leasing_agent_packet.json]
    F --> I[facility_leasing_agent_packet.md]

    H --> J[facility_leasing_agent/universe_runner.py]
    J --> K[facility_leasing_agent_universe_summary.json/csv]

    H --> L[Auditor<br/>Data Integrity / Domain Logic / Deal Decision]
    K --> L
    L --> M[Chair / JB Fit<br/>계열사 배분 및 최종 심사의견]
```

---

## 3. 프롬프트 설계

`prompts.py`는 JB 기획안의 Agent별 프롬프트 구조를 따른다. 공통 규칙은 다음과 같다.

```text
1. 자기 Agent가 담당한 데이터만 해석한다.
2. 최종 승인/조건부 승인/유보/부결은 결정하지 않는다.
3. 모든 수치에는 value, unit, period, formula, source_refs를 붙인다.
4. 수치가 없으면 임의값을 넣지 않고 missing=true로 둔다.
5. JSON schema를 유지한다.
6. DMA 입력값을 보수적으로 산출한다.
```

Facility & Leasing Agent에 추가된 전문 규칙은 다음과 같다.

| 규칙 | 이유 |
|---|---|
| G2B 가격·입찰 reference는 제외한다 | 외부 가격 관측치를 임의 생성하지 않기 위함 |
| CAPEX 급증을 무조건 긍정으로 보지 않는다 | 저기저효과, 단발성 투자, 변동성 가능성 때문 |
| 장비 범용성은 proxy로만 사용한다 | 시장가격이나 실제 담보가치가 아님 |
| 리스 주석은 사용권자산, 리스부채, 만기/계약조건으로 분리한다 | 리스 구조와 회수권을 구분하기 위함 |
| 자료가 부족하면 follow-up을 남긴다 | Auditor/Chair가 보완자료 요청으로 연결하기 위함 |

### 3.1 논문 기반 해석 원칙

`prompts.py`에는 다음 방법론 reference가 포함된다.

| Reference | Agent 내 사용 방식 |
|---|---|
| Sharpe & Nguyen (1995), Capital Market Imperfections and the Incentive to Lease | CAPEX 집행액, 최근 CAPEX 증가율, 투자강도를 설비금융 수요 evidence로 사용 |
| Smith & Wakeman (1985), Determinants of Corporate Leasing Policy | 리스/구매 결정은 자산 특성, 계약 인센티브, 사용권·소유권 구조와 연결되므로 리스 구조를 분리 |
| Eisfeldt & Rampini (2009), Leasing, Ability to Repossess, and Debt Capacity | 자산 회수가능성, 소유권, 담보, 보험 evidence를 핵심 leasing evidence로 처리 |
| Gavazza (2011), The Role of Trading Frictions in Real Asset Markets | 외부 시장가격이 없을 때 장비 범용성, 처분, 손상, 잔존가치 proxy를 유동성 대체지표로 사용 |

---

## 4. Agent 파일 역할

| 파일 | 역할 |
|---|---|
| `src/facility_leasing_agent/prompts.py` | Facility & Leasing Agent의 system prompt, JSON schema, user prompt template, methodology reference 정의 |
| `src/facility_leasing_agent/runner.py` | 단일 기업 evidence bundle을 읽어 agent packet JSON/MD 생성 |
| `src/facility_leasing_agent/universe_runner.py` | 30개 기업 전체에 대해 runner 실행, universe summary JSON/CSV 생성 |
| `src/facility_leasing_agent/__init__.py` | 패키지 초기화 파일 |
| `scripts/check_facility_leasing_agent_packets.py` | Agent packet 개수, status, domain label 분포 점검 |
| `scripts/patch_facility_leasing_agent_aliases.py` | `main.py`에 `facility-leasing-all` 등 실행 alias 추가 |

---

## 5. runner.py 함수별 설명

| 함수 | 역할 |
|---|---|
| `_read_json()` | JSON 파일을 UTF-8로 읽어 dict로 반환 |
| `_write_json()` | packet JSON 저장 |
| `_write_md()` | 사람이 읽을 수 있는 packet markdown 저장 |
| `_to_float()` / `_to_int()` | evidence summary 값의 타입 안정화 |
| `_split_gap()` | `CAPEX_PLAN_DISCLOSURE_NOT_FOUND|...` 형태의 gap 문자열을 list로 변환 |
| `_interpret_label()` | score, percentile, gap을 바탕으로 label과 signal 보정 |
| `_metric()` | Agent packet의 `metric_snapshots` 항목 생성 |
| `_find_evidence_summary()` | `_sector_common/facility_leasing_evidence_summary.json` 탐색 |
| `_normalize_key()` | company_dir/company 비교를 위한 정규화 |
| `_load_row_from_summary()` | evidence summary에서 대상 기업 row 탐색 |
| `_find_bundle_path()` | 기업별 evidence bundle 경로 탐색 |
| `_load_bundle()` | evidence bundle JSON 로드 |
| `_source_refs()` | packet metric에 들어갈 원천 파일 경로 구성 |
| `_summary_text()` | domain label, score, percentile, gap 기반 요약문 생성 |
| `_build_findings()` | 핵심 findings 생성 |
| `_build_risks()` | 주요 risk 및 data gap 생성 |
| `_build_conditions()` | 조건부 검토 시 필요한 조건 후보 생성 |
| `_build_followups()` | 후속 확인자료 요청 목록 생성 |
| `_coverage()` | data coverage 산출 |
| `_recency()` | 최신성 score 산출 |
| `build_facility_leasing_packet()` | 핵심 packet dict 생성 |
| `save_packet()` | packet JSON/MD 저장 |
| `run_facility_leasing_agent()` | 외부 호출용 단일 기업 실행 함수 |
| `main()` | CLI entrypoint |

---

## 6. universe_runner.py 함수별 설명

| 함수 | 역할 |
|---|---|
| `_load_targets()` | `common.universe_targets`에서 30개 기업 universe 로드 |
| `_metric()` | packet에서 특정 metric 값을 추출 |
| `_summary_path()` | sector common summary 경로 생성 |
| `_write_json()` / `_write_csv()` | 전체 summary 저장 |
| `_label_counts()` | label 분포 집계 |
| `main()` | 30개 기업 전체 packet 생성 실행 |

---

## 7. Packet 구조

기업별 packet은 다음 핵심 필드를 가진다.

```text
agent
display_name
status
created_at
company_dir
company
field
stock_code
source_mode
prompt_profile
jb_affiliate_context
summary
domain_label
domain_signal
metric_snapshots
key_findings
key_risks
condition_candidates
required_followups
data_gaps
dma_inputs
methodology_references
evidence_bundle_json
evidence_summary_json
raw_json
output_files
```

### 7.1 source_mode

```text
DART_ONLY_G2B_EXCLUDED
```

의미는 다음과 같다.

```text
G2B 가격·입찰 reference는 사용하지 않고,
DART 기반 CAPEX, 유형자산, 설비주석, 리스주석, 장비 범용성 tag,
잔존가치 proxy, 설비자산 증가율 proxy만으로 Facility & Leasing 신호를 생성한다.
```

### 7.2 jb_affiliate_context

```json
{
  "primary_affiliate": "JB우리캐피탈",
  "use_case": "설비금융·리스 대상 기업 사전심사",
  "decision_scope": "specialist_domain_signal_only_not_final_approval",
  "final_decision_owner": "Auditor/Chair/JB Fit layer"
}
```

이 필드는 Facility & Leasing Agent가 최종 판단자가 아니라 **JB우리캐피탈 관점의 전문 신호 제공자**임을 명확히 한다.

---

## 8. 핵심 metric 설명

| metric | 의미 | 해석상 주의 |
|---|---|---|
| `lease_recoverability_rule_score` | 장비 범용성, 잔존가치, 리스 구조, 설비자산 성장, 소유권/보험 evidence를 종합한 DART-only rule score | 시장가격 기반 담보가치가 아님 |
| `lease_recoverability_percentile` | 30개 반도체 기업 내 상대 백분위 | 외부 전체 시장 기준이 아님 |
| `equipment_generality_score` | 검사·테스트·클린룸·패키징·유틸리티 등 범용 tag 기반 점수 | 특정 공정 전용 설비는 감점 |
| `residual_value_proxy_score` | PPE, 감가상각, 손상, 처분, 장비 tag 기반 잔존가치 proxy | 감정가가 아님 |
| `lease_structure_score` | 사용권자산, 리스부채, 리스 상세 주석 기반 점수 | 리스 계약 조건 원문 확인 필요 |
| `facility_asset_growth_score` | CAPEX 증가율과 최근 CAPEX 증가율 기반 설비자산 성장 score | 저기저효과 주의 |
| `ownership_or_insurance_score` | 담보, 보험, 소유권, 질권, 저당권 문맥 기반 score | 실제 선순위 권리관계는 별도 확인 필요 |
| `capex_growth_rate_pct` | 첫 수집연도 대비 최근 CAPEX 증가율 | 기저가 작으면 과대해석 위험 |
| `recent_capex_growth_rate_pct` | 최근 2개 수집연도 간 CAPEX 증가율 | 단기 변동성 가능성 |
| `capex_3y_average` | 최근 3년 CAPEX 평균 | 투자 규모의 반복성 확인 |
| `capex_volatility_pct` | CAPEX 변동성 | 높을수록 일회성 투자 가능성 |

---

## 9. 현재 실행 결과

최신 산출물 기준 Facility & Leasing Agent 실행 결과는 다음과 같다.

| 항목 | 결과 |
|---|---:|
| 대상 기업 | 30개 |
| 성공 | 30개 |
| 오류 | 0개 |
| packet status | `READY_WITH_DART_ONLY_EVIDENCE` 30개 |
| positive | 6개 |
| neutral | 20개 |
| caution | 4개 |

상위권 예시는 다음과 같다.

| 기업 | label | rule score | percentile |
|---|---:|---:|---:|
| 넥스틴 | positive | 83.40 | 98.33 |
| 에스티아이 | positive | 79.85 | 95.00 |
| 리노공업 | positive | 79.35 | 91.67 |
| 네패스 | positive | 79.10 | 88.33 |
| DB하이텍 | positive | 78.90 | 85.00 |
| 테스 | positive | 78.35 | 81.67 |

주의 기업 예시는 다음과 같다.

| 기업 | label | rule score | percentile |
|---|---:|---:|---:|
| 한솔케미칼 | caution | 59.45 | 1.67 |
| 동진쎄미켐 | caution | 61.15 | 6.67 |
| 텔레칩스 | caution | 61.15 | 6.67 |
| 가온칩스 | caution | 61.55 | 11.67 |

### 9.1 네패스 예시

네패스 packet 기준 주요 값은 다음과 같다.

| metric | value |
|---|---:|
| `domain_label` | positive |
| `domain_signal` | 0.35 |
| `lease_recoverability_rule_score` | 79.10 |
| `lease_recoverability_percentile` | 88.33 |
| `equipment_generality_score` | 100.00 |
| `residual_value_proxy_score` | 84.00 |
| `lease_structure_score` | 66.00 |
| `data_coverage` | 1.00 |
| `missing_critical_count` | 2 |

네패스의 주요 gap은 다음과 같다.

```text
CAPEX_PLAN_DISCLOSURE_NOT_FOUND
EXTERNAL_PRICE_REFERENCE_EXCLUDED
```

이는 “신규시설투자 수시공시가 발견되지 않았고, G2B 외부 가격 reference가 제외되었다”는 뜻이다.

---

## 10. 실행 명령어

### 10.1 단일 기업 실행

```powershell
python main.py facility-leasing --company-dir nepes --company "네패스" --field "반도체"
```

### 10.2 전체 실행

```powershell
python main.py facility-leasing-all --field "반도체" --allow-failures
```

### 10.3 Packet 점검

```powershell
python scripts\check_facility_leasing_agent_packets.py --field "반도체"
```

정상 출력 기준은 다음과 같다.

```text
raw_files: 30
evidence_bundles: 30
agent_packets: 30
universe_summary_exists: True
packet_status: {'READY_WITH_DART_ONLY_EVIDENCE': 30}
domain_labels: {'positive': 6, 'neutral': 20, 'caution': 4}
OK: Facility & Leasing Agent packets are ready
```

---

## 11. 산출물 경로

### 11.1 기업별 packet

```text
data/반도체/<기업명>/facility_leasing/facility_leasing_agent_packet.json
data/반도체/<기업명>/facility_leasing/facility_leasing_agent_packet.md
```

### 11.2 전체 summary

```text
data/반도체/_sector_common/facility_leasing/facility_leasing_agent_universe_summary.json
data/반도체/_sector_common/facility_leasing/facility_leasing_agent_universe_summary.csv
```

---

## 12. Auditor / Chair / JB Fit 연결 방식

Facility & Leasing Agent packet은 다음 계층에서 사용된다.

| 계층 | 사용 방식 |
|---|---|
| Auditor Stage 1 | packet schema, source_refs, missing 여부, 단위·기간 검증 |
| Auditor Stage 2 | 설비금융 domain logic 검증. CAPEX 급증, G2B 제외, 수시공시 부재, 리스 구조 해석의 타당성 확인 |
| Auditor Stage 3 | JB우리캐피탈 활용 목적과 domain signal의 일관성 확인 |
| Chair | 사람이 읽을 수 있는 “설비금융·리스 검토 포인트”로 요약 |
| JB Fit | JB우리캐피탈 적합도와 조건부 승인/보완요청 조건 후보에 반영 |

---

## 13. 해석상 주의사항

1. `positive`는 최종 승인이 아니다. 설비금융·리스 관점에서 evidence가 우호적이라는 뜻이다.
2. `caution`은 부결이 아니다. 추가 장비 견적, 담보권, 보험, 소유권, 리스조건 확인이 필요하다는 뜻이다.
3. G2B 가격 reference는 제외되어 있으므로 실제 장비 감정가나 중고가격은 별도 실사 자료로 보완해야 한다.
4. `lease_recoverability_percentile`은 30개 반도체 universe 내부 상대 위치다.
5. `missing_critical_count`는 결함이 아니라 Auditor가 보수적으로 weighting할 수 있도록 남기는 데이터 gap count다.
6. Facility & Leasing Agent는 Finance, Credit & Collateral, Risk, Customer Contract 데이터를 새로 수집하지 않는다.
