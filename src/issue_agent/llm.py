from __future__ import annotations

import os
import warnings

from langchain_nvidia_ai_endpoints import ChatNVIDIA

from .config import SETTINGS


warnings.filterwarnings(
    "ignore",
    message=r"Found .* in available_models, but type is unknown.*",
    category=UserWarning,
)


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return default


def _build_chat_nvidia(
    *,
    api_key: str,
    model: str,
    base_url: str = "",
    temperature: float = 0,
) -> ChatNVIDIA:
    kwargs = {
        "model": model,
        "temperature": temperature,
        "api_key": api_key,
    }

    if base_url:
        kwargs["base_url"] = base_url

    try:
        return ChatNVIDIA(**kwargs)
    except TypeError:
        # 일부 버전에서는 base_url 인자를 직접 받지 못할 수 있어서 fallback 처리
        kwargs.pop("base_url", None)
        return ChatNVIDIA(**kwargs)


def build_issue_llm() -> ChatNVIDIA:
    api_key = _env_first(
        "ISSUE_NVIDIA_API_KEY",
        "NVIDIA_PARALLEL_API_KEY",
        "OPENAI_API_KEY",
        default=SETTINGS.nvidia_api_key,
    )

    if not api_key:
        raise ValueError(
            "Issue LLM API 키가 없습니다. "
            "ISSUE_NVIDIA_API_KEY 또는 NVIDIA_PARALLEL_API_KEY를 확인하세요."
        )

    model = _env_first(
        "ISSUE_NVIDIA_MODEL",
        "NVIDIA_PARALLEL_MODEL",
        "OPENAI_MODEL",
        default=SETTINGS.nvidia_model,
    )

    base_url = _env_first(
        "ISSUE_NVIDIA_BASE_URL",
        "NVIDIA_PARALLEL_BASE_URL",
        "OPENAI_BASE_URL",
        default=SETTINGS.nvidia_base_url,
    )

    return _build_chat_nvidia(
    api_key=api_key,
    model=model,
    base_url=base_url,
    temperature=0,
)


def call_issue_llm(prompt: str) -> str:
    """
    issue_agent 전용 LLM 호출 함수.

    - NVIDIA_PARALLEL_* 또는 ISSUE_NVIDIA_* 환경변수를 사용합니다.
    - LLM 장애가 나면 runner에서 fallback JSON을 만들 수 있도록 예외를 그대로 전달합니다.
    """
    llm = build_issue_llm()
    response = llm.invoke(prompt)
    content = response.content if hasattr(response, "content") else ""
    if not str(content).strip():
        content = (response.additional_kwargs or {}).get("reasoning_content", "")
    return content if content else str(response)