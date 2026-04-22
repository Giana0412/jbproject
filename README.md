# AGENT_3 - 다기업 공통형 기술 경쟁력 분석 에이전트

## 1. 프로젝트 개요
이 프로젝트는 특정 1개 회사에 고정되지 않고,  
여러 기업에 대해 공통 구조로 기술 경쟁력 보고서를 생성하는 AI 에이전트입니다.

핵심 목적은 다음과 같습니다.

- 기업별 대표 기술 추출
- 핵심 제품/서비스 분석
- 고객 구매 이유 정리
- 경쟁 우위 및 대체 가능성 판단
- 활용 산업 및 확장 가능성 정리
- 신규 산업 진입 시 인증/개발 부담 분석
- R&D 강도 및 투자 지속성 평가
- 35점 만점의 기술 경쟁력 종합 판단
- 레이더 차트 생성
- 엑셀 템플릿 자동 반영
- Markdown 보고서 자동 생성

---

## 2. 가장 중요한 원칙
이 프로젝트는 **엑셀 원본 데이터를 직접 분석하는 구조가 아닙니다.**

즉,

- `workspace/templates/tech_template.xlsx`  
- `workspace/templates/tech_template_base.xlsx`

이 두 파일은 출력 형식(틀) 용도입니다.

실제 분석 대상 회사 정보는 아래에서 가져옵니다.

- `workspace/companies/{회사폴더}/company.yaml`

따라서 각 기업을 추가하거나 수정할 때는  
엑셀보다 먼저 `company.yaml`을 수정해야 합니다.


## 3. 폴더 구조
```text
AGENT_3/
├─ .env
├─ main.py
├─ requirements.txt
├─ README.md
├─ docs/
│  └─ ADD_NEW_COMPANY.md
├─ run_one_company.bat
├─ run_all_companies.bat
├─ src/
│  └─ tech_agent/
│     ├─ __init__.py
│     ├─ config.py
│     ├─ utils.py
│     ├─ schemas.py
│     ├─ prompts.py
│     ├─ dart_client.py
│     ├─ extractor.py
│     ├─ scorer.py
│     ├─ graph.py
│     ├─ report_writer.py
│     ├─ workbook_schema.py
│     ├─ excel_writer.py
│     └─ assets/
│        └─ tech_row_schema.json
└─ workspace/
   ├─ companies/
   │  ├─ nepes/
   │  │  └─ company.yaml
   │  ├─ duksan/
   │  │  └─ company.yaml
   │  ├─ hanmi/
   │  │  └─ company.yaml
   │  ├─ hansol/
   │  │  └─ company.yaml
   │  └─ ltc/
   │     └─ company.yaml
   ├─ outputs/
   └─ templates/
      ├─ tech_template.xlsx
      └─ tech_template_base.xlsx