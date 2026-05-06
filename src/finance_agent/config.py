from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

from common.data_paths import DATA_DIR, ROOT_DIR

load_dotenv()

# Agent_6.8(4)(5)의 finance 로직을 유지하되, 저장/입력 루트만 최신 data 구조로 연결한다.
BASE_DIR = ROOT_DIR
WORKSPACE_DIR = DATA_DIR
COMPANIES_DIR = DATA_DIR  # legacy alias. 실제 company.yaml은 common.data_paths.company_config_path()가 찾는다.

WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
MODEL_NAME = "qwen/qwen3.5-122b-a10b"
TEMPERATURE = 0.2
MAX_TOKENS = 1024
