from __future__ import annotations

import ast
import json
import os
import re
import warnings
from typing import Any

try:
    from common.llm_clients import build_gemini_chat_client
except Exception:  # pragma: no cover - current lightweight tree may not include common.llm_clients
    build_gemini_chat_client = None  # type: ignore[assignment]

from .config import FINANCE_LLM_PROVIDER, GEMINI_MODEL_NAME, MODEL_NAME, NVIDIA_API_KEY
from .schemas import Report

try:
    from .prompts import build_llm_prompt as _prompt_build_llm_prompt
except Exception:  # pragma: no cover - prompt fallback
    _prompt_build_llm_prompt = None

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


def _env_first_name(*names: str) -> str:
    """Return the env var name that will be used, without exposing its value."""
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return name
    return "<missing>"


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



def _safe_error_message(exc: Exception, *, limit: int = 180) -> str:
    """Return a short, key-safe error message for logs."""

    raw = str(exc or "").strip()
    raw = re.sub(r"AIza[0-9A-Za-z_\-]+", "***KEY***", raw)
    raw = re.sub(r"Bearer\s+[0-9A-Za-z._\-]+", "Bearer ***", raw, flags=re.IGNORECASE)
    raw = re.sub(r"api[_-]?key[=:]\s*[0-9A-Za-z._\-]+", "api_key=***", raw, flags=re.IGNORECASE)
    raw = raw.replace("\r", " ").replace("\n", " ")
    if len(raw) > limit:
        raw = raw[:limit].rstrip() + "..."
    return raw or exc.__class__.__name__


class _SimpleLLMResult:
    def __init__(self, content: str) -> None:
        self.content = content


class _OpenAICompatibleChatClient:
    """Minimal OpenAI-compatible chat client with explicit timeout control.

    This is used for the NVIDIA fallback route to avoid long LangChain/ChatNVIDIA
    retries hanging the Chair pipeline when Gemini fails.
    """

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        timeout: int = 60,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model = (model or MODEL_NAME).strip()
        self.base_url = _normalize_nvidia_base_url(base_url or DEFAULT_NVIDIA_BASE_URL)
        self.temperature = float(temperature)
        self.max_tokens = int(max_tokens)
        self.timeout = int(timeout)
        if not self.api_key:
            raise ValueError("NVIDIA-compatible fallback API key is missing.")

    def _endpoint(self) -> str:
        base = self.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return base + "/chat/completions"

    @staticmethod
    def _prompt_to_text(prompt: Any) -> str:
        if isinstance(prompt, str):
            return prompt
        if hasattr(prompt, "to_string"):
            return str(prompt.to_string())
        if hasattr(prompt, "content"):
            return str(getattr(prompt, "content"))
        return str(prompt)

    def invoke(self, prompt: Any) -> _SimpleLLMResult:
        import requests

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": self._prompt_to_text(prompt)}],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        resp = requests.post(self._endpoint(), headers=headers, json=payload, timeout=self.timeout)
        if resp.status_code >= 400:
            raise RuntimeError(f"NVIDIA-compatible API status={resp.status_code} reason={resp.reason}")
        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("NVIDIA-compatible API returned no choices.")
        message = choices[0].get("message") or {}
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(
                str(part.get("text", "")) if isinstance(part, dict) else str(part)
                for part in content
            )
        content = str(content or "").strip()
        if not content:
            raise RuntimeError("NVIDIA-compatible API returned empty content.")
        return _SimpleLLMResult(content=content)


def _build_gemini_primary() -> Any:
    """Build Finance Gemini client from PARALLEL/GEMINI env variables.

    Default route:
      PARALLEL_LLM_PROVIDER=gemini
      GEMINI_PARALLEL_API_KEY or GEMINI_API_KEY
      GEMINI_PARALLEL_MODEL
      GEMINI_PARALLEL_MAX_TOKENS
      GEMINI_TEMPERATURE
      GEMINI_TIMEOUT
    """

    if build_gemini_chat_client is None:
        raise RuntimeError("common.llm_clients is unavailable in this checkout; add src/common/llm_clients.py or check PYTHONPATH=src.")

    llm = build_gemini_chat_client(
        agent_name="finance",
        api_key_env_names=("GEMINI_PARALLEL_API_KEY", "FINANCE_GEMINI_API_KEY", "GEMINI_API_KEY"),
        model_env_names=("FINANCE_GEMINI_MODEL", "GEMINI_PARALLEL_MODEL"),
        max_tokens_env_names=("FINANCE_GEMINI_MAX_TOKENS", "GEMINI_PARALLEL_MAX_TOKENS", "FINANCE_MAX_TOKENS"),
        temperature=float(_env_first("FINANCE_GEMINI_TEMPERATURE", "GEMINI_TEMPERATURE", default="0") or 0),
    )
    source = _env_first_name("GEMINI_PARALLEL_API_KEY", "FINANCE_GEMINI_API_KEY", "GEMINI_API_KEY")
    endpoint_mode = getattr(llm, "endpoint_mode", "gemini")
    print(f"[finance] LLM provider=gemini source={source} model={llm.model} endpoint_mode={endpoint_mode} base_url={llm.base_url} timeout={llm.timeout}")
    return llm


def _build_nvidia_fallback() -> Any:
    """Build NVIDIA-compatible fallback.

    The fallback is used when Gemini fails.  It reads explicit finance/NVIDIA
    variables first, then CHAIR_LLM_* and DART_LLM_* because many local .env files
    keep the NVIDIA-compatible route under those shared names.
    """

    api_key = _env_first(
        "FINANCE_NVIDIA_API_KEY",
        "NVIDIA_PARALLEL_API_KEY",
        "NVIDIA_API_KEY",
        "CHAIR_LLM_API_KEY",
        "DART_LLM_API_KEY",
        default=NVIDIA_API_KEY,
    )
    if not api_key:
        raise ValueError(
            "NVIDIA-compatible fallback key is missing. "
            "Set FINANCE_NVIDIA_API_KEY/NVIDIA_PARALLEL_API_KEY/NVIDIA_API_KEY, "
            "or provide CHAIR_LLM_API_KEY/DART_LLM_API_KEY."
        )

    model = _env_first(
        "FINANCE_NVIDIA_MODEL",
        "NVIDIA_PARALLEL_MODEL",
        "NVIDIA_MODEL",
        "CHAIR_LLM_MODEL",
        "DART_LLM_MODEL",
        default=MODEL_NAME,
    ) or MODEL_NAME

    base_url = _env_first(
        "FINANCE_NVIDIA_BASE_URL",
        "NVIDIA_PARALLEL_BASE_URL",
        "NVIDIA_BASE_URL",
        "CHAIR_LLM_BASE_URL",
        "DART_LLM_BASE_URL",
        default=DEFAULT_NVIDIA_BASE_URL,
    )

    timeout = _safe_int(
        _env_first("FINANCE_NVIDIA_TIMEOUT", "NVIDIA_TIMEOUT", "REQUEST_TIMEOUT", default="60"),
        60,
    )
    max_tokens = _safe_int(
        _env_first("FINANCE_NVIDIA_MAX_TOKENS", "NVIDIA_PARALLEL_MAX_TOKENS", "FINANCE_MAX_TOKENS", default="4096"),
        4096,
    )

    print(f"[finance] LLM fallback provider=nvidia-compatible model={model} timeout={timeout}")
    return _OpenAICompatibleChatClient(
        api_key=api_key,
        model=model,
        base_url=base_url,
        temperature=0,
        max_tokens=max_tokens,
        timeout=timeout,
    )


class _GeminiOnlyFinanceLLM:
    """Finance LLM wrapper that uses Gemini only.

    Previous code automatically switched to NVIDIA-compatible models when Gemini
    returned a temporary error.  That made logs and results confusing because a
    Gemini-capacity issue suddenly produced Qwen/DeepSeek output.  The default
    route is now Gemini-only.  NVIDIA is used only when the user explicitly sets
    FINANCE_LLM_PROVIDER=nvidia or PARALLEL_LLM_PROVIDER=nvidia.
    """

    def __init__(self) -> None:
        self._primary: Any | None = None

    def _primary_llm(self) -> Any:
        if self._primary is None:
            self._primary = _build_gemini_primary()
        return self._primary

    def invoke(self, prompt: Any) -> Any:
        try:
            return self._primary_llm().invoke(prompt)
        except Exception as exc:
            raise RuntimeError(
                "Finance Gemini LLM failed. "
                "Check GEMINI_PARALLEL_API_KEY/GEMINI_API_KEY, GEMINI_PARALLEL_MODEL, GEMINI_TIMEOUT, and network access. "
                f"reason={_safe_error_message(exc)}"
            ) from exc


def _provider_is_nvidia(provider: str | None) -> bool:
    value = str(provider or "").strip().lower()
    return value in {
        "nvidia",
        "nvidia-compatible",
        "nvidia_compatible",
        "openai-compatible",
        "openai_compatible",
        "qwen",
        "deepseek",
    }


def build_llm() -> Any:
    """Finance Agent LLM 생성.

    Default:
        PARALLEL_LLM_PROVIDER=gemini
        GEMINI_PARALLEL_API_KEY / GEMINI_API_KEY
        GEMINI_PARALLEL_MODEL

    Manual fallback/switch:
        FINANCE_LLM_PROVIDER=nvidia 또는 PARALLEL_LLM_PROVIDER=nvidia 를 명시했을 때만
        NVIDIA-compatible route를 사용한다. Gemini 오류만으로 자동 fallback하지 않는다.
    """

    provider = _env_first("FINANCE_LLM_PROVIDER", "PARALLEL_LLM_PROVIDER", default=FINANCE_LLM_PROVIDER or "gemini")
    if _provider_is_nvidia(provider):
        print("[finance] LLM provider=nvidia-compatible selected by env; Gemini route is not used.")
        return _build_nvidia_fallback()

    if str(provider or "").strip().lower() not in {"", "gemini", "google", "google_gemini", "google-gemini"}:
        print(f"[finance] unknown LLM provider={provider!r}; using Gemini route by default.")

    return _GeminiOnlyFinanceLLM()



def _strip_think_blocks(text: str) -> str:
    """Qwen 3.5 등 thinking 모델의 <think>...</think> 블록을 제거합니다."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def _strip_code_fence(text: str) -> str:
    """Remove markdown fences while preserving the JSON-like body."""
    cleaned = str(text or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        return fence.group(1).strip()
    return cleaned.replace("```json", "").replace("```", "").strip()


def _candidate_json_text(text: str) -> str:
    """Return the largest JSON-object-looking substring from an LLM response."""
    cleaned = _strip_code_fence(_strip_think_blocks(text)).strip()
    start = cleaned.find("{")
    if start == -1:
        raise ValueError("응답에서 JSON 객체를 찾지 못했습니다.")

    depth = 0
    in_string = False
    escape_next = False
    last_balanced_end: int | None = None
    max_depth = 0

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
            max_depth = max(max_depth, depth)
        elif ch == "}":
            depth -= 1
            if depth == 0:
                last_balanced_end = i
                break
            if depth < 0:
                break

    if last_balanced_end is not None:
        return cleaned[start : last_balanced_end + 1]

    # Gemini가 max token 또는 safety/transport 이슈로 마지막 중괄호를 누락하는 경우가 있다.
    # 이 경우 전체 후보를 반환하고, 아래 _repair_json_text에서 보수적으로 닫는다.
    if max_depth > 0:
        return cleaned[start:].strip()

    raise ValueError("응답에서 완전한 JSON 객체를 찾지 못했습니다.")


def _remove_trailing_commas(text: str) -> str:
    prev = None
    out = text
    while out != prev:
        prev = out
        out = re.sub(r",\s*([}\]])", r"\1", out)
    return out


def _repair_json_text(text: str) -> str:
    """Best-effort repair for common LLM JSON truncation/malformed cases.

    Scope is intentionally narrow and audit-safe:
    - remove markdown fences / trailing prose
    - remove trailing commas
    - close an unclosed string
    - append missing ] and } based on bracket stack
    It does NOT invent field values.
    """
    candidate = _candidate_json_text(text)
    candidate = _remove_trailing_commas(candidate.strip())

    stack: list[str] = []
    in_string = False
    escape_next = False

    for ch in candidate:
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
        if ch in "[{":
            stack.append(ch)
        elif ch in "]}":
            if stack and ((stack[-1] == "[" and ch == "]") or (stack[-1] == "{" and ch == "}")):
                stack.pop()

    repaired = candidate.rstrip()

    # 잘린 문자열은 빈 문자열로 닫아 JSON 구조만 살린다. 값은 원문 일부를 유지한다.
    if in_string:
        repaired += '"'

    # 마지막 token이 key 또는 콜론에서 끝났다면 null을 넣어 구조를 보존한다.
    tail = repaired.rstrip()
    if tail.endswith(":"):
        repaired += " null"
    elif tail.endswith(","):
        repaired = repaired.rstrip().rstrip(",")

    while stack:
        opener = stack.pop()
        repaired += "]" if opener == "[" else "}"

    repaired = _remove_trailing_commas(repaired)
    return repaired


def _json_loads_lenient(text: str) -> dict[str, Any]:
    """Parse JSON using strict mode first, then narrow best-effort repair."""
    candidate = _candidate_json_text(text)
    try:
        obj = json.loads(candidate)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass

    repaired = _repair_json_text(text)
    try:
        obj = json.loads(repaired)
        if isinstance(obj, dict):
            return obj
    except Exception as exc:
        # Some models accidentally return Python-literal style dicts.
        try:
            obj = ast.literal_eval(repaired)
            if isinstance(obj, dict):
                return obj
        except Exception:
            raise ValueError(f"응답 JSON 파싱/보정 실패: {_safe_error_message(exc, limit=220)}") from exc

    raise ValueError("응답에서 JSON 객체 dict를 찾지 못했습니다.")


def _extract_json(text: str) -> dict[str, Any]:
    """LLM 응답에서 JSON 객체 1개를 안전하게 추출한다."""
    return _json_loads_lenient(text)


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
        for v in _as_list(data.get("key_thesis") or data.get("key_findings") or data.get("strengths") or data.get("positive_factors"))
        if _clean_short_text(v, 260)
    ]
    key_risks = [
        _clean_short_text(v, 260)
        for v in _as_list(data.get("key_risks") or data.get("risk_factors") or data.get("risks"))
        if _clean_short_text(v, 260)
    ]

    return key_thesis[:8], key_risks[:8]




_DOMAIN_LABEL_ALIASES: dict[str, str] = {
    "positive": "positive",
    "pos": "positive",
    "긍정": "positive",
    "양호": "positive",
    "우수": "positive",
    "neutral": "neutral",
    "neu": "neutral",
    "중립": "neutral",
    "보통": "neutral",
    "caution": "caution",
    "cautious": "caution",
    "주의": "caution",
    "경계": "caution",
    "critical": "critical",
    "crit": "critical",
    "위험": "critical",
    "부정": "critical",
    "insufficient": "insufficient",
    "unknown": "insufficient",
    "n/a": "insufficient",
    "na": "insufficient",
    "부족": "insufficient",
}

_DOMAIN_SIGNAL_BY_LABEL: dict[str, float] = {
    "positive": 0.75,
    "neutral": 0.50,
    "caution": 0.30,
    "critical": 0.15,
    "insufficient": 0.0,
}


def _normalize_domain_label(value: Any) -> str | None:
    """Normalize LLM domain_label variants into the allowed finance label set."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    key = text.lower().replace("_", "-").replace(" ", "")
    key = key.replace("-", "")
    # Keep exact English labels first.
    if key in _DOMAIN_LABEL_ALIASES:
        return _DOMAIN_LABEL_ALIASES[key]
    for needle, label in _DOMAIN_LABEL_ALIASES.items():
        if needle and needle in key:
            return label
    return None


def _normalize_domain_signal(value: Any, label: str | None = None) -> float | None:
    """Coerce noisy LLM domain_signal values into an optional float.

    Gemini occasionally returns strings such as "Positive" in the numeric
    domain_signal field.  That should not abort the 0→3 pipeline.  Numeric
    strings are parsed and clamped to 0~1.  Label-like strings are mapped to a
    conservative default.  Unreadable values become None, which is allowed by
    the Report schema and the deterministic CSV packet builder later replaces
    with evidence-grounded finance scores.
    """
    if value is None or isinstance(value, bool):
        return _DOMAIN_SIGNAL_BY_LABEL.get(label) if label else None
    if isinstance(value, (int, float)):
        try:
            v = float(value)
            if math.isnan(v) or math.isinf(v):
                return _DOMAIN_SIGNAL_BY_LABEL.get(label) if label else None
            # Finance prompt domain_signal is 0~1.  If a model returns a percent,
            # handle it conservatively.
            if v > 1.0 and v <= 100.0:
                v = v / 100.0
            return round(max(0.0, min(1.0, v)), 4)
        except Exception:
            return _DOMAIN_SIGNAL_BY_LABEL.get(label) if label else None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null", "n/a", "na"}:
        return _DOMAIN_SIGNAL_BY_LABEL.get(label) if label else None
    number_candidate = text.replace(",", "").replace("%", "").strip()
    try:
        v = float(number_candidate)
        if v > 1.0 and v <= 100.0:
            v = v / 100.0
        return round(max(0.0, min(1.0, v)), 4)
    except Exception:
        pass
    label_from_signal = _normalize_domain_label(text)
    if label_from_signal:
        return _DOMAIN_SIGNAL_BY_LABEL.get(label_from_signal)
    return _DOMAIN_SIGNAL_BY_LABEL.get(label) if label else None


def _normalize_report_payload(data: dict[str, Any], prompt: str) -> dict[str, Any]:
    data = _flatten_finance_payload(data)

    company_obj = data.get("company")
    company_name_from_obj = ""
    if isinstance(company_obj, dict):
        company_name_from_obj = str(company_obj.get("name") or "").strip()

    company_name = (
        data.get("company_name")
        or company_name_from_obj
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

    company_payload = data.get("company") if isinstance(data.get("company"), dict) else None
    domain_label = _normalize_domain_label(data.get("domain_label"))
    domain_signal = _normalize_domain_signal(data.get("domain_signal"), domain_label)
    return {
        "agent": "finance",
        "company_name": str(company_name),
        "industry_type": str(industry_type),
        "summary": summary,
        "key_thesis": key_thesis[:8],
        "key_risks": key_risks[:8],
        "warning_note": warning_note,
        "company": company_payload,
        "as_of": data.get("as_of"),
        "domain_label": domain_label,
        "domain_signal": domain_signal,
        "metric_snapshots": _as_list(data.get("metric_snapshots")),
        "key_findings": _as_list(data.get("key_findings")),
        "condition_candidates": _as_list(data.get("condition_candidates")),
        "required_followups": _as_list(data.get("required_followups")),
        "data_gaps": _as_list(data.get("data_gaps")),
        "dma_inputs": data.get("dma_inputs") if isinstance(data.get("dma_inputs"), dict) else {},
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
    """Finance LLM에 prompts.py의 최신 스키마/가드를 우선 전달한다."""
    if callable(_prompt_build_llm_prompt):
        try:
            return str(_prompt_build_llm_prompt(prompt))
        except Exception:
            pass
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


def _parse_llm_result_with_raw(result: Any) -> tuple[dict[str, Any], str]:
    content = getattr(result, "content", result)
    content_text = _normalize_content(content)
    if not content_text.strip():
        raise ValueError("LLM 응답이 비어 있습니다.")
    return _extract_json(content_text), content_text


def _build_json_repair_prompt(original_prompt: str, bad_output: str, parse_error: Exception) -> str:
    """Ask the same LLM to repair only JSON syntax when the first response is truncated."""
    clipped_output = str(bad_output or "")[-12000:]
    return f"""
아래는 Finance Agent가 방금 생성했지만 JSON 파싱에 실패한 응답입니다.
새로운 분석을 하지 말고, 원래 의미와 수치를 유지한 채 유효한 JSON 객체 1개로만 복구해서 출력하세요.
설명문, 마크다운, 코드블록은 금지합니다.
누락되어 확인할 수 없는 값은 null 또는 빈 배열로 두세요.

[파싱 오류]
{_safe_error_message(parse_error, limit=240)}

[원래 작성 규칙 요약]
- agent, company/company_name, as_of, summary, domain_label, domain_signal, metric_snapshots, key_findings, key_risks, condition_candidates, required_followups, data_gaps, dma_inputs를 가능한 한 유지합니다.
- JSON 바깥 텍스트를 쓰지 않습니다.

[복구 대상 응답]
{clipped_output}
""".strip()


def _invoke_llm(llm: Any, prompt: str) -> dict[str, Any]:
    """LLM을 호출하고 응답에서 JSON을 추출합니다.

    Finance 전체 배치에서는 Gemini가 간혹 JSON 끝 중괄호를 누락하거나
    코드펜스/부연문을 섞는다. 먼저 로컬 lenient parser로 복구하고,
    그래도 실패하면 같은 Gemini에 JSON repair만 1회 요청한다.
    repair도 실패하면 Gemini 오류로 중단한다. Agent 단계에서는 로컬 CSV fallback으로 전환하지 않는다.
    """
    llm_prompt = _build_llm_prompt(prompt)
    first_raw = ""
    first_error: Exception | None = None

    try:
        parsed, first_raw = _parse_llm_result_with_raw(llm.invoke(llm_prompt))
        return parsed
    except Exception as exc:
        first_error = exc
        print(f"[finance] LLM JSON 파싱 1차 실패 → Gemini JSON repair 시도: {_safe_error_message(exc, limit=180)}")

    # 1차 응답이 있었으면 이미 _extract_json 내부에서 자동 보정을 시도했다.
    # 남은 경우는 구조가 심하게 깨진 케이스라 Gemini에게 JSON 문법 복구만 1회 요청한다.
    try:
        repair_prompt = _build_json_repair_prompt(llm_prompt, first_raw, first_error or Exception("parse failed"))
        return _parse_llm_result(llm.invoke(repair_prompt))
    except Exception as repair_exc:
        raise RuntimeError(
            "Finance Gemini JSON repair failed. "
            f"reason={_safe_error_message(repair_exc, limit=180)}"
        ) from (first_error or repair_exc)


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
