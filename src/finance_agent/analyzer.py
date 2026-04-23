from __future__ import annotations

import json
import os
import re

from langchain_openai import ChatOpenAI

from .config import MODEL_NAME, NVIDIA_API_KEY
from .schemas import Report


def build_llm() -> ChatOpenAI:
    api_key = (
        os.getenv("OPENAI_API_KEY")
        or os.getenv("NVIDIA_API_KEY")
        or NVIDIA_API_KEY
    )
    if not api_key:
        raise ValueError("API 키가 없습니다. OPENAI_API_KEY 또는 NVIDIA_API_KEY를 확인하세요.")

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


def _extract_json(text: str) -> dict:
    cleaned = text.strip().replace("```json", "```")
    if cleaned.startswith("```") and cleaned.endswith("```"):
        cleaned = cleaned[3:-3].strip()

    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        raise ValueError("응답에서 JSON 객체를 찾지 못했습니다.")

    return json.loads(match.group(0))


def analyze_finance(prompt: str) -> Report:
    llm = build_llm()

    schema_guide = """
반드시 아래 스키마 형태의 JSON 객체 1개만 출력하세요.

{
  "company_name": "string",
  "industry_type": "string",
  "opinion": "매수 또는 보유 또는 매도",
  "confidence": 0.0,
  "summary": "string",
  "key_thesis": ["string", "string"],
  "key_risks": ["string", "string"],
  "evidence": [
    {
      "category": "financial 또는 price 또는 industry 또는 valuation",
      "metric": "string",
      "value": "string 또는 number 또는 null",
      "rationale": "string"
    }
  ],
  "warning_note": "string 또는 null"
}

JSON 바깥의 설명문은 출력하지 마세요.
"""

    result = llm.invoke(f"{prompt}\n\n{schema_guide}")
    content = result.content if hasattr(result, "content") else str(result)

    if isinstance(content, list):
        content = "".join(getattr(item, "text", str(item)) for item in content)

    data = _extract_json(content)
    return Report.model_validate(data)