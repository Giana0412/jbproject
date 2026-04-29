from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "workspace" / "data"
MARKET_WORKBOOK_PATH = DATA_DIR / "Market_통합.xlsx"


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

MARKET_WORKBOOK_URL = os.getenv(
    "MARKET_WORKBOOK_URL",
    "https://raw.githubusercontent.com/gyuhyeongkim412-creator/agent_fina/main/Market_통합.xlsx",
)

MARKET_WORKBOOK_PATH = DATA_DIR / "Market_통합.xlsx"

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
