from __future__ import annotations

"""Auditor-only Gemini connector for LLM-driven 4-step judgment generation.

API keys are read from environment/.env and are never written to logs or output
packets.  The caller stores only redacted configuration and prompt hashes.
"""

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

_PROVIDER_KEYS = ("AUDITOR_LLM_PROVIDER", "AUDITOR_PROVIDER")
_API_KEY_KEYS = ("GEMINI_AUDITOR_API_KEY", "AUDITOR_GEMINI_API_KEY")
_MODEL_KEYS = ("GEMINI_AUDITOR_MODEL", "AUDITOR_GEMINI_MODEL", "AUDITOR_LLM_MODEL")
_MAX_TOKEN_KEYS = ("GEMINI_AUDITOR_MAX_TOKENS", "AUDITOR_MAX_TOKENS")
_TEMPERATURE_KEYS = ("GEMINI_AUDITOR_TEMPERATURE", "AUDITOR_TEMPERATURE")
_TIMEOUT_KEYS = ("GEMINI_AUDITOR_TIMEOUT", "AUDITOR_TIMEOUT")
_RETRY_KEYS = ("GEMINI_AUDITOR_MAX_RETRIES", "AUDITOR_LLM_MAX_RETRIES")
_RETRY_SLEEP_KEYS = ("GEMINI_AUDITOR_RETRY_SLEEP_SECONDS", "AUDITOR_LLM_RETRY_SLEEP_SECONDS")


@dataclass(frozen=True)
class AuditorLLMConfig:
    provider: str
    model: str
    max_tokens: int
    temperature: float
    timeout: int
    api_key_present: bool
    api_key_env_var: str
    enabled: bool
    endpoint: str
    source: str

    def redacted_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["api_key_present"] = bool(self.api_key_present)
        data["api_key_env_var"] = self.api_key_env_var if self.api_key_present else ""
        return data


def _first_env(keys: tuple[str, ...], default: str = "") -> tuple[str, str]:
    for key in keys:
        value = os.getenv(key)
        if value is not None and str(value).strip() != "":
            return str(value).strip(), key
    return default, ""


def _to_int(value: str, default: int) -> int:
    try:
        return int(float(value))
    except Exception:
        return default


def _to_float(value: str, default: float) -> float:
    try:
        return float(value)
    except Exception:
        return default


def load_dotenv_if_present(path: str | Path = ".env") -> bool:
    p = Path(path)
    if not p.exists() or not p.is_file():
        return False
    for raw in p.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value
    return True


def get_auditor_llm_config(*, load_dotenv: bool = True) -> AuditorLLMConfig:
    dotenv_loaded = False
    if load_dotenv:
        dotenv_loaded = load_dotenv_if_present(Path.cwd() / ".env")
    provider, _ = _first_env(_PROVIDER_KEYS, "gemini")
    model, _ = _first_env(_MODEL_KEYS, "gemini-3.1-flash-lite")
    api_key, api_key_var = _first_env(_API_KEY_KEYS, "")
    max_tokens_s, _ = _first_env(_MAX_TOKEN_KEYS, "4096")
    temp_s, _ = _first_env(_TEMPERATURE_KEYS, "0")
    timeout_s, _ = _first_env(_TIMEOUT_KEYS, "90")
    endpoint = os.getenv("GEMINI_AUDITOR_ENDPOINT", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
    disabled = os.getenv("AUDITOR_LLM_DISABLED", "0").strip().lower() in {"1", "true", "yes", "y"}
    provider_norm = provider.strip().lower() or "gemini"
    enabled = (provider_norm == "gemini") and bool(api_key) and not disabled
    return AuditorLLMConfig(
        provider=provider_norm,
        model=model or "gemini-3.1-flash-lite",
        max_tokens=_to_int(max_tokens_s, 4096),
        temperature=_to_float(temp_s, 0.0),
        timeout=_to_int(timeout_s, 90),
        api_key_present=bool(api_key),
        api_key_env_var=api_key_var if api_key else "",
        enabled=enabled,
        endpoint=endpoint,
        source="env_with_dotenv" if dotenv_loaded else "env",
    )


def _json_safe(value: Any, max_chars: int = 90000) -> str:
    text = json.dumps(value, ensure_ascii=False, indent=2, default=str)
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n...TRUNCATED_FOR_LLM_INPUT..."


def build_step_prompt(*, step_no: int, step_name: str, instruction: str, evidence_bundle: dict[str, Any], policy_text: str, policy_max_chars: int = 9000, evidence_max_chars: int = 90000) -> tuple[str, str]:
    prompt = f"""
You are Gemini 3.1 Flash-Lite acting as the LLM-driven First Auditor for JB Future Deal Screening AI.

Run Auditor Step {step_no}: {step_name}.

Instruction:
{instruction}

Global Auditor policy:
{policy_text[:policy_max_chars]}

Evidence bundle JSON:
{_json_safe(evidence_bundle, max_chars=evidence_max_chars)}

Return JSON only. Do not wrap in markdown. Do not include raw API keys.
""".strip()
    return prompt, hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def _retry_settings() -> tuple[int, float]:
    retries_s, _ = _first_env(_RETRY_KEYS, "4")
    sleep_s, _ = _first_env(_RETRY_SLEEP_KEYS, "15")
    retries = max(0, _to_int(retries_s, 4))
    sleep = max(0.0, _to_float(sleep_s, 15.0))
    return retries, sleep


def _is_retryable_http_status(status: int | None) -> bool:
    return status in {408, 409, 425, 429, 500, 502, 503, 504}


def _error_result(*, exc: Exception, config: AuditorLLMConfig, attempt: int, max_retries: int, http_status: int | None = None, body: str = "") -> dict[str, Any]:
    msg = str(exc)[:500]
    return {
        "call_status": "ERROR",
        "error_type": type(exc).__name__,
        "error_message": msg,
        "http_status": http_status,
        "http_body_excerpt": body[:500],
        "attempt": attempt,
        "max_retries": max_retries,
        "config": config.redacted_dict(),
        "response_json_valid": False,
        "response_json": {},
        "raw_response_stored": False,
    }


def _extract_json_text(text: str) -> str:
    s = (text or "").strip()
    if not s:
        return "{}"
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.I)
        s = re.sub(r"\s*```$", "", s)
    # Prefer direct JSON; otherwise grab the widest object.
    if s.startswith("{") and s.endswith("}"):
        return s
    start = s.find("{")
    end = s.rfind("}")
    if start >= 0 and end > start:
        return s[start : end + 1]
    return s


def _parse_jsonish(text: str) -> tuple[dict[str, Any], bool, str]:
    js = _extract_json_text(text)
    try:
        parsed = json.loads(js)
        return (parsed if isinstance(parsed, dict) else {"value": parsed}, True, "")
    except Exception as exc:
        return ({}, False, str(exc)[:300])


def call_gemini_json(prompt: str, config: AuditorLLMConfig) -> dict[str, Any]:
    if not config.enabled:
        return {
            "call_status": "SKIPPED",
            "reason": "auditor_llm_not_enabled_or_api_key_missing",
            "config": config.redacted_dict(),
            "response_json_valid": False,
            "response_json": {},
        }
    api_key, _ = _first_env(_API_KEY_KEYS, "")
    model_path = config.model if config.model.startswith("models/") else f"models/{config.model}"
    url = f"{config.endpoint}/{model_path}:generateContent?key={urllib.parse.quote(api_key)}"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": config.temperature,
            "maxOutputTokens": config.max_tokens,
            "responseMimeType": "application/json",
        },
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    max_retries, base_sleep = _retry_settings()
    last_error: dict[str, Any] | None = None
    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=config.timeout) as resp:  # nosec - Gemini endpoint from config
                raw = resp.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw)
            candidates = parsed.get("candidates") if isinstance(parsed, dict) else None
            text = ""
            if candidates and isinstance(candidates, list):
                parts = candidates[0].get("content", {}).get("parts", [])
                text = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))
            response_json, valid, parse_error = _parse_jsonish(text)
            return {
                "call_status": "OK",
                "config": config.redacted_dict(),
                "response_json_valid": valid,
                "response_json": response_json,
                "parse_error": parse_error,
                "raw_response_stored": False,
                "attempt": attempt,
                "max_retries": max_retries,
            }
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", errors="replace")
            except Exception:
                body = ""
            last_error = _error_result(exc=exc, config=config, attempt=attempt, max_retries=max_retries, http_status=getattr(exc, "code", None), body=body)
            if attempt < max_retries and _is_retryable_http_status(getattr(exc, "code", None)):
                time.sleep(min(base_sleep * (attempt + 1), 90.0))
                continue
            return last_error
        except Exception as exc:
            last_error = _error_result(exc=exc, config=config, attempt=attempt, max_retries=max_retries)
            if attempt < max_retries:
                time.sleep(min(base_sleep * (attempt + 1), 90.0))
                continue
            return last_error
    return last_error or {
        "call_status": "ERROR",
        "error_type": "unknown",
        "error_message": "Gemini call failed without exception detail",
        "config": config.redacted_dict(),
        "response_json_valid": False,
        "response_json": {},
        "raw_response_stored": False,
    }


def _is_better_result(candidate: dict[str, Any], current: dict[str, Any]) -> bool:
    if candidate.get("call_status") == "OK" and candidate.get("response_json_valid"):
        return True
    if current.get("call_status") != "OK" and candidate.get("call_status") == "OK":
        return True
    return False


def generate_auditor_step(*, step_no: int, step_name: str, instruction: str, evidence_bundle: dict[str, Any], policy_text: str) -> dict[str, Any]:
    cfg = get_auditor_llm_config(load_dotenv=True)
    prompt, prompt_hash = build_step_prompt(step_no=step_no, step_name=step_name, instruction=instruction, evidence_bundle=evidence_bundle, policy_text=policy_text)
    result = call_gemini_json(prompt, cfg)
    result["prompt_hash"] = prompt_hash
    # One compact retry for context-size / parse fragility. This still calls Gemini;
    # deterministic code only changes transport/prompt size, not judgment content.
    if not (result.get("call_status") == "OK" and result.get("response_json_valid")):
        compact_prompt, compact_hash = build_step_prompt(
            step_no=step_no,
            step_name=step_name,
            instruction=instruction + "\nUse the fixed JSON schema only. Keep advisory/manual verification as PASS when structural packets are present.",
            evidence_bundle=evidence_bundle,
            policy_text=policy_text,
            policy_max_chars=6500,
            evidence_max_chars=55000,
        )
        compact_result = call_gemini_json(compact_prompt, cfg)
        compact_result["prompt_hash"] = compact_hash
        compact_result["compact_prompt_retry"] = True
        compact_result["previous_call_status"] = {k: v for k, v in result.items() if k not in {"response_json", "config"}}
        if _is_better_result(compact_result, result):
            result = compact_result
    result["role"] = "llm_driven_evidence_bound_auditor_step_generation"
    result["step_no"] = step_no
    result["step_name"] = step_name
    return result
