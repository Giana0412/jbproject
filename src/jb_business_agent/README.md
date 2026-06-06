# JB Business Agent

`jb_business_agent`는 JB금융그룹 공모전 프로젝트에서 딥테크 기업 후보를 JB금융그룹 계열사 관점으로 해석하는 모듈이다. 이 Agent는 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주가 각각 어떤 관점으로 후보 기업을 검토할 수 있는지 정리하고, 법령·감독규정, 금융통계, 그룹 공개자료, 라우팅 결과, 기존 Specialist Agent 요약을 결합해 Auditor에게 넘길 preliminary candidate opinion을 만든다.

중요한 경계는 명확하다. JB Business Agent는 최종 승인, 조건부 승인, 유보·보완요청, 부결을 확정하지 않는다. 최종 판단은 Auditor와 Chair가 담당한다. 이 모듈은 계열사별 후보 의견, 근거 source_ref, data gap, follow-up, DMA 입력값을 만드는 역할만 수행한다.

---

## 1. 파이프라인 내 위치

전체 흐름에서 JB Business Agent는 0단계 `deal_role`, 1단계 `jb_affiliate_router`, 법령/API, FISIS, 그룹 전략성 공개자료 매핑을 받은 뒤 계열사별 정책·업권·전략 정합성을 정리한다.

```mermaid
flowchart TD
    A[0. deal_role<br/>업무 역할 분류] --> B[1. jb_affiliate_router<br/>계열사 후보 라우팅]
    B --> C[Law API Client<br/>법령·감독규정·내부통제 기준]
    B --> D[FISIS Client<br/>은행권·여전업권·자산운용업권·금융지주 통계]
    B --> E[Group Strategy Client<br/>JB금융지주 공식 공개자료 기반 그룹 전략성 매핑]

    C --> F[JB Business Intake Bundle]
    D --> F
    E --> F
    A --> F
    B --> F
    G[Specialist Agent Summary Hints<br/>Finance, Macro, Tech, Valuation, Market 등] --> F

    F --> H[JB Business Agent]
    H --> I[계열사별 preliminary candidate opinion]
    H --> J[law_policy_alignment]
    H --> K[financial_statistics_alignment]
    H --> L[group_strategy_alignment]
    H --> M[affiliate_category_fit]
    H --> N[metric_snapshots]
    H --> O[Auditor Step 3<br/>Policy/Affiliate Fit]
    O --> P[DMA Reconciliation]
    P --> Q[Chair Report]
```

위 구조에서 JB Business Agent가 직접 보는 핵심 질문은 다음과 같다.

| 질문 | 담당 산출물 |
|---|---|
| 이 딜은 어떤 계열사가 1차로 보기 좋은가? | `routing_alignment`, `affiliate_category_fit` |
| 은행·캐피탈·자산운용·인베스트먼트 중 어떤 사업 축이 맞는가? | `affiliate_category_fit` |
| 각 계열사가 검토할 때 필요한 법령·감독규정 근거가 있는가? | `law_policy_alignment`, `source_refs` |
| 현재 업권 여력과 금융환경을 공식 통계로 볼 수 있는가? | `financial_statistics_alignment`, `metric_snapshots` |
| JB금융지주는 그룹 관제·계열사 배분 근거를 갖고 있는가? | `group_strategy_alignment` |
| 아직 어떤 Specialist Agent summary가 빠져 있는가? | `data_gaps`, `required_followups`, `recollection_plan` |

---

## 2. 모듈 구성

```text
src/jb_business_agent/
  __init__.py
  affiliate_policy.py
  law_targets.py
  law_api_client.py
  financial_statistics_targets.py
  financial_statistics_api_client.py
  financial_statistics_flow.py
  group_strategy_targets.py
  group_strategy_client.py
  schemas.py
  rules.py
  runner.py
  prompts.py
  recollection_audit.py
  README.md
```

| 파일 | 역할 |
|---|---|
| `affiliate_policy.py` | 계열사별 후보 판단 기준을 정의한다. 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 기준을 포함한다. |
| `law_targets.py` | 국가법령정보 API로 조회할 법령·감독규정 target과 manual/public disclosure target을 정의한다. |
| `law_api_client.py` | 법령·감독규정 target을 조회해 `law_api_results.json`을 생성한다. |
| `financial_statistics_targets.py` | FISIS에서 수집할 은행권·여전업권·자산운용업권·금융지주 통계 target을 정의한다. |
| `financial_statistics_api_client.py` | FISIS Open API를 호출하고 `financial_statistics_results.json`을 생성한다. |
| `financial_statistics_flow.py` | FISIS, group strategy, intake, agent를 순차 실행하는 운영 진입점이다. |
| `group_strategy_targets.py` | JB금융지주 그룹 전략성, 기업금융 연결성, 투자사업 연결성에 필요한 공식 공개자료 target을 정의한다. |
| `group_strategy_client.py` | JB금융그룹 IR, 공시, 사업보고서, 지배구조, ESG 공개자료를 source_ref로 매핑해 `group_strategy_results.json`을 생성한다. |
| `schemas.py` | packet schema와 decision boundary를 정의한다. |
| `rules.py` | Intake bundle을 해석해 계열사별 후보 의견, 정책 정합성, FISIS alignment, 그룹전략 alignment, category fit을 생성한다. |
| `runner.py` | JB Business Agent 단독 실행 진입점이다. |
| `prompts.py` | Agent 설명과 Auditor handoff 문구를 관리한다. |
| `recollection_audit.py` | 수집 완료·미완료 항목을 재수집 계획으로 정리한다. |

---

## 3. 환경변수

외부 공식 API를 호출하려면 환경변수를 설정한다.

```powershell
$env:PYTHONPATH = "C:\Agent_6.9\src"
$env:LAW_OPEN_API_OC = "국가법령정보센터_OC"
$env:FISIS_API_KEY = "금융통계정보시스템_API_KEY"
```

주의사항은 다음과 같다.

| 환경변수 | 용도 | 비고 |
|---|---|---|
| `LAW_OPEN_API_OC` | 국가법령정보센터 법령·감독규정 조회 | 로그 공유 시 반드시 마스킹한다. |
| `FISIS_API_KEY` | 금융통계정보시스템 Open API 조회 | 로그 공유 시 반드시 마스킹한다. |
| `PYTHONPATH` | `src` 모듈 import 경로 | Windows PowerShell 실행 전 설정한다. |

---

## 4. 실행 명령어

### 4.1 법령/API 수집

전체 계열사 법령/API target을 다시 수집할 때 사용한다.

```powershell
python -m jb_business_agent.law_api_client `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --affiliates 전북은행,광주은행,JB우리캐피탈,JB금융지주 `
  --fetch-detail `
  --max-items 10
```

이 명령은 다음 target을 수집한다.

| 계열사 | target |
|---|---|
| 전북은행 | 은행업감독업무시행세칙 제48조 |
| 광주은행 | 은행업감독업무시행세칙 제48조 |
| JB우리캐피탈 | 여신전문금융업감독규정 |
| JB금융지주 | 금융지주회사법 시행령 제11조, 금융지주회사감독규정, 금융회사의 지배구조에 관한 법률, 금융회사의 지배구조에 관한 법률 시행령, 금융회사 지배구조 감독규정, 금융소비자 보호에 관한 법률, 금융소비자 보호에 관한 감독규정 |

JB자산운용과 JB인베스트먼트는 법령 API 직접 target보다 manual/reference 및 Specialist Agent output linkage가 중심이다.

### 4.2 FISIS 수집

전체 계열사 금융통계를 다시 수집할 때 사용한다.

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

이미 수집된 `financial_statistics_results.json`을 재사용하고 Intake와 Agent만 다시 만들 때는 다음처럼 실행한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --skip-network `
  --json
```

### 4.3 그룹 전략성 단독 생성

JB금융지주 그룹 전략성·기업금융 연결성·투자사업 연결성 결과만 다시 만들 때 사용한다.

```powershell
python -m jb_business_agent.group_strategy_client `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

### 4.4 JB Business Agent 단독 실행

Intake bundle이 이미 준비되어 있을 때 Agent packet만 다시 만들려면 다음 명령을 사용한다.

```powershell
python -m jb_business_agent.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

---

## 5. 데이터 기간과 재조회 정책

FISIS는 분기 단위 통계를 사용한다. 기본 운영은 과거 기간부터 확정 분기까지의 누적 데이터를 조회하되, 필요 시 시작·종료 base month를 수동으로 지정할 수 있다.

```powershell
python -m jb_business_agent.financial_statistics_api_client `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --start-base-mm START_BASE_MM `
  --end-base-mm END_BASE_MM `
  --json
```

truncation 가능성이 있는 표는 다음 중 하나로 보강한다.

| 방법 | 목적 |
|---|---|
| `--max-rows` 상향 | 전체 기간 row를 더 많이 확보한다. |
| 최근 기간만 별도 조회 | 확정 분기 row가 잘렸는지 확인한다. |
| listNo별 기간 분할 재조회 | row 수가 큰 표를 안전하게 수집한다. |

현재 핵심 FISIS compact sample은 수집 완료 상태이며, 이전 truncation 우려 표도 `sample_truncated=False` 상태로 정리되어 있다.

---

## 6. 법령/API 수집 정책

법령/API 수집은 공식 법령·감독규정 원문을 source_ref로 연결하는 작업이다. JB Business Agent는 법령 전문을 판단하지 않고, Auditor Step 3에서 검증할 수 있는 공식 근거 링크와 target metadata를 넘긴다.

```mermaid
flowchart LR
    A[law_targets.py<br/>target 정의] --> B[law_api_client.py<br/>국가법령정보 API 호출]
    B --> C[law_api_results.json]
    C --> D[JB Business Intake]
    D --> E[JB Business Agent]
    E --> F[law_policy_alignment]
    E --> G[affiliate_policy_precheck.source_refs]
```

수집된 법령/API target은 다음과 같이 쓰인다.

| 영역 | 적용 계열사 | 쓰임 |
|---|---|---|
| 은행업감독업무시행세칙 | 전북은행, 광주은행 | 기업여신·여신심사·사후관리 기준 확인 |
| 여신전문금융업감독규정 | JB우리캐피탈 | 설비금융·리스·자산건전성 기준 확인 |
| 금융지주회사법 시행령·감독규정 | JB금융지주 | 그룹 관제, 자회사 관리, 계열사 배분 근거 확인 |
| 금융회사 지배구조 법령·감독규정 | JB금융지주 | 내부통제, 위험관리, 이사회, 책무구조 근거 확인 |
| 금융소비자보호 법령·감독규정 | JB금융지주 | 금융상품 영업행위, 소비자보호 내부통제 기준 확인 |

manual/public disclosure target은 법령 API 직접 조회 대상이 아니라 reference target으로 관리한다.

| target | 구분 | 쓰임 |
|---|---|---|
| 내부통제규정 및 그룹 위험관리 기준 | internal/manual reference | 그룹 내부통제·위험관리 관점 보강 |
| JB금융그룹 지배구조 보고서 | public disclosure reference | 이사회·위원회·책무구조·내부통제 공개자료 확인 |
| JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준 | public disclosure reference | 책임금융·환경사회 리스크·지속가능경영 관점 보강 |
| JB금융그룹 IR/경영공시 | public disclosure reference | 그룹 전략성, 계열사 사업방향, 공시 원천 추적 |
| 금융투자회사 컴플라이언스 매뉴얼 | manual/reference | JB자산운용 내부통제·포트폴리오 편입 기준 보조 |
| 기술/IP·시장성·사업화·회수 가능성 기반 전략투자 검토 기준 | manual/reference | JB인베스트먼트 전략투자 판단 보조 |

---

## 7. FISIS 수집 정책

FISIS는 JB 계열사가 딥테크 기업을 검토할 때 참고할 업권 여력과 금융환경 데이터를 제공한다.

```mermaid
flowchart TD
    A[financial_statistics_targets.py<br/>계열사별 통계 target] --> B[financial_statistics_api_client.py<br/>FISIS 조회]
    B --> C[companySearch<br/>financeCd 선택]
    B --> D[statisticsListSearch<br/>사용 가능한 listNo 탐색]
    B --> E[statisticsInfoSearch<br/>direct sample row 수집]
    C --> F[financial_statistics_results.json]
    D --> F
    E --> F
    F --> G[JB Business Intake]
    G --> H[JB Business Agent]
    H --> I[financial_statistics_alignment]
    H --> J[financial_statistics_compact_samples]
```

계열사별 수집 목적은 다음과 같다.

| 계열사 | FISIS 역할 | 핵심 수집 항목 |
|---|---|---|
| 전북은행 | 은행 기업여신 환경 | 재무상태표, 손익계산서, 부문별 손익, 자본적정성, 유동성, 연체율, 고정이하여신, 유형별 대출채권 |
| 광주은행 | 은행 기업여신·지역/중소기업 금융지원 환경 | 전북은행과 동일한 은행권 통계 축 |
| JB우리캐피탈 | 설비금융·리스·여전업 환경 | 비카드여전사 재무상태표, 여전업 자산건전성, 대출채권 운용, 리스자산 운용, 리스부문 손익 |
| JB자산운용 | 자산운용 포트폴리오 편입 환경 | 자산운용사 재무상태, 업권 안정성, 운용사 단위 재무 sample |
| JB금융지주 | 그룹 여력·계열사 배분 환경 | 금융지주 자산 규모, 자본 구조, 연결 안정성, 계열사별 업권 취급 여력 map |
| JB인베스트먼트 | FISIS 직접 target 아님 | Tech, Customer Contract, Valuation, Liquidity, Risk, Market, Macro Agent 결과와 KIPRIS/DART/KRX 공식 출처 연계 |

현재 JB우리캐피탈은 다음 direct sample이 확보되는 구조다.

| listNo | 쓰임 |
|---|---|
| ST103 | 비카드여전사 재무상태표 자산 |
| ST104 | 비카드여전사 재무상태표 부채·자본 |
| ST117 | 여전업 자산건전성 |
| ST021 | 대출채권 운용 |
| ST109 | 리스자산 운용 |
| ST114 | 리스부문 손익 |

---

## 8. JB금융지주 그룹 전략성 수집 정책

`group_strategy_client`는 JB금융지주가 딥테크·반도체 딜을 그룹 차원에서 어떻게 관제할 수 있는지 공식 공개자료 source_ref로 매핑한다. 이 단계는 외부 수치를 새로 계산하는 것이 아니라, JB금융그룹 공식 공개자료의 위치와 활용 목적을 source_ref로 고정해 Auditor가 역추적할 수 있게 한다.

```mermaid
flowchart TD
    A[JB금융지주 그룹 전략성 요구사항] --> B[group_strategy_targets.py]
    B --> C[group_strategy_client.py]
    D[deal_role<br/>R2 설비금융·리스 중심] --> C
    E[jb_affiliate_router<br/>계열사 배분] --> C
    F[law_api_results<br/>법령·지배구조·소비자보호] --> C
    G[financial_statistics_results<br/>FISIS 그룹 여력] --> C
    C --> H[group_strategy_results.json]
    H --> I[JB Business Intake Bundle]
    I --> J[JB Business Agent Packet]
    J --> K[group_strategy_alignment]
    J --> L[JB금융지주 source_refs]
    J --> M[affiliate_category_fit]
```

공식 공개자료 source_ref는 다음 6개 축이다.

| 공개자료 | 수집 목적 |
|---|---|
| JB금융그룹 Investor Relations / 계열사 사업 방향 | 계열사별 사업 렌즈와 공모전 정의를 1:1로 매핑 |
| JB금융그룹 공시자료 / DART 연계 공시 | 사업보고서, 분기보고서, IR 안내공시 원천 추적 |
| JB금융그룹 사업보고서 / 영업보고서 | 사업 내용, 영업 현황, 계열사 현황, 내부통제 근거 확인 |
| JB금융그룹 지배구조 공시 | 이사회, 위원회, 책무구조, 지배구조 내부규범 확인 |
| JB금융그룹 ESG 보고서 | 책임금융, 환경·사회 리스크, 지속가능경영 관점 보강 |
| JB금융그룹 ESG 정책 및 가이드라인 | 기업금융·투자사업·자산운용 후보에 ESG/환경사회 리스크 조건 연결 |

현재 packet 기준으로 `group_strategy_alignment`는 `source_ref_available`, `has_usable_source_ref=True` 상태가 기대값이다.

---

## 9. 계열사 배분 Category Fit

계열사 배분 Category Fit은 기존 `jb_affiliate_router.routing_score/route_type`, `group_strategy_alignment`, 법령/FISIS source_ref, Specialist summary coverage를 조합해 은행·캐피탈·자산운용·인베스트먼트 적합도를 보고서용으로 정규화한 결과다.

```mermaid
flowchart TD
    A[jb_affiliate_router<br/>계열사별 route_type/routing_score] --> E[affiliate_category_fit]
    B[group_strategy_alignment<br/>기업금융·투자사업 연결성] --> E
    C[law_policy_alignment<br/>법령/API source_ref] --> E
    D[financial_statistics_alignment<br/>FISIS source_ref/compact sample] --> E
    F[agent_summary_file_hints<br/>Specialist coverage] --> E

    E --> G[bank_fit<br/>전북은행·광주은행]
    E --> H[capital_fit<br/>JB우리캐피탈]
    E --> I[asset_management_fit<br/>JB자산운용]
    E --> J[investment_fit<br/>JB인베스트먼트]
    E --> K[optimal_allocation<br/>최적 담당 계열사 후보]
```

현재 네패스 기준 정규화 결과는 다음과 같다.

| 적합도 축 | 대상 계열사 | status | score | 의미 |
|---|---|---|---:|---|
| 은행 적합도 | 전북은행, 광주은행 | `secondary_fit` | 43 | 은행 기업여신·시설자금 공동검토 가능성이 있으나 1차 담당은 아님 |
| 캐피탈 적합도 | JB우리캐피탈 | `primary_best_fit` | 100 | 설비금융·리스·장비금융 중심 딜에서 1차 담당 후보 |
| 자산운용 적합도 | JB자산운용 | `deferred_reference_fit_specialist_pending` | 0 | 투자사업 축 reference는 있으나 Liquidity/Risk summary 확인 전까지 deferred |
| 인베스트먼트 적합도 | JB인베스트먼트 | `deferred_reference_fit_specialist_pending` | 0 | 전략투자 축 reference는 있으나 Tech/Customer Contract/Risk 등 확인 전까지 deferred |
| 최적 담당 계열사 | JB우리캐피탈 | `primary` | 100 | 현재 딜 기준 최우선 담당 후보 |

이 필드는 다음 위치에 들어간다.

```text
jb_business_agent_packet.json
  affiliate_category_fit
    bank_fit
    capital_fit
    asset_management_fit
    investment_fit
    optimal_allocation

metric_snapshots
  name = affiliate_category_fit
  unit = affiliate_category_fit_map
```

### 9.1 은행 적합도

은행 적합도는 전북은행과 광주은행을 묶어 평가한다. 이 딜의 primary_role이 설비금융·리스에 가까우므로 은행은 1차 후보가 아니라 secondary 후보로 정규화된다.

| 계열사 | route_type | score | 해석 |
|---|---|---:|---|
| 전북은행 | secondary | 43 | 기업여신, 시설자금, 운전자금, 거래관계 기반 금융지원 후보 |
| 광주은행 | secondary | 43 | 지역·중소기업 금융지원과 공동여신 후보 |

필요한 후속 summary는 Credit & Collateral, Customer Contract, Risk다.

### 9.2 캐피탈 적합도

캐피탈 적합도는 JB우리캐피탈을 중심으로 본다. CAPEX, 장비, 설비, 리스, 잔존가치, 회수 가능성이 강한 딜이므로 가장 높은 적합도로 정규화된다.

| 계열사 | route_type | score | 해석 |
|---|---|---:|---|
| JB우리캐피탈 | primary | 100 | 설비금융·리스·장비금융·캐피탈성 기업금융 1차 후보 |

필요한 후속 summary는 Facility & Leasing, Credit & Collateral, Risk이며, Customer Contract는 supporting으로 남는다.

### 9.3 자산운용 적합도

자산운용 적합도는 JB자산운용을 중심으로 본다. 그룹 전략상 투자사업 축에는 매핑되어 있으나, 현재 딜에서는 active route가 아니므로 deferred로 둔다.

| 계열사 | route_type | score | 해석 |
|---|---|---:|---|
| JB자산운용 | deferred | 0 | 포트폴리오 편입 기준은 보존하되 Liquidity/Risk summary 확인 전까지 보류 |

필요한 후속 summary는 Liquidity와 Risk다.

### 9.4 인베스트먼트 적합도

인베스트먼트 적합도는 JB인베스트먼트를 중심으로 본다. 전략투자 축에는 매핑되어 있으나, 현재 딜에서는 active route가 아니므로 deferred로 둔다.

| 계열사 | route_type | score | 해석 |
|---|---|---:|---|
| JB인베스트먼트 | deferred | 0 | 전략투자 후보성은 보존하되 Customer Contract/Risk/Liquidity 등 확인 전까지 보류 |

필요한 후속 summary는 Customer Contract, Risk이며 Liquidity는 supporting이다.

---

## 10. 출력 packet 구조

JB Business Agent packet의 주요 필드는 다음과 같다.

```text
jb_business_agent_packet.json
  agent
  agent_display_name
  status
  company_dir
  company
  field
  routing_alignment
  affiliate_policy_precheck
  law_policy_alignment
  financial_statistics_alignment
  group_strategy_alignment
  affiliate_category_fit
  metric_snapshots
  key_findings
  required_followups
  data_gaps
  dma_inputs
  auditor_handoff
  decision_boundary
```

### 10.1 `affiliate_policy_precheck`

계열사별 후보 의견이다.

| 계열사 | 현재 route_type | candidate_label | 해석 |
|---|---|---|---|
| 전북은행 | secondary | supplement_request_candidate | 은행 기업여신 공동검토 후보이나 신용·담보·계약·리스크 summary 필요 |
| 광주은행 | secondary | supplement_request_candidate | 지역/중소기업 금융지원 관점의 공동검토 후보 |
| JB우리캐피탈 | primary | supplement_request_candidate | 설비금융·리스 1차 후보이나 CAPEX·장비·담보·상환재원 자료 필요 |
| JB자산운용 | deferred | supplement_request_candidate | 포트폴리오 편입 후보성은 보존하되 Liquidity/Risk 확인 필요 |
| JB인베스트먼트 | deferred | supplement_request_candidate | 전략투자 후보성은 보존하되 Customer Contract/Risk 등 확인 필요 |
| JB금융지주 | group_coordinator | conditional_candidate | 그룹 관제·계열사 배분·공동검토 조건 설정 필요 |

### 10.2 `metric_snapshots`

Auditor와 Chair가 바로 읽을 수 있는 compact metric이다.

| metric name | 의미 |
|---|---|
| `financial_statistics_compact_samples` | FISIS statisticsInfoSearch row를 계열사별 compact sample로 정규화 |
| `group_strategy_alignment` | JB금융지주 그룹 전략성 source_ref와 기업금융·투자사업 연결성 매핑 |
| `affiliate_category_fit` | 은행·캐피탈·자산운용·인베스트먼트 적합도와 최적 담당 계열사 후보 정규화 |

---

## 11. 후보 라벨 체계

JB Business Agent는 다음 candidate label만 사용한다.

| label | 한국어 의미 | 사용 조건 |
|---|---|---|
| `approve_candidate` | 승인 후보 | 근거가 충분하고 큰 data gap이 없는 경우의 후보 의견 |
| `conditional_candidate` | 조건부 승인 후보 | 전략성은 있으나 조건·한도·추가 실사가 필요한 경우 |
| `supplement_request_candidate` | 유보·보완요청 후보 | 핵심 자료나 Specialist summary가 부족한 경우 |
| `reject_candidate` | 부결 후보 | 계열사 기준 또는 정책 기준에 중대한 부정합이 있는 경우 |

금지 표현은 다음과 같다.

```text
대출 승인 확정
여신 승인 확정
투자 확정
편입 확정
리스 승인 확정
최종 승인
최종 부결
```

---

## 12. data gap 해석 기준

data gap은 크게 네 종류로 나눈다.

| gap 유형 | 의미 | 처리 |
|---|---|---|
| `missing_specialist_summary` | 특정 Specialist Agent summary가 없다. | 해당 Agent 공식 출처로 재수집한다. |
| `sample_empty` | 공식 API 표 조합은 있으나 row가 없다. | 임의 보간하지 않고 관련 표 또는 fallback으로 연결한다. |
| `unsupported_category` | 공식 API가 지원하지 않는 분류 조합이다. | 반복 호출하지 않고 notes/fallback으로 보존한다. |
| `manual_agent_output_linkage` | 직접 API target이 아니라 다른 Agent output이 중심이다. | Tech, Risk, Liquidity 등 output과 연결한다. |

현재 JB Business 범위에서는 FISIS·법령·그룹 전략성·계열사 배분 category fit은 수집/정규화되어 있다. 남은 핵심 gap은 Specialist summary다.

---

## 13. 남은 Specialist summary

현재 남은 항목은 JB Business 자체 수집 실패가 아니라 다른 Specialist Agent summary가 아직 부족한 것이다.

| 우선순위 | 담당 Agent | 필요 계열사/축 | 수집 목적 |
|---|---|---|---|
| P1 | Risk | 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 | 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시 |
| P1 | Credit & Collateral | 전북은행, 광주은행, JB우리캐피탈 | 담보제공자산, 지급보증, 우발부채, 차입약정, 담보권 설정 가능성 |
| P1 | Customer Contract | 전북은행, 광주은행, JB인베스트먼트 | 주요 고객, 수주잔고, 단일판매·공급계약, 매출채권 회수위험 |
| P1 | Facility & Leasing | JB우리캐피탈 | CAPEX 계획, 장비 목록, 설비 도입 일정, 잔존가치, 회수권 |
| P1 | Liquidity | JB자산운용 | 거래대금, 거래량, 회전율, 시가총액, 상장주식수, 변동성, 편입 가능 한도 |
| P2 | Supporting summaries | JB금융지주, JB우리캐피탈, JB인베스트먼트 | 그룹 관제와 supporting 판단 보강 |

---

## 14. QA 체크리스트

### 14.1 Intake readiness 확인

```powershell
$bundlePath = "data\반도체\nepes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText(
  (Resolve-Path $bundlePath),
  [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$bundle.intake_readiness
```

정상 기대값은 다음이다.

```text
deal_role_found = True
jb_affiliate_router_found = True
law_api_results_found = True
financial_statistics_results_found = True
group_strategy_results_found = True
affiliate_policy_reference_loaded = True
law_target_reference_loaded = True
financial_statistics_target_reference_loaded = True
group_strategy_target_reference_loaded = True
```

### 14.2 그룹 전략성 확인

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText(
  (Resolve-Path $packetPath),
  [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$packet.group_strategy_alignment."JB금융지주" |
  Select-Object alignment_status, has_usable_source_ref, group_strategy
```

정상 기대값은 다음이다.

```text
alignment_status = source_ref_available
has_usable_source_ref = True
```

### 14.3 계열사 배분 Category Fit 확인

```powershell
$packet.affiliate_category_fit.optimal_allocation

$packet.affiliate_category_fit.bank_fit |
  Select-Object display_name, category_score, category_status, best_affiliate, strategy_linkage_status

$packet.affiliate_category_fit.capital_fit |
  Select-Object display_name, category_score, category_status, best_affiliate, strategy_linkage_status

$packet.affiliate_category_fit.asset_management_fit |
  Select-Object display_name, category_score, category_status, best_affiliate, strategy_linkage_status

$packet.affiliate_category_fit.investment_fit |
  Select-Object display_name, category_score, category_status, best_affiliate, strategy_linkage_status

$packet.metric_snapshots |
  Where-Object { $_.name -eq "affiliate_category_fit" }
```

정상 기대값은 다음이다.

```text
recommended_primary_affiliate = JB우리캐피탈
bank_fit.category_status = secondary_fit
capital_fit.category_status = primary_best_fit
asset_management_fit.category_status = deferred_reference_fit_specialist_pending
investment_fit.category_status = deferred_reference_fit_specialist_pending
metric_snapshots.name = affiliate_category_fit
```

### 14.4 FISIS compact sample 확인

```powershell
$packet.metric_snapshots |
  Where-Object { $_.name -eq "financial_statistics_compact_samples" }
```

정상 상태에서는 은행권, 여전업권, 자산운용업권, 금융지주 통계 source_ref와 compact sample이 존재한다.

---

## 15. Auditor handoff

JB Business Agent output은 Auditor Step 3의 정책·계열사 정합성 검증 재료다.

Auditor는 다음을 확인한다.

| 확인 대상 | 확인 내용 |
|---|---|
| routing_alignment | deal_role과 계열사 라우팅이 맞는지 확인 |
| affiliate_category_fit | 은행·캐피탈·자산운용·인베스트먼트 category fit이 라우팅과 충돌하지 않는지 확인 |
| law_policy_alignment | 법령/API source_ref가 계열사별 후보 의견을 뒷받침하는지 확인 |
| financial_statistics_alignment | FISIS 업권 여력 데이터가 계열사별 검토 관점에 연결되는지 확인 |
| group_strategy_alignment | JB금융지주 그룹 전략성·계열사 배분·공동검토 근거가 있는지 확인 |
| data_gaps | 최종 판단 전에 필요한 Specialist summary가 무엇인지 확인 |

---

## 16. 개발 원칙

1. `company_dir` 기준 경로를 우선 사용한다.
2. 표시명 경로는 fallback 읽기용으로만 사용한다.
3. 공식 API나 공식 공개자료에서 값이 없으면 임의로 채우지 않는다.
4. JB Business Agent는 최종 판단 문구를 사용하지 않는다.
5. FISIS, Law API, Group Strategy, Category Fit은 모두 source_ref를 남긴다.
6. 다른 Specialist Agent summary가 부족하면 `missing_specialist_summary`로 남긴다.
7. README에는 운영 흐름과 확인 명령을 남기되 API 키는 절대 기록하지 않는다.
8. 반복되는 운영 부록은 단일 현재 상태 섹션으로 병합한다.

---

## 17. 현재 상태 요약

현재 JB Business 기준으로 닫힌 항목은 다음이다.

| 항목 | 상태 |
|---|---|
| 법령/API source_ref | 수집 및 packet 연결 완료 |
| FISIS 업권 통계 | 수집 및 compact sample 정규화 완료 |
| JB금융지주 내부통제·지배구조·금융소비자보호 | 법령/API와 public disclosure reference로 보강 완료 |
| JB금융지주 그룹 전략성 | 공식 공개자료 source_ref와 packet 연결 완료 |
| 기업금융 연결성 | 전북은행·광주은행·JB우리캐피탈 active mapping 완료 |
| 투자사업 연결성 | JB자산운용·JB인베스트먼트 reference mapping 완료, Specialist summary 확인 전까지 deferred |
| 계열사 배분 category fit | bank_fit, capital_fit, asset_management_fit, investment_fit 정규화 완료 |
| 최적 담당 계열사 후보 | JB우리캐피탈 primary로 정규화 완료 |

남은 것은 JB Business 수집 문제가 아니라 Specialist summary 보강이다.
