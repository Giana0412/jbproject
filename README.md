# AlphaProve: 딥테크 상장기업 신용·가치평가 멀티에이전트 프레임워크

개인투자자가 접근하기 어려운 딥테크 상장기업의 기술성, 재무 안정성, 시장성, 이슈, 거시환경을 5개 전문 에이전트가 병렬 분석하고, First Auditor와 Chair Agent가 검증·통합해 설명 가능한 종합 투자 보고서를 생성하는 프로젝트입니다.

---

## 1. 현재 실행 구조

```text
Finance Agent ┐
Market Agent  ├─> First Auditor ─> Chair Agent ─> 최종 종합 투자 보고서
Tech Agent    │        │                │
Issue Agent   │        │                └─ Tech Agent compact summary 반영
Macro Agent   ┘        └─ claim/evidence/actual-match 검증
```

- 공통 진입점: `main.py`
- 전문 에이전트: `finance`, `market`, `tech`, `issue`, `macro`
- 통합 에이전트: `chair`
- 검증 게이트: `auditor`
- 소스코드 위치: `src/`
- 데이터/산출물 위치: `data/`

---

## 2. 표준 data 구조

기존 `workspace` 중심 구조를 새 `data` 중심 구조로 정리했습니다. `src` 폴더 구조는 건드리지 않고, 데이터와 산출물만 분야별/기업별/에이전트별로 모읍니다.

```text
team-a/
├─ main.py
├─ requirements.txt
├─ README.md
├─ OPEN_FIRST.txt
├─ src/
│  ├─ finance_agent/
│  ├─ market_agent/
│  ├─ tech_agent/
│  ├─ issue_agent/
│  ├─ macro_agent/
│  ├─ auditor_agent/
│  ├─ chair_agent/
│  └─ common/
├─ scripts/
└─ data/
   ├─ common/
   │  └─ 투자경고종목.csv                  # 전 분야 공통 가능 파일
   └─ 반도체/
      ├─ common/
      │  ├─ data/
      │  │  ├─ Issue_Integration.xlsx
      │  │  └─ Market_통합.xlsx
      │  ├─ templates/
      │  │  ├─ tech_template.xlsx
      │  │  └─ tech_template_base.xlsx
      │  ├─ ml_universe/
      │  ├─ finance/
      │  ├─ market/
      │  ├─ issue/
      │  ├─ macro/
      │  ├─ tech/
      │  ├─ chair/
      │  └─ auditor/
      ├─ 네패스/
      │  ├─ common/
      │  │  └─ company.yaml
      │  ├─ finance/
      │  │  ├─ 네패스_재무.csv
      │  │  └─ 네패스_주식.csv              # 주식 CSV는 finance 입력으로 둠
      │  ├─ market/
      │  ├─ issue/
      │  ├─ macro/
      │  ├─ tech/
      │  │  └─ source/
      │  ├─ chair/
      │  └─ auditor/
      ├─ 한미반도체/
      ├─ 한솔케미칼/
      ├─ 덕산테코피아/
      └─ 엘티씨/
```

핵심 규칙은 다음과 같습니다.

- `data/<분야>/common/`: 분야별 공통 데이터, 템플릿, reference universe, 공통 산출물
- `data/<분야>/<기업명>/common/`: 기업별 공통 설정, 특히 `company.yaml`
- `data/<분야>/<기업명>/<agent>/`: 각 에이전트의 입력/산출물
- `*_재무.csv`, `*_주식.csv`: `finance` 폴더에 둡니다.
- `Market_통합.xlsx`: `data/<분야>/common/data/`에 둡니다.
- `Issue_Integration.xlsx`: `data/<분야>/common/data/`에 둡니다.
- Tech 원천 자료/KIPRIS CSV: `data/<분야>/<기업명>/tech/source/`에 둡니다.

---

## 3. 공통 실행 방식

이제 모든 에이전트는 아래 형태로 맞춥니다.

```powershell
python main.py <agent> --company-dir <slug> --company "<표시용 기업명>"
```

예시는 다음과 같습니다.

```powershell
python main.py finance --company-dir nepes --company "네패스"
python main.py market  --company-dir nepes --company "네패스"
python main.py issue   --company-dir nepes --company "네패스"
python main.py macro   --company-dir nepes --company "네패스"
python main.py tech    --company-dir nepes --company-name "네패스"
python main.py chair   --company-dir nepes --company "네패스"
```

Tech Agent는 기존 호환을 위해 `--company data/반도체/네패스/common/company.yaml` 방식도 지원합니다. 다만 공통 실행 습관은 `--company-dir` 기준을 권장합니다.

현재 5개 기본 기업 slug는 다음과 같습니다.

| slug | 표시 기업명 |
|---|---|
| `nepes` | 네패스 |
| `hanmi` | 한미반도체 |
| `hansol` | 한솔케미칼 |
| `duksan` | 덕산테코피아 |
| `ltc` | 엘티씨 |

---

## 4. 설치 순서

Windows PowerShell 기준입니다.

```powershell
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

PowerShell 실행 정책 오류가 있으면 현재 창에서만 허용합니다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Python 3.12에서는 일부 오래된 패키지 핀이 설치되지 않을 수 있습니다. `scipy==1.10.1` 같은 구버전 핀은 Python 3.12와 맞지 않으므로, 최신 `requirements.txt`에서는 Python 3.12 호환 버전으로 조정되어 있어야 합니다.

---

## 5. 실행 전 점검

```powershell
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

python -m py_compile .\main.py
python -m py_compile .\src\common\data_paths.py
python -m py_compile .\src\common\output_paths.py
python -m py_compile .\src\common\grounded_output.py
python -m py_compile .\src\finance_agent\runner.py
python -m py_compile .\src\market_agent\runner.py
python -m py_compile .\src\issue_agent\runner.py
python -m py_compile .\src\macro_agent\cli.py
python -m py_compile .\src\chair_agent\adapters.py
python -m py_compile .\src\chair_agent\graph.py
python -m py_compile .\src\tech_agent\runner.py
```

필수 데이터 확인 예시입니다.

```powershell
dir .\data\반도체\common\data\Issue_Integration.xlsx
dir .\data\반도체\common\data\Market_통합.xlsx
dir .\data\반도체\common\templates\tech_template.xlsx
dir .\data\반도체\common\templates\tech_template_base.xlsx
dir .\data\반도체\네패스\common\company.yaml
dir .\data\반도체\네패스\finance\네패스_재무.csv
dir .\data\반도체\네패스\finance\네패스_주식.csv
```

---

## 6. `.env` 주의사항

`.env` 파일은 절대 공유하거나 Git에 올리지 않습니다. 키 값은 README, 이슈, PR, 캡처에 노출하지 않습니다.

필요한 키 이름 예시는 다음과 같습니다.

```text
OPENAI_API_KEY
OPENAI_BASE_URL
OPENAI_MODEL
NVIDIA_PARALLEL_API_KEY
NVIDIA_PARALLEL_BASE_URL
NVIDIA_PARALLEL_MODEL
NVIDIA_API_KEY
NVIDIA_BASE_URL
NVIDIA_AUDITOR_MODEL
NVIDIA_WEB_VERIFY_KEY
NVIDIA_WEB_VERIFY_BASE_URL
NVIDIA_WEB_VERIFY_MODEL
DART_API_KEY
NEWS_API_KEY
ECOS_API_KEY
FRED_API_KEY
SERPER_API_KEY
KIPRIS_PLUS_API_KEY
```

---

## 7. 에이전트별 실행

### Finance

```powershell
python main.py finance --company-dir nepes --company "네패스"
```

입력 파일 위치:

```text
data/반도체/네패스/common/company.yaml
data/반도체/네패스/finance/네패스_재무.csv
data/반도체/네패스/finance/네패스_주식.csv
```

출력 위치:

```text
data/반도체/네패스/finance/
```

### Market

```powershell
python main.py market --company-dir nepes --company "네패스"
```

공용 입력 파일:

```text
data/반도체/common/data/Market_통합.xlsx
```

출력 위치:

```text
data/반도체/네패스/market/
```

### Issue

```powershell
python main.py issue --company-dir nepes --company "네패스"
```

공용 입력 파일:

```text
data/반도체/common/data/Issue_Integration.xlsx
```

출력 위치:

```text
data/반도체/네패스/issue/
```

### Macro

전체 task 실행:

```powershell
python main.py macro --company-dir nepes --company "네패스"
```

단일 task 실행:

```powershell
python main.py macro --company-dir nepes --company "네패스" --task fred
python main.py macro --company-dir nepes --company "네패스" --task ecos
python main.py macro --company-dir nepes --company "네패스" --task regulation_news
python main.py macro --company-dir nepes --company "네패스" --task rareearth_helium
```

출력 위치:

```text
data/반도체/네패스/macro/
```

### Tech

```powershell
python main.py tech --company-dir nepes --company-name "네패스"
```

Tech 원천 자료 위치:

```text
data/반도체/네패스/tech/source/
```

출력 위치:

```text
data/반도체/네패스/tech/
```

### Chair

```powershell
python main.py chair --company-dir nepes --company "네패스"
```

Chair는 내부적으로 5개 전문 에이전트를 실행하고 First Auditor 검증 후 최종 보고서를 생성합니다.

출력 위치:

```text
data/반도체/네패스/chair/
data/반도체/네패스/auditor/
```

---

## 8. 5개 기업 전체 테스트 순서

```powershell
$companies = @(
  @{dir="nepes";  name="네패스"},
  @{dir="hanmi";  name="한미반도체"},
  @{dir="hansol"; name="한솔케미칼"},
  @{dir="duksan"; name="덕산테코피아"},
  @{dir="ltc";    name="엘티씨"}
)

foreach ($c in $companies) {
  python main.py finance --company-dir $c.dir --company $c.name
  python main.py market  --company-dir $c.dir --company $c.name
  python main.py issue   --company-dir $c.dir --company $c.name
  python main.py macro   --company-dir $c.dir --company $c.name
  python main.py tech    --company-dir $c.dir --company-name $c.name
}
```

Chair까지 실행하려면 시간이 오래 걸릴 수 있습니다.

```powershell
python main.py chair --company-dir nepes --company "네패스"
```

---

## 9. 기존 workspace 처리

새 구조로 옮긴 뒤에는 기본적으로 `data/`를 기준으로 실행합니다. 다만 코드에는 과거 `workspace/` fallback이 일부 남아 있어, 누락 파일이 있으면 과거 위치에서도 읽을 수 있습니다.

권장 처리 순서는 다음과 같습니다.

1. `workspace`를 바로 삭제하지 말고 `workspace_legacy_backup` 같은 이름으로 백업합니다.
2. `data/반도체/...` 안에 `company.yaml`, CSV, XLSX, 템플릿, KIPRIS 파일이 모두 있는지 확인합니다.
3. 위의 py_compile과 단일 에이전트 실행을 통과한 뒤에만 과거 `workspace`를 정리합니다.
4. Git에는 `.env`, `.venv`, 대용량 임시 파일, 개인 경로가 들어가지 않게 확인합니다.

---

## Finance Agent 산출물 기준

현재 Finance Agent는 `Agent_6.8(4)(5)`에서 사용하던 산출물 구조를 유지합니다. 단, 입력/출력 경로는 최신 `data/<분야>/<기업명>/<agent>` 구조를 따릅니다.

- 재무 CSV: `data/반도체/<기업명>/finance/<기업명>_재무.csv`
- 주식 CSV: `data/반도체/<기업명>/finance/<기업명>_주식.csv`
- 산출물: `data/반도체/<기업명>/finance/<slug>_finance.json`
- packet: `data/반도체/<기업명>/finance/<slug>_finance_agent_packet.json`

예시:

```powershell
python main.py finance --company-dir nepes --company "네패스"
```

---
## AlphaProve data layout

표준 구조는 `data/common`, `data/<분야>/common`, `data/<분야>/<기업명>/common` 입니다.

새 분야 생성 예시:

```powershell
python scripts\create_field_structure.py --field 이차전지
python scripts\create_field_structure.py --field 바이오 --company samsungbio:삼성바이오로직스:207940:KOSPI
```

---
## Current Data Layout Standard

```text
data/
  common/                         # 전체 분야 공통
    macro/
    투자경고종목.csv
  반도체/
    common/                       # 반도체 5개 기업 공통
      data/
      templates/
      ml_universe/
    네패스/
      common/                     # 네패스의 모든 에이전트 공통
        company.yaml
      finance/
      market/
      issue/
      macro/
      tech/
      chair/
      auditor/
```
