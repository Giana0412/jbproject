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

Intake의 목적은 “수집된 파일이 있는가”만 체크하는 것이 아니라, Agent가 실제로 읽을 수 있는 payload를 bundle에 포함하는 것이다. 특히 `group_strategy_results`는 readiness뿐 아니라 bundle 내부 payload 포함 여부가 중요하다.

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

### 3.1 deal_role

`deal_role`은 딜이 어떤 업무 역할에 가까운지 정리한다. 네패스 기준으로는 설비금융·리스 역할이 가장 강하게 잡혀, JB우리캐피탈이 1차 후보가 되는 기반을 제공한다.

| 항목 | Intake에서 사용하는 방식 |
|---|---|
| primary_role | 계열사 배분의 핵심 role로 사용 |
| business_opportunity_tags | 설비금융·리스·자산회수 기반 금융 기회 확인 |
| affiliate_mapping_hint | JB우리캐피탈 primary, 은행·지주 secondary/group 관점 확인 |
| decision_questions | 후속 Agent와 Auditor가 볼 검토 질문으로 보존 |

### 3.2 JB Affiliate Router

Router는 계열사 후보와 우선순위를 제공한다.

| 계열사 | route_type | routing_score | Intake 해석 |
|---|---|---:|---|
| JB우리캐피탈 | primary | 100 | 설비금융·리스 1차 담당 후보 |
| 전북은행 | secondary | 43 | 은행 기업여신 공동검토 후보 |
| 광주은행 | secondary | 43 | 은행 기업여신·지역/중소기업 금융지원 후보 |
| JB금융지주 | group_coordinator | 63 | 그룹 관제·계열사 배분 후보 |
| JB자산운용 | deferred | 0 | 포트폴리오 편입 가능성 보존, Specialist summary 대기 |
| JB인베스트먼트 | deferred | 0 | 전략투자 가능성 보존, Specialist summary 대기 |

### 3.3 법령/API 결과

법령/API 결과는 `law_api_results.json`에서 읽는다. Intake는 법령 결과를 판단하지 않고, Agent가 `law_policy_alignment`와 `source_refs`를 만들 수 있도록 그대로 묶는다.

| 계열사 | 법령/API target |
|---|---|
| 전북은행 | 은행업감독업무시행세칙 제48조 |
| 광주은행 | 은행업감독업무시행세칙 제48조 |
| JB우리캐피탈 | 여신전문금융업감독규정 |
| JB금융지주 | 금융지주회사법 시행령 제11조, 금융지주회사감독규정, 지배구조법·시행령·감독규정, 금융소비자보호법·감독규정 |

### 3.4 금융통계/FISIS 결과

FISIS 결과는 `financial_statistics_results.json`에서 읽는다. Intake는 direct sample, source_ref, sector context, sample empty, unsupported category를 구분해 Agent로 넘긴다.

| 계열사 | FISIS 해석 |
|---|---|
| 전북은행 | 은행권 재무상태, 손익, 자본적정성, 유동성, 연체율, 고정이하여신, 유형별 대출채권 |
| 광주은행 | 은행권 기업여신·지역/중소기업 금융지원 환경 |
| JB우리캐피탈 | 비카드여전사 재무상태, 여전업 자산건전성, 대출·리스 운용 |
| JB자산운용 | 자산운용사 재무상태, 업권 안정성 |
| JB금융지주 | 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사 취급 여력 map |
| JB인베스트먼트 | FISIS 직접 target이 아니라 다른 Specialist Agent 결과와 공식 출처 linkage 중심 |

### 3.5 JB금융지주 그룹 전략성 결과

`group_strategy_results.json`은 JB금융지주의 그룹 전략성·기업금융 연결성·투자사업 연결성을 공식 공개자료 source_ref로 묶는다.

| source_ref | Intake에서 쓰는 목적 |
|---|---|
| JB금융그룹 Investor Relations / 계열사 사업 방향 | 계열사 사업 렌즈와 공모전 정의 연결 |
| JB금융그룹 공시자료 / DART 연계 공시 | 사업보고서·IR 자료 원천 추적 |
| JB금융그룹 사업보고서 / 영업보고서 | 사업의 내용, 계열사 현황, 내부통제 확인 |
| JB금융그룹 지배구조 공시 | 그룹 관제, 내부통제, 계열사 배분 근거 |
| JB금융그룹 ESG 보고서 | 책임금융, 환경·사회 리스크 관점 |
| JB금융그룹 ESG 정책 및 가이드라인 | 여신·리스·투자·포트폴리오 편입 후보의 ESG 조건 연결 |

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

`group_strategy_results_found=True`는 단순히 파일 존재만 확인하는 것이 아니라, Agent packet에서 읽을 수 있도록 bundle payload에도 포함되어야 한다.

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

### 6.1 Intake와 Agent만 재생성

FISIS 네트워크 호출 없이 기존 결과를 사용해 Intake와 Agent를 재생성하려면 다음을 실행한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --skip-network `
 --json
```

### 6.2 전체 FISIS 재수집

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

### 6.3 법령/API 재수집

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

### 6.4 그룹 전략성만 재생성

```powershell
python -m jb_business_agent.group_strategy_client `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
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
```

---

## 8. Intake 데이터 흐름 구조

### 8.1 전체 흐름

```mermaid
flowchart TD
 A[deal_role] --> I[JB Business Intake]
 B[jb_affiliate_router] --> I
 C[law_api_results] --> I
 D[financial_statistics_results] --> I
 E[group_strategy_results] --> I
 F[policy references] --> I
 G[target references] --> I
 H[Specialist summary hints] --> I

 I --> J[jb_business_intake_bundle.json]
 I --> K[jb_business_policy_reference.md]
 I --> L[jb_business_financial_statistics_reference.md]

 J --> M[JB Business Agent]
 M --> N[group_strategy_alignment]
 M --> O[affiliate_category_fit]
 M --> P[financial_statistics_alignment]
 M --> Q[law_policy_alignment]
```

### 8.2 group_strategy payload bridge

```mermaid
flowchart LR
 A[group_strategy_results.json] --> B[runner.py reads payload]
 B --> C[jb_business_intake_bundle.json]
 C --> D[rules.py reads bundle payload]
 D --> E[group_strategy_alignment]
 D --> F[JB금융지주 source_refs]
 D --> G[affiliate_category_fit]
```

### 8.3 category fit 지원 흐름

```mermaid
flowchart TD
 A[jb_affiliate_router.routing_score] --> E[Category Fit]
 B[jb_affiliate_router.route_type] --> E
 C[group_strategy_alignment] --> E
 D[law/FISIS/source_refs] --> E
 F[Specialist summary coverage] --> E

 E --> G[은행 적합도]
 E --> H[캐피탈 적합도]
 E --> I[자산운용 적합도]
 E --> J[인베스트먼트 적합도]
 E --> K[최적 담당 계열사 후보]
```

---

## 9. FISIS 결과를 Intake에서 해석하는 방식

### 9.1 direct sample

Direct sample은 특정 계열사 financeCd로 statisticsInfoSearch row를 확보한 경우다. Agent는 이를 compact sample로 줄여 `metric_snapshots`에 넣는다.

### 9.2 sector context

Sector context는 직접 sample이 아니라 업권 환경이나 계열사 취급 여력 map으로 쓰는 source_ref다. JB금융지주의 일부 업권 조합과 JB인베스트먼트는 이 방식이 정상이다.

### 9.3 sample no rows

공식 API에서 row가 없으면 임의로 값을 채우지 않는다. 대체 공식 표, DART, KOFIA, IR, ESG 공개문서 등 fallback target으로 보존한다.

---

## 10. 계열사별 Intake 수집 목적

### 전북은행 / 광주은행

| 수집 목적 | 데이터 |
|---|---|
| 기업여신 환경 | 은행권 재무상태, 손익, 자본적정성, 유동성 |
| 건전성 | 연체율, 고정이하여신, 유형별 대출채권 |
| 정책 정합성 | 은행업감독업무시행세칙 제48조 |
| 후속 summary | Credit & Collateral, Customer Contract, Risk |

### JB우리캐피탈

| 수집 목적 | 데이터 |
|---|---|
| 설비금융·리스 여력 | 비카드여전사 재무상태표, 리스자산, 대출채권 |
| 자산건전성 | 여전업 자산건전성 |
| 정책 정합성 | 여신전문금융업감독규정 |
| 후속 summary | Facility & Leasing, Credit & Collateral, Risk, Customer Contract |

### JB자산운용

| 수집 목적 | 데이터 |
|---|---|
| 포트폴리오 편입 기준 | 자산운용 포트폴리오 편입 관점, 거래 가능성, 리스크 한도 |
| 업권 환경 | 자산운용사 재무상태, 자산운용업권 안정성 |
| 내부통제 | 금융투자회사 컴플라이언스 매뉴얼 관점 |
| 후속 summary | Liquidity, Risk |

### JB인베스트먼트

| 수집 목적 | 데이터 |
|---|---|
| 전략투자 판단 | 기술/IP, 사업화, 고객사 검증, 회수전략 |
| 공식 출처 | KIPRIS, DART, KRX, Specialist Agent outputs |
| 후속 summary | Tech, Customer Contract, Valuation, Market, Risk, Liquidity |

### JB금융지주

| 수집 목적 | 데이터 |
|---|---|
| 그룹 전략성 | JB금융그룹 IR, 사업보고서, 공시자료 |
| 계열사 배분 | Router 결과, 그룹 전략성 source_ref |
| 그룹 리스크 관제 | 지배구조 공시, ESG 보고서, ESG 정책 |
| 법령·감독규정 | 금융지주회사법 시행령, 금융지주회사감독규정, 지배구조법, 금융소비자보호법 |
| 업권 여력 | 금융지주 FISIS sample, 계열사 취급 여력 map |

---

## 11. policy reference markdown

`jb_business_policy_reference.md`는 사람이 빠르게 확인할 수 있는 정책 기준 요약이다.

| 섹션 | 내용 |
|---|---|
| Candidate Labels | 후보 label 설명 |
| Law API Targets | 법령/API로 조회하는 target |
| Manual/Internal Targets | 법령 API가 아니라 manual/reference로 관리하는 target |

Manual/Internal target에는 다음이 포함된다.

| 계열사 | target |
|---|---|
| JB금융지주 | 내부통제규정 및 그룹 위험관리 기준 |
| JB금융지주 | JB금융그룹 지배구조 보고서 |
| JB금융지주 | JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준 |
| JB금융지주 | JB금융그룹 IR/경영공시 |
| JB자산운용 | 금융투자회사 컴플라이언스 매뉴얼 |
| JB인베스트먼트 | 기술/IP·시장성·사업화·회수 가능성 기반 전략투자 검토 기준 |

---

## 12. financial statistics reference markdown

`jb_business_financial_statistics_reference.md`는 FISIS 수집 target을 사람이 읽기 쉽게 정리한다.

| 계열사 | metric |
|---|---|
| 전북은행 | 은행권 재무상태표, 손익계산서, 자본적정성, 유동성, 연체율, 고정이하여신, 유형별 대출채권 |
| 광주은행 | 은행권 재무상태표, 손익계산서, 자본적정성, 유동성, 연체율, 고정이하여신, 유형별 대출채권 |
| JB우리캐피탈 | 비카드여전사 재무상태표, 여전업권 자산건전성, 대출·리스 운용 현황 |
| JB자산운용 | 자산운용사 재무상태, 자산운용업권 안정성 |
| JB금융지주 | 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사별 업권 취급 여력 map |
| JB인베스트먼트 | FISIS 직접 target이 아니라 다른 Agent output linkage 중심 |

---

## 13. Intake 산출물이 Agent에서 쓰이는 방식

```mermaid
flowchart TD
 A[jb_business_intake_bundle.json] --> B[JB Business Agent]
 B --> C[affiliate_policy_precheck]
 B --> D[law_policy_alignment]
 B --> E[financial_statistics_alignment]
 B --> F[group_strategy_alignment]
 B --> G[affiliate_category_fit]
 B --> H[metric_snapshots]
 B --> I[data_gaps]
 B --> J[dma_inputs]

 C --> K[Auditor Step 3]
 D --> K
 E --> K
 F --> K
 G --> K
 H --> K
 I --> L[DMA Reconciliation]
 J --> L
```

---

## 14. QA 명령어

### 14.1 Intake bundle 확인

```powershell
$bundlePath = "data\반도체\nepes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText(
 (Resolve-Path $bundlePath),
 [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$bundle.intake_readiness
$bundle.upstream_files
```

### 14.2 group_strategy payload 확인

```powershell
$bundle.group_strategy_results.group_strategy_results.strategy_alignment."JB금융지주" |
 Select-Object alignment_status, has_usable_source_ref, group_strategy
```

### 14.3 Category Fit 확인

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

### 14.4 Manual/public disclosure target 확인

```powershell
$lawPath = "data\반도체\nepes\jb_business\law_api_results.json"
$law = [System.IO.File]::ReadAllText(
 (Resolve-Path $lawPath),
 [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$law.law_api_results.manual_reference_targets |
 Where-Object { $_.affiliate -eq "JB금융지주" } |
 Select-Object target_id, reference_name, api_target, reference_type, article_hint |
 Format-Table -AutoSize
```

---

## 15. Auditor handoff

Intake output은 Auditor Step 3의 입력 자료다. Intake 자체는 후보 label을 만들지 않고, Agent가 만든 후보 의견도 최종 판단이 아니다.

| handoff 항목 | 설명 |
|---|---|
| deal_role | 업무 역할 논리 확인 |
| jb_affiliate_router | 계열사 후보 배분 확인 |
| law_api_results | 법령/API source_ref 확인 |
| financial_statistics_results | FISIS 업권 여력 확인 |
| group_strategy_results | JB금융지주 그룹전략·기업금융·투자사업 연결성 확인 |
| agent_summary_file_hints | missing Specialist summary 확인 |

---

## 16. 운영 경계

1. Intake는 최종 판단을 하지 않는다.
2. Intake는 source를 임의로 해석해 결론을 만들지 않는다.
3. 공식 API에서 값이 없으면 empty, unsupported, manual linkage로 보존한다.
4. group_strategy 결과는 파일 존재뿐 아니라 bundle payload 포함까지 확인한다.
5. Category Fit은 Agent output에서 정규화되며, Intake는 필요한 입력을 전달한다.
6. Specialist summary가 없으면 missing으로 남긴다.
7. README는 기존 내용을 삭제하기보다 병합·정리·보강한다.

---

## 17. 현재 상태 요약

| 영역 | 상태 |
|---|---|
| deal_role | 설비금융·리스 역할로 정리되어 Router에 연결 |
| jb_affiliate_router | JB우리캐피탈 primary, 전북은행·광주은행 secondary, JB금융지주 group coordinator, JB자산운용·JB인베스트먼트 deferred |
| law_api_results | 법령/API source_ref와 manual/public disclosure target 연결 |
| financial_statistics_results | FISIS source_ref와 compact sample 연결 |
| group_strategy_results | 공식 공개자료 6건 source_ref로 JB금융지주 그룹 전략성 연결 |
| agent packet | group_strategy_alignment과 affiliate_category_fit까지 반영 |
| 남은 병목 | 다른 Specialist Agent summary 보강 |

## 상세 병합 보강

아래 내용은 이전 README에 있던 상세 설명 중 최신 README에서 축약되었거나 빠진 항목을 현재 실행 구조 기준으로 다시 붙인 것이다. 최신 README의 기존 구조도와 흐름은 유지하고, 누락된 구조도와 운영 설명만 보강한다.

### 추가 구조도와 흐름 요약

#### 보강 구조도 1

```mermaid
flowchart TD
 DR[deal_role_policy_context.json\nprimary_role=R2_FACILITY_LEASING_FINANCE] --> IN[JB Business Intake]
 RT[jb_affiliate_routing_context.json\nJB우리캐피탈 primary\n전북·광주 secondary\nJB금융지주 group coordinator] --> IN

 LT[law_targets.py] --> LAW[law_api_results.json\nfetched_targets 10\nmanual_reference_targets 4]
 FT[financial_statistics_targets.py] --> FISIS[financial_statistics_results.json\nsource_ref 385\ncompact sample 37]

 LAW --> IN
 FISIS --> IN
 SP[Specialist packet hints\nfinance/tech/valuation/market/macro found\ncredit_collateral/facility/customer/liquidity/risk missing] --> IN

 IN --> B[jb_business_intake_bundle.json]
 IN --> M[jb_business_intake_manifest.json]
 IN --> PR[jb_business_policy_reference.md]
 IN --> FR[jb_business_financial_statistics_reference.md]

 B --> AG[JB Business Agent]
 PR --> AG
 FR --> AG
 AG --> PK[jb_business_agent_packet.json]
 PK --> AU[Auditor Step 3/4]
```

#### 보강 구조도 2

```mermaid
flowchart LR
 B[jb_business_intake_bundle.json] --> LA[law_policy_alignment]
 B --> FA[financial_statistics_alignment]
 B --> RA[routing_alignment]
 B --> SA[specialist_agent_coverage]

 LA --> AP[affiliate_policy_precheck]
 FA --> AP
 RA --> AP
 SA --> AP

 AP --> OUT[jb_business_agent_packet.json]
 FA --> MS[metric_snapshots\nfinancial_statistics_compact_samples]
 LA --> SR[source_refs\nlaw_api 10건]
 MS --> OUT
 SR --> OUT

 OUT --> AU3[Auditor Step 3]
 OUT --> AU4[Auditor Step 4]
```

#### 보강 구조도 3

```mermaid
flowchart TD
 subgraph U[Upstream official and project artifacts]
 A[deal_role_policy_context.json<br/>primary_role=R2]
 B[jb_affiliate_routing_context.json<br/>계열사 라우팅]
 C[law_api_results.json<br/>법령/API 10건<br/>내부통제·지배구조·금융소비자보호]
 D[financial_statistics_results.json<br/>FISIS source_ref 385건<br/>compact sample 37건]
 E[group_strategy_results.json<br/>JB금융지주 public disclosure source_ref 6건]
 end

 subgraph R[Static references]
 F[affiliate_policy.py]
 G[law_targets.py]
 H[financial_statistics_targets.py]
 I[group_strategy_targets.py]
 end

 subgraph I2[JB Business Intake]
 J[runner.py<br/>현재 구조 payload included]
 K[jb_business_intake_bundle.json<br/>BUNDLE_READY]
 L[jb_business_policy_reference.md]
 M[jb_business_financial_statistics_reference.md]
 N[jb_business_intake_manifest.json]
 end

 subgraph A2[JB Business Agent]
 O[rules.py<br/>group strategy bundle bridge]
 P[jb_business_agent_packet.json]
 Q[group_strategy_alignment<br/>source_ref_available]
 R2[JB금융지주 precheck source_refs<br/>jb_group_public_disclosure 6건]
 end

 A --> J
 B --> J
 C --> J
 D --> J
 E --> J
 F --> J
 G --> J
 H --> J
 I --> J
 J --> K
 J --> L
 J --> M
 J --> N
 K --> O
 O --> P
 P --> Q
 P --> R2
```

#### 텍스트 흐름 요약 1

```text
0. deal_role
1. jb_affiliate_router
1.5. jb_business_law_api
1.6. jb_business_financial_statistics
1.7. jb_business_group_strategy
2. jb_business_intake
3. jb_business_agent
4. auditor
5. chair
```

#### 텍스트 흐름 요약 2

```text
1. financial_statistics_api_client
2. jb_business_intake
3. jb_business_agent
```

### 상세 설명 병합 항목

### 출력 경로 원칙

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

출력 기준은 항상 `company_dir`이다.

예를 들어 회사 표시명이 `네패스`, company_dir이 `nepes`라면 출력은 반드시 다음 경로에 생성된다.

```text
data/반도체/nepes/jb_business/intake/
```

다음 경로는 fallback 읽기용으로만 허용한다.

```text
data/반도체/네패스/...
```

즉, 표시명 폴더는 과거 산출물을 찾기 위한 fallback일 뿐이며, 새 산출물의 canonical path가 아니다.

---

### FISIS 결과를 Intake에서 어떻게 해석하는가

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

FISIS 현재 구조 결과는 단순히 “데이터 있음/없음”으로 보지 않는다. Intake는 다음 구분을 유지한 채 bundle에 넣는다.

#### 8.1 direct sample

특정 JB 계열사의 financeCd가 직접 선택되고, 그 financeCd로 `statisticsInfoSearch` 원자료 sample을 조회한 경우다.

예시:

```text
전북은행: A / 0010022 / 전북은행
광주은행: A / 0010019 / 광주은행
JB우리캐피탈: T / 0010267 / 제이비우리캐피탈㈜
JB자산운용: G / 0011974 / 제이비자산운용
JB금융지주: L / 0013406 / JB금융지주
```

#### 8.2 sector context

해당 권역은 계열사 직접 sample이 아니라 업권 환경 source_ref로만 쓰는 경우다.

예시:

```text
JB우리캐피탈 K/N/C:
- K 리스사
- N 신기술금융사
- C 신용카드사

JB금융지주 A/K/G:
- A 은행권
- K 리스사
- G 자산운용사
```

이 값들은 계열사 직접 재무 수치가 아니라 업권 환경과 계열사 취급 여력 map으로 해석해야 한다.

#### 8.3 sample no rows

공식 API source_ref와 financeCd는 있으나 해당 통계표 원자료 row가 비어 있는 경우다.

현재 주의할 대표 항목:

```text
JB자산운용 SG002 sample no rows
JB자산운용 SG102 sample no rows
```

이 항목은 JB Business Agent의 data gap과 required follow-up으로 넘어갈 수 있다.

---

### 계열사별 Intake 수집 목적

> 병합 메모: 기존 상세 설명 보강. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 전북은행 / 광주은행

수집 목적:

```text
딥테크 기업여신 검토 시 은행권의 대출 건전성, 연체율, 유동성, 자본적정성 환경을 반영한다.
```

주요 데이터:

```text
- 재무상태표
- 연결 재무상태표
- 손익계산서
- 부문별 손익
- 자본적정성
- 유동성
- 연체율
- 고정이하여신
- 유형별 대출채권
```

JB Business Agent 활용:

```text
- 전북은행/광주은행 기업여신 후보 의견
- 상환능력과 신용위험을 직접 계산하는 것이 아니라 은행권 취급 환경 context 제공
- Credit & Collateral, Finance, Risk Agent 결과와 결합
```

---

#### JB우리캐피탈

수집 목적:

```text
딥테크 기업의 CAPEX, 장비 도입, 설비금융·리스 검토 시 여전업권 환경과 JB우리캐피탈 직접 할부금융사 context를 반영한다.
```

주요 데이터:

```text
- 할부금융사 재무상태표
- 비카드여전사 재무상태표 관련 source_ref
- 리스사 업권 source_ref
- 신기술금융사 업권 source_ref
- 신용카드사 참고 source_ref
- 여전업권 자산건전성
- 대출·리스 운용 현황
```

JB Business Agent 활용:

```text
- JB우리캐피탈 설비금융·리스 후보 의견
- Facility & Leasing Agent의 장비·잔존가치·CAPEX 판단 보조
- Risk 및 Credit & Collateral Agent 결과와 결합
```

---

#### JB자산운용

수집 목적:

```text
자산운용 포트폴리오 편입 후보 검토 시 자산운용업권 안정성, 운용사 재무상태, 투자일임/집합투자업권 context를 반영한다.
```

주요 데이터:

```text
- 자산운용사 재무상태 source_ref
- 자산운용사 주요 영업활동 source_ref
- 투자일임 현황 source_ref
- 제이비자산운용 직접 financeCd sample 가능 항목
```

주의:

```text
SG002, SG102는 source_ref 또는 financeCd는 있으나 sample row가 없을 수 있다.
```

JB Business Agent 활용:

```text
- 포트폴리오 편입 가능성 보조 context
- Liquidity Agent의 거래대금, 시가총액, 편입한도 판단과 결합
- Valuation, Market, Risk Agent 결과와 결합
```

---

#### JB인베스트먼트

수집 목적:

```text
FISIS 직접 수집이 아니라 Tech, Customer Contract, Valuation, Liquidity, Risk Agent 결과를 통해 전략투자 판단을 보조한다.
```

주요 데이터:

```text
- 특허/IP
- 핵심 기술
- 고객사 채택
- 사업화 근거
- 후속투자 가능성
- 회수 가능성
- 밸류에이션
- 유동성/exit 가능성
```

JB Business Intake는 이 데이터를 직접 API로 수집하지 않고 summary file hint로 연결한다.

---

#### JB금융지주

수집 목적:

```text
그룹 차원의 자산 규모, 자본 구조, 연결 재무 안정성, 계열사 확장 여력, 공동검토 필요성을 확인한다.
```

주요 데이터:

```text
- 금융지주회사 재무상태
- 자본 구조
- BIS 기준 자기자본비율
- 기본자본 비율
- 보통주자본 비율
- 자기자본
- 위험가중자산
- 은행/리스/자산운용 업권 source_ref
```

JB Business Agent 활용:

```text
- 그룹 전략성
- 계열사 배분
- 그룹 리스크
- 계열사 취급 여력
- 공동검토 구조
- 내부통제 정합성
```

---

### QA 체크리스트

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

Intake 실행 후 다음을 확인한다.

```text
[경로]
□ output path가 data/<field>/<company_dir>/jb_business/intake인지
□ data/<field>/<company>/...는 fallback으로만 쓰이는지

[입력 발견]
□ deal_role_found = true
□ jb_affiliate_router_found = true
□ law_api_results_found = true
□ financial_statistics_results_found = true
□ affiliate_policy_reference_loaded = true
□ law_target_reference_loaded = true
□ financial_statistics_target_reference_loaded = true

[FISIS]
□ period.startBaseMm = 202103인지
□ direct_sample_part_divs와 sector_context_part_divs가 구분되어 있는지
□ JB우리캐피탈 K/N/C가 직접 sample로 오해되지 않는지
□ JB금융지주 A/K/G가 직접 sample로 오해되지 않는지
□ JB자산운용 financeCd가 0011974로 잡히는지

[Agent 연결]
□ agent_summary_file_hints에 jb_business 자기 자신이 required missing으로 잡히지 않는지
□ 다른 Specialist Agent summary가 없으면 data gap으로 넘길 수 있는지
```

---

### 현재 남은 작업

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

JB Business Intake는 현재 MVP 기준으로 필요한 bundle 생성 기능을 갖추고 있다. 다음 작업은 Intake보다 후단 연결이 중심이다.

```text
1. Auditor Step 3에서 JB Business Agent packet을 명시적으로 읽도록 보강
2. Auditor Step 4 DMA Reconciliation에서 jb_business dma_inputs 반영
3. Chair 보고서에서 Auditor 최종 판단과 JB Business Agent 후보 의견 구분 표시
4. 다른 Specialist Agent summary 보강
5. JB자산운용 SG002/SG102 sample no rows에 대한 공식 보조 출처 확인
```

---

### 개발 원칙

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

```text
- Intake는 최종 판단하지 않는다.
- Intake는 데이터와 reference를 묶는 역할만 수행한다.
- 출력 경로는 company_dir 기준으로 통일한다.
- 표시명 경로는 fallback 읽기용으로만 둔다.
- source_ref와 sample row를 구분한다.
- direct sample과 sector context를 구분한다.
- 공식 API에서 비어 있는 값은 억지로 채우지 않는다.
- API key는 원문 저장하지 않는다.
- Agent 이름은 JB Business Agent로만 쓴다.
```

---
---

---

### 운영 상태

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

이 섹션은 최신 `team-a-JB-main(9).zip` 실행 결과를 반영한다. 기존 1~15번의 Intake 설계 원칙은 유지한다. 다만 과거 FISIS 현재 구조/현재 구조.x와 Law API 현재 구조 부록은 아래 최신 상태로 통합한다.

#### 16.1 Intake 최종 정상 판정

| 확인 항목 | 최신 값 | 해석 |
|---|---|---|
| status | `BUNDLE_READY` | 정상 |
| company_dir | `nepes` | canonical path 기준 정상 |
| company | `네패스` | 표시명 정상 |
| field | `반도체` | 업종 정상 |
| deal_role_found | `true` | 0단계 role context 연결 |
| jb_affiliate_router_found | `true` | 1단계 계열사 라우팅 연결 |
| law_api_results_found | `true` | Law API 현재 구조 결과 연결 |
| financial_statistics_results_found | `true` | FISIS 현재 구조 결과 연결 |
| affiliate_policy_reference_loaded | `true` | 계열사 정책 reference 로드 |
| law_target_reference_loaded | `true` | 법령 target reference 로드 |
| financial_statistics_target_reference_loaded | `true` | FISIS target reference 로드 |

#### 16.2 최신 upstream 파일

| 입력 | 최신 경로 | 설명 |
|---|---|---|
| Deal Role | `data/반도체/네패스/deal_role/deal_role_policy_context.json` | `R2_FACILITY_LEASING_FINANCE` 판정, 설비금융·리스 trigger |
| JB Affiliate Router | `data/반도체/nepes/jb_affiliate_router/jb_affiliate_routing_context.json` | JB우리캐피탈 primary, 전북/광주 secondary, JB금융지주 group coordinator |
| Law API results | `data/반도체/nepes/jb_business/law_api_results.json` | fetched target 10건 + manual/public disclosure target 4건 |
| FISIS results | `data/반도체/nepes/jb_business/financial_statistics_results.json` | FISIS source_ref 385건, compact sample 37건 |
| Policy reference | `src/jb_business_agent/affiliate_policy.py` 등 | 계열사별 판단 기준 |
| Law target reference | `src/jb_business_agent/law_targets.py` | 법령·감독규정·공개문서 fallback target |
| FISIS target reference | `src/jb_business_agent/financial_statistics_targets.py
src/jb_business_agent/group_strategy_targets.py` | 업권별 FISIS target |

---

### Law API 데이터가 Intake에 들어오는 방식

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 18.1 fetched_targets 10건

Intake는 `law_api_results.law_api_results.fetched_targets`를 읽어 법령/API source_ref를 bundle에 포함한다.

| 계열사 | reference_name | api_target | Intake에서의 의미 |
|---|---|---|---|
| 전북은행 | 은행업감독업무시행세칙 제48조 | `admrul` | 은행 기업여신 심사·승인·사후관리 기준 |
| 광주은행 | 은행업감독업무시행세칙 제48조 | `admrul` | 은행 기업여신 심사·승인·사후관리 기준 |
| JB우리캐피탈 | 여신전문금융업감독규정 | `admrul` | 설비금융·리스·자산건전성 감독규정 기준 |
| JB금융지주 | 금융지주회사법 시행령 제11조 | `law` | 그룹 전략·자회사 업무지원 근거 |
| JB금융지주 | 금융지주회사감독규정 | `admrul` | 금융지주회사 감독·위험관리·자회사 관리 기준 |
| JB금융지주 | 금융회사의 지배구조에 관한 법률 | `law` | 지배구조·내부통제·위험관리 기준 |
| JB금융지주 | 금융회사의 지배구조에 관한 법률 시행령 | `law` | 지배구조법 세부 기준 |
| JB금융지주 | 금융회사지배구조감독규정 | `admrul` | 지배구조 내부규범·공시·위험관리 기준 |
| JB금융지주 | 금융소비자 보호에 관한 법률 | `law` | 금융소비자 보호·판매행위 준수 기준 |
| JB금융지주 | 금융소비자 보호에 관한 감독규정 | `admrul` | 금융소비자보호 감독규정상 내부통제·분쟁 예방 |

#### 18.2 manual_reference_targets 4건

아래 4건은 법령 API 직접 조회 대상이 아니라, JB금융그룹 공개문서 또는 내부 기준으로 보강해야 하는 reference target이다. Intake는 이들을 `Manual/Internal Targets`로 policy reference markdown에 기록한다.

| target_id | reference_name | reference_type | 수집/연결 방식 |
|---|---|---|---|
| `jb_financial_group_internal_control_reference` | 내부통제규정 및 그룹 위험관리 기준 | `internal_control_reference` | 내부 정책 table 또는 공개 위험관리 설명과 연결 |
| `jb_financial_group_governance_report_public_disclosure` | JB금융그룹 지배구조 보고서 | `public_disclosure_governance_report` | JB금융그룹 홈페이지/경영공시/지배구조 보고서 PDF |
| `jb_financial_group_esg_environment_social_risk_public_disclosure` | JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준 | `public_disclosure_esg_report` | ESG 보고서/지속가능경영보고서/환경·사회 리스크 관리 문서 |
| `jb_financial_group_ir_management_disclosure_reference` | JB금융그룹 IR/경영공시 | `public_disclosure_ir_management` | IR 자료/경영공시/사업보고서/그룹 전략 자료 |

#### 18.3 policy reference markdown 반영

`jb_business_policy_reference.md`에는 다음처럼 표시되어야 한다.

```text

### Law API Targets

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

- JB우리캐피탈: 여신전문금융업감독규정 ...
- 전북은행: 은행업감독업무시행세칙 제48조 ...
- 광주은행: 은행업감독업무시행세칙 제48조 ...
- JB금융지주: 금융지주회사법 시행령 제11조 ...
- JB금융지주: 금융지주회사감독규정 ...
- JB금융지주: 금융회사의 지배구조에 관한 법률 ...
- JB금융지주: 금융회사의 지배구조에 관한 법률 시행령 ...
- JB금융지주: 금융회사지배구조감독규정 ...
- JB금융지주: 금융소비자 보호에 관한 법률 ...
- JB금융지주: 금융소비자 보호에 관한 감독규정 ...

### Manual/Internal Targets

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

- JB금융지주: 내부통제규정 및 그룹 위험관리 기준
- JB금융지주: JB금융그룹 지배구조 보고서
- JB금융지주: JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준
- JB금융지주: JB금융그룹 IR/경영공시
- JB자산운용: 금융투자회사 컴플라이언스 매뉴얼
- JB인베스트먼트: 기술/IP·시장성·사업화·회수 가능성 기반 전략투자 검토 기준
```

---

### FISIS 데이터가 Intake에 들어오는 방식

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 19.1 요약

| 계열사 | sample 수 | Intake 연결 목적 |
|---|---:|---|
| 전북은행 | 10 | 은행 기업여신 여력, 건전성, 유동성, 대출채권 구조 |
| 광주은행 | 10 | 은행 기업여신 여력, 건전성, 유동성, 대출채권 구조 |
| JB우리캐피탈 | 6 | 비카드여전사 재무상태, 자산건전성, 대출·리스 운용 |
| JB자산운용 | 4 | 자산운용사 재무상태, 업권 안정성 |
| JB금융지주 | 7 | 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사 취급 여력 |
| JB인베스트먼트 | 0 | FISIS 직접 target이 아니라 Specialist linkage 중심 |

#### 19.2 listNo별 연결

| 계열사 | listNo |
|---|---|
| 전북은행 | `SA023`, `SA004`, `SA029`, `SA030`, `SA014`, `SA018`, `SA040`, `SA044`, `SA041`, `SA045` |
| 광주은행 | `SA023`, `SA004`, `SA029`, `SA030`, `SA014`, `SA018`, `SA040`, `SA044`, `SA041`, `SA045` |
| JB우리캐피탈 | `ST103`, `ST104`, `ST117`, `ST021`, `ST109`, `ST114` |
| JB자산운용 | `SG202`, `SG038`, `SG025`, `SG033` |
| JB금융지주 | `SL003`, `SL004`, `SL008`, `SL026`, `SL009`, `SL006`, `SL007` |

#### 19.3 Intake가 만든 financial statistics reference

`jb_business_financial_statistics_reference.md`는 다음 target을 요약한다.

```text
- JB우리캐피탈: 설비금융·리스·기업금융 / specialized_credit_finance_statistics
- 전북은행: 은행 기업여신 / banking_sector_statistics
- 광주은행: 은행 기업여신·지역/중소기업 금융지원 / banking_sector_statistics
- JB금융지주: 그룹 전략·계열사 배분·공동검토 / financial_holding_group_statistics
- JB자산운용: 자산운용 포트폴리오 편입 / asset_management_sector_statistics
- JB인베스트먼트: FISIS 직접 target 없음. Tech, Customer Contract, Valuation, Liquidity, Risk, Market, Macro output linkage 중심
```

---

### Recollection Audit 결과

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

| 항목 | 최신 값 |
|---|---:|
| total_items | 25 |
| recollection_needed_count | 19 |
| P1 | 14 |
| P2 | 5 |
| INFO | 6 |
| missing_specialist_summary | 19 |
| collected_usable | 5 |
| manual_agent_output_linkage | 1 |

#### 21.1 P1 우선 보강

| Agent | 건수 | 대상 |
|---|---:|---|
| Risk | 6 | 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 |
| Credit & Collateral | 3 | 전북은행, 광주은행, JB우리캐피탈 |
| Customer Contract | 3 | 전북은행, 광주은행, JB인베스트먼트 |
| Facility & Leasing | 1 | JB우리캐피탈 |
| Liquidity | 1 | JB자산운용 |

#### 21.2 P2 후속 보강

| Agent | 건수 | 대상 |
|---|---:|---|
| Liquidity | 2 | JB금융지주, JB인베스트먼트 |
| Credit & Collateral | 1 | JB금융지주 |
| Facility & Leasing | 1 | JB금융지주 |
| Customer Contract | 1 | JB우리캐피탈 |

---

### 실행 및 검증 명령어

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 22.1 Law API 전체 재수집

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"
$env:LAW_OPEN_API_OC = "발급받은_국가법령정보센터_OC"

python -m jb_business_agent.law_api_client `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --affiliates 전북은행,광주은행,JB우리캐피탈,JB금융지주 `
 --fetch-detail `
 --max-items 10
```

#### 22.2 FISIS 전체 재수집

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"
$env:FISIS_API_KEY = "발급받은_FISIS_인증키"

python -m jb_business_agent.financial_statistics_flow `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --affiliates 전북은행,광주은행,JB우리캐피탈,JB자산운용,JB금융지주 `
 --fetch-statistics `
 --max-rows 6000 `
 --json
```

#### 22.3 Intake/Agent만 재생성

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.financial_statistics_flow `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --skip-network `
 --json
```

#### 22.4 Recollection Audit 재생성

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.recollection_audit `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

#### 22.5 Manual/public disclosure target 확인

```powershell
$lawPath = "data\반도체\nepes\jb_business\law_api_results.json"
$law = [System.IO.File]::ReadAllText((Resolve-Path $lawPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$law.law_api_results.manual_reference_targets |
 Where-Object { $_.affiliate -eq "JB금융지주" } |
 Select-Object target_id, reference_name, api_target, reference_type, article_hint |
 Format-Table -AutoSize
```

---

### Intake README 운영 원칙

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

```text
- 기존 Intake 설계 원칙은 유지한다.
- 출력 경로는 company_dir 기준으로 유지한다.
- 표시명 경로는 fallback 읽기용으로만 둔다.
- Law API fetched target과 manual/public disclosure target을 구분한다.
- FISIS source_ref와 statisticsInfoSearch sample을 구분한다.
- JB인베스트먼트는 FISIS 직접 target이 아니라 Specialist output linkage 중심이다.
- Intake는 최종 판단을 하지 않고, JB Business Agent가 읽을 bundle만 생성한다.
```


---

### JB금융지주 그룹 전략성 public disclosure intake 보강 현재 구조

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 24.1 정상 판정

`jb_business_intake`는 현재 구조부터 `group_strategy_results.json` payload를 readiness 표시만 하는 것이 아니라 실제 bundle 안에 포함한다. 이 변경은 이전 구조에서 발견된 packet 반영 실패를 해결하기 위한 bridge 수정이다.

정상 실행 시 기대값은 다음과 같다.

```text
status = BUNDLE_READY
intake_readiness.group_strategy_results_found = true
intake_readiness.group_strategy_target_reference_loaded = true
upstream_files.group_strategy_results_json = data/<field>/<company_dir>/jb_business/group_strategy_results.json
output_files.group_strategy_results_json = data/<field>/<company_dir>/jb_business/group_strategy_results.json
```

이 상태가 되어야 `rules.py`가 `group_strategy_results`를 읽고, Agent packet에서 `alignment_status=source_ref_available`, `has_usable_source_ref=true`, `jb_group_public_disclosure source_ref 6건`으로 반영할 수 있다.

#### 24.2 보강 목적

기획안 Step 2의 `[JB금융지주] 그룹 전략성` 항목은 다음 데이터를 요구한다.

- 반도체·딥테크와 미래금융/기업금융/투자사업 연결성
- JB 사업방향/공모전 정의 1:1 매칭
- 기업금융 연결성: 계열사 기준
- 투자사업 연결성: 계열사 기준

이 항목은 FISIS 수치만으로 해결되지 않는다. FISIS는 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사 취급 여력 map을 제공하지만, “JB 사업방향/공모전 정의와 1:1 매칭”은 JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG 공개문서와 라우팅 결과를 함께 묶어야 한다.

따라서 JB Business Intake는 `group_strategy_results.json`을 upstream으로 읽고, 그 payload를 `jb_business_intake_bundle.json` 안에 넣어 Agent가 읽을 수 있게 한다.

#### 24.3 추가 upstream 파일

```text
data/<field>/<company_dir>/jb_business/group_strategy_results.json
data/<field>/<company_dir>/jb_business/group_strategy_results.md
```

생성 담당은 다음 모듈이다.

```text
src/jb_business_agent/group_strategy_client.py
```

이 파일은 다음 입력을 묶어 public disclosure 기반 그룹 전략성 매핑 결과를 만든다.

```text
1. JB금융그룹 공식 public disclosure target 6건
2. deal_role_policy_context.json
3. jb_affiliate_routing_context.json
4. law_api_results.json
5. financial_statistics_results.json
```

#### 24.4 Intake readiness와 bundle payload

현재 구조 기준 readiness는 다음 key를 포함한다.

```json
{
 "deal_role_found": true,
 "jb_affiliate_router_found": true,
 "law_api_results_found": true,
 "financial_statistics_results_found": true,
 "group_strategy_results_found": true,
 "affiliate_policy_reference_loaded": true,
 "law_target_reference_loaded": true,
 "financial_statistics_target_reference_loaded": true,
 "group_strategy_target_reference_loaded": true
}
```

현재 구조의 핵심은 readiness뿐 아니라 payload를 포함하는 것이다.

```json
{
 "group_strategy_results": {
 "agent": "jb_business_group_strategy_client",
 "status": "GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY",
 "group_strategy_results": {
 "collected_targets": ["공식 public disclosure target 6건"],
 "strategy_alignment": {
 "JB금융지주": {
 "alignment_status": "source_ref_available",
 "has_usable_source_ref": true
 }
 }
 }
 },
 "group_strategy_target_reference": {
 "official_public_disclosure_targets": ["공식 공개문서 target 6건"]
 }
}
```

`upstream_files`와 `checked_paths`에도 다음 경로가 남아야 한다.

```json
{
 "group_strategy_results_json": "C:\\Agent_6.9\\data\\반도체\\nepes\\jb_business\\group_strategy_results.json"
}
```

#### 24.5 최신 Intake 데이터 흐름 구조

```mermaid
flowchart TD
 subgraph U[Upstream official and project artifacts]
 A[deal_role_policy_context.json<br/>primary_role=R2]
 B[jb_affiliate_routing_context.json<br/>계열사 라우팅]
 C[law_api_results.json<br/>법령/API 10건<br/>내부통제·지배구조·금융소비자보호]
 D[financial_statistics_results.json<br/>FISIS source_ref 385건<br/>compact sample 37건]
 E[group_strategy_results.json<br/>JB금융지주 public disclosure source_ref 6건]
 end

 subgraph R[Static references]
 F[affiliate_policy.py]
 G[law_targets.py]
 H[financial_statistics_targets.py]
 I[group_strategy_targets.py]
 end

 subgraph I2[JB Business Intake]
 J[runner.py<br/>현재 구조 payload included]
 K[jb_business_intake_bundle.json<br/>BUNDLE_READY]
 L[jb_business_policy_reference.md]
 M[jb_business_financial_statistics_reference.md]
 N[jb_business_intake_manifest.json]
 end

 subgraph A2[JB Business Agent]
 O[rules.py<br/>group strategy bundle bridge]
 P[jb_business_agent_packet.json]
 Q[group_strategy_alignment<br/>source_ref_available]
 R2[JB금융지주 precheck source_refs<br/>jb_group_public_disclosure 6건]
 end

 A --> J
 B --> J
 C --> J
 D --> J
 E --> J
 F --> J
 G --> J
 H --> J
 I --> J
 J --> K
 J --> L
 J --> M
 J --> N
 K --> O
 O --> P
 P --> Q
 P --> R2
```

#### 24.6 공식 공개문서 target 6건

| source_ref | 역할 |
|---|---|
| JB금융그룹 Investor Relations / 계열사 사업 방향 | 계열사별 사업 렌즈를 그룹 전략성과 연결 |
| JB금융그룹 공시자료 / DART 연계 공시 | 사업보고서, 분기보고서, IR 안내공시, 경영공시 원천 연결 |
| JB금융그룹 사업보고서 / 영업보고서 | 사업 내용, 영업 현황, 내부통제, 계열사 현황 확인 |
| JB금융그룹 지배구조 공시 | 이사회, 위원회, 책무구조, 내부통제, 위험관리 확인 |
| JB금융그룹 ESG 보고서 | 책임금융, 환경·사회 리스크, 지속가능경영 확인 |
| JB금융그룹 ESG 정책 및 가이드라인 | 기업금융·투자사업·자산운용 후보의 ESG/환경사회 리스크 조건 확인 |

#### 24.7 JB금융지주 항목별 intake 판정

| 항목 | Intake 기준 판정 | 설명 |
|---|---|---|
| 그룹 전략성 | 수집/연결 완료 | `group_strategy_results.strategy_alignment.JB금융지주`에 들어감 |
| 기업금융 연결성 | 수집/연결 완료 | 전북은행·광주은행·JB우리캐피탈 active route와 공식 공개문서 source_ref를 연결 |
| 투자사업 연결성 | JB Business 기준 수집/연결 완료 | JB자산운용·JB인베스트먼트 투자사업 축을 source_ref로 보존. 단 최종 투자 판단은 Liquidity/Risk/Customer Contract 등 Specialist summary 필요 |
| JB 사업방향/공모전 정의 1:1 매칭 | 수집/연결 완료 | official public disclosure target과 router/deal_role을 연결해 Agent packet으로 전달 |

#### 24.8 실행 순서

`financial_statistics_flow` 현재 구조부터는 `group_strategy_client`가 자동 실행된다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.financial_statistics_flow `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --skip-network `
 --json
```

단독으로 생성하려면 다음을 실행한다.

```powershell
python -m jb_business_agent.group_strategy_client `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

그 뒤 Intake만 다시 만들 수도 있다.

```powershell
python -m data_intake.jb_business_intake.runner `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

#### 24.9 Intake 확인 명령

```powershell
$bundlePath = "data\반도체\nepes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText(
 (Resolve-Path $bundlePath),
 [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$bundle.intake_readiness.group_strategy_results_found
$bundle.intake_readiness.group_strategy_target_reference_loaded
$bundle.upstream_files.group_strategy_results_json
$bundle.group_strategy_results.status
$bundle.group_strategy_results.group_strategy_results.strategy_alignment."JB금융지주".alignment_status
$bundle.group_strategy_results.group_strategy_results.strategy_alignment."JB금융지주".has_usable_source_ref
$bundle.group_strategy_results.group_strategy_results.collected_targets.Count
```

정상 기대값은 다음과 같다.

```text
group_strategy_results_found = True
group_strategy_target_reference_loaded = True
status = GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY
alignment_status = source_ref_available
has_usable_source_ref = True
collected_targets.Count = 6
```

#### 24.10 Agent packet 확인 명령

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText(
 (Resolve-Path $packetPath),
 [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$packet.group_strategy_alignment."JB금융지주" |
 Select-Object alignment_status, has_usable_source_ref, group_strategy

$packet.affiliate_policy_precheck."JB금융지주".source_refs |
 Where-Object { $_.source_type -eq "jb_group_public_disclosure" } |
 Select-Object target_id, reference_name, official_url
```

정상 기대값은 다음과 같다.

```text
alignment_status = source_ref_available
has_usable_source_ref = True
source_type = jb_group_public_disclosure
source_ref count = 6
```

#### 24.11 운영 경계

Intake가 해결하는 것은 `group_strategy_results.json`을 Agent가 읽을 수 있도록 bundle에 포함하는 것이다. Intake는 최종 판단을 하지 않는다.

```text
Intake가 하는 일:
- group_strategy_results.json 존재 확인
- group_strategy_target_reference 로드
- payload를 jb_business_intake_bundle.json에 포함
- upstream_files/checked_paths/output_files에 경로 기록

Agent가 하는 일:
- group_strategy_results payload를 읽음
- JB금융지주 group_strategy_alignment 생성
- source_type=jb_group_public_disclosure source_ref 6건을 precheck에 연결
- metric_snapshots와 key_findings에 반영

Auditor/Chair가 하는 일:
- Specialist summary와 충돌 여부 확인
- 최종 승인/조건부 승인/유보·보완요청/부결 판단
```

---

## 25. 내부통제 / 법령·감독규정·내부통제 기준 정합성 2차 보강

### 25.1 보강 목적

기획안 Step 2의 `내부통제 / 법령·감독규정·내부통제 기준과의 정합성` 항목은 JB Business Intake 2순위 항목이며, 기존에는 다음 4가지 한계가 있었다.

```text
1. 내부통제규정 및 그룹 위험관리 기준 target은 있었지만 manual_reference_only 성격이 강했다.
2. JB금융그룹 지배구조 보고서, ESG 보고서, IR/경영공시는 URL/source_ref 매핑 중심이었다.
3. law_api_results.json은 검색 metadata와 source_ref는 보유했지만, detail_snippets 추출 상태가 분리되어 있지 않았다.
4. Agent packet key_findings에서 법령/API source_ref와 JB금융그룹 공개문서 source_ref가 한 문장에 섞여 count 해석이 애매했다.
```

이번 보강은 위 한계를 각각 분리해서 해결한다. 다만 JB금융그룹의 비공개 내부 사규 원문을 임의로 생성하지 않는다. 공개적으로 확인 가능한 법령/API, 감독규정, 지배구조·사업보고서·ESG·IR 공개문서, 그리고 공개문서 본문 snippet 추출 상태만 기록한다.

### 25.2 수정·추가 파일

```text
src/jb_business_agent/public_disclosure_extractor.py        # 신규: JB금융그룹 공식 공개문서 본문/snippet 추출
src/jb_business_agent/group_strategy_client.py              # 수정: 공개문서 source_ref + 본문 추출 payload 생성
src/jb_business_agent/law_api_client.py                     # 수정: admrul detail lookup / detail_completion_summary 보강
src/data_intake/jb_business_intake/runner.py                # 수정: internal_control_collection_status bundle 포함
src/jb_business_agent/rules.py                              # 수정: manual target 공개문서 source_ref 보강 + key_findings count 분리
src/jb_business_agent/README.md                             # 기존 유지 + 본 섹션 추가
src/data_intake/jb_business_intake/README.md                # 기존 유지 + 본 섹션 추가
README.md                                                   # 기존 유지 + 본 섹션 추가
```

### 25.3 4개 부족 항목별 해결 방식

| 기존 부족 항목 | 해결 방식 | 생성 위치 |
|---|---|---|
| 내부통제규정 및 그룹 위험관리 기준이 manual_reference_only | `rules.py`에서 JB금융지주 manual/public target을 `group_strategy_results.public_disclosure_text_extraction` 및 `jb_group_public_disclosure` source_ref로 보강한다. 비공개 내부규정 원문은 만들지 않고, 공개문서 기반으로 확인 가능한 범위만 source_ref/detail로 연결한다. | `law_policy_alignment.JB금융지주`, `metric_snapshots[name="internal_control_policy_alignment"]` |
| 지배구조 보고서·ESG 보고서·IR/경영공시가 URL 매핑 수준 | `public_disclosure_extractor.py`가 공식 URL을 조회하고 HTML 본문, 문서 후보 링크, PDF/문서 snippet 추출 상태를 기록한다. | `group_strategy_results.public_disclosure_text_extraction`, `group_public_disclosure_text_extraction.md` |
| law_api_results가 검색 metadata 중심 | `law_api_client.py`가 `--fetch-detail` 실행 시 `lawService.do`를 호출하고, `detail_snippets`, `snippet_status`, `source_text_type`, `total_text_chars`, `detail_completion_summary`를 분리 기록한다. 특히 행정규칙(`admrul`)은 detail link 구조에 맞춰 `ID` parameter를 우선 사용한다. | `law_api_results.law_api_results.detail_completion_summary` |
| Key Findings의 source_ref count가 혼합 | `rules.py`에서 `law_api_source_refs`와 `group_strategy_source_refs`를 분리 count한다. | `key_findings`: `법령/API source_ref N건과 JB금융그룹 공개문서 source_ref M건을 분리...` |

### 25.4 생성 packet에서 확인할 위치

```text
jb_business_intake_bundle.json
- internal_control_collection_status
- internal_control_collection_status.law_api_detail_completion_summary
- internal_control_collection_status.group_public_disclosure_text_extraction_status
- internal_control_collection_status.manual_reference_resolution

jb_business_agent_packet.json
- law_policy_alignment.JB금융지주
- metric_snapshots[name="internal_control_policy_alignment"]
- key_findings
- required_followups
- data_gaps

group_strategy_results.json
- group_strategy_results.public_disclosure_text_extraction
- group_strategy_results.public_disclosure_detail_source_refs
- group_strategy_results.strategic_alignment_summary.JB금융지주.public_disclosure_text_extraction_status
```

### 25.5 해석 원칙

```text
검색 성공 != 조문/본문 snippet 추출 성공
source_ref 연결 != 내부 사규 원문 확보
공개문서 snippet 확보 != 최종 승인/부결 판단
```

따라서 Auditor Step 3에서는 다음 순서로 본다.

```text
1. law_api_source_ref_count가 존재하는가?
2. detail_completion_summary.detail_with_snippets_count가 존재하는가?
3. group_public_disclosure_source_ref_count가 존재하는가?
4. group_public_disclosure_snippet_target_count가 존재하는가?
5. manual_reference_resolution이 manual_reference_only로 남아 있는가, 아니면 public_disclosure_text_or_source_ref_backed로 보강됐는가?
6. unresolved_items / required_followups가 남아 있는가?
```

### 25.6 실행 명령어

PowerShell 기준 실행 순서는 다음과 같다.

```powershell
cd C:	eam-a-v2-affiliate-allocation-v1
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH=(Resolve-Path .\src).Path
```

법령/API detail snippet까지 재수집한다.

```powershell
python -m jb_business_agent.law_api_client `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --fetch-detail `
  --max-detail-snippets 8
```

JB금융그룹 공식 공개문서 URL과 본문 snippet을 재수집한다.

```powershell
python -m jb_business_agent.group_strategy_client `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --fetch-documents `
  --max-snippets 8 `
  --max-document-links 30
```

문서/PDF까지 가져오면 시간이 오래 걸리거나 사이트 차단이 생길 수 있다. 먼저 페이지 본문만 확인하려면 아래처럼 실행한다.

```powershell
python -m jb_business_agent.group_strategy_client `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --max-snippets 8
```

Intake bundle과 JB Business Agent packet을 다시 생성한다.

```powershell
python -m data_intake.jb_business_intake.runner `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --json

python -m jb_business_agent.runner `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --json
```

결과 확인 명령어는 다음과 같다.

```powershell
$bundlePath = "data\반도체
epes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText((Resolve-Path $bundlePath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$bundle.internal_control_collection_status.status
$bundle.internal_control_collection_status.law_api_source_ref_count
$bundle.internal_control_collection_status.law_api_detail_completion_summary.completion_status
$bundle.internal_control_collection_status.group_public_disclosure_source_ref_count
$bundle.internal_control_collection_status.group_public_disclosure_snippet_target_count
$bundle.internal_control_collection_status.manual_reference_resolution
$bundle.internal_control_collection_status.unresolved_items

$packetPath = "data\반도체
epes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText((Resolve-Path $packetPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$packet.key_findings
$packet.law_policy_alignment."JB금융지주" | Select-Object alignment_status, has_usable_source_ref, manual_reference_only
$packet.law_policy_alignment."JB금융지주".source_refs | Select-Object source_type, reference_name, official_url, detail_url_public, extraction_level
$packet.metric_snapshots | Where-Object { $_.name -eq "internal_control_policy_alignment" }
```

정상적으로 반영되면 최소한 다음 구조가 확인되어야 한다.

```text
law_api_source_ref_count >= 10
query/search metadata와 detail_completion_summary가 분리 기록됨
group_public_disclosure_source_ref_count >= 6
manual_reference_resolution = public_disclosure_text_or_source_ref_backed
key_findings에서 법령/API source_ref와 JB금융그룹 공개문서 source_ref가 분리 표기됨
metric_snapshots[name="internal_control_policy_alignment"] 존재
```

## 26. 내부통제 / 법령·감독규정·내부통제 기준 정합성 실행 결과 검증 보강

### 26.1 이번 실행 결과 정상 판정

이번 실행 결과 기준으로 `내부통제 / 법령·감독규정·내부통제 기준과의 정합성` 항목은 **기존 1차 source_ref 연결 상태를 넘어, 2차 본문 snippet 수집 단계까지 정상 진입**한 상태로 본다. 다만 이 단계는 여전히 `JB Business Intake`와 `JB Business Agent`의 정책 정합성 사전검토이며, 최종 승인·조건부 승인·유보·보완요청·부결 판단은 `Auditor Step 3~4`와 `Chair`가 수행한다.

| 확인 항목 | 실행 결과 | 해석 |
|---|---:|---|
| Law API 검색 성공 건수 | `success_count = 10` | 법령·감독규정 target 10건이 모두 조회됨 |
| Law API detail 조회 | `detail_lookup_enabled = True` | 검색 metadata만이 아니라 세부 본문 조회까지 실행됨 |
| 조문/본문 snippet 상태 | `detail_snippets_available` | detail snippet 추출이 가능한 상태 |
| detail snippet 보유 target | `detail_with_snippets_count = 10` | 10개 target 모두 snippet 보유 |
| 빈 detail snippet target | `detail_empty_snippet_count = 0` | 기존 미완성 항목이었던 행정규칙 detail 공백 문제가 해소됨 |
| JB금융그룹 공개문서 target | `target_count = 6` | IR, DART 공시, 사업보고서, 지배구조 공시, ESG 보고서, ESG 정책/가이드라인 6개 target 유지 |
| 공개문서 snippet target | `snippet_target_count = 6` | 6개 target 모두 본문 snippet 존재 |
| 문서 링크 수집 방식 | `page_and_document_text_snippets` | 페이지 본문뿐 아니라 문서 후보 링크 기반 snippet까지 시도됨 |
| Intake bundle 상태 | `2차 본문 snippet 수집 완료에 가까움` | 내부통제/법령 정합성 수집 단계가 2차 보강 구조로 반영됨 |
| manual reference 해소 상태 | `public_disclosure_text_or_source_ref_backed` | 기존 `manual_reference_only`가 공개문서 본문 또는 source_ref 기반으로 보강됨 |
| unresolved_items | 공란 | 현재 실행 결과 기준 미해결 항목이 별도로 남지 않음 |

### 26.2 기존 부족 항목별 해결 여부

| 기존 부족 항목 | 이전 상태 | 이번 실행 후 상태 | README/운영 해석 |
|---|---|---|---|
| 내부통제규정 및 그룹 위험관리 기준 | `manual_reference_only` 성격 | `manual_reference_resolution = public_disclosure_text_or_source_ref_backed` | 내부규정 원문 자체가 비공개일 수 있으므로, JB금융그룹 공식 지배구조·ESG·IR·공시 공개자료로 내부통제/위험관리 확인 근거를 보강 |
| 지배구조 보고서·ESG 보고서·IR/경영공시 | URL/source_ref 수준 | 6개 target 모두 `TEXT_SNIPPETS_AVAILABLE`, `page_and_document_text_snippets` | 공식 페이지 본문과 문서 후보 링크의 텍스트 snippet이 수집되어 URL만 있는 상태에서 벗어남 |
| 법령/API 조문 detail | 일부 행정규칙 detail snippet 공백 가능 | `detail_with_snippets_count = 10`, `detail_empty_snippet_count = 0` | 검색 결과와 조문/본문 detail 수집 상태를 구분할 수 있게 되었고, 이번 실행에서는 10건 모두 detail snippet 보유 |
| Key Findings source_ref 표현 | `법령/API source_ref 16건`으로 뭉뚱그림 | `법령/API source_ref 10건 + JB금융그룹 공개문서 source_ref 6건`으로 분리 | Law API 근거와 그룹 공개문서 근거를 분리하여 Auditor가 출처 성격을 다르게 검증 가능 |

### 26.3 현재 구조도

```mermaid
flowchart TB
    A[국가법령정보센터 Law API\n법령·감독규정 10개 target] --> B[law_api_results.json\nsearch metadata + detail snippets]
    B --> C[detail_completion_summary\n10/10 snippets available\n0 empty snippets]

    D[JB금융그룹 공식 공개문서 6개 target\nIR·DART·사업보고서·지배구조·ESG·정책] --> E[group_strategy_results.json]
    E --> F[group_public_disclosure_text_extraction.md\npage + document text snippets]

    C --> G[JB Business Intake Bundle]
    F --> G
    G --> H[internal_control_collection_status\n2차 본문 snippet 수집 완료에 가까움]
    H --> I[JB Business Agent Packet]
    I --> J[metric_snapshots.internal_control_policy_alignment]
    I --> K[Auditor Step 3\nPolicy / Affiliate Fit]
    K --> L[Auditor Step 4\nDMA / Silver Label 기반 최종 판정]
    L --> M[Chair 최종 의견서]
```

### 26.4 수집 레벨 정의

이번 보강 이후에는 단순히 `수집됨/미수집`으로 보지 않고, 다음 레벨로 구분한다.

| 레벨 | 이름 | 의미 | 현재 상태 |
|---:|---|---|---|
| L0 | Target 설계 | 어떤 법령·공개문서를 볼지 정의 | 완료 |
| L1 | Source reference | 공식 URL, Law API 검색 결과, source_ref 확보 | 완료 |
| L2 | Page text snippet | 공식 홈페이지 페이지 본문 일부 추출 | 완료 |
| L3 | Document link / document snippet | 페이지에서 연결되는 문서 후보 링크 및 문서 snippet 추출 | 완료에 가까움 |
| L4 | Law detail snippet | 법령·감독규정의 세부 조문/본문 snippet 추출 | 완료 |
| L5 | Final policy judgment | 정책 정합성 최종 승인/조건부/유보/부결 판단 | Auditor/Chair 단계에서 수행 |

현재 실행 결과는 `Law API = L4`, `JB금융그룹 공개문서 = L3`, `Intake/Agent 연결 = L4 결과를 packet에 반영` 상태다. 따라서 기획안의 `진행중(수집 어려움)` 항목은 현재 기준으로 **1차 수집 완료 / 2차 본문 snippet 수집 완료에 가까움 / 최종 판단은 Auditor 검증 대기**로 표현하는 것이 가장 정확하다.

### 26.5 6개 JB금융그룹 공개문서 target별 결과

| 공개문서 target | 실행 결과 | 문서 링크 수 | 활용 위치 |
|---|---:|---:|---|
| JB금융그룹 Investor Relations / 계열사 사업 방향 | `page_and_document_text_snippets` | 15 | 계열사 사업방향, 기업금융·투자사업 연결성 |
| JB금융그룹 공시자료 / DART 연계 공시 | `page_and_document_text_snippets` | 14 | 사업보고서·수시공시·경영공시 연결 |
| JB금융그룹 사업보고서 / 영업보고서 | `page_and_document_text_snippets` | 17 | 경영실적, 리스크관리, 지배구조 확인 보조 |
| JB금융그룹 지배구조 공시 | `page_and_document_text_snippets` | 22 | 내부통제, 이사회, 위원회, 지배구조 확인 |
| JB금융그룹 ESG 보고서 | `page_and_document_text_snippets` | 14 | ESG, 책임금융, 환경·사회 리스크 확인 |
| JB금융그룹 ESG 정책 및 가이드라인 | `page_and_document_text_snippets` | 30 | 환경사회 리스크 관리, ESG 정책 정합성 확인 |

### 26.6 정상 결과와 실패 결과를 구분하는 기준

정상 결과는 다음 조건을 만족해야 한다.

```text
law_api_results.success_count >= 10
law_api_results.detail_lookup_enabled = true
law_api_results.detail_completion_summary.completion_status = detail_snippets_available
law_api_results.detail_completion_summary.detail_with_snippets_count = 10
law_api_results.detail_completion_summary.detail_empty_snippet_count = 0

group_strategy_results.public_disclosure_text_extraction.status = TEXT_SNIPPETS_AVAILABLE
group_strategy_results.public_disclosure_text_extraction.target_count = 6
group_strategy_results.public_disclosure_text_extraction.snippet_target_count = 6
group_strategy_results.public_disclosure_detail_source_refs.Count = 6

jb_business_intake_bundle.internal_control_collection_status.status = 2차 본문 snippet 수집 완료에 가까움
jb_business_intake_bundle.internal_control_collection_status.manual_reference_resolution = public_disclosure_text_or_source_ref_backed
```

주의할 점은 `credit_collateral`, `facility_leasing`, `customer_contract`, `liquidity`, `risk` 등 일부 Specialist Agent summary가 아직 `missing`으로 나오는 것은 내부통제 수집 실패가 아니라는 점이다. 이 값은 내부통제/법령 수집 결과가 아니라 후속 도메인 Agent coverage 상태다. 내부통제 수집 정상 여부는 위의 `law_api_results`, `group_strategy_results`, `internal_control_collection_status`를 기준으로 본다.

### 26.7 Auditor / Chair 전달 방식

```mermaid
flowchart LR
    A[Law API detail snippets\n법령·감독규정 조문 근거] --> C[JB Business Agent\npolicy precheck]
    B[JB public disclosure snippets\n지배구조·ESG·IR·공시 근거] --> C
    C --> D[Key Findings\nLaw API 10건 + 공개문서 6건 분리 표기]
    C --> E[metric_snapshots\ninternal_control_policy_alignment]
    D --> F[Auditor Step 3\n정책·계열사 적합성 검증]
    E --> F
    F --> G[Auditor Step 4\n최종 라벨 산출]
    G --> H[Chair\n심사자용 최종 의견서]
```

Auditor는 이 결과를 `승인` 근거로 바로 쓰는 것이 아니라, 다음 질문을 검증하는 데 사용한다.

| Auditor 질문 | 확인 데이터 |
|---|---|
| 해당 계열사가 이 딜을 검토할 수 있는 정책·업권 근거가 있는가? | Law API source_ref 10건 |
| 내부통제·위험관리·지배구조상 그룹 관제가 필요한가? | 지배구조 공시, 사업보고서, ESG 정책 snippet |
| 계열사 배분과 그룹 전략성이 공식 공개문서와 충돌하지 않는가? | IR, DART 공시, 사업보고서, 계열사 사업방향 snippet |
| 내부통제규정 원문이 비공개이거나 직접 수집되지 않은 경우 어떻게 처리했는가? | `manual_reference_resolution = public_disclosure_text_or_source_ref_backed` |

### 26.8 재현 명령어

```powershell
cd C:\Agent_6.9
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH=(Resolve-Path .\src).Path
```

Law API detail snippet 재수집:

```powershell
python -m jb_business_agent.law_api_client `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --fetch-detail `
  --max-detail-snippets 8
```

JB금융그룹 공개문서 page + document snippet 재수집:

```powershell
python -m jb_business_agent.group_strategy_client `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --fetch-documents `
  --max-snippets 8 `
  --max-document-links 30
```

Intake bundle 재생성:

```powershell
python -m data_intake.jb_business_intake.runner `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --json
```

JB Business Agent packet 재생성:

```powershell
python -m jb_business_agent.runner `
  --company-dir nepes `
  --company "네패스" `
  --field "반도체" `
  --json
```

### 26.9 확인 명령어

```powershell
$lawPath = "data\반도체\nepes\jb_business\law_api_results.json"
$law = [System.IO.File]::ReadAllText((Resolve-Path $lawPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$law.law_api_results.success_count
$law.law_api_results.detail_lookup_enabled
$law.law_api_results.detail_completion_summary.completion_status
$law.law_api_results.detail_completion_summary.detail_with_snippets_count
$law.law_api_results.detail_completion_summary.detail_empty_snippet_count
```

```powershell
$groupPath = "data\반도체\nepes\jb_business\group_strategy_results.json"
$group = [System.IO.File]::ReadAllText((Resolve-Path $groupPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$group.group_strategy_results.public_disclosure_text_extraction.status
$group.group_strategy_results.public_disclosure_text_extraction.target_count
$group.group_strategy_results.public_disclosure_text_extraction.snippet_target_count
$group.group_strategy_results.public_disclosure_detail_source_refs.Count
```

```powershell
$bundlePath = "data\반도체\nepes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText((Resolve-Path $bundlePath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$bundle.internal_control_collection_status.status
$bundle.internal_control_collection_status.law_api_source_ref_count
$bundle.internal_control_collection_status.law_api_detail_completion_summary.completion_status
$bundle.internal_control_collection_status.group_public_disclosure_source_ref_count
$bundle.internal_control_collection_status.group_public_disclosure_snippet_target_count
$bundle.internal_control_collection_status.manual_reference_resolution
$bundle.internal_control_collection_status.unresolved_items
```

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText((Resolve-Path $packetPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$packet.key_findings
$packet.metric_snapshots | Where-Object { $_.name -eq "internal_control_policy_alignment" }
```



---

## 9. Risk Agent 기반 그룹 리스크 hint

JB금융지주 영역의 `그룹 리스크` 중 평판 리스크와 규제 리스크는 Risk Agent 완료 후 JB Business Agent에서 1차 연결한다. 이 Intake는 Risk Agent 결과를 직접 재해석하지 않고, `agent_summary_file_hints.risk.path`와 compact summary를 bundle에 포함한다.

패키지 zip에는 한글 경로가 `#Ubc18#Ub3c4#Uccb4`처럼 escaped folder로 들어오는 경우가 있어, Intake는 다음 경로를 모두 read-only fallback으로 확인한다.

```text
data/반도체/<company_dir>/risk/risk_agent_packet.json
data/반도체/<company_name>/risk/risk_agent_packet.json
data/#Ubc18#Ub3c4#Uccb4/<company_dir>/risk/risk_agent_packet.json
data/#Ubc18#Ub3c4#Uccb4/<escaped_company_name>/risk/risk_agent_packet.json
```

JB Business Agent는 이 hint를 바탕으로 다음 metric을 생성한다.

```text
group_reputation_risk
group_regulatory_risk
group_financial_risk_deferred
```

재무 리스크는 이번 단계에서 보류이므로, Intake와 Agent 모두 Finance + Risk 결합 점수를 임의로 만들지 않는다.

<!-- JB_TAB_OPERATION_UPDATE -->
---

# 보강 운영 기준: 공식 universe 30개와 Specialist Agent summary hint

JB Business Intake는 단순히 `jb_business` 자체 원천만 묶는 것이 아니라, 0단계 Deal Role, 1단계 Affiliate Router, 법령/API, FISIS, 그룹 전략 자료, Specialist Agent summary hint를 Agent가 읽기 쉬운 bundle로 정리한다. 최근 운영 기준에서는 공식 universe 30개를 우선 대상으로 하며, 폴더 스캔으로 universe 밖 기업이 섞이지 않도록 한다.

## 공식 실행 대상

```text
data/반도체/_sector_common/universe/universe_30_semiconductor_20260514.csv
```

이 CSV의 `company_name`, `company_dir`, `stock_code`, `market`, `peer_group`, `include_in_evaluation`을 실행 기준으로 사용한다. `data/반도체` 아래에 추가 폴더가 있더라도 공식 universe에 없으면 JB Business Intake 전체 실행 대상에서 제외한다.

## bundle에 포함되어야 하는 핵심 입력

| 입력 | 대표 경로 | 사용 목적 |
|---|---|---|
| Deal Role | `deal_role/deal_role_policy_context.json` | 기업여신·설비금융·포트폴리오·전략투자·고객계약·그룹배분 역할 구분 |
| Affiliate Router | `jb_affiliate_router/jb_affiliate_routing_context.json` | 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 후보 라우팅 |
| 법령/API | `jb_business/law_api_results.json` | 금융지주회사법, 은행업감독업무시행세칙, 여신전문금융업감독규정 등 정책 근거 |
| FISIS | `jb_business/financial_statistics_results.json` | 은행·여전·자산운용·금융지주 업권 여력과 건전성 |
| 그룹 전략 | `jb_business/group_strategy_results.json` | JB금융지주 공개자료와 그룹 전략성 연결 |
| Liquidity summary | `liquidity/liquidity_agent_summary.json` | JB자산운용 편입한도·유동성 소화가능성 |
| Risk summary | `risk/risk_agent_summary.json` | 관리종목·거래정지·공시·감사의견·소송·제재 hard/elevated risk |
| Valuation summary | `valuation/...` | PER/PBR/EV/EBITDA, 희석, 적정가 범위 등 후속 연결 대상 |

## 일괄 실행

```powershell
$field = ([char]0xBC18).ToString() + ([char]0xB3C4).ToString() + ([char]0xCCB4).ToString()
python main.py jb-business-intake --company-dir nepes --company "네패스" --field $field
python main.py jb-business-intake-all --field $field --allow-failures
```

정상적으로 생성되는 파일은 다음과 같다.

```text
data/반도체/<기업명>/jb_business/intake/jb_business_intake_bundle.json
data/반도체/<기업명>/jb_business/intake/jb_business_intake_bundle.md
data/반도체/<기업명>/jb_business/intake/jb_business_intake_manifest.json
data/반도체/<기업명>/jb_business/intake/jb_business_policy_reference.md
data/반도체/<기업명>/jb_business/intake/jb_business_financial_statistics_reference.md
```

`status=PARTIAL_BUNDLE`은 반드시 실패가 아니다. 일부 법령/FISIS/전문 Agent summary가 아직 없더라도 bundle 구조가 생성되었고, JB Business Agent가 data gap과 follow-up을 명시할 수 있으면 다음 단계로 넘길 수 있다.
