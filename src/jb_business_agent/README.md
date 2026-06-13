# JB Business Agent

`jb_business_agent`는 JB금융그룹 공모전 프로젝트에서 딥테크 기업 후보를 JB금융그룹 계열사 관점으로 해석하는 모듈이다. 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주가 각각 어떤 관점과 여력으로 후보 기업을 검토할 수 있는지 정리하고, 법령·감독규정, 금융통계, 그룹 공개자료, 라우팅 결과, 기존 Specialist Agent summary를 결합해 Auditor에게 넘길 preliminary candidate opinion을 만든다.

중요한 경계는 명확하다. JB Business Agent는 최종 승인, 조건부 승인, 유보·보완요청, 부결을 확정하지 않는다. 최종 판단은 Auditor와 Chair가 담당한다. 이 모듈은 계열사별 후보 의견, 공식 source_ref, data gap, follow-up, DMA 입력값을 만드는 역할만 수행한다.

---

## 1. 파이프라인 내 위치

JB Business Agent는 0단계 `deal_role`, 1단계 `jb_affiliate_router`, 법령/API, FISIS, 그룹 전략성 공개자료 매핑, 기존 Specialist Agent summary hint를 받아 계열사별 정책·업권·전략 정합성을 정리한다.

```mermaid
flowchart TD
 A[0. deal_role<br/>업무 역할 분류] --> B[1. jb_affiliate_router<br/>계열사 후보 라우팅]

 B --> C[Law API Client<br/>법령·감독규정·내부통제 기준]
 B --> D[FISIS Client<br/>은행권·여전업권·자산운용업권·금융지주 통계]
 B --> E[Group Strategy Client<br/>JB금융지주 공식 공개자료 기반 그룹 전략성 매핑]

 A --> F[JB Business Intake Bundle]
 B --> F
 C --> F
 D --> F
 E --> F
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

## 2. 책임 범위와 의사결정 경계

JB Business Agent는 계열사 후보 의견을 만들지만 최종 의사결정자는 아니다. 그래서 산출물의 문구와 데이터 구조는 모두 후보 의견 중심으로 설계한다.

```mermaid
flowchart LR
 A[JB Business Agent] --> B[계열사별 후보 의견]
 A --> C[정책·법령·통계·그룹전략 source_ref]
 A --> D[누락 summary와 follow-up]
 B --> E[Auditor]
 C --> E
 D --> E
 E --> F[Chair]

 A -.하지 않음.-> G[최종 승인]
 A -.하지 않음.-> H[최종 부결]
 A -.하지 않음.-> I[투자 확정]
 A -.하지 않음.-> J[포트폴리오 편입 확정]
```

허용되는 label은 후보 의견이다.

| label | 의미 |
|---|---|
| `approve_candidate` | 승인 후보 |
| `conditional_candidate` | 조건부 승인 후보 |
| `supplement_request_candidate` | 유보·보완요청 후보 |
| `reject_candidate` | 부결 후보 |

금지 문구는 산출물과 README 예시에서 모두 피해야 한다.

| 금지 문구 유형 | 이유 |
|---|---|
| 대출 승인 확정 | Agent가 최종 여신 결정을 하지 않음 |
| 투자 확정 | Agent가 투자 확정을 하지 않음 |
| 편입 확정 | Agent가 포트폴리오 편입을 확정하지 않음 |
| 최종 승인 / 최종 부결 | Auditor/Chair 소관 |

---

## 3. 모듈 구성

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
| `schemas.py` | packet 구조와 decision boundary를 정의한다. |
| `rules.py` | Intake bundle을 해석해 계열사별 후보 의견, 정책 정합성, FISIS alignment, 그룹전략 alignment, category fit을 생성한다. |
| `runner.py` | JB Business Agent 단독 실행 진입점이다. |
| `prompts.py` | Agent 설명과 Auditor handoff 문구를 관리한다. |
| `recollection_audit.py` | 수집 완료·미완료 항목을 재수집 계획으로 정리한다. |

---

## 4. 환경변수

외부 공식 API를 호출하려면 환경변수를 설정한다.

```powershell
$env:PYTHONPATH = "C:\Agent_6.9\src"
$env:LAW_OPEN_API_OC = "국가법령정보센터_OC"
$env:FISIS_API_KEY = "금융통계정보시스템_API_KEY"
```

| 환경변수 | 용도 | 비고 |
|---|---|---|
| `LAW_OPEN_API_OC` | 국가법령정보센터 법령·감독규정 조회 | 로그 공유 시 반드시 마스킹한다. |
| `FISIS_API_KEY` | 금융통계정보시스템 Open API 조회 | 로그 공유 시 반드시 마스킹한다. |
| `PYTHONPATH` | `src` 모듈 import 경로 | Windows PowerShell 실행 전 설정한다. |

---

## 5. 실행 명령어

### 5.1 법령/API 수집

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

### 5.2 FISIS 수집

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

### 5.3 그룹 전략성 단독 생성

JB금융지주 그룹 전략성·기업금융 연결성·투자사업 연결성 결과만 다시 만들 때 사용한다.

```powershell
python -m jb_business_agent.group_strategy_client `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

### 5.4 JB Business Agent 단독 실행

Intake bundle이 이미 준비되어 있을 때 Agent packet만 다시 만들려면 다음 명령을 사용한다.

```powershell
python -m jb_business_agent.runner `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

### 5.5 재수집 audit 실행

```powershell
python -m jb_business_agent.recollection_audit `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

---

## 6. 전체 데이터 흐름 구조

### 6.1 End-to-End 흐름

```mermaid
flowchart TD
 A[deal_role<br/>R2 설비금융·리스 역할 분류] --> B[jb_affiliate_router<br/>계열사 후보 배분]

 B --> C1[전북은행·광주은행<br/>은행 기업여신 후보]
 B --> C2[JB우리캐피탈<br/>설비금융·리스 1차 후보]
 B --> C3[JB자산운용<br/>포트폴리오 편입 후보]
 B --> C4[JB인베스트먼트<br/>전략투자 후보]
 B --> C5[JB금융지주<br/>그룹 관제 후보]

 C1 --> D[Law API]
 C2 --> D
 C5 --> D

 C1 --> E[FISIS]
 C2 --> E
 C3 --> E
 C5 --> E

 C5 --> F[Group Strategy Client]

 D --> G[JB Business Intake]
 E --> G
 F --> G
 B --> G
 A --> G

 G --> H[JB Business Agent]
 H --> I[Policy Precheck]
 H --> J[Law Alignment]
 H --> K[FISIS Alignment]
 H --> L[Group Strategy Alignment]
 H --> M[Affiliate Category Fit]
 H --> N[DMA Inputs]
 H --> O[Auditor Step 3]
```

### 6.2 법령/API와 공개문서 흐름

```mermaid
flowchart LR
 A[law_targets.py] --> B[law_api_client.py]
 B --> C[law_api_results.json]
 C --> D[JB Business Intake]
 D --> E[JB Business Agent]

 F[group_strategy_targets.py] --> G[group_strategy_client.py]
 G --> H[group_strategy_results.json]
 H --> D

 E --> I[JB금융지주 source_refs]
 E --> J[내부통제·지배구조·금융소비자보호]
 E --> K[그룹 전략성·기업금융·투자사업 연결성]
```

### 6.3 FISIS direct sample 흐름

```mermaid
flowchart TD
 A[financial_statistics_targets.py<br/>수집 대상 정의] --> B[financial_statistics_api_client.py<br/>FISIS 조회]
 B --> C[statisticsListSearch<br/>공식 통계표 목록]
 B --> D[companySearch<br/>financeCd 확인]
 B --> E[statisticsInfoSearch<br/>계열사별 sample row]
 C --> F[financial_statistics_results.json]
 D --> F
 E --> F
 F --> G[JB Business Intake]
 G --> H[JB Business Agent]
 H --> I[financial_statistics_alignment]
 H --> J[financial_statistics_compact_samples]
```

### 6.4 Group Strategy와 Category Fit 흐름

```mermaid
flowchart TD
 A[group_strategy_results.json<br/>공식 공개자료 6개 source_ref] --> B[JB Business Intake Bundle]
 B --> C[JB Business Agent rules]
 C --> D[group_strategy_alignment]
 C --> E[affiliate_category_fit]

 F[jb_affiliate_router<br/>routing_score·route_type] --> C
 G[law_api_results<br/>법령·감독규정 source_ref] --> C
 H[financial_statistics_results<br/>업권 여력 source_ref] --> C

 E --> I[bank_fit]
 E --> J[capital_fit]
 E --> K[asset_management_fit]
 E --> L[investment_fit]
 E --> M[optimal_allocation]
```

---

## 7. 금융통계 기간과 재조회 정책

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

핵심 FISIS compact sample은 수집 완료 상태이며, 이전 truncation 우려 표도 `sample_truncated=False` 상태로 정리되어 있다.

---

## 8. 법령/API 수집 정책

법령/API 수집은 공식 법령·감독규정 원문을 source_ref로 연결하는 작업이다. JB Business Agent는 법령 전문을 판단하지 않고, Auditor Step 3에서 검증할 수 있는 공식 근거 링크와 target metadata를 넘긴다.

```mermaid
flowchart TD
 A[law_targets.py] --> B[국가법령정보 API target]
 B --> C[law_api_client.py]
 C --> D[law_api_results.json]
 D --> E[law_policy_alignment]
 D --> F[affiliate_policy_precheck.source_refs]
 E --> G[Auditor Step 3]
 F --> G
```

| 계열사 | 수집 방식 | 현재 해석 |
|---|---|---|
| 전북은행 | 국가법령정보 API | 은행업감독업무시행세칙 제48조 source_ref 연결 |
| 광주은행 | 국가법령정보 API | 은행업감독업무시행세칙 제48조 source_ref 연결 |
| JB우리캐피탈 | 국가법령정보 API | 여신전문금융업감독규정 source_ref 연결 |
| JB금융지주 | 국가법령정보 API | 금융지주회사법 시행령, 금융지주회사감독규정, 지배구조법·시행령·감독규정, 금융소비자보호법·감독규정 연결 |
| JB자산운용 | manual/reference | 금융투자회사 컴플라이언스 매뉴얼과 내부통제 관점 연결 |
| JB인베스트먼트 | manual/reference | 기술/IP·시장성·사업화·회수 가능성 기반 전략투자 검토 기준 연결 |

---

## 9. 계열사별 FISIS 수집·해석 정책

### 9.1 전북은행

전북은행은 은행 기업여신·시설자금·운전자금 검토 관점의 업권 환경을 본다.

| 수집 목적 | 예시 metric |
|---|---|
| 은행권 재무상태 | 재무상태표, 연결 재무상태표 |
| 수익성·영업환경 | 손익계산서, 부문별 손익 |
| 여신 건전성 | 연체율, 고정이하여신, 유형별 대출채권 |
| 규제·여력 | 자본적정성, 유동성 |

해석은 “전북은행이 네패스 딜을 최종 승인할 수 있다”가 아니라, 기업여신 후보로 검토할 때 필요한 업권 배경을 제공한다는 의미다.

### 9.2 광주은행

광주은행은 전북은행과 유사하게 은행 기업여신·지역/중소기업 금융지원 관점에서 본다. 같은 은행업권 통계라도 계열사별 financeCd와 source_ref를 분리해 저장한다.

### 9.3 JB우리캐피탈

JB우리캐피탈은 설비금융·리스·장비금융·캐피탈성 기업금융 관점의 직접 sample을 본다.

| listNo | 의미 | 해석 |
|---|---|---|
| `ST103` | 비카드여전사 재무상태표 자산 | 캐피탈 업권 자산 규모·운용 기반 |
| `ST104` | 비카드여전사 재무상태표 부채 및 자본 | 조달·자본 구조 |
| `ST117` | 여전업 자산건전성 | 연체·건전성 proxy |
| `ST021` | 대출채권 운용 | 대출채권 기반 운용 현황 |
| `ST109` | 리스자산 운용 | 리스·장비금융 운용 현황 |
| `ST114` | 리스부문 손익 | 리스부문 수익성 proxy |

### 9.4 JB자산운용

JB자산운용은 포트폴리오 편입 후보 관점이다. FISIS에서는 자산운용업권 재무상태와 안정성을 확인하고, 실제 편입 가능성은 Liquidity, Risk, Valuation, Market summary가 들어온 뒤 Auditor가 검증한다.

| 항목 | 현재 처리 |
|---|---|
| 자산운용사 재무상태 | FISIS sample 확보 |
| 업권 안정성 | FISIS source_ref 확보 |
| 내부통제 | 금융투자회사 컴플라이언스 매뉴얼 관점으로 기준 반영 |
| 포트폴리오 편입 기준 | 기준은 반영, 실제 수치 판단은 Liquidity/Risk summary 필요 |

### 9.5 JB인베스트먼트

JB인베스트먼트는 FISIS 직접 target보다 Tech, Customer Contract, Valuation, Liquidity, Risk, Market Agent 결과가 중심이다. JB Business Agent는 전략투자 판단 축과 후속 summary 필요성을 연결한다.

### 9.6 JB금융지주

JB금융지주는 그룹 전략·계열사 배분·공동검토 관제 관점이다.

| 수집 축 | 목적 |
|---|---|
| 금융지주/그룹 자산 규모 | 그룹 차원의 자산 기반 확인 |
| 금융지주 자본 구조 | 그룹 자본 여력 확인 |
| 연결 재무 안정성 | 연결 기준 안정성 참고 |
| 계열사별 업권 취급 여력 map | 은행·캐피탈·자산운용 계열사의 실행 가능성 map |
| 그룹 전략성 public disclosure | 기업금융·투자사업·미래금융 연결성 확인 |
| 내부통제·지배구조·금융소비자보호 | 그룹 관제와 리스크 관리 기준 확인 |

---

## 10. JB금융지주 그룹 전략성 수집 정책

JB금융지주의 그룹 전략성은 공식 공개자료 source_ref로 보강한다. 목표는 “반도체·딥테크와 미래금융/기업금융/투자사업 연결성”을 JB 사업방향과 공모전 정의에 맞게 1:1 매핑하는 것이다.

```mermaid
flowchart TD
 A[JB금융그룹 공식 IR] --> G[group_strategy_results.json]
 B[DART 연계 공시] --> G
 C[사업보고서·영업보고서] --> G
 D[지배구조 공시] --> G
 E[ESG 보고서] --> G
 F[ESG 정책 및 가이드라인] --> G

 G --> H[group_strategy_alignment]
 H --> I[기업금융 연결성<br/>전북은행·광주은행·JB우리캐피탈]
 H --> J[투자사업 연결성<br/>JB자산운용·JB인베스트먼트]
 H --> K[그룹 관제<br/>JB금융지주]
```

| source_ref | 연결 목적 |
|---|---|
| JB금융그룹 Investor Relations / 계열사 사업 방향 | 계열사별 사업 렌즈와 공모전 정의 1:1 매핑 |
| JB금융그룹 공시자료 / DART 연계 공시 | 사업보고서·IR 자료를 공식 공시 원천으로 역추적 |
| JB금융그룹 사업보고서 / 영업보고서 | 사업의 내용, 영업 현황, 계열사 현황, 내부통제 확인 |
| JB금융그룹 지배구조 공시 | 그룹 관제, 이사회, 위원회, 내부통제 근거 |
| JB금융그룹 ESG 보고서 | 책임금융, 환경·사회 리스크, 지속가능경영 확인 |
| JB금융그룹 ESG 정책 및 가이드라인 | 여신·리스·투자·포트폴리오 편입 후보의 ESG 조건 연결 |

현재 해석은 다음과 같다.

| 항목 | 상태 |
|---|---|
| 그룹 전략성 | JB금융지주 group coordinator 관점으로 반영 |
| 기업금융 연결성 | 전북은행·광주은행·JB우리캐피탈 active route와 연결 |
| 투자사업 연결성 | JB자산운용·JB인베스트먼트 기준으로 보존하고 Specialist summary 대기 |
| 공모전 정의 1:1 매칭 | 공식 공개자료 source_ref와 deal_role/router/FISIS/law 결과로 매핑 |

---

## 11. 계열사 배분 Category Fit

Category Fit은 라우터의 계열사별 `routing_score`, `route_type`, 그룹 전략성의 기업금융·투자사업 연결성, 법령/FISIS/source_ref, Specialist summary coverage를 묶어 보고서용 category-level 적합도로 정규화한 결과다.

```mermaid
flowchart TD
 A[jb_affiliate_router<br/>route_type·routing_score] --> E[affiliate_category_fit]
 B[group_strategy_alignment<br/>기업금융·투자사업 연결성] --> E
 C[law_policy_alignment<br/>법령·감독규정 source_ref] --> E
 D[financial_statistics_alignment<br/>업권 여력 source_ref] --> E
 F[Specialist coverage<br/>summary 존재 여부] --> E

 E --> G[bank_fit]
 E --> H[capital_fit]
 E --> I[asset_management_fit]
 E --> J[investment_fit]
 E --> K[optimal_allocation]
```

현재 네패스 기준 정규화 결과는 다음과 같다.

| category | 결과 | score | best affiliate | 해석 |
|---|---:|---:|---|---|
| 은행 적합도 | `secondary_fit` | 43 | 전북은행 | 전북은행·광주은행은 은행 기업여신/시설자금 공동검토 축 |
| 캐피탈 적합도 | `primary_best_fit` | 100 | JB우리캐피탈 | 설비금융·리스 딜의 최우선 담당 후보 |
| 자산운용 적합도 | `deferred_reference_fit_specialist_pending` | 0 | JB자산운용 | 투자사업 축 reference는 있으나 Liquidity/Risk summary 필요 |
| 인베스트먼트 적합도 | `deferred_reference_fit_specialist_pending` | 0 | JB인베스트먼트 | 전략투자 축 reference는 있으나 Customer Contract/Risk 등 summary 필요 |

### 11.1 은행 적합도

| 항목 | 값 |
|---|---|
| category key | `bank_fit` |
| 대상 계열사 | 전북은행, 광주은행 |
| 현재 지위 | secondary |
| 적합도 해석 | 은행 기업여신, 시설자금, 운전자금, 지역·중소기업 금융지원 후보 |
| 필요한 후속 summary | Credit & Collateral, Customer Contract, Risk |

### 11.2 캐피탈 적합도

| 항목 | 값 |
|---|---|
| category key | `capital_fit` |
| 대상 계열사 | JB우리캐피탈 |
| 현재 지위 | primary |
| 적합도 해석 | 설비금융, 리스, 장비금융, 캐피탈성 기업금융에 가장 직접 연결 |
| 필요한 후속 summary | Facility & Leasing, Credit & Collateral, Risk, Customer Contract |

### 11.3 자산운용 적합도

| 항목 | 값 |
|---|---|
| category key | `asset_management_fit` |
| 대상 계열사 | JB자산운용 |
| 현재 지위 | deferred |
| 적합도 해석 | 포트폴리오 편입 가능성은 보존하되 유동성·리스크 확인 후 판단 |
| 필요한 후속 summary | Liquidity, Risk |

### 11.4 인베스트먼트 적합도

| 항목 | 값 |
|---|---|
| category key | `investment_fit` |
| 대상 계열사 | JB인베스트먼트 |
| 현재 지위 | deferred |
| 적합도 해석 | 전략투자 가능성은 보존하되 기술·계약·리스크·회수전략 확인 후 판단 |
| 필요한 후속 summary | Customer Contract, Risk, Liquidity, Tech, Valuation, Market |

### 11.5 최적 담당 계열사

현재 딜은 R2 설비금융·리스 역할로 분류되어 `JB우리캐피탈`이 최우선 담당 후보로 정규화된다. 이는 최종 승인 의미가 아니라, 후속 Intake/Agent 실행 우선순위와 Chair 보고서의 계열사 후보 설명을 위한 정규화 결과다.

---

## 12. 출력 packet 구조

`jb_business_agent_packet.json`에는 다음 top-level 구조가 들어간다.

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

### 12.1 `affiliate_policy_precheck`

계열사별 후보 의견이다.

| 계열사 | 현재 후보 의견 | route_type |
|---|---|---|
| 전북은행 | 유보·보완요청 후보 | secondary |
| 광주은행 | 유보·보완요청 후보 | secondary |
| JB우리캐피탈 | 유보·보완요청 후보 | primary |
| JB자산운용 | 유보·보완요청 후보 | deferred |
| JB인베스트먼트 | 유보·보완요청 후보 | deferred |
| JB금융지주 | 조건부 승인 후보 | group_coordinator |

### 12.2 `metric_snapshots`

주요 snapshot은 다음과 같다.

| metric | 의미 |
|---|---|
| `financial_statistics_compact_samples` | FISIS sample row를 계열사별 compact metric으로 정규화 |
| `group_strategy_alignment` | JB금융지주 그룹 전략성·기업금융·투자사업 연결성 |
| `affiliate_category_fit` | 은행·캐피탈·자산운용·인베스트먼트 category fit |

---

## 13. data gap 해석 기준

### 13.1 진짜 미수집 또는 보완 필요

다음은 재수집 또는 Specialist summary 생성이 필요하다.

| 상태 | 의미 |
|---|---|
| `missing_specialist_summary` | 해당 Agent summary가 아직 없거나 packet에 연결되지 않음 |
| `required agent summary 없음` | Auditor가 보기 전에 보강해야 하는 핵심 summary 부족 |
| `supporting agent summary 없음` | 후속 보강하면 판단 품질이 올라가는 summary 부족 |

### 13.2 정상적인 sector context

일부 항목은 직접 sample이 아니라 sector context 또는 source_ref map으로 유지한다.

| 항목 | 해석 |
|---|---|
| JB인베스트먼트 | FISIS 직접 target이 아니라 Tech/IP, Customer Contract, Valuation, Liquidity, Risk, Market linkage 중심 |
| JB금융지주의 일부 업권 조합 | 직접 statisticsInfoSearch 대상이 아니라 계열사 취급 여력 map으로 유지 |

### 13.3 공식 API sample no rows

공식 API에서 조회했지만 sample row가 없을 수 있다. 이 경우 임의로 값을 만들지 않는다.

| 상태 | 처리 |
|---|---|
| 대체 FISIS 표에서 확보 가능 | related current table로 해결 |
| 공식 분류 조합 미지원 | unsupported category로 notes 처리 |
| 계열사 직접 통계 공백 | KOFIA, DART, IR 등 공식 fallback target으로 보존 |

---

## 14. 남은 Specialist summary

JB Business 기준 수집은 법령/API, FISIS, 그룹 전략성, category fit까지 완료되어 있다. 남은 병목은 다른 Specialist Agent summary다.

| 우선순위 | 담당 Agent | 건수 | 목적 |
|---|---:|---:|---|
| 먼저 보강 | Risk | 6 | 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시 |
| 먼저 보강 | Credit & Collateral | 3 | 담보제공자산, 지급보증, 우발부채, 차입약정 |
| 먼저 보강 | Customer Contract | 3 | 주요 고객, 수주잔고, 단일판매·공급계약, 매출채권 회수위험 |
| 먼저 보강 | Facility & Leasing | 1 | CAPEX, 장비 목록, 잔존가치, 리스 구조 |
| 먼저 보강 | Liquidity | 1 | 거래대금, 거래량, 회전율, 시총, 편입 가능 한도 |
| 후속 보강 | Supporting summaries | 5 | group coordinator와 deferred 후보 보완 |

---

## 15. QA 체크리스트

### 15.1 Intake readiness 확인

```powershell
$bundlePath = "data\반도체\nepes\jb_business\intake\jb_business_intake_bundle.json"
$bundle = [System.IO.File]::ReadAllText(
 (Resolve-Path $bundlePath),
 [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$bundle.intake_readiness
$bundle.upstream_files
```

정상 기대값은 다음 항목이 `True`인 것이다.

```text
deal_role_found
jb_affiliate_router_found
law_api_results_found
financial_statistics_results_found
group_strategy_results_found
affiliate_policy_reference_loaded
law_target_reference_loaded
financial_statistics_target_reference_loaded
group_strategy_target_reference_loaded
```

### 15.2 그룹 전략성 확인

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

정상 기대값은 `alignment_status=source_ref_available`, `has_usable_source_ref=True`다.

### 15.3 계열사 배분 Category Fit 확인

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

정상 기대값은 다음과 같다.

| 항목 | 기대값 |
|---|---|
| optimal allocation | JB우리캐피탈 |
| bank_fit | secondary_fit |
| capital_fit | primary_best_fit |
| asset_management_fit | deferred reference, Specialist summary pending |
| investment_fit | deferred reference, Specialist summary pending |

### 15.4 FISIS compact sample 확인

```powershell
$packet.metric_snapshots |
 Where-Object { $_.name -eq "financial_statistics_compact_samples" }
```

정상 기대값은 compact sample이 missing이 아니고, 계열사별 sample summary가 들어 있는 것이다.

---

## 16. Auditor handoff

JB Business Agent output은 Auditor Step 3의 정책·계열사 정합성 검증 재료다.

| Auditor 단계 | 사용 여부 | 이유 |
|---|---|---|
| Step 1 Data Integrity | 보조 | source_ref 존재 여부 확인 가능 |
| Step 2 Domain Logic | 보조 | deal_role과 계열사 사업 scope 연결 확인 |
| Step 3 Policy/Affiliate Fit | 핵심 | 법령·FISIS·그룹전략·category fit 검증 |
| Step 4 DMA Reconciliation | 보조 | missing_critical_count, data_coverage 입력 제공 |

---

## 17. 개발 원칙

1. `company_dir` 기준 경로를 우선한다.
2. 표시명 경로는 fallback 읽기용으로만 사용한다.
3. 공식 API에서 값이 없으면 임의로 만들지 않는다.
4. API key는 로그와 README에 직접 남기지 않는다.
5. source_ref는 가능한 한 공식 출처만 사용한다.
6. JB Business Agent는 최종 판단을 하지 않는다.
7. 누락된 Specialist summary는 재수집 계획으로 남긴다.
8. README는 기존 내용을 삭제하기보다 병합·정리·보강한다.

---

## 18. 현재 상태 요약

| 영역 | 상태 |
|---|---|
| 법령/API | 전북은행, 광주은행, JB우리캐피탈, JB금융지주 source_ref 연결 완료 |
| 내부통제·지배구조·금융소비자보호 | JB금융지주 법령/API 및 공개문서 reference 연결 완료 |
| FISIS | 은행권, 여전업권, 자산운용업권, 금융지주 compact sample 확보 |
| JB우리캐피탈 direct sample | 비카드여전사 재무상태, 자산건전성, 대출·리스 운용 direct sample 확보 |
| JB금융지주 그룹 전략성 | 공식 IR/공시/사업보고서/지배구조/ESG source_ref 6건 연결 |
| 계열사 배분 Category Fit | bank_fit, capital_fit, asset_management_fit, investment_fit 정규화 완료 |
| 최적 담당 계열사 후보 | JB우리캐피탈 |
| 남은 병목 | Risk, Credit & Collateral, Facility & Leasing, Customer Contract, Liquidity summary |

## 상세 병합 보강

아래 내용은 이전 README에 있던 상세 설명 중 최신 README에서 축약되었거나 빠진 항목을 현재 실행 구조 기준으로 다시 붙인 것이다. 최신 README의 기존 구조도와 흐름은 유지하고, 누락된 구조도와 운영 설명만 보강한다.

### 추가 구조도와 흐름 요약

#### 보강 구조도 1

```mermaid
flowchart TD
 A0[0. deal_role\nR2_FACILITY_LEASING_FINANCE\n설비·리스·잔존가치 trigger] --> A1[1. jb_affiliate_router\nJB우리캐피탈 primary\n전북은행·광주은행 secondary\nJB금융지주 group coordinator\nJB자산운용·JB인베스트먼트 deferred]

 A1 --> L0[law_targets.py\n법령·감독규정 API target\nmanual/public disclosure target]
 A1 --> F0[financial_statistics_targets.py\n은행·여전·자산운용·금융지주 FISIS target]

 L0 --> L1[law_api_client.py\n국가법령정보센터 Open API]
 L0 --> L2[manual_reference_targets\n내부통제규정\nJB금융그룹 지배구조 보고서\nESG/환경·사회 리스크\nIR/경영공시]

 F0 --> F1[financial_statistics_api_client.py\nFISIS companySearch\nstatisticsListSearch\nstatisticsInfoSearch]

 L1 --> L3[law_api_results.json\nfetched_targets 10건\nlaw_api source_ref]
 L2 --> L3
 F1 --> F2[financial_statistics_results.json\nsource_ref 385건\ncompact sample 37건]

 A0 --> I0[JB Business Intake]
 A1 --> I0
 L3 --> I0
 F2 --> I0
 S0[Specialist Agent packets\nfinance/tech/valuation/market/macro 등] --> I0

 I0 --> I1[jb_business_intake_bundle.json\nreadiness all true]
 I1 --> R0[rules.py]
 R0 --> R1[routing_alignment]
 R0 --> R2[law_policy_alignment]
 R0 --> R3[financial_statistics_alignment]
 R0 --> R4[affiliate_policy_precheck]
 R0 --> R5[metric_snapshots]
 R0 --> R6[dma_inputs]

 R1 --> P0[jb_business_agent_packet.json\nPRELIMINARY_POLICY_PRECHECK_READY]
 R2 --> P0
 R3 --> P0
 R4 --> P0
 R5 --> P0
 R6 --> P0

 P0 --> AU3[Auditor Step 3\nPolicy/Affiliate Fit]
 P0 --> AU4[Auditor Step 4\nDMA Reconciliation]
 AU3 --> CH[Chair\n최종 보고서]
 AU4 --> CH
```

#### 보강 구조도 2

```mermaid
flowchart LR
 LT[law_targets.py] --> FT[fetched_targets\nAPI lookup=true]
 LT --> MT[manual_reference_targets\nAPI lookup=false]

 FT --> LAW[국가법령정보센터 Open API]
 LAW --> SR[law_api source_refs\n전북은행 1\n광주은행 1\nJB우리캐피탈 1\nJB금융지주 7]

 MT --> PUB[공개문서 fallback\nJB금융그룹 홈페이지\n경영공시\n지배구조 보고서\nESG 보고서\nIR 자료]
 PUB --> MR[manual/public disclosure refs\nJB금융지주 4]

 SR --> B[jb_business_intake_bundle]
 MR --> B
 B --> A[jb_business_agent_packet]
```

#### 보강 구조도 3

```mermaid
flowchart TD
 T[financial_statistics_targets.py] --> C[companySearch\nfinanceCd 식별]
 C --> L[statisticsListSearch\n권역·분류·listNo 탐색]
 L --> I[statisticsInfoSearch\n직접 sample 조회]

 I --> B1[은행권\n전북은행 10건\n광주은행 10건]
 I --> B2[여전업권\nJB우리캐피탈 6건]
 I --> B3[자산운용권\nJB자산운용 4건]
 I --> B4[금융지주\nJB금융지주 7건]

 B1 --> M[financial_statistics_compact_samples]
 B2 --> M
 B3 --> M
 B4 --> M
 M --> P[jb_business_agent_packet]
```

#### 보강 구조도 4

```mermaid
flowchart TD
 subgraph S0[Upstream routing and official data]
 A[0 deal_role_policy_context.json<br/>primary_role=R2_FACILITY_LEASING_FINANCE]
 B[1 jb_affiliate_routing_context.json<br/>primary=JB우리캐피탈<br/>secondary=전북은행/광주은행<br/>group=JB금융지주<br/>deferred=JB자산운용/JB인베스트먼트]
 C[law_api_results.json<br/>Law API 현재 구조<br/>법령/API source_ref 10건]
 D[financial_statistics_results.json<br/>FISIS 현재 구조<br/>source_ref 385건<br/>compact sample 37건]
 end

 subgraph S1[Group strategy mapping]
 E[group_strategy_targets.py<br/>공식 public disclosure target 6건]
 F[group_strategy_client.py<br/>strategy alignment 생성]
 G[group_strategy_results.json<br/>GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY]
 end

 subgraph S2[Intake bundle]
 H[jb_business_intake runner.py<br/>현재 구조 payload included]
 I[jb_business_intake_bundle.json<br/>group_strategy_results_found=true<br/>group_strategy_target_reference_loaded=true]
 end

 subgraph S3[JB Business Agent]
 J[rules.py<br/>현재 구조 bundle bridge]
 K[jb_business_agent_packet.json<br/>PRELIMINARY_POLICY_PRECHECK_READY]
 L[group_strategy_alignment<br/>alignment_status=source_ref_available<br/>has_usable_source_ref=true]
 M[JB금융지주 source_refs<br/>jb_group_public_disclosure 6건]
 end

 subgraph S4[Downstream]
 N[Auditor Step 3<br/>Policy/Affiliate Fit]
 O[DMA Reconciliation<br/>missing_specialist_summary 14 critical]
 P[Chair report<br/>최종 판단 owner]
 end

 A --> F
 B --> F
 C --> F
 D --> F
 E --> F
 F --> G
 G --> H
 A --> H
 B --> H
 C --> H
 D --> H
 H --> I
 I --> J
 J --> K
 K --> L
 K --> M
 L --> N
 M --> N
 N --> O
 O --> P
```

#### 텍스트 흐름 요약 1

```text
0. deal_role
 -> 기업여신, 설비금융·리스, 자산운용 포트폴리오 편입, 벤처·전략투자, 그룹 전략 배분 등 업무 역할 분류

1. jb_affiliate_router
 -> 전북은행 / 광주은행 / JB우리캐피탈 / JB자산운용 / JB인베스트먼트 / JB금융지주 후보 라우팅

1.5. jb_business_law_api
 -> 국가법령정보 API 기반 법령·감독규정 조회

1.6. jb_business_financial_statistics
 -> 금융통계정보시스템 FISIS API 기반 금융업권·계열사 여력 데이터 조회

1.7. jb_business_group_strategy
 -> JB금융지주 그룹 전략성, 기업금융 연결성, 투자사업 연결성, JB 사업방향/공모전 정의 1:1 매칭을 공식 public disclosure source_ref로 매핑

2. data_intake
 -> 11개 Intake bundle 생성

3. specialist agents
 -> 11개 Specialist Agent packet 생성

4. auditor
 -> 4-step 검증
 1) Data Integrity
 2) Domain Logic
 3) Policy/Affiliate Fit
 4) DMA Reconciliation

5. chair
 -> 최종 심사의견서 생성

6. next-best-action / post-monitoring
 -> 계열사별 후속 액션, 사후관리 경보, 추가자료 요청, 공동검토 플로우
```

#### 텍스트 흐름 요약 2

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
 README.md
```

#### 텍스트 흐름 요약 3

```text
1. financial_statistics_api_client
 -> data/반도체/nepes/jb_business/financial_statistics_results.json 생성 또는 갱신

2. data_intake.jb_business_intake.runner
 -> data/반도체/nepes/jb_business/intake/jb_business_intake_bundle.json 생성 또는 갱신

3. jb_business_agent.runner
 -> data/반도체/nepes/jb_business/nepes_jb_business_agent_packet.json 생성 또는 갱신
```

#### 텍스트 흐름 요약 4

```text
flow = financial_statistics_api_client -> group_strategy_client -> jb_business_intake -> jb_business_agent

group_strategy_client.status = GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY
jb_business_agent.status = PRELIMINARY_POLICY_PRECHECK_READY

packet.group_strategy_alignment["JB금융지주"].alignment_status = source_ref_available
packet.group_strategy_alignment["JB금융지주"].has_usable_source_ref = true
JB금융지주 그룹 전략성 public disclosure source_ref = 6건
```

#### 텍스트 흐름 요약 5

```text
src/jb_business_agent/group_strategy_targets.py
src/jb_business_agent/group_strategy_client.py
src/jb_business_agent/financial_statistics_flow.py
src/data_intake/jb_business_intake/runner.py
src/jb_business_agent/rules.py
src/jb_business_agent/schemas.py
src/jb_business_agent/recollection_audit.py
```

### 상세 설명 병합 항목

### 환경변수 설정

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 3.1 국가법령정보 API

```powershell
$env:LAW_OPEN_API_OC = "발급받은_국가법령정보_API_OC"
```

이 값은 `law_api_client.py`에서 사용한다. 출력 JSON에는 실제 키를 저장하지 않고 마스킹된 값만 남긴다.

#### 3.2 금융통계정보시스템 FISIS API

권장 환경변수명은 다음과 같다.

```powershell
$env:FISIS_API_KEY = "발급받은_금융통계정보시스템_API_KEY"
```

다음 이름도 fallback으로 인식할 수 있게 설계되어 있다.

```powershell
$env:FSS_OPEN_API_KEY = "발급받은_API_KEY"
$env:FINANCIAL_STATISTICS_API_KEY = "발급받은_API_KEY"
$env:FIN_STATS_API_KEY = "발급받은_API_KEY"
```

단, 팀 내 실행 문서와 README에서는 혼선을 줄이기 위해 `FISIS_API_KEY` 사용을 권장한다.

---

### 금융통계 기간 정책

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

기본 기간은 다음과 같다.

```text
term = Q
startBaseMm = 202103
endBaseMm = 최신 확정 분기
period_scope = 2021_to_latest_available
```

분기 데이터 기준이므로 2021년 시작점은 `202101`이 아니라 `202103`으로 둔다. 수동으로 기간을 지정하려면 다음 옵션을 사용한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --start-base-mm 202103 `
 --end-base-mm 202603 `
 --fetch-statistics `
 --json
```

---

### FISIS 기준 수집 정책

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

`financial_statistics_api_client.py` 에서는 계열사명 기반 financeCd 선택과 sector context 분리를 적용한다.

#### 6.1 공통 원칙

```text
companySearch 전체 row 조회
-> 폐업/구 법인 제외
-> 계열사명 exact/contains match
-> 계열사 직접 financeCd 선택
-> 직접 financeCd가 없으면 억지로 첫 번째 row를 쓰지 않음
-> 해당 권역은 sector context source_ref로만 유지
```

이 원칙 때문에 과거에 생겼던 잘못된 financeCd 문제를 방지한다.

사용하면 안 되는 과거 잘못된 예시는 다음과 같다.

```text
JB우리캐피탈 잘못된 과거 코드: financeCd=0010239
JB자산운용 잘못된 과거 코드: financeCd=0020349
JB금융지주 잘못된 과거 코드: financeCd=0011328
```

정상 기대값은 다음과 같다.

```text
전북은행: financeCd=0010022, financeNm=전북은행
광주은행: financeCd=0010019, financeNm=광주은행
JB우리캐피탈: financeCd=0010267, financeNm=제이비우리캐피탈㈜
JB자산운용: financeCd=0011974, financeNm=제이비자산운용
JB금융지주: financeCd=0013406, financeNm=JB금융지주
```

---

### 계열사별 FISIS 수집·해석 정책

> 병합 메모: 기존 상세 설명 보강. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 7.1 전북은행

| 항목 | 내용 |
|---|---|
| 역할 코드 | `R1_BANK_CREDIT_SCREENING` |
| business lens | 은행 기업여신 |
| FISIS partDiv | `A` 국내은행 |
| direct sample | 가능 |
| selected financeCd | `0010022` |
| selected financeNm | `전북은행` |
| sample policy | `affiliate_direct_only` |

수집 목적은 전북은행이 딥테크 기업여신을 검토할 때 은행권 대출 건전성, 연체율, 유동성, 자본적정성 환경을 함께 반영하는 것이다.

주요 통계표는 다음과 같다.

```text
SA003 요약재무상태표(자산-은행계정)
SA004 요약재무상태표(부채 및 자본-은행계정)
SA021 요약손익계산서(은행계정)
SA022 연결재무상태표(자산)
SA023 연결재무상태표(부채 및 자본)
SA024 연결손익계산서
SA029~SA033 부문별 손익
SA014 자본적정성
SA018 유동성
SA040 연체율
SA041 여신종별 고정이하여신
SA044 유형별 대출채권(업종별 기업대출금)
SA045 유형별 대출채권(용도별 원화대출금)
SA046 유형별 대출채권(담보별 원화대출금)
SA047 유형별 대출채권(여신종별 원화대출금)
```

JB Business Agent에서는 전북은행 후보 의견을 만들 때 다음 보조 context로 사용한다.

```text
- 은행권 자본 여력
- 은행권 유동성
- 연체율 및 고정이하여신 환경
- 기업대출·유형별 대출채권 exposure context
- 기업여신 취급 가능성 판단의 보조 자료
```

---

#### 7.2 광주은행

| 항목 | 내용 |
|---|---|
| 역할 코드 | `R1_BANK_CREDIT_SCREENING` |
| business lens | 은행 기업여신 |
| FISIS partDiv | `A` 국내은행 |
| direct sample | 가능 |
| selected financeCd | `0010019` |
| selected financeNm | `광주은행` |
| sample policy | `affiliate_direct_only` |

광주은행도 전북은행과 동일하게 은행권 기업여신 관점에서 사용한다. 특히 `SA044`, `SA045`, `SA046`, `SA047`을 통해 유형별 대출채권 관련 통계표를 직접 확인한다.

최근 실행 결과에서는 광주은행의 `financeCd=0010019` 기준으로 총대출채권, 기업대출, 대기업대출 등 account row가 확인되었다. 따라서 이전에 남아 있던 “유형별 대출채권 matched statistics list 없음” 문제는 개선된 상태로 본다.

---

#### 7.3 JB우리캐피탈

| 항목 | 내용 |
|---|---|
| 역할 코드 | `R2_FACILITY_LEASING_FINANCE` |
| business lens | 설비금융·리스 |
| 직접 sample partDiv | `T` 할부금융사 |
| sector context partDiv | `K` 리스사, `N` 신기술금융사, `C` 신용카드사 |
| selected financeCd | `0010267` |
| selected financeNm | `제이비우리캐피탈㈜` |
| sample policy | `direct_sample_only_for_T_installment_finance; K/N/C kept_as_sector_context_source_refs` |

JB우리캐피탈은 FISIS에서 `T` 권역의 할부금융사로 직접 매칭된다. 따라서 JB우리캐피탈 자체 수치 sample은 `T`를 중심으로 본다.

반면 `K`, `N`, `C`는 직접 JB우리캐피탈 financeCd를 억지로 선택하지 않는다. 이 권역들은 다음처럼 해석한다.

```text
T: 제이비우리캐피탈 직접 company sample
K: 리스업권 환경 source_ref
N: 신기술금융업권 환경 source_ref
C: 신용카드업권 참고 source_ref
```

이 정책을 적용한 이유는 JB우리캐피탈의 설비금융·리스 검토에서 “회사 자체 여력”과 “여전업권 환경”을 분리하기 위해서다.

JB Business Agent에서는 다음 항목으로 사용한다.

```text
- 설비금융·리스 취급 여력
- 여전업권 자산건전성 context
- 할부금융사 재무상태 context
- 리스·할부·신기술금융 업권 source_ref
- Facility & Leasing Agent가 제공할 설비 목록, CAPEX, 잔존가치 판단의 보조 context
```

---

#### 7.4 JB자산운용

| 항목 | 내용 |
|---|---|
| 역할 코드 | `R3_ASSET_MANAGEMENT_PORTFOLIO_FIT` |
| business lens | 자산운용 포트폴리오 편입 |
| FISIS partDiv | `G` 자산운용사 |
| direct sample | 가능 |
| selected financeCd | `0011974` |
| selected financeNm | `제이비자산운용` |
| sample policy | `affiliate_direct_only_for_G_asset_management` |

현재 구조 이전에는 JB자산운용이 FISIS에서 직접 매칭되지 않아 `source_ref only` 상태였으나, 다음 후보명을 확장해 직접 매칭을 성공시켰다.

```text
JB자산운용
제이비자산운용
제이비자산운용주식회사
JB Asset Management
JB자산
제이비자산
```

현재는 `financeCd=0011974`, `financeNm=제이비자산운용`으로 직접 매칭된다.

다만 일부 통계표에서는 sample row가 없는 상태가 남아 있다.

```text
SG002: statisticsInfoSearch sample no rows
SG102: statisticsInfoSearch sample no rows
```

이것은 더 이상 잘못된 회사 코드 문제로 보지 않는다. 회사 코드는 맞게 선택되었고, 해당 통계표 조합에서 원자료 row가 비어 있는 상태로 해석한다.

JB Business Agent에서는 다음 용도로 사용한다.

```text
- 자산운용업권 안정성 context
- 포트폴리오 편입 가능성의 보조 정보
- Liquidity Agent의 시총, 거래대금, 변동성, 편입한도 판단 보조
- Risk Agent의 공시·소송·감사의견 리스크 판단 보조
```

---

#### 7.5 JB인베스트먼트

| 항목 | 내용 |
|---|---|
| 역할 코드 | `R4_VENTURE_STRATEGIC_INVESTMENT` |
| business lens | 벤처·전략투자 |
| FISIS 직접 target | 없음 |
| sample policy | `manual_agent_output_linkage` |

JB인베스트먼트는 FISIS 직접 수집 대상이 아니다. 전략투자 판단은 다음 Agent 및 공식 출처와 연결한다.

```text
- Tech Agent: 특허/IP, 핵심 기술, 기술 경쟁력
- Customer Contract Agent: 고객사 채택, 수주, PoC, 양산 근거
- Valuation Agent: 밸류에이션, 희석, 회수 가능성
- Liquidity Agent: 상장 종목 유동성, 거래대금, exit 가능성
- Risk Agent: 소송, 제재, 감사의견, 거래정지, 관리종목 등
- DART/KIPRIS/KRX 등 공식 출처
```

JB Business Agent는 위 Agent summary를 받아 JB인베스트먼트 후보 의견에 반영한다.

---

#### 7.6 JB금융지주

| 항목 | 내용 |
|---|---|
| 역할 코드 | `R6_GROUP_STRATEGIC_ALLOCATION` |
| business lens | 그룹 전략·계열사 배분·공동검토 |
| 직접 sample partDiv | `L` 금융지주회사 |
| sector context partDiv | `A` 은행, `K` 리스사, `G` 자산운용사 |
| selected financeCd | `0013406` |
| selected financeNm | `JB금융지주` |
| sample policy | `direct_sample_only_for_L_financial_holding; A/K/G kept_as_affiliate_capacity_map_source_refs` |

JB금융지주는 `L` 권역 금융지주회사로 직접 sample을 수집한다. `A`, `K`, `G`는 그룹 계열사 취급 여력 map을 위한 sector context로 유지한다.

JB금융지주 직접 sample에서 확인하는 대표 항목은 다음과 같다.

```text
- 그룹 자산 규모
- 연결 자본 구조
- BIS 기준 자기자본비율
- 기본자본 비율
- 보통주자본 비율
- 자기자본
- 위험가중자산
- 연결 재무 안정성
```

JB Business Agent에서는 다음 용도로 사용한다.

```text
- 그룹 전략성
- 계열사 배분 가능성
- 그룹 차원의 공동검토 필요성
- 계열사 취급 여력
- 금융지주회사법 및 내부통제 기준과 함께 보는 정책 정합성
```

---

### 후보 라벨 체계

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

JB Business Agent는 최종 판단을 확정하지 않고 아래 후보 라벨만 생성한다.

| 라벨 | 의미 |
|---|---|
| `approve_candidate` | 승인 후보 |
| `conditional_candidate` | 조건부 승인 후보 |
| `supplement_request_candidate` | 유보·보완요청 후보 |
| `reject_candidate` | 부결 후보 |

이 라벨은 Auditor에게 넘기는 예비 의견이다. 최종 판단 표현인 “승인”, “조건부 승인”, “유보·보완요청”, “부결”은 Auditor/Chair 단계에서만 확정된다.

---

### Auditor Step 3 handoff

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

Auditor Step 3 Policy/Affiliate Fit에서는 JB Business Agent packet의 다음 필드를 명시적으로 읽어야 한다.

```text
affiliate_policy_precheck
law_policy_alignment
financial_statistics_alignment
routing_alignment
data_gaps
required_followups
dma_inputs
```

Auditor는 JB Business Agent의 후보 의견을 그대로 최종 판단으로 사용하지 않는다. 대신 다음을 검증한다.

```text
- 계열사별 후보 의견이 deal_role과 라우팅 결과에 맞는지
- 법령/API 근거가 연결되어 있는지
- 금융통계/FISIS 데이터가 계열사 여력 판단에 적절히 쓰였는지
- source_ref와 sample row가 구분되어 있는지
- sector context가 직접 sample처럼 오해되지 않았는지
- missing specialist summary가 최종 판단에 어떤 영향을 주는지
```

---

### 현재 남은 작업

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

현재 JB Business Agent 자체의 MVP 기능은 상당 부분 안정화되어 있다. 남은 핵심 작업은 다음과 같다.

```text
1. Auditor Step 3 연결
 - affiliate_policy_precheck
 - law_policy_alignment
 - financial_statistics_alignment
 - routing_alignment
 - data_gaps
 - required_followups
 - dma_inputs
 를 명시적으로 읽도록 보강

2. Auditor Step 4 DMA Reconciliation 연결
 - jb_business dma_inputs를 reconciliation 입력으로 반영

3. Chair 보고서 정리
 - Auditor 최종 판단과 JB Business Agent 후보 의견을 구분 표시

4. 다른 Specialist Agent summary 보강
 - tech
 - market
 - finance
 - facility_leasing
 - credit_collateral
 - customer_contract
 - liquidity
 - valuation
 - risk
 - macro

5. JB자산운용 SG002/SG102 no rows 보조 출처 확인
 - FISIS 다른 listNo
 - 금융투자협회
 - DART
 - JB금융지주 공식 보고서
```

---

### 운영 스냅샷

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

이 섹션은 `team-a-JB-main(9).zip` 기준 최신 실행 결과를 반영한다. 기존 1~14번의 설계 원칙, 실행 방식, 후보 라벨 체계, Auditor handoff 원칙은 유지한다. 뒤쪽에 반복되어 있던 과거 현재 구조/현재 구조/현재 구조 부록은 이 섹션부터 최신 상태 기준으로 병합한다.

#### 15.1 최종 정상 판정

최신 실행은 정상이다. `financial_statistics_flow --skip-network`에서 FISIS 단계가 `skipped`로 표시되는 것은 실패가 아니라, 기존 `financial_statistics_results.json`을 재사용하고 Intake와 Agent만 재생성했다는 뜻이다.

| 확인 항목 | 최신 값 | 판정 |
|---|---|---|
| Flow status | `completed` | 정상 |
| FISIS 단계 | `status=skipped`, `network_mode=skipped` | 기존 FISIS 결과 재사용. 실패 아님 |
| Intake status | `BUNDLE_READY` | 정상 |
| Agent status | `PRELIMINARY_POLICY_PRECHECK_READY` | 정상 |
| Agent domain | `domain_label=caution`, `domain_signal=-0.35` | Specialist summary 부족 때문에 보수적 상태 유지 |
| Law API readiness | `law_api_results_found=true` | 정상 |
| FISIS readiness | `financial_statistics_results_found=true` | 정상 |
| Policy reference | `affiliate_policy_reference_loaded=true` | 정상 |
| Law target reference | `law_target_reference_loaded=true` | 정상 |
| Financial statistics target reference | `financial_statistics_target_reference_loaded=true` | 정상 |
| Specialist coverage | `5/10`, `data_coverage=0.5` | 아직 보강 필요 |
| Missing critical count | `14` | P1 required Specialist summary 부족 |

#
|---|---|---|
| Law API client | 반영 완료 | 법령·감독규정 + JB금융지주 공개문서 fallback target 반영 |
| Law target policy | 반영 완료 | 내부통제·지배구조·금융소비자보호·공개공시 target 최신화 |
| FISIS client | 반영 완료 | JB우리캐피탈 direct sample 확장 반영 |
| FISIS network mode | `live_discovery_and_sample_fetch` | 실제 API live 수집 결과 존재 |
| Intake | 반영 완료 | Law/FISIS 결과와 routing/context를 bundle화 |
| Agent schema | 반영 완료 | 계열사별 후보 의견 packet 생성 |
| Recollection Audit | 반영 완료 | P0/FISIS/법령 gap 해소 후 Specialist gap만 남김 |
| Decision boundary | `final_decision_allowed=false` | 최종 판단은 Auditor/Chair 담당 |

#### 15.3 최신 산출물 경로

| 산출물 | 경로 | 역할 |
|---|---|---|
| Law API 결과 | `data/반도체/nepes/jb_business/law_api_results.json` | 법령·감독규정 source_ref와 manual/public disclosure target |
| FISIS 결과 | `data/반도체/nepes/jb_business/financial_statistics_results.json` | 금융업권/계열사 여력 source_ref와 statistics sample |
| Intake bundle | `data/반도체/nepes/jb_business/intake/jb_business_intake_bundle.json` | Deal Role, Router, Law, FISIS, Specialist hints 결합 |
| Intake manifest | `data/반도체/nepes/jb_business/intake/jb_business_intake_manifest.json` | readiness와 upstream path 확인 |
| Policy reference | `data/반도체/nepes/jb_business/intake/jb_business_policy_reference.md` | Law API targets + manual/internal targets 요약 |
| FISIS reference | `data/반도체/nepes/jb_business/intake/jb_business_financial_statistics_reference.md` | FISIS API lookup targets 요약 |
| Agent packet JSON | `data/반도체/nepes/jb_business/jb_business_agent_packet.json` | Auditor Step 3/4 입력 |
| Agent packet MD | `data/반도체/nepes/jb_business/nepes_jb_business_agent_packet.md` | 사람이 읽는 계열사별 후보 의견 |
| Recollection plan | `data/반도체/nepes/jb_business/recollection/jb_business_recollection_plan.json/.md` | 남은 재수집/보강 항목 |

---

### Law API 수집 결과: 현재 구조

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 17.1 수집 상태 요약

| 구분 | 최신 결과 |
|---|---:|
| network mode | `live` |
| API key 저장 | 원문 저장하지 않고 masked OC만 저장 |
| fetched targets | 10건 |
| manual/public disclosure targets | 4건 |
| packet 연결 law/API source_ref | 10건 |

#### 17.2 API fetched targets 10건

| 계열사 | target | api_target | 연결 목적 |
|---|---|---|---|
| 전북은행 | 은행업감독업무시행세칙 제48조 | `admrul` | 기업여신 심사·승인·사후관리 내부시스템 기준 |
| 광주은행 | 은행업감독업무시행세칙 제48조 | `admrul` | 기업여신 심사·승인·사후관리 내부시스템 기준 |
| JB우리캐피탈 | 여신전문금융업감독규정 | `admrul` | 리스자산·자산건전성·거래처 신용상태·경영내용 검토 기준 |
| JB금융지주 | 금융지주회사법 시행령 제11조 | `law` | 자회사 업무지원·그룹 전략·계열사 배분 근거 |
| JB금융지주 | 금융지주회사감독규정 | `admrul` | 자회사등 관리·내부통제·위험관리·그룹 리스크 |
| JB금융지주 | 금융회사의 지배구조에 관한 법률 | `law` | 이사회·준법감시·내부통제기준·위험관리기준 |
| JB금융지주 | 금융회사의 지배구조에 관한 법률 시행령 | `law` | 금융회사 범위·업무집행책임자·내부통제/위험관리 세부 기준 |
| JB금융지주 | 금융회사지배구조감독규정 | `admrul` | 지배구조 내부규범·내부통제기준·위험관리기준·공시 |
| JB금융지주 | 금융소비자 보호에 관한 법률 | `law` | 금융소비자 보호·금융상품판매업자 준수사항·내부통제기준 |
| JB금융지주 | 금융소비자 보호에 관한 감독규정 | `admrul` | 금융소비자 보호 내부통제·영업행위 준수·분쟁 예방 |

#### 17.3 JB금융지주 manual/public disclosure targets 4건

아래 항목은 국가법령정보센터 API로 내려받는 법령 원문이 아니라, JB금융그룹의 공개 공시 문서 또는 내부 정책 문서로 보강해야 하는 reference target이다. 따라서 `fetched_targets`가 아니라 `manual_reference_targets`에 들어가는 것이 정상이다.

| target_id | reference_name | api_target | reference_type | 수집 방법 |
|---|---|---|---|---|
| `jb_financial_group_internal_control_reference` | 내부통제규정 및 그룹 위험관리 기준 | `manual_or_internal_reference` | `internal_control_reference` | 내부 정책 table 또는 공개된 위험관리/내부통제 설명과 연결 |
| `jb_financial_group_governance_report_public_disclosure` | JB금융그룹 지배구조 보고서 | `public_disclosure_reference` | `public_disclosure_governance_report` | JB금융그룹 홈페이지, 경영공시, 지배구조 보고서 PDF |
| `jb_financial_group_esg_environment_social_risk_public_disclosure` | JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준 | `public_disclosure_reference` | `public_disclosure_esg_report` | ESG 보고서, 지속가능경영보고서, 환경·사회 리스크 관리 문서 |
| `jb_financial_group_ir_management_disclosure_reference` | JB금융그룹 IR/경영공시 | `public_disclosure_reference` | `public_disclosure_ir_management` | IR 자료, 경영공시, 사업보고서, 그룹 전략 설명 자료 |

#### 17.4 해석 기준

```text
- 법령/API source_ref는 정책·감독규정 정합성의 근거다.
- manual/public disclosure target은 법령 API로 해결되지 않는 그룹 실제 운영 기준을 확인하기 위한 fallback이다.
- JB금융지주 내부통제·지배구조·금융소비자보호 축은 fetched_targets 7건 + manual_reference_targets 4건으로 보강한다.
- 단, JB Business Agent가 이 근거만으로 최종 승인 또는 부결을 확정하지 않는다.
```

---

### FISIS 수집 결과: 현재 구조

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 18.1 전체 요약

| 구분 | 최신 결과 |
|---|---:|
| FISIS client | 반영 완료 |
| API source | 금융통계정보시스템 FISIS Open API |
| period | `202103~202603`, 최신 확정 분기 정책 |
| network mode | `live_discovery_and_sample_fetch` |
| packet source_ref | 385건 |
| compact sample | 37건 |
| unresolved FISIS gap | 0건 |
| truncation gap | 0건 |
| JB우리캐피탈 direct sample | 6건으로 확장 |

#### 18.2 계열사별 FISIS sample

| 계열사 | financeCd / financeNm | sample 수 | listNo | 해석 |
|---|---|---:|---|---|
| 전북은행 | `0010022 / 전북은행` | 10 | `SA023`, `SA004`, `SA029`, `SA030`, `SA014`, `SA018`, `SA040`, `SA044`, `SA041`, `SA045` | 은행권 재무상태, 손익, 자본적정성, 유동성, 연체율, 고정이하여신, 유형별 대출채권 |
| 광주은행 | `0010019 / 광주은행` | 10 | `SA023`, `SA004`, `SA029`, `SA030`, `SA014`, `SA018`, `SA040`, `SA044`, `SA041`, `SA045` | 전북은행과 동일한 은행권 기업여신 환경 지표 |
| JB우리캐피탈 | `0010267 / 제이비우리캐피탈㈜` | 6 | `ST103`, `ST104`, `ST117`, `ST021`, `ST109`, `ST114` | 비카드여전사 재무상태, 자산건전성, 대출채권, 리스자산, 리스부문 손익 |
| JB자산운용 | `0011974 / 제이비자산운용` | 4 | `SG202`, `SG038`, `SG025`, `SG033` | 자산운용사 재무상태와 업권 안정성 |
| JB금융지주 | `0013406 / JB금융지주` | 7 | `SL003`, `SL004`, `SL008`, `SL026`, `SL009`, `SL006`, `SL007` | 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사별 업권 취급 여력 map |
| JB인베스트먼트 | FISIS 직접 target 없음 | 0 | - | FISIS 직접 수치가 아니라 Tech/IP, Customer Contract, Valuation, Liquidity, Risk 등 Specialist output linkage가 중심 |

#### 18.3 JB우리캐피탈 direct sample 보강 결과

기존에는 JB우리캐피탈 direct sample이 `ST021` 중심으로만 잡혔으나, 현재 구조.5에서는 다음 6개 sample이 모두 직접 조회된다.

| listNo | metric_id | total_count | 활용 목적 |
|---|---|---:|---|
| `ST103` | `non_card_credit_finance_balance_sheet` | 2,480 | 비카드여전/할부금융사 재무상태표 자산 |
| `ST104` | `non_card_credit_finance_balance_sheet` | 1,840 | 비카드여전/할부금융사 재무상태표 부채·자본 |
| `ST117` | `credit_finance_asset_quality` | 140 | 여전업 자산건전성, 여신건전성, 연체채권비율 |
| `ST021` | `credit_finance_loan_lease_operations` | 400 | 대출채권 운용 현황 |
| `ST109` | `credit_finance_loan_lease_operations` | 360 | 리스자산 운용 현황 |
| `ST114` | `credit_finance_loan_lease_operations` | 340 | 리스부문 손익 |

#### 18.4 해결된 FISIS 이슈

```text
- JB자산운용 SG208/SG102/SG002/SG004 empty issue: 최신/관련 표로 해결 또는 legacy 반복 호출 중단
- JB자산운용 SG205 single gap: 관련 최신 표 SG038/SG025/SG033 등으로 resolved 처리
- 전북은행 SA004, 광주은행 SA004, JB자산운용 SG202 truncation: max_rows 6000 및 retry-aware compaction으로 해결
- JB금융지주 L-D/G-P no rows: 공식 미지원 조합으로 반복 재호출하지 않고 notes/fallback 처리
- JB우리캐피탈 direct sample 부족: ST103/ST104/ST117/ST021/ST109/ST114로 보강 완료
```

---

### JB Business Agent packet 해석

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 19.1 Packet 요약

| 항목 | 최신 값 |
|---|---|
| status | `PRELIMINARY_POLICY_PRECHECK_READY` |
| company | `네패스` |
| field | `반도체` |
| primary role | `R2_FACILITY_LEASING_FINANCE` |
| primary affiliate | `JB우리캐피탈` |
| secondary affiliates | `전북은행`, `광주은행` |
| group coordinator | `JB금융지주` |
| deferred affiliates | `JB자산운용`, `JB인베스트먼트` |
| joint review | `true` |
| domain_label | `caution` |
| domain_signal | `-0.35` |
| law/API source_ref | 10건 |
| FISIS source_ref | 385건 |
| FISIS compact sample | 37건 |
| Specialist coverage | 5/10 |
| missing critical count | 14 |

#### 19.2 계열사별 후보 의견

| 계열사 | route_type | candidate_label | 현재 근거 | 남은 보강 |
|---|---|---|---|---|
| 전북은행 | `secondary` | `supplement_request_candidate` | 은행업감독업무시행세칙, 은행권 FISIS 10건, Finance/Macro summary | `credit_collateral`, `customer_contract`, `risk` required |
| 광주은행 | `secondary` | `supplement_request_candidate` | 은행업감독업무시행세칙, 은행권 FISIS 10건, Finance/Macro summary | `credit_collateral`, `customer_contract`, `risk` required |
| JB우리캐피탈 | `primary` | `supplement_request_candidate` | 여신전문금융업감독규정, 여전업 FISIS 6건, Finance/Macro summary | `facility_leasing`, `credit_collateral`, `risk` required, `customer_contract` supporting |
| JB자산운용 | `deferred` | `supplement_request_candidate` | 자산운용 FISIS 4건, Valuation/Market/Macro summary | `liquidity`, `risk` required, active route 아님 |
| JB인베스트먼트 | `deferred` | `supplement_request_candidate` | Tech/Valuation/Market/Macro summary, 전략투자 manual linkage | `customer_contract`, `risk` required, `liquidity` supporting, active route 아님 |
| JB금융지주 | `group_coordinator` | `conditional_candidate` | 금융지주 법령 7건, manual/public disclosure target 4건, FISIS 7건, Macro/Finance/Tech/Valuation/Market summary | `risk` required, `credit_collateral`, `facility_leasing`, `liquidity` supporting |

#### 19.3 DMA 입력 해석

```json
{
 "data_coverage": 0.5,
 "source_authority_score": 1.0,
 "recency_score": 1.0,
 "conflict_count": 0,
 "missing_critical_count": 14
}
```

해석:

```text
- source_authority_score=1.0: Law API와 FISIS source_ref가 공식 출처 기반으로 연결됨.
- recency_score=1.0: 최신 확정 기간 기준의 FISIS/Law data가 반영됨.
- conflict_count=0: JB Business 내부 근거 간 충돌 없음.
- data_coverage=0.5: 10개 Specialist check 중 5개만 존재.
- missing_critical_count=14: P1 required Specialist summary 부족이 남아 있음.
```

---

### Recollection Audit 해석

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 20.1 요약

| 구분 | 최신 결과 |
|---|---:|
| total_items | 25 |
| recollection_needed_count | 19 |
| P0 | 0 |
| P1 | 14 |
| P2 | 5 |
| INFO | 6 |
| missing_specialist_summary | 19 |
| collected_usable | 5 |
| manual_agent_output_linkage | 1 |

#### 20.2 우선순위별 해석

```text
P0: 없음
- 긴급 FISIS missing 없음
- Law/API target 부족 없음
- JB금융지주 내부통제·지배구조·금융소비자보호는 law target + manual/public disclosure target으로 보강 완료

P1: 14건
- required Specialist summary 누락
- Auditor/Chair 전에 우선 재수집 필요

P2: 5건
- supporting Specialist summary 누락
- P1 이후 후속 보강

INFO: 6건
- FISIS collected_usable 5건 + JB인베스트먼트 manual linkage 1건
- 재수집 대상 아님
```

#### 20.3 P1 required missing_specialist_summary 14건

| owner_agent | 건수 | 대상 |
|---|---:|---|
| `risk` | 6 | 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 |
| `credit_collateral` | 3 | 전북은행, 광주은행, JB우리캐피탈 |
| `customer_contract` | 3 | 전북은행, 광주은행, JB인베스트먼트 |
| `facility_leasing` | 1 | JB우리캐피탈 |
| `liquidity` | 1 | JB자산운용 |

#### 20.4 P2 supporting missing_specialist_summary 5건

| owner_agent | 건수 | 대상 |
|---|---:|---|
| `liquidity` | 2 | JB금융지주, JB인베스트먼트 |
| `credit_collateral` | 1 | JB금융지주 |
| `facility_leasing` | 1 | JB금융지주 |
| `customer_contract` | 1 | JB우리캐피탈 |

#### 20.5 공식 재수집 방법

| Agent | 공식 출처 | 수집 항목 |
|---|---|---|
| Risk | DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시 | 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시 |
| Credit & Collateral | DART 사업보고서·분기보고서 주석 | 담보제공자산, 지급보증, 우발부채, 차입약정, 담보권 설정 가능성 |
| Facility & Leasing | DART CAPEX·유형자산·주요사항보고서, 조달청 나라장터/G2B, 회사 IR | CAPEX 계획, 장비 목록, 설비투자 목적, 가격/입찰 proxy, 잔존가치 proxy |
| Customer Contract | DART 사업보고서 주요 고객/수주/매출채권 주석, 단일판매·공급계약 공시, 수주잔고 공시 | 주요 고객, 수주잔고, 공급계약, 매출채권 회수위험 |
| Liquidity | KRX 일별 시세·거래대금·거래량·상장주식수·시가총액, pykrx | 일평균 거래대금, 거래량, 회전율, 시가총액, 변동성, 편입 가능 한도 |

---

### 운영 명령어 모음

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 21.1 전체 Law API 재수집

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

#### 21.2 전체 FISIS 재수집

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

#### 21.3 FISIS 네트워크 호출 없이 Intake/Agent만 재생성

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

#### 21.4 Recollection Audit 재생성

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.recollection_audit `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

#### 21.5 PowerShell QA 스니펫

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText((Resolve-Path $packetPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$packet.status
$packet.key_findings
$packet.dma_inputs
$packet.financial_statistics_alignment."JB우리캐피탈".sample_summaries |
 Select-Object metric_id, list_no, lookup_status, total_count, latest_sample_period
```

```powershell
$lawPath = "data\반도체\nepes\jb_business\law_api_results.json"
$law = [System.IO.File]::ReadAllText((Resolve-Path $lawPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$law.law_api_results.manual_reference_targets |
 Where-Object { $_.affiliate -eq "JB금융지주" } |
 Select-Object target_id, reference_name, api_target, reference_type, article_hint |
 Format-Table -AutoSize
```

---

### JB금융지주 그룹 전략성·기업금융·투자사업 연결성 보강 현재 구조

> 병합 메모: 최신 README에 없는 상세 항목. 현재 실행 구조와 용어에 맞춰 정리했다.

#### 23.1 정상 판정

이전 구조에서는 `group_strategy_client`가 `group_strategy_results.json`을 만들고 Intake가 해당 파일을 찾는 데까지 성공했다. 다만 Agent packet에서는 `alignment_status=not_checked`, `has_usable_source_ref=false`, `JB금융지주: group_strategy_results 없음`으로 남아 있었다. 원인은 `group_strategy_results.json` payload가 Intake bundle 안에서 Agent가 읽는 key path와 맞지 않아 `rules.py`가 실제 결과를 packet으로 넘기지 못한 구조 불일치였다.

현재 구조에서는 이 bridge를 고쳐 다음 상태가 정상 기대값이다.

```text
flow = financial_statistics_api_client -> group_strategy_client -> jb_business_intake -> jb_business_agent

group_strategy_client.status = GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY
jb_business_agent.status = PRELIMINARY_POLICY_PRECHECK_READY

packet.group_strategy_alignment["JB금융지주"].alignment_status = source_ref_available
packet.group_strategy_alignment["JB금융지주"].has_usable_source_ref = true
JB금융지주 그룹 전략성 public disclosure source_ref = 6건
```

실행 결과에서 `group_strategy_client`는 공식 공개자료 매핑 결과를 생성했고, Intake readiness는 `group_strategy_results_found=true`, `group_strategy_target_reference_loaded=true`를 통과했다. Agent packet도 JB금융지주 basis에 그룹 전략성 보강 문장을 추가하고, Key Findings에 `JB금융지주 그룹 전략성 public disclosure source_ref 6건`을 기록한다.

#### 23.2 해결한 기획안 gap

기획안 Step 2에서 `[JB금융지주] 그룹 전략성`은 다음처럼 정의되어 있었다.

- 반도체·딥테크와 미래금융/기업금융/투자사업 연결성
- JB 사업방향/공모전 정의 1:1 매칭
- 기업금융 연결성: 계열사 기준
- 투자사업 연결성: 계열사 기준

현재 구조 기준으로 이 항목은 **JB Business 수집·연결 범위에서는 해결**된 것으로 본다. 다만 JB Business Agent는 최종 승인/투자/편입 판단을 하지 않으므로, 투자사업의 실제 적합성은 Liquidity, Risk, Customer Contract, Valuation, Tech, Market 등 Specialist summary가 들어온 뒤 Auditor가 검증한다.

| 기획안 항목 | 현재 구조 기준 상태 | packet 반영 위치 | 남은 경계 |
|---|---|---|---|
| 그룹 전략성 | 해결 | `group_strategy_alignment.JB금융지주.group_strategy`, `affiliate_policy_precheck.JB금융지주.basis` | 최종 판단은 Auditor/Chair |
| 미래금융/기업금융/투자사업 연결성 | 해결 | `enterprise_finance_linkage`, `investment_business_linkage` | 실제 리스크·유동성·계약 검증은 Specialist |
| JB 사업방향/공모전 정의 1:1 매칭 | 해결 | 공식 IR/공시/사업보고서/지배구조/ESG source_ref 6건 | 원문 상세 인용이 필요하면 후속 보고서에서 원문 page 단위 보강 |
| 기업금융 연결성: 계열사 기준 | 해결 | 전북은행·광주은행·JB우리캐피탈 active route와 연결 | credit/collateral, customer contract, risk summary 필요 |
| 투자사업 연결성: 계열사 기준 | JB Business 기준 해결 | JB자산운용·JB인베스트먼트 deferred route와 연결 | liquidity, risk, customer contract summary 필요 |

#### 23.3 변경된 파일과

```text
src/jb_business_agent/group_strategy_targets.py
src/jb_business_agent/group_strategy_client.py
src/jb_business_agent/financial_statistics_flow.py
src/data_intake/jb_business_intake/runner.py
src/jb_business_agent/rules.py
src/jb_business_agent/schemas.py
src/jb_business_agent/recollection_audit.py
```


```text
group_strategy_client:

group_strategy_targets:

financial_statistics_flow:

jb_business_intake:

rules:
```

#### 23.4 이전 구조와 현재 구조의 차이

| 구분 | 현재 구조 상태 | 현재 구조 상태 |
|---|---|---|
| `group_strategy_results.json` 생성 | 성공 | 성공 |
| Intake readiness | `group_strategy_results_found=true` | 동일 |
| Intake bundle payload | 일부 환경에서 Agent가 읽는 위치에 payload 미포함 | `bundle["group_strategy_results"]`에 실제 payload 포함 |
| `rules.py` 읽기 경로 | key path가 구조와 불일치할 수 있음 | bundle payload -> upstream_files 경로 -> canonical path 순으로 fallback 읽기 |
| Agent packet | `not_checked`, source_ref 0건 가능 | `source_ref_available`, source_ref 6건 |
| data_gaps | `JB금융지주: group_strategy_results 없음` 가능 | 해당 gap 제거 |
| Key Findings | public disclosure source_ref 0건 가능 | public disclosure source_ref 6건 |

#### 23.5 공식 public disclosure source_ref 6건

`group_strategy_targets.py`는 아래 공식 공개문서 target을 사용한다. 이 문서들은 국가법령정보센터 API target이 아니므로 `law_api_results.fetched_targets`가 아니라 `group_strategy_results.collected_targets` 및 Agent packet의 `source_type=jb_group_public_disclosure`로 관리한다.

| target_id | 공식 공개문서 | 활용 목적 |
|---|---|---|
| `jb_group_ir_overview_affiliate_business_direction` | JB금융그룹 Investor Relations / 계열사 사업 방향 | 전북은행·광주은행·JB우리캐피탈·JB자산운용·JB인베스트먼트의 사업 렌즈를 그룹 전략성과 연결 |
| `jb_group_dart_disclosure_business_reports` | JB금융그룹 공시자료 / DART 연계 공시 | 사업보고서, 분기보고서, IR 안내공시, 수시공시를 그룹 전략성 판단의 공식 원천으로 연결 |
| `jb_group_business_report_management_discussion` | JB금융그룹 사업보고서 / 영업보고서 | 사업의 내용, 영업 현황, 내부통제, 재무건전성, 계열사 현황 확인 |
| `jb_group_governance_disclosure_group_coordination` | JB금융그룹 지배구조 공시 | 그룹 관제, 이사회, 위원회, 책무구조, 내부통제, 위험관리 확인 |
| `jb_group_esg_report_responsible_finance` | JB금융그룹 ESG 보고서 | 책임금융, 환경·사회 리스크, 지속가능경영, 비재무 전략 확인 |
| `jb_group_esg_guideline_environment_social_risk` | JB금융그룹 ESG 정책 및 가이드라인 | 기업금융·투자사업·자산운용 후보의 ESG/환경사회 리스크 조건 확인 |

#### 23.6 최신 데이터 흐름 구조

```mermaid
flowchart TD
 subgraph S0[Upstream routing and official data]
 A[0 deal_role_policy_context.json<br/>primary_role=R2_FACILITY_LEASING_FINANCE]
 B[1 jb_affiliate_routing_context.json<br/>primary=JB우리캐피탈<br/>secondary=전북은행/광주은행<br/>group=JB금융지주<br/>deferred=JB자산운용/JB인베스트먼트]
 C[law_api_results.json<br/>Law API 현재 구조<br/>법령/API source_ref 10건]
 D[financial_statistics_results.json<br/>FISIS 현재 구조<br/>source_ref 385건<br/>compact sample 37건]
 end

 subgraph S1[Group strategy mapping]
 E[group_strategy_targets.py<br/>공식 public disclosure target 6건]
 F[group_strategy_client.py<br/>strategy alignment 생성]
 G[group_strategy_results.json<br/>GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY]
 end

 subgraph S2[Intake bundle]
 H[jb_business_intake runner.py<br/>현재 구조 payload included]
 I[jb_business_intake_bundle.json<br/>group_strategy_results_found=true<br/>group_strategy_target_reference_loaded=true]
 end

 subgraph S3[JB Business Agent]
 J[rules.py<br/>현재 구조 bundle bridge]
 K[jb_business_agent_packet.json<br/>PRELIMINARY_POLICY_PRECHECK_READY]
 L[group_strategy_alignment<br/>alignment_status=source_ref_available<br/>has_usable_source_ref=true]
 M[JB금융지주 source_refs<br/>jb_group_public_disclosure 6건]
 end

 subgraph S4[Downstream]
 N[Auditor Step 3<br/>Policy/Affiliate Fit]
 O[DMA Reconciliation<br/>missing_specialist_summary 14 critical]
 P[Chair report<br/>최종 판단 owner]
 end

 A --> F
 B --> F
 C --> F
 D --> F
 E --> F
 F --> G
 G --> H
 A --> H
 B --> H
 C --> H
 D --> H
 H --> I
 I --> J
 J --> K
 K --> L
 K --> M
 L --> N
 M --> N
 N --> O
 O --> P
```

#### 23.7 `group_strategy_results.json` 산출 구조

생성 위치는 다음과 같다.

```text
data/<field>/<company_dir>/jb_business/group_strategy_results.json
data/<field>/<company_dir>/jb_business/group_strategy_results.md
```

핵심 구조는 다음과 같다.

```json
{
 "agent": "jb_business_group_strategy_client",
 "status": "GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY",
 "group_strategy_results": {
 "target_reference": {
 "official_public_disclosure_targets": [
 "JB금융그룹 Investor Relations / 계열사 사업 방향",
 "JB금융그룹 공시자료 / DART 연계 공시",
 "JB금융그룹 사업보고서 / 영업보고서",
 "JB금융그룹 지배구조 공시",
 "JB금융그룹 ESG 보고서",
 "JB금융그룹 ESG 정책 및 가이드라인"
 ],
 "affiliate_strategic_linkage_map": {
 "enterprise_finance_linkage": {
 "affiliates": ["전북은행", "광주은행", "JB우리캐피탈"],
 "connection": "은행 기업여신, 지역·중소기업 금융지원, 설비금융·리스·기업금융"
 },
 "investment_business_linkage": {
 "affiliates": ["JB자산운용", "JB인베스트먼트"],
 "connection": "자산운용 포트폴리오 편입과 전략투자 후보 검토"
 }
 }
 },
 "collected_targets": ["official public disclosure target 6건"],
 "strategy_alignment": {
 "JB금융지주": {
 "alignment_status": "source_ref_available",
 "has_usable_source_ref": true,
 "group_strategy": "반도체·딥테크 딜을 JB금융지주가 group_coordinator로 관제하고, 실행 계열사는 기업금융/설비금융/자산운용/전략투자 렌즈로 배분한다.",
 "enterprise_finance_linkage": {},
 "investment_business_linkage": {}
 }
 }
 }
}
```

#### 23.8 Agent packet 반영 위치

현재 구조이 정상 반영되면 Agent packet에는 아래가 들어간다.

```text
key_findings:
- 법령/API source_ref 10건과 JB금융그룹 공개문서 source_ref 6건을 분리해 정책 정합성 후보 근거로 연결했다.
- 금융통계정보시스템/FISIS source_ref 385건을 업권 여력 후보 근거로 연결했다.
- FISIS statisticsInfoSearch compact sample 37건을 metric snapshot으로 정규화했다.
- JB금융지주 그룹 전략성 public disclosure source_ref 6건을 기업금융/투자사업 연결성 근거로 연결했다.
```

JB금융지주 precheck에는 다음 문장이 들어간다.

```text
basis:
- JB금융지주 그룹 전략성은 JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG public disclosure source_ref와 deal_role·router·FISIS·law 결과를 1:1 매핑해 보강했다.

conditions:
- 기업금융 연결성은 전북은행·광주은행·JB우리캐피탈 active route와 연결하고, 투자사업 연결성은 JB자산운용·JB인베스트먼트 기준으로 보존하되 Liquidity/Risk/Customer Contract summary 확인 후 Auditor가 최종 검증한다.
```

또한 `JB금융지주: group_strategy_results 없음`은 data gap에서 제거되어야 한다.

#### 23.9 실행 방법

그룹 전략성만 단독 생성하려면 다음을 실행한다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.group_strategy_client `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

전체 JB Business packet까지 다시 생성하려면 기존 flow를 실행한다. 현재 구조부터는 `financial_statistics_flow`가 `group_strategy_client`를 자동으로 실행한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --skip-network `
 --json
```

FISIS까지 같이 새로 가져올 때도 group strategy 결과가 자동 생성된다.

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

#### 23.10 확인 명령

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText(
 (Resolve-Path $packetPath),
 [System.Text.Encoding]::UTF8
) | ConvertFrom-Json

$packet.group_strategy_alignment."JB금융지주" |
 Select-Object alignment_status, has_usable_source_ref, group_strategy

$packet.metric_snapshots |
 Where-Object { $_.name -eq "group_strategy_alignment" }

$packet.affiliate_policy_precheck."JB금융지주".source_refs |
 Where-Object { $_.source_type -eq "jb_group_public_disclosure" } |
 Select-Object target_id, reference_name, official_url
```

정상 기대값은 다음과 같다.

```text
alignment_status = source_ref_available
has_usable_source_ref = True
source_type = jb_group_public_disclosure
metric_snapshot name = group_strategy_alignment
JB금융지주 그룹 전략성 public disclosure source_ref = 6건
```

#### 23.11 Recollection Audit 반영

`recollection_audit.py`는 `group_strategy_alignment`를 읽어 JB금융지주 그룹 전략성 source_ref가 packet에 들어갔는지 확인한다.

- `has_usable_source_ref=true`이면 INFO 항목으로 내려간다.
- `group_strategy_results.json`이 없거나 packet 연결이 실패하면 `P2 / official_fallback_required` 또는 data gap으로 남긴다.
- P1/P2 Specialist summary 부족과 혼동하지 않는다.

확인 명령은 다음과 같다.

```powershell
python -m jb_business_agent.recollection_audit `
 --company-dir nepes `
 --company 네패스 `
 --field 반도체 `
 --json
```

정상적으로 닫힌 경우 `recollection_items`에는 다음 성격의 INFO 항목이 들어간다.

```text
JB금융지주 / group_strategy_collected / 그룹 전략성 public disclosure source_ref 6건
```

#### 23.12 현재 남은 작업과 범위 경계

현재 구조로 닫힌 것은 **JB Business 기준 그룹 전략성 수집·연결**이다. 최신 packet 기준으로 여전히 남는 것은 Specialist summary다.

```text
P1 required missing_specialist_summary 14건
P2 supporting missing_specialist_summary 5건
```

특히 JB금융지주는 다음 Specialist summary가 남아 있다.

```text
required:
- risk summary

supporting:
- credit_collateral summary
- facility_leasing summary
- liquidity summary
```

따라서 다음 단계는 JB Business가 아니라 Risk Agent, Credit & Collateral Agent, Facility & Leasing Agent, Liquidity Agent 쪽이다. JB Business Agent는 이 결과를 다시 읽어 packet만 재생성하면 된다.

---

## 계열사 배분 적합도 2차 고도화: 참고논문 기반 Literature Bridge

이번 보강은 기존 `jb_affiliate_router`와 `jb_business_agent`의 구조를 바꾸지 않고, `affiliate_category_fit` 안에 참고논문 기반 `criteria_blueprint`, `paper_to_system_mapping`, `literature_required_followups`를 추가하는 방식이다. 따라서 기존 `routing_score`, `route_type`, `optimal_allocation`은 유지되며, 참고논문은 점수 직접 보정이 아니라 Auditor가 재검증할 체크리스트와 보완질문을 정교화하는 용도로만 사용된다.

### 1. 적용 위치

```text
src/jb_business_agent/affiliate_fit_literature.py
src/jb_business_agent/rules.py
src/jb_business_agent/prompts.py
src/jb_business_agent/runner.py
src/jb_business_agent/README.md
src/jb_affiliate_router/README.md
README.md
```

생성 packet에서는 다음 위치에서 확인한다.

```text
affiliate_category_fit.bank_fit.literature_basis
affiliate_category_fit.capital_fit.literature_basis
affiliate_category_fit.asset_management_fit.literature_basis
affiliate_category_fit.investment_fit.literature_basis
metric_snapshots[name="affiliate_category_fit_literature_bridge"]
```

### 2. 참고논문별 활용 방식

| 적합도 | 참고논문 | 논문에서 연결한 점 | 시스템 활용 |
|---|---|---|---|
| 은행 적합도 | Roy & Shaw, `A multicriteria credit scoring model for SMEs using hybrid BWM and TOPSIS` | SME 여신에서 `credit history`, `cash liquidity`, `repayment period`, `return on capital`, `financial flexibility`, `integrity`가 중요하며 BWM으로 가중치, TOPSIS로 scoring을 수행 | 은행 적합도에서 신용이력, 현금유동성, 상환기간, 재무유연성, 정성 신뢰성 체크를 `criteria_blueprint`로 추가 |
| 은행 적합도 | Gaganis et al., `A multicriteria decision support tool for modelling bank credit ratings` | 신용등급은 단일 crisp 등급보다 uncertainty와 rating category membership을 함께 보는 구조가 필요 | `fit_confidence`, `missing_required_count`, `source_ref_count`를 통해 확정 등급이 아니라 후보 category와 불확실성으로 기록 |
| 은행 적합도 | Angilella & Mazzù, `The Financing of Innovative SMEs: a multicriteria credit rating model` | 혁신 SME는 재무자료가 부족하므로 soft information, qualitative criteria, veto logic이 필요 | 딥테크 기업의 정보 부족을 임의 보정하지 않고 `missing=true`, `required_followups`로 남김 |
| 캐피탈 적합도 | OCC, `Lease Financing` | lease underwriting에서 상환능력, 장비가치, 잔존가치, documentation, control system, credit review가 중요 | CAPEX, 장비목록, 견적, 잔존가치, 회수가능성, 보험/문서화 항목을 캐피탈 적합도 checklist로 추가 |
| 캐피탈 적합도 | EIF, `The importance of leasing for SME finance` | leasing은 SME finance의 대체 financing tool-set이며 정보비대칭과 시장불완전성 보완 수단 | 은행대출이 아니라 설비금융·리스로 취급 가능한지 별도 category로 분리 |
| 캐피탈 적합도 | Westley, `Equipment Leasing and Lending` | equipment finance에서는 damage risk, residual value risk, second-hand market risk가 핵심 | 장비 회수·처분 가능성, 중고시장, downpayment/collateral, insurance를 followup으로 추가 |
| 자산운용 적합도 | Vásquez et al., `AHP–TOPSIS Methodology for Stock Portfolio Investments` | 주식 포트폴리오 의사결정에서 liquidity, risk, profitability를 통합 평가 | Liquidity Agent, Valuation Agent, Risk Agent 결과를 포트폴리오 편입 가능성으로 연결 |
| 자산운용 적합도 | Pisal et al., `Integrated TOPSIS and ARAS... portfolio optimization` | MCDM ranking만으로는 부족하며 Goal Programming/GA로 투자자 제약, 위험허용도, 섹터 선호, allocation constraint를 반영 | ranking과 실제 편입 가능성을 분리하고, 거래대금·편입한도·섹터 편중을 별도 followup으로 기록 |
| 인베스트먼트 적합도 | Bai & Zhao, `Startup Investment Decision Support: Application of Venture Capital Scorecards Using Machine Learning Approaches` | VC scorecard에서 `planning strategy`와 `team management`가 가장 강한 예측 요인으로 제시되고 qualitative criteria가 중요 | JB인베스트먼트 적합도에 팀 실행력, 계획전략, product quality, marketing strategy, investment thesis fit를 추가 |
| 인베스트먼트 적합도 | Kyrylych & Povstenko, `Multi-Criteria Analysis of Startup Investment Alternatives Using the Hierarchy Method` | startup 투자대안은 financial strength, product/service, marketing, organizational, scientific/technical, staff, time, autonomy, information potential 등 12개 block으로 평가하고 AHP consistency ratio/global priority vector를 계산 | 전략투자 후보를 특허/IP만으로 보지 않고 단계투자, reverse repurchase, investor control, 정보품질, time potential까지 분리 |
| 인베스트먼트 적합도 | Seong & Kim, `Critical Factors Affecting Venture Capital Investment Decision on Innovative Startups: A Case of South Korea` | 한국 혁신 스타트업 투자판단에서 entrepreneur 영역이 가장 높고, business suitability와 reliability가 핵심 | 인베스트먼트 적합도에 창업자/팀 신뢰성, 사업 적합성, market size/growth, product value/innovation, finance/cash flow를 추가 |
| 인베스트먼트 적합도 | Bouzahir & ed-Dafali, `Venture Capitalists' Investment Decision Criteria for New Ventures` | VC process는 deal origination, screening, evaluation, structuring, post-investment, exit로 이어지고 team, market, product, profitability, third-party certification이 중요 | third-party certification, external validation, business plan clarity, exit/cash-out potential을 인베스트먼트 followup으로 추가 |

### 3. 인베스트먼트 적합도 2차 보강 로직

`investment_fit`은 기존처럼 JB인베스트먼트의 전략투자 후보 여부를 다루되, 이번 보강 후에는 다음 항목을 별도 체크한다.

| metric_key | 연결 참고논문 | 확인 데이터 | 담당 Agent |
|---|---|---|---|
| `entrepreneur_reliability_and_business_suitability` | Seong & Kim AHP | 사업 적합성, 고객/시장 정의, 대표·팀 신뢰성, 정보공시 투명성 | Tech/IP, Customer Contract, Risk |
| `team_management_and_planning_strategy` | Bai & Zhao VC scorecard/ML | 사업계획 구체성, 양산/PoC/매출 전환 계획, 팀 실행력 | Tech/IP, Customer Contract |
| `product_service_innovation_and_ip_strength` | Kyrylych & Povstenko AHP, Bouzahir & ed-Dafali VC criteria | 특허/IP, 기술 차별성, 제품/서비스 가치, 모방난이도 | Tech/IP |
| `market_size_growth_and_competition` | Seong & Kim AHP, Bouzahir & ed-Dafali VC criteria | 시장규모, 시장성장률, 경쟁강도, 규제 존재, 신시장 창출 가능성 | Market, Customer Contract |
| `financial_strength_runway_and_tranche_condition` | Kyrylych & Povstenko AHP, Seong & Kim AHP | 현금흐름, 런웨이, 투자단계, 기업가치, 단계별 투자조건 | Valuation, Finance |
| `exit_and_cash_out_potential` | Bouzahir & ed-Dafali VC process, Kyrylych & Povstenko AHP | Peer multiple, exit multiple, IPO/M&A 가능성, 희석/오버행, 회수 구조 | Valuation, Risk, Liquidity |
| `third_party_certification_and_information_asymmetry` | Bouzahir & ed-Dafali VC screening | 외부 인증, 정부지원, 전문가 검증, 주요 고객사 검증, 정보 출처 신뢰성 | Risk, Tech/IP, Customer Contract |

### 4. 점수 반영 원칙

참고논문은 다음 용도로만 사용한다.

```text
1. criteria_blueprint 보강
2. literature_required_followups 생성
3. Auditor Step 3/4 checklist 보강
4. Chair 보고서에서 계열사별 적합도 설명 근거 보강
```

참고논문은 다음 용도로 사용하지 않는다.

```text
1. routing_score 직접 가산/감산
2. route_type 직접 변경
3. 최종 승인/조건부 승인/유보·보완요청/부결 확정
4. 실제 투자확정·대출승인·펀드편입 확정 표현
```

### 5. 확인 명령어

```powershell
$packetPath = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet = [System.IO.File]::ReadAllText((Resolve-Path $packetPath), [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$packet.affiliate_category_fit.investment_fit.literature_basis.reference_group
$packet.affiliate_category_fit.investment_fit.criteria_blueprint | Select-Object metric_key, usage
$packet.affiliate_category_fit.investment_fit.paper_to_system_mapping | Select-Object paper_title, method
$packet.metric_snapshots | Where-Object { $_.name -eq "affiliate_category_fit_literature_bridge" }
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

## 12. JB금융지주 그룹 리스크 1차 연결

이번 구조에서는 기획안의 `Step 2. 필요 데이터 정리` 중 JB금융지주 영역의 `그룹 리스크`에서 **평판 리스크**, **규제 리스크**, **재무 리스크**를 모두 연결한다. 재무 리스크는 Finance Agent의 재무 안정성·상환능력·차입금 구조와 Risk Agent의 감사/정정/자금조달/시장조치 사건을 결합한 `group_financial_risk` metric으로 산출한다.

### 12.1 연결 원칙

| 구분 | 입력 | 해석 | 출력 metric |
|---|---|---|---|
| 평판 리스크 | Risk Agent packet | 감사의견, 계속기업, 소송·분쟁·횡령·배임, 제재, 불성실공시, 거래정지/관리종목/투자주의, 정정공시, 내부회계 취약점 이벤트를 그룹 평판 관제 신호로 변환 | `group_reputation_risk` |
| 규제 리스크 | Risk Agent packet + JB Business 법령/API alignment | 제재, 불성실공시, 시장조치, 감사·공시·내부통제 이벤트를 금융지주회사법·감독규정·지배구조·소비자보호·내부통제 기준과 결합 | `group_regulatory_risk` |
| 재무 리스크 | Finance Agent + Risk Agent | Finance의 부채비율·유동비율·OCF Coverage·Net Debt/EBITDA·만기구조·FCF와 Risk의 감사/정정/자금조달/시장조치 event를 결합 | `group_financial_risk` |

### 12.2 생성되는 metric

JB Business Agent packet의 `metric_snapshots`에 다음 항목이 추가된다.

```text
metric_snapshots[].name = group_reputation_risk
metric_snapshots[].name = group_regulatory_risk
metric_snapshots[].name = group_financial_risk
```

`group_reputation_risk`는 다음 Risk Agent metric을 사용한다.

```text
litigation
sanction
unfaithful_disclosure
trading_halt_warning
audit_opinion
going_concern
restatement_correction_events
internal_control_weakness_events
```

`group_regulatory_risk`는 다음 Risk Agent metric과 JB Business의 법령/API·내부통제 source_ref를 결합한다.

```text
sanction
unfaithful_disclosure
trading_halt_warning
audit_opinion
going_concern
restatement_correction_events
internal_control_weakness_events
financing_overhang_events
```

### 12.3 decision boundary

이 연결은 최종 부결·승인 판단이 아니다. JB Business Agent는 다음 값만 생성한다.

| 필드 | 의미 |
|---|---|
| `risk_level` | `neutral`, `watch`, `caution`, `critical`, `insufficient` 중 하나의 1차 신호 |
| `group_signal` | Auditor/DMA에서 참고할 보수적 위험 신호 |
| `candidate_label_effect` | 계열사 후보 판단에 미치는 영향. 최종 label이 아니라 Auditor 검증용 후보 효과 |
| `representative_events` | Risk Agent에서 넘어온 대표 hard/elevated 사건 |
| `required_followups` | Auditor/Chair가 확인해야 할 공식 공시 원문, 진행상태, 내부통제 확인 질문 |

### 12.4 실행 순서

```powershell
python main.py risk --company-dir nepes --company "네패스"
python -m data_intake.jb_business_intake.runner --company-dir nepes --company "네패스" --field 반도체
python main.py jb-business --company-dir nepes --company "네패스"
```

Risk Agent packet이 없으면 JB Business Agent는 그룹 리스크를 임의로 산출하지 않고 `INSUFFICIENT_RISK_PACKET`과 follow-up만 남긴다.

<!-- JB_TAB_OPERATION_UPDATE -->
---

# 보강 운영 기준: JB자산운용 Liquidity/Risk Bridge와 Portfolio Fit

JB Business Agent는 계열사별 정책 적합도만 나열하지 않고, JB자산운용 관점에서 Liquidity Agent와 Risk Agent 결과를 결합해 `asset_management_portfolio_fit`을 생성한다. 이 metric은 최종 편입 확정이 아니라 Auditor/Chair가 사용할 포트폴리오 편입 검토 힌트다.

## 추가 연결 구조

```mermaid
flowchart TD
    L[Liquidity Agent Packet] --> LB[asset_management_liquidity_bridge]
    R[Risk Agent Packet] --> RB[asset_management_risk_bridge]
    LB --> PF[asset_management_portfolio_fit]
    RB --> PF
    PF --> AF[affiliate_category_fit.asset_management_fit]
    PF --> MS[metric_snapshots]
    AF --> AU[Auditor]
    MS --> AU
    AU --> CH[Chair]
```

## 추가되는 packet 필드

| 필드 | 설명 |
|---|---|
| `asset_management_liquidity_bridge` | Liquidity Agent의 domain_label, domain_signal, ADV, capacity, rank, stress, follow-up을 JB자산운용 관점으로 변환 |
| `asset_management_risk_bridge` | Risk Agent의 hard gate, elevated risk, market integrity risk를 JB자산운용 편입 리스크로 변환 |
| `asset_management_portfolio_fit` | Liquidity + Risk 결합 판단. 편입 검토 가능/조건부/유보/부적합 힌트 |
| `affiliate_category_fit.asset_management_fit.liquidity_agent_*` | 자산운용 fit 내부에 Liquidity 연결 상태와 핵심 metric 저장 |
| `affiliate_category_fit.asset_management_fit.risk_agent_*` | 자산운용 fit 내부에 Risk 연결 상태와 핵심 metric 저장 |

## `asset_management_portfolio_fit` 출력 후보

| 값 | 한국어 의미 | 사용 조건 |
|---|---|---|
| `portfolio_fit_positive` | 편입 검토 가능 | Liquidity와 Risk가 모두 양호하고 보완조건이 작음 |
| `portfolio_fit_conditional` | 조건부 편입 검토 | 유동성 또는 리스크가 일부 caution이나 제한 조건으로 관리 가능 |
| `portfolio_fit_defer` | 유보·보완요청 | 정보 부족, Risk source missing, Liquidity critical/caution 조합, 추가 확인 필요 |
| `portfolio_fit_reject` | 편입 부적합 | Risk hard-gate, 명시적 거래정지/관리종목/감사의견 중대 리스크, critical risk가 확인된 경우 |

## hard-gate 보수 규칙

`risk caution`은 곧바로 편입 부적합으로 처리하지 않는다. `reject`는 다음과 같은 명시적 이벤트가 있을 때만 사용한다.

```text
거래정지
관리종목
불성실공시법인 지정
감사의견 비적정/의견거절/한정
계속기업 관련 중요한 불확실성
중대한 소송·제재
횡령·배임
내부회계관리제도 중요한 취약점
hard_gate_count > 0
```

일반적인 `risk caution`은 Liquidity 상태와 결합해 `conditional` 또는 `defer`로 둔다. Risk 원천을 찾지 못하면 `reject`로 추정하지 않고 `defer`로 처리한다.

## 실행 명령

```powershell
$field = ([char]0xBC18).ToString() + ([char]0xB3C4).ToString() + ([char]0xCCB4).ToString()
python main.py jb-business --company-dir nepes --company "네패스" --field $field
python main.py jb-business-all --field $field --allow-failures
```

## 검증 명령

공식 30개만 대상으로 분포를 확인한다.

```powershell
python -X utf8 -c "import csv,json,collections; from pathlib import Path; base=Path('data/반도체'); rows=list(csv.DictReader(open(base/'_sector_common/universe/universe_30_semiconductor_20260514.csv',encoding='utf-8-sig'))); c=collections.Counter(); risk=collections.Counter(); liq=collections.Counter(); missing=[];\nfor r in rows:\n    company=r['company_name']; files=list((base/company/'jb_business').glob('*_jb_business_agent_packet.json'))\n    if not files: missing.append(company); continue\n    p=max(files,key=lambda x:x.stat().st_mtime); d=json.load(open(p,encoding='utf-8')); pf=d.get('asset_management_portfolio_fit',{}); c[pf.get('recommended_action_hint')]+=1; risk[pf.get('risk_agent_domain_label')]+=1; liq[pf.get('liquidity_agent_domain_label')]+=1\nprint('missing=',missing); print('portfolio_fit=',dict(c)); print('risk_label=',dict(risk)); print('liquidity_label=',dict(liq))"
```

정상적인 보정 후에는 `reject`가 hard-gate 중심 소수로 제한되고, 다수는 `conditional` 또는 `defer`로 분포하는 것이 자연스럽다.

<!-- JB_BUSINESS_INTEGRATED_BRIDGE_APPENDIX_START -->
## 운영 보강: JB Business Integrated Bridge

이 보강 섹션은 JB Business Agent가 `Liquidity`, `Risk`, `Customer Contract` 결과를 어떻게 받아 계열사별 preliminary candidate opinion에 반영하는지 정리한다. 기존 JB Business 정책 precheck, 법령 alignment, FISIS, 그룹 전략성 설명은 유지하고, Bridge 연결 흐름만 추가로 설명한다.

### Integrated Bridge 구조도

```mermaid
flowchart TD
    A["JB Business Intake Bundle"] --> JBA["JB Business Agent"]

    L1["Liquidity Agent Packet"] --> LB["liquidity_bridge.py"]
    R1["Risk Agent Packet"] --> RB["risk_bridge.py"]
    C1["Customer Contract Agent Summary/Packet"] --> CB["customer_contract_bridge.py"]

    LB --> JBA
    RB --> JBA
    CB --> JBA

    JBA --> B1["전북은행·광주은행\nbank_fit"]
    JBA --> B2["JB우리캐피탈\ncapital_fit"]
    JBA --> B3["JB자산운용\nasset_management_fit"]
    JBA --> B4["JB인베스트먼트\ninvestment_fit"]
    JBA --> B5["JB금융지주\ngroup allocation"]

    B3 --> PF["portfolio_fit.py\nLiquidity + Risk 결합"]
    JBA --> OUT["jb_business_agent_packet.json\naffiliate_policy_precheck / affiliate_category_fit / metric_snapshots"]
```

### Bridge별 입력·출력

| Bridge | 입력 파일 | 주요 출력 | 계열사 연결 |
|---|---|---|---|
| Liquidity Bridge | `data/반도체/<기업명>/liquidity/liquidity_agent_packet.json` | `liquidity_bridge`, `bridge_candidate_hint`, `asset_management_liquidity_score` | JB자산운용 중심, 지주 리스크 관제 보조 |
| Risk Bridge | `data/반도체/<기업명>/risk/risk_agent_packet.json` | `risk_bridge`, `risk_hard_gate_count`, `risk_elevated_count`, `market_integrity_risk` | 은행·캐피탈·자산운용·투자·지주 전체 |
| Customer Contract Bridge | `data/반도체/<기업명>/customer_contract/customer_contract_agent_summary.json` | `customer_contract_bridge`, `bank_customer_contract_status`, `investment_customer_contract_status` | 전북은행·광주은행·JB인베스트먼트·JB금융지주, 캐피탈 상환재원 보조 |
| Portfolio Fit | Liquidity Bridge + Risk Bridge | `portfolio_fit_hint`, `portfolio_fit_score`, `portfolio_fit_signal` | JB자산운용 편입 적합도 |

### Customer Contract Bridge 반영 위치

Customer Contract Bridge가 ready이면 JB Business payload에는 다음이 들어가야 한다.

```text
customer_contract_bridge
group_customer_contract_bridge
affiliate_category_fit.bank_fit.customer_contract_bridge
affiliate_category_fit.investment_fit.customer_contract_bridge
metric_snapshots[name="customer_contract_bridge"]
```

계열사별 의미는 다음과 같다.

| 계열사 | 해석 |
|---|---|
| 전북은행·광주은행 | 주요 고객, 수주, 공급계약, 매출채권 회수가능성, 대손위험을 상환재원 보조근거로 사용 |
| JB우리캐피탈 | 설비금융 상환재원과 CAPEX 회수 가능성의 보조자료로 사용 |
| JB인베스트먼트 | 고객 채택, 반복발주, 매출 전환 근거, 공급계약 신호를 사업화 proof로 사용 |
| JB금융지주 | 계열사 배분, 그룹 리스크, 공동검토 구조의 보조 신호로 사용 |

### data_gaps 정리 원칙

Bridge가 ready인데도 `customer_contract summary 없음` 문구가 남으면 payload 정합성이 떨어진다. 따라서 Customer Contract Bridge 적용 후에는 다음 정리를 수행한다.

```text
if customer_contract_bridge.status == "ready":
    data_gaps에서 customer_contract summary 없음 제거
    missing_agent_checks에서 customer_contract 제거
    available_agent_checks에 customer_contract 추가
    JB우리캐피탈처럼 supporting agent로만 쓰는 경우도 supporting_connected로 취급
```

이 정리 후에도 `credit_collateral`, `facility_leasing` 같은 다른 Agent 누락은 그대로 남겨야 한다. Customer Contract가 연결됐다고 해서 담보·보증·설비자료가 자동으로 보완되는 것은 아니기 때문이다.

### 현재 전체 실행 요약

| 항목 | 값 |
|---|---:|
| 실행 대상 | 30개 기업 |
| 성공 | 30 |
| 오류 | 0 |
| liquidity bridge | 30개 ready |
| risk bridge | 30개 ready |
| customer contract bridge | 30개 ready |
| bank customer contract status | 30개 ready |
| investment customer contract status | 30개 ready |
| portfolio fit | 조건부 검토 / 유보·보완요청 / 부적합으로 분리 |

### Universe summary에서 확인할 컬럼

```text
liquidity_label
liquidity_signal
risk_bridge_status
risk_hard_gate_count
risk_elevated_count
risk_label
risk_signal
customer_contract_bridge_status
customer_contract_label
customer_contract_signal
customer_contract_bank_hint
customer_contract_investment_hint
customer_contract_supply_count
customer_contract_receivable_status
customer_contract_bad_debt_status
bank_customer_contract_status
investment_customer_contract_status
portfolio_fit_status
portfolio_fit_hint
portfolio_fit_score
market_integrity_risk
trading_halt_or_management_issue
```

### 실행·검증 명령

```powershell
python main.py jb-business --company-dir nepes --company "네패스"
python main.py jb-business-all --allow-failures

Get-Content "data\반도체\_sector_common\jb_business\jb_business_liquidity_bridge_universe_summary.json" -Encoding UTF8
Select-String -Path "data\반도체\*\jb_business\*_jb_business_agent_packet.json" -Pattern "customer_contract' summary 없음"
```

`Select-String` 결과가 비어 있으면 Customer Contract Bridge 정합성 정리는 완료된 것이다.

### 소스 정합성 점검

README와 산출물은 Bridge 연결 흐름을 기준으로 설명한다. 로컬 소스가 아직 이전 상태라면 다음 파일이 존재하는지 먼저 확인한다.

```powershell
Test-Path .\src\jb_business_agent\customer_contract_bridge.py
Select-String .\src\jb_business_agent\runner.py -Pattern "customer_contract_bridge"
Select-String .\src\customer_contract_agent\runner.py -Pattern "READY_WITH_CUSTOMER_CONTRACT_INTAKE"
```

위 항목이 비어 있으면 README와 산출물은 최신 흐름을 설명하지만 소스 파일은 아직 동기화되지 않은 상태이므로, Customer Contract Agent/Bridge 패치를 먼저 반영해야 한다.
<!-- JB_BUSINESS_INTEGRATED_BRIDGE_APPENDIX_END -->

## Market Bridge 연결

`src/jb_business_agent/market_bridge.py`는 이미 생성된 Market Agent 결과를 재수집 없이 읽어 JB Business packet에 연결한다. 이 bridge는 시장 반응·상대 모멘텀·SOX 민감도·lead-lag·과열/소외 proxy를 계열사 적합도에 전달하는 후처리 레이어이며, 최종 의사결정이나 투자추천을 수행하지 않는다.

### 입력

- `data/반도체/<기업명>/market/market_agent_summary.json`
- `data/반도체/<기업명>/market/market_agent_packet.json`

### 연결 위치

- `affiliate_category_fit.asset_management_fit.market_bridge`
- `affiliate_category_fit.investment_fit.market_bridge`
- `affiliate_category_fit.group_holding_fit.market_bridge`
- `metric_snapshots`의 `market_bridge`
- `dma_inputs.specialist_bridge_inputs.market`

### 계열사별 사용 범위

- JB자산운용: 시장 반응, peer/SOX 상대모멘텀, 시장 민감도, 과열·소외 후보를 포트폴리오 검토 보조 신호로 사용한다.
- JB인베스트먼트: 시장성, exit 환경, 섹터 동조화를 벤처·전략투자 보조 신호로 사용한다.
- JB금융지주: 반도체 시장국면과 업종 exposure를 그룹 배분 보조 신호로 사용한다.
- 전북은행·광주은행·JB우리캐피탈: 업황과 시장 반응 risk note로만 사용한다.

### 실행

```powershell
python main.py jb-business --company-dir nepes --company "네패스" --field $field
python main.py jb-business-all --field $field --allow-failures
```

정상 연결 시 JB Business packet에 `market_bridge.status=ready`, `affiliate_category_fit.asset_management_fit.market_bridge`, `affiliate_category_fit.investment_fit.market_bridge`, `affiliate_category_fit.group_holding_fit.market_bridge`, `metric_snapshots[name=market_bridge]`가 생성된다.


### Market Bridge metric fallback 보정

Market Bridge는 `market_agent_summary.json`을 우선 읽되, summary에 세부 시장 metric이 없을 수 있으므로 다음 순서로 보정한다.

```text
market_agent_summary.json
→ market_agent_packet.json
→ market/intake/market_normalized.json
```

따라서 JB Business packet의 `market_bridge.key_metrics`에는 아래 항목이 누락되지 않도록 채워진다.

```text
return_3m
return_3m_pct_display
relative_return_vs_peer_3m
relative_return_vs_sox_3m
peer_rank_return_3m
beta_semiconductor_peer_252d
correlation_semiconductor_peer_252d
beta_sox_252d
correlation_sox_252d
attention_source_status
search_interest_status
overheating_warning_flag
neglected_stock_flag
data_coverage
```

정상 확인 예시는 다음과 같다.

```powershell
Select-String -Path "data\반도체\네패스\jb_business\nepes_jb_business_agent_packet.json" -Pattern "3M return=None|peer-relative=None|SOX-relative=None"
```

위 검색 결과가 비어 있으면 Market Bridge의 세부 metric fallback 보정이 정상 반영된 것이다.


## Macro Bridge 연계 (2026-06-10)

`src/jb_business_agent/macro_bridge.py`는 이미 생성된 Macro Agent packet을 읽어 JB Business packet에 `macro_bridge`와 `group_macro_bridge`를 추가한다. 이 bridge는 금리·환율·유동성·신용스프레드·반도체 경기 사이클·TAM/SAM/SOM 시장성 신호를 계열사별 보조 근거로 전달한다.

- 전북은행/광주은행: 금리·스프레드·환율 환경을 여신 조건 보조 신호로 사용
- JB우리캐피탈: 금리·설비투자 사이클·장비 업황을 설비금융/리스 보조 신호로 사용
- JB자산운용: 위험선호·유동성·반도체 업황을 포트폴리오 편입조건 보조 신호로 사용
- JB인베스트먼트: TAM/SAM/SOM, SOM 모멘텀, 업황 회복/둔화를 시장성·회수가능성 보조 신호로 사용
- JB금융지주: 그룹 배분과 공동검토 필요성 판단의 외부환경 보조 신호로 사용

Macro Bridge는 최종 승인/부결을 만들지 않는다. `not_final_decision=true`, `final_decision_owner=Auditor Step 3~4 and Chair`를 유지한다.
