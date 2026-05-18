# AlphaProve: 딥테크 상장기업 신용·가치평가 멀티에이전트 프레임워크

개인투자자가 접근하기 어려운 딥테크 상장기업의 **재무 체력, 시장성, 기술/IP, 독립 가치평가, 이슈, 거시환경**을 6개 전문 에이전트가 분석하고, **First Auditor**와 **Chair Agent**가 검증·통합해 설명 가능한 투자 보고서와 대시보드용 산출물을 생성하는 프로젝트입니다.

이 README는 기존 실행 흐름을 유지하되, 최신 구조인 **6개 전문 에이전트 + 3단계 First Auditor + 개인투자자용 Chair 보고서** 기준으로 보완한 실행 안내입니다.

---

## 1. 최신 전체 구조

```text
Data Intake
  ├─ Finance Intake        : 재무 CSV/주가/변동성/투자경고 등 기초 데이터
  ├─ Tech Intake           : KIPRIS/특허 CSV/Tech 템플릿/IP feature 수집
  ├─ Valuation Intake      : DART/주가/발행주식 수/피어/208개 반도체 universe
  ├─ Macro Intake          : 금리/환율/유가/거시 변수
  ├─ Market                : 별도 intake 없이 에이전트가 직접 원천 호출 가능
  └─ Issue                 : 별도 intake 없이 뉴스/RSS/API 기반 직접 실행 가능
        ↓
6 Specialist Agents
  ├─ Finance Agent         : 재무 안정성·수익성·현금흐름·부채 부담
  ├─ Market Agent          : 주가·시장·피어/시장 신호
  ├─ Tech Agent            : 기술성·KIPRIS/IP·Tech-to-Value Bridge
  ├─ Valuation Agent       : DCF/WACC/Peer/Football Field/Workbook/대시보드 payload
  ├─ Issue Agent           : 뉴스·RSS·이슈 신호
  └─ Macro Agent           : 금리·환율·경기·원자재·정책 환경
        ↓
First Auditor
  ├─ 1차: 숫자·단위·스케일·기업 범위·내부 일관성 검증
  ├─ 2차: 딥테크·IB·가치평가·특허/IP framework 검증
  └─ 3차: Chair 전달 전 매수/보유/매도 방향성 신호 생성
        ↓
Chair Agent
  └─ 각 에이전트 JSON 원본은 유지하고, 최종 보고서에서만 개인투자자용 쉬운 언어로 변환
```

---

## 2. 처음 실행 전 환경 설정

PowerShell 기준입니다.

```powershell
cd C:\Agent_6.8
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
NEWS_API_KEY=...
```

---

## 3. 5개 반도체 기본 기업명

| company-dir | company |
|---|---|
| nepes | 네패스 |
| hanmi | 한미반도체 |
| hansol | 한솔케미칼 |
| duksan | 덕산테코피아 |
| ltc | 엘티씨 |

---

## 4. 가장 권장되는 실행 방식

### 4-1. 단일 기업 전체 파이프라인

```powershell
python main.py pipeline --company-dir nepes --company "네패스"
```

실행 순서:

```text
data_intake → finance/market/tech/valuation/issue/macro → auditor → chair
```

Auditor가 아직 조정 중이라 Chair 보고서 생성을 우선 확인하고 싶으면:

```powershell
python main.py pipeline --company-dir nepes --company "네패스" --fail-open
```

### 4-2. Chair 단독 실행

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

## 5. Data Intake 단계별 실행

### 5-1. Data Intake 전체

```powershell
python main.py data-intake --company-dir nepes --company "네패스"
```

### 5-2. 특정 intake만 실행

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

## 6. 6개 전문 에이전트 개별 실행

### 6-1. Finance Agent

```powershell
python main.py finance --company "네패스"
```

주요 산출물:

```text
data\반도체\네패스\finance\
```

### 6-2. Market Agent

```powershell
python main.py market --company-dir nepes --company "네패스"
```

Market Agent는 `MARKET_WORKBOOK_URL` 또는 로컬 공통 파일을 참조할 수 있습니다. URL은 `.env`에서 읽고, 코드에 직접 하드코딩하지 않습니다.

### 6-3. Tech Intake + Tech Agent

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

### 6-4. Valuation Intake + Valuation Agent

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

### 6-5. Issue Agent

```powershell
python main.py issue --company-dir nepes --company "네패스"
```

주의: PowerShell에서 긴 대시 `—`가 아니라 일반 하이픈 `--`를 사용해야 합니다.

### 6-6. Macro Agent

```powershell
python main.py macro --company-dir nepes --company "네패스"
```

FRED/OECD 등 외부 키가 없거나 제한되면 fallback 산출물이 생성될 수 있습니다.

---

## 7. Auditor와 Chair 실행

### 7-1. Auditor 단독

```powershell
python main.py auditor --company-dir nepes --company "네패스" --json
```

Fail-open으로 확인:

```powershell
python main.py auditor --company-dir nepes --company "네패스" --json --fail-open
```

### 7-2. Chair 단독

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

## 8. 5개 반도체 기업 전체 파이프라인 실행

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

## 9. 5개 기업을 에이전트별로 일괄 실행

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

## 10. 산출물 경로 규칙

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

## 11. 자주 나는 오류와 확인 방법

### 11-1. Finance Intake에서 `--mode` 오류

Data Intake runner가 finance intake를 호출할 때 `--mode`가 필요할 수 있습니다. 최신 패치에서는 finance intake 기본 모드를 보완했지만, 단독 실행 시에는 아래처럼 명시할 수 있습니다.

```powershell
python main.py data-intake --company-dir nepes --company "네패스" --agents "finance"
```

### 11-2. Market workbook이 로컬에 생기는 문제

`MARKET_WORKBOOK_URL`은 `.env`에 두고, 코드는 URL을 하드코딩하지 않습니다. 원격 xlsx는 가능하면 메모리에서 읽고 로컬 공통 폴더에 불필요하게 저장하지 않습니다.

확인:

```powershell
Test-Path .\data\반도체\_sector_common\data\Market_통합.xlsx
Test-Path .\data\반도체\_sector_common\source_data\Market_통합.xlsx
Test-Path .\data\Market_통합.xlsx
```

### 11-3. KIPRIS Plus 승인 전 Tech Intake

승인 전에는 `--skip-network` 또는 기존 특허 CSV 기반으로 실행하고, 승인 후 `claims,citation,family`를 단계적으로 추가 수집합니다.

### 11-4. Auditor 실패로 Chair가 멈출 때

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

## 12. 정리해도 되는 런타임 파일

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

## 13. 25개 기업 실행 업데이트

기존 5개 기업 실행 방식은 그대로 유지하고, 25개 기업으로 확장할 때는 **기업 목록을 먼저 한 곳에 고정한 뒤 동일한 명령을 반복 실행**합니다.

권장 기업 목록 파일 형식은 다음과 같습니다.

```text
data\반도체\_sector_common\universe\selected_25_companies.csv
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

25개 기업 전체를 돌릴 때는 위 CSV에 25개 기업을 모두 넣은 뒤 아래 스크립트를 사용합니다.  
`company_dir`은 폴더명, `company`는 실제 기업명입니다.

---

### 13-1. 25개 기업 목록 불러오기

PowerShell에서 실행합니다.

```powershell
cd C:\Agent_6.8
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\Activate.ps1

$companies = Import-Csv ".\data\반도체\_sector_common\universe\selected_25_companies.csv"
```

목록이 제대로 읽혔는지 확인합니다.

```powershell
$companies | Format-Table company_dir, company
$companies.Count
```

정상이라면 `25`가 출력되어야 합니다.

---

### 13-2. 25개 기업 전체 파이프라인 실행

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

### 13-3. 25개 기업 Data Intake만 일괄 실행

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

## 14. 25개 기업 에이전트별 실행 코드

25개 기업을 한 번에 돌릴 때도, 문제가 생긴 에이전트만 다시 돌릴 수 있도록 에이전트별 명령을 분리해 둡니다.

---

### 14-1. Finance Agent 25개 기업 실행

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

### 14-2. Market Agent 25개 기업 실행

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

### 14-3. Tech Intake 25개 기업 실행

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

### 14-4. Tech Agent 25개 기업 실행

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

### 14-5. Valuation Intake 25개 기업 실행

```powershell
foreach ($c in $companies) {
  Write-Host "============================================================"
  Write-Host "[VALUATION INTAKE] $($c.company) / $($c.company_dir)"
  Write-Host "============================================================"

  python main.py valuation-intake --company-dir $c.company_dir --company $c.company
}
```

---

### 14-6. Valuation Agent 25개 기업 실행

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

### 14-7. Issue Agent 25개 기업 실행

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

### 14-8. Macro Agent 25개 기업 실행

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

### 14-9. Auditor 25개 기업 실행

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

### 14-10. Chair 25개 기업 실행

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

## 15. 25개 기업 권장 실행 순서

25개 기업 전체를 안정적으로 돌릴 때는 아래 순서를 권장합니다.

```text
1. selected_25_companies.csv 준비
2. data-intake 전체 또는 agent별 intake 실행
3. finance / market / tech / valuation / issue / macro 실행
4. auditor 실행
5. chair 실행
6. chair report와 auditor_chair_packet 확인
```

PowerShell 전체 실행 예시는 아래와 같습니다.

```powershell
cd C:\Agent_6.8
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\Activate.ps1

$companies = Import-Csv ".\data\반도체\_sector_common\universe\selected_25_companies.csv"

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

## 16. 25개 기업 실행 결과 빠른 점검

25개 기업 실행 후 누락된 Chair 보고서를 확인합니다.

```powershell
$companies = Import-Csv ".\data\반도체\_sector_common\universe\selected_25_companies.csv"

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

## 17. 성과평가용 weighted_signal 추출 준비

25개 기업 평가에서는 `final_recommendation`보다 `weighted_signal`을 성과평가 기준으로 사용합니다.  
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
$companies = Import-Csv ".\data\반도체\_sector_common\universe\selected_25_companies.csv"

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

# 18. AlphaProve Agent History DB-only 실행 패치

## 핵심 변경

이번 패치는 `agent_history.db`를 단순 파일 경로 목록이 아니라 **입력 JSON 본문과 결과 JSON/MD 본문을 모두 저장하는 저장소**로 사용하게 합니다.

### 기존 정식 JSON 위치

정식 agent JSON은 그대로 아래 위치가 기준입니다.

```text
data/반도체/<기업명>/<agent>/<json 파일>
```

예:

```text
data/반도체/네패스/market/nepes_market_agent_packet.json
data/반도체/네패스/chair/nepes_chair_agent_packet.json
```

## 1. DB 초기화/문법 확인

```powershell
cd C:\Agent_6.8
$env:PYTHONPATH=(Resolve-Path .\src).Path
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

python -m py_compile .\src\common\agent_history.py
python -m py_compile .\src\chair_agent\graph.py
python -m py_compile .\scripts\archive_agent_outputs_to_history_db.py
python -m py_compile .\scripts\run_chair_history_db_only_all.py
python -m py_compile .\scripts\export_agent_history_results_to_csv.py
python -m py_compile .\scripts\quarantine_sector_common_generated_json.py
```

---

## 2. 현재 agent JSON을 history DB에 저장

단일 기업:

```powershell
python .\scripts\archive_agent_outputs_to_history_db.py `
  --field "반도체" `
  --company-dir nepes `
  --company "네패스" `
  --as-of-date "2025-05-01"
```

30개 기업 전체:

```powershell
python .\scripts\archive_agent_outputs_to_history_db.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"
```

이때 DB에는 `source_file`만 저장되는 것이 아니라 `payload_json`에 실제 JSON 본문이 저장됩니다.

---

## 3. DB snapshot을 입력으로 Chair 실행 + 결과도 DB에만 저장

테스트 2개:

```powershell
python .\scripts\run_chair_history_db_only_all.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --limit 2 `
  --fail-open
```

30개 전체:

```powershell
python .\scripts\run_chair_history_db_only_all.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --fail-open
```

이 스크립트는 내부적으로 아래 환경변수를 켭니다.

```text
ALPHAPROVE_USE_AGENT_HISTORY=1
ALPHAPROVE_DB_ONLY_OUTPUT=1
ALPHAPROVE_AS_OF_DATE=2025-05-01
ALPHAPROVE_FIELD=반도체
```

따라서 Chair는 각 agent를 새로 돌리지 않고 `agent_history.db`의 입력 JSON을 읽습니다. Chair 최종 JSON/MD도 로컬 chair 폴더에 쓰지 않고 `agent_run_results` 테이블에 저장합니다.

단, Auditor 내부 receipt 등 기존 코드의 일부 중간 파일은 별도 모듈에서 생성될 수 있습니다. 이번 패치의 핵심은 **Chair 산출물 JSON/MD를 DB 중심으로 전환**하는 것입니다.

---

## 4. CSV 저장 위치

DB-only 실행 결과 CSV는 아래에만 저장됩니다.

```text
data/반도체/_sector_common/history_db_exports/
```

즉, 향후 1년치 일일 실행에서는 날짜별로 DB에 저장하고, 로컬에는 CSV만 남기는 구조로 운영할 수 있습니다.

---

## 5. DB에 저장된 Chair 결과만 다시 CSV로 export

```powershell
python .\scripts\export_agent_history_results_to_csv.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --run-id "위에서_출력된_run_id"
```

---

## 6. 기존 파일 중 없애도 되는 것

삭제해도 되는 후보는 **정식 agent JSON이 아닌 배치 복사본/로그/백업 폴더**입니다.

삭제/격리 가능:

```text
data/반도체/_sector_common/chair_rerun_outputs
data/반도체/_sector_common/chair_rerun_backups
data/반도체/_sector_common/chair_rerun_logs
data/반도체/_sector_common/chair_rerun_results
data/반도체/_sector_common/chair_replay_logs
data/반도체/_sector_common/chair_replay_results
```

삭제하면 안 되는 기준 파일:

```text
data/agent_history.db
data/반도체/<기업명>/<agent>/*.json
data/반도체/_sector_common/universe/*.csv
src/common/agent_history.py
src/chair_agent/graph.py
scripts/archive_agent_outputs_to_history_db.py
scripts/run_chair_history_db_only_all.py
```

정리 원칙:

```text
정식 원본: data/반도체/<기업명>/<agent>/
일괄 실행 복사본: data/반도체/_sector_common/chair_rerun_outputs 등
DB 저장본: data/agent_history.db
최종 비교/성과용 표: data/반도체/_sector_common/history_db_exports/*.csv
```

# 19. AlphaProve History DB-only v2: auditor_chair_packet 저장 포함

## 목적

이 패치는 1년치 과거 일자별 실행을 대비해 아래 3가지를 DB 중심으로 관리합니다.

1. 각 일자별 입력 agent JSON snapshot 저장
2. 각 일자별 First Auditor → Chair 전달 패킷(`auditor_chair_packet.json`) DB 저장
3. Chair 최종 JSON/MD도 DB 저장 후, 로컬에는 CSV export만 생성

로컬에 계속 쌓이는 JSON/MD 파일을 줄이고, 성능검증용 CSV는 `data/반도체/_sector_common/history_db_exports/` 아래만 생성하는 구조입니다.

---

## 핵심 테이블

### 1) agent_snapshots

입력 agent 결과를 저장합니다.

- finance
- market
- tech
- valuation
- issue
- macro

각 row는 `as_of_date + field + company_dir + agent` 기준으로 1개입니다.

### 2) agent_run_results

실행 결과 산출물을 저장합니다.

이번 v2에서 저장되는 output_kind는 아래와 같습니다.

- `auditor_chair_packet_json` : First Auditor가 Chair에 넘기는 compact packet
- `chair_json` : Chair 최종 JSON
- `chair_agent_packet_json` : 기존 chair agent packet 역할
- `chair_report_md` : Chair 최종 보고서 Markdown 본문

---

## 적용 후 문법 확인

```powershell
cd C:\Agent_6.8
$env:PYTHONPATH=(Resolve-Path .\src).Path
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

python -m py_compile .\src\common\agent_history.py
python -m py_compile .\src\chair_agent\graph.py
python -m py_compile .\scripts\archive_agent_outputs_to_history_db.py
python -m py_compile .\scripts\archive_auditor_chair_packets_to_history_db.py
python -m py_compile .\scripts\run_chair_history_db_only_all.py
python -m py_compile .\scripts\run_chair_history_db_only_date_range_all.py
python -m py_compile .\scripts\export_agent_history_results_to_csv.py
python -m py_compile .\scripts\export_auditor_chair_packets_to_csv.py
```

---

## 1단계: 특정 일자 agent snapshot DB 저장

현재 로컬 agent JSON을 2025-05-01 기준 snapshot으로 DB에 저장합니다.

```powershell
python .\scripts\archive_agent_outputs_to_history_db.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"
```

이 단계는 입력 agent JSON을 DB에 저장합니다.

---

## 2단계: DB snapshot으로 Chair 실행 + auditor_chair_packet DB 저장

2개 기업 테스트:

```powershell
python .\scripts\run_chair_history_db_only_all.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --limit 2 `
  --fail-open
```

30개 전체:

```powershell
python .\scripts\run_chair_history_db_only_all.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --fail-open
```

이 실행에서는 환경변수로 아래가 자동 설정됩니다.

```text
ALPHAPROVE_USE_AGENT_HISTORY=1
ALPHAPROVE_DB_ONLY_OUTPUT=1
ALPHAPROVE_SAVE_AUDITOR_CHAIR_PACKET_TO_DB=1
```

따라서 `auditor_chair_packet.json` 파일을 로컬에 복사 저장하지 않고, DB `agent_run_results`에 `agent='auditor'`, `output_kind='auditor_chair_packet_json'`으로 저장합니다.

---

## 3단계: auditor_chair_packet만 CSV로 확인

```powershell
python .\scripts\export_auditor_chair_packets_to_csv.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --run-id "실행시_출력된_run_id"
```

저장 위치:

```text
data\반도체\_sector_common\history_db_exports\auditor_chair_packets_*.csv
```

---

## 4단계: 기존 로컬 auditor_chair_packet.json도 DB에 넣고 싶을 때

이미 로컬에 생성된 파일이 있다면 아래로 DB에 archive할 수 있습니다.

```powershell
python .\scripts\archive_auditor_chair_packets_to_history_db.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv"
```

단일 기업만 저장:

```powershell
python .\scripts\archive_auditor_chair_packets_to_history_db.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --company-dir nepes `
  --company "네패스"
```

---

## 5단계: 1년치 일자 범위 실행

1년 전체를 바로 돌리기 전에 5영업일 정도로 먼저 테스트하세요.

```powershell
python .\scripts\run_chair_history_db_only_date_range_all.py `
  --field "반도체" `
  --start-date "2025-05-01" `
  --end-date "2025-05-09" `
  --business-days-only `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --limit 2 `
  --fail-open
```

1년치 전체 예시:

```powershell
python .\scripts\run_chair_history_db_only_date_range_all.py `
  --field "반도체" `
  --start-date "2025-05-01" `
  --end-date "2026-04-30" `
  --business-days-only `
  --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" `
  --fail-open
```

주의: 이 명령은 각 날짜에 대해 `agent_snapshots`가 이미 있어야 합니다. 즉, 날짜별 finance/market/tech/valuation/issue/macro snapshot이 먼저 DB에 들어가 있어야 합니다.

---

## 이제 파일 구분

정식 입력 JSON:

```text
data\반도체\<기업명>\<agent명>\*.json
```

DB-only historical output:

```text
data\agent_history.db
```

CSV export만 유지:

```text
data\반도체\_sector_common\history_db_exports\*.csv
```

격리 또는 삭제 가능 후보:

```text
data\반도체\_sector_common\chair_rerun_outputs
data\반도체\_sector_common\chair_rerun_backups
data\반도체\_sector_common\chair_rerun_logs
data\반도체\_sector_common\chair_rerun_results
data\반도체\_sector_common\chair_replay_logs
data\반도체\_sector_common\chair_replay_results
```

삭제하면 안 되는 것:

```text
data\agent_history.db
data\반도체\<기업명>\<agent명>\*.json
data\반도체\_sector_common\universe\*.csv
```

# run_id 확인 (터미널 입력)

cd C:\Agent_6.8

@'
import sqlite3
from pathlib import Path

db_path = Path("data/agent_history.db")

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row

rows = conn.execute("""
SELECT
    run_id,
    field,
    as_of_date,
    COUNT(*) AS saved_rows,
    MIN(created_at) AS first_saved_at,
    MAX(created_at) AS last_saved_at
FROM agent_run_results
WHERE field = ?
  AND as_of_date = ?
GROUP BY run_id, field, as_of_date
ORDER BY MAX(created_at) DESC
""", ("반도체", "2025-05-01")).fetchall()

print("=" * 80)
print("[최근 DB 저장 run_id 목록]")
print("=" * 80)

if not rows:
    print("저장된 run_id가 없습니다.")
else:
    for r in rows:
        print(
            f"run_id={r['run_id']} | "
            f"field={r['field']} | "
            f"as_of_date={r['as_of_date']} | "
            f"rows={r['saved_rows']} | "
            f"last_saved_at={r['last_saved_at']}"
        )

conn.close()
'@ | Set-Content .\scripts\list_history_run_ids.py -Encoding UTF8

python .\scripts\list_history_run_ids.py

ex. python .\scripts\export_auditor_chair_packets_to_csv.py `
  --field "반도체" `
  --as-of-date "2025-05-01" `
  --run-id "chair_db_only_2025-05-01_20260518_085442"