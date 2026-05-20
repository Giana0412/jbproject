# src/data_intake/finance_intake/schemas.py

from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]

DATA_ROOT = BASE_DIR / "data"
GLOBAL_DIR = DATA_ROOT / "_global_common"

WARNING_DIR = GLOBAL_DIR
WARNING_CSV = GLOBAL_DIR / "warning_data.csv"
WARNING_JSON = GLOBAL_DIR / "warning_data.json"
VKOSPI_CSV = GLOBAL_DIR / "vkospi.csv"

CORP_CODES_PATH = Path(__file__).resolve().parent / "corp_codes.csv"
RND_PATH = Path(__file__).resolve().parent / "rnd.csv"

STOCK_CODES = [
    "000990",  # DB하이텍
    "114570",  # GST
    "095340",  # ISC
    "092600",  # LX세미콘
    "036540",  # SFA반도체
    "399720",  # 가온칩스
    "033640",  # 네패스
    "089140",  # 넥스틴
    "187220",  # 덕산테코피아
    "005290",  # 동진쎄미켐
    "131970",  # 두산테스나
    "058470",  # 리노공업
    "059090",  # 미코
    "357780",  # 솔브레인
    "102120",  # 어보브반도체
    "039440",  # 에스티아이
    "170920",  # 엘티씨
    "240810",  # 원익IPS
    "104830",  # 원익머트리얼즈
    "101160",  # 월덱스
    "084370",  # 유진테크
    "102710",  # 이엔에프테크놀로지
    "080220",  # 제주반도체
    "045970",  # 코아시아
    "095610",  # 테스
    "054450",  # 텔레칩스
    "064760",  # 티씨케이
    "319660",  # 피에스케이
    "042700",  # 한미반도체
    "014680",  # 한솔케미칼
]

WARNING_COLS = ["회사명", "종목코드", "구분", "지정일", "해제일", "비고"]

STOCK_DISPLAY_COLS = [
    "CompanyName", "StockCode", "Market",
    "Open", "High", "Low", "Close", "Volume", "MarketCap",
    "Return", "MarketReturn", "AbnormalReturn",
    "MDD", "MA20", "MA60",
    "MA20Ratio", "MA60Ratio",
    "VIX", "VKOSPI", "EPS", "PSR",
    "CAR_3", "CAR_5",
    "InstitutionNetBuy", "ForeignNetBuy", "SharesHeld", "HoldingRatio"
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