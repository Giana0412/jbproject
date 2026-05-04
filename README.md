# AlphaProve: 딥테크 상장기업 신용·가치평가 멀티에이전트 프레임워크

> 개인투자자가 접근하기 어려운 딥테크 상장기업의 기술성, 재무 안정성, 시장성, 이슈, 거시환경을 5개 전문 에이전트가 병렬 분석하고, First Auditor와 Chair Agent가 검증·통합해 설명 가능한 종합 투자 보고서를 생성하는 프로젝트입니다.

---

## 1. 현재 시스템 요약

이 저장소는 루트 `main.py`를 공통 진입점으로 사용하는 멀티에이전트 구조입니다.

현재 기본 실행 흐름은 다음과 같습니다.

```text
Finance Agent ┐
Market Agent  ├─> First Auditor ─> Chair Agent ─> 최종 종합 투자 보고서
Tech Agent    │        │                │
Issue Agent   │        │                └─ 기술 섹션 고도화 자동 삽입
Macro Agent   ┘        └─ claim/evidence/actual-match 검증
```

핵심 특징은 다음과 같습니다.

- 5개 전문 에이전트: `finance`, `market`, `tech`, `issue`, `macro`
- 통합 에이전트: `chair`
- 검증 게이트: `First Auditor`
- 기술 고도화: `Tech-to-Value Bridge`, KIPRIS 특허/IP 정량화, KMeans, Cosine Similarity, Reference Universe KMeans, UMAP 2D Peer Map
- 재무 안정화: 팀원 `prompts.py` 기반 LLM 분석은 유지하되, First Auditor 검증 대상 claim은 로컬 CSV 수치와 evidence_id로 정규화
- LLM 경고 해결: finance LLM은 `ChatOpenAI + NVIDIA OpenAI-compatible endpoint`를 우선 사용해 `ChatNVIDIA`의 qwen model type warning을 회피
- 출력 파일: `workspace/outputs/<company_dir>_chair_report.md`

---

## 2. 현재 포함된 주요 에이전트

```text
src/
├─ finance_agent/   # 재무·주가·투자경고 데이터 분석
├─ market_agent/    # 시장/주가/뉴스 기반 시장 신호 분석
├─ tech_agent/      # 기술성, 특허, Tech-to-Value, ML peer 분석
├─ issue_agent/     # 뉴스/RSS/이슈 키워드 분석
├─ macro_agent/     # FRED/ECOS/거시 지표 분석
├─ auditor_agent/   # First Auditor, 실제정보 검증, Tech-to-Value overlay
├─ chair_agent/     # 5개 에이전트 결과 통합 및 최종 보고서 생성
└─ common/          # evidence contract, grounded output 공통 유틸
```

---

## 3. 기본 폴더 구조

```text
Agent_6.8/
├─ main.py
├─ requirements.txt
├─ README.md
├─ OPEN_FIRST.txt
├─ docs/
│  ├─ ADD_NEW_COMPANY.md
│  └─ TECH_AGENT_RUNBOOK.md
├─ scripts/
│  ├─ build_reference_universe.py
│  ├─ kipris_build_patent_outputs.py
│  ├─ run_tech_ml_signal.py
│  ├─ run_tech_peer_similarity.py
│  ├─ run_tech_peer_clustering.py
│  ├─ run_tech_peer_map.py
│  └─ tech_extract_all_sources.py
├─ src/
│  ├─ finance_agent/
│  ├─ market_agent/
│  ├─ tech_agent/
│  ├─ issue_agent/
│  ├─ macro_agent/
│  ├─ auditor_agent/
│  └─ chair_agent/
└─ workspace/
   ├─ companies/
   │  ├─ nepes/
   │  ├─ hanmi/
   │  ├─ hansol/
   │  ├─ duksan/
   │  └─ ltc/
   ├─ data/
   │  ├─ Issue_Integration.xlsx
   │  └─ Market_통합.xlsx
   ├─ ml_universe/
   │  ├─ deeptech_reference_universe.csv
   │  ├─ tech_peer_clusters.json
   │  ├─ tech_peer_map.json
   │  └─ tech_peer_map.png
   ├─ outputs/
   ├─ packets/
   ├─ templates/
   │  ├─ tech_template.xlsx
   │  └─ tech_template_base.xlsx
   └─ 투자경고종목.csv
```

---

## 4. 환경 설정

### 4.1 Python 가상환경

Windows PowerShell 기준입니다.

```powershell
cd C:\Agent_6.8
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

PowerShell 실행 정책 문제가 있으면 현재 프로세스에서만 아래처럼 허용합니다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### 4.2 UTF-8 설정

한글 깨짐 방지를 위해 실행 전 아래 설정을 권장합니다.

```powershell
cd C:\Agent_6.8
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
```

---

## 5. 실행 전 점검

```powershell
cd C:\Agent_6.8
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

python -m py_compile .\main.py
python -m py_compile .\src\finance_agent\analyzer.py
python -m py_compile .\src\finance_agent\runner.py
python -m py_compile .\src\chair_agent\graph.py
python -m py_compile .\src\chair_agent\tech_section.py
python -m py_compile .\src\tech_agent\peer_similarity.py
python -m py_compile .\src\tech_agent\peer_clustering.py
python -m py_compile .\src\tech_agent\peer_map.py
```

필수 파일 확인:

```powershell
dir .\workspace\data\Issue_Integration.xlsx
dir .\workspace\data\Market_통합.xlsx
dir .\workspace\templates\tech_template.xlsx
dir .\workspace\templates\tech_template_base.xlsx
dir .\workspace\companies\nepes\company.yaml
```

---

## 6. 단일 에이전트 실행 명령어

### 6.1 Finance Agent

```powershell
python main.py finance --company-dir nepes --company "네패스"
python main.py finance --company-dir hanmi --company "한미반도체"
python main.py finance --company-dir hansol --company "한솔케미칼"
python main.py finance --company-dir duksan --company "덕산테코피아"
python main.py finance --company-dir ltc --company "LTC"
```

Finance Agent는 팀원 `prompts.py` 기반 LLM 분석을 유지합니다. 다만 First Auditor가 검증하는 `claims[]`는 로컬 재무 CSV·주가 CSV에서 직접 확인 가능한 수치와 `evidence_id`로 정규화합니다.

정상 적용 시 finance 실행 결과에 다음이 포함됩니다.

```text
packet_version: finance_grounded_csv_v3
claim_id: finance.safe_cl.xxx
evidence_id: finance.ev.xxx
```

### 6.2 Tech Agent

```powershell
python main.py tech --company workspace/companies/nepes/company.yaml
```

### 6.3 Market Agent

```powershell
python main.py market --company "네패스"
```

### 6.4 Issue Agent

```powershell
python main.py issue
```

### 6.5 Macro Agent

```powershell
python main.py macro --task fred
python main.py macro --task ecos
```

---

## 7. Tech ML / 특허 / Peer 분석 사전 실행

Chair의 기술 섹션을 고급화하려면 아래 산출물이 먼저 있어야 합니다.

### 7.1 KIPRIS 특허 정규화 및 evidence 생성

기업별 KIPRIS 원천 CSV가 준비되어 있으면 아래 스크립트를 실행합니다.

```powershell
python .\scripts\kipris_build_patent_outputs.py
```

대표 산출물:

```text
workspace/outputs/nepes_tech_patent_evidence.json
workspace/outputs/nepes_tech_patent_evidence.md
workspace/outputs/nepes_tech_patent_normalized.csv
```

### 7.2 Tech ML Signal

```powershell
python .\scripts\run_tech_ml_signal.py --all
```

대표 산출물:

```text
workspace/outputs/nepes_tech_ml_signal.json
workspace/outputs/nepes_tech_ml_signal.md
```

### 7.3 5개 focal 기업 Cosine Similarity

```powershell
python .\scripts\run_tech_peer_similarity.py
```

대표 산출물:

```text
workspace/outputs/tech_peer_similarity.json
workspace/outputs/tech_peer_similarity.md
```

### 7.4 30개 Reference Universe 생성

```powershell
python .\scripts\build_reference_universe.py
```

대표 산출물:

```text
workspace/ml_universe/deeptech_reference_universe.csv
workspace/ml_universe/deeptech_reference_universe.json
workspace/ml_universe/sector_peer_map.json
```

### 7.5 Reference Universe 기반 Company-level KMeans

```powershell
python .\scripts\run_tech_peer_clustering.py
```

대표 산출물:

```text
workspace/ml_universe/tech_peer_clusters.json
workspace/ml_universe/tech_peer_clusters.md
workspace/ml_universe/company_tech_cluster_assignments.csv
workspace/packets/nepes/tech_peer_cluster.json
```

### 7.6 UMAP 2D Tech Peer Map

```powershell
python .\scripts\run_tech_peer_map.py
```

대표 산출물:

```text
workspace/ml_universe/tech_peer_map.json
workspace/ml_universe/tech_peer_map.md
workspace/ml_universe/tech_peer_map.png
workspace/ml_universe/tech_peer_map_points.csv
workspace/packets/nepes/tech_peer_map.json
```

UMAP이 설치되어 있지 않으면 PCA fallback으로 실행됩니다.

---

## 8. Chair Agent 실행

### 8.1 5개 기업 Chair 실행

```powershell
python main.py chair --company-dir nepes --company "네패스"
python main.py chair --company-dir hanmi --company "한미반도체"
python main.py chair --company-dir hansol --company "한솔케미칼"
python main.py chair --company-dir duksan --company "덕산테코피아"
python main.py chair --company-dir ltc --company "LTC"
```

---

## 9. 최종 Chair 보고서에 포함되어야 하는 기술 섹션

정상 반영되면 `### 기술 분석` 아래에 다음 블록이 나타납니다.

```text
1) Tech-to-Value Bridge 판정
2) 기술 포지션 요약
3) KIPRIS/특허 기반 IP 정량 신호
4) Tech ML 기반 특허 KMeans 클러스터링 결과
5) 5개 기업 간 Cosine Similarity 기술 유사도
6) Reference Universe 기반 Company-level KMeans Peer Group
7) UMAP 2D Tech Peer Map
8) 사업화 연결 체크
9) Chair 반영 원칙
10) 엑셀 틀 기반 기술평가 직접 추출 결과
```

Tech-to-Value 해석 기준:

```text
VALUE_CONVERSION_CONFIRMED = 가치 전환 확인형
COMMERCIALIZATION_WATCH = 사업화 추적형
TECH_FINANCE_GAP = 기술-재무 괴리형
TECH_EVIDENCE_WEAK = 근거 보강 필요형
```

---

## 10. First Auditor 통과 기준

First Auditor는 각 에이전트 packet의 `claims`, `evidence`, `source_contexts`, actual information consistency를 검증합니다.

주요 정책:

```text
AUDITOR_FIRST_PASS_THRESHOLD=0.85
AUDITOR_FIRST_MAX_ROUNDS=2
AUDITOR_FIRST_FAIL_OPEN=0
```

디버깅 목적으로 보고서 형태만 확인할 때는 임시로 아래처럼 낮출 수 있습니다. 최종 검증용으로는 다시 0.85를 권장합니다.

```powershell
$env:AUDITOR_FIRST_PASS_THRESHOLD="0.80"
$env:AUDITOR_FIRST_FAIL_OPEN="1"
```

---

## 11. Finance Agent 최신 정책

Finance Agent는 팀원 `prompts.py`와 LLM 분석 흐름을 유지합니다. 다만 First Auditor가 수치 claim을 엄격히 검증하기 때문에, pass/fail 기준이 되는 claim은 다음 원칙을 따릅니다.

```text
1. 검증 대상 claims는 로컬 재무 CSV·주가 CSV에서 직접 산출 가능한 수치만 사용
2. 각 claim은 evidence_id와 1:1 또는 1:N으로 연결
3. claim 문장에는 기간, 지표명, 값, 단위를 포함
4. LLM 해석 문장은 supplemental_finance_analysis 또는 raw_payload에 보존
5. ML 기반 신용·가치평가 overlay는 보고서에 보조 판단으로 표시하되 First Auditor pass/fail 기준에서는 제외 가능
```

## 12. Market Agent 주가 provider

Market Agent는 provider fallback 구조를 사용합니다.

```text
public_data -> fmp -> finnhub -> alpha_vantage -> yfinance fallback
```

사용 가능한 환경변수:

```env
PUBLIC_DATA_PORTAL_API_KEY=
FMP_API_KEY=
FINNHUB_API_KEY=
ALPHA_VANTAGE_API_KEY=
MARKET_STOCK_PROVIDER_ORDER=public_data,fmp,finnhub,alpha_vantage
```

---

## 13. 자주 발생하는 문제와 해결

### 13.1 finance가 First Auditor에서 실패하는 경우

확인 파일:

```powershell
notepad .\workspace\audit\nepes\first_auditor\first_auditor_receipt.json
dir .\workspace\audit\nepes\first_auditor
```

주요 원인:

```text
- 해석형 LLM 문장이 claim으로 들어감
- 수치 claim에 기간/단위/source/evidence_id가 없음
- CSV 값과 claim 값이 불일치
- ML overlay 문장이 actual information 검증 대상으로 들어감
```

해결 방향:

```text
- finance_agent/runner.py에서 CSV-grounded claim만 claims[]에 넣기
- LLM 해석은 supplemental_finance_analysis 또는 raw_payload에 보존
- CHAIR_EXCLUDE_SUPPLEMENTAL_FINANCE_ML_FROM_AUDIT=1 설정
```

### 13.2 기술 섹션이 예전 형식으로 나오는 경우

확인:

```powershell
Select-String -Path .\src\chair_agent\graph.py -Pattern "inject_high_quality_tech_section|기술 분석 섹션 고도화"
Select-String -Path .\src\chair_agent\tech_section.py -Pattern "Reference Universe|UMAP 2D|Tech ML 기반|Cosine Similarity"
```

정상이라면 Chair 실행 로그에 아래가 떠야 합니다.

```text
[Chair] 기술 분석 섹션 고도화 반영 완료
```

### 13.3 UMAP 결과가 보고서에 안 뜨는 경우

5단계 산출물 확인:

```powershell
dir .\workspace\ml_universe\tech_peer_map.json
dir .\workspace\packets\nepes\tech_peer_map.json
```

없으면 재실행:

```powershell
python .\scripts\run_tech_peer_map.py
```


## 14. 권장 실행 순서 요약

```powershell
cd C:\Agent_6.8
chcp 65001
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

# 1. 컴파일 확인
python -m py_compile .\main.py
python -m py_compile .\src\finance_agent\analyzer.py
python -m py_compile .\src\finance_agent\runner.py
python -m py_compile .\src\chair_agent\graph.py
python -m py_compile .\src\chair_agent\tech_section.py

# 2. Tech ML 사전 산출물 최신화
python .\scripts\run_tech_ml_signal.py --all
python .\scripts\run_tech_peer_similarity.py
python .\scripts\run_tech_peer_clustering.py
python .\scripts\run_tech_peer_map.py

# 3. Finance 단독 확인
python main.py finance --company-dir nepes --company "네패스"

# 4. Chair 실행
Remove-Item -Recurse -Force .\workspace\audit\nepes\first_auditor -ErrorAction SilentlyContinue
Remove-Item -Force .\workspace\outputs\nepes_chair_report.md -ErrorAction SilentlyContinue

$env:CHAIR_EXCLUDE_SUPPLEMENTAL_FINANCE_ML_FROM_AUDIT="1"
$env:AUDITOR_FIRST_PASS_THRESHOLD="0.85"
$env:AUDITOR_FIRST_MAX_ROUNDS="2"
$env:AUDITOR_FIRST_FAIL_OPEN="0"

python main.py chair --company-dir nepes --company "네패스"
```

---

## 15. 현재 기준 5개 focal 기업

```text
nepes  = 네패스 / 033640
hanmi  = 한미반도체 / 042700
hansol = 한솔케미칼 / 014680
duksan = 덕산테코피아 / 317330
ltc    = LTC / 170920
```

---

## 16. 산출물 위치

```text
workspace/outputs/<company_dir>_chair_report.md
workspace/outputs/<company_dir>_tech_ml_signal.json
workspace/outputs/<company_dir>_tech_patent_evidence.json
workspace/outputs/tech_peer_similarity.json
workspace/ml_universe/tech_peer_clusters.json
workspace/ml_universe/tech_peer_map.json
workspace/ml_universe/tech_peer_map.png
workspace/audit/<company_dir>/first_auditor/first_auditor_receipt.json
workspace/packets/<company_dir>/
```

---

## 17. 프로젝트 한 줄 설명

AlphaProve는 딥테크 상장기업의 기술성, 재무 안정성, 시장성, 이슈, 거시환경을 멀티에이전트로 분석하고, Auditor 검증과 Chair 통합을 통해 개인투자자가 이해할 수 있는 설명 가능한 신용·가치평가 보고서를 생성하는 시스템입니다.
