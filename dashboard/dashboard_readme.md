# AlphaProve

Streamlit 기반 AI 투자 리서치 및 정량 밸류에이션 플랫폼

---

## 📌 프로젝트 소개

**AlphaProve**는 기업별 Agent 분석 결과(JSON), 재무 CSV, Valuation Workbook 데이터를 통합하여 투자자용 리포트와 정량 분석 화면을 제공하는 Streamlit 기반 AI 리서치 플랫폼입니다.

반도체 기업 중심의 투자 분석을 지원하며 다음 기능을 제공합니다.

* 투자자 요약 리포트
* Chair Agent 기반 종합 리포트
* 정량 밸류에이션 대시보드
* 동종기업 비교 분석
* 리스크 시각화 분석
* DCF 민감도 분석
* ML 기반 품질 점수 및 투자 판단 보조

메인 애플리케이션은 Streamlit 기반으로 구성되며 기업별 JSON / CSV / Excel 데이터를 동적으로 로드하여 대시보드를 생성합니다.

---

## 🧩 주요 기능

### 1. 투자자 보고서

투자자 관점 핵심 정보를 카드 형태로 제공합니다.

주요 항목:

* 현재 주가
* 수익률 및 변동성
* MDD
* 핵심 투자 포인트
* 재무 안정성 지표
* Agent별 요약
* 주가 차트

사용 데이터:

```bash
*_chair.json
*_주식.csv
*_재무.csv
```

---

### 2. Chair Agent 보고서

AI Chair Agent가 생성한 Markdown 리포트를 HTML로 렌더링합니다.

지원 기능:

* Markdown → HTML 변환
* 코드 블록 렌더링
* 리스트 / 헤딩 지원
* 최신 리포트 자동 선택

파일 규칙:

```bash
*_chair_report.md
```

---

### 3. 정량 대시보드

정량 대시보드는 6개 탭 기반으로 구성됩니다.

| 탭       | 설명             |
| ------- | -------------- |
| 요약      | 핵심 투자지표        |
| 재무      | 재무제표 및 수익성 분석  |
| 밸류에이션   | DCF 및 멀티플 분석   |
| 동종기업 비교 | Peer 분석        |
| 리스크     | 시각적 리스크 분석     |
| 민감도     | WACC / 성장률 민감도 |

---

## ⚠️ 리스크 분석 시스템

리스크 탭은 JSON payload 기반으로 기업의 하방 위험과 방어 요인을 시각적으로 분석합니다.

주요 구성:

| 섹션         | 설명                  |
| ---------- | ------------------- |
| KPI 카드     | 종합 리스크 수준 및 하방 압력   |
| 리스크 히트맵    | 발생 가능성 × 영향도 시각화    |
| 다운사이드 시나리오 | 시나리오별 실적 영향         |
| 노출도 분석     | 업황 / 수익성 / 재무구조 리스크 |
| 체크리스트      | 핵심 모니터링 포인트         |
| 이벤트 캘린더    | 주요 일정 추적            |

리스크 평가는 다음 정량 지표를 기반으로 자동 생성됩니다.

* 연환산 변동성
* MDD
* Beta
* DCF 괴리율
* FCF Margin
* 영업이익률
* 부채비율

Plotly 기반 시각화를 활용하여 KPI 카드, 히트맵, 도넛 차트, 타임라인 등을 제공합니다.

---

## 📈 밸류에이션 기능

지원 가치평가 방식:

* DCF
* Reverse DCF
* EPV
* Graham Number
* Football Field
* Peer Multiple
* ML Overlay

주요 계산 항목:

* WACC
* Terminal Growth Rate
* FCF Projection
* Enterprise Value
* Equity Value
* Margin of Safety

---

## 🔍 동종기업 비교 시스템

Valuation Workbook 기반 Peer 비교 기능을 제공합니다.

사용 시트:

| 시트명             | 역할              |
| --------------- | --------------- |
| `00_대시보드`       | 현재 기업 핵심 지표     |
| `10_피어비교`       | 동종기업 재무·멀티플 비교  |
| `18_밸류에이션_유니버스` | 유니버스 스코어링 및 산점도 |
| `22_종합가치평가`     | 종합 결론 텍스트       |

주요 기능:

* Peer Group 비교
* Universe Scatter Plot
* 비교군 평균 분석
* Excel / JSON Export

---

## 🧩 프로젝트 구조

```bash
project/
│
├── app.py
│
├── dashboard/
│   ├── __init__.py
│   ├── chair_report.py
│   ├── companies.py
│   ├── investor_report.py
│   ├── peer_comparison.py
│   ├── quant_dashboard.py
│   ├── risk_tab.py
│   ├── valuation_tab.py
│   ├── sidebar.py
│   ├── state.py
│   └── styles.py
│
└── data/
    └── [sector]/
        └── [company]/
            ├── chair/
            ├── finance/
            └── valuation/
```

---

## 📂 데이터 구조

```bash
data/
└── 반도체/
    └── DB하이텍/
        ├── chair/
        │   ├── xxx_chair.json
        │   └── xxx_chair_report.md
        │
        ├── finance/
        │   ├── xxx_주식.csv
        │   └── xxx_재무.csv
        │
        └── valuation/
            ├── xxx_dashboard_payload.json
            └── xxx_valuation_workbook.xlsx
```

---

## 🚀 실행 방법

### 1. 패키지 설치

```bash
pip install -r requirements.txt
```

필수 라이브러리:

* streamlit
* pandas
* numpy
* plotly
* openpyxl

---

### 2. 애플리케이션 실행

```bash
streamlit run app.py
```

---

## 🎨 UI / UX 특징

커스텀 CSS 기반 투자 플랫폼 스타일 UI를 적용합니다.

* 반응형 레이아웃
* KPI 카드
* Plotly 인터랙티브 차트
* 리스크 히트맵
* Sidebar Navigation
* 투자 리포트 스타일 디자인

---

## ⚙️ 상태 관리

Streamlit Session State 기반으로 다음 상태를 관리합니다.

* 선택된 섹터
* 선택된 기업
* 선택된 메뉴
* 차트 기간

쿼리 파라미터 연동 예시:

```bash
?sector=반도체&company=DB하이텍
```

---

## 🤖 AI 분석 시스템

다중 AI Agent 기반 분석 구조를 사용합니다.

| Agent     | 역할      |
| --------- | ------- |
| Finance   | 재무 분석   |
| Market    | 시장 분석   |
| Tech      | 기술 분석   |
| Valuation | 가치평가    |
| Issue     | 이슈 분석   |
| Macro     | 거시환경 분석 |

Agent 결과를 종합하여 최종 투자 의견을 생성합니다.

---

## 🏭 지원 산업 및 기업

현재 지원 섹터:

* 바이오
* 이차전지
* 반도체

반도체 지원 기업 예시:

* DB하이텍
* GST
* ISC
* LX세미콘
* 리노공업
* 원익IPS
* 한미반도체
* 한솔케미칼

기업 목록은 `dashboard/companies.py`에서 관리합니다.

---

## 📌 핵심 기술 스택

| 영역              | 기술                |
| --------------- | ----------------- |
| Frontend        | Streamlit         |
| Visualization   | Plotly            |
| Data Processing | Pandas / NumPy    |
| Excel Parsing   | openpyxl          |
| AI Output       | JSON 기반 Agent 시스템 |
| Styling         | Custom CSS        |

---

## 🧠 향후 개선 방향

* 실시간 데이터 API 연동
* AI 자동 리포트 생성
* 뉴스 기반 이벤트 감지
* 벡터DB 기반 리서치 검색
* 포트폴리오 최적화
* 사용자 인증 시스템
* 다크모드 지원

---

## 👨‍💻 개발 목적

본 프로젝트는 금융 데이터 분석 및 AI 기반 투자 리서치 자동화를 목표로 개발되었습니다.

핵심 목표:

* 기업 분석 자동화
* 정량 기반 투자 판단
* 멀티에이전트 리서치 시스템
* 투자자용 시각화 UX

---

## 📄 라이선스

MIT License

---

## 🙌 Contributors

* Team AlphaProve
* 금융데이터분석 프로젝트
