from __future__ import annotations

import json
import os
import re

from langchain_nvidia_ai_endpoints import ChatNVIDIA

from .config import MODEL_NAME, NVIDIA_API_KEY
from .schemas import Report


def build_llm() -> ChatNVIDIA:
    api_key = (
        os.getenv("NVIDIA_API_KEY")
        or NVIDIA_API_KEY
    )
    if not api_key:
        raise ValueError("API 키가 없습니다. NVIDIA_API_KEY를 확인하세요.")

    model = (
        os.getenv("FINANCE_MODEL")
        or MODEL_NAME
    )

    kwargs = {
        "model": model,
        "temperature": 0,
        "api_key": api_key,
        "top_p": 0.8,
        "max_tokens": 4096,
    }

    return ChatNVIDIA(**kwargs)


def _strip_think_blocks(text: str) -> str:
    """Qwen 3.5 등 thinking 모델의 <think>...</think> 블록을 제거합니다."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def _extract_json(text: str) -> dict:
    # 1) thinking 블록 제거
    cleaned = _strip_think_blocks(text)

    # 2) 코드 펜스 제거
    cleaned = cleaned.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        return json.loads(fence_match.group(1))

    # 3) 중괄호 균형을 맞춰서 가장 바깥 JSON 객체만 추출
    start = cleaned.find("{")
    if start == -1:
        raise ValueError("응답에서 JSON 객체를 찾지 못했습니다.")

    depth = 0
    in_string = False
    escape_next = False
    end = start

    for i in range(start, len(cleaned)):
        ch = cleaned[i]
        if escape_next:
            escape_next = False
            continue
        if ch == "\\":
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i
                break

    if depth != 0:
        raise ValueError("응답에서 완전한 JSON 객체를 찾지 못했습니다 (중괄호 불균형).")

    return json.loads(cleaned[start:end + 1])


_SCHEMA_GUIDE = """
반드시 아래 스키마 형태의 JSON 객체 1개만 출력하세요.
추가 데이터가 필요하면 request_more_data 형식으로 출력하세요.

evidence에는 다음 필수 지표를 반드시 포함하세요:
매출성장률, 영업이익률, ROE, FCF, 부채비율, 연수익률, 연간 MDD, 거래량, 이동평균 대비 비율, 변동성지수.

필수 지표 외 추가 지표는 최대 3개까지만 허용하세요.
각 rationale은 한 문장으로 작성하세요.
데이터 부족 시 value는 null로 두고 rationale에 산출 불가 사유를 쓰세요.

{
  "agent": "finance",
  "company_name": "string",
  "industry_type": "string",
  "summary": "string",
  "key_thesis": ["string", "string"],
  "key_risks": ["string", "string"],
  "evidence": [
    {
      "category": "financial 또는 stock",
      "metric": "string",
      "value": 0,
      "rationale": "string"
    }
  ],
  "warning_note": "string 또는 null"
}
"""


def _invoke_llm(llm: ChatNVIDIA, prompt: str) -> dict:
    """LLM을 호출하고 응답에서 JSON을 추출합니다."""
    result = llm.invoke(f"{prompt}\n\n{_SCHEMA_GUIDE}")
    content = result.content if hasattr(result, "content") else str(result)

    if isinstance(content, list):
        content = "".join(getattr(item, "text", str(item)) for item in content)

    return _extract_json(content)


def analyze_finance(prompt: str, get_extended_data=None) -> Report:
    """재무 분석을 수행합니다.

    Args:
        prompt: 초기 프롬프트 (최근 3개월 + 연도별 요약 + annual_metrics 포함)
        get_extended_data: 추가 데이터 요청 시 호출할 콜백 함수.
            (start_date, end_date) -> (extended_data_list, extended_prompt_str)
            None이면 추가 데이터 요청 기능을 비활성화합니다.
    """
    llm = build_llm()

    data = _invoke_llm(llm, prompt)

    # 에이전트가 추가 데이터를 요청했는지 확인
    if data.get("request_more_data") and get_extended_data is not None:
        start_date = data.get("start_date", "")
        end_date = data.get("end_date", "")
        reason = data.get("reason", "")
        print(f"  [추가 데이터 요청] {reason} ({start_date} ~ {end_date})")

        extended_prompt = get_extended_data(start_date, end_date)
        data = _invoke_llm(llm, extended_prompt)

    return Report.model_validate(data)