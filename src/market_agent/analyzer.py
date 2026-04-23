from __future__ import annotations

import json
import os
import time

from langchain_openai import ChatOpenAI

from .config import OPENAI_API_KEY
from .prompts import MARKET_PROMPT
from .schemas import MarketState


def build_llm() -> ChatOpenAI:
    api_key = (
        os.getenv("MARKET_OPENAI_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("NVIDIA_API_KEY")
        or OPENAI_API_KEY
    )
    if not api_key:
        raise ValueError(
            "API 키가 비어 있습니다. .env 파일의 MARKET_OPENAI_API_KEY, OPENAI_API_KEY 또는 NVIDIA_API_KEY를 확인하세요."
        )

    model = (
        os.getenv("MARKET_OPENAI_MODEL")
        or os.getenv("OPENAI_MODEL")
        or "qwen/qwen3.5-122b-a10b"
    )

    base_url = (
        os.getenv("MARKET_OPENAI_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
        or ""
    ).strip()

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
    cleaned = text.replace("```json", "").replace("```", "").strip()
    return json.loads(cleaned)


def _normalize_content(content) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []
        for item in content:
            if hasattr(item, "text"):
                parts.append(item.text)
            else:
                parts.append(str(item))
        return "".join(parts).strip()

    return str(content).strip()


def _fallback_analysis(company: str, error_message: str) -> dict:
    return {
        "company": company,
        "summary": f"{company} 분석 중 LLM 호출 오류가 발생해 fallback 결과를 반환합니다.",
        "total_score": None,
        "scoring": {},
        "market_environment": {
            "oecd_cli": "",
            "industry_stage": "",
            "value_chain_position": "",
            "competition": "",
        },
        "risks": [f"LLM 호출 실패: {error_message}"],
        "opportunities": [],
        "error": error_message,
    }


def analyze_node(state: MarketState, llm: ChatOpenAI) -> dict:
    company = state["company"]

    payload = {
        "company": company,
        "stock": json.dumps(state.get("stock_data", {}), ensure_ascii=False),
        "oecd": json.dumps(state.get("oecd_data", {}), ensure_ascii=False),
        "static": json.dumps(state.get("static_data", {}), ensure_ascii=False),
        "news": json.dumps(state.get("news_data", {}), ensure_ascii=False),
        "dart": json.dumps(state.get("dart_data", {}), ensure_ascii=False),
    }

    prompt_value = MARKET_PROMPT.invoke(payload)
    prompt_text = (
        prompt_value.to_string()
        if hasattr(prompt_value, "to_string")
        else str(prompt_value)
    )

    last_error = None
    content = ""

    for attempt in range(1, 4):
        try:
            result = llm.invoke(prompt_text)
            content = _normalize_content(
                result.content if hasattr(result, "content") else result
            )

            if not content.strip():
                raise ValueError("LLM 응답이 비어 있습니다.")

            analysis = clean_json(content)

            if "scoring" in analysis and isinstance(analysis["scoring"], dict):
                analysis["total_score"] = sum(
                    v.get("score", 0)
                    for v in analysis["scoring"].values()
                    if isinstance(v, dict)
                )

            print(f"  [{company}] 마켓 점수: {analysis.get('total_score', '?')}/100")
            return {"analysis": analysis}

        except Exception as e:
            last_error = str(e)
            print(f"  [{company}] LLM 호출/파싱 오류 (시도 {attempt}/3): {e}")

            if attempt < 3:
                time.sleep(2)

    analysis = _fallback_analysis(company, last_error or "알 수 없는 오류")
    print(f"  [{company}] fallback 분석 반환")
    return {"analysis": analysis}