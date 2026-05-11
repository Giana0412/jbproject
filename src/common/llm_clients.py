from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class SimpleLLMResult:
    """Minimal response object compatible with LangChain-style `.content` access."""

    content: str


class GeminiChatClient:
    """Small dependency-free Gemini REST client for AlphaProve agents.

    It exposes `.invoke(prompt)` so Finance/Market/Issue/Chair-style code can use it
    in the same way as LangChain chat models. The client intentionally does not
    enable Google Search grounding; search/news collection should stay inside the
    Data Intake layer where rate, cost, and evidence provenance are controlled.
    """

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gemini-2.5-flash-lite",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        temperature: float = 0.0,
        max_tokens: int = 4096,
        timeout: int = 60,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model = (model or "gemini-2.5-flash-lite").strip()
        self.base_url = (base_url or "https://generativelanguage.googleapis.com/v1beta").strip().rstrip("/")
        self.temperature = float(temperature)
        self.max_tokens = int(max_tokens)
        self.timeout = int(timeout)

        if not self.api_key:
            raise ValueError("GEMINI_API_KEY가 없습니다.")

    def invoke(self, prompt: Any) -> SimpleLLMResult:
        text = self._prompt_to_text(prompt)
        response_text = self.generate(text)
        return SimpleLLMResult(content=response_text)

    def generate(self, prompt: str) -> str:
        url = f"{self.base_url}/models/{self.model}:generateContent"
        params = {"key": self.api_key}
        payload: dict[str, Any] = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt}],
                }
            ],
            "generationConfig": {
                "temperature": self.temperature,
                "maxOutputTokens": self.max_tokens,
            },
        }

        resp = requests.post(url, params=params, json=payload, timeout=self.timeout)
        if resp.status_code >= 400:
            preview = (resp.text or "")[:700].replace(self.api_key, "***KEY***")
            raise RuntimeError(f"Gemini API error status={resp.status_code}: {preview}")

        data = resp.json()
        try:
            candidates = data.get("candidates") or []
            if not candidates:
                raise ValueError("empty candidates")
            parts = candidates[0].get("content", {}).get("parts") or []
            texts = [str(part.get("text", "")) for part in parts if isinstance(part, dict) and part.get("text")]
            content = "".join(texts).strip()
            if not content:
                finish_reason = candidates[0].get("finishReason")
                raise ValueError(f"empty text; finishReason={finish_reason}")
            return content
        except Exception as exc:
            preview = str(data)[:700]
            raise RuntimeError(f"Gemini 응답 파싱 실패: {exc}; preview={preview}") from exc

    @staticmethod
    def _prompt_to_text(prompt: Any) -> str:
        if isinstance(prompt, str):
            return prompt
        if hasattr(prompt, "to_string"):
            return str(prompt.to_string())
        if hasattr(prompt, "content"):
            return str(getattr(prompt, "content"))
        return str(prompt)


def env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value and str(value).strip():
            return str(value).strip()
    return default


def env_int(*names: str, default: int = 4096) -> int:
    value = env_first(*names, default=str(default))
    try:
        return int(str(value).strip())
    except Exception:
        return default


def env_float(*names: str, default: float = 0.0) -> float:
    value = env_first(*names, default=str(default))
    try:
        return float(str(value).strip())
    except Exception:
        return default


def is_gemini_provider(provider: str | None) -> bool:
    return str(provider or "").strip().lower() in {"gemini", "google", "google_gemini", "google-gemini"}


def build_gemini_chat_client(
    *,
    agent_name: str,
    model_env_names: tuple[str, ...] = (),
    max_tokens_env_names: tuple[str, ...] = (),
    temperature: float | None = None,
) -> GeminiChatClient:
    """Build Gemini client using common and agent-specific env variables."""

    upper = agent_name.upper().replace("-", "_")
    api_key = env_first(
        f"{upper}_GEMINI_API_KEY",
        "GEMINI_PARALLEL_API_KEY",
        "GEMINI_API_KEY",
    )
    model = env_first(
        *model_env_names,
        f"{upper}_GEMINI_MODEL",
        "GEMINI_PARALLEL_MODEL",
        "GEMINI_MODEL",
        default="gemini-2.5-flash-lite",
    )
    base_url = env_first(
        f"{upper}_GEMINI_BASE_URL",
        "GEMINI_BASE_URL",
        default="https://generativelanguage.googleapis.com/v1beta",
    )
    max_tokens = env_int(
        *max_tokens_env_names,
        f"{upper}_GEMINI_MAX_TOKENS",
        "GEMINI_PARALLEL_MAX_TOKENS",
        "GEMINI_MAX_OUTPUT_TOKENS",
        default=4096,
    )
    timeout = env_int(
        f"{upper}_GEMINI_TIMEOUT",
        "GEMINI_TIMEOUT",
        "REQUEST_TIMEOUT",
        default=60,
    )
    temp = temperature if temperature is not None else env_float(
        f"{upper}_GEMINI_TEMPERATURE",
        "GEMINI_TEMPERATURE",
        default=0.0,
    )

    return GeminiChatClient(
        api_key=api_key,
        model=model,
        base_url=base_url,
        temperature=float(temp),
        max_tokens=max_tokens,
        timeout=timeout,
    )
