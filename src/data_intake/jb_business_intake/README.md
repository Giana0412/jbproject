# JB Business Intake

`data_intake/jb_business_intake`는 JB Business Agent가 사용할 입력 bundle을 생성하는 Intake 모듈이다. 이 Intake는 0단계 `deal_role`, 1단계 `jb_affiliate_router`, 국가법령정보 API 결과, FISIS 결과, JB금융지주 그룹 전략성 공개자료 매핑 결과, 정책 reference, 기존 Specialist Agent summary hint를 하나의 bundle로 묶는다.

Intake는 최종 판단을 하지 않는다. Intake는 데이터를 묶고 readiness를 표시하며, JB Business Agent가 계열사별 preliminary candidate opinion을 생성할 수 있도록 입력 구조를 정리한다.

---

## 1. 파이프라인 내 역할

```mermaid
flowchart TD
    A[deal_role_policy_context.json<br/>업무 역할 분류] --> F[JB Business Intake]
    B[jb_affiliate_routing_context.json<br/>계열사 라우팅] --> F
    C[law_api_results.json<br/>법령/API 결과] --> F
    D[financial_statistics_results.json<br/>FISIS 결과] --> F
    E[group_strategy_results.json<br/>JB금융지주 그룹 전략성 공개자료 매핑] --> F
    G[affiliate_policy.py<br/>계열사별 정책 기준] --> F
    H[law_targets.py<br/>법령/API target reference] --> F
    I[financial_statistics_targets.py<br/>FISIS target reference] --> F
    J[group_strategy_targets.py<br/>그룹 전략성 target reference] --> F
    K[Specialist Agent summary hints] --> F

    F --> L[jb_business_intake_bundle.json]
    F --> M[jb_business_intake_bundle.md]
    F --> N[jb_business_intake_manifest.json]
    F --> O[jb_business_policy_reference.md]
    F --> P[jb_business_financial_statistics_reference.md]

    L --> Q[JB Business Agent]
    Q --> R[affiliate_policy_precheck]
    Q --> S[law_policy_alignment]
    Q --> T[financial_statistics_alignment]
    Q --> U[group_strategy_alignment]
    Q --> V[affiliate_category_fit]
    Q --> W[Auditor Step 3]
```

---

## 2. 경로 원칙

기본 경로는 `company_dir` 기준이다.

```text
data/<field>/<company_dir>/jb_business/intake/
```

네패스 예시는 다음과 같다.

```text
data/반도체/nepes/jb_business/intake/
```

표시명 경로는 fallback 읽기용으로만 사용한다.

```text
data/반도체/네패스/
```

Intake는 다음 순서로 파일을 찾는다.

| 우선순위 | 경로 유형 | 목적 |
|---|---|---|
| 1 | `company_dir` 경로 | 공식 산출물 저장·읽기 기준 |
| 2 | 표시명 경로 | 과거 산출물 fallback 읽기 |
| 3 | 호환 copy | 일부 Agent가 표시명 경로에 저장한 파일 보완 |

---

## 3. 입력 파일

JB Business Intake는 다음 입력을 묶는다.

| 입력 | 경로 예시 | 역할 |
|---|---|---|
| deal_role | `data/반도체/nepes/deal_role/deal_role_policy_context.json` 또는 표시명 fallback | primary role, business opportunity tag, 계열사 mapping hint |
| jb_affiliate_router | `data/반도체/nepes/jb_affiliate_router/jb_affiliate_routing_context.json` | primary, secondary, group_coordinator, deferred 계열사 후보 |
| law_api_results | `data/반도체/nepes/jb_business/law_api_results.json` | 법령/API source_ref, manual/public disclosure target |
| financial_statistics_results | `data/반도체/nepes/jb_business/financial_statistics_results.json` | FISIS source_ref, direct sample, sector context |
| group_strategy_results | `data/반도체/nepes/jb_business/group_strategy_results.json` | JB금융지주 그룹 전략성, 기업금융 연결성, 투자사업 연결성 source_ref |
| affiliate policy reference | 코드 내 정책 기준 | 계열사별 후보 판단 기준 |
| law target reference | 코드 내 target 기준 | 법령/API target 설명 |
| FISIS target reference | 코드 내 target 기준 | FISIS target 설명 |
| group strategy target reference | 코드 내 target 기준 | JB금융그룹 공식 공개자료 target 설명 |
| Specialist summary hints | 각 Agent packet 위치 | 이미 생성된 summary 존재 여부와 missing check |

---

## 4. readiness 기준

Intake는 다음 readiness flag를 만든다.

| readiness key | 의미 |
|---|---|
| `deal_role_found` | deal_role 정책 context를 찾았다. |
| `jb_affiliate_router_found` | 계열사 라우팅 context를 찾았다. |
| `law_api_results_found` | 법령/API 결과를 찾았다. |
| `financial_statistics_results_found` | FISIS 결과를 찾았다. |
| `group_strategy_results_found` | JB금융지주 그룹 전략성 결과를 찾았다. |
| `affiliate_policy_reference_loaded` | 계열사 정책 기준을 로드했다. |
| `law_target_reference_loaded` | 법령 target 기준을 로드했다. |
| `financial_statistics_target_reference_loaded` | FISIS target 기준을 로드했다. |
| `group_strategy_target_reference_loaded` | 그룹 전략성 target 기준을 로드했다. |

`group_strategy_results_found=True`는 단순히 파일 존재만 확인하는 것이 아니라, Agent packet에서 읽을 수 있도록 bundle payload에도 포함되어야 한다. 이 점이 중요하다.

---

## 5. 출력 파일

Intake는 다음 파일을 생성한다.

| 출력 파일 | 역할 |
|---|---|
| `jb_business_intake_bundle.json` | JB Business Agent가 읽는 전체 입력 bundle |
| `jb_business_intake_bundle.md` | 사람이 읽는 bundle 요약 |
| `jb_business_intake_manifest.json` | 입력 파일 존재 여부와 출력 경로 manifest |
| `jb_business_policy_reference.md` | 법령/API target과 manual/internal target 요약 |
| `jb_business_financial_statistics_reference.md` | FISIS target 요약 |

---

## 6. 실행 명령어

FISIS 네트워크 호출 없이 기존 결과를 사용해 Intake와 Agent를 재생성하려면 다음을 실행한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --skip-network `
  --json
```

전체 FISIS를 다시 수집해야 할 때는 다음을 실행한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --affiliates 전북은행,광주은행,JB우리캐피탈,JB자산운용,JB금융지주 `
  --fetch-statistics `
  --max-rows 6000 `
  --json
```

법령/API를 다시 수집해야 할 때는 다음을 먼저 실행한 뒤, `--skip-network` flow로 Intake와 Agent를 재생성한다.

```powershell
python -m jb_business_agent.law_api_client `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --affiliates 전북은행,광주은행,JB우리캐피탈,JB금융지주 `
  --fetch-detail `
  --max-items 10
```

---

## 7. Intake bundle 주요 구조

```text
jb_business_intake_bundle.json
  agent
  intake
  status
  company_dir
  company
  field
  canonical_company_root
  read_fallback_company_roots
  data_ownership
  responsibility_boundary
  intake_readiness
  upstream_files
  checked_paths
  deal_role_context
  jb_affiliate_routing_context
  law_api_results
  financial_statistics_results
  group_strategy_results
  affiliate_policy_reference
  law_target_reference
  financial_statistics_target_reference
  group_strategy_target_reference
  agent_summary_file_hints
  output_files
```

중요한 것은 `group_strategy_results`가 `upstream_files`에 경로만 있는 것이 아니라 bundle payload로 들어가야 한다는 점이다. 그래야 `rules.py`가 `group_strategy_results.group_strategy_results.collected_targets`와 `strategy_alignment`를 읽어 Agent packet에 반영할 수 있다.

---

## 8. Law API 데이터가 Intake에 들어오는 방식

```mermaid
flowchart LR
    A[law_targets.py] --> B[law_api_client.py]
    B --> C[law_api_results.json]
    C --> D[JB Business Intake]
    D --> E[jb_business_policy_reference.md]
    D --> F[jb_business_intake_bundle.json]
    F --> G[JB Business Agent]
    G --> H[law_policy_alignment]
    G --> I[affiliate_policy_precheck.source_refs]
```

Intake는 `law_api_results.fetched_targets`를 읽어 계열사별 source_ref를 보존한다.

| 계열사 | 법령/API 기준 |
|---|---|
| 전북은행 | 은행업감독업무시행세칙 제48조 |
| 광주은행 | 은행업감독업무시행세칙 제48조 |
| JB우리캐피탈 | 여신전문금융업감독규정 |
| JB금융지주 | 금융지주회사법 시행령, 금융지주회사감독규정, 금융회사 지배구조 법령·감독규정, 금융소비자보호 법령·감독규정 |

manual/public disclosure target은 `manual_reference_targets`로 보존된다.

| target | 용도 |
|---|---|
| 내부통제규정 및 그룹 위험관리 기준 | 그룹 내부통제·위험관리 기준 보조 |
| JB금융그룹 지배구조 보고서 | 지배구조·책무구조·내부통제 공개자료 보조 |
| JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준 | 책임금융·환경사회 리스크 보조 |
| JB금융그룹 IR/경영공시 | 그룹 전략성·계열사 사업방향 원천 보조 |
| 금융투자회사 컴플라이언스 매뉴얼 | JB자산운용 내부통제·포트폴리오 편입 기준 보조 |
| 기술/IP·시장성·사업화·회수 가능성 기반 전략투자 검토 기준 | JB인베스트먼트 전략투자 판단 보조 |

---

## 9. FISIS 데이터가 Intake에 들어오는 방식

```mermaid
flowchart LR
    A[financial_statistics_targets.py] --> B[financial_statistics_api_client.py]
    B --> C[financial_statistics_results.json]
    C --> D[JB Business Intake]
    D --> E[jb_business_financial_statistics_reference.md]
    D --> F[jb_business_intake_bundle.json]
    F --> G[JB Business Agent]
    G --> H[financial_statistics_alignment]
    G --> I[financial_statistics_compact_samples]
```

Intake는 FISIS 결과를 다음 기준으로 보존한다.

| 계열사 | 직접 sample 여부 | 의미 |
|---|---|---|
| 전북은행 | 있음 | 은행권 기업여신 환경과 건전성 확인 |
| 광주은행 | 있음 | 은행권 기업여신·지역/중소기업 금융지원 환경 확인 |
| JB우리캐피탈 | 있음 | 비카드여전사 재무상태, 자산건전성, 대출·리스 운용 확인 |
| JB자산운용 | 있음 | 자산운용사 재무상태와 업권 안정성 확인 |
| JB금융지주 | 있음 | 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사 취급 여력 확인 |
| JB인베스트먼트 | 직접 target 아님 | 다른 Specialist Agent output과 공식 출처를 연결 |

---

## 10. Group Strategy 데이터가 Intake에 들어오는 방식

`group_strategy_results.json`은 JB금융지주의 그룹 전략성, 기업금융 연결성, 투자사업 연결성, JB 사업방향·공모전 정의 매칭을 공식 공개자료 source_ref로 고정한다.

```mermaid
flowchart TD
    A[group_strategy_targets.py<br/>공식 공개자료 target] --> B[group_strategy_client.py]
    C[deal_role<br/>업무 역할] --> B
    D[jb_affiliate_router<br/>계열사 배분] --> B
    E[law_api_results<br/>법령·내부통제] --> B
    F[financial_statistics_results<br/>그룹 여력] --> B
    B --> G[group_strategy_results.json]
    G --> H[JB Business Intake Bundle<br/>payload 포함]
    H --> I[JB Business Agent]
    I --> J[group_strategy_alignment]
    I --> K[JB금융지주 public disclosure source_refs]
```

공식 공개자료 source_ref 6개는 다음이다.

| source_ref | 쓰임 |
|---|---|
| JB금융그룹 Investor Relations / 계열사 사업 방향 | 계열사별 사업 렌즈 확인 |
| JB금융그룹 공시자료 / DART 연계 공시 | 공시 원천 추적 |
| JB금융그룹 사업보고서 / 영업보고서 | 사업 내용·영업 현황·계열사 현황 확인 |
| JB금융그룹 지배구조 공시 | 그룹 관제·내부통제·책무구조 확인 |
| JB금융그룹 ESG 보고서 | 책임금융·환경사회 리스크 확인 |
| JB금융그룹 ESG 정책 및 가이드라인 | 기업금융·투자사업·자산운용 후보의 ESG 조건 확인 |

---

## 11. Category Fit 입력 지원

Category Fit은 Intake가 새 API를 호출해서 만드는 데이터가 아니다. Intake가 묶은 기존 입력을 Agent가 해석해 만드는 정규화 결과다.

```mermaid
flowchart TD
    A[Intake Bundle] --> B[JB Business Agent rules.py]
    B --> C[bank_fit]
    B --> D[capital_fit]
    B --> E[asset_management_fit]
    B --> F[investment_fit]
    B --> G[optimal_allocation]

    C --> H[metric_snapshots.affiliate_category_fit]
    D --> H
    E --> H
    F --> H
    G --> H
```

필요 입력은 다음과 같다.

| 입력 | Category Fit에서 쓰는 값 |
|---|---|
| `jb_affiliate_routing_context` | route_type, routing_score, matched_roles, business_scope |
| `group_strategy_results` | enterprise_finance_linkage, investment_business_linkage |
| `law_api_results` | 법령/API source_ref |
| `financial_statistics_results` | FISIS source_ref와 compact sample |
| `agent_summary_file_hints` | Specialist summary 존재 여부 |

정상 결과는 다음 구조로 packet에 들어간다.

```text
affiliate_category_fit
  bank_fit
  capital_fit
  asset_management_fit
  investment_fit
  optimal_allocation
```

---

## 12. 현재 네패스 기준 Intake 해석

현재 Intake가 Agent에 넘기는 계열사 배분 결과는 다음과 같다.

| category | 계열사 | Agent 해석 |
|---|---|---|
| 은행 적합도 | 전북은행, 광주은행 | secondary fit. 기업여신·시설자금 공동검토 후보 |
| 캐피탈 적합도 | JB우리캐피탈 | primary best fit. 설비금융·리스 1차 담당 후보 |
| 자산운용 적합도 | JB자산운용 | deferred reference fit. 포트폴리오 편입은 Liquidity/Risk 확인 후 검증 |
| 인베스트먼트 적합도 | JB인베스트먼트 | deferred reference fit. 전략투자는 Tech/Customer Contract/Risk 확인 후 검증 |
| 그룹 관제 | JB금융지주 | group coordinator. 계열사 배분, 그룹 리스크, 공동검토 구조 관제 |

---

## 13. QA 명령어

### 13.1 Intake bundle 확인

```powershell
$bundlePath = "data\반도체\nepes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText(
  (Resolve-Path $bundlePath),
  [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$bundle.intake_readiness
$bundle.upstream_files
```

### 13.2 group_strategy payload 확인

```powershell
$bundle.group_strategy_results.group_strategy_results.collected_targets |
  Select-Object target_id, reference_name, official_url
```

정상 상태에서는 JB금융그룹 공식 공개자료 source_ref가 확인된다.

### 13.3 Category Fit 확인

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText(
  (Resolve-Path $packetPath),
  [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$packet.affiliate_category_fit.optimal_allocation
$packet.affiliate_category_fit.bank_fit
$packet.affiliate_category_fit.capital_fit
$packet.affiliate_category_fit.asset_management_fit
$packet.affiliate_category_fit.investment_fit
```

---

## 14. Auditor handoff

Intake는 Auditor에게 직접 전달되는 판단 결과가 아니라, JB Business Agent가 Auditor용 packet을 만들기 위한 입력이다.

Auditor Step 3에서 확인해야 할 사항은 다음이다.

| 확인 항목 | Intake가 제공하는 입력 |
|---|---|
| deal role과 계열사 라우팅 정합성 | deal_role, jb_affiliate_router |
| 법령/API 근거 | law_api_results, law_target_reference |
| 업권 여력 | financial_statistics_results, financial_statistics_target_reference |
| 그룹 전략성 | group_strategy_results, group_strategy_target_reference |
| 계열사 배분 적합도 | category fit 생성을 위한 route_type/routing_score와 strategy linkage |
| 부족한 Specialist summary | agent_summary_file_hints |

---

## 15. 개발 원칙

1. Intake는 최종 판단을 하지 않는다.
2. `company_dir` 경로를 기준으로 저장하고 표시명 경로는 fallback으로만 읽는다.
3. 법령/API, FISIS, 그룹 전략성 공개자료는 모두 source_ref를 보존한다.
4. 공식 출처에서 비어 있는 값은 임의로 채우지 않는다.
5. `group_strategy_results`는 readiness flag뿐 아니라 bundle payload로 포함한다.
6. Category Fit은 Intake가 수집한 데이터와 Agent rules가 만드는 정규화 결과다.
7. API 키는 README, packet, 로그 공유본에 직접 노출하지 않는다.
8. 중복된 운영 부록은 현재 상태 기준의 단일 섹션으로 병합한다.

---

## 16. 현재 상태 요약

현재 JB Business Intake 기준으로 연결된 항목은 다음이다.

| 항목 | 상태 |
|---|---|
| deal_role | 연결됨 |
| jb_affiliate_router | 연결됨 |
| law_api_results | 연결됨 |
| financial_statistics_results | 연결됨 |
| group_strategy_results | 연결됨, payload 포함 |
| policy references | 연결됨 |
| group strategy target reference | 연결됨 |
| Agent packet 생성 | 가능 |
| Category Fit 생성 | 가능 |

남은 작업은 Intake 수집 문제가 아니라 Specialist Agent summary 보강이다.
