# finance_intake

금융 데이터 수집/정규화/검증 파이프라인

KIND 투자경고, DART 재무제표, 주가 및 수급 데이터를 수집하여 CSV 형태로 저장하는 데이터 파이프라인입니다.

---

# 프로젝트 구조

```text
team-a/
│
├─ data/
│  ├─ _global_common/
│  │  ├─ warning_data.csv
│  │  ├─ warning_data.json
│  │  └─ vkospi.csv
│  └─ {섹터}/
│     └─ {기업명}/
│        └─ finance/
│           ├─ {기업명}_재무.csv
│           └─ {기업명}_주식.csv
│
├─ src/
│  └─ data_intake/
│     └─ finance_intake/
│        ├─ runner.py
│        ├─ collector.py
│        ├─ normalizer.py
│        ├─ validator.py
│        ├─ schemas.py
│        ├─ vkospi.py
│        ├─ corp_codes.csv
│        ├─ rnd.csv
│        ├─ shares.csv
│        └─ readme.md
│
└─ .venv/
```

---

# 주요 기능

## 1. warning

KIND 투자경고/위험/주의 종목 수집

수집 항목:

* 회사명
* 종목코드
* 구분
* 지정일
* 해제일
* 비고

저장 위치:

```text
data/_global_common/
```

저장 파일: `warning_data.csv`, `warning_data.json`

---

## 2. financial

DART 재무제표 데이터 수집

수집 항목:

* 매출액
* 영업이익
* 순이익
* 자산총계
* 부채총계
* 자본총계
* CAPEX
* OCF
* FCF
* 이자비용
* R&D
* 무형자산상각비

계산 지표:

* ROE
* 영업이익률
* 부채비율
* 이자보상배율

R&D 수집 우선순위:

1. `rnd.csv` 수동 보정값
2. DART 사업보고서 XML 자동 추출

저장 위치:

```text
data/{섹터}/{기업명}/finance/
```

저장 파일: `{기업명}_재무.csv`

---

## 3. stock

주가 / 시장 / 수급 데이터 수집

수집 항목:

* OHLCV
* 수익률
* 시장수익률
* 이상수익률
* CAR
* MDD
* 이동평균 (MA20, MA60)
* EPS
* PSR
* VIX
* VKOSPI
* 기관 수급
* 외국인 수급

발행주식수 수집 우선순위:

1. DART API
2. yfinance sharesOutstanding
3. marketCap / 최근 종가 역산
4. `shares.csv` 수동 보완

저장 위치:

```text
data/{섹터}/{기업명}/finance/
```

저장 파일: `{기업명}_주식.csv`

---

## 4. vkospi

VKOSPI(코스피 200 변동성지수) 수집 및 주식 CSV 업데이트

`vkospi.py`를 먼저 단독 실행하여 `data/_global_common/vkospi.csv`를 생성한 뒤,
runner의 `--mode vkospi`로 기존 종목 CSV의 VKOSPI 컬럼을 일괄 갱신합니다.

VKOSPI 수집 우선순위 (stock 파이프라인 내):

1. `data/_global_common/vkospi.csv` (vkospi.py로 사전 저장)
2. 네이버 크롤링
3. 실패 시 NaN 처리

---

# 실행 환경

* Python 3.11+
* Windows PowerShell
* VSCode

---

# 실행 방법

## 1. 프로젝트 루트 이동

```powershell
cd C:\Users\smile\team-a
```

---

## 2. 가상환경 활성화

```powershell
.venv\Scripts\activate
```

정상 예시:

```text
(.venv) PS C:\Users\smile\team-a>
```

---

## 3. 필수 라이브러리 설치

```powershell
pip install pandas numpy requests yfinance beautifulsoup4 lxml python-dotenv openpyxl xlrd python-dateutil
```

warning 모드 사용 시:

```powershell
pip install selenium webdriver-manager
```

vkospi 수동 수집 시 (선택):

```powershell
pip install playwright && python -m playwright install chromium
```

---

## 4. DART API KEY 설정

`src/.env`

```env
DART_API_KEY=발급받은키
```

발급 사이트:

https://opendart.fss.or.kr/

---

# 실행 명령어

## warning 실행

```powershell
python -m src.data_intake.finance_intake.runner --mode warning
```

옵션:

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--warning-mode` | `update` | `update` (누적) 또는 `overwrite` (전체 교체) |
| `--warning-days` | `1` | 조회 기간 (오늘 기준 N일 전부터) |

---

## financial 실행

```powershell
python -m src.data_intake.finance_intake.runner --mode financial --stock 005930 --sector 반도체
```

---

## stock 실행

```powershell
python -m src.data_intake.finance_intake.runner --mode stock --stock 005930 --sector 반도체
```

예시:

```powershell
# 삼성전자
python -m src.data_intake.finance_intake.runner --mode stock --stock 005930 --sector 반도체

# 카카오
python -m src.data_intake.finance_intake.runner --mode stock --stock 035720 --sector IT
```

---

## vkospi 실행

```powershell
# 1단계: KRX에서 vkospi.csv 수집 (브라우저 세션 필요)
python -m src.data_intake.finance_intake.vkospi

# 2단계: 기존 종목 CSV에 VKOSPI 컬럼 일괄 업데이트
python -m src.data_intake.finance_intake.runner --mode vkospi
```

---

## 전체 실행

```powershell
python -m src.data_intake.finance_intake.runner --mode all --stock 005930 --sector 반도체
```

`--mode all`은 warning → financial → stock 순서로 실행합니다.

---

# 여러 종목 일괄 실행

`schemas.py`의 `STOCK_CODES`에 종목코드를 등록합니다:

```python
STOCK_CODES = [
    "014680",
    "033640",
]
```

`--stock` 없이 실행하면 `STOCK_CODES` 전체를 순회합니다:

```powershell
python -m src.data_intake.finance_intake.runner --mode all --sector 반도체
```

> `--sector`는 데이터 저장 경로에 사용되므로 필수입니다.

---

# 데이터 흐름

```text
collect  (collector.py)
  ↓
normalize  (normalizer.py)
  ↓
validate  (validator.py)
  ↓
save  (CSV)
```

---

# 주요 모듈 설명

## runner.py

CLI 실행 진입점. `--mode` 인자에 따라 파이프라인 실행.
`run_finance_intake()` 함수를 통해 외부 워크플로(AlphaProve 등)에서도 호출 가능.

CLI 옵션:

| 옵션 | 설명 |
|---|---|
| `--mode` | `warning` / `financial` / `stock` / `vkospi` / `all` |
| `--stock` | 종목코드 (financial / stock 모드 필수, 생략 시 STOCK_CODES 전체 실행) |
| `--years` | 수집 연도 (기본값: 2023 2024 2025) |
| `--sector` | 섹터 폴더명 (기본값: 반도체) |
| `--warning-mode` | update / overwrite (기본값: update) |
| `--warning-days` | 조회 기간 일수 (기본값: 1) |

---

## collector.py

외부 API / yfinance / DART / 네이버 금융 데이터 수집.

주요 함수:

* `fetch_kind_warning_excel` — KIND 투자경고 엑셀 다운로드
* `fetch_financials_raw` / `fetch_financials_all_raw` — DART 재무제표 조회
* `fetch_business_report_zip` — DART 사업보고서 ZIP 다운로드
* `fetch_stock_price` / `fetch_market_index` — yfinance 주가 수집
* `fetch_vix` / `fetch_vkospi` — VIX / VKOSPI 수집
* `fetch_naver_investor_trend` — 네이버 기관/외국인 수급 수집
* `fetch_shares_from_dart` / `fetch_shares_yfinance` / `fetch_shares_from_marketcap` / `fetch_shares_from_csv` — 발행주식수 수집 (우선순위 순)

---

## normalizer.py

원시 데이터 정규화 및 파생지표 계산.

주요 함수:

* `normalize_warning` / `merge_warning` — 경고 데이터 정규화/병합
* `normalize_financials` / `normalize_capex_ocf` / `normalize_interest` / `normalize_rnd_from_xml` — 재무 정규화
* `compute_financial_metrics` — ROE, 영업이익률, 부채비율, 이자보상배율 계산
* `normalize_stock_price` / `normalize_market_return` / `normalize_volatility` / `normalize_car` / `normalize_eps_psr` / `normalize_supply` — 주가 지표 정규화

---

## validator.py

데이터 품질 검증. 결측치, 중복, 이상값 확인 후 문제 목록 반환.

* `validate_warning` — 경고 데이터 검증
* `validate_financials` — 재무 데이터 검증
* `validate_stock` — 주가 데이터 검증
* `report_issues` — 검증 결과 출력

---

## schemas.py

설정값, 경로, dataclass, 컬럼 정의.

* `STOCK_CODES` — 일괄 실행 종목 목록
* `FinancialConfig` / `StockConfig` / `WarningConfig` — 각 파이프라인 설정
* `STOCK_DISPLAY_COLS` — 주식 CSV 저장 컬럼 목록
* 경로 상수: `BASE_DIR`, `DATA_ROOT`, `WARNING_CSV`, `VKOSPI_CSV`, `CORP_CODES_PATH`, `RND_PATH`

---

## vkospi.py

KRX API에서 VKOSPI 데이터를 수집하여 `data/_global_common/vkospi.csv`로 저장.
KRX는 로그인 세션이 필요한 경우가 있어 playwright 브라우저를 통해 쿠키를 추출합니다.

```powershell
python -m src.data_intake.finance_intake.vkospi
```

---

# 보조 CSV 파일

## corp_codes.csv

DART API 호출에 필요한 기업 고유코드 매핑.

```csv
stock_code,corp_code,corp_name
005930,00126380,삼성전자
035420,00266961,NAVER
```

---

## rnd.csv

DART XML 자동 추출이 어려운 종목의 R&D 비용 수동 보정값.
단위: 원(KRW).

```csv
stock_code,year,rnd
014680,2023,3500000000
014680,2024,4100000000
```

---

## shares.csv

발행주식수 자동 수집 실패 시 사용하는 fallback 보정값.

```csv
stock_code,shares
005930,5969782550
035420,164263395
```

---

# 실행 결과 예시

```text
[warning] 저장 완료 (총 N건)
[financial] 저장 완료: data/반도체/삼성전자/finance/삼성전자_재무.csv
[stock] 저장 완료: data/반도체/삼성전자/finance/삼성전자_주식.csv
```

---

# 자주 발생하는 오류

## ModuleNotFoundError

원인:

* `collector.py` / `normalizer.py` / `schemas.py` 없음
* `__pycache__` 캐시 충돌

해결:

```powershell
Remove-Item -Recurse -Force .\src\data_intake\finance_intake\__pycache__
```

---

## DART_API_KEY 없음

원인: `.env` 파일 미설정

해결:

```env
DART_API_KEY=발급키
```

---

## EPS 전체 NaN

원인:

* 발행주식수 4단계 수집 모두 실패
* `shares.csv` 미등록

---

## yfinance 조회 실패

원인:

* KS/KQ 양쪽 ticker 모두 데이터 없음
* 네트워크 문제
* 상장폐지

---

## vkospi LOGOUT 오류

원인: KRX 세션 만료

해결: `vkospi.py`를 재실행하여 브라우저 로그인 후 쿠키 갱신

---

# 추천 개선사항

* logging 모듈 적용
* retry / backoff 적용
* parquet 저장 지원
* Airflow 스케줄링
* Docker 컨테이너화
* pytest 테스트 코드
* config.yaml 분리