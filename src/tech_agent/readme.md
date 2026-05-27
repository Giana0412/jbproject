# Tech Agent README

## 1. 역할

Tech Agent는 AlphaProve의 핵심 차별화 에이전트다. 목표는 특허 개수 나열이 아니라 **기술 차별성, 양산 가능성, 고객 채택, 수익성 기여, 확장성, 진입장벽, 투자 지속성**을 개인투자자가 이해할 수 있는 투자 판단 언어로 전환하는 것이다.

## 공통 데이터 레이어 정의

AlphaProve는 폴더를 단순 저장 위치가 아니라 **데이터 재사용 범위**에 따라 분리한다. 심사위원에게 설명할 때는 아래 3개 공통 레이어를 먼저 제시하면 전체 구조가 명확해진다.

| 레이어 | 경로 | 의미 | 대표 데이터 |
|---|---|---|---|
| `_global_common` | `data/_global_common/` | 딥테크 기업 전체에 공통으로 적용 가능한 거시·시장·공통 기준 | 금리, 환율, 글로벌 경기, 공통 평가 기준, 공통 히스토리 |
| `_sector_common` | `data/반도체/_sector_common/` | 반도체 업종 기업 전체가 공유하는 데이터 | 208개 reference universe, 30개 평가 universe, market/macro/issue 공통 CSV, scripts, Google Sheets export, backtest 결과 |
| `_company_common` | `data/반도체/<회사명>/_company_common/` | 특정 회사의 모든 에이전트가 공유하는 회사 식별자 | `company.yaml`, ticker, corp_code, company_dir, 회사명 alias |
| agent folder | `data/반도체/<회사명>/<agent>/` | 특정 에이전트의 원천·전처리·분석·보고 산출물 | `finance/`, `market/`, `tech/`, `valuation/`, `issue/`, `macro/`, `auditor/`, `chair/` |

현재 문서화 기준의 핵심 실험 범위는 **반도체 30개 기업 + 208개 reference universe**다. `valuation_intake` 기준으로 legacy duplicate `sfa`를 제외한 30개 공식 기업의 valuation intake manifest가 존재하며, 대부분 2021-01부터 2025-09/10 또는 최신 보강일 기준까지 가격·재무·peer 데이터를 갖는다.

## 첨부·공통 데이터 활용 요약

| 파일 | 현재 확인 규모 | 활용 포인트 |
|---|---:|---|
| `semiconductor_universe.csv` | 227행 × 14컬럼 | 반도체 후보군, 회사명/ticker/시장/제품/태그/최종 포함 여부 관리 |
| `semiconductor_universe.xlsx` | 3개 시트 | 후보 전체, 최종 리뷰, 누락 seed를 구분해 universe 선정 근거 제시 |
| `semiconductor_final_feature_matrix_labeled.csv` | 208행 × 287컬럼 | 208개 기업의 재무·시장·밸류에이션·리스크·peer percentile feature matrix |
| `valuation_credit_ml_overlay_candidate.csv` | 208행 × 29컬럼 | valuation proxy와 credit risk proxy를 Tech/Valuation/Auditor에서 보조 근거로 활용 |
| `valuation_credit_ml_outputs.xlsx` | 8개 시트 | 모델 성능, prediction, feature importance, overlay 후보를 Excel로 검토 |
| `ml_quality_summary.csv` | 8행 | valuation/credit ML overlay의 모델·성능 요약 |

### `semiconductor_universe.xlsx` 시트 구조

| sheet | rows | cols |
|---|---:|---:|
| `01_all_candidates` | 298 | 27 |
| `02_final_review` | 298 | 20 |
| `03_missing_seed` | 4 | 4 |

### `valuation_credit_ml_outputs.xlsx` 시트 구조

| sheet | rows | cols |
|---|---:|---:|
| `01_summary` | 8 | 3 |
| `02_valuation_cv` | 3 | 9 |
| `03_credit_cv` | 3 | 9 |
| `04_valuation_pred` | 208 | 13 |
| `05_credit_pred` | 208 | 15 |
| `06_valuation_importance` | 80 | 3 |
| `07_credit_importance` | 80 | 3 |
| `08_overlay_candidate` | 208 | 29 |

### ML overlay 품질 요약

| section   | metric                    | value              |
|:----------|:--------------------------|:-------------------|
| input     | row_count                 | 208                |
| input     | unique_ticker_count       | 208                |
| valuation | selected_model            | extra_trees        |
| valuation | holdout_balanced_accuracy | 0.8991666666666666 |
| valuation | holdout_f1_weighted       | 0.8646972685434224 |
| credit    | selected_model            | random_forest      |
| credit    | holdout_balanced_accuracy | 0.8104575163398692 |
| credit    | holdout_f1_weighted       | 0.8432673317465944 |

## Tech 11단계 분석 프레임

| 단계 | 이름 | 수행 내용 | 산출/해석 |
|---:|---|---|---|
| 1 | Excel-frame technology position | 회사별 기술 프레임, 제품/공정/소재/고객/양산 단서 정리 | 기술 포지션과 evidence item 표준화 |
| 2 | Tech-to-Value Bridge | 기술 차별성·사업화·고객채택·양산·매출/FCF 연결·moat/IP를 0~100점으로 변환 | 기술이 가치평가로 이어지는 정도 판단 |
| 3 | KIPRIS/IP quantitative signals | 등록특허, 최근 5년 특허, IPC/CPC, 핵심 IPC, 키워드 match 정규화 | IP 포트폴리오 원천 신호 |
| 4 | Patent KMeans | 특허 텍스트/키워드 기반 기업 내부 특허 군집화 | 기술 포트폴리오가 집중형인지 분산형인지 확인 |
| 5 | Cosine Similarity | TF-IDF 기반 기업 간 유사 기술 peer 추출 | 가장 가까운 기술 peer와 차별 지점 확인 |
| 6 | Reference Universe KMeans | 208개 반도체 reference universe에서 KMeans peer group 배정 | 5개 기업에 갇히지 않는 상대 위치 확보 |
| 7 | UMAP 2D Peer Map | high-dimensional feature를 2D map 좌표로 축소 | 기술 peer map 시각화/발표자료 활용 |
| 8 | Peer Percentile Bridge | peer percentile로 Tech-to-Value Bridge 점수 보정 | 같은 군집 안에서 상대적으로 강한지 판단 |
| 9 | Tech/IP Strength Index + NMF Topic | IP 강도와 지배 topic 추출 | 특허가 어떤 기술 주제를 대표하는지 설명 |
| 10 | Technology Differentiation Score | reference peer 대비 차별성 점수 산출 | “비슷한 회사가 많은 기술”인지 “차별 기술”인지 구분 |
| 11 | Patent Momentum + Evidence Confidence | 최근 특허 활동성과 고객/양산/매출 근거 직접성 결합 | 기술 신호의 현재성·신뢰도 점검 |

## 2. 입력

```text
data/반도체/<회사명>/tech/tech_intake_manifest.json
data/반도체/<회사명>/tech/tech_chair_summary.json
data/반도체/<회사명>/tech/tech_full_appendix.json
data/반도체/<회사명>/tech/tech_ip_ml.json
data/반도체/<회사명>/tech/tech_ip_evidence_composite.json
data/반도체/<회사명>/tech/tech_peer_percentile_bridge.json
data/반도체/_sector_common/ml_universe/deeptech_reference_universe.csv
data/반도체/_sector_common/ml_universe/valuation_credit_ml_overlay_candidate.csv
```

## 3. 분석 과정

1. **기술 원천 신호 수집**: KIPRIS bibliographic/claims/citations/family, DART 사업보고서 기술 설명, 회사별 tech template를 읽는다.  
2. **7축 기술평가**: 기술성, 진입장벽, 확장성, 투자 지속성, 양산성, 고객 채택, 수익성 기여를 별도 축으로 정리한다.  
3. **Tech-to-Value Bridge 산출**: 기술경쟁력 22%, 사업화 근거 20%, 고객채택 15%, 양산준비 15%, 매출/FCF 연결 12%, moat/IP 8%, 근거품질·정량근거 보정을 결합한다.  
4. **IP Evidence Composite 산출**: 법적 안정성, 청구항 방어력, 인용 영향력, 글로벌 family 확장성을 결합해 “특허 수량”과 “특허 품질”을 분리한다.  
5. **Peer ML 보정**: 208개 reference universe, KMeans cluster, cosine similarity, UMAP map, peer percentile을 통해 같은 업종 내 위치를 보정한다.  
6. **Tech/IP Strength + Topic**: NMF topic으로 주요 기술 주제를 추출하고 IP strength percentile을 계산한다.  
7. **Compact/Full 이원화**: Chair에는 compact summary만 전달하고 상세 내용은 full appendix에 저장한다.

## 4. 핵심 산식/점수화

| 점수 | 구성 |
|---|---|
| Tech-to-Value Bridge | 기술경쟁력, 사업화근거, 고객채택, 양산준비, 매출/FCF 연결, moat/IP, evidence quality, numeric grounding |
| IP Evidence Composite | IP legal stability + claim defense + citation impact + family/global extension |
| Peer-adjusted Bridge | base bridge score를 KMeans/cosine/UMAP/peer percentile 위치로 보정 |
| Technology Differentiation | reference peer 대비 차별 feature가 얼마나 강한지 점수화 |
| Patent Momentum | 최근 5년/최근 1~2년 출원·등록 활동의 지속성 |
| Evidence Confidence | 고객, 양산, 매출, FCF 연결 근거가 직접적인지 평가 |

## 5. 산출물

```text
data/반도체/<회사명>/tech/<company_dir>_tech.json
data/반도체/<회사명>/tech/<company_dir>_tech_agent_packet.json
data/반도체/<회사명>/tech/tech_chair_summary.json
data/반도체/<회사명>/tech/tech_chair_summary.md
data/반도체/<회사명>/tech/tech_full_appendix.json
data/반도체/<회사명>/tech/<company_dir>_tech_full_appendix.md
data/반도체/<회사명>/tech/tech_peer_cluster.json
data/반도체/<회사명>/tech/tech_peer_similarity.json
data/반도체/<회사명>/tech/tech_peer_map.json
data/반도체/<회사명>/tech/tech_peer_percentile_bridge.json
data/반도체/<회사명>/tech/tech_ip_ml.json
```

## 6. 포인트

- AlphaProve는 일반 금융 멀티에이전트가 아니라 **딥테크 특허/IP를 투자 판단으로 번역하는 시스템**이다.
- 기술이 좋아도 사업화·고객·양산·매출 근거가 약하면 Tech-to-Value Bridge에서 보수 처리한다.
- 208개 reference universe와 ML overlay를 활용해 기술/가치/신용위험의 연결을 설명한다.
- Chair context 초과 문제를 해결하기 위해 기술 상세는 Tech Agent 소유 부록으로 분리했다.
