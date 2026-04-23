from __future__ import annotations

import os

from langchain_openai import ChatOpenAI

from .config import SETTINGS


def build_issue_llm() -> ChatOpenAI:
    api_key = (
        os.getenv("OPENAI_API_KEY")
        or os.getenv("NVIDIA_API_KEY")
        or SETTINGS.openai_api_key
    )
    if not api_key:
        raise ValueError(
            "API 키가 비어 있습니다. .env 파일의 OPENAI_API_KEY 또는 NVIDIA_API_KEY를 확인하세요."
        )

    model = (
        os.getenv("ISSUE_OPENAI_MODEL")
        or os.getenv("OPENAI_MODEL")
        or SETTINGS.openai_model
    )
    base_url = os.getenv("OPENAI_BASE_URL", "").strip()

    kwargs = {
        "model": model,
        "api_key": api_key,
        "temperature": 0,
    }
    if base_url:
        kwargs["base_url"] = base_url

    return ChatOpenAI(**kwargs)


def call_issue_llm(prompt: str) -> str:
    llm = build_issue_llm()
    response = llm.invoke(prompt)
    return response.content if hasattr(response, "content") else str(response)