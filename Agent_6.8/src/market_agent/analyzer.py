from __future__ import annotations

import json
import os
import time
import warnings

from langchain_nvidia_ai_endpoints import ChatNVIDIA

from .config import NVIDIA_PARALLEL_API_KEY, NVIDIA_PARALLEL_BASE_URL, NVIDIA_PARALLEL_MODEL
from .prompts import MARKET_PROMPT
from .schemas import MarketState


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


def build_llm() -> ChatNVIDIA:
    api_key = _env_first(
        "MARKET_NVIDIA_API_KEY",
        "NVIDIA_PARALLEL_API_KEY",
        "OPENAI_API_KEY",
        default=NVIDIA_PARALLEL_API_KEY,
    )

    if not api_key:
        raise ValueError(
            "Market LLM API 키가 없습니다. "
            "MARKET_NVIDIA_API_KEY 또는 NVIDIA_PARALLEL_API_KEY를 확인하세요."
        )

    model = _env_first(
        "MARKET_NVIDIA_MODEL",
        "NVIDIA_PARALLEL_MODEL",
        "OPENAI_MODEL",
        default=NVIDIA_PARALLEL_MODEL,
    )

    base_url = _env_first(
        "MARKET_NVIDIA_BASE_URL",
        "NVIDIA_PARALLEL_BASE_URL",
        "OPENAI_BASE_URL",
        default=NVIDIA_PARALLEL_BASE_URL,
    )

    return _build_chat_nvidia(
    api_key=api_key,
    model=model,
    base_url=base_url,
    temperature=0,
)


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
        "opinion": "보유",
        "confidence": 0.8,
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


def analyze_node(state: MarketState, llm: ChatNVIDIA) -> dict:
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
    max_attempts = int(os.getenv("MARKET_LLM_MAX_ATTEMPTS", "1"))

    for attempt in range(1, max_attempts + 1):
        try:
            result = llm.invoke(prompt_text)
            content = _normalize_content(
                result.content if hasattr(result, "content") else result
            )

            if not content.strip():
                raise ValueError("LLM 응답이 비어 있습니다.")

            analysis = clean_json(content)

            if "opinion" not in analysis or analysis.get("opinion") not in {"매수", "보유", "매도"}:
                analysis["opinion"] = "보유"

            if "confidence" not in analysis or analysis.get("confidence") in (None, ""):
                analysis["confidence"] = 0.8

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
            print(f"  [{company}] LLM 호출/파싱 오류 (시도 {attempt}/{max_attempts}): {e}")

            if attempt < max_attempts:
                time.sleep(2)

    analysis = _fallback_analysis(company, last_error or "알 수 없는 오류")
    print(f"  [{company}] fallback 분석 반환")
    return {"analysis": analysis}