# AlphaProve: 딥테크 상장기업 신용·가치평가 멀티에이전트 프레임워크

개인투자자가 접근하기 어려운 딥테크 상장기업의 **기술성, 재무 안정성, 시장성, 이슈, 거시환경, 독립 가치평가**를 6개 전문 에이전트가 분석하고, First Auditor와 Chair Agent가 검증·통합해 설명 가능한 종합 투자 보고서와 대시보드용 산출물을 생성하는 프로젝트입니다.

---

## 1. 최신 기준 전체 구조

```text
Data Intake
  ├─ finance_intake
  ├─ market_intake
  ├─ tech_intake
  ├─ valuation_intake
  ├─ issue_intake
  └─ macro_intake
        ↓
6 Specialist Agents
  ├─ Finance Agent      : 재무 안정성·수익성·CSV 기반 핵심 지표
  ├─ Market Agent       : 주가·시장·피어/시장 신호
  ├─ Tech Agent         : 기술성·KIPRIS/IP·Tech-to-Value Bridge
  ├─ Valuation Agent    : 자체 DART·주가·발행주식 수 intake 기반 DCF/WACC/Peer/Workbook
  ├─ Issue Agent        : 뉴스·RSS·이슈 신호
  └─ Macro Agent        : 금리·환율·경기·원자재/정책 환경
        ↓
First Auditor
  └─ claims/evidences/source_contexts 기반 근거-주장 일치성 검증
        ↓
Chair Agent
  └─ 6개 에이전트 의견을 가중 통합해 최종 매수/보유/매도 보고서 생성
```

최신 Chair 기본 가중치는 다음과 같습니다.

| Agent | Weight | 역할 |
|---|---:|---|
| finance | 0.25 | 재무 안정성·수익성 |
| market | 0.20 | 시장/주가/거래 신호 |
| tech | 0.20 | 기술/IP/사업화 연결 |
| valuation | 0.15 | DCF/WACC/Peer/민감도/대시보드 산출물 |
| issue | 0.10 | 뉴스·이슈·공시성 리스크 |
| macro | 0.10 | 거시환경 보조 신호 |

---

## 2. 처음 실행 전 설정

PowerShell 기준입니다.

```powershell
cd C:\Agent_6.8
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
```

가상환경이 없으면:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`.env`에는 실제 키 값을 넣되 GitHub에 올리지 않습니다.

```text
DART_API_KEY=...
OPEN_DART_API_KEY=...        # 없어도 DART_API_KEY를 자동 인식하도록 일부 intake에서 보완
NVIDIA_PARALLEL_API_KEY=...
NVIDIA_API_KEY=...
KIPRIS_PLUS_API_KEY=...
NEWS_API_KEY=...
FRED_API_KEY=...
```

---

## 3. 가장 권장되는 실행 방식

### 3-1. 전체 파이프라인 한 번에 실행

```powershell
python main.py pipeline --company-dir nepes --company "네패스"
```

이 명령은 다음 순서로 실행됩니다.

```text
data_intake → finance/market/tech/valuation/issue/macro agent → First Auditor → Chair report
```

Auditor 기준이 아직 조정 중이라 보고서 생성을 우선 보고 싶으면:

```powershell
python main.py pipeline --company-dir nepes --company "네패스" --fail-open
```

### 3-2. Chair만 실행

Chair 그래프도 내부적으로 data_intake → 6개 agent → auditor → chair 흐름을 갖습니다.

```powershell
python main.py chair --company-dir nepes --company "네패스"
```

Data Intake를 Chair 앞에서 생략하고 싶으면:

```powershell
$env:CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS="1"
python main.py chair --company-dir nepes --company "네패스"
```

---

## 4. 개별 단계별 명령어

### 4-1. Data Intake 전체

```powershell
python main.py data-intake --company-dir nepes --company "네패스"
```

특정 intake만 실행:

```powershell
python main.py data-intake --company-dir nepes --company "네패스" --agents "valuation"
python main.py data-intake --company-dir nepes --company "네패스" --agents "macro,market,issue,finance,tech,valuation"
```

### 4-2. Valuation Intake

Valuation Agent는 기존 finance_agent 산출물을 읽지 않고, 자체 전용 데이터를 만듭니다.

```powershell
python main.py valuation-intake --company-dir nepes --company "네패스"
```

생성 경로:

```text
data\반도체\네패스\valuation\intake\
```

핵심 산출물 예시:

```text
valuation_intake_manifest.json
valuation_raw_dart_accounts.csv
valuation_normalized_financials.csv
valuation_price_history.csv
valuation_share_count.csv
valuation_peer_universe.csv
```

### 4-3. 6개 Agent 개별 실행

```powershell
python main.py finance --company "네패스"
python main.py market --company-dir nepes --company "네패스"
python main.py tech --company-dir nepes --company-name "네패스"
python main.py valuation --company-dir nepes --company "네패스"
python main.py issue --company-dir nepes --company "네패스"
python main.py macro --company-dir nepes --company "네패스"
```

### 4-4. Auditor 단독 실행

```powershell
python main.py auditor --company-dir nepes --company "네패스"
```

Auditor가 실패해도 종료코드 0으로 보고 싶으면:

```powershell
python main.py auditor --company-dir nepes --company "네패스" --fail-open
```

### 4-5. Chair 실행

```powershell
python main.py chair --company-dir nepes --company "네패스"
```

---

## 5. 5개 반도체 기업 일괄 실행 예시

```powershell
python main.py pipeline --company-dir nepes --company "네패스" --fail-open
python main.py pipeline --company-dir hanmi --company "한미반도체" --fail-open
python main.py pipeline --company-dir hansol --company "한솔케미칼" --fail-open
python main.py pipeline --company-dir duksan --company "덕산테코피아" --fail-open
python main.py pipeline --company-dir ltc --company "엘티씨" --fail-open
```

Valuation만 5개 기업 체크:

```powershell
python main.py valuation-intake --company-dir nepes --company "네패스"
python main.py valuation --company-dir nepes --company "네패스"

python main.py valuation-intake --company-dir hanmi --company "한미반도체"
python main.py valuation --company-dir hanmi --company "한미반도체"

python main.py valuation-intake --company-dir hansol --company "한솔케미칼"
python main.py valuation --company-dir hansol --company "한솔케미칼"

python main.py valuation-intake --company-dir duksan --company "덕산테코피아"
python main.py valuation --company-dir duksan --company "덕산테코피아"

python main.py valuation-intake --company-dir ltc --company "엘티씨"
python main.py valuation --company-dir ltc --company "엘티씨"

python .\scripts\check_valuation_5companies.py
```

---

## 6. 산출물 경로 규칙

기본 구조는 다음과 같습니다.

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

Valuation Agent 산출물:

```text
data\반도체\네패스\valuation\nepes_valuation_metrics.json
data\반도체\네패스\valuation\nepes_valuation_workbook.xlsx
data\반도체\네패스\valuation\nepes_dashboard_payload.json
data\반도체\네패스\valuation\nepes_valuation_validation.json
data\반도체\네패스\valuation\nepes_valuation_report.md
```

Chair 보고서 산출물은 주로 다음 위치에 저장됩니다.

```text
data\반도체\네패스\chair\
workspace\outputs\
```

---

## 7. 정리해도 되는 런타임 파일

아래는 GitHub에 올리지 않아도 되는 실행 부산물입니다.

```text
.venv\
__pycache__\
*.pyc
.pytest_cache\
.mypy_cache\
.ruff_cache\
```

정리 전 dry-run:

```powershell
python .\scripts\clean_runtime_artifacts.py
```

실제 삭제:

```powershell
python .\scripts\clean_runtime_artifacts.py --apply
```

삭제하면 안 되는 것:

```text
data\반도체\...\_company_common\company.yaml
data\반도체\...\valuation\
src\
main.py
README.md
OPEN_FIRST.txt
.env.example 또는 키 이름 안내 파일
```

`.env`는 절대 공유하거나 커밋하지 않습니다.

---

## 8. 자주 나는 오류

### Finance 단독 실행과 Chair 실행 문구가 다를 때

`finance_agent`는 건드리지 않고 Chair adapter에서 finance 반환값의 `chair_json`을 펼쳐 쓰도록 연결합니다. 따라서 Chair에서는 finance summary가 보수적으로 정규화될 수 있습니다.

### Valuation 주가 데이터가 0건일 때

```powershell
python main.py valuation-intake --company-dir nepes --company "네패스"
python main.py valuation --company-dir nepes --company "네패스"
```

이후 확인:

```powershell
python .\scripts\check_valuation_outputs.py --company-dir nepes
```

### Auditor 실패로 Chair가 멈출 때

개발 중에는 다음 옵션을 사용합니다.

```powershell
python main.py pipeline --company-dir nepes --company "네패스" --fail-open
```

또는:

```powershell
$env:AUDITOR_FIRST_FAIL_OPEN="1"
python main.py chair --company-dir nepes --company "네패스"
```

운영/제출용에서는 fail-open을 끄고 Auditor 기준을 통과시키는 것이 좋습니다.
