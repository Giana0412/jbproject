import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
NEWS_API_KEY   = os.getenv("NEWS_API_KEY", "")
DART_API_KEY   = os.getenv("DART_API_KEY", "")
print("DART_API_KEY:", DART_API_KEY)
MARKET_WORKBOOK_URL = os.getenv(
    "MARKET_WORKBOOK_URL",
    "https://raw.githubusercontent.com/gyuhyeongkim412-creator/agent_fina/main/Market_통합.xlsx",
)
MARKET_WORKBOOK_PATH = DATA_DIR / "Market_통합.xlsx"

TICKERS = {
    "한미반도체": "042700.KQ",
    "덕산테코피아": "077360.KQ",
    "네패스":     "033640.KQ",
    "한솔케미칼": "014680.KS",
    "엘티씨":     "170920.KQ",
}

CORP_CODES = {
    "한미반도체": "00109708",
    "덕산테코피아": "00164779",
    "네패스":     "00104856",
    "한솔케미칼": "00104408",
    "엘티씨":     "00547583",
}

DEFAULT_COMPANIES = ["네패스", "한미반도체", "덕산테코피아", "한솔케미칼", "엘티씨"]

OECD_REGIONS = {
    "G20": "G20",
    "한국": "KOR",
    "미국": "USA",
    "중국": "CHN",
}
