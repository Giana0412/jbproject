from __future__ import annotations

import ast
import json
import os
import re
import warnings
from typing import Any

from common.llm_clients import build_gemini_chat_client, is_gemini_provider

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


def _normalize_openai_base_url(base_url: str) -> str:
    """OpenAI-compatible endpoint URL을 정리한다."""
    base_url = (base_url or DEFAULT_NVIDIA_BASE_URL).strip()
    # langchain_openai는 base_url에 /v1이 포함되어도 정상 동작한다.
    return base_url.rstrip("/")


def _build_chat_openai(*, api_key: str, model: str, base_url: str, temperature: float = 0) -> Any:
    """NVIDIA NIM OpenAI-compatible endpoint용 ChatOpenAI 생성."""
    from langchain_openai import ChatOpenAI

    timeout = _safe_int(os.getenv("REQUEST_TIMEOUT"), 60)
    max_tokens = _safe_int(os.getenv("FINANCE_MAX_TOKENS"), 4096)

    kwargs: dict[str, Any] = {
        "model": model,
        "api_key": api_key,
        "base_url": _normalize_openai_base_url(base_url),
        "temperature": temperature,
        "max_tokens": max_tokens,
        "timeout": timeout,
    }

    # 일부 버전에서는 timeout 또는 max_tokens 인자 처리 방식이 다를 수 있어 fallback 처리한다.
    try:
        return ChatOpenAI(**kwargs)
    except TypeError:
        kwargs.pop("timeout", None)
        try:
            return ChatOpenAI(**kwargs)
        except TypeError:
            kwargs.pop("max_tokens", None)
            return ChatOpenAI(**kwargs)


def _build_chat_nvidia_fallback(*, api_key: str, model: str, base_url: str, temperature: float = 0) -> Any:
    """ChatOpenAI 사용이 불가능할 때만 사용하는 fallback."""
    from langchain_nvidia_ai_endpoints import ChatNVIDIA

    kwargs: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "api_key": api_key,
        "top_p": 0.8,
        "max_tokens": _safe_int(os.getenv("FINANCE_MAX_TOKENS"), 4096),
    }

    if base_url:
        kwargs["base_url"] = _normalize_openai_base_url(base_url)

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


def build_llm() -> Any:
    """Finance Agent LLM 생성.

    기본은 NVIDIA/OpenAI-compatible endpoint다.
    단, FINANCE_LLM_PROVIDER 또는 PARALLEL_LLM_PROVIDER가 gemini이면
    Gemini 백업 모델을 사용한다. 이 분기는 5개 하위 에이전트용이며
    Chair/Auditor 모델 라우팅에는 영향을 주지 않는다.
    """
    prefer = _env_first("FINANCE_LLM_PROVIDER", "PARALLEL_LLM_PROVIDER", default="openai_compatible").lower()

    if is_gemini_provider(prefer):
        llm = build_gemini_chat_client(
            agent_name="finance",
            model_env_names=("FINANCE_GEMINI_MODEL",),
            max_tokens_env_names=("FINANCE_MAX_TOKENS",),
            temperature=0,
        )
        print(f"[finance] LLM provider=gemini model={llm.model} timeout={llm.timeout}")
        return llm

    api_key = _env_first(
        "FINANCE_NVIDIA_API_KEY",
        "NVIDIA_PARALLEL_API_KEY",
        "NVIDIA_API_KEY",
        "OPENAI_API_KEY",
        default=NVIDIA_API_KEY,
    )
    if not api_key:
        raise ValueError(
            "Finance LLM API 키가 없습니다. "
            "FINANCE_NVIDIA_API_KEY, NVIDIA_PARALLEL_API_KEY, NVIDIA_API_KEY, OPENAI_API_KEY 중 하나를 확인하세요. "
            "Gemini를 쓰려면 PARALLEL_LLM_PROVIDER=gemini 와 GEMINI_API_KEY를 설정하세요."
        )

    model = _env_first(
        "FINANCE_NVIDIA_MODEL",
        "FINANCE_MODEL",
        "NVIDIA_PARALLEL_MODEL",
        "OPENAI_MODEL",
        default=MODEL_NAME,
    ) or MODEL_NAME

    base_url = _env_first(
        "FINANCE_NVIDIA_BASE_URL",
        "NVIDIA_PARALLEL_BASE_URL",
        "NVIDIA_BASE_URL",
        "OPENAI_BASE_URL",
        default=DEFAULT_NVIDIA_BASE_URL,
    )

    if prefer not in {"nvidia", "chatnvidia"}:
        try:
            llm = _build_chat_openai(
                api_key=api_key,
                model=model,
                base_url=base_url,
                temperature=0,
            )
            print(f"[finance] LLM provider=openai_compatible base_url={_normalize_openai_base_url(base_url)} model={model}")
            return llm
        except Exception as exc:
            print(f"[finance] ChatOpenAI 생성 실패 → ChatNVIDIA fallback 사용: {exc}")

    llm = _build_chat_nvidia_fallback(
        api_key=api_key,
        model=model,
        base_url=base_url,
        temperature=0,
    )
    print(f"[finance] LLM provider=chatnvidia_fallback model={model}")
    return llm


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
        return json.loads(fence_match.group(1))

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


_FINANCIAL_METRIC_HINTS = (
    "매출", "영업", "roe", "fcf", "현금", "부채", "유동", "margin",
    "growth", "debt", "current", "자기자본", "순이익", "자산", "부채비율",
)
_STOCK_METRIC_HINTS = (
    "연수익", "수익률", "mdd", "낙폭", "거래량", "이동평균", "vkospi", "vix",
    "volume", "return", "drawdown", "주가", "종가", "close",
)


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
      "summary": {"summary": "...", "evidence": [...]}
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

    # 2) Python dict 문자열 fallback: {'summary': '...', 'evidence': [...]}
    try:
        obj = ast.literal_eval(text)
        return dict(obj) if isinstance(obj, dict) else {}
    except Exception:
        return {}


def _flatten_finance_payload(data: dict[str, Any]) -> dict[str, Any]:
    """LLM 응답의 중첩 구조를 Report 스키마에 맞게 평탄화한다.

    특히 Gemini가 summary 필드에 다시 summary/evidence/opinion/key_risks를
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
            or nested.get("investment_opinion")
            or nested.get("종합의견")
        )
        if nested_summary and not isinstance(nested_summary, (dict, list)):
            out["summary"] = nested_summary

        # evidence/key_thesis/key_risks 등은 비어 있을 때만 보강
        for nested_name, top_name in (
            ("evidence", "evidence"),
            ("evidences", "evidence"),
            ("근거", "evidence"),
            ("key_thesis", "key_thesis"),
            ("strengths", "key_thesis"),
            ("핵심근거", "key_thesis"),
            ("key_risks", "key_risks"),
            ("risks", "key_risks"),
            ("리스크", "key_risks"),
            ("opinion", "opinion"),
            ("recommendation", "recommendation"),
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
        for key in ("summary", "analysis_summary", "investment_opinion", "종합의견", "opinion", "recommendation"):
            text = nested.get(key)
            if text and not isinstance(text, (dict, list)):
                return _clean_short_text(text, limit)

        # 그래도 문자열 summary가 없으면 핵심 필드만 짧게 조합
        pieces: list[str] = []
        for key in ("company_name", "opinion", "recommendation", "risk_assessment"):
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


def _coerce_numeric_value(value: Any) -> float | int | None:
    """Report evidence value는 단일 숫자만 허용하므로 list/string도 안전하게 숫자로 축약한다."""
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, (list, tuple)):
        # 시계열/연도별 값 배열이면 마지막 숫자를 최신값으로 사용
        for item in reversed(value):
            num = _coerce_numeric_value(item)
            if num is not None:
                return num
        return None
    raw = str(value).strip().replace(",", "")
    if raw in {"", "-", "N/A", "NA", "null", "None", "확인 제한"}:
        return None
    try:
        return float(raw)
    except Exception:
        return None


def _extract_company_name_from_prompt(prompt: str) -> str:
    # prompts.py 본문 안의 [기업명] 다음 줄에서 회사명을 가져온다.
    m = re.search(r"\[기업명\]\s*\n\s*([^\n\r]+)", prompt)
    if m:
        return m.group(1).strip()
    return "확인 제한"


def _infer_evidence_category(metric: Any) -> str:
    text = str(metric or "").strip().lower()
    if any(key in text for key in _STOCK_METRIC_HINTS):
        return "stock"
    if any(key in text for key in _FINANCIAL_METRIC_HINTS):
        return "financial"
    # 스키마상 financial/stock 둘 중 하나가 필수라 모호하면 financial로 둔다.
    return "financial"


def _normalize_evidence_item(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None

    metric = item.get("metric") or item.get("name") or item.get("indicator") or item.get("지표")
    if not metric:
        return None

    category = item.get("category") or item.get("type") or item.get("source_category")
    if str(category).strip() not in {"financial", "stock"}:
        category = _infer_evidence_category(metric)

    value = _coerce_numeric_value(item.get("value", None))
    rationale = (
        item.get("rationale")
        or item.get("reason")
        or item.get("interpretation")
        or item.get("comment")
        or item.get("의견")
        or item.get("description")
        or "제공된 데이터 기준으로 확인한 지표입니다."
    )

    return {
        "category": category,
        "metric": str(metric),
        "value": value,
        "rationale": _clean_short_text(rationale, 400),
    }


def _derive_key_lists(data: dict[str, Any], evidence: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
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

    # prompts.py evidence rationale을 살려서 thesis/risk를 보강한다.
    for ev in evidence:
        metric = str(ev.get("metric") or "")
        value = ev.get("value")
        rationale = _clean_short_text(ev.get("rationale"), 220)
        if not rationale:
            continue
        lower = rationale.lower()
        is_risk = False
        if isinstance(value, (int, float)):
            if any(k in metric.lower() for k in ["영업", "margin", "roe"]) and value < 0:
                is_risk = True
            if any(k in metric.lower() for k in ["부채", "debt"]) and value >= 180:
                is_risk = True
            if any(k in metric.lower() for k in ["mdd", "낙폭"]) and value <= -20:
                is_risk = True
        if any(k in lower for k in ["부담", "위험", "리스크", "취약", "미흡", "하락", "손실"]):
            is_risk = True
        target = key_risks if is_risk else key_thesis
        if rationale not in target:
            target.append(rationale)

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

    evidence_raw = data.get("evidence") or data.get("evidences") or data.get("근거") or []
    evidence = [ev for ev in (_normalize_evidence_item(item) for item in _as_list(evidence_raw)) if ev]

    # LLM이 evidence를 비워도 Report 스키마가 깨지지 않게 최소 항목을 둔다.
    if not evidence:
        evidence = [
            {
                "category": "financial",
                "metric": "provided_data_review",
                "value": None,
                "rationale": "제공된 데이터 기준으로 재무·주가 지표를 검토했으나 구조화된 evidence가 부족합니다.",
            }
        ]

    summary_candidates = [
        data.get("summary"),
        data.get("investment_opinion"),
        data.get("opinion"),
        data.get("final_opinion"),
        data.get("recommendation"),
        data.get("analysis_summary"),
        data.get("종합의견"),
    ]
    summary = next((_summary_text(v, 700) for v in summary_candidates if _summary_text(v, 700)), "제공된 데이터 기준으로 재무·주가 지표를 분석했습니다.")

    # risk_assessment 같은 자유 필드도 summary 뒤에 자연스럽게 보존한다.
    risk_assessment = _clean_short_text(data.get("risk_assessment") or data.get("risk_summary"), 350)
    if risk_assessment and risk_assessment not in summary:
        summary = f"{summary} 리스크 평가: {risk_assessment}"

    key_thesis, key_risks = _derive_key_lists(data, evidence)
    if not key_thesis:
        key_thesis = [ev["rationale"] for ev in evidence[:3] if ev.get("rationale")]
    if not key_risks:
        key_risks = [ev["rationale"] for ev in evidence if any(k in ev.get("rationale", "") for k in ["위험", "리스크", "부담", "미흡", "취약"])]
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
        "evidence": evidence,
        "warning_note": warning_note,
    }


_PROMPT_JSON_GUARD = """

[최종 JSON 출력 재확인]
- 위 prompts.py의 작성 규칙을 최우선으로 따른다.
- 최종 출력은 JSON 객체 1개만 출력한다.
- 설명문, 마크다운, 코드펜스, <think>, <tool_call> 블록은 출력하지 않는다.
- evidence에는 prompts.py가 지정한 필수 지표를 최대한 모두 포함한다.
- 데이터로 산출할 수 없는 필수 지표는 value=null로 두고 rationale에 산출 불가 사유를 쓴다.
"""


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


def _invoke_llm(llm: Any, prompt: str) -> dict[str, Any]:
    """LLM을 호출하고 응답에서 JSON을 추출합니다."""
    result = llm.invoke(f"{prompt}{_PROMPT_JSON_GUARD}")
    content = getattr(result, "content", result)
    content_text = _normalize_content(content)

    if not content_text.strip():
        raise ValueError("LLM 응답이 비어 있습니다.")

    return _extract_json(content_text)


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
