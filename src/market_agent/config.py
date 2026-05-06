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

# 구버전 코드 호환용 별칭입니다. 신규 설정은 NVIDIA_PARALLEL_*을 우선 사용합니다.
OPENAI_API_KEY = NVIDIA_PARALLEL_API_KEY

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "15") or 15)

# Market 뉴스 수집 설정
MARKET_ENABLE_NAVER_NEWS = _env_bool("MARKET_ENABLE_NAVER_NEWS", True)
NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID", "").strip()
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "").strip()

# NewsAPI는 429가 잦아 기본 OFF. 필요 시 MARKET_ENABLE_NEWS_API=1로 활성화합니다.
MARKET_ENABLE_NEWS_API = _env_bool("MARKET_ENABLE_NEWS_API", False)
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "").strip()

DART_API_KEY = os.getenv("DART_API_KEY", "").strip()

# Market Agent 주식 현재가/시세 provider 설정
# 기본 순서: 국내 종목 호환성을 위해 공공데이터포털을 먼저 사용하고,
# API 키가 없거나 응답이 비어 있으면 FMP -> Finnhub -> Alpha Vantage -> 기존 yfinance fallback 순서로 넘어갑니다.
PUBLIC_DATA_PORTAL_API_KEY = _env_first(
    "PUBLIC_DATA_PORTAL_API_KEY",
    "DATA_GO_KR_API_KEY",
    "MARKET_PUBLIC_DATA_API_KEY",
)
FMP_API_KEY = _env_first("FMP_API_KEY", "FINANCIAL_MODELING_PREP_API_KEY")
FINNHUB_API_KEY = _env_first("FINNHUB_API_KEY")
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

# Keep the canonical field-level common workbook path.
# Do not overwrite this with data/Market_통합.xlsx; the reorganized layout is:
# data/<field>/common/data/Market_통합.xlsx

TICKERS = {
    "한미반도체": "042700.KQ",
    "덕산테코피아": "077560.KQ",
    "네패스": "033640.KQ",
    "한솔케미칼": "014680.KS",
    "엘티씨": "170920.KQ",
}

CORP_CODES = {
    "한미반도체": "00109708",
    "덕산테코피아": "00164779",
    "네패스": "00104856",
    "한솔케미칼": "00104408",
    "엘티씨": "00547583",
}

DEFAULT_COMPANIES = ["네패스", "한미반도체", "덕산테코피아", "한솔케미칼", "엘티씨"]

OECD_REGIONS = {
    "G20": "G20",
    "한국": "KOR",
    "미국": "USA",
    "중국": "CHN",
}
