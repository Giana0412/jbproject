from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from common.data_paths import field_data_file

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
MARKET_WORKBOOK_PATH = field_data_file("Market_통합.xlsx")


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return default


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None or str(value).strip() == "":
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


NVIDIA_PARALLEL_API_KEY = _env_first(
    "MARKET_NVIDIA_API_KEY",
    "NVIDIA_PARALLEL_API_KEY",
    "OPENAI_API_KEY",
)

NVIDIA_PARALLEL_BASE_URL = _env_first(
    "MARKET_NVIDIA_BASE_URL",
    "NVIDIA_PARALLEL_BASE_URL",
    "OPENAI_BASE_URL",
    default="https://integrate.api.nvidia.com/v1",
)

NVIDIA_PARALLEL_MODEL = _env_first(
    "MARKET_NVIDIA_MODEL",
    "NVIDIA_PARALLEL_MODEL",
    "OPENAI_MODEL",
    default="qwen/qwen3.5-122b-a10b",
)

OPENAI_API_KEY = NVIDIA_PARALLEL_API_KEY

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "15") or 15)

MARKET_ENABLE_NAVER_NEWS = _env_bool("MARKET_ENABLE_NAVER_NEWS", True)
NAVER_CLIENT_ID     = os.getenv("NAVER_CLIENT_ID", "").strip()
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "").strip()

MARKET_ENABLE_NEWS_API = _env_bool("MARKET_ENABLE_NEWS_API", False)
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "").strip()

DART_API_KEY = os.getenv("DART_API_KEY", "").strip()

PUBLIC_DATA_PORTAL_API_KEY = _env_first(
    "PUBLIC_DATA_PORTAL_API_KEY",
    "DATA_GO_KR_API_KEY",
    "MARKET_PUBLIC_DATA_API_KEY",
)
FMP_API_KEY           = _env_first("FMP_API_KEY", "FINANCIAL_MODELING_PREP_API_KEY")
FINNHUB_API_KEY       = _env_first("FINNHUB_API_KEY")
ALPHA_VANTAGE_API_KEY = _env_first("ALPHA_VANTAGE_API_KEY", "ALPHAVANTAGE_API_KEY")

STOCK_PROVIDER_ORDER = [
    item.strip()
    for item in os.getenv(
        "MARKET_STOCK_PROVIDER_ORDER",
        "public_data,fmp,finnhub,alpha_vantage",
    ).split(",")
    if item.strip()
]

MARKET_WORKBOOK_URL = os.getenv(
    "MARKET_WORKBOOK_URL",
    "https://raw.githubusercontent.com/gyuhyeongkim412-creator/agent_fina/main/Market_통합.xlsx",
)

TICKERS = {
    # 반도체
    "한미반도체":  "042700.KQ",
    "덕산테코피아": "077560.KQ",
    "네패스":      "033640.KQ",
    "한솔케미칼":  "014680.KS",
    "엘티씨":      "170920.KQ",
    # 바이오
    "삼성바이오로직스": "207940.KS",
    "리가켐바이오":     "141080.KQ",
    "에스티팜":         "237690.KQ",
}

CORP_CODES = {
    # 반도체
    "한미반도체":  "00109708",
    "덕산테코피아": "00164779",
    "네패스":      "00104856",
    "한솔케미칼":  "00104408",
    "엘티씨":      "00547583",
    # 바이오
    "삼성바이오로직스": "00877059",
    "리가켐바이오":     "00842619",
    "에스티팜":         "00871833",
}

DEFAULT_COMPANIES = [
    # 반도체
    "네패스", "한미반도체", "덕산테코피아", "한솔케미칼", "엘티씨",
    # 바이오
    "삼성바이오로직스", "리가켐바이오", "에스티팜",
]

OECD_REGIONS = {
    "G20": "G20",
    "한국": "KOR",
    "미국": "USA",
    "중국": "CHN",
}