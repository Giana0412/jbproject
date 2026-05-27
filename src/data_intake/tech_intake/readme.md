# Tech Intake README

## 1. 목적

`tech_intake`는 AlphaProve의 가장 중요한 차별화 계층이다. 개인투자자가 직접 확인하기 어려운 **특허/IP, 기술 포트폴리오, 기술 peer, 사업화 근거, 기술→가치평가 연결성**을 정량·정성 혼합 데이터로 만든다. 이 intake가 있기 때문에 프로젝트가 단순 재무/주가 분석이 아니라 “딥테크 기업 평가 시스템”으로 설명될 수 있다.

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

## 2. 현재 적용 범위

현재 tech intake manifest는 30개 공식 반도체 기업 대부분에 대해 생성되어 있으며, 네패스/한미반도체/한솔케미칼/덕산테코피아/엘티씨 등 핵심 5개뿐 아니라 DB하이텍, GST, ISC, LX세미콘, SFA반도체, 가온칩스, 넥스틴, 원익IPS, 원익머트리얼즈, 동진쎄미켐, 리노공업, 텔레칩스 등으로 확장되어 있다. 일부 기업은 KIPRIS/API 네트워크 제한 때문에 `READY_WITHOUT_AGENT` 또는 fallback 상태일 수 있으나, 핵심은 **오프라인 정규화 파일 + reference universe + feature matrix**로 동일한 분석 틀을 유지한다는 점이다.

## 3. 수집 데이터

| 구분 | 파일/원천 | 수집 항목 | 왜 중요한가 |
|---|---|---|---|
| KIPRIS bibliographic | `<company_dir>_kipris_bibliographic_normalized.csv` | 출원번호, 출원일, 등록일, 발명의 명칭, 출원인, IPC/CPC, 상태 | IP 포트폴리오의 규모·최근성·기술분류 |
| KIPRIS claims | `<company_dir>_kipris_claims_normalized.csv` | 청구항, 독립항/종속항, 청구항 수 | 특허 방어력과 권리 범위 추정 |
| KIPRIS citations | `<company_dir>_kipris_citations_normalized.csv` | 인용/피인용 정보 | 기술 영향력·외부 참조 가치 |
| KIPRIS family | `<company_dir>_kipris_family_normalized.csv` | 해외 family, PCT/WO/US/JP/EP/CN | 글로벌 확장성/해외 권리화 의지 |
| 회사 기술 프레임 | tech template, DART 사업보고서, evidence harvest | 제품, 공정, 고객, 양산, 매출 연결 단서 | 기술이 실제 사업화되고 있는지 확인 |
| 208개 feature matrix | `semiconductor_final_feature_matrix_labeled.csv` | valuation/risk/peer_group/market/fundamental feature | 기술 peer 보정과 valuation/credit 연결 |
| ML overlay | `valuation_credit_ml_overlay_candidate.csv` | valuation proxy, credit risk proxy, confidence, human review | 기술이 가치/신용 판단과 충돌하는지 점검 |

## 4. 전처리 상세

1. **회사 alias 통합**: 한글 회사명, slug, ticker, corp_code, KIPRIS 출원인명 후보를 연결한다. 출원인명이 계열사/영문명/약칭으로 다르게 나타날 수 있어 완전일치보다 alias 후보를 함께 관리한다.  
2. **특허 raw → normalized 변환**: KIPRIS 원문 JSONL/CSV에서 application number, title, abstract, claims, IPC/CPC, date, status를 표준 컬럼으로 변환한다.  
3. **최근성 feature**: 최근 5년 특허 수, 최근 1~2년 출원/등록 흐름, 월별/연도별 patent momentum을 만든다.  
4. **분류 feature**: IPC/CPC class 개수, 핵심 IPC(H01L 등) 비중, 반도체 keyword match를 계산한다.  
5. **법적 안정성 feature**: 등록/존속/소멸/거절/취하 상태를 분리해 `IP Legal Stability`로 요약한다.  
6. **청구항 방어력 feature**: 청구항 수, 독립항 수, 수집 커버리지로 `IP Claim Defense`를 추정한다.  
7. **인용 영향력 feature**: citation count와 citing/cited relation으로 `IP Citation Impact`를 추정한다.  
8. **family 확장성 feature**: 해외 family, PCT/WO/US/JP/EP/CN signal로 `IP Global Extension`을 만든다.  
9. **텍스트 정규화**: 제목·초록·청구항의 특수문자, 중복 공백, 너무 짧은 문서, 회사명 반복 noise를 제거하고 TF-IDF/NMF/KMeans 입력으로 변환한다.  
10. **reference universe 결합**: 208개 feature matrix의 `peer_group`, `semiconductor_tag`, `valuation_proxy_score`, `credit_risk_score`, `market_data_available`, `data_quality_status`를 결합한다.  
11. **Chair compact 분리**: Chair에는 `tech_chair_summary.json/md`만 전달하고 상세 11단계 분석은 `tech_full_appendix`에 남긴다. 이것이 Chair context 초과와 보고서 장문화를 줄이는 핵심 설계다.

## 5. Tech에서 특히 활용하면 좋은 첨부 데이터

| 파일 | Tech에서의 추천 활용 |
|---|---|
| `semiconductor_universe.xlsx` | 298개 후보의 all candidate/final review/missing seed 구조를 활용해 “왜 이 30개/208개가 선택되었는가”를 발표자료에 설명한다. |
| `semiconductor_universe.csv` | `semiconductor_tag`, `main_product`, `matched_keywords`, `include_final`로 기술 peer 후보군의 산업분류를 만든다. |
| `semiconductor_final_feature_matrix_labeled.csv` | 208개 기업의 `peer_group`, valuation multiple score, profitability/growth/risk score를 이용해 기술 결과가 가치·리스크와 어떻게 연결되는지 설명한다. |
| `valuation_credit_ml_overlay_candidate.csv` | `valuation_proxy_label`, `credit_proxy_label`, `confidence`, `auditor_requires_human_review`로 Tech 신호가 강하지만 valuation/credit이 약한 기업을 보수 처리한다. |
| `valuation_credit_ml_outputs.xlsx` | feature importance를 활용해 “어떤 재무/시장 feature가 valuation/credit proxy에 영향을 줬는지”를 Tech-to-Value 해석에 연결한다. |
| `ml_quality_summary.csv` | valuation 모델 extra_trees balanced accuracy 약 0.899, credit 모델 random_forest balanced accuracy 약 0.810이라는 검증 수치를 제시한다. |

## 6. 산출물

```text
data/반도체/<회사명>/tech/tech_intake_manifest.json
data/반도체/<회사명>/tech/<company_dir>_kipris_bibliographic_normalized.csv
data/반도체/<회사명>/tech/<company_dir>_kipris_claims_normalized.csv
data/반도체/<회사명>/tech/<company_dir>_kipris_citations_normalized.csv
data/반도체/<회사명>/tech/<company_dir>_kipris_family_normalized.csv
data/반도체/<회사명>/tech/tech_ip_legal_features.json
data/반도체/<회사명>/tech/tech_ip_claim_features.json
data/반도체/<회사명>/tech/tech_ip_citation_features.json
data/반도체/<회사명>/tech/tech_ip_family_features.json
data/반도체/<회사명>/tech/tech_ip_evidence_composite.json
data/반도체/<회사명>/tech/tech_chair_summary.json
data/반도체/<회사명>/tech/tech_full_appendix.json
```

## 7. 품질 검증 기준

| 검증 항목 | 기준 |
|---|---|
| 특허 식별자 | application number 중복 제거 및 결측 확인 |
| 날짜 | 출원/등록일이 분석 기준일 이후이면 제외해 look-ahead 방지 |
| 텍스트 길이 | 너무 짧은 제목/초록만 있는 특허는 semantic confidence 낮춤 |
| IP 수량과 품질 분리 | 단순 특허 수와 claim/citation/family quality를 별도 산정 |
| peer 보정 | 5개 기업 내부 비교가 아니라 208개 reference universe 기준 위치 제시 |
| 사업화 근거 | 고객/양산/매출/FCF 연결 단서가 약하면 기술점수가 높아도 보수 처리 |

## 8. 포인트

- Tech Intake는 프로젝트의 핵심 차별점이다. 특허 수집에 그치지 않고 **법적 안정성, 청구항 방어력, 인용 영향력, 글로벌 family, semantic topic, peer percentile, Tech-to-Value Bridge**까지 연결했다.
- 208개 reference universe를 사용해 “임의 5개 기업 비교”가 아니라 업종 내 상대 위치를 제시한다.
- Chair에 모든 기술 데이터를 넣지 않고 compact summary와 full appendix를 분리해 시스템 안정성과 설명가능성을 동시에 확보했다.
