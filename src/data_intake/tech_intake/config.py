# src/data_intake/tech_intake/config.py

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# =========================
# 기본 경로 설정
# =========================
# __file__ 기준: tech_intake → data_intake → src → project root
BASE_DIR = Path(__file__).resolve().parents[3]
ENV_PATH = BASE_DIR / "src" / ".env"

load_dotenv(dotenv_path=ENV_PATH)  # API 키 읽기 전에 로드

DATA_DIR = BASE_DIR / "data" / "tech_data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
OUTPUT_DATA_DIR = DATA_DIR / "output"

for _path in [RAW_DATA_DIR, PROCESSED_DATA_DIR, OUTPUT_DATA_DIR]:
    _path.mkdir(parents=True, exist_ok=True)


# =========================
# API 설정
# =========================
DART_API_KEY = os.getenv("DART_API_KEY")
KIPRIS_API_KEY = os.getenv("KIPRIS_API_KEY")

if not DART_API_KEY:
    raise ValueError("❌ DART_API_KEY 환경변수를 설정하세요.")

if not KIPRIS_API_KEY:
    logger.warning("KIPRIS_API_KEY가 설정되지 않았습니다. (특허 데이터 수집 비활성화)")


# =========================
# 요청 설정
# =========================
REQUEST_TIMEOUT = 10
MAX_RETRIES = 3
SLEEP_SECONDS = 0.5


# =========================
# 키워드 설정
# =========================
TECH_KEYWORDS = [
    "전구체",
    "고순도",
    "반도체",
    "배터리",
    "촉매",
    "공정",
    "소재",
    "박막",
]

PERFORMANCE_KEYWORDS = [
    "순도",
    "수율",
    "온도",
    "처리속도",
    "수명",
    "효율",
    "불량률",
]

CUSTOMER_KEYWORDS = [
    "납품",
    "공급",
    "고객사",
    "채택",
    "적용",
]


# =========================
# 정량화 기준
# =========================
RD_RATIO_THRESHOLD = {
    "high": 0.1,
    "medium": 0.05,
}

GROWTH_RATE_THRESHOLD = {
    "high": 0.2,
    "medium": 0.05,
}


# =========================
# 기타 설정
# =========================
LOG_LEVEL = "INFO"
MAX_TEXT_LENGTH = 100_000   # 가독성을 위해 언더스코어 구분
DEFAULT_ENCODING = "utf-8"