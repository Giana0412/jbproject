# Credit & Collateral Agent

이 문서는 `src/credit_collateral_agent` 모듈의 현재 코드와 산출물 기준 설명서다. Agent의 입력·출력·판단 경계·함수 역할·Risk 연계·Auditor/Chair 전달 방식을 중심으로 정리한다.

## 1. 목적

Credit & Collateral Agent는 Intake가 만든 `credit_collateral_evidence_bundle.json`을 읽어 **담보·보증·우발부채·약정사항·특수관계자 거래 관점의 Agent packet**을 생성한다. 원천 수집을 다시 수행하지 않으며, 이미 정제된 evidence만 해석한다.

이 Agent의 결과는 JB 계열사 판단에서 다음 질문에 답하기 위한 입력값이다.

- 기업여신 관점에서 추가 담보·보증·약정 확인이 필요한가?
- 지급보증·담보제공·약정한도 후보가 실제 우발노출인지 확인해야 하는가?
- 특수관계자 거래가 채권·채무·보증·자금거래 관점에서 후속 실사를 요구하는가?
- 무노출 문장이 최신 정기공시에서도 유지되는가?
- Risk Agent의 hard-gate 결과와 결합했을 때 유보·보완요청이 필요한가?

## 2. 역할 경계

| 담당 | 미담당 |
|---|---|
| evidence bundle 해석 | DART 원문 신규 수집 |
| domain_label/domain_signal 전달 | 최종 승인/부결 결정 |
| condition_candidates 생성 | 담보가치 감정, LTV, LGD 계산 |
| required_followups 생성 | 소송·제재·거래정지 hard-gate 판단 |
| claims/evidences 생성 | Risk Agent의 감사의견·시장조치 판단 대체 |
| Auditor/Chair가 읽을 packet 저장 | LLM 임의 추론으로 없는 금액 생성 |

## 3. 전체 구조

```mermaid
flowchart TD
    A["Credit & Collateral Evidence Bundle
JSON / MD"] --> B["credit_collateral_agent.runner"]
    B --> C["bundle 발견
_discover_bundle"]
    C --> Dbundle 존재?
    D -- "없음" --> E["evidence auto-build 시도
_try_build_bundle"]
    E --> C
    D -- "없음 유지" --> F["EVIDENCE_MISSING packet
insufficient"]
    D -- "존재" --> G["build_packet_from_bundle"]

    G --> H["metric_snapshots
evidence_quality_score
years_total
zero/guarantee/related"]
    G --> I["claims/evidences
Auditor 검증용"]
    G --> J["condition_candidates
담보·보증·특수관계자 후속 확인"]
    G --> K["dma_inputs
data_coverage
source_authority
missing_critical"]

    H --> L["credit_collateral_agent_packet.json"]
    I --> L
    J --> L
    K --> L

    L --> M["Auditor 4-Step"]
    N["Risk Agent Packet
hard-gate / litigation / sanction / trading halt"] --> M
    M --> O["Chair
계열사별 조건부·유보 판단"]
```

## 4. 입력 파일

단일 기업 Agent는 기본적으로 다음 파일을 찾는다.

```text
data/반도체/<기업명>/credit_collateral/evidence/credit_collateral_evidence_bundle.json
```

보조적으로 다음 파일이 source_map에 연결된다.

```text
data/반도체/<기업명>/credit_collateral/intake/credit_collateral_raw.json
data/반도체/<기업명>/credit_collateral/intake/credit_collateral_intake_manifest.json
data/반도체/<기업명>/credit_collateral/intake/credit_collateral_supplementary_raw.json
data/반도체/<기업명>/credit_collateral/intake/credit_collateral_supplementary_manifest.json
data/반도체/<기업명>/credit_collateral/evidence/credit_collateral_evidence_bundle.md
```

전체 30개 실행은 아래 summary를 함께 사용한다.

```text
data/반도체/_sector_common/credit_collateral/credit_collateral_evidence_summary.json
data/반도체/_sector_common/credit_collateral/credit_collateral_agent_universe_summary.json
```

## 5. 출력 파일

### 5-1. 회사별 출력

```text
data/반도체/<기업명>/credit_collateral/credit_collateral_agent_packet.json
data/반도체/<기업명>/credit_collateral/credit_collateral_agent_packet.md
```

### 5-2. 전체 universe 출력

```text
data/반도체/_sector_common/credit_collateral/credit_collateral_agent_universe_summary.json
data/반도체/_sector_common/credit_collateral/credit_collateral_agent_universe_summary.csv
```

## 6. 실행 명령

```powershell
# 단일 기업
python main.py credit-collateral --company-dir nepes --company "네패스" --field "반도체"

# 전체 30개 기업
python main.py credit-collateral-all --field "반도체" --allow-failures

# evidence 자동 생성 없이 packet만 만들기
python main.py credit-collateral-all --field "반도체" --no-auto-build-evidence --allow-failures

# 상태 점검
python scripts\check_credit_collateral_pipeline.py --field "반도체"
```

## 7. 현재 실행 요약

| 항목 | 값 |
|---|---:|
| Agent universe status | `CREDIT_COLLATERAL_AGENT_UNIVERSE_READY` |
| target_count | 30 |
| success_count | 30 |
| error_count | 0 |
| packet status 분포 | {'READY_WITH_CURATED_EVIDENCE': 30} |
| domain_label 분포 | {'neutral': 1, 'insufficient': 7, 'caution': 22} |
| evidence score 범위 | 35 ~ 78 |
| evidence score 평균 | 61.0 |

현재 30개 기업 모두 `READY_WITH_CURATED_EVIDENCE` packet을 생성했다. `insufficient`는 실행 실패가 아니라 직접 신용보강 evidence가 부족한 상태를 뜻한다.

## 8. Packet 구조

`credit_collateral_agent_packet.json`은 다음 축을 포함한다.

| 필드 | 의미 |
|---|---|
| `agent`, `agent_name`, `agent_display_name` | Agent 식별자 |
| `company_dir`, `company`, `stock_code`, `field` | universe 대상 식별 정보 |
| `status` | `READY_WITH_CURATED_EVIDENCE` 또는 `EVIDENCE_MISSING` |
| `summary` | 담보·보증·우발부채 주석 해석 요약 |
| `domain_label` | `positive`, `neutral`, `caution`, `critical`, `insufficient` 중 하나 |
| `domain_signal` | Chair/Auditor 결합용 수치 신호 |
| `decision_opinion` | Agent 수준의 보수 의견. 최종 판정은 아님 |
| `metric_snapshots` | evidence 품질, 연도 커버리지, 무노출 문장, 금액 후보, 특수관계자 evidence |
| `key_findings` | 근거에서 확인된 핵심 사실 |
| `key_risks` | 후속 확인이 필요한 위험 |
| `condition_candidates` | 조건부 승인 또는 유보 시 요구할 수 있는 조건 후보 |
| `required_followups` | 실사·수동대조·원문 확인 항목 |
| `data_gaps` | 자료 부족 항목 |
| `claims` | Auditor가 검증할 주장 |
| `evidences` | claims를 뒷받침하는 source excerpt |
| `source_map` | raw/evidence/summary 파일 경로 |
| `dma_inputs` | 동적 가중치 계산에 필요한 data coverage, source authority, recency, missing count |

## 9. domain_label 해석

| label | Agent 해석 | JB 실무 연결 |
|---|---|---|
| `positive` | 신용보강 근거가 강하고 품질이 높음 | 조건부 승인 후보 가능. 다만 최종 결정은 Chair 담당 |
| `neutral` | 무노출 문장 등이 확인되어 우발노출 부정 신호가 제한적임 | 일반 검토 또는 추가 확인 |
| `caution` | 담보·보증·약정 후보 또는 특수관계자 거래가 있어 후속 실사 필요 | 담보 보강, 보증 상대방, 약정한도, 만기 확인 조건 |
| `insufficient` | 직접 담보/보증/우발노출 evidence가 부족함 | 유보·보완요청. 부정 확정이 아님 |
| `critical` | 이 Agent에서는 원칙적으로 제한적 사용 | hard-gate는 Risk Agent에서 처리 |

## 10. 함수별 역할

### 10-1. `runner.py`

| 함수 | 역할 |
|---|---|
| `_discover_bundle()` | 회사별 evidence bundle을 찾는다. 우선 `company_agent_dir` 경로를 확인하고, 없으면 기존 evidence 산출물을 제한적으로 스캔한다. |
| `_try_build_bundle()` | bundle이 없으면 `data_intake.credit_collateral_intake.evidence_builder.run_evidence_builder()`를 한 번 호출한다. |
| `_signal_to_numeric()` | label을 수치 신호로 변환한다. |
| `_jb_condition_candidates()` | 보증금액 후보, 특수관계자 evidence, 무노출 문장, quality label에 따라 조건 후보를 만든다. |
| `_flatten_evidences()` | 연도별 evidence를 Auditor용 evidence list로 평탄화한다. |
| `_build_insufficient_packet()` | bundle이 없을 때도 crash하지 않고 insufficient packet을 만든다. |
| `build_packet_from_bundle()` | evidence bundle을 Agent packet으로 변환한다. |
| `run_credit_collateral_agent()` | 단일 기업 Agent 실행 진입점이다. |
| `main()` | CLI 진입점이다. |

### 10-2. `universe_runner.py`

| 함수 | 역할 |
|---|---|
| `run_credit_collateral_agent_universe()` | canonical 30개 기업을 읽어 단일 Agent를 반복 실행한다. |
| `_write_csv()` | 전체 universe summary를 CSV로 저장한다. |
| `main()` | 전체 실행 CLI 진입점이다. |

### 10-3. `prompts.py`

`prompts.py`는 현재 rule/evidence 기반 runner가 재현성을 담당하므로, LLM이 직접 판단하는 핵심 실행 파일은 아니다. 다만 향후 LLM layer를 붙일 때 다음 원칙을 고정한다.

- 원천 수집은 하지 않는다.
- evidence bundle만 사용한다.
- 금액 후보는 원천 단위·상대방·만기 검증 전 확정 익스포저로 쓰지 않는다.
- `quality_check`가 REVIEW_REQUIRED이면 긍정 판단을 과도하게 내리지 않는다.
- 모든 판단은 source_map, metric_snapshots, evidences와 연결한다.

## 11. Risk Agent와의 결합 방식

Credit & Collateral Agent는 Risk Agent를 대체하지 않는다. 둘은 Chair에서 서로 다른 축으로 합쳐진다.

```mermaid
flowchart LR
    A["Credit & Collateral Agent
담보·보증·우발부채·특수관계자"] --> C["Auditor / Chair"]
    B["Risk Agent
감사의견·소송·제재·거래정지·불성실공시"] --> C
    D["Finance Agent
상환능력·차입금·현금흐름"] --> C
    E["Facility & Leasing Agent
CAPEX·설비·리스 가능성"] --> C
    C --> F["JB 계열사별 판단
승인 / 조건부 승인 / 유보·보완요청 / 부결"]
```

연계 원칙은 다음과 같다.

- Credit & Collateral의 `caution`은 자동 부결이 아니다. 담보·보증·약정 후보가 있으므로 조건 확인이 필요하다는 의미다.
- Risk의 `critical` 또는 hard_gate가 있으면 Chair에서 별도 강한 제약으로 반영한다.
- Credit & Collateral의 `insufficient`는 자료부족이다. 이는 부정 확정이 아니라 보완요청 사유다.
- Finance의 상환능력 지표가 약하고 Credit & Collateral도 insufficient이면 은행/캐피탈 관점의 유보 가능성이 커진다.
- Facility & Leasing의 담보성/잔존가치 후보와 Credit & Collateral의 담보제공자산 evidence가 함께 있으면 JB우리캐피탈 조건 후보로 연결한다.

## 12. 30개 Agent 결과

| company | company_dir | ticker | label | signal | evidence score | years | packet status |
|---|---|---|---:|---:|---:|---:|---|
| 네패스 | `nepes` | `033640` | `neutral` | 0.05 | 78 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 한미반도체 | `hanmi` | `042700` | `insufficient` | -0.2 | 35 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 한솔케미칼 | `hansol` | `014680` | `caution` | -0.45 | 66 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 덕산테코피아 | `duksan` | `317330` | `caution` | -0.45 | 74 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 엘티씨 | `ltc` | `170920` | `caution` | -0.45 | 56 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| DB하이텍 | `dbhitek` | `000990` | `caution` | -0.45 | 60 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 미코 | `mico` | `059090` | `caution` | -0.45 | 67 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| LX세미콘 | `lxsemicon` | `108320` | `caution` | -0.45 | 64 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 제주반도체 | `jeju_semicon` | `080220` | `caution` | -0.25 | 53 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 어보브반도체 | `abov` | `102120` | `insufficient` | -0.2 | 54 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 텔레칩스 | `telechips` | `054450` | `caution` | -0.45 | 67 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 코아시아 | `coasia` | `045970` | `insufficient` | -0.2 | 51 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 가온칩스 | `gaochips` | `399720` | `caution` | -0.45 | 58 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 원익IPS | `wonik_ips` | `240810` | `caution` | -0.45 | 67 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 유진테크 | `eugene_tech` | `084370` | `caution` | -0.45 | 69 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 피에스케이 | `psk` | `319660` | `insufficient` | -0.2 | 46 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 테스 | `tes` | `095610` | `caution` | -0.45 | 65 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| GST | `gst` | `083450` | `caution` | -0.45 | 65 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 에스티아이 | `sti` | `039440` | `insufficient` | -0.2 | 49 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 넥스틴 | `nextin` | `348210` | `caution` | -0.45 | 65 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 솔브레인 | `soulbrain` | `357780` | `caution` | -0.45 | 64 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 동진쎄미켐 | `dongjin_semichem` | `005290` | `caution` | -0.45 | 65 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 원익머트리얼즈 | `wonik_materials` | `104830` | `caution` | -0.45 | 65 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 이엔에프테크놀로지 | `enf_tech` | `102710` | `caution` | -0.45 | 57 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 티씨케이 | `tck` | `064760` | `insufficient` | -0.2 | 58 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 월덱스 | `woldex` | `101160` | `caution` | -0.45 | 65 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| ISC | `isc` | `095340` | `caution` | -0.45 | 66 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| SFA반도체 | `sfa_semicon` | `036540` | `caution` | -0.45 | 78 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 두산테스나 | `doosan_tesna` | `131970` | `caution` | -0.45 | 65 | 6 | `READY_WITH_CURATED_EVIDENCE` |
| 리노공업 | `leeno` | `058470` | `insufficient` | -0.2 | 38 | 6 | `READY_WITH_CURATED_EVIDENCE` |

## 13. 검증 명령과 정상 기준

```powershell
python scripts\check_credit_collateral_pipeline.py --field "반도체"
```

정상 기준은 다음과 같다.

```text
raw_files: 30
manifest_files: 30
evidence_bundles: 30
agent_packets: 30
```

`sector_summaries`는 관련 summary 파일 개수이므로 1개일 필요는 없다. intake, quality, supplementary, evidence, agent summary가 함께 있으면 여러 개가 나오는 것이 정상이다.

## 14. 해석 주의사항

1. 지급보증·담보제공 금액 후보는 확정 익스포저가 아니다. 원천 단위, 상대방, 실행금액, 만기, 연결/별도 기준을 추가 확인해야 한다.
2. `장기보증금`, `임차보증금`, `임대보증금`은 지급보증이 아니다. evidence_builder에서 제외되지만 원문 검수 시에도 주의한다.
3. `주석 36 : 우발부채 및 약정사항` 같은 제목 참조는 약한 pointer다. 실제 본문 문장이 있어야 강한 evidence다.
4. `지급보증한 금액은 없습니다`는 무노출 evidence로 유효하지만, 그것만으로 기업 전체 신용위험이 낮다는 뜻은 아니다.
5. 특수관계자 거래 evidence는 존재 자체가 부정이 아니다. 채권·채무·보증·자금거래·전환사채 등 구체적 연결을 후속 확인해야 한다.
6. `insufficient`는 코드 실패가 아니라 직접 evidence 부족 상태다. Chair에서는 유보·보완요청 자료로 연결한다.

## 15. 방법론 기준

Agent는 Intake의 `methodology_references`를 그대로 승계한다.

- Basel Framework CRE22: 담보와 보증을 credit risk mitigation 관점에서 분리한다.
- Basel off-balance-sheet commitment 개념: 미사용 여신, 지급보증, 약정한도는 확정 부채가 아니라 exposure candidate로 관리한다.
- IAS 37: 우발부채·충당부채·우발자산 공시 논리를 반영한다.
- IAS 24: 특수관계자 거래와 미결제 잔액을 별도 evidence로 보존한다.
- OpenDART 공시검색: 사업보고서, 반기보고서, 분기보고서 정기공시를 구분해 수집한다.
