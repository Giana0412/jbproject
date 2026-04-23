from __future__ import annotations

import json
import os

from langchain_openai import ChatOpenAI

from .schemas import Report
from .config import NVIDIA_API_KEY, MODEL_NAME


def build_llm() -> ChatOpenAI:
    api_key = (
        os.getenv("OPENAI_API_KEY")
        or os.getenv("NVIDIA_API_KEY")
        or NVIDIA_API_KEY
    )
    if not api_key:
        raise ValueError("API 키가 비어 있습니다. OPENAI_API_KEY 또는 NVIDIA_API_KEY를 확인하세요.")

    model = (
        os.getenv("FINANCE_OPENAI_MODEL")
        or os.getenv("OPENAI_MODEL")
        or MODEL_NAME
    )
    base_url = os.getenv("OPENAI_BASE_URL", "").strip()

    kwargs = {
        "model": model,
        "temperature": 0,
        "api_key": api_key,
        "timeout": 120,
        "max_retries": 1,
    }
    if base_url:
        kwargs["base_url"] = base_url

    return ChatOpenAI(**kwargs)


def strip_json_block(text: str) -> str:
    text = text.strip()
    if text.startswith("```json"):
        text = text[len("```json"):].strip()
    elif text.startswith("```"):
        text = text[len("```"):].strip()

    if text.endswith("```"):
        text = text[:-3].strip()

    return text


def analyze_finance(prompt: str) -> Report:
    llm = build_llm()
    result = llm.invoke(prompt)

    content = result.content if hasattr(result, "content") else str(result)
    if isinstance(content, list):
        content = "".join(getattr(x, "text", str(x)) for x in content)

    content = strip_json_block(content)
    data = json.loads(content)

    return Report.model_validate(data)