# 딥테크 상장기업 신용·가치평가 멀티에이전트 프레임워크

## 1. 프로젝트 개요
이 저장소는 여러 기능별 에이전트를 하나의 프로젝트에서 통합 관리하고,  
루트 `main.py`를 공통 진입점으로 사용하는 멀티 에이전트 구조입니다.

현재 프로젝트는 기능별 에이전트를 `src/` 아래에 모듈형으로 배치하고,  
실행에 필요한 데이터·템플릿·회사 설정 파일은 `workspace/` 아래에서 관리하는 방식으로 정리되어 있습니다.

핵심 목표는 다음과 같습니다.

- 기능별 에이전트 코드를 하나의 저장소에서 통합 관리
- 루트 `main.py`를 통해 에이전트를 선택 실행
- 로컬 환경에서 재현 가능한 실행 구조 확보
- 경로 하드코딩을 줄이고 `config.py` 중심으로 경로 통일
- 회사별 설정과 데이터 파일명을 분리해 유지보수성 향상

---

## 2. 현재 포함된 에이전트

현재 `src/` 아래에는 다음 에이전트가 포함되어 있습니다.

- `tech_agent`
- `issue_agent`
- `market_agent`
- `macro_agent`
- `finance_agent`

---

## 3. 실행 예시

루트 `main.py`를 공통 진입점으로 사용합니다.

```bash
python main.py tech --company workspace/companies/nepes/company.yaml
python main.py issue
python main.py market
python main.py macro --task fred
python main.py finance --company-dir nepes
python main.py finance --company-dir hanmi

## 4. 권장 폴더 구조
team-a/
├─ main.py
├─ requirements.txt
├─ README.md
├─ OPEN_FIRST.txt
├─ docs/
├─ scripts/
├─ src/
│  ├─ tech_agent/
│  ├─ issue_agent/
│  ├─ market_agent/
│  ├─ macro_agent/
│  └─ finance_agent/
├─ workspace/
│  ├─ companies/
│  │  ├─ nepes/
│  │  │  ├─ company.yaml
│  │  │  ├─ 네패스_재무.csv
│  │  │  └─ 네패스_주식.csv
│  │  ├─ hanmi/
│  │  ├─ duksan/
│  │  ├─ hansol/
│  │  └─ ltc/
│  ├─ data/
│  │  ├─ Issue_Integration.xlsx
│  │  └─ Market_통합.xlsx
│  ├─ outputs/
│  └─ templates/
│     ├─ tech_template.xlsx
│     └─ tech_template_base.xlsx
└─ data/

## 4. 가상 환경
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

## 5. 에이전트별 필수 파일

5-1. tech_agent

아래 두 템플릿 파일이 반드시 있어야 합니다.

workspace/templates/tech_template.xlsx
workspace/templates/tech_template_base.xlsx

5-2. issue_agent

이슈 통합 엑셀 파일은 아래 경로를 기준으로 사용합니다.

workspace/data/Issue_Integration.xlsx

excel_loader.py가 별도 하드코딩 경로를 쓰지 않고,
config.py 기준 경로를 따르도록 통일하는 것이 원칙입니다.

5-3. market_agent

마켓 통합 엑셀 파일은 아래 경로를 기준으로 사용합니다.

workspace/data/Market_통합.xlsx

팀 환경 재현성을 위해 로컬 임의 경로나 외부 다운로드 의존보다는
workspace/data/ 기준으로 맞추는 것을 권장합니다.

5-4. finance_agent

회사별 설정은 아래 구조를 따릅니다.

workspace/companies/<slug>/company.yaml
workspace/companies/<slug>/<재무csv>
workspace/companies/<slug>/<주식csv>

## 6. 실행 체크리스트

실행 전에 아래 항목을 먼저 확인하세요.

.venv 활성화 여부
pip install -r requirements.txt 완료 여부
.env 존재 여부
API 키 설정 여부
workspace/templates/ 템플릿 존재 여부
workspace/data/Issue_Integration.xlsx 존재 여부
workspace/data/Market_통합.xlsx 존재 여부
workspace/companies/<slug>/company.yaml 존재 여부
finance용 finance_file, stock_file가 실제 파일명과 일치하는지 여부