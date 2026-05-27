# AlphaProve: 딥테크 상장기업 DMA 기반 가치평가 멀티에이전트 프레임워크

## 1. Overview

AlphaProve는 개인투자자가 직접 해석하기 어려운 딥테크 상장기업의 **재무/주가, 시장 경쟁력, 기술/IP 역량, 독립 가치평가, 뉴스·이슈, 거시환경**을 6개 전문 에이전트가 나누어 분석하고, **First Auditor**와 **Chair Agent**가 검증·통합해 설명 가능한 투자 판단과 대시보드 산출물을 생성하는 프로젝트입니다.

핵심 산출물은 **BUY / HOLD / SELL**, **Weighted Signal**, **개인투자자용 설명 보고서**, **Audit Trail**, **Valuation Workbook / Dashboard Payload**, 그리고 **DMA 기반 성능평가 결과**입니다.  
이 README는 최신 구조인 **6 Specialist Agents + First Auditor 3-Stage Validation + Chair Agent + Google Sheets History Store + Report Quality Evaluation** 기준으로 정리한 최종 실행 안내입니다.

---

## 2. System Architecture

```mermaid
flowchart TB
    DI["Data Intake & Monthly Cutoff<br/>Finance / Market / Tech·IP / Valuation / Issue / Macro"]

    subgraph AG["6 Specialist Agents"]
      direction LR
      F["Finance<br/>재무/주가·수익성·현금흐름"]
      M["Market<br/>수급·피어·시장 신호"]
      T["Tech<br/>기술성·특허/IP·Tech-to-Value"]
      V["Valuation<br/>DCF·WACC·Peer·Football Field"]
      I["Issue<br/>뉴스·공시·이슈 신호"]
      C["Macro<br/>금리·환율·경기·정책 환경"]
    end

    subgraph AU["First Auditor (3-Stage Validation)"]
      direction TB
      AU1["1단계<br/>숫자·단위·스케일·기업 범위 검증"]
      AU2["2단계<br/>딥테크·가치평가·특허/IP 프레임워크 검증"]
      AU3["3단계<br/>Chair 전달용 방향성 신호 정리"]
      AU1 --> AU2 --> AU3
    end

    CH["Chair Agent<br/>6개 에이전트 결과 통합<br/>가중 종합 판단"]
    OUT["최종 산출물<br/>BUY / HOLD / SELL<br/>Weighted Signal<br/>개인투자자용 설명 보고서<br/>Audit Trail"]
    PERF["성능지표<br/>DMA Backtest<br/>월별·누적 수익률<br/>초과수익률"]
    DASH["Valuation Workbook<br/>Dashboard Payload"]
    GS["Google Sheets History Store<br/>agent snapshots / run results / chunk payloads"]

    DI --> AG
    AG <--> AU
    AU3 --> CH
    CH --> OUT
    V -. "독립 가치평가 산출물" .-> DASH
    DASH --> OUT
    OUT --> PERF
    OUT --> GS
    PERF --> GS
```

AlphaProve는 6개 전문 에이전트가 병렬로 분석한 결과를 First Auditor가 3단계로 검증하고, Chair Agent가 최종 투자 판단으로 통합하는 구조입니다.  
Valuation Agent는 Chair 판단에 쓰이는 입력일 뿐 아니라, 별도의 **valuation workbook**과 **dashboard payload**를 만들어 최종 산출물과 대시보드에도 직접 연결됩니다.  
Google Sheets History Store는 월별 백테스트와 품질평가에서 생성되는 snapshot, auditor/chair 결과, payload chunk를 누적 저장해 팀원 간 재현성과 공유성을 높입니다.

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

AlphaProve는 초기 검증 단계에서 5개 대표 기업으로 파이프라인을 검증한 뒤, 최신 DMA 백테스트와 성능평가에서는 **반도체 30개 기업 Universe**로 평가 대상을 확장했습니다.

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

실행 순서:

```text
data_intake → finance/market/tech/valuation/issue/macro → auditor → chair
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

6개 Agent만 일괄:

```powershell
foreach ($c in $companies) {
  python main.py finance --company $c.name
  python main.py market --company-dir $c.dir --company $c.name
  python main.py tech --company-dir $c.dir --company-name $c.name
  python main.py valuation --company-dir $c.dir --company $c.name
  python main.py issue --company-dir $c.dir --company $c.name
  python main.py macro --company-dir $c.dir --company $c.name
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

AlphaProve의 `data` 폴더는 **공통 범위**에 따라 3단계로 나눕니다.  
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
      chair\                              # 최종 종합 판단과 개인투자자용 보고서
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

# 회사별 에이전트 산출물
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
2. data-intake 전체 또는 agent별 intake 실행
3. finance / market / tech / valuation / issue / macro 실행
4. auditor 실행
5. chair 실행
6. chair report와 auditor_chair_packet 확인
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

AlphaProve는 투자 의견의 방향성뿐 아니라, Chair Agent가 생성한 최종 보고서의 품질도 별도로 점검합니다.  
보고서 품질평가는 개인투자자용 보고서가 충분한 구조, 핵심 근거, 수치 일관성, 가독성, 최종 판단 일관성을 갖추었는지 확인하는 제출 전 점검 단계입니다.

```powershell
python data\반도체\_sector_common\scripts\run_chair_report_quality.py --company-dir nepes --company "네패스"```

평가 항목은 다음과 같습니다.

| 항목 | 설명 |
|---|---|
| Section Completeness | 재무·시장·기술·가치평가·이슈·거시 분석이 누락 없이 포함되었는지 확인 |
| Evidence Coverage | 주요 판단에 근거 데이터와 에이전트 결과가 반영되었는지 확인 |
| Numeric Consistency | 수치·단위·스케일 표현 오류 여부 확인 |
| Readability | 개인투자자가 이해할 수 있는 문장 구조와 설명 수준 확인 |
| Final Decision Consistency | BUY / HOLD / SELL 및 weighted_signal 해석이 보고서 전체와 일관되는지 확인 |
| Risk Disclosure | 투자 리스크, 데이터 한계, 확인 제한 항목이 보고서에 명확히 고지되었는지 확인 |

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

