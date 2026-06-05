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

---

## 15. Recollection Audit: 공식 재수집 계획 생성

`recollection_audit.py`는 최신 JB Business 산출물 기준으로 **재수집 대상 판정표**를 자동 생성한다. 기존 README 내용은 유지하고, 이 섹션은 FISIS compact sample 적용 이후의 보강 절차를 설명한다.

이 audit은 다음 파일을 읽는다.

```text
data/<field>/<company_dir>/jb_business/financial_statistics_results.json
data/<field>/<company_dir>/jb_business/intake/jb_business_intake_bundle.json
data/<field>/<company_dir>/jb_business/jb_business_agent_packet.json
```

출력 파일은 다음 위치에 생성된다.

```text
data/<field>/<company_dir>/jb_business/recollection/jb_business_recollection_plan.json
data/<field>/<company_dir>/jb_business/recollection/jb_business_recollection_plan.md
```

실행 명령어는 다음과 같다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"

python -m jb_business_agent.recollection_audit `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

### 15.1 audit가 구분하는 상태값

| status | 의미 | 처리 |
|---|---|---|
| `collected_usable` | 공식 source_ref와 sample row가 모두 있음 | 재수집 우선순위 낮음 |
| `collected_usable_but_truncated` | sample row는 있으나 `total_count > rows` | `--max-rows` 확대 또는 기간 분할로 확인 |
| `planned_but_results_missing` | target은 있으나 financial_statistics_results/source_ref 부족 | FISIS 재수집 우선 |
| `official_source_ref_available_but_sample_empty` | 통계표 source_ref는 있으나 sample row가 0건 | FISIS 대체 listNo 재시도 후 공식 fallback |
| `official_api_call_not_usable` | 공식 API 호출은 했으나 row가 없거나 응답이 유효하지 않음 | 같은 metric의 최신/대체 표 재시도 |
| `unsupported_fisis_category` | FISIS 공식 분류 조합 자체가 비어 있음 | 오류가 아니라 optional/warning으로 관리 |
| `manual_agent_output_linkage` | FISIS 직접 target이 아니라 전담 Agent 결과 연결 대상 | KIPRIS/DART/KRX/Specialist Agent output 연결 |
| `missing_specialist_summary` | 필요한 전담 Agent summary가 없음 | 담당 Agent에서 공식 출처로 재수집 |
| `official_fallback_required` | FISIS가 아닌 법령·협회·공시 fallback 필요 | law_targets 또는 official_fallback 경로 보강 |

### 15.2 최신 packet 기준 우선순위 해석

최신 packet에서 `FISIS statisticsInfoSearch compact sample 11건`이 metric snapshot으로 정규화되면 JB자산운용과 JB금융지주의 FISIS compact sample은 우선 반영된 상태로 본다. 이 상태에서 먼저 볼 것은 “FISIS가 완전히 실패했는가”가 아니라 다음 네 가지다.

```text
1. 전북은행·광주은행·JB우리캐피탈 financial_statistics_results/source_ref가 최신 packet에 실제로 들어왔는지
2. JB자산운용 sample empty listNo가 공식 fallback 계획과 연결되어 있는지
3. JB금융지주 unsupported FISIS category가 warning/optional로 내려갔는지
4. Risk, Credit & Collateral, Facility & Leasing, Customer Contract, Liquidity summary가 비어 있는지
```

재수집 우선순위는 다음 순서를 따른다.

| 우선순위 | 대상 | 이유 | 공식 출처 |
|---|---|---|---|
| P0 | 전북은행·광주은행·JB우리캐피탈 FISIS 결과 missing | 은행권/여전업권 여력 source_ref가 없으면 JB Business 업권 context가 약해짐 | 금융통계정보시스템 FISIS Open API |
| P1 | Risk Agent summary | 전 계열사 hard gate이며 감사의견·소송·제재·거래정지·불성실공시 확인 필요 | DART/OpenDART, KRX, 공시 |
| P1 | Credit & Collateral summary | 은행·캐피탈 여신/담보 판단 필수 | DART 주석, 담보제공자산, 보증, 우발부채 |
| P1 | Facility & Leasing summary | JB우리캐피탈 설비금융·리스 판단 핵심 | DART CAPEX, G2B 가격정보·입찰공고 |
| P1 | Customer Contract summary | 상환재원, 고객사 검증, 전략투자 사업화 근거 | DART 사업보고서, 단일판매·공급계약 |
| P1/P2 | Liquidity summary | JB자산운용 편입 가능성 및 JB인베스트먼트 회수 가능성 | KRX, KRX 기반 pykrx |
| P2 | JB자산운용 SG208/SG102/SG002/SG004 sample empty | financeCd는 맞지만 일부 표 row가 비어 있음 | FISIS 재시도, 금융투자협회, DART, JB금융그룹 IR |
| P3 | JB금융지주 L-D/G-P no rows | 공식 분류 조합이 비어 있는 optional gap | SL003/SL004/SL008/SL026, DART, JB금융그룹 IR |

### 15.3 최신 상태에서 제일 먼저 할 것

최신 코드 기준으로 제일 먼저 할 것은 **Auditor 연결이 아니라 재수집 audit 산출물을 먼저 고정하는 것**이다. 이유는 Auditor Step 3/4로 넘기기 전에 어떤 gap이 실제 미수집인지, 어떤 gap이 공식 API no rows인지, 어떤 gap이 전담 Agent summary 부족인지 분리해야 하기 때문이다.

권장 순서는 다음과 같다.

```text
1. financial_statistics_flow --skip-network로 최신 packet 재생성
2. recollection_audit.py 실행
3. jb_business_recollection_plan.md에서 P0/P1 항목 확인
4. P0 FISIS missing 계열사 재수집
5. P1 Specialist Agent summary 재수집
6. JB Business Intake 재생성
7. JB Business Agent packet 재생성
8. Auditor Step 3/4 연결
```

PowerShell 예시는 다음과 같다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"

python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --skip-network `
  --json

python -m jb_business_agent.recollection_audit `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

---

## 16. 공식 재수집 대상별 세부 방법

### 16.1 전북은행·광주은행: 은행권 환경

JB Business Agent는 회사 재무제표 자체를 다시 계산하지 않는다. Finance Agent가 기업 재무제표를 담당하고, JB Business Agent는 FISIS에서 은행권 업권 환경과 계열사 취급 여력 context를 보강한다.

재수집 대상은 다음과 같다.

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
SA044~SA047 유형별 대출채권
```

유형별 대출채권은 `list_nm`만으로 놓칠 수 있으므로 `statisticsInfoSearch` row의 `account_nm`에서 다음 키워드까지 확인한다.

```text
기업여신
중소기업대출
대출채권
총대출채권
원화대출금
담보별 원화대출금
업종별 기업대출금
용도별 원화대출금
```

### 16.2 JB우리캐피탈: 여전업권·설비금융 context

JB우리캐피탈 자체 sample은 `T` 권역 할부금융사로 직접 수집한다.

```text
financeCd=0010267
financeNm=제이비우리캐피탈㈜
direct_sample_part_divs=["T"]
```

`K`, `N`, `C`는 직접 sample이 아니라 sector context로만 사용한다.

```text
K: 리스업권 환경
N: 신기술금융업권 환경
C: 신용카드업권 참고 환경
```

설비 목록, CAPEX 계획, 장비 가격, 잔존가치 판단은 JB Business가 직접 수집하지 않고 Facility & Leasing Agent가 공식 출처에서 수집한다.

```text
DART 유형자산/설비투자/주요사항보고서
G2B 가격정보·입찰공고
회사 IR/사업보고서
```

### 16.3 JB자산운용: FISIS sample empty와 포트폴리오 편입 보조

JB자산운용은 현재 `financeCd=0011974`, `financeNm=제이비자산운용`으로 직접 매칭된 상태를 기준으로 한다. sample row가 비는 표는 회사코드 오류로 보지 않고 다음 순서로 보완한다.

```text
1. SG202, SG208, SG102, SG002 순서로 재무상태표 재시도
2. SG205, SG206, SG207, SG033, SG038, SG025 등 업권 안정성 관련 표 확인
3. FISIS sample row가 계속 비면 금융투자협회 전자공시서비스로 회사별 경영공시/재무현황 확인
4. DART/OpenDART 감사보고서·사업보고서 확인
5. JB금융그룹 IR/사업보고서의 종속기업·계열회사 현황으로 보완
```

종목 유동성, 시가총액, 거래대금, 변동성, PER/PBR은 Liquidity/Valuation/Risk Agent의 영역이다.

### 16.4 JB인베스트먼트: FISIS 직접 수집 대상 아님

JB인베스트먼트는 FISIS 직접 target이 아니다. 따라서 “FISIS 직접 수치 없음”은 gap이 아니라 `manual_agent_output_linkage`로 관리한다.

연결해야 할 공식 출처와 Agent는 다음과 같다.

```text
Tech Agent: KIPRIS Plus 특허/IP, 청구항, 인용, 패밀리, 권리상태
Customer Contract Agent: DART 고객사 계약, 단일판매·공급계약, 수주잔고, PoC/양산 근거
Valuation Agent: DART CB/BW/유상증자, 주식의 총수 현황, 희석률, overhang, exit multiple
Liquidity Agent: KRX 시총, 거래대금, 상장시장, 거래가능성
Risk Agent: 감사의견, 거래정지, 관리종목, 불성실공시, 소송·제재
```

### 16.5 JB금융지주: 그룹 전략·계열사 배분·내부통제

JB금융지주는 `L` 권역 금융지주회사 직접 sample을 우선 사용한다.

```text
financeCd=0013406
financeNm=JB금융지주
direct_sample_part_divs=["L"]
```

대표 사용 표는 다음과 같다.

```text
SL003 요약연결재무상태표(자산)
SL004 요약연결재무상태표(부채 및 자본)
SL006 요약연결손익계산서
SL007 요약연결현금흐름표
SL008 자본적정성
SL009 여신건전성
SL026 자본적정성현황
```

`partDiv=L, smlDiv=D`, `partDiv=G, smlDiv=P`처럼 FISIS 공식 분류 조합이 비어 있는 경우는 재호출을 반복하지 않고 `unsupported_fisis_category`로 낮춘다. 보완은 다음 공식 출처를 사용한다.

```text
DART/OpenDART JB금융지주 사업보고서·분기보고서
JB금융그룹 IR/경영공시/지배구조 보고서
국가법령정보센터 금융지주회사법 시행령, 금융지주회사감독규정, 지배구조법, 내부통제 관련 기준
```

---

## 17. README 운영 원칙

이 README는 기존 내용을 삭제하지 않고 누적 보강한다. 구조 변경이 필요할 때도 과거 실행 정책, financeCd 기준, no rows 해석, decision boundary는 유지한다.

새로운 수정은 다음 방식으로 남긴다.

```text
- 기존 섹션을 삭제하지 않는다.
- 새 workflow는 뒤쪽 섹션에 추가한다.
- 패치 적용 여부가 불확실한 zip/diff는 적용된 것으로 가정하지 않는다.
- 실제 packet에서 확인된 값만 latest status로 적는다.
- 공식 API에서 없는 값은 추정하지 않고 no rows / fallback_required / unsupported_category로 남긴다.
```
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
---

## 15. JB Business Agent 금융통계/FISIS 최신화 운영 메모 v1.4.3

> 이 섹션은 위의 기존 README 내용을 삭제하거나 수정하지 않고 보충하는 운영 메모다. 10.3과 13번의 과거 `JB자산운용 SG002/SG102 no rows` 설명은 당시 상태를 남긴 기록으로 유지하되, 최신 실행 기준의 해소 정책은 본 섹션을 우선 적용한다.

### 15.1 최신 실행 기준

최신 실행 기준은 다음과 같다.

```text
client_version = jb_business_financial_statistics_api_client_v1.4.3_sg205_related_table_resolution
financial_statistics_target_version = jb_business_financial_statistics_targets_v1.4.3_sg205_related_table_resolution_policy
network_mode = live_discovery_and_sample_fetch
api_source = FISIS Financial Statistics Open API
api_key_env = FISIS_API_KEY
period.term = Q
period.startBaseMm = 202103
period.endBaseMm = 202603
period_scope = 2021_to_latest_available
company_dir = nepes
company = 네패스
field = 반도체
```

v1.4.3의 핵심은 다음 네 가지다.

```text
1. 계열사명 기반 financeCd 정확 선택
2. direct sample과 sector context 분리
3. 자산운용사 legacy/대체 listNo empty gap 해소
4. 금융지주회사 unsupported FISIS category를 미해결 gap이 아니라 공식 fallback note로 분리
```

### 15.2 최신 실행 결과 요약

아래 표는 `financial_statistics_results.json` 기준의 계열사별 수집 상태를 요약한다.

| 계열사 | financeCd | FISIS 권역 | direct sample | sector context | data_gaps | 상태 |
|---|---:|---|---|---|---:|---|
| 전북은행 | `0010022` | `A` 국내은행 | `A` | 없음 | 0 | 정상 수집 |
| 광주은행 | `0010019` | `A` 국내은행 | `A` | 없음 | 0 | 정상 수집 |
| JB우리캐피탈 | `0010267` | `T` 할부금융사 | `T` | `K`, `N`, `C` | 0 | 정상 수집, 여전업권 context 분리 |
| JB자산운용 | `0011974` | `G` 집합투자업자/자산운용사 | `G` | 없음 | 0 | SG205/legacy gap 해소 |
| JB금융지주 | `0013406` | `L` 금융지주회사 | `L` | `A`, `K`, `G` | 0 | 지주회사 직접 sample + 계열사 capacity context 분리 |

이 표에서 `data_gaps = 0`은 FISIS 수집 관점의 unresolved gap이 없다는 뜻이다. 다른 Specialist Agent의 미수집 항목까지 모두 없다는 뜻은 아니다.

### 15.3 FISIS 수집 구조

```mermaid
flowchart TD
    A[financial_statistics_flow 실행] --> B[financial_statistics_api_client]
    B --> C[companySearch]
    C --> D{계열사명 기반 financeCd 선택}
    D -->|전북은행| E1[A / 0010022]
    D -->|광주은행| E2[A / 0010019]
    D -->|JB우리캐피탈| E3[T / 0010267]
    D -->|JB자산운용| E4[G / 0011974]
    D -->|JB금융지주| E5[L / 0013406]

    E1 --> F[statisticsListSearch]
    E2 --> F
    E3 --> F
    E4 --> F
    E5 --> F

    F --> G{수집 정책 분기}
    G -->|direct sample| H[statisticsInfoSearch 원자료 sample]
    G -->|sector context| I[source_ref만 유지]
    G -->|unsupported category| J[호출 생략 + official fallback note]

    H --> K[financial_statistics_results.json]
    I --> K
    J --> K
    K --> L[jb_business_intake_bundle.json]
    L --> M[jb_business_agent_packet.json]
    M --> N[Auditor Step 3/4 handoff]
```

### 15.4 direct sample과 sector context의 구분

JB Business Agent에서 가장 중요한 운영 원칙은 **직접 계열사 수치**와 **업권/계열사 capacity context**를 섞지 않는 것이다.

| 구분 | 의미 | 예시 | JB Business 사용법 |
|---|---|---|---|
| direct sample | 해당 계열사 financeCd로 `statisticsInfoSearch` 원자료 row를 가져온 것 | 전북은행 `A/0010022`, JB금융지주 `L/0013406` | 계열사 여력·건전성 근거로 사용 가능 |
| sector context | 해당 계열사 직접 sample이 아니라 업권 환경 또는 그룹 capacity map을 위한 source_ref | JB우리캐피탈 `K/N/C`, JB금융지주 `A/K/G` | 직접 수치처럼 해석하지 않고 보조 context로만 사용 |
| unsupported category | FISIS 공식 권역/분류 조합상 호출 대상이 아닌 것 | JB금융지주 `L-D`, `G-P` | data_gaps가 아니라 note/fallback으로 남김 |
| resolved empty table | 최신 또는 관련 FISIS 표가 있어 과거/대체표 empty를 문제로 보지 않는 것 | JB자산운용 `SG002/SG102/SG004/SG205` | 최신 표 또는 관련 표로 해소 처리 |

---

## 16. 계열사별 수집 상세

### 16.1 전북은행

전북은행은 FISIS 국내은행 권역 `A`에서 `financeCd=0010022 / 전북은행`으로 선택한다.

수집 목적은 전북은행이 딥테크 기업여신을 검토할 때, 은행권의 자본적정성, 유동성, 연체율, 고정이하여신, 유형별 대출채권, 손익 구조를 함께 반영하기 위한 것이다.

대표 수집 항목은 다음과 같다.

| metric_id | 대표 listNo | 의미 |
|---|---|---|
| `bank_balance_sheet` | `SA023`, `SA004` | 연결재무상태표 및 은행계정 부채·자본 |
| `bank_income_statement` | `SA029`, `SA030` | 부문별 손익, 이자부문, 수수료부문 |
| `bank_capital_adequacy` | `SA014` | 자본적정성 |
| `bank_liquidity` | `SA018` | 유동성 |
| `bank_delinquency_rate` | `SA040`, `SA044` | 연체율 및 업종별 기업대출금 보조 |
| `bank_substandard_loan_ratio` | `SA041` | 고정이하여신 |
| `bank_loan_by_type` | `SA045` | 유형별 대출채권 |

운영 기준:

```text
- direct_sample_part_divs = ["A"]
- sector_context_part_divs = []
- data_gaps = 0이면 FISIS 재수집 대상에서 제외
- 여신 심사 결론은 JB Business Agent가 확정하지 않음
- 실제 기업여신 판단에는 Credit & Collateral, Customer Contract, Risk Agent 결과가 추가로 필요
```

### 16.2 광주은행

광주은행은 FISIS 국내은행 권역 `A`에서 `financeCd=0010019 / 광주은행`으로 선택한다.

전북은행과 동일한 은행권 수집 구조를 사용하되, 별도 financeCd로 직접 sample을 가져온다.

대표 수집 항목은 다음과 같다.

| metric_id | 대표 listNo | 의미 |
|---|---|---|
| `bank_balance_sheet` | `SA023`, `SA004` | 연결재무상태표 및 은행계정 부채·자본 |
| `bank_income_statement` | `SA029`, `SA030` | 부문별 손익 |
| `bank_capital_adequacy` | `SA014` | 자본적정성 |
| `bank_liquidity` | `SA018` | 유동성 |
| `bank_delinquency_rate` | `SA040`, `SA044` | 연체율 및 업종별 기업대출금 보조 |
| `bank_substandard_loan_ratio` | `SA041` | 고정이하여신 |
| `bank_loan_by_type` | `SA045` | 유형별 대출채권 |

운영 기준:

```text
- 전북은행과 병렬로 은행 기업여신 후보를 검토한다.
- direct sample은 A 권역만 사용한다.
- 지역은행별 여신 여력 비교가 필요하면 전북은행과 동일 listNo를 기준으로 비교한다.
- 단, 최종 여신 가능 여부는 Auditor/Chair가 Specialist Agent 전체 근거로 판단한다.
```

### 16.3 JB우리캐피탈

JB우리캐피탈은 FISIS 할부금융사 권역 `T`에서 `financeCd=0010267 / 제이비우리캐피탈㈜`으로 선택한다.

수집 목적은 딥테크 기업의 설비투자, 장비 구매, 리스·할부금융 가능성을 검토할 때 여전업권의 취급 여력과 자산건전성 context를 제공하는 것이다.

대표 수집 항목은 다음과 같다.

| 구분 | 권역/listNo | 처리 방식 |
|---|---|---|
| JB우리캐피탈 직접 sample | `T`, 예: `ST021` | `statisticsInfoSearch` 직접 수집 |
| 리스사 업권 context | `K` | source_ref context만 유지 |
| 신기술금융사 업권 context | `N` | source_ref context만 유지 |
| 신용카드사 업권 context | `C` | source_ref context만 유지 |

운영 기준:

```text
- direct_sample_part_divs = ["T"]
- sector_context_part_divs = ["K", "N", "C"]
- K/N/C는 JB우리캐피탈의 직접 수치가 아니다.
- K/N/C는 리스, 신기술금융, 카드/여전업권 환경을 설명하는 source_ref로만 사용한다.
- 설비금융 판단에는 Facility & Leasing Agent의 DART CAPEX, 장비 목록, G2B 가격/입찰 정보가 필수다.
```

### 16.4 JB자산운용

JB자산운용은 FISIS 집합투자업자/자산운용사 권역 `G`에서 `financeCd=0011974 / 제이비자산운용`으로 선택한다.

수집 목적은 자산운용 포트폴리오 편입 가능성을 볼 때 자산운용사 자체 재무상태와 업권 안정성 context를 제공하는 것이다.

v1.4.3 기준 수집 상태는 다음과 같다.

| metric_id | listNo | 처리 결과 |
|---|---|---|
| `asset_management_balance_sheet` | `SG202` | 최신 FISIS 표로 직접 sample 확보 |
| `asset_management_sector_stability` | `SG038` | 관련 FISIS 표로 직접 sample 확보 |
| `asset_management_sector_stability` | `SG025` | 관련 FISIS 표로 직접 sample 확보 |
| `asset_management_sector_stability` | `SG033` | 관련 FISIS 표로 직접 sample 확보 |

기존 README의 `SG002/SG102 no rows`와 후속 작업 항목은 과거 상태 기록이다. 최신 v1.4.3에서는 다음처럼 해석한다.

```text
- SG002, SG102, SG004: legacy/과거/대체 listNo로 보고 최신 SG202가 있으면 unresolved gap으로 보지 않는다.
- SG205: sample no rows가 발생해도 SG038/SG025/SG033 관련 최신 FISIS sample로 asset_management_sector_stability를 구성한다.
- 따라서 JB자산운용의 FISIS 기준 data_gaps는 0이다.
```

fallback 기준:

```text
1. FISIS SG202/SG038/SG025/SG033 우선
2. 필요 시 금융투자협회 전자공시서비스 또는 KOFIA OpenAPI
3. 필요 시 DART/OpenDART 정기보고서·감사보고서
4. 필요 시 JB금융그룹 IR/사업보고서
```

KOFIA API는 v1.4.3 필수 요건이 아니다. 자동화 수집을 더 고도화할 때만 KOFIA OpenAPI 활용신청을 고려한다. 현재는 FISIS 최신/관련 표만으로 JB자산운용 FISIS gap을 닫는 구조다.

### 16.5 JB인베스트먼트

JB인베스트먼트는 FISIS 직접 target으로 두지 않는다.

이것은 미수집 오류가 아니라 설계상 `manual_agent_output_linkage`에 가깝다. 전략투자/벤처투자 판단은 다음 Agent 결과와 공식 공시를 조합해 판단한다.

| 판단 축 | 담당 데이터/Agent | 공식 출처 예시 |
|---|---|---|
| 기술/IP | Tech/IP Agent | KIPRIS Plus |
| 고객·사업화 | Customer Contract Agent | DART 주요계약, 단일판매·공급계약 |
| 회수 가능성 | Valuation, Liquidity Agent | KRX, OpenDART |
| 리스크 | Risk Agent | DART, KRX/KIND |
| 그룹 전략성 | JB Business Agent | affiliate_policy, routing, 내부통제 reference |

운영 기준:

```text
- JB인베스트먼트에 FISIS financeCd가 없다고 data_gaps로 잡지 않는다.
- JB Business Agent는 전략투자 관점의 연결성, 내부통제, 그룹 전략성을 정리한다.
- 투자 승인/부결은 JB Business Agent가 확정하지 않는다.
```

### 16.6 JB금융지주

JB금융지주는 FISIS 금융지주회사 권역 `L`에서 `financeCd=0013406 / JB금융지주`로 선택한다.

수집 목적은 그룹 차원의 자산 규모, 자본 구조, 연결 재무 안정성, 계열사 확장 여력, 계열사 취급 여력 map을 제공하는 것이다.

대표 수집 항목은 다음과 같다.

| metric_id | listNo | 의미 |
|---|---|---|
| `financial_holding_asset_scale` | `SL003` | 요약연결재무상태표: 자산 |
| `financial_holding_asset_scale` | `SL004` | 요약연결재무상태표: 부채 및 자본 |
| `financial_holding_capital_structure` | `SL008` | 자본적정성 |
| `financial_holding_capital_structure` | `SL026` | 자본적정성 현황 |
| `financial_holding_consolidated_stability` | `SL009` | 연결 안정성 보조 지표 |
| `affiliate_capacity_map` | `SL006`, `SL007` | 계열사 capacity map 보조 |

v1.4.3 기준 unsupported category 처리는 다음과 같다.

```text
- partDiv=L, smlDiv=D: FISIS 공식 권역/분류 조합상 직접 호출 대상으로 보지 않고 호출 생략
- partDiv=G, smlDiv=P: FISIS 공식 권역/분류 조합상 직접 호출 대상으로 보지 않고 호출 생략
- 두 항목은 data_gaps가 아니라 notes와 official fallback 기준으로 기록
```

JB금융지주의 sector context는 다음처럼 해석한다.

```text
- direct_sample_part_divs = ["L"]
- sector_context_part_divs = ["A", "K", "G"]
- A/K/G는 그룹 내 은행·여전·자산운용 계열사의 취급 여력 map을 설명하기 위한 source_ref context다.
- A/K/G를 JB금융지주의 직접 FISIS 수치로 사용하면 안 된다.
```

---

## 17. 공식 수집원과 fallback 기준

### 17.1 공식 수집원 우선순위

| 데이터 | 1차 공식 수집원 | 2차 fallback | 사용 목적 |
|---|---|---|---|
| 은행권 재무상태·손익·자본·유동성·연체율·고정이하여신 | FISIS Open API | DART/OpenDART 정기보고서 | 전북은행·광주은행 기업여신 환경 |
| 여전업권·할부금융사 sample | FISIS Open API | DART/OpenDART, 여신금융협회/업권 공시 | JB우리캐피탈 설비금융·리스 여력 |
| 자산운용사 재무상태·업권 안정성 | FISIS Open API | KOFIA, DART/OpenDART, JB금융그룹 IR | JB자산운용 포트폴리오 편입 context |
| 금융지주 연결 재무·자본·계열사 capacity | FISIS Open API | DART/OpenDART, JB금융그룹 IR | JB금융지주 그룹 전략성·리스크 여력 |
| 감사의견·소송·제재·거래정지·불성실공시 | DART/OpenDART, KRX/KIND | 회사 IR/공시 | Risk Agent |
| 담보·보증·우발부채 | DART/OpenDART 주석 | 감사보고서 원문 | Credit & Collateral Agent |
| 고객사·수주·공급계약 | DART/OpenDART | 단일판매·공급계약 공시 | Customer Contract Agent |
| CAPEX·장비·설비가격 | DART/OpenDART, G2B/나라장터 | 회사 사업보고서 | Facility & Leasing Agent |
| 시가총액·거래대금·거래량 | KRX 정보데이터시스템 | pykrx | Liquidity/Valuation Agent |
| 특허/IP | KIPRIS Plus | 특허청/공공데이터 | Tech/IP Agent |

### 17.2 KOFIA API 필요 여부

현재 v1.4.3 기준으로 KOFIA API는 필수가 아니다.

```text
- JB자산운용의 FISIS unresolved gap은 SG202/SG038/SG025/SG033으로 해소됨
- KOFIA는 자동 수집을 더 고도화할 때 선택적으로 사용
- API 권한이 없으면 KOFIA 전자공시 화면/다운로드를 공식 수동 fallback으로 보관 가능
- KOFIA fallback은 FISIS row가 장기간 비거나 자산운용사 공시 항목을 별도로 검증할 때만 사용
```

---

## 18. 현재 미해결 또는 별도 수집 필요 항목

### 18.1 FISIS 기준 unresolved gap

최신 v1.4.3 실행 기준으로 다음 계열사의 FISIS `data_gaps`는 0이다.

```text
전북은행 data_gaps = 0
광주은행 data_gaps = 0
JB우리캐피탈 data_gaps = 0
JB자산운용 data_gaps = 0
JB금융지주 data_gaps = 0
```

따라서 다음 항목은 더 이상 FISIS 재수집 우선순위가 아니다.

```text
- JB자산운용 SG002/SG102/SG004 legacy empty
- JB자산운용 SG205 sample no rows
- JB금융지주 partDiv=L, smlDiv=D
- JB금융지주 partDiv=G, smlDiv=P
```

### 18.2 여전히 별도 수집이 필요한 항목

아래는 FISIS 문제가 아니라 다른 Specialist Agent 또는 공식 공시 수집 문제다.

| 우선순위 | 대상 | 필요한 데이터 | 공식 수집 방법 | 담당 |
|---|---|---|---|---|
| P1 | Risk | 감사의견, 계속기업 불확실성, 소송, 제재, 거래정지, 불성실공시 | DART/OpenDART, KRX/KIND | Risk Agent |
| P1 | Credit & Collateral | 담보제공자산, 지급보증, 우발부채, 차입약정 | DART 사업보고서/감사보고서 주석 | Credit & Collateral Agent |
| P1 | Customer Contract | 주요 고객, 수주잔고, 단일판매·공급계약, 장기공급계약 | DART 주요사항보고서, 사업보고서 | Customer Contract Agent |
| P1 | Facility & Leasing | CAPEX, 유형자산, 장비 목록, 설비 도입 단가 | DART, G2B/나라장터 | Facility & Leasing Agent |
| P1/P2 | Liquidity | 시가총액, 거래대금, 거래량, 편입 가능 한도 | KRX, pykrx | Liquidity Agent |
| P2 | Valuation | 희석률, 전환증권, overhang, 회수 가능성 | OpenDART, KRX | Valuation Agent |
| P2 | Tech/IP | 특허 패밀리, 청구항, 인용, 권리상태 | KIPRIS Plus | Tech/IP Agent |
| P2 | Portfolio concentration | 30개 후보군 업종 편중, 계열사별 익스포저 집계 | 후보군 전체 packet 집계 | JB Business Agent + Auditor |
| P2 | Internal control | 내부통제 정합성, 계열사별 취급 제한, 공동검토 필요성 | affiliate_policy, law_targets, 내부 기준 reference | JB Business Agent |

### 18.3 JB Business Agent가 직접 해결하지 않는 것

JB Business Agent는 다음을 직접 원자료 수집하거나 최종 판단하지 않는다.

```text
- 개별 기업의 담보가 충분한지 최종 판정
- 계약의 실재성·회수 가능성 최종 판정
- 주식 유동성·밸류에이션 최종 판정
- 특허의 기술적 우위 최종 판정
- 승인/조건부 승인/유보/부결 확정
```

이 항목들은 각 Specialist Agent가 공식 source를 수집하고, Auditor가 검증한 뒤 Chair가 최종 보고서에 반영한다.

---

## 19. 재수집 및 검증 명령어

### 19.1 전체 계열사 FISIS 재수집

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"
$env:FISIS_API_KEY = "발급받은_FISIS_인증키"

python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --affiliates 전북은행,광주은행,JB우리캐피탈,JB자산운용,JB금융지주 `
  --fetch-statistics `
  --max-rows 3000 `
  --json
```

### 19.2 Intake/Agent만 재생성

FISIS 파일을 다시 호출하지 않고 기존 `financial_statistics_results.json`을 반영하려면 다음을 실행한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --skip-network `
  --json
```

### 19.3 data_gaps 확인

```powershell
$path = "data\반도체\nepes\jb_business\financial_statistics_results.json"
$json = [System.IO.File]::ReadAllText((Resolve-Path $path), [System.Text.Encoding]::UTF8)
$fs = $json | ConvertFrom-Json

$fs.financial_statistics_results.fetched_targets |
  Select-Object affiliate, lookup_status, finance_selection_status,
    @{Name="data_gap_count";Expression={($_.data_gaps | Measure-Object).Count}},
    @{Name="direct";Expression={$_.direct_sample_part_divs -join ","}},
    @{Name="sector";Expression={$_.sector_context_part_divs -join ","}}
```

기대값:

```text
전북은행 data_gap_count = 0
광주은행 data_gap_count = 0
JB우리캐피탈 data_gap_count = 0
JB자산운용 data_gap_count = 0
JB금융지주 data_gap_count = 0
```

### 19.4 계열사별 sample listNo 확인

```powershell
$fs.financial_statistics_results.fetched_targets |
  ForEach-Object {
    "--- $($_.affiliate) ---"
    $_.statistics_samples |
      Select-Object metric_id, list_no, lookup_status, total_count,
        @{Name="row_count";Expression={($_.rows | Measure-Object).Count}}
  }
```

### 19.5 JB Business Agent packet compact sample 확인

```powershell
$packet_path = "data\반도체\nepes\jb_business\jb_business_agent_packet.json"
$packet_json = [System.IO.File]::ReadAllText((Resolve-Path $packet_path), [System.Text.Encoding]::UTF8)
$packet = $packet_json | ConvertFrom-Json

$packet.metric_snapshots |
  Where-Object { $_.name -eq "financial_statistics_compact_samples" } |
  ConvertTo-Json -Depth 20
```

### 19.6 Recollection audit 실행

`recollection_audit.py`가 적용된 코드에서는 다음 명령으로 재수집 계획을 생성한다.

```powershell
python -m jb_business_agent.recollection_audit `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

생성 파일:

```text
data/반도체/nepes/jb_business/recollection/jb_business_recollection_plan.json
data/반도체/nepes/jb_business/recollection/jb_business_recollection_plan.md
```

---

## 20. Auditor/Chair handoff 보강 기준

### 20.1 Auditor Step 3에서 반드시 읽을 필드

Auditor Step 3 Policy/Affiliate Fit은 다음 필드를 읽어야 한다.

```text
jb_business_agent_packet.affiliate_policy_precheck
jb_business_agent_packet.law_policy_alignment
jb_business_agent_packet.financial_statistics_alignment
jb_business_agent_packet.routing_alignment
jb_business_agent_packet.metric_snapshots.financial_statistics_compact_samples
jb_business_agent_packet.data_gaps
jb_business_agent_packet.required_followups
```

### 20.2 Auditor Step 4에서 사용할 필드

Auditor Step 4 DMA Reconciliation은 다음 필드를 참조한다.

```text
jb_business_agent_packet.dma_inputs
jb_business_agent_packet.financial_statistics_alignment
jb_business_agent_packet.required_followups
```

### 20.3 Chair 보고서 표현 원칙

Chair 보고서에서는 다음 표현을 구분해야 한다.

| 표현 | 허용 위치 | 설명 |
|---|---|---|
| 후보 의견 | JB Business Agent | `approve_candidate`, `conditional_candidate`, `supplement_request_candidate`, `reject_candidate` |
| 최종 판단 | Auditor/Chair | 승인, 조건부 승인, 유보·보완요청, 부결 |
| 공식 API no rows | JB Business/Auditor | 공식 조회 결과가 비어 있음을 그대로 기록 |
| unsupported category | JB Business/Auditor | FISIS 권역/분류 조합상 직접 호출 대상이 아님 |
| sector context | JB Business/Auditor | 직접 수치가 아니라 업권/그룹 capacity 보조 근거 |

---

## 21. 운영상 주의사항

```text
- 기존 README 내용은 삭제하지 않는다.
- 과거 no rows 기록은 이력으로 유지하고, 최신 해소 정책은 새 섹션에서 보충한다.
- Agent 이름은 항상 JB Business Agent로 쓴다.
- JB Fit Agent라는 이름을 구현 파일/패킷/README의 Agent명으로 쓰지 않는다.
- FISIS API key는 원문 저장하지 않고 마스킹한다.
- 공식 API에서 없는 수치를 임의 생성하지 않는다.
- unsupported category와 unresolved data gap을 구분한다.
- sector context를 direct sample처럼 해석하지 않는다.
- JB인베스트먼트는 FISIS 직접 target이 아님을 명시한다.
- 최종 승인/부결은 Auditor/Chair 책임으로 둔다.
```

---

## 22. 공식 출처 참고

운영 문서에서 공식 경로를 적을 때는 다음 출처를 기준으로 한다.

| 출처 | 용도 |
|---|---|
| FISIS 금융통계정보시스템 Open API | 금융회사 `companySearch`, 통계표 `statisticsListSearch`, 통계 원자료 `statisticsInfoSearch` |
| OpenDART | 정기보고서, 사업보고서, 감사보고서, 주요사항보고서, 재무제표, 원문 XML |
| KOFIA OpenAPI/전자공시 | 자산운용사 공시 fallback, 자동화 고도화 시 선택 적용 |
| KRX 정보데이터시스템 | 시가총액, 거래대금, 거래량, 시장 데이터 |
| KRX KIND | 거래정지, 불성실공시, 시장 공시 모니터링 |
| G2B/나라장터 | 설비·장비 가격, 입찰, 공공조달 reference |
| KIPRIS Plus | 특허/IP 원자료 |
