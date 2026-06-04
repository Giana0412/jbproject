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
| `financial_statistics_flow.py` | 금융통계 API 호출 -> JB Business Intake 재생성 -> JB Business Agent 재실행을 순차 자동 실행한다. |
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
