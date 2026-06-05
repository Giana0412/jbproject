# JB Business Agent

`jb_business_agent`는 JB금융그룹 공모전 프로젝트의 **JB Business Agent** 모듈이다. 이 Agent는 딥테크 기업 후보를 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 관점에서 검토할 때 필요한 **계열사별 정책 기준, 법령·감독규정 정합성, 금융업권 데이터, 라우팅 결과, 다른 Specialist Agent 요약**을 결합해 Auditor에게 넘길 후보 의견을 만든다.

중요한 경계는 명확하다. JB Business Agent는 최종 승인, 조건부 승인, 유보·보완요청, 부결을 확정하지 않는다. 최종 판단은 Auditor와 Chair가 담당한다. 이 모듈은 계열사별 preliminary candidate opinion과 data gap, follow-up, DMA 입력값을 만드는 역할만 수행한다.

---

## 1. 파이프라인 내 위치

현재 전체 흐름은 다음 구조를 기준으로 한다.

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

`jb_business_agent`는 위 흐름에서 **JB Business Intake bundle**을 읽고 계열사별 후보 의견을 생성한다.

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
  README.md
```

각 파일의 역할은 다음과 같다.

| 파일 | 역할 |
|---|---|
| `affiliate_policy.py` | 계열사별 후보 판단 기준을 구조화한다. 전북은행/광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 기준을 포함한다. |
| `law_targets.py` | 법률 API로 조회할 target을 정의한다. 법령 원문 저장 파일이 아니라 조회 계획 파일이다. |
| `law_api_client.py` | `LAW_OPEN_API_OC` 환경변수로 국가법령정보 API를 호출하고 `law_api_results.json`을 만든다. |
| `financial_statistics_targets.py` | FISIS에서 수집할 금융통계 target과 direct sample / sector context 정책을 정의한다. |
| `financial_statistics_api_client.py` | `FISIS_API_KEY` 환경변수로 금융통계정보시스템 API를 호출하고 `financial_statistics_results.json`을 만든다. |
| `financial_statistics_flow.py` | 금융통계 API 호출 -> JB금융지주 그룹 전략성 매핑 -> JB Business Intake 재생성 -> JB Business Agent 재실행을 순차 자동 실행한다. |
| `group_strategy_targets.py` | JB금융지주의 그룹 전략성, 기업금융 연결성, 투자사업 연결성, JB 사업방향/공모전 정의 1:1 매칭에 필요한 공식 public disclosure target을 정의한다. |
| `group_strategy_client.py` | JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG 공개자료 target을 deal_role, router, Law API, FISIS 결과와 묶어 `group_strategy_results.json`을 만든다. |
| `schemas.py` | JB Business Agent packet schema와 decision boundary를 고정한다. |
| `rules.py` | Intake bundle을 읽어 계열사별 preliminary candidate opinion, metric snapshot, data gap, DMA input을 만든다. |
| `runner.py` | 실제 agent packet JSON/MD를 생성하는 CLI runner다. |
| `prompts.py` | 팀 공통 프롬프트 체계와 연결되는 JB Business Agent prompt block을 관리한다. |

---

## 3. 환경변수 설정

### 3.1 국가법령정보 API

```powershell
$env:LAW_OPEN_API_OC = "발급받은_국가법령정보_API_OC"
```

이 값은 `law_api_client.py`에서 사용한다. 출력 JSON에는 실제 키를 저장하지 않고 마스킹된 값만 남긴다.

### 3.2 금융통계정보시스템 FISIS API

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

## 4. 실행 명령어

### 4.1 JB Business Agent 단독 실행

이미 `jb_business_intake_bundle.json`이 생성되어 있다면 다음 명령어로 JB Business Agent packet만 다시 만들 수 있다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"

python -m jb_business_agent.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

생성 파일은 다음 위치에 저장된다.

```text
data/반도체/nepes/jb_business/nepes_jb_business_agent_packet.json
data/반도체/nepes/jb_business/nepes_jb_business_agent_packet.md
data/반도체/nepes/jb_business/jb_business_agent_packet.json
```

`jb_business_agent_packet.json`은 latest pointer 역할을 한다.

---

### 4.2 금융통계 API + Intake + Agent 자동 실행

금융통계정보시스템 데이터를 새로 수집하고, Intake bundle과 JB Business Agent packet까지 한 번에 갱신하려면 다음 명령어를 사용한다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"
$env:FISIS_API_KEY = "발급받은_금융통계정보시스템_API_KEY"

python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --fetch-statistics `
  --json
```

이 명령어는 내부적으로 다음 순서로 실행된다.

```text
1. financial_statistics_api_client
   -> data/반도체/nepes/jb_business/financial_statistics_results.json 생성 또는 갱신

2. data_intake.jb_business_intake.runner
   -> data/반도체/nepes/jb_business/intake/jb_business_intake_bundle.json 생성 또는 갱신

3. jb_business_agent.runner
   -> data/반도체/nepes/jb_business/nepes_jb_business_agent_packet.json 생성 또는 갱신
```

---

### 4.3 금융통계 metadata만 확인하는 dry-run

실제 API 호출 없이 query plan만 확인하려면 다음 명령어를 사용한다.

```powershell
python -m jb_business_agent.financial_statistics_api_client `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --dry-run
```

---

### 4.4 금융통계 discovery만 실행

통계표 목록과 회사 코드 탐색만 수행하고 sample 원자료까지 가져오지 않으려면 `--fetch-statistics`를 생략한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

이 경우 `network_mode`는 `live_discovery_only`가 된다.

---

### 4.5 금융통계 원자료 sample까지 실행

통계표 목록뿐 아니라 `statisticsInfoSearch` 원자료 sample까지 가져오려면 `--fetch-statistics`를 붙인다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --fetch-statistics `
  --json
```

이 경우 `network_mode`는 `live_discovery_and_sample_fetch`가 된다.

---

## 5. 금융통계 기간 정책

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

## 6. FISIS 기준 수집 정책

`financial_statistics_api_client.py` 에서는 계열사명 기반 financeCd 선택과 sector context 분리를 적용한다.

### 6.1 공통 원칙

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

## 7. 계열사별 FISIS 수집·해석 정책

### 7.1 전북은행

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

### 7.2 광주은행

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

### 7.3 JB우리캐피탈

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

### 7.4 JB자산운용

| 항목 | 내용 |
|---|---|
| 역할 코드 | `R3_ASSET_MANAGEMENT_PORTFOLIO_FIT` |
| business lens | 자산운용 포트폴리오 편입 |
| FISIS partDiv | `G` 자산운용사 |
| direct sample | 가능 |
| selected financeCd | `0011974` |
| selected financeNm | `제이비자산운용` |
| sample policy | `affiliate_direct_only_for_G_asset_management` |

v1.3 이전에는 JB자산운용이 FISIS에서 직접 매칭되지 않아 `source_ref only` 상태였으나, 다음 후보명을 확장해 직접 매칭을 성공시켰다.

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

### 7.5 JB인베스트먼트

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

### 7.6 JB금융지주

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

## 8. 출력 packet 구조

`jb_business_agent.runner`는 다음 구조의 packet을 생성한다.

```json
{
  "agent": "jb_business",
  "agent_display_name": "JB Business Agent",
  "final_decision_allowed": false,
  "affiliate_policy_precheck": [],
  "law_policy_alignment": {},
  "financial_statistics_alignment": {},
  "routing_alignment": {},
  "metric_snapshots": [],
  "data_gaps": [],
  "required_followups": [],
  "dma_inputs": [],
  "auditor_step3_handoff": {}
}
```

핵심 필드는 다음과 같다.

| 필드 | 설명 |
|---|---|
| `affiliate_policy_precheck` | 계열사별 후보 라벨과 근거 요약 |
| `law_policy_alignment` | 국가법령정보 API 및 manual/internal reference 기반 정책 정합성 |
| `financial_statistics_alignment` | FISIS 수집 결과와 계열사별 업권 여력 정합성 |
| `routing_alignment` | deal_role 및 jb_affiliate_router 결과와의 정합성 |
| `metric_snapshots` | 법령, 금융통계, routing, agent coverage 등 metric snapshot |
| `data_gaps` | 아직 부족한 데이터, 공식 API no rows, missing specialist summary |
| `required_followups` | Auditor 또는 후속 Agent가 요청해야 할 보완자료 |
| `dma_inputs` | Auditor Step 4 DMA Reconciliation에서 사용할 입력값 |

---

## 9. 후보 라벨 체계

JB Business Agent는 최종 판단을 확정하지 않고 아래 후보 라벨만 생성한다.

| 라벨 | 의미 |
|---|---|
| `approve_candidate` | 승인 후보 |
| `conditional_candidate` | 조건부 승인 후보 |
| `supplement_request_candidate` | 유보·보완요청 후보 |
| `reject_candidate` | 부결 후보 |

이 라벨은 Auditor에게 넘기는 예비 의견이다. 최종 판단 표현인 “승인”, “조건부 승인”, “유보·보완요청”, “부결”은 Auditor/Chair 단계에서만 확정된다.

---

## 10. data gap 해석 기준

### 10.1 진짜 미수집 또는 보완 필요

아래는 후속 수집 또는 Specialist Agent 결과 보완이 필요하다.

```text
- required agent summary 없음
- supporting agent summary 없음
- 공식 API에서 직접 financeCd를 찾지 못함
- 공식 API source_ref도 없음
- 법령/API target이 조회 실패
```

### 10.2 정상적인 sector context

아래는 결함이 아니라 의도된 설계다.

```text
JB우리캐피탈 K/N/C:
- 직접 sample이 아니라 여전업권 환경 source_ref로 사용

JB금융지주 A/K/G:
- 직접 sample이 아니라 계열사 취급 여력 map source_ref로 사용

JB인베스트먼트:
- FISIS 직접 target 없음
- Tech, Customer Contract, Valuation, Liquidity, Risk Agent와 공식 공시로 연결
```

### 10.3 공식 API sample no rows

아래는 “공식 API에서 source_ref 또는 financeCd는 찾았지만 해당 listNo의 원자료 row가 비어 있음”으로 해석한다.

```text
JB자산운용 SG002 sample no rows
JB자산운용 SG102 sample no rows
```

이 경우 우선순위는 다음과 같다.

```text
1. 다른 FISIS listNo로 대체 가능한지 확인
2. 금융투자협회, DART, JB금융지주 사업보고서 등 공식 보조 출처 확인
3. 그래도 없으면 Auditor Step 3에 공식 API no rows로 전달
```

---

## 11. Auditor Step 3 handoff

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

## 12. QA 체크리스트

실행 후 다음 항목을 확인한다.

```text
[기본]
□ agent = jb_business
□ agent_display_name = JB Business Agent
□ final_decision_allowed = false
□ auditor_final_decision_owner = true
□ chair_final_report_owner = true

[경로]
□ 출력 경로가 data/<field>/<company_dir>/... 기준인지
□ company 표시명 폴더가 출력 기준으로 쓰이지 않는지
□ 기존 표시명 폴더는 fallback 읽기용으로만 쓰이는지

[FISIS]
□ period.startBaseMm = 202103
□ period_scope = 2021_to_latest_available
□ network_mode = live_discovery_and_sample_fetch 또는 live_discovery_only
□ FISIS_API_KEY가 마스킹되어 저장되는지

[financeCd]
□ 전북은행 financeCd=0010022
□ 광주은행 financeCd=0010019
□ JB우리캐피탈 financeCd=0010267
□ JB자산운용 financeCd=0011974
□ JB금융지주 financeCd=0013406
□ 잘못된 과거 코드 0010239, 0020349, 0011328이 새 packet에 남아 있지 않은지

[sector context]
□ JB우리캐피탈 direct_sample_part_divs = ["T"]
□ JB우리캐피탈 sector_context_part_divs = ["K", "N", "C"]
□ JB금융지주 direct_sample_part_divs = ["L"]
□ JB금융지주 sector_context_part_divs에 A/K/G가 source_ref context로 남는지

[Auditor handoff]
□ affiliate_policy_precheck가 계열사별로 생성되는지
□ law_policy_alignment가 생성되는지
□ financial_statistics_alignment가 생성되는지
□ routing_alignment가 active/deferred 후보를 구분하는지
□ data_gaps에 jb_business 자기 자신이 missing으로 들어가지 않는지
□ dma_inputs가 Auditor Step 4에 넘길 수 있는 구조인지
```

---

## 13. 현재 남은 작업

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

## 14. 개발 원칙

```text
- Agent 이름은 항상 JB Business Agent로 쓴다.
- Agent 이름에 Fit을 붙이지 않는다.
- 최종 판단은 하지 않는다.
- source_ref와 sample row를 구분한다.
- direct sample과 sector context를 구분한다.
- company_dir 기준 경로를 출력 기준으로 사용한다.
- API key는 절대 원문 저장하지 않는다.
- 공식 API에서 없는 데이터는 억지로 생성하지 않는다.
- missing data는 data_gaps와 required_followups로 넘긴다.
```

---

---

## 15. 최종 운영 스냅샷: 2026-06-06 00:00 기준

이 섹션은 `team-a-JB-main(9).zip` 기준 최신 실행 결과를 반영한다. 기존 1~14번의 설계 원칙, 실행 방식, 후보 라벨 체계, Auditor handoff 원칙은 유지한다. 뒤쪽에 반복되어 있던 과거 v1.4.3/v1.4.4/v1.4.5 부록은 이 섹션부터 최신 상태 기준으로 병합한다.

### 15.1 최종 정상 판정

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

### 15.2 최신 버전 스냅샷

| 영역 | 최신 버전/상태 | 의미 |
|---|---|---|
| Law API client | `jb_business_law_api_client_v1.3.1_internal_control_public_disclosure_targets` | 법령·감독규정 + JB금융지주 공개문서 fallback target 반영 |
| Law target policy | `jb_business_law_targets_v1.3.1_internal_control_governance_consumer_protection_public_disclosure` | 내부통제·지배구조·금융소비자보호·공개공시 target 최신화 |
| FISIS client | `jb_business_financial_statistics_api_client_v1.4.5_jb_capital_direct_sample_expansion` | JB우리캐피탈 direct sample 확장 반영 |
| FISIS network mode | `live_discovery_and_sample_fetch` | 실제 API live 수집 결과 존재 |
| Intake | `jb_business_intake_bundle_v1.3_financial_statistics_results` | Law/FISIS 결과와 routing/context를 bundle화 |
| Agent schema | `jb_business_agent_schema_v1.0` | 계열사별 후보 의견 packet 생성 |
| Recollection Audit | `jb_business_recollection_audit_v1.1.3_law_target_aware_internal_control` | P0/FISIS/법령 gap 해소 후 Specialist gap만 남김 |
| Decision boundary | `final_decision_allowed=false` | 최종 판단은 Auditor/Chair 담당 |

### 15.3 최신 산출물 경로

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

## 16. 전체 데이터 흐름 구조

### 16.1 End-to-End 흐름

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

### 16.2 법령/API와 공개문서 fallback 흐름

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

### 16.3 FISIS direct sample 흐름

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

---

## 17. 최신 Law API 수집 결과: v1.3.1

### 17.1 수집 상태 요약

| 구분 | 최신 결과 |
|---|---:|
| `law_api_client_version` | `jb_business_law_api_client_v1.3.1_internal_control_public_disclosure_targets` |
| `law_target_version` | `jb_business_law_targets_v1.3.1_internal_control_governance_consumer_protection_public_disclosure` |
| network mode | `live` |
| API key 저장 | 원문 저장하지 않고 masked OC만 저장 |
| fetched targets | 10건 |
| manual/public disclosure targets | 4건 |
| packet 연결 law/API source_ref | 10건 |

### 17.2 API fetched targets 10건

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

### 17.3 JB금융지주 manual/public disclosure targets 4건

아래 항목은 국가법령정보센터 API로 내려받는 법령 원문이 아니라, JB금융그룹의 공개 공시 문서 또는 내부 정책 문서로 보강해야 하는 reference target이다. 따라서 `fetched_targets`가 아니라 `manual_reference_targets`에 들어가는 것이 정상이다.

| target_id | reference_name | api_target | reference_type | 수집 방법 |
|---|---|---|---|---|
| `jb_financial_group_internal_control_reference` | 내부통제규정 및 그룹 위험관리 기준 | `manual_or_internal_reference` | `internal_control_reference` | 내부 정책 table 또는 공개된 위험관리/내부통제 설명과 연결 |
| `jb_financial_group_governance_report_public_disclosure` | JB금융그룹 지배구조 보고서 | `public_disclosure_reference` | `public_disclosure_governance_report` | JB금융그룹 홈페이지, 경영공시, 지배구조 보고서 PDF |
| `jb_financial_group_esg_environment_social_risk_public_disclosure` | JB금융그룹 ESG 보고서 및 환경·사회 리스크 관리 기준 | `public_disclosure_reference` | `public_disclosure_esg_report` | ESG 보고서, 지속가능경영보고서, 환경·사회 리스크 관리 문서 |
| `jb_financial_group_ir_management_disclosure_reference` | JB금융그룹 IR/경영공시 | `public_disclosure_reference` | `public_disclosure_ir_management` | IR 자료, 경영공시, 사업보고서, 그룹 전략 설명 자료 |

### 17.4 해석 기준

```text
- 법령/API source_ref는 정책·감독규정 정합성의 근거다.
- manual/public disclosure target은 법령 API로 해결되지 않는 그룹 실제 운영 기준을 확인하기 위한 fallback이다.
- JB금융지주 내부통제·지배구조·금융소비자보호 축은 fetched_targets 7건 + manual_reference_targets 4건으로 보강한다.
- 단, JB Business Agent가 이 근거만으로 최종 승인 또는 부결을 확정하지 않는다.
```

---

## 18. 최신 FISIS 수집 결과: v1.4.5

### 18.1 전체 요약

| 구분 | 최신 결과 |
|---|---:|
| FISIS client | `jb_business_financial_statistics_api_client_v1.4.5_jb_capital_direct_sample_expansion` |
| API source | 금융통계정보시스템 FISIS Open API |
| period | `202103~202603`, 최신 확정 분기 정책 |
| network mode | `live_discovery_and_sample_fetch` |
| packet source_ref | 385건 |
| compact sample | 37건 |
| unresolved FISIS gap | 0건 |
| truncation gap | 0건 |
| JB우리캐피탈 direct sample | 6건으로 확장 |

### 18.2 계열사별 FISIS sample

| 계열사 | financeCd / financeNm | sample 수 | listNo | 해석 |
|---|---|---:|---|---|
| 전북은행 | `0010022 / 전북은행` | 10 | `SA023`, `SA004`, `SA029`, `SA030`, `SA014`, `SA018`, `SA040`, `SA044`, `SA041`, `SA045` | 은행권 재무상태, 손익, 자본적정성, 유동성, 연체율, 고정이하여신, 유형별 대출채권 |
| 광주은행 | `0010019 / 광주은행` | 10 | `SA023`, `SA004`, `SA029`, `SA030`, `SA014`, `SA018`, `SA040`, `SA044`, `SA041`, `SA045` | 전북은행과 동일한 은행권 기업여신 환경 지표 |
| JB우리캐피탈 | `0010267 / 제이비우리캐피탈㈜` | 6 | `ST103`, `ST104`, `ST117`, `ST021`, `ST109`, `ST114` | 비카드여전사 재무상태, 자산건전성, 대출채권, 리스자산, 리스부문 손익 |
| JB자산운용 | `0011974 / 제이비자산운용` | 4 | `SG202`, `SG038`, `SG025`, `SG033` | 자산운용사 재무상태와 업권 안정성 |
| JB금융지주 | `0013406 / JB금융지주` | 7 | `SL003`, `SL004`, `SL008`, `SL026`, `SL009`, `SL006`, `SL007` | 그룹 자산 규모, 자본 구조, 연결 안정성, 계열사별 업권 취급 여력 map |
| JB인베스트먼트 | FISIS 직접 target 없음 | 0 | - | FISIS 직접 수치가 아니라 Tech/IP, Customer Contract, Valuation, Liquidity, Risk 등 Specialist output linkage가 중심 |

### 18.3 JB우리캐피탈 direct sample 보강 결과

기존에는 JB우리캐피탈 direct sample이 `ST021` 중심으로만 잡혔으나, v1.4.5에서는 다음 6개 sample이 모두 직접 조회된다.

| listNo | metric_id | total_count | 활용 목적 |
|---|---|---:|---|
| `ST103` | `non_card_credit_finance_balance_sheet` | 2,480 | 비카드여전/할부금융사 재무상태표 자산 |
| `ST104` | `non_card_credit_finance_balance_sheet` | 1,840 | 비카드여전/할부금융사 재무상태표 부채·자본 |
| `ST117` | `credit_finance_asset_quality` | 140 | 여전업 자산건전성, 여신건전성, 연체채권비율 |
| `ST021` | `credit_finance_loan_lease_operations` | 400 | 대출채권 운용 현황 |
| `ST109` | `credit_finance_loan_lease_operations` | 360 | 리스자산 운용 현황 |
| `ST114` | `credit_finance_loan_lease_operations` | 340 | 리스부문 손익 |

### 18.4 해결된 FISIS 이슈

```text
- JB자산운용 SG208/SG102/SG002/SG004 empty issue: 최신/관련 표로 해결 또는 legacy 반복 호출 중단
- JB자산운용 SG205 single gap: 관련 최신 표 SG038/SG025/SG033 등으로 resolved 처리
- 전북은행 SA004, 광주은행 SA004, JB자산운용 SG202 truncation: max_rows 6000 및 retry-aware compaction으로 해결
- JB금융지주 L-D/G-P no rows: 공식 미지원 조합으로 반복 재호출하지 않고 notes/fallback 처리
- JB우리캐피탈 direct sample 부족: ST103/ST104/ST117/ST021/ST109/ST114로 보강 완료
```

---

## 19. 최신 JB Business Agent packet 해석

### 19.1 Packet 요약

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

### 19.2 계열사별 후보 의견

| 계열사 | route_type | candidate_label | 현재 근거 | 남은 보강 |
|---|---|---|---|---|
| 전북은행 | `secondary` | `supplement_request_candidate` | 은행업감독업무시행세칙, 은행권 FISIS 10건, Finance/Macro summary | `credit_collateral`, `customer_contract`, `risk` required |
| 광주은행 | `secondary` | `supplement_request_candidate` | 은행업감독업무시행세칙, 은행권 FISIS 10건, Finance/Macro summary | `credit_collateral`, `customer_contract`, `risk` required |
| JB우리캐피탈 | `primary` | `supplement_request_candidate` | 여신전문금융업감독규정, 여전업 FISIS 6건, Finance/Macro summary | `facility_leasing`, `credit_collateral`, `risk` required, `customer_contract` supporting |
| JB자산운용 | `deferred` | `supplement_request_candidate` | 자산운용 FISIS 4건, Valuation/Market/Macro summary | `liquidity`, `risk` required, active route 아님 |
| JB인베스트먼트 | `deferred` | `supplement_request_candidate` | Tech/Valuation/Market/Macro summary, 전략투자 manual linkage | `customer_contract`, `risk` required, `liquidity` supporting, active route 아님 |
| JB금융지주 | `group_coordinator` | `conditional_candidate` | 금융지주 법령 7건, manual/public disclosure target 4건, FISIS 7건, Macro/Finance/Tech/Valuation/Market summary | `risk` required, `credit_collateral`, `facility_leasing`, `liquidity` supporting |

### 19.3 DMA 입력 해석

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

## 20. Recollection Audit 최신 해석

### 20.1 요약

| 구분 | 최신 결과 |
|---|---:|
| audit_version | `jb_business_recollection_audit_v1.1.3_law_target_aware_internal_control` |
| total_items | 25 |
| recollection_needed_count | 19 |
| P0 | 0 |
| P1 | 14 |
| P2 | 5 |
| INFO | 6 |
| missing_specialist_summary | 19 |
| collected_usable | 5 |
| manual_agent_output_linkage | 1 |

### 20.2 우선순위별 해석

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

### 20.3 P1 required missing_specialist_summary 14건

| owner_agent | 건수 | 대상 |
|---|---:|---|
| `risk` | 6 | 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주 |
| `credit_collateral` | 3 | 전북은행, 광주은행, JB우리캐피탈 |
| `customer_contract` | 3 | 전북은행, 광주은행, JB인베스트먼트 |
| `facility_leasing` | 1 | JB우리캐피탈 |
| `liquidity` | 1 | JB자산운용 |

### 20.4 P2 supporting missing_specialist_summary 5건

| owner_agent | 건수 | 대상 |
|---|---:|---|
| `liquidity` | 2 | JB금융지주, JB인베스트먼트 |
| `credit_collateral` | 1 | JB금융지주 |
| `facility_leasing` | 1 | JB금융지주 |
| `customer_contract` | 1 | JB우리캐피탈 |

### 20.5 공식 재수집 방법

| Agent | 공식 출처 | 수집 항목 |
|---|---|---|
| Risk | DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시 | 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시 |
| Credit & Collateral | DART 사업보고서·분기보고서 주석 | 담보제공자산, 지급보증, 우발부채, 차입약정, 담보권 설정 가능성 |
| Facility & Leasing | DART CAPEX·유형자산·주요사항보고서, 조달청 나라장터/G2B, 회사 IR | CAPEX 계획, 장비 목록, 설비투자 목적, 가격/입찰 proxy, 잔존가치 proxy |
| Customer Contract | DART 사업보고서 주요 고객/수주/매출채권 주석, 단일판매·공급계약 공시, 수주잔고 공시 | 주요 고객, 수주잔고, 공급계약, 매출채권 회수위험 |
| Liquidity | KRX 일별 시세·거래대금·거래량·상장주식수·시가총액, pykrx | 일평균 거래대금, 거래량, 회전율, 시가총액, 변동성, 편입 가능 한도 |

---

## 21. 운영 명령어 모음

### 21.1 전체 Law API 재수집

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

### 21.2 전체 FISIS 재수집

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

### 21.3 FISIS 네트워크 호출 없이 Intake/Agent만 재생성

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

### 21.4 Recollection Audit 재생성

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "C:\Agent_6.9\src"

python -m jb_business_agent.recollection_audit `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

### 21.5 PowerShell QA 스니펫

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

## 22. README 병합 및 중복 정리 기준

이 README는 기존 1~14번의 원 설계 문서를 유지하고, 뒤쪽 운영 부록만 최신 실행 결과 기준으로 병합한다.

```text
- 기존 설계 원칙, decision boundary, 후보 라벨 체계는 삭제하지 않는다.
- 과거 v1.4.3/v1.4.4/v1.4.5 반복 부록은 최신 2026-06-06 00:00 기준으로 병합한다.
- FISIS, Law API, Intake, Agent, Recollection Audit의 최신 버전과 실제 count를 한곳에 정리한다.
- 국가법령정보센터 API로 직접 조회되는 target과 공개문서/manual fallback target을 구분한다.
- JB Business Agent는 최종 판단을 하지 않는다는 원칙을 모든 최신 섹션에서도 유지한다.
```


---

## 23. JB금융지주 그룹 전략성·기업금융·투자사업 연결성 보강 v1.0.1

### 23.1 최신 정상 판정: 2026-06-06 01:27 기준

v1.0에서는 `group_strategy_client`가 `group_strategy_results.json`을 만들고 Intake가 해당 파일을 찾는 데까지 성공했다. 다만 Agent packet에서는 `alignment_status=not_checked`, `has_usable_source_ref=false`, `JB금융지주: group_strategy_results 없음`으로 남아 있었다. 원인은 `group_strategy_results.json` payload가 Intake bundle 안에서 Agent가 읽는 key path와 맞지 않아 `rules.py`가 실제 결과를 packet으로 넘기지 못한 구조 불일치였다.

v1.0.1에서는 이 bridge를 고쳐 다음 상태가 정상 기대값이다.

```text
flow = financial_statistics_api_client -> group_strategy_client -> jb_business_intake -> jb_business_agent
flow_version = jb_business_financial_statistics_flow_v1.1_group_strategy

group_strategy_client.status = GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY
jb_business_intake.intake_version = jb_business_intake_bundle_v1.4.1_group_strategy_payload_included
jb_business_agent.status = PRELIMINARY_POLICY_PRECHECK_READY

packet.group_strategy_alignment["JB금융지주"].alignment_status = source_ref_available
packet.group_strategy_alignment["JB금융지주"].has_usable_source_ref = true
JB금융지주 그룹 전략성 public disclosure source_ref = 6건
```

실행 결과에서 `group_strategy_client`는 공식 공개자료 매핑 결과를 생성했고, Intake readiness는 `group_strategy_results_found=true`, `group_strategy_target_reference_loaded=true`를 통과했다. Agent packet도 JB금융지주 basis에 그룹 전략성 보강 문장을 추가하고, Key Findings에 `JB금융지주 그룹 전략성 public disclosure source_ref 6건`을 기록한다.

### 23.2 해결한 기획안 gap

기획안 Step 2에서 `[JB금융지주] 그룹 전략성`은 다음처럼 정의되어 있었다.

- 반도체·딥테크와 미래금융/기업금융/투자사업 연결성
- JB 사업방향/공모전 정의 1:1 매칭
- 기업금융 연결성: 계열사 기준
- 투자사업 연결성: 계열사 기준

v1.0.1 기준으로 이 항목은 **JB Business 수집·연결 범위에서는 해결**된 것으로 본다. 다만 JB Business Agent는 최종 승인/투자/편입 판단을 하지 않으므로, 투자사업의 실제 적합성은 Liquidity, Risk, Customer Contract, Valuation, Tech, Market 등 Specialist summary가 들어온 뒤 Auditor가 검증한다.

| 기획안 항목 | v1.0.1 기준 상태 | packet 반영 위치 | 남은 경계 |
|---|---|---|---|
| 그룹 전략성 | 해결 | `group_strategy_alignment.JB금융지주.group_strategy`, `affiliate_policy_precheck.JB금융지주.basis` | 최종 판단은 Auditor/Chair |
| 미래금융/기업금융/투자사업 연결성 | 해결 | `enterprise_finance_linkage`, `investment_business_linkage` | 실제 리스크·유동성·계약 검증은 Specialist |
| JB 사업방향/공모전 정의 1:1 매칭 | 해결 | 공식 IR/공시/사업보고서/지배구조/ESG source_ref 6건 | 원문 상세 인용이 필요하면 후속 보고서에서 원문 page 단위 보강 |
| 기업금융 연결성: 계열사 기준 | 해결 | 전북은행·광주은행·JB우리캐피탈 active route와 연결 | credit/collateral, customer contract, risk summary 필요 |
| 투자사업 연결성: 계열사 기준 | JB Business 기준 해결 | JB자산운용·JB인베스트먼트 deferred route와 연결 | liquidity, risk, customer contract summary 필요 |

### 23.3 변경된 파일과 버전

```text
src/jb_business_agent/group_strategy_targets.py
src/jb_business_agent/group_strategy_client.py
src/jb_business_agent/financial_statistics_flow.py
src/data_intake/jb_business_intake/runner.py
src/jb_business_agent/rules.py
src/jb_business_agent/schemas.py
src/jb_business_agent/recollection_audit.py
```

핵심 버전은 다음과 같다.

```text
group_strategy_client:
  jb_group_strategy_client_v1.0_public_disclosure_strategy_alignment

group_strategy_targets:
  jb_group_strategy_targets_v1.0_public_disclosure_affiliate_linkage

financial_statistics_flow:
  jb_business_financial_statistics_flow_v1.1_group_strategy

jb_business_intake:
  jb_business_intake_bundle_v1.4.1_group_strategy_payload_included

rules:
  jb_business_rules_v1.4.1_group_strategy_bundle_bridge
```

### 23.4 v1.0과 v1.0.1의 차이

| 구분 | v1.0 상태 | v1.0.1 상태 |
|---|---|---|
| `group_strategy_results.json` 생성 | 성공 | 성공 |
| Intake readiness | `group_strategy_results_found=true` | 동일 |
| Intake bundle payload | 일부 환경에서 Agent가 읽는 위치에 payload 미포함 | `bundle["group_strategy_results"]`에 실제 payload 포함 |
| `rules.py` 읽기 경로 | key path가 구조와 불일치할 수 있음 | bundle payload -> upstream_files 경로 -> canonical path 순으로 fallback 읽기 |
| Agent packet | `not_checked`, source_ref 0건 가능 | `source_ref_available`, source_ref 6건 |
| data_gaps | `JB금융지주: group_strategy_results 없음` 가능 | 해당 gap 제거 |
| Key Findings | public disclosure source_ref 0건 가능 | public disclosure source_ref 6건 |

### 23.5 공식 public disclosure source_ref 6건

`group_strategy_targets.py`는 아래 공식 공개문서 target을 사용한다. 이 문서들은 국가법령정보센터 API target이 아니므로 `law_api_results.fetched_targets`가 아니라 `group_strategy_results.collected_targets` 및 Agent packet의 `source_type=jb_group_public_disclosure`로 관리한다.

| target_id | 공식 공개문서 | 활용 목적 |
|---|---|---|
| `jb_group_ir_overview_affiliate_business_direction` | JB금융그룹 Investor Relations / 계열사 사업 방향 | 전북은행·광주은행·JB우리캐피탈·JB자산운용·JB인베스트먼트의 사업 렌즈를 그룹 전략성과 연결 |
| `jb_group_dart_disclosure_business_reports` | JB금융그룹 공시자료 / DART 연계 공시 | 사업보고서, 분기보고서, IR 안내공시, 수시공시를 그룹 전략성 판단의 공식 원천으로 연결 |
| `jb_group_business_report_management_discussion` | JB금융그룹 사업보고서 / 영업보고서 | 사업의 내용, 영업 현황, 내부통제, 재무건전성, 계열사 현황 확인 |
| `jb_group_governance_disclosure_group_coordination` | JB금융그룹 지배구조 공시 | 그룹 관제, 이사회, 위원회, 책무구조, 내부통제, 위험관리 확인 |
| `jb_group_esg_report_responsible_finance` | JB금융그룹 ESG 보고서 | 책임금융, 환경·사회 리스크, 지속가능경영, 비재무 전략 확인 |
| `jb_group_esg_guideline_environment_social_risk` | JB금융그룹 ESG 정책 및 가이드라인 | 기업금융·투자사업·자산운용 후보의 ESG/환경사회 리스크 조건 확인 |

### 23.6 최신 데이터 흐름 구조

```mermaid
flowchart TD
    subgraph S0[Upstream routing and official data]
        A[0 deal_role_policy_context.json<br/>primary_role=R2_FACILITY_LEASING_FINANCE]
        B[1 jb_affiliate_routing_context.json<br/>primary=JB우리캐피탈<br/>secondary=전북은행/광주은행<br/>group=JB금융지주<br/>deferred=JB자산운용/JB인베스트먼트]
        C[law_api_results.json<br/>Law API v1.3.1<br/>법령/API source_ref 10건]
        D[financial_statistics_results.json<br/>FISIS v1.4.5<br/>source_ref 385건<br/>compact sample 37건]
    end

    subgraph S1[Group strategy mapping]
        E[group_strategy_targets.py<br/>공식 public disclosure target 6건]
        F[group_strategy_client.py<br/>strategy alignment 생성]
        G[group_strategy_results.json<br/>GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY]
    end

    subgraph S2[Intake bundle]
        H[jb_business_intake runner.py<br/>v1.4.1 payload included]
        I[jb_business_intake_bundle.json<br/>group_strategy_results_found=true<br/>group_strategy_target_reference_loaded=true]
    end

    subgraph S3[JB Business Agent]
        J[rules.py<br/>v1.4.1 bundle bridge]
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

### 23.7 `group_strategy_results.json` 산출 구조

생성 위치는 다음과 같다.

```text
data/<field>/<company_dir>/jb_business/group_strategy_results.json
data/<field>/<company_dir>/jb_business/group_strategy_results.md
```

핵심 구조는 다음과 같다.

```json
{
  "agent": "jb_business_group_strategy_client",
  "client_version": "jb_group_strategy_client_v1.0_public_disclosure_strategy_alignment",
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

### 23.8 Agent packet 반영 위치

v1.0.1이 정상 반영되면 Agent packet에는 아래가 들어간다.

```text
key_findings:
- 법령/API source_ref 16건을 계열사 정책 정합성 후보 근거로 연결했다.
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

### 23.9 실행 방법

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

전체 JB Business packet까지 다시 생성하려면 기존 flow를 실행한다. v1.1부터는 `financial_statistics_flow`가 `group_strategy_client`를 자동으로 실행한다.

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

### 23.10 확인 명령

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

### 23.11 Recollection Audit 반영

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

### 23.12 현재 남은 작업과 범위 경계

v1.0.1로 닫힌 것은 **JB Business 기준 그룹 전략성 수집·연결**이다. 최신 packet 기준으로 여전히 남는 것은 Specialist summary다.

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
