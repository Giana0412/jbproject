from __future__ import annotations

import json
import os

from langchain_openai import ChatOpenAI

from .config import OPENAI_API_KEY
from .prompts import MARKET_PROMPT
from .schemas import MarketState


def build_llm() -> ChatOpenAI:
    api_key = (
        os.getenv("OPENAI_API_KEY")
        or os.getenv("NVIDIA_API_KEY")
        or OPENAI_API_KEY
    )
    if not api_key:
        raise ValueError(
            "API 키가 비어 있습니다. .env 파일의 OPENAI_API_KEY 또는 NVIDIA_API_KEY를 확인하세요."
        )

    model = os.getenv("OPENAI_MODEL", "gpt-4o")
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


def clean_json(text: str) -> dict:
    return json.loads(text.replace("```json", "").replace("```", "").strip())


def analyze_node(state: MarketState, llm: ChatOpenAI) -> dict:
    company = state["company"]

    try:
        result = (MARKET_PROMPT | llm).invoke(
            {
                "company": company,
                "stock": json.dumps(state["stock_data"], ensure_ascii=False),
                "oecd": json.dumps(state["oecd_data"], ensure_ascii=False),
                "static": json.dumps(state["static_data"], ensure_ascii=False),
                "news": json.dumps(state["news_data"], ensure_ascii=False),
                "dart": json.dumps(state["dart_data"], ensure_ascii=False),
            }
        )
        content = result.content if isinstance(result.content, str) else str(result.content)
    except Exception as e:
        print(f"  [{company}] LLM 호출 오류: {e}")
        return {
            "analysis": {
                "company": company,
                "error": f"LLM 호출 실패: {e}",
            }
        }

    try:
        analysis = clean_json(content)
        if "scoring" in analysis and isinstance(analysis["scoring"], dict):
            analysis["total_score"] = sum(
                v.get("score", 0)
                for v in analysis["scoring"].values()
                if isinstance(v, dict)
            )
    except Exception as e:
        print(f"  [{company}] 파싱 실패: {e}")
        analysis = {"company": company, "error": content[:200]}

    print(f"  [{company}] 마켓 점수: {analysis.get('total_score', '?')}/100")
    return {"analysis": analysis}