from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from common.data_paths import first_auditor_dir
from typing import Any, Callable

from langchain_openai import ChatOpenAI

from common.evidence_contract import enforce_evidence_contract, score_claim_evidence_packet

from .prompts import FIRST_AUDITOR_SYSTEM_PROMPT, FIRST_AUDITOR_USER_TEMPLATE
from .sources import ROOT, collect_source_context
from .valuation_credit import attach_overlay_to_opinions, run_valuation_credit_overlay
from .web_verify import (
    build_web_verify_llm,
    get_web_verify_receipt_info,
    run_web_crosscheck,
)

REQUIRED_AGENTS = ["tech", "finance", "market", "macro", "issue"]


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "y"}


def _env_first(*names: str, default: str = "") -> str:
    """환경변수를 우선순위대로 읽고, 공백 값은 무시합니다."""
    for name in names:
        value = os.getenv(name)
        if value and str(value).strip():
            return str(value).strip()
    return default


# 기본값은 원상복구/정밀 검증 모드입니다.
# AUDITOR_FAST_MODE=1 로 둘 때만 빠른 검증 모드가 됩니다.
# ALLOW_SLOW_OPTIONS_IN_FAST_MODE 변수는 제거했습니다.
FAST_MODE = _env_bool("AUDITOR_FAST_MODE", False)

PASS_THRESHOLD = float(
    os.getenv("AUDITOR_FIRST_PASS_THRESHOLD")
    or os.getenv("FIRST_AUDITOR_PASS_THRESHOLD")
    or "0.75"
)

MAX_ROUNDS = int(
    os.getenv("AUDITOR_FIRST_MAX_ROUNDS")
    or os.getenv("FIRST_AUDITOR_MAX_ROUNDS")
    or ("1" if FAST_MODE else "5")
)

ENABLE_WEB = _env_bool("AUDITOR_FIRST_ENABLE_WEB", True)
ENABLE_LLM_JUDGE = _env_bool("AUDITOR_FIRST_ENABLE_LLM_JUDGE", False if FAST_MODE else True)
FAIL_OPEN = _env_bool("AUDITOR_FIRST_FAIL_OPEN", False)


BLOCK_PHRASES = [
    "제공해주신 rss 뉴스 문맥이 비어",
    "뉴스 문맥이 비어",
    "분석이 불가능",
    "입력해 주시면",
    "붙여넣어 주시면",
    "아래 rss 뉴스",
    "예시: 분석 보고서",
    "이슈 분석 결과 없음",
    "정보가 부족하여 분석할 수 없습니다",
    "데이터가 없어 분석이 어렵습니다",
]

UNVERIFIED_SOURCE_TYPES = {
    "agent_output_unverified",
    "agent_output",
    "self_generated",
    "llm_only",
    "model_output",
    "unverified",
}

_NUM_RE = re.compile(
    r"[-+]?\d+(?:,\d{3})*(?:\.\d+)?\s*(?:조원|억원|만원|원|%|배|건|명|년|월|일|회|점)?"
)


def _audit_dir(company_dir: str) -> Path:
    path = first_auditor_dir(company_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_float(value: Any, default: float | None = None) -> float | None:
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def _clamp01(value: Any, default: float = 0.0) -> float:
    val = _safe_float(value, default)
    if val is None:
        val = default
    return max(0.0, min(1.0, float(val)))


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _normalize_agent_name(name: Any) -> str:
    return str(name or "").strip().lower().replace("_agent", "")


def _extract_agent_name(opinion: dict[str, Any]) -> str:
    for key in ("agent", "agent_name", "name", "role"):
        val = opinion.get(key)
        if val:
            return _normalize_agent_name(val)

    raw = opinion.get("raw_payload")
    if isinstance(raw, dict):
        for key in ("agent", "agent_name", "name", "role"):
            val = raw.get(key)
            if val:
                return _normalize_agent_name(val)

    return ""


def _latest_by_agent(opinions: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    by_agent: dict[str, dict[str, Any]] = {}
    for op in opinions:
        if not isinstance(op, dict):
            continue
        agent = _extract_agent_name(op)
        if agent:
            by_agent[agent] = op
    return by_agent


def _has_block_phrase(text: str) -> bool:
    low = str(text).lower()
    return any(p in low for p in BLOCK_PHRASES)


def _json_dumps(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False)
    except Exception:
        return str(value)


def _text_from_opinion(opinion: dict[str, Any]) -> str:
    parts: list[str] = []

    for key in (
        "opinion",
        "summary",
        "rationale",
        "analysis",
        "reason",
        "warning_note",
        "industry_type",
    ):
        val = opinion.get(key)
        if val:
            parts.append(_json_dumps(val) if isinstance(val, (dict, list)) else str(val))

    for key in (
        "key_points",
        "key_thesis",
        "key_risks",
        "theses",
        "risks",
        "metrics",
        "evidences",
        "evidence",
        "claims",
    ):
        val = opinion.get(key)
        if val:
            parts.append(_json_dumps(val))

    raw = opinion.get("raw_payload")
    if isinstance(raw, dict):
        for key in ("analysis_text", "markdown_report", "summary"):
            if raw.get(key):
                parts.append(str(raw.get(key)))

    return "\n".join(parts)


def _tokens(text: str) -> set[str]:
    raw = re.findall(
        r"[가-힣A-Za-z0-9][가-힣A-Za-z0-9%.,/+-]{1,}",
        str(text).lower(),
    )
    stop = {
        "입니다",
        "그리고",
        "그러나",
        "대한",
        "으로",
        "에서",
        "있는",
        "없는",
        "보유",
        "매수",
        "매도",
        "해당없음",
        "완료",
        "기준",
        "분석",
        "확인",
        "필요",
    }
    return {t.strip(".,") for t in raw if len(t.strip(".,")) >= 2 and t not in stop}


def _token_overlap(a: str, b: str) -> float:
    ta = _tokens(a)
    tb = _tokens(b)
    if not ta:
        return 0.0
    return len(ta & tb) / max(1, len(ta))


def _parse_number(raw: str) -> tuple[float, str, str] | None:
    s = str(raw).strip()
    m = re.match(
        r"([-+]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(조원|억원|만원|원|%|배|건|명|년|월|일|회|점)?",
        s,
    )
    if not m:
        return None

    num = float(m.group(1).replace(",", ""))
    unit = m.group(2) or ""

    if unit == "조원":
        return num * 1_000_000_000_000, "money", s
    if unit == "억원":
        return num * 100_000_000, "money", s
    if unit == "만원":
        return num * 10_000, "money", s
    if unit == "원":
        return num, "money", s
    if unit == "%":
        return num, "percent", s
    if unit:
        return num, unit, s
    return num, "bare", s


def _numbers_from_text(text: str) -> list[tuple[float, str, str]]:
    out: list[tuple[float, str, str]] = []
    for raw in _NUM_RE.findall(str(text)):
        parsed = _parse_number(raw)
        if parsed:
            out.append(parsed)
    return out


def _evidence_text(ev: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in (
        "source",
        "metric",
        "snippet",
        "text",
        "title",
        "url",
        "period",
        "unit",
        "value",
        "rationale",
    ):
        val = ev.get(key)
        if val is not None and val != "":
            parts.append(str(val))
    return " ".join(parts)


def _numbers_from_evidence(ev: dict[str, Any]) -> list[tuple[float, str, str]]:
    nums = _numbers_from_text(_evidence_text(ev))
    value = ev.get("value")
    unit = ev.get("unit")
    numeric_value = _safe_float(value)

    if numeric_value is not None:
        unit_text = str(unit or "").strip()
        if unit_text in {"조원", "억원", "만원", "원", "%", "배", "건", "명", "년", "월", "일", "회", "점"}:
            parsed = _parse_number(f"{numeric_value}{unit_text}")
            if parsed:
                nums.append(parsed)
        else:
            nums.append((numeric_value, "bare", str(numeric_value)))
    return nums


def _number_close(a: float, b: float) -> bool:
    if a == b:
        return True
    if max(abs(a), abs(b)) < 1e-9:
        return True
    rel = abs(a - b) / max(abs(a), abs(b), 1.0)
    return rel <= 0.025


def _numeric_support(
    claim_text: str,
    evidences: list[dict[str, Any]],
    source_context: str = "",
) -> float:
    claim_nums = _numbers_from_text(claim_text)
    if not claim_nums:
        return 1.0

    ev_nums: list[tuple[float, str, str]] = []
    for ev in evidences:
        ev_nums.extend(_numbers_from_evidence(ev))
    if source_context:
        ev_nums.extend(_numbers_from_text(source_context))

    if not ev_nums:
        return 0.0

    matched = 0
    for c_value, c_kind, _ in claim_nums:
        ok = False
        for e_value, e_kind, _ in ev_nums:
            same_kind = c_kind == e_kind
            compatible_money = c_kind == "money" and e_kind in {"money", "bare"}
            compatible_bare = c_kind == "bare" or e_kind == "bare"
            if (same_kind or compatible_money or compatible_bare) and _number_close(c_value, e_value):
                ok = True
                break
        if ok:
            matched += 1

    return matched / max(1, len(claim_nums))


def _is_unverified_evidence(ev: dict[str, Any]) -> bool:
    source_type = str(ev.get("source_type") or ev.get("type") or "").strip().lower()
    source = str(ev.get("source") or "").strip().lower()
    return source_type in UNVERIFIED_SOURCE_TYPES or source in UNVERIFIED_SOURCE_TYPES


def _get_evidences(packet: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("evidences", "evidence"):
        val = packet.get(key)
        if isinstance(val, list):
            return [x for x in val if isinstance(x, dict)]
    return []


def _get_claims(packet: dict[str, Any]) -> list[dict[str, Any]]:
    claims = packet.get("claims")
    if isinstance(claims, list) and claims:
        out: list[dict[str, Any]] = []
        for c in claims:
            if isinstance(c, dict):
                text = c.get("claim") or c.get("text") or c.get("summary") or c.get("content") or ""
                refs = (
                    c.get("evidence_ids")
                    or c.get("evidence_id")
                    or c.get("refs")
                    or c.get("evidence_refs")
                    or []
                )
                out.append({"text": str(text), "evidence_ids": _as_list(refs)})
            elif c:
                out.append({"text": str(c), "evidence_ids": []})
        return [x for x in out if x["text"].strip()]

    out: list[dict[str, Any]] = []
    summary = packet.get("summary")
    if summary:
        out.append({"text": str(summary), "evidence_ids": []})

    for key in ("key_thesis", "key_risks", "theses", "risks"):
        val = packet.get(key)
        if isinstance(val, list):
            for x in val:
                if isinstance(x, dict):
                    text = (
                        x.get("claim")
                        or x.get("text")
                        or x.get("summary")
                        or x.get("rationale")
                        or _json_dumps(x)
                    )
                    refs = x.get("evidence_ids") or x.get("evidence_id") or []
                    out.append({"text": str(text), "evidence_ids": _as_list(refs)})
                elif x:
                    out.append({"text": str(x), "evidence_ids": []})

    metrics = packet.get("metrics")
    if isinstance(metrics, list):
        for x in metrics:
            if isinstance(x, dict):
                name = x.get("name") or x.get("metric") or ""
                value = x.get("value")
                unit = x.get("unit") or ""
                period = x.get("period") or ""
                text = f"{period} {name} {value}{unit}".strip()
                refs = x.get("evidence_ids") or x.get("evidence_id") or []
                if text:
                    out.append({"text": text, "evidence_ids": _as_list(refs)})

    return [x for x in out if x["text"].strip()]


def _contract_score(
    packet: dict[str, Any],
    evidences: list[dict[str, Any]],
    claims: list[dict[str, Any]],
) -> dict[str, Any]:
    contract = packet.get("evidence_contract")
    if not isinstance(contract, dict):
        contract = {}

    evidence_count = len(evidences)
    strong_count = len([ev for ev in evidences if not _is_unverified_evidence(ev)])

    evidence_id_coverage = _safe_float(contract.get("evidence_id_coverage"))
    valid_ref_coverage = _safe_float(contract.get("valid_evidence_ref_coverage"))
    non_self_coverage = _safe_float(contract.get("non_self_evidence_coverage"))

    if evidence_id_coverage is None:
        evidence_id_coverage = (
            sum(1 for c in claims if c.get("evidence_ids")) / max(1, len(claims))
            if claims
            else 0.0
        )

    if valid_ref_coverage is None:
        ids = {str(ev.get("evidence_id")) for ev in evidences if ev.get("evidence_id")}
        total_refs = 0
        valid_refs = 0
        for c in claims:
            for rid in c.get("evidence_ids", []):
                total_refs += 1
                if str(rid) in ids:
                    valid_refs += 1
        valid_ref_coverage = valid_refs / max(1, total_refs) if total_refs else 0.0

    if non_self_coverage is None:
        non_self_coverage = strong_count / max(1, evidence_count)

    score = (
        0.35 * _clamp01(evidence_id_coverage)
        + 0.30 * _clamp01(valid_ref_coverage)
        + 0.35 * _clamp01(non_self_coverage)
    )

    return {
        "score": round(score, 4),
        "evidence_count": evidence_count,
        "strong_evidence_count": strong_count,
        "claim_count": len(claims),
        "evidence_id_coverage": round(_clamp01(evidence_id_coverage), 4),
        "valid_evidence_ref_coverage": round(_clamp01(valid_ref_coverage), 4),
        "non_self_evidence_coverage": round(_clamp01(non_self_coverage), 4),
    }


def _score_claim_against_evidence(
    claim_text: str,
    selected_evidences: list[dict[str, Any]],
    source_context: str,
) -> dict[str, Any]:
    strong_evidences = [ev for ev in selected_evidences if not _is_unverified_evidence(ev)]
    usable_evidences = strong_evidences or selected_evidences
    evidence_blob = "\n".join(_evidence_text(ev) for ev in usable_evidences)

    text_support = max(
        _token_overlap(claim_text, evidence_blob),
        _token_overlap(claim_text, source_context) * 0.85,
    )
    numeric_support = _numeric_support(claim_text, usable_evidences, source_context)
    has_strong_evidence = bool(strong_evidences)
    has_any_evidence = bool(usable_evidences)

    score = (
        0.58 * min(1.0, text_support * 2.5)
        + 0.27 * numeric_support
        + 0.15 * (1.0 if has_strong_evidence else 0.0)
    )

    if not has_any_evidence:
        score = min(score, 0.25)
    elif not has_strong_evidence:
        score = min(score, 0.45)

    return {
        "score": round(_clamp01(score), 4),
        "text_support": round(text_support, 4),
        "numeric_support": round(numeric_support, 4),
        "has_strong_evidence": has_strong_evidence,
        "has_any_evidence": has_any_evidence,
    }


def _local_evidence_score(packet: dict[str, Any], source_context: str) -> dict[str, Any]:
    text = _text_from_opinion(packet)
    issues: list[str] = []

    if not text.strip():
        return {"score": 0.0, "issues": ["empty opinion text"], "contract": {}, "claim_scores": []}

    if _has_block_phrase(text):
        return {
            "score": 0.0,
            "issues": ["missing-context/template/request phrase detected"],
            "contract": {},
            "claim_scores": [],
        }

    try:
        packet = enforce_evidence_contract(packet)
    except Exception as exc:
        issues.append(f"evidence_contract enforcement failed: {exc}")

    evidences = _get_evidences(packet)
    claims = _get_claims(packet)

    if not evidences:
        issues.append("no evidences found")
    if not claims:
        issues.append("no claims found")

    contract = _contract_score(packet, evidences, claims)
    evidence_by_id = {
        str(ev.get("evidence_id")): ev
        for ev in evidences
        if ev.get("evidence_id") is not None
    }
    strong_evidences = [ev for ev in evidences if not _is_unverified_evidence(ev)]

    claim_scores: list[dict[str, Any]] = []
    for idx, claim in enumerate(claims, start=1):
        claim_text = str(claim.get("text") or "").strip()
        ref_ids = [str(x) for x in _as_list(claim.get("evidence_ids")) if str(x).strip()]
        selected = [evidence_by_id[rid] for rid in ref_ids if rid in evidence_by_id]
        if not selected and not ref_ids:
            selected = strong_evidences[:5]

        score_row = _score_claim_against_evidence(claim_text, selected, source_context)
        score_row.update(
            {
                "claim_index": idx,
                "claim_text": claim_text[:300],
                "evidence_ids": ref_ids,
                "selected_evidence_count": len(selected),
            }
        )
        claim_scores.append(score_row)

    if claim_scores:
        claim_avg = sum(x["score"] for x in claim_scores) / max(1, len(claim_scores))
        claim_min = min(x["score"] for x in claim_scores)
    else:
        claim_avg = 0.0
        claim_min = 0.0

    context_overlap = _token_overlap(text, source_context) if source_context else 0.0
    context_score = min(1.0, context_overlap * 2.2)

    final = (
        0.62 * claim_avg
        + 0.23 * contract["score"]
        + 0.10 * context_score
        + 0.05 * claim_min
    )

    if contract["strong_evidence_count"] == 0:
        final = min(final, 0.45)
        issues.append("no non-self evidence; only unverified agent output exists")
    if contract["evidence_id_coverage"] < 0.8:
        final = min(final, 0.74)
        issues.append("evidence_id coverage below 80%")
    if contract["valid_evidence_ref_coverage"] < 0.8:
        final = min(final, 0.74)
        issues.append("valid evidence reference coverage below 80%")
    if contract["non_self_evidence_coverage"] < 0.5:
        final = min(final, 0.68)
        issues.append("non-self evidence coverage below 50%")

    return {
        "score": round(_clamp01(final), 4),
        "issues": issues,
        "contract": contract,
        "claim_avg_score": round(claim_avg, 4),
        "claim_min_score": round(claim_min, 4),
        "context_score": round(context_score, 4),
        "claim_scores": claim_scores,
    }


def _try_score_claim_evidence_packet(packet: dict[str, Any], source_context: str) -> dict[str, Any]:
    try:
        try:
            result = score_claim_evidence_packet(packet, source_context)
        except TypeError:
            result = score_claim_evidence_packet(packet)

        if isinstance(result, dict):
            score = (
                result.get("score")
                or result.get("actual_match_ratio")
                or result.get("final_score")
                or result.get("overall_score")
            )
            result["checked"] = True
            result["score"] = _safe_float(score)
            return result

        return {"checked": True, "score": _safe_float(result), "raw": result}

    except Exception as exc:
        return {"checked": False, "score": None, "reason": str(exc)}


def _get_auditor_provider() -> str:
    """First Auditor LLM provider를 반환합니다.

    - nvidia/openai_compatible: NVIDIA NIM 또는 OpenAI 호환 endpoint
    - anthropic/claude: Anthropic Claude API
    """
    return _env_first("AUDITOR_PROVIDER", default="nvidia").lower()


def _get_auditor_model_name() -> str:
    provider = _get_auditor_provider()
    if provider in {"anthropic", "claude"}:
        return _env_first(
            "ANTHROPIC_AUDITOR_MODEL",
            "ANTHROPIC_MODEL",
            "AUDITOR_MODEL",
            "AUDITOR_LLM_MODEL",
            default="claude-sonnet-4-6",
        )

    return _env_first(
        "NVIDIA_AUDITOR_MODEL",
        "AUDITOR_MODEL",
        "AUDITOR_LLM_MODEL",
        default="nvidia/llama-3.3-nemotron-super-49b-v1.5",
    )


def _get_auditor_base_url() -> str:
    provider = _get_auditor_provider()
    if provider in {"anthropic", "claude"}:
        return _env_first("ANTHROPIC_BASE_URL", default="https://api.anthropic.com")

    return _env_first(
        "NVIDIA_BASE_URL",
        "AUDITOR_OPENAI_BASE_URL",
        "OPENAI_BASE_URL",
        default="https://integrate.api.nvidia.com/v1",
    )


def _safe_int_env(name: str, default: int) -> int:
    try:
        raw = os.getenv(name)
        if raw is None or str(raw).strip() == "":
            return default
        return int(str(raw).strip())
    except Exception:
        return default


def _safe_float_env(name: str, default: float) -> float:
    try:
        raw = os.getenv(name)
        if raw is None or str(raw).strip() == "":
            return default
        return float(str(raw).strip())
    except Exception:
        return default


def _build_anthropic_auditor_llm() -> Any | None:
    """Anthropic Claude 기반 First Auditor LLM 생성.

    .env 예시:
      AUDITOR_PROVIDER=anthropic
      ANTHROPIC_API_KEY=sk-ant-...
      ANTHROPIC_AUDITOR_MODEL=claude-sonnet-4-6
    """
    api_key = _env_first("ANTHROPIC_API_KEY", "CLAUDE_API_KEY")
    if not api_key:
        print("[First Auditor] ANTHROPIC_API_KEY가 없어 LLM Judge를 비활성화합니다.")
        return None

    model = _get_auditor_model_name()
    print(f"[First Auditor] Auditor LLM provider=anthropic model={model}")

    try:
        from langchain_anthropic import ChatAnthropic
    except Exception as exc:
        print(f"[First Auditor] langchain_anthropic 로드 실패: {exc}")
        print("[First Auditor] 설치 명령: pip install langchain-anthropic anthropic")
        return None

    kwargs: dict[str, Any] = {
        "model": model,
        "api_key": api_key,
        "temperature": _safe_float_env("ANTHROPIC_TEMPERATURE", 0.0),
        "max_tokens": _safe_int_env("ANTHROPIC_MAX_TOKENS", 2048),
        "timeout": _safe_int_env("REQUEST_TIMEOUT", 80),
        "max_retries": 1,
    }

    # langchain-anthropic 버전에 따라 일부 인자명이 다를 수 있어 단계적으로 fallback합니다.
    try:
        return ChatAnthropic(**kwargs)
    except TypeError:
        kwargs.pop("timeout", None)
        try:
            return ChatAnthropic(**kwargs)
        except TypeError:
            kwargs.pop("max_retries", None)
            return ChatAnthropic(**kwargs)


def _build_openai_compatible_auditor_llm() -> ChatOpenAI | None:
    """NVIDIA NIM / OpenAI 호환 endpoint 기반 First Auditor LLM 생성."""
    api_key = _env_first(
        "NVIDIA_API_KEY",
        "AUDITOR_OPENAI_API_KEY",
        "OPENAI_API_KEY",
    )

    if not api_key:
        return None

    model = _get_auditor_model_name()
    base_url = _get_auditor_base_url()

    print(f"[First Auditor] Auditor LLM provider=openai_compatible model={model}")

    kwargs: dict[str, Any] = {
        "model": model,
        "temperature": 0,
        "api_key": api_key,
        "timeout": _safe_int_env("REQUEST_TIMEOUT", 80),
        "max_retries": 1,
    }
    if base_url:
        kwargs["base_url"] = base_url.rstrip("/")

    return ChatOpenAI(**kwargs)


def _build_auditor_llm() -> Any | None:
    """First Auditor 전용 LLM 생성 함수.

    AUDITOR_PROVIDER=anthropic 이면 Claude API를 사용하고,
    그 외에는 기존 NVIDIA/OpenAI 호환 endpoint를 사용합니다.
    """
    provider = _get_auditor_provider()
    if provider in {"anthropic", "claude"}:
        return _build_anthropic_auditor_llm()

    return _build_openai_compatible_auditor_llm()


def _parse_json_from_text(text: str) -> dict[str, Any]:
    text = str(text).strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text).strip()
        text = re.sub(r"```$", "", text).strip()

    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            return {"score": None, "reason": "LLM judge returned non-JSON"}
        try:
            return json.loads(m.group(0))
        except Exception:
            return {"score": None, "reason": "LLM judge JSON parse failed"}


def _llm_judge(
    llm: ChatOpenAI | None,
    company: str,
    opinion: dict[str, Any],
    source_context: str,
) -> dict[str, Any]:
    if llm is None:
        return {"checked": False, "score": None, "reason": "AUDITOR LLM unavailable"}

    try:
        prompt = [
            ("system", FIRST_AUDITOR_SYSTEM_PROMPT),
            (
                "user",
                FIRST_AUDITOR_USER_TEMPLATE.format(
                    company=company,
                    agent_json=json.dumps(opinion, ensure_ascii=False, indent=2)[:9000],
                    source_context=source_context[:14000],
                ),
            ),
        ]
        resp = llm.invoke(prompt)
        content = resp.content if hasattr(resp, "content") else str(resp)
        if isinstance(content, list):
            content = "".join(getattr(x, "text", str(x)) for x in content)

        parsed = _parse_json_from_text(str(content))
        score = _safe_float(parsed.get("score"))
        if score is not None:
            parsed["score"] = _clamp01(score)
        parsed["checked"] = True
        return parsed

    except Exception as exc:
        return {"checked": False, "score": None, "reason": f"AUDITOR LLM failed: {exc}"}


def _normalize_web_agent_results(web_crosscheck: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """web_verify.py 결과 모양이 달라도 agent별 결과로 정규화합니다."""
    normalized: dict[str, dict[str, Any]] = {}
    if not isinstance(web_crosscheck, dict):
        return normalized

    raw_results = (
        web_crosscheck.get("agent_results")
        or web_crosscheck.get("agents")
        or web_crosscheck.get("results")
        or web_crosscheck.get("by_agent")
    )

    if isinstance(raw_results, dict):
        for raw_agent, raw_item in raw_results.items():
            agent = _normalize_agent_name(raw_agent)
            if not agent:
                continue
            if isinstance(raw_item, dict):
                normalized[agent] = dict(raw_item)
            else:
                normalized[agent] = {"raw": raw_item}
        return normalized

    if isinstance(raw_results, list):
        for raw_item in raw_results:
            if not isinstance(raw_item, dict):
                continue
            agent = _normalize_agent_name(raw_item.get("agent") or raw_item.get("agent_name"))
            if not agent:
                continue
            web_item = raw_item.get("web_crosscheck")
            if isinstance(web_item, dict):
                normalized[agent] = dict(web_item)
            else:
                normalized[agent] = {
                    key: value
                    for key, value in raw_item.items()
                    if key not in {"agent", "agent_name", "local_evidence", "claim_evidence_packet", "llm_judge"}
                }
        return normalized

    for raw_agent in REQUIRED_AGENTS:
        raw_item = web_crosscheck.get(raw_agent)
        if isinstance(raw_item, dict):
            normalized[_normalize_agent_name(raw_agent)] = dict(raw_item)

    return normalized


def _fallback_web_result(web_crosscheck: dict[str, Any] | None, reason: str = "web result missing") -> dict[str, Any]:
    return {
        "checked": False,
        "score": None,
        "pass": False,
        "reason": web_crosscheck.get("reason", reason) if isinstance(web_crosscheck, dict) else reason,
        "supported_claims": [],
        "unsupported_claims": [],
    }


def _audit_once(
    company_dir: str,
    company: str,
    opinions: list[dict[str, Any]],
    round_no: int,
    llm: ChatOpenAI | None,
    web_llm: Any,
) -> dict[str, Any]:
    evidence_context = collect_source_context(company_dir, company, enable_web=ENABLE_WEB)
    source_context = evidence_context.get("context", "")

    by_agent = _latest_by_agent(opinions)
    agent_results: list[dict[str, Any]] = []

    # 중요: run_web_crosscheck()는 agent_name/packet 인자를 받지 않습니다.
    # round당 1회만 company/opinions/source_contexts/llm 형태로 호출합니다.
    web_crosscheck: dict[str, Any] | None = None
    normalized_web_results: dict[str, dict[str, Any]] = {}

    if ENABLE_WEB:
        try:
            source_contexts = {agent: source_context for agent in REQUIRED_AGENTS}
            web_crosscheck = run_web_crosscheck(
                company=company,
                opinions=opinions,
                source_contexts=source_contexts,
                llm=web_llm,
            )
            normalized_web_results = _normalize_web_agent_results(web_crosscheck)
        except Exception as exc:
            web_crosscheck = {
                "checked": False,
                "pass": False,
                "score": None,
                "reason": f"run_web_crosscheck failed: {exc}",
                "agent_results": {},
                "supported_claims": [],
                "unsupported_claims": [],
            }
            normalized_web_results = {}
    else:
        web_crosscheck = {
            "checked": False,
            "pass": False,
            "score": None,
            "reason": "AUDITOR_FIRST_ENABLE_WEB is disabled",
            "agent_results": {},
            "supported_claims": [],
            "unsupported_claims": [],
        }

    for agent in REQUIRED_AGENTS:
        op = by_agent.get(agent)
        if op is None:
            agent_results.append(
                {
                    "agent": agent,
                    "passed": False,
                    "actual_match_ratio": 0.0,
                    "pass_threshold": PASS_THRESHOLD,
                    "local_evidence": {"score": 0.0, "issues": ["missing agent opinion JSON"]},
                    "claim_evidence_packet": {"checked": False, "score": None},
                    "llm_judge": {"checked": False, "score": None},
                    "web_crosscheck": _fallback_web_result(web_crosscheck),
                }
            )
            continue

        try:
            contracted_op = enforce_evidence_contract(op)
        except Exception:
            contracted_op = op

        local_result = _local_evidence_score(contracted_op, source_context)
        packet_result = _try_score_claim_evidence_packet(contracted_op, source_context)
        llm_result = _llm_judge(llm, company, contracted_op, source_context) if ENABLE_LLM_JUDGE else {
            "checked": False,
            "score": None,
            "reason": "AUDITOR_FIRST_ENABLE_LLM_JUDGE is disabled",
        }

        raw_web_result = normalized_web_results.get(agent)
        if isinstance(raw_web_result, dict):
            web_result = dict(raw_web_result)
            web_score_for_pass = _safe_float(web_result.get("score"))
            web_result.setdefault("checked", bool(web_crosscheck.get("checked")) if isinstance(web_crosscheck, dict) else False)
            web_result.setdefault(
                "pass",
                bool(web_result.get("checked") and web_score_for_pass is not None and web_score_for_pass >= PASS_THRESHOLD),
            )
            web_result.setdefault("reason", web_crosscheck.get("reason") if isinstance(web_crosscheck, dict) else "")
            web_result.setdefault("supported_claims", [])
            web_result.setdefault("unsupported_claims", [])
        else:
            web_result = _fallback_web_result(web_crosscheck)

        local_score = _safe_float(local_result.get("score"), 0.0) or 0.0
        packet_score = _safe_float(packet_result.get("score"))
        llm_score = _safe_float(llm_result.get("score"))
        web_score = _safe_float(web_result.get("score"))

        packet_component = packet_score if packet_score is not None else local_score
        llm_component = llm_score if llm_score is not None else local_score

        base_score = (
            0.72 * _clamp01(local_score)
            + 0.18 * _clamp01(packet_component)
            + 0.10 * _clamp01(llm_component)
        )
        final_score = base_score

        if web_result.get("checked") and web_score is not None:
            web_score = _clamp01(web_score)
            web_status = str(web_result.get("status") or "").lower()
            strict_negative = _env_bool("AUDITOR_WEB_VERIFY_STRICT_NEGATIVE", False)

            # Auditor 웹 교차검증은 반드시 반영하되, 검색 API/웹 LLM이 unavailable 또는
            # not_enough인 경우 로컬 evidence 매칭을 과도하게 깎지 않습니다.
            final_score = 0.82 * base_score + 0.18 * max(web_score, min(base_score, 0.92))

            if web_status in {"supported", "partial", "local_supported"} or web_result.get("pass", False):
                final_score = max(final_score, base_score, min(web_score, 1.0))
            elif web_status == "contradicted" and strict_negative:
                final_score = min(final_score, max(0.65, web_score))
            elif web_status in {"unsupported", "not_enough", "error"}:
                final_score = max(final_score, base_score)

            if web_score >= 0.75 and base_score >= 0.70 and web_result.get("pass", False):
                final_score = max(final_score, 0.75)

        if "missing-context/template/request phrase detected" in local_result.get("issues", []):
            final_score = 0.0

        contract = local_result.get("contract", {})
        if contract.get("strong_evidence_count", 0) == 0:
            final_score = min(final_score, 0.45)

        final_score = round(_clamp01(final_score), 4)

        agent_results.append(
            {
                "agent": agent,
                "passed": final_score >= PASS_THRESHOLD,
                "actual_match_ratio": final_score,
                "base_actual_match_ratio": round(_clamp01(base_score), 4),
                "pass_threshold": PASS_THRESHOLD,
                "local_evidence": local_result,
                "claim_evidence_packet": packet_result,
                "llm_judge": llm_result,
                "web_crosscheck": web_result,
            }
        )

    valuation_credit_overlay: dict[str, Any] | None = None
    try:
        valuation_credit_overlay = run_valuation_credit_overlay(
            company_dir=company_dir,
            company=company,
            opinions=opinions,
            source_context=source_context,
            agent_results=agent_results,
            audit_dir=_audit_dir(company_dir),
        )
        overlay_hints = valuation_credit_overlay.get("agent_hints") if isinstance(valuation_credit_overlay, dict) else {}
        if isinstance(overlay_hints, dict):
            for item in agent_results:
                agent_name = _normalize_agent_name(item.get("agent")) if isinstance(item, dict) else ""
                if agent_name in overlay_hints:
                    item["valuation_credit_overlay"] = overlay_hints[agent_name]
    except Exception as exc:
        valuation_credit_overlay = {
            "enabled": False,
            "error": f"valuation_credit_overlay failed: {exc}",
            "pass_fail_override": False,
        }

    min_score = min((x["actual_match_ratio"] for x in agent_results), default=0.0)
    avg_score = sum(x["actual_match_ratio"] for x in agent_results) / max(1, len(agent_results))
    failed = [x["agent"] for x in agent_results if not x["passed"]]

    return {
        "round": round_no,
        "passed": not failed,
        "pass_threshold": PASS_THRESHOLD,
        "min_actual_match_ratio": round(min_score, 4),
        "avg_actual_match_ratio": round(avg_score, 4),
        "failed_agents": failed,
        "agent_results": agent_results,
        "web_crosscheck": web_crosscheck,
        "valuation_credit_overlay": valuation_credit_overlay,
        "source_files": evidence_context.get("source_files", []),
        "web_items": evidence_context.get("web_items", []),
        "has_source_context": evidence_context.get("has_context", False),
    }


def _write_repair_requests(
    company_dir: str,
    company: str,
    audit_result: dict[str, Any],
    opinions: list[dict[str, Any]],
) -> dict[str, str]:
    base = _audit_dir(company_dir) / "agent_repair_inbox"
    base.mkdir(parents=True, exist_ok=True)

    by_agent = _latest_by_agent(opinions)
    paths: dict[str, str] = {}

    for item in audit_result.get("agent_results", []):
        if item.get("passed"):
            continue

        agent = str(item.get("agent") or "")
        local = item.get("local_evidence", {})
        contract = local.get("contract", {})
        web_crosscheck = item.get("web_crosscheck", {})

        payload = {
            "repair_schema_version": "first_auditor_v4_with_web_crosscheck",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "company_dir": company_dir,
            "company": company,
            "target_agent": agent,
            "pass_condition": f"actual_match_ratio >= {PASS_THRESHOLD:.0%}",
            "current_actual_match_ratio": item.get("actual_match_ratio"),
            "local_issues": local.get("issues", []),
            "contract": contract,
            "claim_scores": local.get("claim_scores", []),
            "llm_reason": item.get("llm_judge", {}).get("reason"),
            "unsupported_claims": item.get("llm_judge", {}).get("unsupported_claims", []),
            "web_crosscheck": {
                "score": web_crosscheck.get("score"),
                "pass": web_crosscheck.get("pass"),
                "reason": web_crosscheck.get("reason"),
                "unsupported_claims": web_crosscheck.get("unsupported_claims", []),
            },
            "current_opinion_json": by_agent.get(agent, {}),
            "required_fix": [
                "각 핵심 주장마다 evidence_id를 반드시 붙이세요.",
                "evidence_id는 evidences 배열 안에 실제 존재해야 합니다.",
                "source_type이 agent_output_unverified, llm_only, self_generated인 근거는 실제 근거로 인정하지 않습니다.",
                "수치 주장에는 기간, 단위, 원천값을 함께 넣으세요.",
                "공시, 재무 CSV, 가격 CSV, RSS/뉴스 스니펫, 공식 문서에서 확인 가능한 주장만 남기세요.",
                "확인 불가능한 고객사, 계약, 수주, 전망 수치는 삭제하거나 '확인 필요'로 낮추세요.",
                "웹/공개 검색 스니펫에서 직접 확인되지 않는 과잉 표현은 제거하세요.",
                "템플릿 문장이나 사용자에게 입력을 요구하는 문장은 최종 JSON에 넣지 마세요.",
            ],
            "expected_minimum_shape": {
                "claims": [
                    {"claim": "검증 가능한 핵심 주장", "evidence_ids": ["agent.ev.001"]}
                ],
                "evidences": [
                    {
                        "evidence_id": "agent.ev.001",
                        "source_type": "financial | price | rss | news | filing | official | macro | technology",
                        "source": "원천 파일명 또는 URL 또는 데이터셋명",
                        "metric": "수치명 또는 근거명",
                        "value": None,
                        "unit": None,
                        "period": None,
                        "snippet": "근거 원문 또는 원천값 요약",
                    }
                ],
            },
        }

        path = base / f"{agent}_repair_request.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        paths[agent] = str(path)

    return paths


def _persist_round(company_dir: str, row: dict[str, Any]) -> Path:
    audit_dir = _audit_dir(company_dir)

    log_path = audit_dir / "first_auditor_log.jsonl"
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

    receipt_path = audit_dir / "first_auditor_receipt.json"
    receipt_path.write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding="utf-8")
    return receipt_path


def _build_web_crosscheck_summary(audit_result: dict[str, Any] | None) -> dict[str, Any] | None:
    """_audit_once() 결과에서 Chair 전달용 웹 검증 요약을 만듭니다."""
    if not isinstance(audit_result, dict):
        return None

    raw_web_crosscheck = audit_result.get("web_crosscheck")
    normalized = _normalize_web_agent_results(raw_web_crosscheck) if isinstance(raw_web_crosscheck, dict) else {}

    if not normalized:
        agent_results = audit_result.get("agent_results")
        if isinstance(agent_results, list):
            for item in agent_results:
                if not isinstance(item, dict):
                    continue
                agent = _normalize_agent_name(item.get("agent"))
                if not agent:
                    continue
                web_item = item.get("web_crosscheck")
                normalized[agent] = dict(web_item) if isinstance(web_item, dict) else {
                    "checked": False,
                    "score": None,
                    "reason": "web_crosscheck missing",
                }

    if isinstance(raw_web_crosscheck, dict):
        for item in normalized.values():
            if not isinstance(item, dict):
                continue
            score = _safe_float(item.get("score"))
            item.setdefault("checked", bool(raw_web_crosscheck.get("checked")))
            item.setdefault(
                "pass",
                bool(item.get("checked") and score is not None and score >= PASS_THRESHOLD),
            )
            item.setdefault("reason", raw_web_crosscheck.get("reason"))
            item.setdefault("supported_claims", [])
            item.setdefault("unsupported_claims", [])

    if not normalized:
        return None

    checked_scores: list[float] = []
    failed_agents: list[str] = []

    for agent, web_item in normalized.items():
        score = _safe_float(web_item.get("score"))
        if web_item.get("checked") and score is not None:
            checked_scores.append(_clamp01(score))
        if web_item.get("checked") and not web_item.get("pass", True):
            failed_agents.append(agent)

    avg_score = round(sum(checked_scores) / max(1, len(checked_scores)), 4) if checked_scores else None
    min_score = round(min(checked_scores), 4) if checked_scores else None
    checked = bool(
        checked_scores
        or (isinstance(raw_web_crosscheck, dict) and raw_web_crosscheck.get("checked"))
    )

    return {
        "checked": checked,
        "avg_score": avg_score,
        "min_score": min_score,
        "failed_agents": failed_agents,
        "agent_results": normalized,
        "raw": raw_web_crosscheck,
    }


def _attach_web_verification_to_opinions(
    opinions: list[dict[str, Any]],
    web_crosscheck: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """웹 검증 결과를 각 agent opinion에 붙여 Chair가 안전 claim만 쓰게 합니다."""
    if not isinstance(opinions, list):
        return []

    agent_results = _normalize_web_agent_results(web_crosscheck)
    if not agent_results:
        agent_results = _normalize_web_agent_results((web_crosscheck or {}).get("raw") if isinstance(web_crosscheck, dict) else None)
    if not agent_results and isinstance(web_crosscheck, dict):
        raw_agent_results = web_crosscheck.get("agent_results")
        if isinstance(raw_agent_results, dict):
            agent_results = {str(k): v for k, v in raw_agent_results.items() if isinstance(v, dict)}

    if not agent_results:
        return opinions

    patched: list[dict[str, Any]] = []
    for opinion in opinions:
        if not isinstance(opinion, dict):
            continue

        agent_name = _extract_agent_name(opinion)
        web_agent = agent_results.get(agent_name) or {}
        supported = web_agent.get("supported_claims") or []
        unsupported = web_agent.get("unsupported_claims") or []

        new_opinion = dict(opinion)
        new_opinion["web_verification"] = {
            "checked": web_agent.get("checked"),
            "pass": web_agent.get("pass"),
            "score": web_agent.get("score"),
            "claim_count": web_agent.get("claim_count"),
            "reason": web_agent.get("reason"),
            "supported_claims": supported,
            "unsupported_claims": unsupported,
        }
        new_opinion["chair_safe_claims"] = [
            {
                "claim_id": item.get("claim_id"),
                "text": item.get("text"),
                "evidence_ids": item.get("evidence_ids", []),
                "verdict": item.get("verdict"),
                "score": item.get("score"),
                "reason": item.get("reason"),
                "cited_sources": item.get("cited_sources", []),
            }
            for item in supported
            if isinstance(item, dict)
        ]
        new_opinion["chair_blocked_claims"] = [
            {
                "claim_id": item.get("claim_id"),
                "text": item.get("text"),
                "verdict": item.get("verdict"),
                "score": item.get("score"),
                "reason": item.get("reason"),
            }
            for item in unsupported
            if isinstance(item, dict)
        ]
        patched.append(new_opinion)

    return patched


def run_first_auditor(
    *,
    company_dir: str,
    company: str,
    opinions: list[dict[str, Any]],
    recollect_fn: Callable[..., list[dict[str, Any]]] | None = None,
    max_rounds: int = MAX_ROUNDS,
) -> dict[str, Any]:
    """First-stage Auditor Agent.

    역할:
    1. 6개 에이전트 JSON 수집
    2. 각 JSON의 claims/evidences/evidence_id 연결성 검증
    3. Auditor 전용 LLM으로 사실 정합성 검토
    4. Web Verify LLM으로 공개정보 교차검증
    5. 실제 원천근거가 부족하면 repair_request JSON 생성
    6. 최대 max_rounds회까지 recollect_fn으로 재수집
    7. PASS_THRESHOLD 이상이면 Chair 통합 단계로 넘김
    """
    current_opinions = [op for op in opinions if isinstance(op, dict)]

    llm = _build_auditor_llm() if ENABLE_LLM_JUDGE else None
    web_verify_llm = build_web_verify_llm() if ENABLE_WEB else None

    try:
        web_receipt_info = get_web_verify_receipt_info()
    except Exception as exc:
        web_receipt_info = {"error": str(exc)}

    max_rounds = max(1, int(max_rounds or 1))

    print(
        "[First Auditor] 설정: "
        f"mode={'FAST' if FAST_MODE else 'QUALITY'}, "
        f"max_rounds={max_rounds}, "
        f"llm_judge={ENABLE_LLM_JUDGE}, "
        f"web_verify={ENABLE_WEB}, "
        f"fail_open={FAIL_OPEN}"
    )

    rounds: list[dict[str, Any]] = []
    current_web_cross: dict[str, Any] | None = None
    receipt_path = _audit_dir(company_dir) / "first_auditor_receipt.json"

    for idx in range(1, max_rounds + 1):
        result = _audit_once(
            company_dir,
            company,
            current_opinions,
            idx,
            llm,
            web_verify_llm,
        )

        current_web_cross = _build_web_crosscheck_summary(result) if ENABLE_WEB else None
        if ENABLE_WEB:
            current_opinions = _attach_web_verification_to_opinions(
                current_opinions,
                current_web_cross,
            )

        current_opinions = attach_overlay_to_opinions(
            current_opinions,
            result.get("valuation_credit_overlay") if isinstance(result, dict) else None,
        )

        repair_paths = (
            _write_repair_requests(company_dir, company, result, current_opinions)
            if not result["passed"]
            else {}
        )

        row = {
            "packet_version": "first_auditor_v4_with_web_verification_attached",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "company_dir": company_dir,
            "company": company,
            "round": idx,
            "max_rounds": max_rounds,
            "pass_threshold": PASS_THRESHOLD,
            "fast_mode": FAST_MODE,
            "auditor_llm_judge_enabled": ENABLE_LLM_JUDGE,
            "auditor_llm_enabled": llm is not None,
            "auditor_llm_model": _get_auditor_model_name() if ENABLE_LLM_JUDGE else None,
            "auditor_base_url": _get_auditor_base_url(),
            "web_check_enabled": ENABLE_WEB,
            "web_verify_info": web_receipt_info,
            "web_crosscheck": current_web_cross,
            "valuation_credit_overlay": result.get("valuation_credit_overlay") if isinstance(result, dict) else None,
            "web_crosscheck_llm_enabled": web_verify_llm is not None,
            "web_crosscheck_model": web_receipt_info.get("web_verify_llm_model"),
            "web_crosscheck_base_url": web_receipt_info.get("web_verify_base_url"),
            "web_crosscheck_key_configured": web_receipt_info.get("web_verify_key_configured"),
            "result": result,
            "repair_request_paths": repair_paths,
        }

        receipt_path = _persist_round(company_dir, row)
        rounds.append(row)

        if result["passed"]:
            print(
                f"[First Auditor] round {idx}/{max_rounds} PASS: "
                f"min_actual_match={result['min_actual_match_ratio']:.2%}, "
                f"avg_actual_match={result['avg_actual_match_ratio']:.2%}"
            )
            return {
                "passed": True,
                "fail_open": False,
                "receipt_path": str(receipt_path),
                "rounds": rounds,
                "final_round": result,
                "web_crosscheck": current_web_cross,
                "valuation_credit_overlay": result.get("valuation_credit_overlay") if isinstance(result, dict) else None,
                "opinions": current_opinions,
            }

        print(
            f"[First Auditor] round {idx}/{max_rounds} FAIL: "
            f"min_actual_match={result['min_actual_match_ratio']:.2%}, "
            f"avg_actual_match={result['avg_actual_match_ratio']:.2%}, "
            f"threshold={PASS_THRESHOLD:.0%}, "
            f"failed={', '.join(result['failed_agents'])}"
        )

        if idx < max_rounds and recollect_fn is not None:
            # 기존에는 Auditor가 FAIL이면 5개 에이전트를 모두 다시 실행했습니다.
            # 이제는 threshold 미달 에이전트만 graph.py의 recollect_fn에 넘겨 재실행합니다.
            failed_agents = [
                str(agent).strip()
                for agent in result.get("failed_agents", [])
                if str(agent).strip()
            ]
            try:
                try:
                    refreshed = recollect_fn(failed_agents)
                except TypeError:
                    # 구버전 recollect_fn 호환: 인자를 받지 않는 함수면 전체 재수집 방식으로 fallback
                    refreshed = recollect_fn()

                if refreshed:
                    current_opinions = [op for op in refreshed if isinstance(op, dict)]
            except Exception as exc:
                row["recollect_error"] = str(exc)
                _persist_round(company_dir, row)
                break

    final = rounds[-1]["result"] if rounds else {}

    if FAIL_OPEN:
        print(
            "[First Auditor] FAIL_OPEN=1 이므로 검증 실패 상태를 기록하고 Chair 단계로 진행합니다. "
            "운영 환경에서는 권장하지 않습니다."
        )
        return {
            "passed": True,
            "fail_open": True,
            "receipt_path": str(receipt_path),
            "rounds": rounds,
            "final_round": final,
            "web_crosscheck": current_web_cross,
            "valuation_credit_overlay": final.get("valuation_credit_overlay") if isinstance(final, dict) else None,
            "opinions": current_opinions,
        }

    return {
        "passed": False,
        "fail_open": False,
        "receipt_path": str(receipt_path),
        "rounds": rounds,
        "final_round": final,
        "web_crosscheck": current_web_cross,
        "valuation_credit_overlay": final.get("valuation_credit_overlay") if isinstance(final, dict) else None,
        "opinions": current_opinions,
    }