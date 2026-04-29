import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
WORKSPACE_DIR = BASE_DIR / "workspace"
COMPANIES_DIR = WORKSPACE_DIR / "companies"

WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
COMPANIES_DIR.mkdir(parents=True, exist_ok=True)


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return default


NVIDIA_PARALLEL_API_KEY = _env_first(
    "FINANCE_NVIDIA_API_KEY",
    "NVIDIA_PARALLEL_API_KEY",
    "OPENAI_API_KEY",
)

NVIDIA_PARALLEL_BASE_URL = _env_first(
    "FINANCE_NVIDIA_BASE_URL",
    "NVIDIA_PARALLEL_BASE_URL",
    "OPENAI_BASE_URL",
    default="https://integrate.api.nvidia.com/v1",
)

MODEL_NAME = _env_first(
    "FINANCE_NVIDIA_MODEL",
    "NVIDIA_PARALLEL_MODEL",
    "OPENAI_MODEL",
    default="qwen/qwen3.5-122b-a10b",
)

NVIDIA_API_KEY = NVIDIA_PARALLEL_API_KEY