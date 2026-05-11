from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv
from openai import OpenAI

from common.llm_clients import build_gemini_chat_client, is_gemini_provider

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
            "key_risks": [],
            "watch_points": [],
        }


def _build_prompt(score_result: Dict[str, Any]) -> str:
    return f"""
너는 금융 매크로 리포트 보조 분석가다.

역할:
- 이미 계산된 rule-based 결과를 설명하는 보조 분석만 수행한다.
- signal, score, risk_level을 절대 변경하거나 반박하지 않는다.
- 투자 행동을 직접 유도하지 않는다.
- 분석 톤은 항상 중립적이고 일관되게 유지한다.

중요 원칙:
1. HOLD 신호에서는 관망/확인/리스크 관리 중심으로 설명한다.
2. 과장 표현을 금지한다.
3. 같은 입력이면 유사한 톤과 구조를 유지한다.
4. 아래 순서대로만 해석한다:
   - 유동성
   - 신용 리스크
   - 환율/달러
   - 인플레이션
   - 투자심리/뉴스
   - 규제 리스크

금지 표현:
- 급락
- 붕괴
- 패닉
- 쇼크
- 심각한 위기
- 강한 매도 압력

출력 규칙:
- 반드시 JSON만 출력
- 설명 문장 금지
- 코드블록 금지
- key_risks 최대 3개
- watch_points 최대 3개

입력 데이터:
{json.dumps(score_result, ensure_ascii=False, indent=2)}

출력 JSON 형식:
{{
  "llm_summary": "한 문단 요약",
  "macro_interpretation": "유동성 → 신용 → 환율 → 인플레이션 → 투자심리 → 규제 순서 해석",
  "key_risks": ["리스크1", "리스크2", "리스크3"],
  "watch_points": ["확인 포인트1", "확인 포인트2", "확인 포인트3"]
}}
""".strip()


def analyze_with_llm(score_result: Dict[str, Any]) -> Dict[str, Any]:
    """Rule-based macro score를 보조 설명으로만 해석한다.

    LLM 오류가 나더라도 Macro Agent 전체가 죽지 않도록 caller에서 잡을 수 있게 예외를 발생시킨다.
    MACRO_LLM_PROVIDER 또는 PARALLEL_LLM_PROVIDER=gemini이면 Gemini 백업을 사용한다.
    """
    prompt = _build_prompt(score_result)
    provider = _provider()

    if is_gemini_provider(provider):
        llm = build_gemini_chat_client(
            agent_name="macro",
            model_env_names=("MACRO_GEMINI_MODEL",),
            max_tokens_env_names=("MACRO_MAX_TOKENS",),
            temperature=0,
        )
        print(f"[macro] LLM provider=gemini model={llm.model} timeout={llm.timeout}")
        response = llm.invoke(prompt)
        return _parse_llm_json(response.content)

    client = get_client()
    timeout = _safe_int(os.getenv("REQUEST_TIMEOUT"), 80)
    print(f"[macro] LLM provider=openai_compatible base_url={BASE_URL} model={MODEL} timeout={timeout}")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "너는 금융 매크로 리포트 보조 분석가다. 항상 중립적이고 일관된 톤으로 설명한다."},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        timeout=timeout,
    )

    text = response.choices[0].message.content or ""
    return _parse_llm_json(text)
