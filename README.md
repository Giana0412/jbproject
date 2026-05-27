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

### PowerShell 여러 줄 명령 주의

PowerShell의 백틱(`)은 줄의 맨 마지막 문자여야 합니다. 백틱 뒤에 공백이 하나라도 있으면 다음 줄이 새 명령으로 해석되어 `--frequency` 같은 옵션에서 `MissingExpressionAfterOperator` 오류가 납니다.

history Sheets-only 파이프라인은 백틱 실수를 피하려면 래퍼 스크립트를 쓰세요.

```powershell
.\scripts\run_history_sheets_only_pipeline.ps1 -Field "반도체" -AsOfDate "2025-01-31" -Frequency monthly -UniverseCsv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" -ContinueOnError
```

파이썬 스크립트를 직접 실행할 때는 한 줄로 실행하는 것도 안전합니다.

```powershell
python .\scripts\run_history_sheets_only_pipeline.py --field "반도체" --as-of-date "2025-01-31" --frequency monthly --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" --continue-on-error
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

Auditor가 아직 조정 중이라 Chair 보고서 생성을 우선 확인하고 싶으면:

```powershell
python main.py pipeline --company-dir nepes --company "네패스" --fail-open
```

### 5-2. Chair 단독 실행

Chair는 내부적으로 필요 시 Data Intake와 6개 에이전트, Auditor를 호출합니다.

```powershell
python main.py chair --company-dir nepes --company "네패스"
```

이미 각 에이전트 산출물이 있고 Data Intake를 생략하고 싶으면:

```powershell
$env:CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS="1"
python main.py chair --company-dir nepes --company "네패스"
```

---

## 6. Data Intake 단계별 실행

### 6-1. Data Intake 전체

```powershell
python main.py data-intake --company-dir nepes --company "네패스"
```

### 6-2. 특정 intake만 실행

```powershell
python main.py data-intake --company-dir nepes --company "네패스" --agents "finance"
python main.py data-intake --company-dir nepes --company "네패스" --agents "tech"
python main.py data-intake --company-dir nepes --company "네패스" --agents "valuation"
python main.py data-intake --company-dir nepes --company "네패스" --agents "macro"
```

시장분석과 이슈분석은 별도 intake 없이 에이전트가 직접 실행될 수 있습니다.


```powershell
python main.py market --company-dir nepes --company "네패스"
python main.py issue --company-dir nepes --company "네패스"
```

---

## 7. 6개 전문 에이전트 개별 실행

### 7-1. Finance Agent

```powershell
python main.py finance --company "네패스"
python main.py finance --company "이엔에프테크놀로지"
```

주요 산출물:

```text
data\반도체\네패스\finance\
```

### 7-2. Market Agent

```powershell
python main.py market --company-dir nepes --company "네패스"
```

Market Agent는 `MARKET_WORKBOOK_URL` 또는 로컬 공통 파일을 참조할 수 있습니다. URL은 `.env`에서 읽고, 코드에 직접 하드코딩하지 않습니다.

### 7-3. Tech Intake + Tech Agent

KIPRIS Plus 승인이 아직 완료되지 않았거나 호출 제한이 있으면, 먼저 기존 특허 CSV/로컬 산출물 기반으로 실행하고, 승인 후 Plus components를 추가로 수집하는 방식이 안전합니다.

기본 Tech Intake:

```powershell
python main.py tech-intake --company-dir nepes --company "네패스" --max-patents 0
```

네트워크 없이 기존 파일만 사용:

```powershell
python main.py tech-intake --company-dir nepes --company "네패스" --skip-network
```

KIPRIS Plus 연결 소량 테스트:

```powershell
python main.py tech-intake --company-dir nepes --company "네패스" --max-patents 5 --force-fetch --kipris-plus-components claims,citation,family
```

Claims + Citation 전체 수집 예시:

```powershell
python main.py tech-intake --company-dir nepes --company "네패스" --max-patents 0 --force-fetch --kipris-plus-components claims,citation
```

Family는 호출량이 많을 수 있으므로 우선 일부만 권장:

```powershell
python main.py tech-intake --company-dir nepes --company "네패스" --max-patents 80 --force-fetch --kipris-plus-components family
```

Tech Agent 실행:

```powershell
python main.py tech --company-dir nepes --company-name "네패스"
```

주요 산출물:

```text
data\반도체\네패스\tech\tech_chair_summary.json
data\반도체\네패스\tech\nepes_tech_chair_summary.md
data\반도체\네패스\tech\tech_ip_evidence_composite.json
data\반도체\네패스\tech\tech_to_value_bridge_ip_evidence_adjusted.json
```

### 7-4. Valuation Intake + Valuation Agent

Valuation Agent는 finance_agent 결과를 재사용하지 않고, 자체 intake로 DART/주가/발행주식 수/피어/208개 반도체 reference universe를 구성합니다.

```powershell
python main.py valuation-intake --company-dir nepes --company "네패스"
python main.py valuation --company-dir nepes --company "네패스"
```

검증:

```powershell
python .\scripts\check_valuation_outputs.py --company-dir nepes --company "네패스"
```

주요 산출물:

```text
data\반도체\네패스\valuation\nepes_valuation_workbook.xlsx
data\반도체\네패스\valuation\nepes_valuation_metrics.json
data\반도체\네패스\valuation\nepes_dashboard_payload.json
data\반도체\네패스\valuation\nepes_valuation_validation.json
data\반도체\네패스\valuation\nepes_valuation_report.md
```

### 7-5. Issue Agent

```powershell
python main.py issue --company-dir nepes --company "네패스"
```

주의: PowerShell에서 긴 대시 `—`가 아니라 일반 하이픈 `--`를 사용해야 합니다.

### 7-6. Macro Agent

```powershell
python main.py macro --company-dir nepes --company "네패스"
```

FRED/OECD 등 외부 키가 없거나 제한되면 fallback 산출물이 생성될 수 있습니다.

macro_intake는 공통 시장 벤치마크도 함께 적재합니다. KOSPI, KOSDAQ, KOSPI200, KRX 반도체, NASDAQ, SOX 반도체, S&P500 지수와 1/5/20/60일 수익률, 20일 실현변동성, 20/60일 모멘텀, risk-off 비율을 `data\_global_common\macro`의 일별 매크로 데이터에 포함합니다. 개별 종목의 excess return 검증에서는 상장 시장은 KOSPI/KOSDAQ, 반도체 섹터는 KRX 반도체 지수를 우선 벤치마크로 사용합니다.

**⚠️ pykrx 주의**: KRX 지수(KOSPI, KOSDAQ, KRX 반도체 등) 수집 시 pykrx 라이브러리에서 JSON 파싱 오류가 발생할 수 있습니다. 이 경우 자동으로 Yahoo Finance fallback을 사용하거나, 프록시 ETF(KODEX 반도체)를 사용합니다. 네트워크/API 상태에 따라 컬럼 누락이 경고로 표시되지만 실행은 계속됩니다.

---

## 8. Auditor와 Chair 실행

### 8-1. Auditor 단독

```powershell
python main.py auditor --company-dir nepes --company "네패스" --json
```

Fail-open으로 확인:

```powershell
python main.py auditor --company-dir nepes --company "네패스" --json --fail-open
```

### 8-2. Chair 단독

```powershell
python main.py chair --company-dir nepes --company "네패스"
```

Chair 보고서 확인:

```powershell
notepad .\data\반도체\네패스\chair\nepes_chair_report.md
```

최신 Chair 보고서 정책:

```text
- 각 에이전트 JSON 원본은 수정하지 않음
- Chair 최종 보고서에서만 영어 key, 숫자 점수, 내부 검증 용어를 쉬운 언어로 변환
- signal과 weighted_signal은 각각 영역별 방향성 신호, 종합 방향성 신호로 한글 설명
- Tech 점수/IP 점수/grade는 점수 노출 대신 사업화 가능성·특허 품질 신호로 설명
- 대표 지표는 한글명, 단위, 콤마를 붙여 표시
```

---

## 9. 5개 반도체 기업 전체 파이프라인 실행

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

## 10. 5개 기업을 에이전트별로 일괄 실행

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

## 11. 산출물 경로 규칙

```text
data\
  반도체\
    _sector_common\
    네패스\
      _company_common\
      finance\
      market\
      tech\
      valuation\
      issue\
      macro\
      auditor\
      chair\
```

대표 산출물:

```text
data\반도체\네패스\finance\
data\반도체\네패스\market\
data\반도체\네패스\tech\
data\반도체\네패스\valuation\
data\반도체\네패스\issue\
data\반도체\네패스\macro\
data\반도체\네패스\auditor\first_auditor\
data\반도체\네패스\chair\nepes_chair_report.md
```

---

## 12. 자주 나는 오류와 확인 방법

### 12-1. Finance Intake에서 `--mode` 오류

Data Intake runner가 finance intake를 호출할 때 `--mode`가 필요할 수 있습니다. 최신 패치에서는 finance intake 기본 모드를 보완했지만, 단독 실행 시에는 아래처럼 명시할 수 있습니다.

```powershell
python main.py data-intake --company-dir nepes --company "네패스" --agents "finance"
```

### 12-2. Market workbook이 로컬에 생기는 문제

`MARKET_WORKBOOK_URL`은 `.env`에 두고, 코드는 URL을 하드코딩하지 않습니다. 원격 xlsx는 가능하면 메모리에서 읽고 로컬 공통 폴더에 불필요하게 저장하지 않습니다.

확인:

```powershell
Test-Path .\data\반도체\_sector_common\data\Market_통합.xlsx
Test-Path .\data\반도체\_sector_common\source_data\Market_통합.xlsx
Test-Path .\data\Market_통합.xlsx
```

### 12-3. KIPRIS Plus 승인 전 Tech Intake

승인 전에는 `--skip-network` 또는 기존 특허 CSV 기반으로 실행하고, 승인 후 `claims,citation,family`를 단계적으로 추가 수집합니다.

### 12-4. Auditor 실패로 Chair가 멈출 때

개발 중에는 다음 옵션을 사용합니다.

```powershell
python main.py pipeline --company-dir nepes --company "네패스" --fail-open
```

또는:

```powershell
$env:AUDITOR_FIRST_FAIL_OPEN="1"
python main.py chair --company-dir nepes --company "네패스"
```

제출용/최종 실행에서는 fail-open을 끄고 Auditor 기준을 통과시키는 것이 좋습니다.

---

## 13. 정리해도 되는 런타임 파일

정리 전 dry-run:

```powershell
python .\scripts\clean_runtime_artifacts.py
```

실제 삭제:

```powershell
python .\scripts\clean_runtime_artifacts.py --apply
```

삭제해도 되는 대표 항목:

```text
.venv\
__pycache__\
*.pyc
.pytest_cache\
.mypy_cache\
.ruff_cache\
```

삭제하면 안 되는 항목:

```text
.env
src\
data\
main.py
README.md
OPEN_FIRST.txt
requirements.txt
```

`.env`는 절대 공유하거나 커밋하지 않습니다.

---

## 14. 30개 기업 실행 업데이트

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

### 14-1. 30개 기업 목록 불러오기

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

### 14-2. 30개 기업 전체 파이프라인 실행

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

### 14-3. 30개 기업 Data Intake만 일괄 실행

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

## 15. 30개 기업 에이전트별 실행 코드

30개 기업을 한 번에 돌릴 때도, 문제가 생긴 에이전트만 다시 돌릴 수 있도록 에이전트별 명령을 분리해 둡니다.

---

### 15-1. Finance Agent 30개 기업 실행

Finance는 현재 명령 구조상 `--company` 중심으로 실행합니다.

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[FINANCE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py finance --company $c.company
}
```

산출물 확인 예시:

```powershell
foreach ($c in $companies) {
  Get-ChildItem ".\data\반도체\$($c.company)\finance" -ErrorAction SilentlyContinue
}
```

---

### 15-2. Market Agent 30개 기업 실행

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[MARKET] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py market --company-dir $c.company_dir --company $c.company
}
```

Market Agent는 `.env`의 `MARKET_WORKBOOK_URL` 또는 로컬 공통 파일을 참조할 수 있습니다.  
URL은 코드에 하드코딩하지 않고 `.env`에서 관리합니다.

---

### 15-3. Tech Intake 30개 기업 실행

KIPRIS Plus 호출 전, 기존 파일 기반으로 빠르게 점검할 때는 아래처럼 실행합니다.

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[TECH INTAKE - SKIP NETWORK] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py tech-intake --company-dir $c.company_dir --company $c.company --skip-network
}
```

KIPRIS Plus 소량 테스트는 아래처럼 실행합니다.

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[TECH INTAKE - KIPRIS TEST] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py tech-intake --company-dir $c.company_dir --company $c.company --max-patents 5 --force-fetch --kipris-plus-components claims,citation,family
}
```

Claims + Citation을 넓게 수집할 때는 아래처럼 실행합니다.

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[TECH INTAKE - CLAIMS/CITATION] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py tech-intake --company-dir $c.company_dir --company $c.company --max-patents 0 --force-fetch --kipris-plus-components claims,citation
}
```

Family는 호출량이 많을 수 있으므로 먼저 일부만 실행합니다.

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[TECH INTAKE - FAMILY PARTIAL] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py tech-intake --company-dir $c.company_dir --company $c.company --max-patents 80 --force-fetch --kipris-plus-components family
}
```

---

### 15-4. Tech Agent 30개 기업 실행

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[TECH AGENT] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py tech --company-dir $c.company_dir --company-name $c.company
}
```

대표 산출물 확인:

```powershell
foreach ($c in $companies) {
  $summary = ".\data\반도체\$($c.company)\tech\tech_chair_summary.json"
  $md = ".\data\반도체\$($c.company)\tech\$($c.company_dir)_tech_chair_summary.md"

  Write-Host "$($c.company) summary json:" (Test-Path $summary)
  Write-Host "$($c.company) summary md:" (Test-Path $md)
}
```

---

### 15-5. Valuation Intake 30개 기업 실행

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[VALUATION INTAKE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py valuation-intake --company-dir $c.company_dir --company $c.company
}
```

---

### 15-6. Valuation Agent 30개 기업 실행

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[VALUATION AGENT] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py valuation --company-dir $c.company_dir --company $c.company
}
```

Valuation 산출물 확인:

```powershell
foreach ($c in $companies) {
  $validation = ".\data\반도체\$($c.company)\valuation\$($c.company_dir)_valuation_validation.json"
  $workbook = ".\data\반도체\$($c.company)\valuation\$($c.company_dir)_valuation_workbook.xlsx"

  Write-Host "$($c.company) validation:" (Test-Path $validation)
  Write-Host "$($c.company) workbook:" (Test-Path $workbook)
}
```

---

### 15-7. Issue Agent 30개 기업 실행

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[ISSUE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py issue --company-dir $c.company_dir --company $c.company
}
```

주의: PowerShell에서는 긴 대시 `—`가 아니라 일반 하이픈 `--`를 사용합니다.

---

### 15-8. Macro Agent 30개 기업 실행

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[MACRO] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py macro --company-dir $c.company_dir --company $c.company
}
```

FRED/OECD 등 외부 키가 없거나 제한되면 fallback 결과가 생성될 수 있습니다.

---

### 15-9. Auditor 30개 기업 실행

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[AUDITOR] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py auditor --company-dir $c.company_dir --company $c.company --json --fail-open
}
```

최종 제출용에서는 가능하면 `--fail-open` 없이 실행합니다.

```powershell
foreach ($c in $companies) {
  python main.py auditor --company-dir $c.company_dir --company $c.company --json
}
```

---

### 15-10. Chair 30개 기업 실행

이미 Data Intake와 각 에이전트, Auditor 결과가 존재하면 Chair에서 다시 오래 걸리는 intake를 돌리지 않도록 아래 환경변수를 사용합니다.

```powershell
$env:CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS="1"

foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[CHAIR] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py chair --company-dir $c.company_dir --company $c.company
}
```

Chair 보고서 확인:

```powershell
foreach ($c in $companies) {
  $report = ".\data\반도체\$($c.company)\chair\$($c.company_dir)_chair_report.md"
  Write-Host "$($c.company) chair report:" (Test-Path $report)
}
```

---

## 16. 30개 기업 권장 실행 순서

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

---

## 17. 30개 기업 실행 결과 빠른 점검

30개 기업 실행 후 누락된 Chair 보고서를 확인합니다.

```powershell
$companies = Import-Csv ".\data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"

foreach ($c in $companies) {
  $report = ".\data\반도체\$($c.company)\chair\$($c.company_dir)_chair_report.md"

  if (Test-Path $report) {
    Write-Host "[OK] $($c.company) chair report exists"
  } else {
    Write-Host "[MISSING] $($c.company) chair report missing"
  }
}
```

Auditor compact packet 확인:

```powershell
foreach ($c in $companies) {
  $packet = ".\data\반도체\$($c.company)\auditor\first_auditor\compact_agent_packets\auditor_chair_packet.json"

  if (Test-Path $packet) {
    Write-Host "[OK] $($c.company) auditor chair packet exists"
  } else {
    Write-Host "[MISSING] $($c.company) auditor chair packet missing"
  }
}
```

---

## 18. 성과평가용 weighted_signal 추출 준비

30개 기업 평가에서는 `final_recommendation`보다 `weighted_signal`을 성과평가 기준으로 사용합니다.  
각 기업별 `auditor_chair_packet.json`에서 아래 값을 추출합니다.

```text
company
company_dir
final_recommendation
weighted_signal
finance_signal
valuation_signal
tech_signal
market_signal
issue_signal
macro_signal
core_positive_count
core_negative_count
```

PowerShell에서 JSON 존재 여부만 먼저 확인합니다.

```powershell
$companies = Import-Csv ".\data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"

foreach ($c in $companies) {
  $packet = ".\data\반도체\$($c.company)\auditor\first_auditor\compact_agent_packets\auditor_chair_packet.json"
  Write-Host "$($c.company):" (Test-Path $packet)
}
```

`created_at`과 실제 판단 기준일이 다를 수 있으므로, 과거 수익률 검증용 JSON에는 아래 메타데이터를 추가하는 것을 권장합니다.

```json
{
  "created_at": "실제 JSON 생성일",
  "evaluation_asof_date": "평가 기준일",
  "data_cutoff": "평가 기준일",
  "return_validation_start_date": "평가 기준일",
  "return_validation_end_date": "검증 종료일",
  "is_historical_snapshot": true
}
```

`created_at`은 실제 파일 생성일이고, `evaluation_asof_date`는 판단 기준일입니다.  
과거 데이터로 성과평가를 할 때는 `created_at`이 오늘이어도, 입력 데이터와 프롬프트가 `evaluation_asof_date` 기준으로 고정되어 있어야 합니다.

### 18-1. 월별 컷오프 백테스트 실행 예시

월별 백테스트는 `as_of_date` 기준으로 finance, valuation, market, issue, macro 입력을 해당 월까지로 제한한 뒤 실행합니다. Tech는 특허/IP 데이터 특성상 사전 구축된 로컬 산출물을 재사용할 수 있으므로, 실행 로그와 cutoff audit을 함께 확인합니다.

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:MONTHLY_CUTOFF_MIN_TIMEOUT_SEC="1800"
$env:PYTHONPATH=(Resolve-Path .\src).Path

python .\scripts\run_monthly_cutoff_pipeline_30.py `
  --field "반도체" `
  --start "2025-10" `
  --end "2025-12" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --run-id "backtest_2025_10_2025_12_reliable_v2" `
  --run-stamp "20260526_10_12_reliable_v2" `
  --timeout-sec 1800 `
  --retry-timeout-sec 2400 `
  --max-retries 1 `
  --checkpoint-every 1 `
  --continue-on-error `
  --resume `
  --skip-network `
  --skip-network-normal-first `
  --no-auto-safe-after-timeout `
  --market-gemini-retries 0
```

### 18-2. 실행 중 checkpoint 확인

한 기업·한 달이 완료될 때마다 `signal_df_latest_checkpoint.xlsx`와 `signal_df_latest_checkpoint.csv`가 갱신됩니다. 전체 기간이 끝나기 전에도 중간 결과를 확인할 수 있습니다.

```powershell
Get-ChildItem "data\반도체\_sector_common\history_sheets_exports\monthly\backtest" -Recurse -Filter "signal_df_latest_checkpoint.xlsx" |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 10 FullName, LastWriteTime, Length
```

### 18-3. 컷오프 원천 점검

백테스트 실행 전에는 source audit으로 월별 cutoff가 적용 가능한 원천 파일을 확인합니다.

```powershell
python .\scripts\check_monthly_cutoff_sources.py `
  --field "반도체" `
  --start "2025-10" `
  --end "2025-12" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"
```


## 19. 성능평가 결과 요약

아래 표는 DMA 모멘텀 백테스트 결과 이미지의 수치를 README용으로 정리한 것입니다. 최종 제출 전에는 `signal_df_latest_checkpoint.xlsx` 또는 최종 `signal_df_monthly_all_*.xlsx`에서 동일 표를 다시 산출해 확정값으로 교체하면 됩니다.

### 19-1. 전략별 요약 성과

| 구분 | 월평균 수익률 | 바이앤홀드 대비 월평균 초과수익률 | 해석 |
|---|---:|---:|---|
| DMA 모멘텀 | 4.01% | -1.56% | 단순 모멘텀보다 우수했지만, 2025-08~09 바이앤홀드 강세 구간 영향으로 평균 초과수익률은 음수 |
| 단순 모멘텀 | 2.67% | -2.70% | DMA 대비 낮은 평균 수익률. 고정 신호보다 동적 가중치의 개선 효과 확인 |
| 바이앤홀드 | 5.57% | 기준 | 일부 강세 월의 영향이 컸던 benchmark |

### 19-2. 월별 수익률 비교

| 월 | DMA 모멘텀 | 단순 모멘텀 | 바이앤홀드 | DMA - 바이앤홀드 |
|---|---:|---:|---:|---:|
| 2025-01 | -2.3% | - | 6.9% | -9.2% |
| 2025-02 | 10.1% | 8.8% | -7.1% | 17.2% |
| 2025-03 | -4.8% | -4.3% | 0.3% | -5.1% |
| 2025-04 | 4.3% | 0.1% | 3.1% | 1.2% |
| 2025-05 | 8.7% | 6.3% | 14.4% | -5.7% |
| 2025-08 | 12.7% | 12.5% | 20.6% | -7.9% |
| 2025-09 | -0.2% | -2.1% | 11.6% | -11.8% |
| 2025-10 | 3.6% | -2.4% | -5.2% | 8.8% |

### 19-3. README에 남길 성능지표 해석

| 성능지표 | 활용 목적 |
|---|---|
| 월별 수익률 | 각 월에 실제 전략이 얼마나 벌었는지 확인 |
| 누적 수익률 | 월별 결과가 누적되었을 때 전략 안정성이 유지되는지 확인 |
| 초과수익률 | DMA 전략이 바이앤홀드 대비 추가 가치를 만들었는지 확인 |
| DMA vs 단순 모멘텀 | 동적 가중치 업데이트가 단순 신호 조합보다 나은지 비교 |
| Hit Close / Balanced Accuracy / Macro-F1 | 투자 의견을 매수·보유·매도 분류 문제로 볼 때 방향성 예측 성능을 확인 |
| Audit Trail | 특정 월 성과가 어떤 에이전트 신호와 데이터 컷오프에서 나왔는지 추적 |

현재 결과는 **DMA가 단순 모멘텀보다 높은 평균 수익률을 보였고**, 일부 강세 구간에서는 바이앤홀드가 더 유리했습니다. 따라서 발표에서는 “DMA가 항상 바이앤홀드를 이긴다”가 아니라, **에이전트별 판단을 동적으로 가중해 단순 모멘텀 대비 개선했고, 성능지표·Audit Trail·보고서 품질평가까지 함께 검증했다**는 방향으로 설명하는 것이 적절합니다.

---

## 20. 보고서 품질평가

AlphaProve는 투자 의견의 방향성뿐 아니라, Chair Agent가 생성한 최종 보고서의 품질도 별도로 점검합니다.  
보고서 품질평가는 개인투자자용 보고서가 충분한 구조, 핵심 근거, 수치 일관성, 가독성, 최종 판단 일관성을 갖추었는지 확인하는 제출 전 점검 단계입니다.

```powershell
python .\scripts\run_chair_report_quality.py --company-dir nepes --company "네패스"
```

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

품질평가 결과는 `PASS`, `REVIEW`, `FAIL` 형태로 확인하며, 최종 제출 전 Chair 보고서의 보완 우선순위를 정하는 데 사용합니다. 특히 `finance`, `tech_peer_ml`, `readability`, `numeric_consistency` 이슈는 발표 전 우선 보완 대상으로 봅니다.

### 21-1. Google Sheets 기반 품질평가 흐름

Google Sheets에 저장된 Chair/Auditor 결과를 기준으로 품질평가를 하려면, 먼저 Sheets에서 결과를 추출한 뒤 동일한 `report_quality.py` 평가기를 적용합니다.

```powershell
$env:ALPHAPROVE_HISTORY_BACKEND="sheets"
$env:ALPHAPROVE_HISTORY_SPREADSHEET_ID="구글스프레드시트_ID"
$env:ALPHAPROVE_GOOGLE_SERVICE_ACCOUNT_FILE="C:\path\to\team-a\secrets\service_account.json"

python .\scripts\export_google_sheets_history_date_to_csv.py `
  --field "반도체" `
  --as-of-date "2025-10-31" `
  --run-id "backtest_2025_10_2025_12_reliable_v2" `
  --include-payload-json
```

그다음 `chair_report_md`, `chair_report`, `report`, `markdown` 중 하나로 저장된 Chair 보고서를 임시 Markdown 파일로 복원하고 아래처럼 평가합니다.

```powershell
python .\scripts\run_chair_report_quality.py `
  --company-dir nepes `
  --company "네패스" `
  --report "data\반도체\_sector_common\history_sheets_exports\2025-10-31_실행시각\nepes_chair_report_from_sheets.md"
```

정리하면, Google Sheets 기반 품질평가는 **Sheets 저장 결과 추출 → Chair 보고서 Markdown 복원 → report_quality.py 평가 → quality JSON/MD 보관** 순서로 진행합니다. 이 방식은 백테스트 재실행 없이도 이미 저장된 run_id의 보고서 품질을 다시 검증할 수 있다는 장점이 있습니다.

---

## 21. Google Sheets 기반 History Store

AlphaProve는 월별 백테스트와 성과평가 과정에서 생성되는 Chair/Auditor 결과를 Google Sheets에 누적 저장합니다.  
기존 로컬 SQLite 기반 `data/agent_history.db` 방식은 파일 크기와 협업 공유 측면에서 한계가 있어, 현재는 Google Sheets를 History Store처럼 활용합니다.

Google Sheets에는 다음 4개 워크시트를 사용합니다.

| 시트 | 역할 |
|---|---|
| `agent_snapshots` | agent 입력 snapshot의 메타데이터 저장 |
| `agent_snapshot_chunks` | 큰 입력 snapshot payload를 chunk 단위로 분할 저장 |
| `agent_run_results` | 월별 실행 결과의 메타데이터 저장. `run_id`, `as_of_date`, `field`, `company_dir`, `company_name`, `agent`, `output_kind`, `payload_hash`, `payload_bytes`, `chunk_count`, `created_at` 등을 관리 |
| `agent_run_result_chunks` | 큰 결과 JSON/Markdown payload를 chunk 단위로 분할 저장 |

주요 `output_kind`는 다음과 같습니다.

| output_kind | 설명 |
|---|---|
| `chair_report_md` | Chair Agent가 생성한 개인투자자용 최종 보고서 Markdown |
| `chair_agent_packet_json` | Chair 판단에 사용된 구조화 결과 JSON |
| `auditor_chair_packet_json` | Auditor 검증을 거친 Chair 전달용 packet JSON |
| `json` | DMA 성과평가, eval metrics 등 평가용 JSON 결과 |

### 21-1. 설치 및 연결 확인

```powershell
cd C:\path\to\team-a
.\.venv\Scripts\Activate.ps1
pip install google-api-python-client google-auth google-auth-httplib2

$env:ALPHAPROVE_HISTORY_BACKEND="sheets"
$env:ALPHAPROVE_HISTORY_SPREADSHEET_ID="구글스프레드시트_ID"
$env:ALPHAPROVE_GOOGLE_SERVICE_ACCOUNT_FILE="C:\path\to\team-a\secrets\service_account.json"

python .\scripts\check_google_sheets_history_setup.py
```

성공하면 `agent_snapshots`, `agent_snapshot_chunks`, `agent_run_results`, `agent_run_result_chunks` 시트가 준비됩니다. JSON payload는 gzip+base64로 압축한 뒤 chunk로 나누어 저장하므로 Google Sheets의 셀 글자 수 제한을 피할 수 있습니다.

### 21-2. 월별 백테스트 결과를 signal dataset으로 추출

Google Sheets History에 저장된 결과를 다시 실행하지 않고도 `weighted_signal`, `final_recommendation`, agent별 signal, Chair 보고서, Auditor 검증 결과를 재추출할 수 있습니다.

```powershell
python .\scripts\export_history_sheets_signal_dataset.py `
  --field "반도체" `
  --as-of-date "2025-01-31" `
  --frequency monthly `
  --run-id "backtest_2025_01_2025_07_all" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --output-dir "data\반도체\_sector_common\history_sheets_exports\monthly"
```

### 21-3. 특정 날짜의 auditor/chair CSV 추출

```powershell
python .\scripts\export_google_sheets_history_date_to_csv.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --run-id "chair_sheets_2025-05-01_실행시각"
```

생성 위치 예시:

```text
data\반도체\_sector_common\history_sheets_exports\2025-05-01_실행시각\
```

생성 파일:

- `auditor_chair_packets_2025-05-01.csv`
- `chair_results_2025-05-01.csv`
- `auditor_chair_dataset_2025-05-01.csv`

### 21-4. 커밋 제외 대상

아래 파일은 로컬 실행 산출물이거나 비밀 정보이므로 GitHub에 커밋하지 않습니다.

```text
.env
.venv/
.cache/
__pycache__/
*.pyc
secrets/
service_account.json
data\agent_history.db
data\agent_history.db-*
data\반도체\_sector_common\history_db_exports\
```

`src\common\agent_history.py`는 삭제하지 않습니다. 기존 import 호환을 유지하면서 Google Sheets backend로 라우팅하는 facade입니다.

---

## 22. 심사위원 관점 핵심 차별점

| 차별점 | 심사위원에게 어필되는 이유 |
|---|---|
| 6개 전문 에이전트 분업 | 재무·시장·기술/IP·가치평가·이슈·거시환경을 하나의 프롬프트가 아니라 역할별 모듈로 나누어 분석 |
| First Auditor 3-Stage Validation | 숫자·단위·범위 오류, 딥테크/가치평가 프레임워크 오류, Chair 전달 전 방향성 신호를 단계적으로 점검 |
| Valuation Agent 독립 산출물 | DCF, WACC, Peer Multiples, Football Field, Workbook, Dashboard Payload까지 연결되어 “진짜 가치평가” 산출물로 설명 가능 |
| Google Sheets History Store | 로컬 SQLite 대용량 문제를 피하고 팀원들이 동일 run_id, as_of_date, payload_hash 기준으로 결과를 공유·재현 가능 |
| 월별 Cutoff Backtest | 과거 월별 평가 시점 기준으로 입력 데이터를 제한해 look-ahead bias를 줄이는 구조 |
| Incremental Checkpoint Excel | 전체 30개 기업·전체 월 실행이 끝나기 전에도 한 기업·한 달 완료 시점마다 중간 결과 확인 가능 |
| DMA 기반 성능평가 | 고정 가중치가 아니라 에이전트별 최근 예측 성과를 반영하는 동적 가중치 기반 평가 흐름 |
| Report Quality Evaluation | 수익률뿐 아니라 보고서 구조, 근거 반영, 수치 일관성, 가독성까지 제출 전 자동 점검 |
| 개인투자자용 설명 보고서 | 복잡한 딥테크·특허·재무·가치평가 정보를 BUY/HOLD/SELL과 쉬운 설명으로 변환 |

---

## 23. Reference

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

## Appendix A. Exact Signal History Patch

목표는 다음 순서입니다.

1. 현재 `data/반도체/<기업>/<agent>`에 이미 만들어진 agent JSON을 그대로 인식하는지 확인한다.
2. 로컬 기존 `auditor_chair_packet.json`과 Chair JSON에서 각 agent signal 및 Chair 매수/보유/매도 값을 기존 CSV 형식으로 추출한다.
3. Google Sheets history를 사용할 때 fallback packet으로 진행하지 않고, snapshot 로드 실패 시 즉시 중단한다.
4. 2025-05-01~2025-05-20 같은 테스트 기간에 대해 일자별 Chair 결과를 Google Sheets에 저장하고, 로컬에는 CSV만 추출한다.

## 적용 파일

- `src/chair_agent/graph.py`
  - replay mode 로그를 `agent_history.db`가 아니라 실제 backend label로 표시합니다.
  - `ALPHAPROVE_USE_AGENT_HISTORY=1`일 때 기본적으로 `ALPHAPROVE_HISTORY_STRICT=1`로 동작하여 agent snapshot 로드 실패 시 fallback packet을 만들지 않고 중단합니다.
- `scripts/run_chair_google_sheets_only_all.py`
  - Google Sheets replay 실행 시 strict mode를 강제합니다.
- `scripts/check_local_agent_json_recognition.py`
  - 현재 로컬 agent JSON 인식 여부를 CSV로 점검합니다.
- `scripts/export_local_auditor_chair_signals_exact.py`
  - 로컬 기존 auditor/chair JSON에서 각 agent signal과 Chair 최종 의견을 추출합니다.
- `scripts/export_google_sheets_auditor_chair_signals_exact.py`
  - Google Sheets에 저장된 auditor/chair 결과에서 기존 CSV에 맞는 컬럼으로 추출합니다.
- `scripts/run_date_range_chair_to_google_sheets.py`
  - 지정 기간을 일자별로 돌려 auditor/chair 결과를 Google Sheets에 저장합니다.

## 먼저 실행할 것

```powershell
cd C:\path\to\team-a
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH=(Resolve-Path .\src).Path
$env:ALPHAPROVE_HISTORY_BACKEND="sheets"
$env:ALPHAPROVE_HISTORY_SPREADSHEET_ID="실제_스프레드시트_ID"
$env:ALPHAPROVE_GOOGLE_SERVICE_ACCOUNT_FILE="C:\path\to\team-a\secrets\service_account.json"
```

## 1단계: 현재 agent JSON 인식 확인

```powershell
python .\scripts\check_local_agent_json_recognition.py `
  --field "반도체" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --limit 1
```

30개 전체:

```powershell
python .\scripts\check_local_agent_json_recognition.py `
  --field "반도체" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"
```

## 2단계: 로컬 기존 auditor/chair JSON에서 signal CSV 추출

```powershell
python .\scripts\export_local_auditor_chair_signals_exact.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --run-id "local_existing_2025-05-01"
```

## 3단계: Google Sheets snapshot 기반 Chair 재실행

```powershell
python .\scripts\run_chair_google_sheets_only_all.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --limit 1 `
  --fail-open
```

중요: 이제 Google Sheets snapshot을 못 읽으면 fallback packet을 만들지 않고 중단합니다. 이게 정상입니다.

## 4단계: Google Sheets에서 signal CSV 추출

```powershell
python .\scripts\export_google_sheets_auditor_chair_signals_exact.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --run-id "실행_로그에_찍힌_run_id"
```

전체 run_id 중 최신/전체를 보려면:

```powershell
python .\scripts\export_google_sheets_auditor_chair_signals_exact.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --include-all-runs
```

## 5단계: 2025-05-01~2025-05-20 테스트 기간 실행

```powershell
python .\scripts\run_date_range_chair_to_google_sheets.py `
  --field "반도체" `
  --start-date "2025-05-01" `
  --end-date "2025-05-20" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --limit 1 `
  --fail-open
```

주의: 이 스크립트는 `FINANCE_AS_OF_DATE`, `MARKET_END_DATE`, `ISSUE_START_DATE`, `ISSUE_END_DATE`, `MACRO_AS_OF_DATE` 같은 공통 환경변수를 전달합니다. 각 agent 코드가 이 값을 실제로 읽도록 구현되어 있어야 완전한 과거 재계산입니다. 이 패치의 첫 목적은 기존 JSON 인식과 signal export를 먼저 안정화하는 것입니다.


## Appendix B. Macro Fast/Dual-Save Patch

## 적용 파일

- `src/data_intake/macro_intake/normalizer.py`
- `src/data_intake/macro_intake/runner.py`
- `src/data_intake/macro_intake/collector.py`
- `src/data_intake/macro_intake/material_collectors.py`
- `src/data_intake/macro_intake/worldmonitor_fallbacks.py`
- `src/macro_agent/loader.py`
- `src/macro_agent/preprocessor.py`
- `src/macro_agent/scorer.py`
- `src/macro_agent/decision.py`
- `src/macro_agent/runner.py`
- `src/auditor_agent/packet_sanitizer.py`
- `src/chair_agent/graph.py`
- `scripts/run_chair_google_sheets_only_all.py`
- `scripts/run_date_range_chair_to_google_sheets.py`

## 핵심 변경

1. `macro_공통.csv` 한글 mojibake 복구: `?ы넗瑜섏닔?낃?寃⑹???` → `희토류수입가격지수`.
2. Macro intake 기본 기간을 1900년부터가 아니라 2018년부터로 변경해 속도 개선. 필요하면 `MACRO_HISTORY_START_YEAR=1900`으로 전체 이력 재수집 가능.
3. HTTP retry/timeouts/sleep 기본값을 축소해 GDELT/뉴스/소재/WorldMonitor 단계 지연을 줄임.
4. `macro_일별.csv`와 `macro_월별.csv` 모두 동일 지표 universe를 갖도록 정렬.
   - 일별: 일별 원천 + 월별/분기별 값을 일별 축으로 forward-fill.
   - 월별: 일별 원천을 월말 값으로 resample + 월별/분기별 원천 병합.
5. Chair Google Sheets 실행 시 Sheets 저장 후 로컬 chair JSON/MD도 저장. Auditor는 기존 local compact packets/receipt 저장을 유지하면서 Sheets에도 저장.
6. Issue 문장이 중간에서 `…`로 끊기지 않도록 section 추출과 문장 경계 clip 보강.
7. Macro numeric 기준을 하드코딩 숫자 판단이 아니라 입력 이력의 경험적 분위수 기준으로 생성.
   - 기본: high=80분위, low=20분위.
   - 관측치가 30개 미만이면 기존 config/default threshold를 fallback으로 사용.

## 권장 실행 환경변수

```powershell
cd C:\path\to\team-a
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH=(Resolve-Path .\src).Path

# 속도 기본값. 더 빠르게 할 때는 timeout을 3~4초까지 낮출 수 있음.
$env:MACRO_HISTORY_START_YEAR="2018"
$env:MACRO_HTTP_TIMEOUT_SEC="5"
$env:MACRO_HTTP_RETRY_TOTAL="1"
$env:MACRO_GDELT_MIN_INTERVAL_SEC="0.8"
$env:MACRO_GDELT_MAXRECORDS="3"
$env:MACRO_GDELT_LOOP_SLEEP_SEC="0.05"
$env:MACRO_SHORT_SLEEP_SEC="0.05"
$env:MACRO_MATERIAL_RETRIES="1"
$env:MACRO_MATERIAL_CONNECT_TIMEOUT="3"
$env:MACRO_MATERIAL_READ_TIMEOUT="8"
```

## 주의

- 실제 3~4분 달성 여부는 네트워크/API 응답속도, yfinance/GDELT/ECOS/FRED 상태에 따라 달라진다.
- 이 패치는 과정을 생략하지 않고 기본 기간, timeout, retry, sleep을 줄이는 방식이다.
- full historical macro rebuild가 필요하면 `MACRO_HISTORY_START_YEAR=1900`으로 바꾸면 되지만 실행 시간은 크게 늘어난다.

## Appendix C. Macro B Patch v2 — 변화율/rolling 기준 추가

## 적용 대상

아래 파일을 `C:\Agent_6.8` 기준으로 덮어쓰면 됩니다.

```text
src\macro_agent\rolling_criteria.py
src\macro_agent\feature_builder.py
src\macro_agent\scorer.py
scripts\check_macro_rolling_criteria_features.py
```

## 추가된 기준

### 1. 변화율

- 일별 데이터: 1영업일, 5영업일, 20영업일, 60영업일 변화율
- 월별 데이터: 1개월, 3개월, 6개월, 12개월 변화율
- 금리/스프레드 계열은 pct 변화율 외에 bp 변화도 같이 생성

### 2. rolling z-score

현재값을 직전 rolling window의 평균/표준편차와 비교합니다.

- 일별 기본 window: 252영업일
- 월별 기본 window: 60개월
- watch: |z| >= 2
- extreme: |z| >= 3

현재값은 평균/표준편차 계산에서 제외하므로 미래 데이터 누수 없이 작동합니다.

### 3. 평균회귀 기준

- z <= -2: 평균 대비 낮은 구간 → 평균회귀 반등 여지
- z >= +2: 평균 대비 높은 구간 → 평균회귀 하락 압력

### 4. 급등/급락 cutoff

고정 숫자가 아니라 직전 rolling window의 경험적 분위수를 씁니다.

- watch 급락/급등: 5% / 95%
- extreme 급락/급등: 1% / 99%

급등은 변화율이 양수일 때만, 급락은 변화율이 음수일 때만 판정합니다. 완만한 우상향 시계열에서 작은 양(+)의 변화가 하위 분위수라는 이유만으로 급락으로 분류되는 오류를 막기 위한 객관적 방향성 방어입니다.

기본 모드는 속도 때문에 latest row 기준 cutoff만 계산합니다. as-of-date 파이프라인에서는 각 실행의 latest row가 기준일이므로 미래 데이터 누수가 없습니다.

전체 과거 row별 cutoff가 필요할 때만 아래를 켜면 됩니다.

```powershell
$env:MACRO_ROLLING_FULL_HISTORY="1"
```

단, 전체 row별 rolling quantile은 속도가 느려질 수 있으므로 3~4분 목표에서는 기본값 `0`을 권장합니다.

## 객관 기준 근거

- z-score는 현재값이 과거 평균에서 표준편차 몇 개만큼 벗어났는지를 보는 표준화 통계량입니다.
- ±3σ는 공정관리 control chart에서 널리 쓰이는 이상 신호 기준이며, NIST Engineering Statistics Handbook도 3σ control limit을 설명합니다.
- 급등/급락 cutoff는 고정 숫자 대신 해당 지표의 과거 경험분포 분위수로 계산합니다. 지표별 변동성이 다르기 때문에 원달러, 금리, 유가, 지수에 같은 절대 숫자 cutoff를 박지 않습니다.
- 1/5/20/60영업일은 투자/시장 데이터에서 전일·주간·월간·분기 흐름을 나누는 관측 horizon으로 사용합니다. 월별 데이터에는 영업일 기준을 억지 적용하지 않고 1/3/6/12개월 horizon으로 변환했습니다.

## 확인 명령

```powershell
cd C:\path\to\team-a
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
$env:PYTHONPATH=(Resolve-Path .\src).Path

python -m py_compile .\src\macro_agent\rolling_criteria.py
python -m py_compile .\src\macro_agent\feature_builder.py
python -m py_compile .\src\macro_agent\scorer.py
python .\scripts\check_macro_rolling_criteria_features.py
```

## 속도 관련 권장값

3~4분 목표에서는 아래 기본값을 유지하세요.

```powershell
$env:MACRO_ROLLING_FULL_HISTORY="0"
```

과거 모든 row별 rolling cutoff가 필요한 백테스트 전용 실행에서만 `1`로 바꾸세요.

30개 CSV 기준 실행

.\scripts\run_pipeline_companies.ps1 `
  -Agent pipeline `
  -Csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  -ContinueOnError

DMA를 실제 과거 성과 기반으로 돌리려면 history CSV

$env:ALPHAPROVE_DMA_HISTORY_CSV="C:\Agent_6.8\data\반도체\_sector_common\history_sheets_exports\daily\signal_df_daily_2025-01.csv"
$env:ALPHAPROVE_DMA_ALPHA="0.99"

적용 후 기본실행

cd C:\path\to\team-a
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

.\scripts\run_pipeline_companies.ps1 -Agent pipeline -DefaultFive -ContinueOnError
