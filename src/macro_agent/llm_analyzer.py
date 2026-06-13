from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv
try:
    from openai import OpenAI
except Exception:  # optional when use_llm=False
    OpenAI = None  # type: ignore

from common.llm_clients import build_gemini_chat_client, is_gemini_provider
from macro_agent.prompts import MACRO_LLM_SYSTEM_PROMPT_KO, build_macro_llm_user_prompt

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env", override=True)
load_dotenv(ROOT_DIR / "src" / ".env", override=True)


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return default


def _safe_int(value: str | None, default: int) -> int:
    try:
        if value is None or str(value).strip() == "":
            return default
        return int(str(value).strip())
    except Exception:
        return default


def _provider() -> str:
    return _env_first("MACRO_LLM_PROVIDER", "PARALLEL_LLM_PROVIDER", default="openai_compatible").lower()


MODEL = _env_first(
    "MACRO_LLM_MODEL",
    "NVIDIA_PARALLEL_MODEL",
    "OPENAI_MODEL",
    default="deepseek-ai/deepseek-v4-pro",
)
BASE_URL = _env_first(
    "MACRO_LLM_BASE_URL",
    "NVIDIA_PARALLEL_BASE_URL",
    "OPENAI_BASE_URL",
    default="https://integrate.api.nvidia.com/v1",
)
API_KEY = _env_first("MACRO_LLM_API_KEY", "NVIDIA_PARALLEL_API_KEY", "OPENAI_API_KEY")


def get_client() -> OpenAI:
    if OpenAI is None:
        raise ImportError("openai package is not installed. Set use_llm=False or install openai.")
    if not API_KEY:
        raise ValueError("NVIDIA_PARALLEL_API_KEY 또는 OPENAI_API_KEY를 찾을 수 없습니다.")
    return OpenAI(api_key=API_KEY, base_url=BASE_URL)


def _strip_json_fence(text: str) -> str:
    cleaned = str(text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _parse_llm_json(text: str) -> Dict[str, Any]:
    cleaned = _strip_json_fence(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                pass
        return {
            "llm_summary": cleaned,
            "macro_interpretation": "",
            "sector_impact": "",
            "semiconductor_cycle_assessment": "",
            "market_position_assessment": "",
            "affiliate_implications": {
                "bank": [],
                "capital": [],
                "asset_management": [],
                "investment": [],
                "holding_company": [],
            },
            "key_risks": [],
            "watch_points": [],
            "evidence_links": [],
        }


# Backward-compatible name used by older tests/scripts.
def _build_prompt(score_result: Dict[str, Any]) -> str:
    return build_macro_llm_user_prompt(score_result)


def analyze_with_llm(score_result: Dict[str, Any]) -> Dict[str, Any]:
    """Interpret the already-computed rule-based macro score.

    The canonical prompt is defined in macro_agent.prompts.  LLM output is
    explanatory only; it must not change score, signal, risk_level, or create a
    final affiliate approval decision.
    """
    prompt = build_macro_llm_user_prompt(score_result)
    provider = _provider()

    if is_gemini_provider(provider):
        llm = build_gemini_chat_client(
            agent_name="macro",
            model_env_names=("MACRO_GEMINI_MODEL", "GEMINI_PARALLEL_MODEL", "GEMINI_MODEL"),
            max_tokens_env_names=("MACRO_MAX_TOKENS", "GEMINI_PARALLEL_MAX_TOKENS", "GEMINI_MAX_TOKENS"),
            temperature=0,
        )
        print(f"[macro] LLM provider=gemini model={llm.model} base_url={getattr(llm, 'base_url', '')} timeout={llm.timeout}")
        response = llm.invoke(f"{MACRO_LLM_SYSTEM_PROMPT_KO}\n\n{prompt}")
        return _parse_llm_json(response.content)

    client = get_client()
    timeout = _safe_int(os.getenv("REQUEST_TIMEOUT"), 80)
    print(f"[macro] LLM provider=openai_compatible base_url={BASE_URL} model={MODEL} timeout={timeout}")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": MACRO_LLM_SYSTEM_PROMPT_KO},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        timeout=timeout,
    )

    text = response.choices[0].message.content or ""
    return _parse_llm_json(text)
