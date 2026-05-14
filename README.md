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
