from __future__ import annotations

import json
import os
import re
import warnings
from typing import Any

from langchain_nvidia_ai_endpoints import ChatNVIDIA

from .config import MODEL_NAME, NVIDIA_API_KEY, NVIDIA_PARALLEL_BASE_URL
from .schemas import Report


warnings.filterwarnings(
    "ignore",
    message=r"Found .* in available_models, but type is unknown.*",
    category=UserWarning,
)


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return default


def _build_chat_nvidia(
    *,
    api_key: str,
    model: str,
    base_url: str = "",
    temperature: float = 0,
) -> ChatNVIDIA:
    kwargs = {
        "model": model,
        "temperature": temperature,
        "api_key": api_key,
    }

    if base_url:
        kwargs["base_url"] = base_url

    try:
        return ChatNVIDIA(**kwargs)
    except TypeError:
        # 일부 버전에서는 base_url 인자를 직접 받지 못할 수 있어서 fallback 처리
        kwargs.pop("base_url", None)
        return ChatNVIDIA(**kwargs)


def build_llm() -> ChatNVIDIA:
    api_key = _env_first(
        "FINANCE_NVIDIA_API_KEY",
        "NVIDIA_PARALLEL_API_KEY",
        "OPENAI_API_KEY",
        default=NVIDIA_API_KEY,
    )

    if not api_key:
        raise ValueError(
            "Finance LLM API 키가 없습니다. "
            "FINANCE_NVIDIA_API_KEY 또는 NVIDIA_PARALLEL_API_KEY를 확인하세요."
        )

    model = _env_first(
        "FINANCE_NVIDIA_MODEL",
        "NVIDIA_PARALLEL_MODEL",
        "OPENAI_MODEL",
        default=MODEL_NAME,
    )

    base_url = _env_first(
        "FINANCE_NVIDIA_BASE_URL",
        "NVIDIA_PARALLEL_BASE_URL",
        "OPENAI_BASE_URL",
        default=NVIDIA_PARALLEL_BASE_URL,
    )

    return _build_chat_nvidia(
    api_key=api_key,
    model=model,
    base_url=base_url,
    temperature=0,
)


def _extract_json(text: str) -> dict:
    cleaned = text.strip().replace("```json", "```")

    if cleaned.startswith("```") and cleaned.endswith("```"):
        cleaned = cleaned[3:-3].strip()

    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        raise ValueError("응답에서 JSON 객체를 찾지 못했습니다.")

    return json.loads(match.group(0))


def _content_to_text(result: Any) -> str:
    content = result.content if hasattr(result, "content") else str(result)

    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                parts.append(str(item.get("text") or item.get("content") or item))
            else:
                parts.append(str(getattr(item, "text", item)))
        return "".join(parts)

    return str(content)


def _section_text(prompt: str, header: str) -> str:
    pattern = rf"\[{re.escape(header)}\]\s*(.*?)(?=\n\s*\[|\Z)"
    match = re.search(pattern, prompt, re.DOTALL)
    return match.group(1).strip() if match else ""


def _json_section(prompt: str, header: str, default: Any) -> Any:
    text = _section_text(prompt, header)

    if not text:
        return default

    try:
        return json.loads(text)
    except Exception:
        return default


def _num(value: Any) -> float | None:
    if value is None:
        return None

    try:
        text = str(value).replace(",", "").strip()
        if text == "" or text.lower() in {"nan", "none", "null"}:
            return None
        return float(text)
    except Exception:
        return None


def _pick(row: dict, *keys: str) -> Any:
    for key in keys:
        if key in row and row.get(key) not in ("", None):
            return row.get(key)
    return None


def _fmt_money(value: Any) -> str:
    num = _num(value)
    if num is None:
        return "확인 불가"
    return f"{num / 100_000_000:.1f}억원"


def _fmt_pct(value: Any) -> str:
    num = _num(value)
    if num is None:
        return "확인 불가"
    return f"{num:.2f}%"


def _company_name_from_prompt(prompt: str) -> str:
    company = _section_text(prompt, "기업명")
    return company.splitlines()[0].strip() if company else "확인 필요"


def _latest_finance_row(payload: Any) -> dict:
    if isinstance(payload, dict):
        rows = payload.get("finance_data") or payload.get("rows") or payload.get("data") or []
    elif isinstance(payload, list):
        rows = payload
    else:
        rows = []

    candidates = [row for row in rows if isinstance(row, dict)]
    if not candidates:
        return {}

    return max(candidates, key=lambda row: _num(row.get("year")) or -1)


def _deterministic_fallback_report(prompt: str, error: Exception | None = None) -> Report:
    company_name = _company_name_from_prompt(prompt)
    finance_payload = _json_section(prompt, "재무 데이터: 2023~2025", {})
    warning_info = _json_section(prompt, "투자경고 체크", {})

    latest = _latest_finance_row(finance_payload)

    year = _pick(latest, "year", "연도") or "최근"
    sales = _pick(latest, "sales", "매출", "매출액", "revenue")
    op = _pick(latest, "operating_income", "영업이익")
    net = _pick(latest, "net_income", "순이익", "당기순이익")
    debt = _pick(latest, "debt_ratio_%", "부채비율", "debt_ratio")
    current = _pick(latest, "current_ratio_%", "유동비율", "current_ratio")
    op_margin = _pick(latest, "operating_margin_%", "영업이익률")
    net_margin = _pick(latest, "net_margin_%", "순이익률")

    op_num = _num(op)
    net_num = _num(net)
    current_num = _num(current)

    if op_num is not None and net_num is not None and op_num > 0 and net_num > 0:
        opinion = "보유"
        confidence = 0.80
    elif (
        op_num is not None
        and net_num is not None
        and op_num < 0
        and net_num < 0
        and current_num is not None
        and current_num < 80
    ):
        opinion = "매도"
        confidence = 0.80
    else:
        opinion = "보유"
        confidence = 0.80

    err_text = ""
    if error is not None:
        err_text = str(error).replace("\n", " ")[:250]

    warning_note = None
    if isinstance(warning_info, dict) and warning_info.get("warning"):
        warning_note = warning_info.get("message") or "투자경고 관련 주의가 필요합니다."

    if latest:
        summary = (
            f"{company_name}의 {year}년 원천 재무데이터 기준 매출은 {_fmt_money(sales)}, "
            f"영업이익은 {_fmt_money(op)}, 순이익은 {_fmt_money(net)}입니다. "
            f"부채비율은 {_fmt_pct(debt)}, 유동비율은 {_fmt_pct(current)}입니다. "
            f"LLM 호출 장애 또는 응답 파싱 실패로 인해 데이터에 있는 항목만 사용한 보수적 분석입니다."
        )
    else:
        summary = (
            f"{company_name}의 재무 원천 데이터를 파싱하지 못했습니다. "
            f"LLM 호출 장애 또는 응답 파싱 실패가 발생했으며, hallucination 방지를 위해 "
            f"확인되지 않은 재무 수치는 생성하지 않았습니다."
        )

    return Report.model_validate(
        {
            "company_name": company_name,
            "industry_type": "원천 재무데이터 기반",
            "opinion": opinion,
            "confidence": confidence,
            "summary": summary,
            "key_thesis": [
                (
                    f"{year}년 매출 {_fmt_money(sales)}, 영업이익 {_fmt_money(op)}, "
                    f"순이익 {_fmt_money(net)}가 원천 재무데이터에 확인됩니다."
                )
                if latest
                else "원천 재무데이터 파싱 실패로 정량 thesis를 제한합니다.",
                (
                    f"{year}년 영업이익률 {_fmt_pct(op_margin)}, "
                    f"순이익률 {_fmt_pct(net_margin)} 기준으로 수익성 점검이 필요합니다."
                )
                if latest
                else "확인 가능한 수치 없이 임의 해석을 생성하지 않았습니다.",
            ],
            "key_risks": [
                (
                    f"부채비율 {_fmt_pct(debt)}, 유동비율 {_fmt_pct(current)} "
                    f"기준으로 재무 안정성 점검이 필요합니다."
                )
                if latest
                else "재무 수치 파싱 실패로 안정성 판단을 제한합니다.",
                "LLM 응답 대신 규칙 기반 fallback이 사용되어 해석을 보수적으로 제한했습니다.",
            ],
            "evidence": [
                {
                    "category": "financial",
                    "metric": f"{year}년 매출",
                    "value": sales,
                    "rationale": "입력 재무 데이터의 sales 값을 그대로 사용",
                },
                {
                    "category": "financial",
                    "metric": f"{year}년 영업이익",
                    "value": op,
                    "rationale": "입력 재무 데이터의 operating_income 값을 그대로 사용",
                },
                {
                    "category": "financial",
                    "metric": f"{year}년 순이익",
                    "value": net,
                    "rationale": "입력 재무 데이터의 net_income 값을 그대로 사용",
                },
                {
                    "category": "financial",
                    "metric": f"{year}년 부채비율",
                    "value": debt,
                    "rationale": "입력 재무 데이터의 debt_ratio_% 값을 그대로 사용",
                },
                {
                    "category": "financial",
                    "metric": f"{year}년 유동비율",
                    "value": current,
                    "rationale": "입력 재무 데이터의 current_ratio_% 값을 그대로 사용",
                },
                {
                    "category": "financial",
                    "metric": f"{year}년 영업이익률",
                    "value": op_margin,
                    "rationale": "입력 재무 데이터의 operating_margin_% 값을 그대로 사용",
                },
                {
                    "category": "financial",
                    "metric": f"{year}년 순이익률",
                    "value": net_margin,
                    "rationale": "입력 재무 데이터의 net_margin_% 값을 그대로 사용",
                },
                {
                    "category": "financial",
                    "metric": "fallback_reason",
                    "value": None,
                    "rationale": err_text or "LLM 응답 파싱 실패 또는 API 호출 실패",
                },
            ],
            "warning_note": warning_note,
        }
    )


def analyze_finance(prompt: str) -> Report:
    schema_guide = """
반드시 아래 스키마 형태의 JSON 객체 1개만 출력하세요.

{
  "company_name": "string",
  "industry_type": "string",
  "opinion": "매수 또는 보유 또는 매도",
  "confidence": 0.8,
  "summary": "string",
  "key_thesis": ["string", "string"],
  "key_risks": ["string", "string"],
  "evidence": [
    {
      "category": "financial 또는 price 또는 industry 또는 valuation",
      "metric": "string",
      "value": "string 또는 number 또는 null",
      "rationale": "string"
    }
  ],
  "warning_note": "string 또는 null"
}

JSON 바깥의 설명문은 출력하지 마세요.
opinion은 반드시 "매수", "보유", "매도" 중 하나만 사용하세요.
confidence가 필요하면 기본값 0.8을 사용하세요.
데이터에 없는 사실, 고객사, 계약, 수주, 전망 수치는 절대 만들지 마세요.
원천 데이터로 확인되지 않는 수치, 고객사, 신규 계약, 수주, 공장 증설, 기술 성과는 생성하지 마세요.
정보가 부족하면 보수적으로 "보유" 의견을 사용하세요.
"""

    try:
        llm = build_llm()
        result = llm.invoke(f"{prompt}\n\n{schema_guide}")

        content = _content_to_text(result)
        data = _extract_json(content)

        if "confidence" not in data or data.get("confidence") in (None, ""):
            data["confidence"] = 0.8

        return Report.model_validate(data)

    except Exception as exc:
        print(f"[Finance] LLM 호출/파싱 실패 → 원천 데이터 기반 fallback 사용: {exc}")
        return _deterministic_fallback_report(prompt, exc)