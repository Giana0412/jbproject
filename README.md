# TEAM-A 멀티 에이전트 프로젝트

## 1. 프로젝트 개요
이 프로젝트는 여러 기능별 에이전트를 하나의 저장소에서 관리하고,  
루트 `main.py`를 공통 진입점으로 사용하는 멀티 에이전트 구조를 목표로 합니다.

현재 저장소는 기존 단일 `tech_agent` 중심 구조에서 확장되어,  
기능별 에이전트를 `src/` 아래에 모듈형으로 배치하는 방식으로 정리되었습니다.

주요 목적은 다음과 같습니다.

- 기능별 에이전트 코드를 하나의 저장소에서 통합 관리
- 루트 `main.py`를 통해 에이전트를 선택 실행
- Colab 기반 코드를 로컬 Python 패키지 구조로 변환
- 개인명 중심 폴더가 아닌 기능명 중심 구조로 정리
- MVP 수준에서 에이전트 간 연결 가능한 GitHub 프로젝트 구조 확보

---

## 2. 현재 반영된 에이전트
현재 `src/` 아래에는 다음 에이전트가 정리되어 있습니다.

- `tech_agent`
- `issue_agent`
- `market_agent`
- `macro_agent`

추후 반영 예정:
- `finance_agent`

---

## 3. 현재 실행 구조
루트 `main.py`를 공통 진입점으로 사용합니다.

현재 기준으로 우선 연결 및 점검 중인 에이전트는 다음과 같습니다.

- `tech`
- `market`
- `macro`

`issue_agent`는 폴더 구조가 반영되어 있으며,  
루트 실행 흐름과의 최종 연결은 추가 점검 예정입니다.

---

## 4. 가장 중요한 원칙
이 프로젝트는 각 팀원이 사용하던 Colab 결과물을 그대로 업로드하는 방식이 아니라,  
각자 담당 에이전트를 로컬 Python 코드 구조로 변환한 뒤  
공통 저장소 구조에 맞게 통합하는 방식을 사용합니다.

즉,

- `.ipynb` 원본을 직접 올리는 것이 아니라
- Python 스크립트(`.py`) 기준으로 정리하고
- 루트 `main.py` + `src/<agent_name>/` 구조로 맞추는 것이 원칙입니다.

---

## 5. 폴더 구조
```text
team-a/
├─ main.py
├─ requirements.txt
├─ README.md
├─ docs/
├─ scripts/
├─ src/
│  ├─ tech_agent/
│  │  ├─ __init__.py
│  │  ├─ config.py
│  │  ├─ dart_client.py
│  │  ├─ excel_writer.py
│  │  ├─ extractor.py
│  │  ├─ graph.py
│  │  ├─ normalizer.py
│  │  ├─ output_validator.py
│  │  ├─ prompts.py
│  │  ├─ report_writer.py
│  │  ├─ scorer.py
│  │  ├─ schemas.py
│  │  ├─ utils.py
│  │  └─ assets/
│  ├─ issue_agent/
│  │  ├─ __init__.py
│  │  ├─ config.py
│  │  ├─ excel_loader.py
│  │  ├─ formatter.py
│  │  ├─ graph.py
│  │  ├─ llm.py
│  │  ├─ nodes.py
│  │  ├─ prompts.py
│  │  ├─ runner.py
│  │  ├─ state.py
│  │  └─ tools.py
│  ├─ market_agent/
│  │  ├─ __init__.py
│  │  ├─ analyzer.py
│  │  ├─ config.py
│  │  ├─ data_loader.py
│  │  ├─ formatter.py
│  │  ├─ graph.py
│  │  ├─ prompts.py
│  │  ├─ runner.py
│  │  ├─ schemas.py
│  │  └─ sources.py
│  └─ macro_agent/
│     ├─ __init__.py
│     ├─ cli.py
│     ├─ main.py
│     ├─ raw/
│     └─ runners/
├─ workspace/
│  ├─ companies/
│  ├─ outputs/
│  └─ templates/