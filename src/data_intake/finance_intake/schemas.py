# src/data_intake/finance_intake/schemas.py

from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]

WARNING_DIR  = BASE_DIR / "data" / "_global_common"
STOCK_DIR    = BASE_DIR / "data"   # runner.py에서 기업명 폴더를 붙임
FINANCIAL_DIR = BASE_DIR / "data"  # 동일
DATA_DIR = BASE_DIR / "data" / "finance_data"
VKOSPI_CSV = BASE_DIR / "data" / "_global_common" / "vkospi.csv"

CORP_CODES_PATH = Path(__file__).resolve().parent / "corp_codes.csv"
RND_PATH = Path(__file__).resolve().parent / "rnd.csv"

STOCK_CODES = ["014680", "033640"]

WARNING_COLS = ["회사명", "종목코드", "구분", "지정일", "해제일", "비고"]

STOCK_DISPLAY_COLS = [
    "시가", "고가", "저가", "종가", "거래량", "시가총액",
    "수익률", "시장수익률", "이상수익률",
    "최대낙폭", "20일이동평균", "60일이동평균",
    "20일이평비율", "60일이평비율",
    "VIX", "VKOSPI", "EPS", "PSR",
    "누적이상수익률_3일", "누적이상수익률_5일",
    "기관_순매매", "외국인_순매매", "보유주수", "보유율_%"
]


@dataclass
class WarningConfig:
    mode: str = "update"
    days: int = 1
    url: str = "https://kind.krx.co.kr/investwarn/investattentwarnrisky.do?method=investattentwarnriskyMain"
    download_dir: Path = WARNING_DIR
    csv_path: Path = WARNING_DIR / "warning_data.csv"
    json_path: Path = WARNING_DIR / "warning_data.json"


@dataclass
class FinancialConfig:
    stock_code: str
    years: list[int]
    dart_api_key: str | None = None


@dataclass
class StockConfig:
    stock_code: str
    lookback_years: int = 3
    dart_start_year: int = 2021
    dart_api_key: str | None = None