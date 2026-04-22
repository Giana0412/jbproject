from __future__ import annotations

from langchain_openai import ChatOpenAI

from .config import SETTINGS


def build_issue_llm() -> ChatOpenAI:
    if not SETTINGS.openai_api_key:
        raise ValueError("OPENAI_API_KEY 가 비어 있습니다. .env 파일을 확인하세요.")

    return ChatOpenAI(
        model=SETTINGS.openai_model,
        api_key=SETTINGS.openai_api_key,
        temperature=0,
    )


def call_issue_llm(prompt: str) -> str:
    llm = build_issue_llm()
    response = llm.invoke(prompt)
    return response.content if hasattr(response, "content") else str(response)