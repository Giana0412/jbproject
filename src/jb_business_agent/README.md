# JB Business Agent

`JB Business Agent`는 JB금융그룹 공모전 프로젝트의 계열사 정책·업권 여력 검토 Agent다.  
Agent 이름은 항상 **JB Business Agent**로 쓴다. Agent 이름에 `Fit`을 붙이지 않는다.

이 Agent는 최종 승인, 조건부 승인, 유보·보완요청, 부결을 확정하지 않는다.  
계열사별 **preliminary candidate opinion**만 만들고, 최종 판단은 `Auditor`와 `Chair`가 담당한다.

---

## 1. 파이프라인 내 위치

전체 흐름은 아래 순서다.

```text
0. deal_role
1. jb_affiliate_router
1.5. jb_business_law_api
1.6. jb_business_financial_statistics
2. data_intake 11개
3. specialist_agent 11개
4. auditor 4-step
5. chair
6. next-best-action / post-monitoring
```

`JB Business Agent`는 아래 세 축을 결합한다.

```text
1. 계열사별 정책 기준
   affiliate_policy.py

2. 법령·감독규정 정합성
   law_targets.py
   law_api_client.py

3. 금융업권·계열사 여력 데이터
   financial_statistics_targets.py
   financial_statistics_api_client.py
   financial_statistics_flow.py
```

---

## 2. 현재 최신 실행 상태

최신 실행 기준 상태는 정상이다.

```text
flow = financial_statistics_api_client -> jb_business_intake -> jb_business_agent
flow status = completed
financial_statistics_api_client = ok
network_mode = live_discovery_and_sample_fetch
jb_business_intake = BUNDLE_READY
jb_business_agent = PRELIMINARY_POLICY_PRECHECK_READY
domain_label = caution
domain_signal = -0.35
period = 202103 ~ 202603
```

`--fetch-statistics`를 붙여 실행했기 때문에, 단순 discovery만 한 것이 아니라 `statisticsInfoSearch` sample fetch까지 수행했다.

---

## 3. 환경변수 설정

PowerShell 기준 권장 설정은 아래와 같다.

```powershell
cd C:\Agent_6.9
$env:PYTHONPATH = "src"

# 국가법령정보센터 OPEN API
$env:LAW_OPEN_API_OC = "발급받은_OC값"

# 금융통계정보시스템/FISIS OPEN API
$env:FISIS_API_KEY = "발급받은_FISIS_API_KEY"
```

`FISIS_API_KEY`가 기본 이름이다.  
호환용으로 아래 이름도 사용할 수 있다.

```powershell
$env:FSS_OPEN_API_KEY = "발급받은_API_KEY"
$env:FINANCIAL_STATISTICS_API_KEY = "발급받은_API_KEY"
$env:FIN_STATS_API_KEY = "발급받은_API_KEY"
```

API key는 결과 JSON에 원문으로 저장하지 않고 masking된 값만 남긴다.

---

## 4. 권장 실행 명령어

### 4.1 금융통계 자동 flow 실행

아래 명령어 하나로 세 단계가 자동 실행된다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

실행 순서:

```text
1. financial_statistics_api_client
2. jb_business_intake
3. jb_business_agent
```

### 4.2 원자료 sample fetch까지 실행

FISIS `statisticsInfoSearch` sample까지 호출하려면 아래처럼 실행한다.

```powershell
python -m jb_business_agent.financial_statistics_flow `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --fetch-statistics `
  --json
```

최신 정상 실행은 이 모드다.

```text
network_mode = live_discovery_and_sample_fetch
```

### 4.3 기간 수동 지정

기본값은 2021년부터 최신 확정 분기까지다.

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

기본 기간 정책:

```text
term = Q
startBaseMm = 202103
endBaseMm = 최신 확정 분기
period_scope = 2021_to_latest_available
```

---

## 5. 출력 파일

자동 flow 실행 후 핵심 파일은 아래에 생성된다.

```text
data/<field>/<company_dir>/jb_business/financial_statistics_results.json
data/<field>/<company_dir>/jb_business/intake/jb_business_intake_bundle.json
data/<field>/<company_dir>/jb_business/<company_dir>_jb_business_agent_packet.json
data/<field>/<company_dir>/jb_business/jb_business_agent_packet.json
```

네패스 예시:

```text
data/반도체/nepes/jb_business/financial_statistics_results.json
data/반도체/nepes/jb_business/intake/jb_business_intake_bundle.json
data/반도체/nepes/jb_business/nepes_jb_business_agent_packet.json
data/반도체/nepes/jb_business/jb_business_agent_packet.json
```

경로 기준은 `company` 표시명인 `네패스`가 아니라 `company_dir`인 `nepes`다.  
기존 `네패스` 경로는 fallback 읽기용으로만 둔다.

---

## 6. 주요 파일별 역할

### 6.1 `affiliate_policy.py`

계열사별 후보 판단 기준을 담는다.

```text
전북은행 / 광주은행
- 은행 기업여신 관점
- 승인 후보 / 조건부 승인 후보 / 유보·보완요청 후보 / 부결 후보

JB우리캐피탈
- 설비금융·리스 관점

JB자산운용
- 포트폴리오 편입 관점

JB인베스트먼트
- 벤처·전략투자 관점

JB금융지주
- 그룹 전략 배분 / 공동검토 / 내부통제 관점
```

이 파일은 최종 판단을 하지 않는다. 후보 기준만 제공한다.

### 6.2 `law_targets.py`

국가법령정보센터 API 또는 manual/internal reference로 확인할 정책 target을 정의한다.

```text
전북은행 / 광주은행
- 은행업감독업무시행세칙 제48조

JB우리캐피탈
- 여신전문금융업감독규정

JB자산운용
- 금융투자회사 컴플라이언스 매뉴얼

JB인베스트먼트
- 기술/IP·시장성·사업화·회수 가능성 기반 전략투자 검토 기준

JB금융지주
- 금융지주회사법 시행령 제11조
- 내부통제규정 및 그룹 위험관리 기준
```

### 6.3 `law_api_client.py`

법령·감독규정 metadata를 조회한다.

주요 기능:

```text
- LAW_OPEN_API_OC 환경변수 사용
- fallback search
- selected_item 정확 선택
- source_refs 생성
- API key masking
- data/<field>/<company_dir>/jb_business/law_api_results.json 저장
```

### 6.4 `financial_statistics_targets.py`

FISIS에서 어떤 업권 데이터를 수집할지 정의한다.

법령 정합성이 아니라, 계열사의 업권 여력과 금융환경을 보강하는 용도다.

```text
전북은행 / 광주은행
- 은행권 대출 건전성
- 연체율
- 유동성
- 자본적정성
- 고정이하여신
- 유형별 대출채권 후보

JB우리캐피탈
- 비카드여전사 재무상태표
- 신용카드사 재무상태표 참고
- 여전업 자산건전성
- 여전업 대출·리스 운용 현황

JB자산운용
- 자산운용사 재무상태
- 자산운용업권 안정성

JB인베스트먼트
- FISIS 직접 target 없음
- Tech/IP, Customer Contract, Valuation, Risk, Market Agent 결과 중심

JB금융지주
- 금융지주/금융그룹 자산 규모
- 자본 구조
- 연결 안정성
- 계열사 확장 여력
```

### 6.5 `financial_statistics_api_client.py`

FISIS Open API를 호출한다.

주요 기능:

```text
- companySearch
- statisticsListSearch
- statisticsInfoSearch sample fetch
- 2021년부터 최신 확정 분기까지 기간 설정
- FISIS_API_KEY masking
- financial_statistics_results.json 저장
```

### 6.6 `financial_statistics_flow.py`

아래 세 단계를 자동으로 연결한다.

```text
financial_statistics_api_client
→ jb_business_intake
→ jb_business_agent
```

### 6.7 `schemas.py`

JB Business Agent packet schema를 고정한다.

중요 고정값:

```text
agent = jb_business
agent_display_name = JB Business Agent
final_decision_allowed = false
agent_makes_final_decision = false
auditor_final_decision_owner = true
chair_final_report_owner = true
```

### 6.8 `rules.py`

`jb_business_intake_bundle.json`을 읽어 계열사별 후보 의견을 만든다.

생성되는 주요 필드:

```text
routing_alignment
affiliate_policy_precheck
law_policy_alignment
financial_statistics_alignment
metric_snapshots
key_findings
key_risks
condition_candidates
required_followups
data_gaps
dma_inputs
```

`jb_business` 자기 자신은 specialist coverage와 missing check에서 제외한다.

### 6.9 `runner.py`

실제 Agent packet을 생성한다.

```powershell
python -m jb_business_agent.runner `
  --company-dir nepes `
  --company 네패스 `
  --field 반도체 `
  --json
```

---

## 7. 최신 FISIS 수집 결과 요약

최신 실행은 `--fetch-statistics` 포함 실행이다.

```text
network_mode = live_discovery_and_sample_fetch
period = 202103 ~ 202603
success_count = 5
no_hit_count = 0
manual_reference_targets = 1
```

manual reference target은 `JB인베스트먼트`다.  
전략투자 판단은 FISIS 직접 수치보다 Tech/IP, 고객사, 회수전략, valuation, risk Agent 결과가 중심이기 때문이다.

### 7.1 전체 수집량

| 항목 | 값 |
|---|---:|
| FISIS 직접 조회 target | 5개 |
| manual reference target | 1개 |
| companySearch 호출 | 11회 |
| companySearch total_count 합산 | 1574개 |
| companySearch 저장 row | 88개 |
| statisticsListSearch 호출 | 37회 |
| statisticsListSearch total_count 합산 | 385개 |
| statisticsListSearch 저장 row/source_ref | 213개 |
| metric group | 24개 |
| matched metric group | 22개 |
| missing metric group | 2개 |
| metric match item | 71개 |
| statisticsInfoSearch sample 호출 | 31회 |
| statisticsInfoSearch total_count 합산 | 12396개 |
| statisticsInfoSearch 저장 sample row | 136개 |
| data_gaps | 18건 |

`statisticsInfoSearch total_count`는 FISIS에서 해당 조건으로 조회 가능한 전체 원자료 건수다.  
현재 저장 row는 sample 확인용으로 제한 저장한 값이다.

### 7.2 계열사별 수집량

표기 방식:

```text
companySearch = 호출수 / total_count / 저장 row
statisticsListSearch = 호출수 / total_count / 저장 row
metric = 전체 / matched / missing
sample = 호출수 / total_count / 저장 row
```

| 계열사 | companySearch | statisticsListSearch | metric | match item | source_ref | statisticsInfoSearch sample | 주요 gap |
|---|---:|---:|---:|---:|---:|---:|---|
| 전북은행 | 1/34/8 | 3/46/22 | 7/6/1 | 11 | 22 | 8/6180/64 | 전북은행: FISIS matched statistics list 없음 - 유형별 대출채권 |
| 광주은행 | 1/34/8 | 3/46/22 | 7/6/1 | 11 | 22 | 8/6180/64 | 광주은행: FISIS matched statistics list 없음 - 유형별 대출채권 |
| JB우리캐피탈 | 4/283/32 | 12/107/60 | 4/4/0 | 19 | 60 | 8/0/0 | JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK003; JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SK004; JB우리캐피탈: statisticsInfoSearch sample no rows for financeCd=0010239, listNo=SC003; ... 외 5건 |
| JB자산운용 | 1/557/8 | 3/37/21 | 2/2/0 | 10 | 21 | 3/36/8 | JB자산운용: statisticsInfoSearch sample no rows for financeCd=0020349, listNo=SG002; JB자산운용: statisticsInfoSearch sample no rows for financeCd=0020349, listNo=SG004 |
| JB금융지주 | 4/666/32 | 16/149/88 | 4/4/0 | 20 | 88 | 4/0/0 | JB금융지주: FISIS statisticsListSearch no rows for partDiv=L, smlDiv=D; JB금융지주: FISIS statisticsListSearch no rows for partDiv=G, smlDiv=P; JB금융지주: statisticsInfoSearch sample no rows for financeCd=0011328, listNo=SL003; ... 외 3건 |

### 7.3 sample fetch 해석

| 계열사 | sample 호출 | sample total_count | 저장 sample row | 원자료 row 있는 sample | 원자료 row 없는 sample |
|---|---:|---:|---:|---:|---:|
| 전북은행 | 8 | 6180 | 64 | 8 | 0 |
| 광주은행 | 8 | 6180 | 64 | 8 | 0 |
| JB우리캐피탈 | 8 | 0 | 0 | 0 | 8 |
| JB자산운용 | 3 | 36 | 8 | 1 | 2 |
| JB금융지주 | 4 | 0 | 0 | 0 | 4 |

주의할 점:

```text
- source_refs는 statisticsListSearch에서 확보한 통계표 후보 metadata다.
- statistics_samples는 statisticsInfoSearch로 가져온 sample 원자료다.
- 일부 여전업권/금융지주 sample은 total_count=0으로 나올 수 있다.
- 이 경우 source_ref는 존재하지만 해당 financeCd/listNo 조합의 sample 원자료가 없다는 뜻이다.
- 따라서 Auditor에는 source_ref_available과 sample_no_rows를 구분해서 넘겨야 한다.
```

---

## 8. 계열사별 활용 목적

### 8.1 전북은행 / 광주은행

활용 목적:

```text
딥테크 기업여신 검토 시 은행권의 현재 대출 건전성, 연체율, 유동성,
자본적정성, 고정이하여신 환경을 같이 반영한다.
```

수집된 대표 통계표:

```text
SA003 요약재무상태표(자산-은행계정)
SA004 요약재무상태표(부채 및 자본-은행계정)
SA014 자본적정성
SA015 여신건전성
SA018 유동성
SA040 연체율
SA041 여신종별 고정이하여신
```

활용 위치:

```text
- affiliate_policy_precheck
- financial_statistics_alignment
- industry_capacity
- Auditor Step 3 Policy/Affiliate Fit
```

현재 gap:

```text
- 유형별 대출채권에 직접 매칭되는 FISIS statistics list가 없음
```

### 8.2 JB우리캐피탈

활용 목적:

```text
반도체 설비투자, 장비금융, 리스 구조를 검토할 때
여전업권 재무상태, 자산건전성, 대출·리스 운용 환경을 반영한다.
```

수집된 대표 통계표:

```text
비카드여전사 재무상태표 후보
신용카드사 재무상태표 참고 후보
여전업 자산건전성 후보
대출·리스 운용 현황 후보
```

현재 해석:

```text
- statisticsListSearch metadata는 확보됨
- selected financeCd/listNo 조합의 sample 원자료는 일부 또는 전부 no rows
- 따라서 현재는 source_ref 기반 업권 통계표 후보로 활용하고,
  실제 수치 해석은 추가 financeCd/listNo 보정 이후 강화하는 것이 안전함
```

활용 위치:

```text
- JB우리캐피탈 설비금융·리스 후보 의견
- required_followups
- data_gaps
- Auditor Step 3
```

### 8.3 JB자산운용

활용 목적:

```text
포트폴리오 편입 후보 검토 시 자산운용업권의 재무상태와 안정성 context를 보강한다.
```

현재 결과:

```text
- 자산운용업권 source_ref 확보
- 일부 statisticsInfoSearch sample row 확보
- 일부 listNo sample no rows 존재
```

활용 위치:

```text
- financial_statistics_alignment
- industry_capacity
- liquidity / valuation / market / risk Agent 결과와 연결
```

### 8.4 JB인베스트먼트

활용 목적:

```text
전략투자 판단은 FISIS 직접 수치보다 기술/IP, 고객사, 사업화,
valuation, 회수 가능성, risk Agent 결과가 중심이다.
```

현재 처리:

```text
- FISIS direct target 없음
- manual_reference_targets로 관리
- tech, customer_contract, valuation, liquidity, risk, market, macro Agent와 연결
```

### 8.5 JB금융지주

활용 목적:

```text
그룹 차원의 자산 규모, 자본 구조, 연결 안정성, 계열사 확장 여력,
계열사 배분, 그룹 관제 필요성을 검토한다.
```

현재 해석:

```text
- 금융지주/국내은행/리스/여전업권 등 source_ref metadata 확보
- selected financeCd/listNo 조합의 sample 원자료는 no rows가 있음
- source_ref는 group capacity context 후보로 사용
- 실제 그룹 수치 해석은 financeCd/listNo 보정 또는 별도 공시/DART 연결로 보강 필요
```

---

## 9. Agent packet 해석

최신 Agent packet 상태:

```text
status = PRELIMINARY_POLICY_PRECHECK_READY
domain_label = caution
domain_signal = -0.35
```

계열사별 후보 의견:

```text
전북은행 = 유보·보완요청 후보
광주은행 = 유보·보완요청 후보
JB우리캐피탈 = 유보·보완요청 후보
JB자산운용 = 유보·보완요청 후보
JB인베스트먼트 = 유보·보완요청 후보
JB금융지주 = 조건부 승인 후보
```

이 후보 의견은 최종 판단이 아니다.  
Auditor가 Step 3과 Step 4에서 다른 Agent 결과와 함께 최종 정리한다.

최신 key findings:

```text
- 전체 계열사 후보 6개에 대해 preliminary candidate opinion 생성
- active 라우팅 계열사 4개: JB우리캐피탈, 전북은행, 광주은행, JB금융지주
- 법령/API source_ref 4건 연결
- FISIS source_ref 213건 연결
- Specialist Agent summary coverage 5/10
```

현재 주요 data gaps:

```text
- credit_collateral summary 없음
- facility_leasing summary 없음
- customer_contract summary 없음
- liquidity summary 없음
- risk summary 없음
- 일부 FISIS sample no rows
- 은행권 유형별 대출채권 직접 매칭 부족
```

---

## 10. Auditor Step 3 handoff

Auditor Step 3에서는 아래 필드를 읽어야 한다.

```text
affiliate_policy_precheck
law_policy_alignment
financial_statistics_alignment
routing_alignment
data_gaps
required_followups
dma_inputs
```

해석 원칙:

```text
1. JB Business Agent의 candidate_label은 최종 판단이 아니다.
2. law_policy_alignment는 법령·감독규정 정합성 근거다.
3. financial_statistics_alignment는 업권 여력·금융환경 근거다.
4. source_ref_available과 statisticsInfoSearch sample_no_rows는 구분해야 한다.
5. sample_no_rows는 부정 판단이 아니라 추가 보정 필요 신호다.
6. 최종 승인/조건부/유보/부결은 Auditor만 결정한다.
```

---

## 11. 삭제·정리한 내용

이번 README 기준으로 아래 표현과 오래된 설명을 정리했다.

```text
삭제/정리:
- JB Business/Fit Agent라는 Agent 이름
- discovery_only 기준으로 sample row가 0개라고 설명하던 오래된 내용
- FISIS가 법령 정합성을 판단한다는 오해 가능 문구
- JB Business Agent가 최종 승인/부결을 내리는 것처럼 보이는 표현
- company 표시명 경로를 기준 경로처럼 설명하던 문구
```

현재 공식 표현:

```text
JB Business Agent
jb_business
company_dir 기준 경로
preliminary candidate opinion
Auditor final decision owner
```

---

## 12. QA 체크리스트

실행 후 아래를 확인한다.

```text
[ ] flow status = completed
[ ] financial_statistics_api_client.status = ok
[ ] network_mode = live_discovery_and_sample_fetch
[ ] period.startBaseMm = 202103
[ ] period.endBaseMm = 최신 확정 분기
[ ] jb_business_intake.status = BUNDLE_READY
[ ] financial_statistics_results_found = true
[ ] jb_business_agent.status = PRELIMINARY_POLICY_PRECHECK_READY
[ ] agent_display_name = JB Business Agent
[ ] source_refs에 API key 원문이 없음
[ ] company_dir 기준 경로로 출력됨
[ ] JB Business Agent가 최종 판단 문구를 쓰지 않음
```

---

## 13. 다음 개발 단계

다음 개발은 Auditor다.

```text
Auditor Step 3 Policy/Affiliate Fit
- affiliate_policy_precheck 읽기
- law_policy_alignment 읽기
- financial_statistics_alignment 읽기
- routing_alignment 읽기
- data_gaps / required_followups 읽기

Auditor Step 4 DMA Reconciliation
- jb_business dma_inputs 반영

Chair
- Auditor 최종 판단과 JB Business 후보 의견 구분 표시
```
