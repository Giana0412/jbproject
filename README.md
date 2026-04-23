# TEAM-A 멀티 에이전트 프로젝트

## 1. 프로젝트 개요
이 프로젝트는 여러 기능별 에이전트를 하나의 저장소에서 관리하고,
루트 `main.py`를 공통 진입점으로 사용하는 멀티 에이전트 구조를 목표로 합니다.

기존 단일 `tech_agent` 중심 구조에서 확장하여,
기능별 에이전트를 `src/` 아래에 모듈형으로 배치하는 방식으로 정리했습니다.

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

예시:

```bash
python main.py tech --company workspace/companies/nepes/company.yaml
python main.py issue
python main.py market
python main.py macro --task fred

## 4. 현재 폴더 구조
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
│  │  ├─ quantifier.py
│  │  ├─ report_writer.py
│  │  ├─ runner.py
│  │  ├─ scorer.py
│  │  ├─ schemas.py
│  │  ├─ template_loader.py
│  │  ├─ utils.py
│  │  ├─ workbook_schema.py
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
│     ├─ cli.py
│     ├─ README.md
│     ├─ raw/
│     └─ runners/
├─ workspace/
│  ├─ companies/
│  ├─ outputs/
│  └─ templates/
└─ data/

## 5. 참고사항
현재 멀티 에이전트 구조는 MVP 수준의 통합 상태입니다.
모든 에이전트가 완전 동일한 실행 안정성을 확보한 단계는 아니며,
일부 에이전트는 API 키나 로컬 데이터 파일이 필요합니다.
우선 목표는 각 에이전트를 기능명 기준으로 정리하고, 루트 진입점에서 연결 가능한 구조를 확보하는 것입니다.