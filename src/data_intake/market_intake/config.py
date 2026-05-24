import os
from pathlib import Path
from dotenv import load_dotenv
from common.data_paths import field_common_dir, field_data_file

load_dotenv()

# -----------------------------
# 경로 설정
# -----------------------------
BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "data" / "market_excel"

DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------
# API KEY
# -----------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
DART_API_KEY = os.getenv("DART_API_KEY", "")

# -----------------------------
# 데이터 소스
# -----------------------------
MARKET_WORKBOOK_URL = os.getenv(
    "MARKET_WORKBOOK_URL",
    "https://raw.githubusercontent.com/gyuhyeongkim412-creator/agent_fina/main/Market_통합.xlsx",
)

MARKET_EXCEL_DIR = Path(os.getenv("MARKET_EXCEL_DIR", "") or (BASE_DIR / "data" / "market_excel"))
MARKET_EXCEL_DIR.mkdir(parents=True, exist_ok=True)
MARKET_WORKBOOK_PATH = str(MARKET_EXCEL_DIR / "Market_통합.xlsx")

# -----------------------------
# 기업 설정
# -----------------------------
DEFAULT_COMPANIES = [
    "네패스",
    "한미반도체",
    "덕산테코피아",
    "한솔케미칼",
    "엘티씨",
]

TICKERS = {
    "한미반도체": "042700.KQ",
    "덕산테코피아": "317330.KQ",
    "네패스": "033640.KQ",
    "한솔케미칼": "014680.KS",
    "엘티씨": "170920.KQ",
}

CORP_CODES = {
    "한미반도체": "00161383",
    "덕산테코피아": "01021666",
    "네패스": "00227333",
    "한솔케미칼": "00140955",
    "엘티씨": "00482693",
}

OECD_REGIONS = {
    "G20": "G20",
    "한국": "KOR",
    "미국": "USA",
    "중국": "CHN",
}

NEWS_KEYWORD = "반도체 업황"
MAX_NEWS_COUNT = 5

CSV_FILENAME = "market_dataset.csv"
CSV_ENCODING = "utf-8-sig"