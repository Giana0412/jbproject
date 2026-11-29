# JB Future Deal Screening AI

**Multi-agent LLM system that screens listed deep-tech companies for JB Financial Group's affiliates** — bank lending, capital/leasing, asset management, venture investment and the holding company. Built for the JB Financial Group competition, extending a multi-agent project I led as Team Lead in the Multicampus finance bootcamp (2026).

**Pipeline**

```
Deal Role Lens → Affiliate Router → 11 Data Intakes → 11 Specialist Agents
   → First Auditor (4-step validation, Dynamic Model Averaging) → Chair → Next-Best-Action / Monitoring
```

- **Deal Role Lens** classifies each case first (corporate loan, equipment leasing, portfolio inclusion, venture investment, receivables / supply-chain finance, group allocation) and routes it to the relevant affiliate's perspective
- **Specialist agents** each analyse one domain only and return a domain signal — they never approve or reject. Every number carries value, unit, period, formula and source; missing data is flagged and turned into follow-up requests instead of a higher score
- **Auditor + DMA** re-weights the agents dynamically by data quality and affiliate objective
- **Chair** produces a readable opinion: approve / conditional / hold / request more / reject, with key evidence, risks and a due-diligence checklist
- Output: a 30-company screening dashboard, per-company reports, and affiliate-level recommendations with legal / internal-control references

**My role:** PM in a team of four. Built the credit, facility, customer and liquidity agents and the DMA-based evaluation (redefined F1 scoring, DMA extension).

**Stack:** Python · Gemini API · DART / NTIS data · Google Sheets history store · dashboard

---

> Full documentation below is in Korean. / 아래는 전체 실행 안내(한국어)입니다.

# JB Future Deal Screening AI : JB 금융그룹의 DMA 기반 딥테크 기업 투자/여신 심사 지원 멀티에이전트

## 1. Overview

JB Future Deal Screening AI는 JB금융그룹 계열사의 실제 활용 시나리오를 기준으로, 딥테크 상장기업을 **투자·여신·리스·고객계약·매출채권·공급망금융·포트폴리오 편입·그룹 전략 검토 대상**으로 스크리닝하는 멀티에이전트 프로젝트입니다.

핵심 구조는 **0. Deal Role & Business Opportunity Lens → 1. JB Affiliate Router → 2. Intake 11개 → 3. Specialist Agent 11개 → 4. First Auditor 4-Step 양방향 검증 루프 → 5. Chair → 6. Next-Best-Action / Post-Monitoring**입니다. 0단계는 기업/딜이 기업여신, 설비금융·리스, 포트폴리오 편입, 벤처·전략투자, 고객계약·매출채권·공급망금융, 금융지주 그룹 배분 중 어디에 해당하는지 먼저 분류하고, 1단계는 그 결과를 전북은행·광주은행·JB우리캐피탈·JB자산운용·JB인베스트먼트·JB금융지주 관점으로 연결합니다. 이후 각 Agent는 자기 도메인만 분석하고, **Auditor Step 4의 DMA(Dynamic Model Averaging) 계층**이 자료 품질과 계열사 목적에 따라 동적으로 가중치를 조정합니다. Chair는 최종적으로 사람이 읽기 쉬운 **최종 심사의견 / 추천 계열사 / 승인·조건부 승인·유보·보완요청·부결 / 핵심 근거 / 주요 리스크 / 추가 요청자료**를 정리합니다.

핵심 산출물은 **0단계 Deal Role policy context**, **30개 기업 Deal Screening Dashboard**, **계열사별 추천 후보 리스트**, **기업별 상세 심사 보고서**, **추가 실사 체크리스트**, **계열사별 후속 액션 및 사후관리 경보**, 그리고 **DMA 기반 계열사별 동적 판단 결과**입니다.  
이 README는 최신 구조인 **0-Step Deal Role Lens + JB Affiliate Router + 11 Agents + First Auditor 4-Step Validation + Chair + Next-Best-Action / Post-Monitoring + Google Sheets History Store + Report Quality Evaluation** 기준으로 정리한 실행 안내입니다.

---

## 2. System Architecture

```mermaid
flowchart LR
    %% =========================
    %% 0. Deal Role & Business Opportunity Lens
    %% =========================
    subgraph DRL["0. Deal Role & Business Opportunity Lens"]
      direction TB
      R1["R1<br/>기업여신<br/>Bank Credit"]
      R2["R2<br/>설비금융·리스<br/>Facility & Leasing"]
      R3["R3<br/>포트폴리오 편입<br/>Asset Management"]
      R4["R4<br/>벤처·전략투자<br/>Venture / Strategic"]
      R5["R5<br/>고객계약·공급망금융<br/>Customer Contract / SCF"]
      R6["R6<br/>금융지주 그룹 배분<br/>Group Allocation"]
      PC["policy_context<br/>primary_role / secondary_roles<br/>required_evidence / hard_gate_risks"]
      R1 --> PC
      R2 --> PC
      R3 --> PC
      R4 --> PC
      R5 --> PC
      R6 --> PC
    end

    %% =========================
    %% 1. JB Affiliate Router
    %% =========================
    subgraph JBR["1. JB Affiliate Router"]
      direction TB
      ROUTER["계열사 후보·공동검토 라우팅"]
      JBB["전북은행<br/>기업여신"]
      JBG["광주은행<br/>기업여신"]
      JBC["JB우리캐피탈<br/>설비금융·리스"]
      JBA["JB자산운용<br/>포트폴리오 편입"]
      JBI["JB인베스트먼트<br/>전략투자·회수"]
      JBH["JB금융지주<br/>전략·리스크·계열사 배분"]
      ROUTER --> JBB
      ROUTER --> JBG
      ROUTER --> JBC
      ROUTER --> JBA
      ROUTER --> JBI
      ROUTER --> JBH
    end

    %% =========================
    %% 2. Intake 11개
    %% =========================
    subgraph IN["2. Intake 11개: 중복 없는 데이터 소유권"]
      direction TB
      IF["Finance<br/>재무·상환재원"]
      IFL["Facility & Leasing<br/>CAPEX·설비·G2B"]
      IL["Liquidity<br/>KRX 유동성·변동성"]
      IR["Risk<br/>공시·소송·제재"]
      IM["Macro<br/>금리·환율·업황"]
      IJB["JB Business<br/>FISIS/DIVA·법령·계열사 여력"]
      ICC["Credit & Collateral<br/>담보·보증·우발"]
      ICU["Customer Contract<br/>고객사·수주·매출채권·SCF"]
      IT["Tech/IP<br/>특허·기술·사업화"]
      IV["Valuation<br/>멀티플·희석·회수"]
      IMK["Market Excel-only<br/>_sector_common/market"]
    end

    %% =========================
    %% 3. Specialist Agent 11개
    %% =========================
    subgraph AG["3. Specialist Agent 11개: DMA 입력용 domain_signal / label_distribution 산출"]
      direction TB
      AF["Finance Agent"]
      AFL["Facility & Leasing Agent"]
      AL["Liquidity Agent"]
      AR["Risk Agent"]
      AM["Macro Agent"]
      AJB["JB Business Agent"]
      ACC["Credit & Collateral Agent"]
      ACU["Customer Contract Agent<br/>R5 핵심 Agent"]
      AT["Tech/IP Agent"]
      AV["Valuation Agent"]
      AMK["Market Agent<br/>Excel-only"]
    end

    %% =========================
    %% 4. Auditor 4-Step
    %% =========================
    subgraph AU["4. Auditor 4-Step: Agent와 양방향 보완 루프"]
      direction LR
      AU1["Step 1<br/>Data Integrity<br/>형식·범위·출처 검증"]
      AU2["Step 2<br/>Domain Logic<br/>수치·공식·도메인 논리 검증"]
      AU3["Step 3<br/>Policy / Affiliate Fit<br/>계열사·법령·보완요청 검증"]
      AU4["Step 4<br/>DMA Reconciliation<br/>동적 가중치·최종 라벨 조정"]
      AU1 --> AU2 --> AU3 --> AU4
    end

    %% =========================
    %% 5. Chair
    %% =========================
    CH["5. Chair<br/>계열사별 심사의견<br/>리뷰·조건·추가 요청자료<br/>최종 라벨 설명"]

    %% =========================
    %% 6. Next-Best-Action / Post-Monitoring
    %% =========================
    NBA["6. Next-Best-Action / Post-Monitoring<br/>계열사별 후속 액션<br/>사후관리 경보<br/>추가자료 요청<br/>공동검토 플로우"]

    %% =========================
    %% 0 → 1
    %% =========================
    PC --> ROUTER

    %% =========================
    %% 1 → 2: 계열사 관점별 Intake 연결
    %% =========================
    JBB --> IF
    JBB --> ICC
    JBB --> ICU
    JBB --> IR

    JBG --> IF
    JBG --> ICC
    JBG --> ICU
    JBG --> IR

    JBC --> IFL
    JBC --> IF
    JBC --> ICC
    JBC --> ICU
    JBC --> IR

    JBA --> IL
    JBA --> IV
    JBA --> IR
    JBA --> IMK

    JBI --> IT
    JBI --> ICU
    JBI --> IV
    JBI --> IR

    JBH --> IJB
    JBH --> IM
    JBH --> IR
    JBH --> ICU

    %% =========================
    %% 2 → 3: Intake → Agent 1:1 연결
    %% =========================
    IF --> AF
    IFL --> AFL
    IL --> AL
    IR --> AR
    IM --> AM
    IJB --> AJB
    ICC --> ACC
    ICU --> ACU
    IT --> AT
    IV --> AV
    IMK --> AMK

    %% =========================
    %% 3 ↔ 4: Agent ↔ Auditor Step 1 양방향 검증
    %% =========================
    AF <--> AU1
    AFL <--> AU1
    AL <--> AU1
    AR <--> AU1
    AM <--> AU1
    AJB <--> AU1
    ACC <--> AU1
    ACU <--> AU1
    AT <--> AU1
    AV <--> AU1
    AMK <--> AU1

    %% =========================
    %% 4 → 5 → 6
    %% =========================
    AU4 --> CH
    CH --> NBA
```

위 구조는 최신 7단계 흐름에 맞춰 README용 순서도를 다시 정렬한 것입니다.  
핵심 흐름은 **0. Deal Role & Business Opportunity Lens → 1. JB Affiliate Router → 2. Intake 11개 → 3. Specialist Agent 11개 → 4. Auditor 4-Step → 5. Chair → 6. Next-Best-Action / Post-Monitoring**입니다.  
0단계는 최종 승인 판단을 하지 않고 `policy_context`만 생성하며, 1단계는 이 `policy_context`를 JB 계열사 후보와 공동검토 흐름으로 연결합니다. 이후 각 Agent가 Auditor Step 1으로 개별 연결되고, Auditor가 DMA 기반으로 검증 결과를 Chair에 전달하며, Chair는 후속 액션과 사후관리 경보까지 이어지는 구조입니다.

### 2-1. 0단계 Role Lens / JB Affiliate Router 매핑

| Role | 업무 질문 | 1차 계열사 후보 | 주요 연결 Agent |
|---|---|---|---|
| R1. Bank Credit Screening | 이 기업은 빌린 돈을 상환할 수 있는가? | 전북은행, 광주은행 | Finance, Credit & Collateral, Customer Contract, Risk |
| R2. Facility & Leasing Finance | 금융 가능한 설비자산이 있고 회수 가능한가? | JB우리캐피탈 | Facility & Leasing, Finance, Credit & Collateral, Risk |
| R3. Asset Management Portfolio Fit | 펀드가 실제로 사고팔 수 있고 위험 한도 내에 있는가? | JB자산운용 | Liquidity, Valuation, Risk, Market |
| R4. Venture & Strategic Investment | 기술이 사업화되고 투자 회수 가능성이 있는가? | JB인베스트먼트 | Tech/IP, Customer Contract, Valuation, Market, Risk |
| R5. Customer Contract & Supply Chain Finance | 고객사·수주·장기공급계약·매출채권을 근거로 운전자금, 매출채권 금융, 팩토링/역팩토링, 공급망금융 대상으로 볼 수 있는가? | 전북은행, 광주은행, JB우리캐피탈 / 필요 시 JB금융지주 공동검토 | Customer Contract, Finance, Credit & Collateral, Risk, JB Business |
| R6. Group Strategic Allocation | 어느 계열사가 주관하고 공동검토해야 하는가? | JB금융지주 | JB Business, Risk, Macro, 전체 Specialist Agent |

> **R5 추가 이유**: 기존 11개 Agent 중 Customer Contract Agent가 고객사·수주·매출채권 회수 가능성을 담당하고 있었지만, 0단계 Role Lens에는 이를 독립적으로 받아주는 업무 역할이 없었습니다. R5는 단순 영업현황 확인이 아니라 **매출채권 기반 운전자금, 팩토링/역팩토링, 공급망금융, 구매확약·장기공급계약 기반 여신 가능성**을 별도 판단축으로 분리합니다. 따라서 R1 기업여신이 “기업 자체의 상환능력”을 보더라도, R5는 “계약·매출채권·구매자 신용을 통해 금융구조를 만들 수 있는가”를 별도로 검토합니다.

### 2-2. 11개 Intake / Agent 매핑

| Intake | Agent | 역할 |
|---|---|---|
| Finance Intake | Finance Agent | 재무 안정성, 상환능력, 차입금 구조 |
| Facility & Leasing Intake | Facility & Leasing Agent | CAPEX, 설비금융, 리스 가능성 |
| Liquidity Intake | Liquidity Agent | 거래대금, 시총, 변동성, 편입 가능성 |
| Risk Intake | Risk Agent | 공시, 감사의견, 소송, 제재, 거래정지 |
| Macro Intake | Macro Agent | 금리, 환율, 경기, 정책, 업황 |
| JB Business Intake | JB Business Agent | 계열사별 심사 기준, 업권 여력, 최적 계열사 배분 |
| Credit & Collateral Intake | Credit & Collateral Agent | 담보, 보증, 우발채무, 신용보강 |
| Customer Contract Intake | Customer Contract Agent | **R5 핵심 Intake/Agent**: 고객사, 수주, 장기공급계약, 매출채권 회수 가능성, 팩토링·역팩토링·공급망금융 검토 |
| Tech/IP Intake | Tech/IP Agent | 특허, 기술성, 사업화, 기술 차별성 |
| Valuation Intake | Valuation Agent | 멀티플, 내재가치, 희석, 회수전략 |
| Market Intake | Market Agent | 섹터 시장/업황 분석 (Excel-only) |

> **R5와 11개 Agent의 연결 방식**: R5는 신규 Agent를 추가하는 것이 아니라, 기존 **Customer Contract Intake / Customer Contract Agent**를 0단계 Role Lens에서 독립적으로 호출하는 구조입니다. Customer Contract Agent는 고객사·수주·장기공급계약·매출채권을 1차로 확인하고, Finance Agent는 운전자본·현금흐름·상환재원을 검증하며, Credit & Collateral Agent는 매출채권·보증·담보·신용보강 가능성을 확인합니다. Risk Agent는 계약 상대방, 공시, 소송, 감사의견, 회수 지연 리스크를 점검하고, JB Business Agent는 전북은행·광주은행·JB우리캐피탈·JB금융지주 중 어떤 계열사가 주관하거나 공동검토해야 하는지 라우팅합니다.

---

## 3. 처음 실행 전 환경 설정

PowerShell 기준입니다.

```powershell
cd C:\path\to\team-a
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
```

가상환경 활성화:

```powershell
.\.venv\Scripts\Activate.ps1
```

가상환경이 없으면:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`.env`에는 실제 키 값을 넣되 GitHub에 올리지 않습니다. 키 이름은 유지하고 실제 값은 공유하지 마세요.

```text
DART_API_KEY=...
OPEN_DART_API_KEY=...        # 일부 intake는 DART_API_KEY를 자동 대체로 사용 가능
PARALLEL_LLM_PROVIDER=gemini  # 11개 Agent 공통
NVIDIA_PARALLEL_API_KEY=...
NVIDIA_API_KEY=...
KIPRIS_PLUS_API_KEY=...
NEWS_API_KEY=...
FRED_API_KEY=...
MARKET_WORKBOOK_URL=...      # 필요한 경우 raw GitHub URL, 코드 하드코딩 금지

ALPHAPROVE_HISTORY_BACKEND=sheets
ALPHAPROVE_HISTORY_SPREADSHEET_ID=...
ALPHAPROVE_GOOGLE_SERVICE_ACCOUNT_FILE=C:\path\to\team-a\secrets\service_account.json
```

---

## 4. Semiconductor Universe

JB Future Deal Screening AI는 초기 검증 단계에서 5개 대표 기업으로 파이프라인을 검증한 뒤, 최신 DMA 백테스트와 성능평가에서는 **반도체 30개 기업 Universe**로 평가 대상을 확장했습니다.

30개 기업은 단순 종목 나열이 아니라 반도체 밸류체인 내 역할을 기준으로 **종합반도체·파운드리, 팹리스·설계, 반도체 장비, 반도체 소재·부품, 후공정·테스트** 영역으로 구분했습니다. 이 구조를 사용하면 특정 섹터나 기업군에 편향되지 않고, 각 에이전트의 투자 신호와 DMA 가중치가 다양한 반도체 세부 업종에서 어떻게 작동하는지 비교할 수 있습니다.

```mermaid
flowchart TD
    U["반도체 30개 기업 Universe"]

    U --> A["종합반도체·파운드리"]
    U --> B["팹리스·설계"]
    U --> C["반도체 장비"]
    U --> D["반도체 소재·부품"]
    U --> E["후공정·테스트"]

    A --> A1["DB하이텍<br/>dbhitek"]

    B --> B1["LX세미콘<br/>lxsemicon"]
    B --> B2["제주반도체<br/>jeju_semicon"]
    B --> B3["어보브반도체<br/>abov"]
    B --> B4["텔레칩스<br/>telechips"]
    B --> B5["코아시아<br/>coasia"]
    B --> B6["가온칩스<br/>gaochips"]

    C --> C1["한미반도체<br/>hanmi"]
    C --> C2["원익IPS<br/>wonik_ips"]
    C --> C3["유진테크<br/>eugene_tech"]
    C --> C4["피에스케이<br/>psk"]
    C --> C5["테스<br/>tes"]
    C --> C6["GST<br/>gst"]
    C --> C7["에스티아이<br/>sti"]
    C --> C8["넥스틴<br/>nextin"]

    D --> D1["한솔케미칼<br/>hansol"]
    D --> D2["덕산테코피아<br/>duksan"]
    D --> D3["엘티씨<br/>ltc"]
    D --> D4["미코<br/>mico"]
    D --> D5["솔브레인<br/>soulbrain"]
    D --> D6["동진쎄미켐<br/>dongjin_semichem"]
    D --> D7["원익머트리얼즈<br/>wonik_materials"]
    D --> D8["이엔에프테크놀로지<br/>enf_tech"]
    D --> D9["티씨케이<br/>tck"]
    D --> D10["월덱스<br/>woldex"]

    E --> E1["네패스<br/>nepes"]
    E --> E2["SFA반도체<br/>sfa_semicon"]
    E --> E3["두산테스나<br/>doosan_tesna"]
    E --> E4["ISC<br/>isc"]
    E --> E5["리노공업<br/>leeno"]
```

| 구분 | 포함 기업 |
|---|---|
| 종합반도체·파운드리 | DB하이텍 |
| 팹리스·설계 | LX세미콘, 제주반도체, 어보브반도체, 텔레칩스, 코아시아, 가온칩스 |
| 반도체 장비 | 한미반도체, 원익IPS, 유진테크, 피에스케이, 테스, GST, 에스티아이, 넥스틴 |
| 반도체 소재·부품 | 한솔케미칼, 덕산테코피아, 엘티씨, 미코, 솔브레인, 동진쎄미켐, 원익머트리얼즈, 이엔에프테크놀로지, 티씨케이, 월덱스 |
| 후공정·테스트 | 네패스, SFA반도체, 두산테스나, ISC, 리노공업 |

실행 기준 Universe 파일은 다음 경로를 사용합니다.

```text
data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv
```

---

## 5. 가장 권장되는 실행 방식

### 5-1. 단일 기업 전체 파이프라인

```powershell
python main.py pipeline --company-dir sfa --company "SFA반도체"
```

논리 실행 순서:

```text
deal_role_policy_context → JB Affiliate Router → data_intake → finance/facility_leasing/liquidity/risk/macro/jb_business/credit_collateral/customer_contract/tech/valuation/market → auditor → chair → next_best_action/post_monitoring
```

---

## 6. 5개 반도체 기업 전체 파이프라인 실행

가장 단순한 방식:

```powershell
python main.py pipeline --company-dir nepes --company "네패스" --fail-open
python main.py pipeline --company-dir hanmi --company "한미반도체" --fail-open
python main.py pipeline --company-dir hansol --company "한솔케미칼" --fail-open
python main.py pipeline --company-dir duksan --company "덕산테코피아" --fail-open
python main.py pipeline --company-dir ltc --company "엘티씨" --fail-open
```

PowerShell 반복 실행:

```powershell
$companies = @(
  @{dir="nepes";  name="네패스"},
  @{dir="hanmi";  name="한미반도체"},
  @{dir="hansol"; name="한솔케미칼"},
  @{dir="duksan"; name="덕산테코피아"},
  @{dir="ltc";    name="엘티씨"}
)

foreach ($c in $companies) {
  python main.py pipeline --company-dir $c.dir --company $c.name --fail-open
}
```

---

## 7. 5개 기업을 에이전트별로 일괄 실행

Data Intake만 일괄:

```powershell
$companies = @(
  @{dir="nepes";  name="네패스"},
  @{dir="hanmi";  name="한미반도체"},
  @{dir="hansol"; name="한솔케미칼"},
  @{dir="duksan"; name="덕산테코피아"},
  @{dir="ltc";    name="엘티씨"}
)

foreach ($c in $companies) {
  python main.py data-intake --company-dir $c.dir --company $c.name
}
```

11개 Agent만 일괄:

```powershell
foreach ($c in $companies) {
  python main.py finance --company-dir $c.dir --company $c.name
  python main.py facility-leasing --company-dir $c.dir --company $c.name
  python main.py liquidity --company-dir $c.dir --company $c.name
  python main.py risk --company-dir $c.dir --company $c.name
  python main.py macro --company-dir $c.dir --company $c.name
  python main.py jb-business --company-dir $c.dir --company $c.name
  python main.py credit-collateral --company-dir $c.dir --company $c.name
  python main.py customer-contract --company-dir $c.dir --company $c.name
  python main.py tech --company-dir $c.dir --company-name $c.name
  python main.py valuation --company-dir $c.dir --company $c.name
  python main.py market --company-dir $c.dir --company $c.name
}
```

Auditor + Chair만 일괄:

```powershell
foreach ($c in $companies) {
  python main.py auditor --company-dir $c.dir --company $c.name --json --fail-open
  python main.py chair --company-dir $c.dir --company $c.name
}
```

Valuation만 5개 기업 일괄:

```powershell
foreach ($c in $companies) {
  python main.py valuation-intake --company-dir $c.dir --company $c.name
  python main.py valuation --company-dir $c.dir --company $c.name
}

python .\scripts\check_valuation_5companies.py
```

---

## 8. 산출물 경로 규칙

JB Future Deal Screening AI의 `data` 폴더는 **공통 범위**에 따라 3단계로 나눕니다.  
핵심 원칙은 “여러 산업·딥테크 기업에 공통인 것 → `_global_common`”, “반도체 섹터 전체에 공통인 것 → `_sector_common`”, “한 회사의 모든 에이전트가 같이 쓰는 것 → `_company_common`”입니다.

| 구분 | 경로 | 의미 | 대표 내용 |
|---|---|---|---|
| Global Common | `data\_global_common\` | 딥테크 상장기업 전체에 공통으로 쓰는 데이터 | 거시경제 공통지표, VKOSPI, 투자경고종목, 공통 macro CSV |
| Sector Common | `data\반도체\_sector_common\` | 반도체 분야 기업 전체에 공통으로 쓰는 데이터 | 30개 Universe, 섹터 공통 market CSV, issue/market 원천 엑셀, tech/valuation 템플릿, 공용 scripts |
| Company Common | `data\반도체\<company_dir>\_company_common\` | 특정 회사의 모든 에이전트가 공유하는 회사 기준 정보 | `company.yaml`, 종목코드, DART 코드, 회사 메타데이터 |
| Agent Output | `data\반도체\<company_dir>\<agent>\` | 개별 에이전트가 생성한 회사별 산출물 | finance, market, tech, valuation, issue, macro, auditor, chair 결과 |

전체 권장 구조는 아래와 같습니다.

```text
data\
  _global_common\                         # 딥테크 기업 전체 통용 공통 데이터
    macro\                                # 전체 기업 공통 거시경제 원천/가공 데이터
      debug\
      macro_공통_YYYYMMDD.csv
      macro_월별_YYYYMMDD.csv
      macro_일별_YYYYMMDD.csv
    vkospi.csv
    warning_data.csv
    warning_data.json
    투자경고종목.csv

  반도체\                                 # 반도체 섹터 데이터 루트
    _sector_common\                       # 반도체 기업 전체 통용 공통 데이터
      data\                               # 섹터 공통 원천/보조 데이터
        Issue_Integration.xlsx
        Market_통합.xlsx
      source_data\                        # 원천 파일 보관용 위치
      templates\                          # Tech/Valuation 등 공통 템플릿
      universe\                           # 5개/30개 기업 Universe 목록
        universe_30_semiconductor_20260514.csv
      market\                             # market_excel 이동 후 기준 위치
        market_semiconductor_daily.csv
        market_semiconductor_monthly.csv
        market_external_daily_v44.csv
        market_news_attention_daily.csv
        semiconductor_cycle_daily.csv
        semiconductor_cycle_monthly.csv
        _gdelt_cache\
      issue\                              # 이슈 에이전트 섹터 공통 보조 산출물
      macro\                              # 반도체 섹터 공통 macro 보조 산출물
      tech\                               # 특허/IP, 기술평가 섹터 공통 자료
      valuation\                          # 가치평가 섹터 공통 peer/reference 자료
      ml_universe\                        # ML/백테스트용 섹터 공통 Universe 자료
      scripts\                            # 기존 루트 scripts 이동 후 기준 위치
      migration\                          # 데이터 구조 전환/이관 보조 파일
      history_sheets_exports\             # Google Sheets history export CSV

    <company_dir>\                        # 예: nepes, hanmi, hansol 또는 회사명 폴더
      _company_common\                    # 해당 회사의 모든 에이전트가 공유하는 기준 정보
        company.yaml
      deal_role\                          # 0단계 Role Lens policy_context
        deal_role_policy_context.json
        deal_role_policy_context.md
      intake\                             # Data Intake manifest와 원천 수집 결과
        data_intake_manifest.json
      finance\                            # 재무/주가/수익성/현금흐름 분석 결과
      market\                             # 수급·시장·피어·모멘텀 분석 결과
      tech\                               # 기술/IP/Tech-to-Value 분석 결과
      valuation\                          # DCF/WACC/Peer/Football Field 가치평가 결과
      issue\                              # 뉴스·공시·이슈 분석 결과
      macro\                              # 금리·환율·경기·정책 환경 분석 결과
      auditor\                            # First Auditor 검증 결과
        first_auditor\
      chair\                              # 최종 종합 판단과 심사자용 보고서
      next_best_action\                   # 계열사별 후속 액션과 추가자료 요청
      post_monitoring\                    # 사후관리 경보와 모니터링 플래그
      history_replay\                     # 과거 run/snapshot 재현용 보조 산출물
      common\                             # 과거 호환용 공통 산출물 위치가 있으면 유지
```

대표 산출물 경로는 아래를 기준으로 확인합니다.

```text
# 전역 공통 데이터
data\_global_common\macro\macro_공통_YYYYMMDD.csv
data\_global_common\vkospi.csv
data\_global_common\warning_data.csv

# 반도체 섹터 공통 데이터
data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv
data\반도체\_sector_common\market\market_semiconductor_daily.csv
data\반도체\_sector_common\market\market_semiconductor_monthly.csv
data\반도체\_sector_common\scripts\run_monthly_cutoff_pipeline_30.py

# 회사별 공통 정보
data\반도체\네패스\_company_common\company.yaml

# 회사별 0단계 및 에이전트 산출물
data\반도체\네패스\deal_role\deal_role_policy_context.json
data\반도체\네패스\deal_role\deal_role_policy_context.md
data\반도체\네패스\intake\data_intake_manifest.json
data\반도체\네패스\finance\
data\반도체\네패스\market\
data\반도체\네패스\tech\nepes_tech_chair_summary.md
data\반도체\네패스\valuation\nepes_valuation_workbook.xlsx
data\반도체\네패스\valuation\nepes_dashboard_payload.json
data\반도체\네패스\issue\
data\반도체\네패스\macro\
data\반도체\네패스\auditor\first_auditor\
data\반도체\네패스\chair\nepes_chair_report.md
data\반도체\네패스\next_best_action\
data\반도체\네패스\post_monitoring\
```

정리 후에는 아래 예전 경로를 새로 만들지 않는 것을 원칙으로 합니다.

```text
scripts\                                  # 사용 중단 → data\반도체\_sector_common\scripts\ 사용
data\market_excel\                       # 사용 중단 → data\반도체\_sector_common\market\ 사용
```

---

## 9. 30개 기업 실행 업데이트

기존 5개 기업 실행 방식은 그대로 유지하고, 30개 기업으로 확장할 때는 **기업 목록을 먼저 한 곳에 고정한 뒤 동일한 명령을 반복 실행**합니다.

권장 기업 목록 파일 형식은 다음과 같습니다.

```text
data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv
```

CSV 컬럼은 최소한 아래 2개를 포함합니다.

```csv
company_dir,company
nepes,네패스
hanmi,한미반도체
hansol,한솔케미칼
duksan,덕산테코피아
ltc,엘티씨
```

30개 기업 전체를 돌릴 때는 위 CSV에 30개 기업을 모두 넣은 뒤 아래 스크립트를 사용합니다.  
`company_dir`은 폴더명, `company`는 실제 기업명입니다.

---

### 9-1. 30개 기업 목록 불러오기

PowerShell에서 실행합니다.

```powershell
cd C:\path\to\team-a
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\Activate.ps1

$companies = Import-Csv ".\data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"
```

목록이 제대로 읽혔는지 확인합니다.

```powershell
$companies | Format-Table company_dir, company
$companies.Count
```

정상이라면 `30`가 출력되어야 합니다.

---

### 9-2. 30개 기업 전체 파이프라인 실행

가장 단순한 실행 방식입니다.

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[PIPELINE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py pipeline --company-dir $c.company_dir --company $c.company --fail-open
}
```

`--fail-open`은 개발·점검 중 Auditor 실패로 전체 실행이 멈추는 것을 막기 위한 옵션입니다.  
최종 제출용 실행에서는 가능하면 Auditor 기준을 통과시킨 뒤 fail-open 없이 실행합니다.

```powershell
foreach ($c in $companies) {
  python main.py pipeline --company-dir $c.company_dir --company $c.company
}
```

---

### 9-3. 30개 기업 Data Intake만 일괄 실행

전체 agent 실행 전에 원천 데이터만 먼저 모으고 싶을 때 사용합니다.

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[DATA INTAKE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py data-intake --company-dir $c.company_dir --company $c.company
}
```

특정 intake만 실행할 수도 있습니다.

```powershell
foreach ($c in $companies) {
  python main.py data-intake --company-dir $c.company_dir --company $c.company --agents "finance"
}

foreach ($c in $companies) {
  python main.py data-intake --company-dir $c.company_dir --company $c.company --agents "tech"
}

foreach ($c in $companies) {
  python main.py data-intake --company-dir $c.company_dir --company $c.company --agents "valuation"
}

foreach ($c in $companies) {
  python main.py data-intake --company-dir $c.company_dir --company $c.company --agents "macro"
}
```
---

## 10. 30개 기업 권장 실행 순서

30개 기업 전체를 안정적으로 돌릴 때는 아래 순서를 권장합니다.

```text
1. universe_30_semiconductor_20260514.csv 준비
2. deal_role_policy_context 생성
3. JB Affiliate Router에서 계열사 후보와 공동검토 흐름 생성
4. data-intake 전체 또는 agent별 intake 실행
5. finance / facility_leasing / liquidity / risk / macro / jb_business / credit_collateral / customer_contract / tech / valuation / market 실행
6. auditor 4-step 실행
7. chair 실행
8. next_best_action / post_monitoring 결과 확인
9. chair report와 auditor_chair_packet 확인
```

PowerShell 전체 실행 예시는 아래와 같습니다.

```powershell
cd C:\path\to\team-a
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\Activate.ps1

$companies = Import-Csv ".\data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[1/8 DATA INTAKE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"
  python main.py data-intake --company-dir $c.company_dir --company $c.company
}

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[2/8 FINANCE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"
  python main.py finance --company $c.company
}

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[3/8 MARKET] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"
  python main.py market --company-dir $c.company_dir --company $c.company
}

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[4/8 TECH] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"
  python main.py tech --company-dir $c.company_dir --company-name $c.company
}

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[5/8 VALUATION] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"
  python main.py valuation-intake --company-dir $c.company_dir --company $c.company
  python main.py valuation --company-dir $c.company_dir --company $c.company
}

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[6/8 ISSUE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"
  python main.py issue --company-dir $c.company_dir --company $c.company
}

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[7/8 MACRO] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"
  python main.py macro --company-dir $c.company_dir --company $c.company
}

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[8/8 AUDITOR + CHAIR] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"
  python main.py auditor --company-dir $c.company_dir --company $c.company --json --fail-open
  python main.py chair --company-dir $c.company_dir --company $c.company
}
```

## 11. 보고서 품질평가

JB Future Deal Screening AI는 투자 의견의 방향성뿐 아니라, Chair Agent가 생성한 최종 보고서의 품질도 별도로 점검합니다.  
보고서 품질평가는 심사자용 보고서가 충분한 구조, 핵심 근거, 수치 일관성, 가독성, 최종 판단 일관성을 갖추었는지 확인하는 제출 전 점검 단계입니다.

```powershell
python data\반도체\_sector_common\scripts\run_chair_report_quality.py --company-dir nepes --company "네패스"
```

평가 항목은 다음과 같습니다.

| 항목 | 설명 |
|---|---|
| Section Completeness | 재무·시장·기술·가치평가·이슈·거시 분석이 누락 없이 포함되었는지 확인 |
| Evidence Coverage | 주요 판단에 근거 데이터와 에이전트 결과가 반영되었는지 확인 |
| Numeric Consistency | 수치·단위·스케일 표현 오류 여부 확인 |
| Readability | 심사자가 이해할 수 있는 문장 구조와 설명 수준 확인 |
| Final Decision Consistency | 승인 / 조건부 승인 / 유보·보완요청 / 부결 및 DMA posterior signal 해석이 보고서 전체와 일관되는지 확인 |
| Risk Disclosure | 심사 리스크, 데이터 한계, 확인 제한 항목이 보고서에 명확히 고지되었는지 확인 |

예시 결과는 아래처럼 확인합니다.

```text
[Chair Quality] status=PASS score=98.29/100
[Chair Quality] JSON: data\반도체\네패스\chair\quality\chair_report_quality.json
[Chair Quality] MD:   data\반도체\네패스\chair\quality\chair_report_quality.md
```

품질평가 결과는 `PASS`, `REVIEW`, `FAIL` 형태로 확인하며, 최종 제출 전 Chair 보고서의 보완 우선순위를 정하는 데 사용합니다. 

---

## 12. Reference

1. Raftery, A. E., Kárný, M., & Ettler, P. (2010).  
   *Online Prediction Under Model Uncertainty via Dynamic Model Averaging: Application to a Cold Rolling Mill*.  
   **Technometrics, 52**(1), 52–66.  
   https://doi.org/10.1198/TECH.2009.08104

2. Catania, L., & Nonejad, N. (2018).  
   *Dynamic Model Averaging for Practitioners in Economics and Finance: The eDMA Package*.  
   **Journal of Statistical Software, 84**(11), 1–39.  
   https://doi.org/10.18637/jss.v084.i11

3. Koop, G., & Korobilis, D. (2012).  
   *Forecasting Inflation Using Dynamic Model Averaging*.  
   **International Economic Review, 53**(3), 867–886.  
   https://doi.org/10.1111/j.1468-2354.2012.00704.x

4. Fama, E. F., & French, K. R. (1993).  
   *Common Risk Factors in the Returns on Stocks and Bonds*.  
   **Journal of Financial Economics, 33**(1), 3–56.  
   https://doi.org/10.1016/0304-405X(93)90023-5

5. Pesaran, M. H., & Timmermann, A. (1992).  
   *A Simple Nonparametric Test of Predictive Performance*.  
   **Journal of Business & Economic Statistics, 10**(4), 461–465.  
   https://doi.org/10.1080/07350015.1992.10509922

---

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


