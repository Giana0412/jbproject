from __future__ import annotations

import ast
import json
import os
import re
import warnings
from typing import Any

from common.llm_clients import build_gemini_chat_client

from .config import MODEL_NAME, NVIDIA_API_KEY
from .schemas import Report

warnings.filterwarnings(
    "ignore",
    message=r"Found .* in available_models, but type is unknown.*",
    category=UserWarning,
)

DEFAULT_NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"


def _env_first(*names: str, default: str = "") -> str:
    """환경변수를 우선순위대로 읽는다."""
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


def _normalize_nvidia_base_url(base_url: str) -> str:
    """NVIDIA endpoint URL을 정리한다."""
    base_url = (base_url or DEFAULT_NVIDIA_BASE_URL).strip()
    return base_url.rstrip("/")


def _build_chat_nvidia(*, api_key: str, model: str, base_url: str, temperature: float = 0) -> Any:
    """Qwen 3.5 fallback용 ChatNVIDIA client 생성."""
    from langchain_nvidia_ai_endpoints import ChatNVIDIA

    kwargs: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "api_key": api_key,
        "top_p": 0.8,
        "max_tokens": _safe_int(os.getenv("FINANCE_MAX_TOKENS"), 4096),
    }

    if base_url:
        kwargs["base_url"] = _normalize_nvidia_base_url(base_url)

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message=r"Found .* in available_models, but type is unknown.*",
            category=UserWarning,
        )
        try:
            return ChatNVIDIA(**kwargs)
        except TypeError:
            # 일부 버전에서는 base_url 인자를 받지 못할 수 있다.
            kwargs.pop("base_url", None)
            return ChatNVIDIA(**kwargs)


def _build_gemini_primary() -> Any:
    """Build the primary Gemini 2.5 Flash Lite client."""
    llm = build_gemini_chat_client(
        agent_name="finance",
        model_env_names=("FINANCE_GEMINI_MODEL",),
        max_tokens_env_names=("FINANCE_MAX_TOKENS",),
        temperature=0,
    )
    print(f"[finance] LLM provider=gemini model={llm.model} timeout={llm.timeout}")
    return llm


def _build_qwen_fallback() -> Any:
    """Build the Qwen 3.5 fallback through NVIDIA."""
    api_key = _env_first(
        "FINANCE_NVIDIA_API_KEY",
        "NVIDIA_PARALLEL_API_KEY",
        "NVIDIA_API_KEY",
        default=NVIDIA_API_KEY,
    )
    if not api_key:
        raise ValueError(
            "Finance LLM API 키가 없습니다. "
            "FINANCE_NVIDIA_API_KEY, NVIDIA_PARALLEL_API_KEY, NVIDIA_API_KEY 중 하나를 확인하세요. "
            "Gemini 기본 호출은 GEMINI_API_KEY 또는 FINANCE_GEMINI_API_KEY를 확인하세요."
        )

    model = _env_first(
        "FINANCE_NVIDIA_MODEL",
        "FINANCE_MODEL",
        "NVIDIA_PARALLEL_MODEL",
        default=MODEL_NAME,
    ) or MODEL_NAME

    base_url = _env_first(
        "FINANCE_NVIDIA_BASE_URL",
        "NVIDIA_PARALLEL_BASE_URL",
        "NVIDIA_BASE_URL",
        default=DEFAULT_NVIDIA_BASE_URL,
    )

    llm = _build_chat_nvidia(
        api_key=api_key,
        model=model,
        base_url=base_url,
        temperature=0,
    )
    print(f"[finance] LLM provider=chatnvidia base_url={_normalize_nvidia_base_url(base_url)} model={model}")
    return llm


class _GeminiThenQwenLLM:
    """LangChain-style wrapper: Gemini first, Qwen 3.5 after the first error.

    FINANCE_LLM_PROVIDER/PARALLEL_LLM_PROVIDER are intentionally not used for
    Finance now; this agent should try gemini-2.5-flash-lite first and only
    move to qwen/qwen3.5-122b-a10b when Gemini construction or invocation fails.
    """

    def __init__(self) -> None:
        self._primary: Any | None = None
        self._fallback: Any | None = None
        self._using_fallback = False

    def _primary_llm(self) -> Any:
        if self._primary is None:
            self._primary = _build_gemini_primary()
        return self._primary

    def _fallback_llm(self) -> Any:
        if self._fallback is None:
            self._fallback = _build_qwen_fallback()
        return self._fallback

    def invoke(self, prompt: Any) -> Any:
        if self._using_fallback:
            return self._fallback_llm().invoke(prompt)

        try:
            return self._primary_llm().invoke(prompt)
        except Exception as exc:
            print(f"[finance] Gemini 호출 실패 → Qwen 3.5 fallback 사용: {exc}")
            self._using_fallback = True
            return self._fallback_llm().invoke(prompt)

    def invoke_fallback(self, prompt: Any, reason: Exception) -> Any:
        if self._using_fallback:
            raise reason
        print(f"[finance] Gemini 응답 처리 실패 → Qwen 3.5 fallback 사용: {reason}")
        self._using_fallback = True
        return self._fallback_llm().invoke(prompt)


def build_llm() -> Any:
    """Finance Agent LLM 생성: Gemini 2.5 Flash Lite 우선, 오류 시 Qwen 3.5 fallback."""
    return _GeminiThenQwenLLM()


def _strip_think_blocks(text: str) -> str:
    """Qwen 3.5 등 thinking 모델의 <think>...</think> 블록을 제거합니다."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def _extract_json(text: str) -> dict[str, Any]:
    """LLM 응답에서 JSON 객체 1개를 안전하게 추출한다."""
    cleaned = _strip_think_blocks(text)
    cleaned = cleaned.strip()

    # 1) ```json ... ``` 코드 펜스 안 JSON 우선 추출
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        try:
            return json.loads(fence_match.group(1))
        except json.JSONDecodeError:
            pass

    # 2) 가장 바깥 중괄호 JSON 객체 추출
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

    return json.loads(cleaned[start : end + 1])


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    return [value]


def _clean_short_text(value: Any, limit: int = 500) -> str:
    text = str(value or "").replace("\n", " ").strip()
    text = re.sub(r"\s+", " ", text)
    if len(text) > limit:
        return text[: limit - 1].rstrip() + "…"
    return text


def _coerce_mapping(value: Any) -> dict[str, Any]:
    """dict 또는 dict처럼 보이는 문자열을 안전하게 dict로 변환한다.

    Gemini/일부 LLM이 다음처럼 summary 필드 안에 다시 dict를 넣는 경우가 있다.
    {
      "summary": {"summary": "...", "key_risks": [...]}
    }

    이 상태를 그대로 str() 처리하면 terminal/Chair View에서
    "{'summary': ... '영…"처럼 잘린 dict 문자열이 summary에 들어간다.
    """
    if isinstance(value, dict):
        return dict(value)
    if not isinstance(value, str):
        return {}

    text = value.strip()
    if not (text.startswith("{") and text.endswith("}")):
        return {}

    # 1) 정상 JSON 우선
    try:
        obj = json.loads(text)
        return dict(obj) if isinstance(obj, dict) else {}
    except Exception:
        pass

    # 2) Python dict 문자열 fallback: {'summary': '...', 'key_risks': [...]}
    try:
        obj = ast.literal_eval(text)
        return dict(obj) if isinstance(obj, dict) else {}
    except Exception:
        return {}


def _flatten_finance_payload(data: dict[str, Any]) -> dict[str, Any]:
    """LLM 응답의 중첩 구조를 Report 스키마에 맞게 평탄화한다.

    특히 Gemini가 summary 필드에 다시 summary/key_thesis/key_risks를
    넣어 반환하는 경우를 처리한다. 기존 NVIDIA/OpenAI-compatible 응답에는
    영향을 주지 않는다.
    """
    if not isinstance(data, dict):
        return {}

    out = dict(data)

    # summary/result/analysis 계열 안에 실제 payload가 들어간 경우를 모두 흡수
    nested_keys = (
        "summary",
        "result",
        "analysis",
        "finance_analysis",
        "financial_analysis",
        "재무분석",
        "분석결과",
    )

    for key in nested_keys:
        nested = _coerce_mapping(out.get(key))
        if not nested:
            continue

        # nested.summary는 top-level summary 문자열로 승격
        nested_summary = (
            nested.get("summary")
            or nested.get("analysis_summary")
            or nested.get("종합의견")
        )
        if nested_summary and not isinstance(nested_summary, (dict, list)):
            out["summary"] = nested_summary

        # key_thesis/key_risks 등은 비어 있을 때만 보강
        for nested_name, top_name in (
            ("key_thesis", "key_thesis"),
            ("strengths", "key_thesis"),
            ("핵심근거", "key_thesis"),
            ("key_risks", "key_risks"),
            ("risks", "key_risks"),
            ("리스크", "key_risks"),
            ("warning_note", "warning_note"),
        ):
            value = nested.get(nested_name)
            if value is not None and not out.get(top_name):
                out[top_name] = value

    return out


def _summary_text(value: Any, limit: int = 700) -> str:
    """summary 후보를 사람이 읽을 수 있는 한 문장/문단 문자열로 정리한다."""
    nested = _coerce_mapping(value)
    if nested:
        for key in ("summary", "analysis_summary", "종합의견"):
            text = nested.get(key)
            if text and not isinstance(text, (dict, list)):
                return _clean_short_text(text, limit)

        # 그래도 문자열 summary가 없으면 핵심 필드만 짧게 조합
        pieces: list[str] = []
        for key in ("company_name", "risk_assessment"):
            text = nested.get(key)
            if text and not isinstance(text, (dict, list)):
                pieces.append(str(text))
        if pieces:
            return _clean_short_text(" / ".join(pieces), limit)
        return ""

    if isinstance(value, list):
        parts = [_summary_text(v, limit=limit) for v in value]
        return _clean_short_text(" ".join([p for p in parts if p]), limit)

    return _clean_short_text(value, limit)


def _extract_company_name_from_prompt(prompt: str) -> str:
    # prompts.py 본문 안의 [기업명] 다음 줄에서 회사명을 가져온다.
    m = re.search(r"\[기업명\]\s*\n\s*([^\n\r]+)", prompt)
    if m:
        return m.group(1).strip()
    return "확인 제한"


def _derive_key_lists(data: dict[str, Any]) -> tuple[list[str], list[str]]:
    key_thesis = [
        _clean_short_text(v, 260)
        for v in _as_list(data.get("key_thesis") or data.get("strengths") or data.get("positive_factors"))
        if _clean_short_text(v, 260)
    ]
    key_risks = [
        _clean_short_text(v, 260)
        for v in _as_list(data.get("key_risks") or data.get("risk_factors") or data.get("risks"))
        if _clean_short_text(v, 260)
    ]

    return key_thesis[:8], key_risks[:8]


def _normalize_report_payload(data: dict[str, Any], prompt: str) -> dict[str, Any]:
    data = _flatten_finance_payload(data)

    company_name = (
        data.get("company_name")
        or data.get("company")
        or data.get("기업명")
        or _extract_company_name_from_prompt(prompt)
    )
    industry_type = data.get("industry_type") or data.get("industry") or "deeptech_semiconductor"

    summary_candidates = [
        data.get("summary"),
        data.get("analysis_summary"),
        data.get("investment_summary"),
        data.get("report_summary"),
        data.get("종합의견"),
        data.get("요약"),
    ]
    summary = next((_summary_text(v, 700) for v in summary_candidates if _summary_text(v, 700)), "제공된 데이터 기준으로 재무·주가 지표를 분석했습니다.")

    # risk_assessment 같은 자유 필드도 summary 뒤에 자연스럽게 보존한다.
    risk_assessment = _clean_short_text(data.get("risk_assessment") or data.get("risk_summary"), 350)
    if risk_assessment and risk_assessment not in summary:
        summary = f"{summary} 리스크 평가: {risk_assessment}"

    key_thesis, key_risks = _derive_key_lists(data)
    if not key_risks:
        key_risks = ["수익성, 레버리지, 주가 변동성은 함께 확인해야 합니다."]

    warning_note = data.get("warning_note")
    if warning_note is not None:
        warning_note = _clean_short_text(warning_note, 300) or None

    return {
        "agent": "finance",
        "company_name": str(company_name),
        "industry_type": str(industry_type),
        "summary": summary,
        "key_thesis": key_thesis[:8],
        "key_risks": key_risks[:8],
        "warning_note": warning_note,
    }


_PROMPT_JSON_GUARD = """

[최종 JSON 출력 재확인]
- 위 prompts.py의 작성 규칙을 최우선으로 따른다.
- 최종 출력은 JSON 객체 1개만 출력한다.
- 설명문, 마크다운, 코드펜스, <think>, <tool_call> 블록은 출력하지 않는다.
- key_thesis와 key_risks에는 prompts.py가 지정한 필수 지표를 최대한 반영한다.
- 데이터로 산출할 수 없는 필수 지표는 확인 필요 항목으로만 보수적으로 언급한다.
"""

_SCHEMA_GUIDE = """

[최종 출력 스키마 - 반드시 준수]
반드시 아래 스키마 형태의 JSON 객체 1개만 출력하세요.
JSON 바깥의 설명문은 출력하지 마세요.
필드명은 영문 snake_case 그대로 사용하고, 누락하지 마세요.

{
  "agent": "finance",
  "company_name": "string",
  "industry_type": "string",
  "summary": "string",
  "key_thesis": ["string", "string"],
  "key_risks": ["string", "string"],
  "warning_note": "string 또는 null"
}

[summary/key_thesis 작성 고정 규칙]
- summary는 3~4문장 이내의 기관 리포트 톤으로 작성한다.
- key_thesis는 최소 4개, 최대 8개 작성한다.
- key_risks는 최소 3개, 최대 8개 작성한다.
- key_thesis와 key_risks는 반드시 제공 데이터의 연도, 수치, 방향성을 포함한다.
"""

_FEW_SHOT_REPORT_STYLE = """

[출력 스타일 예시 - 형식과 밀도만 참고, 회사명/수치/문장은 현재 입력 데이터로 새로 작성]
{
  "agent": "finance",
  "company_name": "예시회사",
  "industry_type": "deeptech_semiconductor",
  "summary": "예시회사는 최근 연도 매출이 두 자릿수 성장으로 전환되며 감소세가 멈췄으나, 영업이익률과 ROE는 여전히 음수여서 수익성 회복 확인이 필요하다. 자유현금흐름은 3년 연속 양의 값을 유지해 현금 창출 능력은 남아 있으나, 부채비율이 높은 수준이어서 재무 건전성 부담은 지속된다. 주가는 연초 대비 큰 폭으로 반등했지만 연간 MDD와 최근 급락 구간이 확인되어 변동성 리스크가 크다.",
  "key_thesis": [
    "최근 연도 매출성장률이 양수로 전환되며 이전 역성장에서 벗어나는 흐름을 보였다.",
    "자유현금흐름은 복수 연도에 걸쳐 양의 값을 유지해 현금 창출 능력이 확인된다.",
    "연수익률은 전년도 부진 이후 큰 폭으로 반등하며 주가 모멘텀이 개선됐다.",
    "유동비율은 전년 대비 개선되었으나 100% 미만이면 단기 유동성 점검이 필요하다."
  ],
  "key_risks": [
    "영업이익률이 음수로 남아 있어 본업 수익성 회복 여부가 핵심 변수다.",
    "ROE가 음수이면 자본 대비 수익성이 아직 정상화되지 않았다는 점을 확인해야 한다.",
    "부채비율이 높은 수준이면 재무 레버리지 부담이 투자 판단의 주요 리스크다.",
    "연간 MDD가 큰 폭이면 주가 변동성에 따른 손실 가능성을 함께 고려해야 한다."
  ],
  "warning_note": null
}
"""


def _build_llm_prompt(prompt: str) -> str:
    """Finance LLM에 스키마와 few-shot 스타일 가이드를 항상 함께 전달한다."""
    return f"{prompt}{_PROMPT_JSON_GUARD}{_SCHEMA_GUIDE}{_FEW_SHOT_REPORT_STYLE}"


def _normalize_content(content: Any) -> str:
    """LangChain response content를 문자열로 정규화한다."""
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                parts.append(str(item.get("text") or item.get("content") or item))
            elif hasattr(item, "text"):
                parts.append(str(item.text))
            else:
                parts.append(str(item))
        return "".join(parts).strip()

    return str(content).strip()


def _parse_llm_result(result: Any) -> dict[str, Any]:
    content = getattr(result, "content", result)
    content_text = _normalize_content(content)

    if not content_text.strip():
        raise ValueError("LLM 응답이 비어 있습니다.")

    return _extract_json(content_text)


def _invoke_llm(llm: Any, prompt: str) -> dict[str, Any]:
    """LLM을 호출하고 응답에서 JSON을 추출합니다."""
    llm_prompt = _build_llm_prompt(prompt)
    try:
        return _parse_llm_result(llm.invoke(llm_prompt))
    except Exception as exc:
        invoke_fallback = getattr(llm, "invoke_fallback", None)
        if callable(invoke_fallback):
            return _parse_llm_result(invoke_fallback(llm_prompt, exc))
        raise


def analyze_finance(prompt: str, get_extended_data=None) -> Report:
    """재무 분석을 수행합니다.

    Args:
        prompt: 초기 프롬프트.
        get_extended_data: 추가 데이터 요청 시 호출할 콜백 함수.
            (start_date, end_date) -> extended_prompt_str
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

    normalized = _normalize_report_payload(data, prompt)
    return Report.model_validate(normalized)
