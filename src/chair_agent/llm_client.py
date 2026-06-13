from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:  # pragma: no cover
    pass


@dataclass
class ChairLLMConfig:
    provider: str
    api_key_present: bool
    base_url: str
    model: str
    enabled: bool


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return default


def get_chair_llm_config() -> ChairLLMConfig:
    provider = _env_first("CHAIR_LLM_PROVIDER", default="nvidia").lower() or "nvidia"
    api_key = _env_first("CHAIR_LLM_API_KEY", "NVIDIA_API_KEY", "NVAPI_KEY", default="")
    base_url = _env_first("CHAIR_LLM_BASE_URL", default="https://integrate.api.nvidia.com/v1").rstrip("/")
    model = _env_first("CHAIR_LLM_MODEL", default="deepseek-ai/deepseek-v4-pro")
    enabled = os.getenv("CHAIR_LLM_ENABLED", "1").strip().lower() not in {"0", "false", "no", "off"}
    return ChairLLMConfig(provider=provider, api_key_present=bool(api_key), base_url=base_url, model=model, enabled=enabled)


def _extract_json(text: str) -> dict[str, Any]:
    s = (text or "").strip()
    if not s:
        raise ValueError("empty LLM response")
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?", "", s.strip(), flags=re.IGNORECASE).strip()
        s = re.sub(r"```$", "", s).strip()
    try:
        return json.loads(s)
    except Exception:
        start = s.find("{")
        end = s.rfind("}")
        if start >= 0 and end > start:
            return json.loads(s[start : end + 1])
        raise


def call_chair_llm(
    *,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.1,
    max_tokens: int | None = None,
    timeout: int | None = None,
    max_retries: int | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    cfg = get_chair_llm_config()
    trace: dict[str, Any] = {
        "provider": cfg.provider,
        "base_url": cfg.base_url,
        "model": cfg.model,
        "enabled": cfg.enabled,
        "api_key_present": cfg.api_key_present,
        "ok": False,
        "attempts": [],
    }
    if not cfg.enabled:
        trace["error"] = "CHAIR_LLM_ENABLED disabled"
        return None, trace
    if cfg.provider != "nvidia":
        trace["error"] = f"unsupported CHAIR_LLM_PROVIDER={cfg.provider}"
        return None, trace
    api_key = _env_first("CHAIR_LLM_API_KEY", "NVIDIA_API_KEY", "NVAPI_KEY", default="")
    if not api_key:
        trace["error"] = "missing CHAIR_LLM_API_KEY"
        return None, trace

    endpoint = f"{cfg.base_url}/chat/completions"
    payload: dict[str, Any] = {
        "model": cfg.model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens or int(os.getenv("CHAIR_LLM_MAX_TOKENS", "5000") or "5000"),
    }
    if os.getenv("CHAIR_LLM_RESPONSE_FORMAT", "json").strip().lower() not in {"0", "false", "off", "none"}:
        payload["response_format"] = {"type": "json_object"}

    request_timeout = timeout or int(os.getenv("CHAIR_LLM_TIMEOUT", "240") or "240")
    retries = max_retries if max_retries is not None else int(os.getenv("CHAIR_LLM_MAX_RETRIES", "2") or "2")
    last_error = ""
    for attempt in range(1, retries + 2):
        attempt_trace = {"attempt": attempt, "ok": False}
        try:
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=request_timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                result = json.loads(raw)
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                parsed = _extract_json(content)
                attempt_trace.update({"ok": True, "http_status": getattr(resp, "status", None)})
                trace["attempts"].append(attempt_trace)
                trace.update({"ok": True, "response_id": result.get("id"), "usage": result.get("usage")})
                return parsed, trace
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", errors="replace")[:1200]
            except Exception:
                body = ""
            last_error = f"HTTPError {e.code}: {body}"
            attempt_trace.update({"error": last_error, "http_status": e.code})
        except Exception as e:
            last_error = f"{type(e).__name__}: {e}"
            attempt_trace.update({"error": last_error})
        trace["attempts"].append(attempt_trace)
        if attempt <= retries:
            time.sleep(min(2 ** attempt, 12))
    trace["error"] = last_error or "unknown chair llm error"
    return None, trace
