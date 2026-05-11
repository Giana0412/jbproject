from __future__ import annotations

try:
    from tech_agent.chair_section import inject_compact_tech_section
except Exception:
    inject_compact_tech_section = None

try:
    from valuation_agent.chair_section import inject_valuation_section
except Exception:
    inject_valuation_section = None

import json
import os
import re
import traceback
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

from langgraph.graph import END, START, StateGraph

from common.output_paths import agent_output_path, write_json, rel_project_path

from .adapters import (
    run_finance_for_chair,
    run_issue_for_chair,
    run_macro_for_chair,
    run_market_for_chair,
    run_tech_for_chair,
    run_valuation_for_chair,
)
from .prompts import END_MARKER, build_chair_prompt
from .state import ChairState


DEFAULT_MIN_REPORT_CHARS = 2800
DEFAULT_REPORT_MAX_TOKENS = 9000
MIN_REPORT_CHARS = int(os.getenv("CHAIR_MIN_REPORT_CHARS", str(DEFAULT_MIN_REPORT_CHARS)))
REPORT_MAX_TOKENS = int(os.getenv("CHAIR_REPORT_MAX_TOKENS", str(DEFAULT_REPORT_MAX_TOKENS)))
REPORT_MAX_RETRIES = int(os.getenv("CHAIR_REPORT_MAX_RETRIES", "2"))


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_first(*names: str, default: str = "") -> str:
    """환경변수를 우선순위대로 읽습니다.

    Chair는 하위 5개 에이전트와 다른 모델을 쓸 수 있어야 하므로
    CHAIR_LLM_* 값을 NVIDIA_PARALLEL_*보다 먼저 확인합니다.
    """
    for name in names:
        value = os.getenv(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return default


def _safe_int(value: str | None, default: int) -> int:
    try:
        if value is None or str(value).strip() == "":
            return default
        return int(str(value).strip())
    except Exception:
        return default


def _normalize_openai_base_url(base_url: str) -> str:
    return (base_url or "https://integrate.api.nvidia.com/v1").strip().rstrip("/")

OPINION_SCORE = {"매수": 1, "보유": 0, "매도": -1}
AGENT_WEIGHTS = {
    # 6-agent Chair weighting. Valuation Agent is now a normal specialist signal,
    # not a post-hoc attachment. Finance remains the largest single factor, while
    # valuation adds DCF/WACC/peer/sensitivity evidence from its own intake.
    "finance": 0.25,
    "market": 0.20,
    "tech": 0.20,
    "valuation": 0.15,
    "issue": 0.10,
    "macro": 0.10,
}
AGENT_KO = {
    "finance": "재무 분석",
    "market": "시장 분석",
    "tech": "기술 분석",
    "valuation": "가치평가 분석",
    "issue": "이슈 분석",
    "macro": "거시경제",
}
REQUIRED_REPORT_HEADINGS = [
    "## 1. 최종 추천",
    "## 2. 최종 추천 산정 근거",
    "## 3. 핵심 근거",
    "## 4. 하위 에이전트 의견 요약",
    "### 재무 분석",
    "### 시장 분석",
    "### 기술 분석",
    "### 가치평가 분석",
    "### 이슈 분석",
    "### 거시경제",
    "## 5. 충돌 지점 및 해석",
    "## 6. 주의점 및 리스크",
    "## 7. 종합 의견",
]


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        try:
            dumped = value.model_dump()
            return dumped if isinstance(dumped, dict) else {"value": dumped}
        except Exception:
            return {"value": str(value)}
    return {"value": value}


def _to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return " / ".join(_to_text(v) for v in value if _to_text(v))
    if isinstance(value, dict):
        for key in (
            "claim",
            "summary",
            "text",
            "evidence",
            "source_context",
            "content",
            "title",
            "url",
            "name",
            "reason",
            "value",
        ):
            if key in value and value.get(key) not in (None, ""):
                text = _to_text(value.get(key))
                if text:
                    return text
        try:
            return json.dumps(value, ensure_ascii=False)
        except Exception:
            return str(value)
    return str(value).strip()


def _clip(text: str, limit: int = 260) -> str:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _normalize_opinion(value: Any) -> str:
    text = _to_text(value)
    if "매수" in text or text.lower() in {"buy", "bullish"}:
        return "매수"
    if "매도" in text or text.lower() in {"sell", "bearish"}:
        return "매도"
    return "보유"


def _agent_name(opinion: dict[str, Any], default: str = "unknown") -> str:
    for key in ("agent_name", "agent", "source_agent", "name"):
        value = opinion.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
    return default


def _tag_opinion(agent_name: str, opinion: Any) -> dict[str, Any]:
    item = _as_dict(opinion)
    item["agent_name"] = agent_name
    item["agent"] = agent_name
    item["opinion"] = _normalize_opinion(item.get("opinion") or item.get("recommendation") or item.get("final_opinion"))
    item.setdefault("claims", [])
    item.setdefault("evidences", [])
    item.setdefault("source_contexts", [])
    return item


def _get_list(opinion: dict[str, Any], *keys: str) -> list[Any]:
    for key in keys:
        value = opinion.get(key)
        if value is None:
            continue
        if isinstance(value, list):
            return value
        if isinstance(value, tuple):
            return list(value)
        if isinstance(value, str) and value.strip():
            return [value]
        if isinstance(value, dict):
            return [value]
    return []


def _extract_claims(opinion: dict[str, Any], limit: int = 5) -> list[str]:
    values = _get_list(opinion, "claims", "key_claims", "findings", "insights")
    output: list[str] = []
    for value in values:
        text = _to_text(value)
        if text and text not in output:
            output.append(_clip(text, 240))
        if len(output) >= limit:
            break
    return output


def _extract_evidences(opinion: dict[str, Any], limit: int = 6) -> list[str]:
    values = _get_list(opinion, "evidences", "evidence", "sources", "source_contexts", "source_context")
    output: list[str] = []
    for value in values:
        if isinstance(value, dict):
            title = _to_text(value.get("title") or value.get("name") or value.get("source") or value.get("filename"))
            url = _to_text(value.get("url") or value.get("link"))
            label = _to_text(value.get("label") or value.get("metric"))
            content = _to_text(value.get("text") or value.get("summary") or value.get("snippet") or value.get("content") or value.get("evidence"))
            parts = [p for p in (title, label, content, url) if p]
            text = " - ".join(parts)
        else:
            text = _to_text(value)
        if text and text not in output:
            output.append(_clip(text, 300))
        if len(output) >= limit:
            break
    return output


def _extract_links(opinion: dict[str, Any], limit: int = 4) -> list[str]:
    values: list[Any] = []
    for key in ("evidences", "sources", "source_contexts", "news", "documents", "references"):
        values.extend(_get_list(opinion, key))
    links: list[str] = []
    url_pattern = re.compile(r"https?://[^\s)\]}>,]+")
    for value in values:
        if isinstance(value, dict):
            url = _to_text(value.get("url") or value.get("link") or value.get("href"))
            title = _to_text(value.get("title") or value.get("name") or value.get("source") or value.get("filename"))
            if url.startswith("http"):
                label = title or url
                line = f"[{_clip(label, 80)}]({url})"
                if line not in links:
                    links.append(line)
        text = _to_text(value)
        for url in url_pattern.findall(text):
            line = f"[{url}]({url})"
            if line not in links:
                links.append(line)
        if len(links) >= limit:
            break
    return links[:limit]


def _latest_by_agent(opinions: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for op in opinions:
        if not isinstance(op, dict):
            continue
        name = _agent_name(op)
        latest[name] = op
    return latest


SUPPLEMENTAL_FINANCE_ML_PATTERNS = [
    "ML 기반",
    "머신러닝",
    "machine learning",
    "value_ml",
    "credit_ml",
    "valuation ml",
    "credit risk ml",
    "가치평가 ML",
    "신용위험 ML",
    "Auditor ML",
    "Auditor overlay",
    "overlay focus",
    "peer anomaly",
    "DCF proxy",
    "WACC",
    "Tech-to-Value Bridge",
    "TECH_FINANCE_GAP",
    "COMMERCIALIZATION_WATCH",
    "financial modeling materials",
    "distressed debt materials",
    "fintech digital finance materials",
]


def _is_supplemental_finance_ml_text(text: Any) -> bool:
    """Finance Agent의 ML overlay 문장을 식별한다.

    이 문장들은 보고서에는 보조 판단으로 보여주지만, First Auditor 실제정보 일치율
    pass/fail 기준에는 기본적으로 넣지 않는다. 팀원이 수정한 finance_agent 자체는 건드리지 않고
    Chair 입력 단계에서만 audit용 claim/evidence를 분리한다.
    """
    t = _to_text(text).lower()
    if not t:
        return False
    return any(pattern.lower() in t for pattern in SUPPLEMENTAL_FINANCE_ML_PATTERNS)


def _filter_values_for_audit(values: list[Any]) -> tuple[list[Any], list[Any]]:
    kept: list[Any] = []
    removed: list[Any] = []
    for value in values:
        if _is_supplemental_finance_ml_text(value):
            removed.append(value)
        else:
            kept.append(value)
    return kept, removed


def _prepare_opinions_for_first_auditor(opinions: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """First Auditor 전용 의견서를 만든다.

    원본 opinions는 최종 보고서용으로 보존한다. 다만 finance의 ML 기반 신용·가치평가
    overlay는 보조 판단이므로 audit pass/fail 기준에서 제외한다.
    """
    exclude_ml = _env_bool("CHAIR_EXCLUDE_SUPPLEMENTAL_FINANCE_ML_FROM_AUDIT", True)
    audit_opinions: list[dict[str, Any]] = []
    meta: dict[str, Any] = {
        "finance_ml_excluded_from_audit": False,
        "excluded_finance_ml_items": 0,
        "policy": "finance ML overlay is report-only supplemental evidence",
    }

    for opinion in opinions:
        if not isinstance(opinion, dict):
            continue
        agent = _agent_name(opinion)
        copied = dict(opinion)
        if exclude_ml and agent == "finance":
            removed_total = 0
            for key in ("claims", "key_claims", "findings", "insights", "evidences", "evidence", "source_contexts", "sources"):
                values = _get_list(copied, key)
                if not values:
                    continue
                kept, removed = _filter_values_for_audit(values)
                if removed:
                    removed_total += len(removed)
                    copied[key] = kept
            if removed_total:
                meta["finance_ml_excluded_from_audit"] = True
                meta["excluded_finance_ml_items"] = removed_total
                copied.setdefault("audit_notes", [])
                notes = copied.get("audit_notes")
                if isinstance(notes, list):
                    notes.append(
                        f"finance ML overlay {removed_total}건은 보고서 보조 판단으로만 유지하고 First Auditor pass/fail 기준에서는 제외"
                    )
        audit_opinions.append(copied)

    return audit_opinions, meta


def _merge_auditor_metadata_into_original_opinions(
    original: list[dict[str, Any]],
    audit_result: dict[str, Any],
) -> list[dict[str, Any]]:
    """Audit는 sanitized input으로 수행하되 보고서는 원본 opinion을 사용한다."""
    agent_results = audit_result.get("agent_results") if isinstance(audit_result, dict) else {}
    output: list[dict[str, Any]] = []
    for i, opinion in enumerate(original):
        if not isinstance(opinion, dict):
            continue
        agent = _agent_name(opinion, f"agent_{i}")
        item = _tag_opinion(agent, dict(opinion))
        if isinstance(agent_results, dict) and isinstance(agent_results.get(agent), dict):
            ar = agent_results[agent]
            item["auditor_status"] = ar.get("status")
            item["auditor_actual_match"] = ar.get("actual_match")
            item["auditor_supported_count"] = len(ar.get("supported_claims") or [])
            item["auditor_unsupported_count"] = len(ar.get("unsupported_claims") or [])
        output.append(item)
    return output


def _split_finance_claims_for_report(opinion: dict[str, Any]) -> tuple[list[str], list[str], list[str]]:
    """Finance 보고서용 핵심 근거를 분리한다.

    우선순위:
    1) runner.py가 prompts.py evidence/rationale을 로컬 CSV 값과 매칭해 만든 report_core_points
    2) audit-safe claims
    3) evidence snippet/summary

    ML overlay는 표시하되 First Auditor pass/fail 기준과 분리한다.
    """
    report_points = _get_list(opinion, "report_core_points")
    report_points_text = [_clip(_to_text(v), 340) for v in report_points if _to_text(v)]

    claims = _extract_claims(opinion, 20)
    evidences = _extract_evidences(opinion, 20)

    core_claims = [c for c in claims if not _is_supplemental_finance_ml_text(c)]
    ml_claims = [c for c in claims if _is_supplemental_finance_ml_text(c)]
    ml_evidences = [e for e in evidences if _is_supplemental_finance_ml_text(e)]
    non_ml_evidences = [e for e in evidences if not _is_supplemental_finance_ml_text(e)]

    if report_points_text:
        core = report_points_text
    elif core_claims:
        core = core_claims
    else:
        core = non_ml_evidences

    return core[:12], (ml_claims + ml_evidences)[:5], evidences[:8]


def _finance_prompt_interpretation(opinion: dict[str, Any]) -> list[str]:
    supplemental = opinion.get("supplemental_finance_analysis")
    if not isinstance(supplemental, dict):
        return []

    output: list[str] = []
    summary = _to_text(supplemental.get("summary"))
    if summary:
        output.append("LLM 정성 요약: " + _clip(summary, 280))

    for value in supplemental.get("key_thesis") or []:
        text = _to_text(value)
        if text:
            output.append("주요 해석: " + _clip(text, 240))
        if len(output) >= 3:
            break
    return output[:3]


def _finance_metric_limitations(opinion: dict[str, Any]) -> list[str]:
    missing = opinion.get("missing_prompt_metrics")
    if isinstance(missing, list) and missing:
        return ["필수 지표 산출 한계: " + ", ".join(_to_text(v) for v in missing if _to_text(v))]
    return []


def _finance_summary_block(opinion: dict[str, Any]) -> str:
    decision = _normalize_opinion(opinion.get("opinion"))
    core_claims, ml_items, evidences = _split_finance_claims_for_report(opinion)
    prompt_interpretation = _finance_prompt_interpretation(opinion)
    metric_limitations = _finance_metric_limitations(opinion)

    core_block = _bullet_lines(
        core_claims,
        "매출성장률·영업이익률·ROE·FCF·부채비율·연수익률·MDD 등 prompts.py 필수 지표의 검증 근거를 추가 확인해야 합니다.",
        prefix="  - ",
    )
    interpretation_block = _bullet_lines(
        prompt_interpretation,
        "추가 정성 해석은 확인 제한 또는 미생성 상태입니다.",
        prefix="  - ",
    )
    ml_line = "; ".join(ml_items[:3]) if ml_items else "ML 기반 신용·가치평가 overlay 결과는 확인 제한 또는 미생성 상태입니다."

    limitation_items = metric_limitations + evidences[:5]
    limitation_line = "; ".join(limitation_items[:6]) if limitation_items else "재무 CSV·주식 CSV·투자경고 파일 등 원천 데이터 확인이 필요합니다."

    return (
        "### 재무 분석\n"
        f"- **의견:** {decision}\n"
        "- **핵심 근거:**\n"
        f"{core_block}\n"
        "- **재무 Agent 정성 해석:**\n"
        f"{interpretation_block}\n"
        f"- **ML 기반 보조 판단:** {ml_line}\n"
        "- **Audit 반영 원칙:** 핵심 근거는 로컬 CSV 수치와 evidence_id가 1:1로 연결된 항목을 우선 사용하고, ML 기반 보조 판단은 최종 보고서에는 표시하되 First Auditor 실제정보 일치율 pass/fail 기준에서는 제외합니다.\n"
        f"- **한계:** {limitation_line}"
    )


def _inject_finance_summary_section(report: str, opinions: list[dict[str, Any]]) -> str:
    latest = _latest_by_agent(opinions)
    finance_op = latest.get("finance", {})
    if not finance_op:
        return report
    section = _finance_summary_block(finance_op)
    pattern = r"### 재무 분석\s*.*?(?=\n### 시장 분석|\n### 기술 분석|\n## 5\.|\Z)"
    if re.search(pattern, report or "", flags=re.DOTALL):
        return re.sub(pattern, lambda _: section, report, count=1, flags=re.DOTALL)
    marker = "## 4. 하위 에이전트 의견 요약"
    if marker in report:
        return report.replace(marker, marker + "\n" + section + "\n", 1)
    return (report or "").rstrip() + "\n\n" + section + "\n"


def _build_auditor_summary(audit_result: dict[str, Any]) -> dict[str, Any]:
    if not audit_result:
        return {}
    keys = [
        "passed",
        "threshold",
        "min_actual_match",
        "avg_actual_match",
        "failed_agents",
        "receipt_path",
        "rounds",
        "web_verify",
        "llm_judge",
    ]
    summary = {k: audit_result.get(k) for k in keys if k in audit_result}
    if "agent_results" in audit_result:
        compact: dict[str, Any] = {}
        for agent, info in (audit_result.get("agent_results") or {}).items():
            if not isinstance(info, dict):
                continue
            compact[agent] = {
                "actual_match": info.get("actual_match"),
                "status": info.get("status"),
                "unsupported_count": len(info.get("unsupported_claims") or []),
                "supported_count": len(info.get("supported_claims") or []),
            }
        summary["agent_results"] = compact
    return summary


def _strip_end_marker(report: str) -> str:
    report = (report or "").strip()
    report = report.replace(END_MARKER, "").strip()
    return report


def _is_complete_report(report: str) -> tuple[bool, list[str]]:
    text = report or ""
    missing = [heading for heading in REQUIRED_REPORT_HEADINGS if heading not in text]
    if len(_strip_end_marker(text)) < MIN_REPORT_CHARS:
        missing.append(f"본문 길이 부족({len(_strip_end_marker(text))} < {MIN_REPORT_CHARS})")
    return (not missing), missing


def _weighted_decision(opinions: list[dict[str, Any]]) -> tuple[str, float, dict[str, str]]:
    latest = _latest_by_agent(opinions)
    normalized: dict[str, str] = {}
    weighted_sum = 0.0
    for agent, weight in AGENT_WEIGHTS.items():
        op = latest.get(agent, {})
        opinion = _normalize_opinion(op.get("opinion"))
        normalized[agent] = opinion
        weighted_sum += OPINION_SCORE[opinion] * weight
    if weighted_sum >= 0.25:
        base = "매수"
    elif weighted_sum <= -0.25:
        base = "매도"
    else:
        base = "보유"
    return base, weighted_sum, normalized


def _risk_adjust_decision(base: str, opinions: list[dict[str, Any]]) -> tuple[str, list[str]]:
    latest = _latest_by_agent(opinions)
    reasons: list[str] = []
    finance_text = json.dumps(latest.get("finance", {}), ensure_ascii=False)
    market_text = json.dumps(latest.get("market", {}), ensure_ascii=False)
    issue_text = json.dumps(latest.get("issue", {}), ensure_ascii=False)
    risk_text = " ".join([finance_text, market_text, issue_text])

    negative_patterns = [
        "적자",
        "마이너스",
        "영업이익률 -",
        "손실",
        "고변동",
        "변동성",
        "MDD",
        "하락",
        "공매도",
        "확인 제한",
        "unsupported",
    ]
    if any(p in risk_text for p in negative_patterns):
        reasons.append("재무·시장·이슈 영역에서 적자, 변동성, 하락 압력, 정보 검증 한계 중 일부가 확인되어 보수 조정 필요")

    if base == "매수" and reasons:
        return "보유", reasons
    if base == "보유" and "매도" in [_normalize_opinion(latest.get(a, {}).get("opinion")) for a in ("finance", "market")]:
        reasons.append("재무 또는 시장 핵심 축에서 매도 신호가 있어 하방 위험을 별도 반영")
        return "보유", reasons
    return base, reasons


def _bullet_lines(items: list[str], fallback: str, prefix: str = "- ") -> str:
    if not items:
        return f"{prefix}{fallback}"
    return "\n".join(f"{prefix}{item}" for item in items)


def _agent_summary_block(agent: str, opinion: dict[str, Any]) -> str:
    if agent == "finance":
        return _finance_summary_block(opinion)

    ko = AGENT_KO.get(agent, agent)
    decision = _normalize_opinion(opinion.get("opinion"))
    claims = _extract_claims(opinion, 4)
    evidences = _extract_evidences(opinion, 4)
    links = _extract_links(opinion, 3)

    if agent == "tech":
        evidence_line = _bullet_lines(
            claims,
            "기술 관련 정량·정성 근거가 부족하여 기술 우위의 세부 영역은 추가 확인 필요",
            prefix="  - ",
        )
        link_line = _bullet_lines(
            links or evidences[:3],
            "기술 문서의 원문 링크 또는 출처명이 충분하지 않아 세부 고객사·양산 단계 검증은 제한됨",
            prefix="  - ",
        )
        return (
            f"### {ko}\n"
            f"- **의견:** {decision}\n"
            f"- **핵심 근거:**\n{evidence_line}\n"
            f"- **출처/근거 링크:**\n{link_line}\n"
            f"- **한계:** 기술 점수나 문서 수 자체를 투자 근거로 과장하지 않고, 고객사 채택·양산 현황·매출 전환 여부는 확인 제한 사항으로 분리합니다."
        )

    claim_line = "; ".join(claims[:3]) if claims else "검증된 핵심 claim이 제한적입니다."
    evidence_line = "; ".join(evidences[:3]) if evidences else "직접 확인 가능한 evidence가 제한적입니다."
    return (
        f"### {ko}\n"
        f"- **의견:** {decision}\n"
        f"- **핵심 근거:** {claim_line}\n"
        f"- **한계:** {evidence_line}"
    )


def _build_deterministic_report(company: str, opinions: list[dict[str, Any]], audit_result: dict[str, Any] | None) -> str:
    latest = _latest_by_agent(opinions)
    base_decision, weighted_sum, normalized = _weighted_decision(opinions)
    final_decision, adjust_reasons = _risk_adjust_decision(base_decision, opinions)

    opinion_dist = "\n".join(
        f"  - {AGENT_KO.get(agent, agent)} ({agent}): {normalized.get(agent, '보유')} ({OPINION_SCORE.get(normalized.get(agent, '보유'), 0):+d})"
        for agent in AGENT_WEIGHTS
    )
    weighted_formula = " + ".join(
        f"{AGENT_KO.get(agent, agent)} {AGENT_WEIGHTS[agent]:.2f}×{OPINION_SCORE.get(normalized.get(agent, '보유'), 0):+d}"
        for agent in AGENT_WEIGHTS
    )

    all_claims: list[str] = []
    for agent in ("finance", "market", "tech", "valuation", "issue", "macro"):
        for claim in _extract_claims(latest.get(agent, {}), 3):
            if claim not in all_claims:
                all_claims.append(f"**{AGENT_KO.get(agent, agent)}:** {claim}")
        if len(all_claims) >= 5:
            break
    while len(all_claims) < 3:
        all_claims.append("검증 가능한 핵심 근거가 제한적이므로 추가 데이터 확인이 필요합니다.")

    audit_summary = _build_auditor_summary(audit_result or {})
    min_match = audit_summary.get("min_actual_match")
    avg_match = audit_summary.get("avg_actual_match")
    web_verify = audit_summary.get("web_verify")
    audit_line = ""
    if min_match is not None or avg_match is not None:
        audit_line = f" Auditor 검증에서는 min_actual_match={min_match}, avg_actual_match={avg_match}, web_verify={web_verify}로 기록되었습니다."

    blocks = [
        f"# {company} 종합 투자 보고서",
        "",
        "## 1. 최종 추천",
        f"**{final_decision}**",
        "",
        "## 2. 최종 추천 산정 근거",
        "- **하위 에이전트 의견 분포:**",
        opinion_dist,
        f"- **가중 판단:** {weighted_formula} = **{weighted_sum:+.2f}**입니다. 가중합 기준상 기본 추천은 **{base_decision}**입니다.",
        "- **보수 조정 여부:** " + (" / ".join(adjust_reasons) if adjust_reasons else "핵심 위험이 기본 추천을 뒤집을 정도로 확인되지는 않아 기본 추천을 유지했습니다.") + audit_line,
        "",
        "## 3. 핵심 근거",
        "\n".join(f"{i}. {claim}" for i, claim in enumerate(all_claims[:5], 1)),
        "",
        "## 4. 하위 에이전트 의견 요약",
        _agent_summary_block("finance", latest.get("finance", {})),
        "",
        _agent_summary_block("market", latest.get("market", {})),
        "",
        _agent_summary_block("tech", latest.get("tech", {})),
        "",
        _agent_summary_block("issue", latest.get("issue", {})),
        "",
        _agent_summary_block("macro", latest.get("macro", {})),
        "",
        "## 5. 충돌 지점 및 해석",
        "- 하위 에이전트 방향성이 모두 같지 않으면 단순 다수결이 아니라 AHP식 가중 판단으로 해석합니다.",
        "- 재무와 시장은 개별 기업의 손익·주가 변동성을 직접 반영하므로 핵심 축으로 두고, 기술·이슈·거시는 성장성 및 환경 요인으로 보조 반영합니다.",
        "- 기술 분석이 매수여도 고객사 채택, 양산, 매출 전환 근거가 부족하면 기술 점수 자체보다 검증 claim과 evidence를 우선합니다.",
        "- Macro는 개별 기업의 직접 매출·이익을 확정하지 않으므로 최종 추천을 보조하는 신호로만 사용합니다.",
        "",
        "## 6. 주의점 및 리스크",
        "- **재무 리스크:** 매출 성장과 별개로 영업이익률, 현금흐름, CAPEX, 부채비율의 방향성을 함께 확인해야 합니다.",
        "- **시장/주가 변동성 리스크:** 52주 고저점, 단기 변동률, MDD, 공매도·수급 압력은 단기 추천을 보수화할 수 있습니다.",
        "- **기술/사업화 리스크:** 기술 키워드나 점수가 높더라도 실제 고객사 채택, 양산 단계, 매출 인식이 확인되지 않으면 확인 제한으로 분리해야 합니다.",
        "- **이슈/정보 부족 리스크:** 뉴스·RSS 수집 건수 자체는 투자 근거가 아니며, 본문에서 확인 가능한 사건과 출처가 있을 때만 반영해야 합니다.",
        "",
        "## 7. 종합 의견",
        f"{company}에 대한 최종 판단은 **{final_decision}**입니다. 기본 가중합은 {weighted_sum:+.2f}로 계산되었고, 이는 하위 에이전트 의견을 AHP식으로 합산한 1차 판단입니다. 다만 최종 추천은 의견 개수보다 claims와 evidences의 품질을 우선해 조정했습니다. 재무와 시장 리스크가 강하게 확인될 경우 기술·거시의 긍정 신호는 성장성 근거로만 반영하고 즉시 매수 근거로 과장하지 않습니다. 기술 분석은 수집 문서 수나 카테고리 수가 아니라 실제 claim, 근거 링크, 고객사·양산·매출 전환 여부를 중심으로 해석해야 합니다. 따라서 현재 자료만으로는 핵심 리스크와 성장 모멘텀이 공존하며, 추가 원문 검증과 실적 확인 전까지는 보수적 판단이 필요합니다.",
    ]
    return "\n".join(blocks).strip()


def _make_llm():
    """Chair 전용 LLM을 생성합니다.

    모델 라우팅 원칙:
    - Finance/Market/Macro/Issue/Tech 5개 하위 에이전트는 기존처럼
      NVIDIA_PARALLEL_MODEL을 사용합니다.
    - Chair 최종 보고서 생성만 CHAIR_LLM_MODEL을 우선 사용합니다.
    - CHAIR_LLM_* 값이 없으면 기존 NVIDIA_PARALLEL_* 값으로 자동 fallback합니다.

    따라서 실행 그래프와 병렬 구조는 그대로 유지되고, Chair 단계의 모델만
    DeepSeek V4 Pro 같은 고품질 모델로 분리할 수 있습니다.
    """
    try:
        from langchain_openai import ChatOpenAI
    except Exception as exc:
        print(f"[Chair] langchain_openai 로드 실패 → fallback 보고서 사용: {exc}")
        return None

    provider = _env_first("CHAIR_LLM_PROVIDER", default="nvidia").lower()
    if provider not in {"nvidia", "openai_compatible", "openai-compatible", "openai"}:
        print(f"[Chair] 지원하지 않는 CHAIR_LLM_PROVIDER={provider!r} → fallback 보고서 사용")
        return None

    api_key = _env_first(
        "CHAIR_LLM_API_KEY",
        "NVIDIA_PARALLEL_API_KEY",
        "NVIDIA_API_KEY",
        "OPENAI_API_KEY",
    )
    base_url = _env_first(
        "CHAIR_LLM_BASE_URL",
        "NVIDIA_PARALLEL_BASE_URL",
        "NVIDIA_BASE_URL",
        "OPENAI_BASE_URL",
        default="https://integrate.api.nvidia.com/v1",
    )
    model = _env_first(
        "CHAIR_LLM_MODEL",
        "NVIDIA_PARALLEL_MODEL",
        "OPENAI_MODEL",
        default="qwen/qwen3.5-122b-a10b",
    )

    if not api_key:
        print("[Chair] Chair/NVIDIA API 키가 없어 fallback 보고서를 생성합니다.")
        return None

    normalized_base_url = _normalize_openai_base_url(base_url)
    timeout = _safe_int(os.getenv("CHAIR_LLM_TIMEOUT") or os.getenv("REQUEST_TIMEOUT"), 60)

    print(
        "[Chair] LLM provider=openai_compatible "
        f"base_url={normalized_base_url} model={model} "
        f"max_tokens={REPORT_MAX_TOKENS} timeout={timeout}"
    )

    kwargs: dict[str, Any] = {
        "model": model,
        "api_key": api_key,
        "base_url": normalized_base_url,
        "temperature": 0,
        "max_tokens": REPORT_MAX_TOKENS,
        "timeout": timeout,
    }

    try:
        return ChatOpenAI(**kwargs)
    except TypeError:
        kwargs.pop("timeout", None)
        try:
            return ChatOpenAI(**kwargs)
        except TypeError:
            kwargs.pop("max_tokens", None)
            return ChatOpenAI(**kwargs)


def _invoke_llm(llm: Any, prompt: str) -> str:
    result = llm.invoke(prompt)
    content = getattr(result, "content", result)
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                parts.append(str(item.get("text") or item.get("content") or item))
            else:
                parts.append(str(item))
        return "\n".join(parts).strip()
    return str(content).strip()


def _extract_final_recommendation(report: str) -> str:
    """Best-effort extraction of Chair final opinion from the markdown report."""
    text = str(report or "")
    head = text[:2000]
    # Prefer explicit Korean opinion labels near the top of the report.
    for label in ("매수", "보유", "매도"):
        if re.search(rf"(최종\s*추천|최종\s*의견|추천|의견)[^\n]{{0,80}}{label}", head):
            return label
    for label in ("매수", "보유", "매도"):
        if label in head:
            return label
    return "보유"


def _write_report(company_dir: str, report: str) -> Path:
    path = agent_output_path(company_dir, "chair", f"{company_dir}_chair_report.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report, encoding="utf-8")
    return path


def _write_chair_json(company_dir: str, payload: dict[str, Any]) -> dict[str, str]:
    """Save Chair result JSON under data/<field>/<company>/chair/.

    This is the canonical JSON artifact used by downstream checks.  The same
    payload is saved in two names for compatibility:
      - <slug>_chair.json
      - <slug>_chair_agent_packet.json
    """
    primary = agent_output_path(company_dir, "chair", f"{company_dir}_chair.json")
    packet = agent_output_path(company_dir, "chair", f"{company_dir}_chair_agent_packet.json")
    payload = dict(payload)
    payload.setdefault("output_files", {}).update({
        "chair_json": rel_project_path(primary),
        "chair_agent_packet_json": rel_project_path(packet),
    })
    write_json(primary, payload)
    write_json(packet, payload)
    return {
        "chair_json": rel_project_path(primary),
        "chair_agent_packet_json": rel_project_path(packet),
    }



def _chair_csv_env(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    items: list[str] = []
    for chunk in str(raw).replace(";", ",").split(","):
        item = chunk.strip()
        if item:
            items.append(item)
    return items


def data_intake_node(state: ChairState) -> dict[str, Any]:
    # Chair full-cycle gate:
    # Data Intake -> finance/issue/macro/market/tech -> Auditor -> Chair report
    #
    # Default is ON because intake is the automation layer that refreshes or
    # reuses latest data before each specialist agent runs.
    #
    # Controls:
    #   CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS=0 : default OFF unless --run-intake is passed
    #   CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS=1 : force skip
    #   CHAIR_DATA_INTAKE_AGENTS=macro,market,issue,finance,tech,valuation
    #   CHAIR_TECH_INTAKE_SKIP_AGENT=1 : collect/update Tech data only, then Chair tech node runs Tech Agent

    env_default = _env_bool("CHAIR_RUN_DATA_INTAKE_BEFORE_AGENTS", True)
    run_flag = bool(state.get("run_data_intake")) or env_default

    if _env_bool("CHAIR_DISABLE_DATA_INTAKE_BEFORE_AGENTS", False):
        run_flag = False

    if not run_flag:
        return {
            "data_intake_result": {
                "status": "SKIPPED",
                "reason": "chair data intake disabled",
            }
        }

    agents = _chair_csv_env("CHAIR_DATA_INTAKE_AGENTS", "macro,market,issue,finance,tech,valuation")
    field = os.getenv("CHAIR_DATA_INTAKE_FIELD", "반도체")

    # Tech Intake can itself run main.py tech. During Chair cycle we do NOT
    # want to run Tech Agent twice. Intake should prepare templates/KIPRIS/IP
    # artifacts, and the Chair graph's tech node should run the actual Tech Agent.
    tech_skip_agent = _env_bool("CHAIR_TECH_INTAKE_SKIP_AGENT", True)
    tech_skip_network = _env_bool(
        "CHAIR_TECH_INTAKE_SKIP_NETWORK",
        _env_bool("TECH_INTAKE_SKIP_NETWORK", False),
    )
    tech_force_fetch = _env_bool(
        "CHAIR_TECH_INTAKE_FORCE_FETCH",
        _env_bool("TECH_INTAKE_FORCE_FETCH", False),
    )

    print("[Chair] Data Intake 선행 실행 중...")
    print(f"[Chair] Data Intake agents={agents}")
    print(
        "[Chair] Tech Intake options: "
        f"skip_agent={tech_skip_agent}, "
        f"skip_network={tech_skip_network}, "
        f"force_fetch={tech_force_fetch}"
    )

    try:
        from data_intake.runner import run_data_intake

        try:
            result = run_data_intake(
                company_dir=state["company_dir"],
                company=state["company"],
                field=field,
                agents=agents,
                continue_on_error=True,
                tech_skip_agent=tech_skip_agent,
                tech_skip_network=tech_skip_network,
                tech_force_fetch=tech_force_fetch,
            )
        except TypeError as exc:
            # Compatibility fallback for older data_intake.runner signatures.
            print(f"[Chair] Data Intake 신형 인자 미지원 → 구형 호출로 재시도: {exc}")
            result = run_data_intake(
                company_dir=state["company_dir"],
                company=state["company"],
                agents=agents,
                continue_on_error=True,
            )

        status = result.get("status") if isinstance(result, dict) else type(result).__name__
        print(f"[Chair] Data Intake 완료 → status={status}")
        return {"data_intake_result": result}

    except Exception as exc:
        # Chair should not die only because intake partially failed.
        # Individual agents can still use existing data/fallbacks.
        print(f"[Chair] Data Intake 실패 → 에이전트 실행은 계속 진행: {exc}")
        return {"data_intake_result": {"status": "FAILED", "error": str(exc)}}


def finance_node(state: ChairState) -> dict[str, Any]:
    print("[Chair] finance 에이전트 실행 중...")
    try:
        opinion = run_finance_for_chair(state["company_dir"], state["company"])
    except Exception as exc:
        print(f"[Chair] finance 실패 → 보유 fallback: {exc}")
        opinion = {"opinion": "보유", "claims": [f"finance 실행 실패: {exc}"], "evidences": [], "source_contexts": []}
    tagged = _tag_opinion("finance", opinion)
    print(f"[Chair] finance 완료 → opinion: {tagged.get('opinion')}")
    return {"opinions": [tagged]}


def issue_node(state: ChairState) -> dict[str, Any]:
    print("[Chair] issue 에이전트 실행 중...")
    try:
        opinion = run_issue_for_chair(state["company_dir"], state["company"])
    except Exception as exc:
        print(f"[Chair] issue 실패 → 보유 fallback: {exc}")
        opinion = {"opinion": "보유", "claims": [f"issue 실행 실패: {exc}"], "evidences": [], "source_contexts": []}
    tagged = _tag_opinion("issue", opinion)
    print(f"[Chair] issue 완료 → opinion: {tagged.get('opinion')}")
    return {"opinions": [tagged]}


def macro_node(state: ChairState) -> dict[str, Any]:
    print("[Chair] macro 에이전트 실행 중...")
    try:
        opinion = run_macro_for_chair(state["company_dir"], state["company"])
    except Exception as exc:
        print(f"[Chair] macro 실패 → 보유 fallback: {exc}")
        opinion = {"opinion": "보유", "claims": [f"macro 실행 실패: {exc}"], "evidences": [], "source_contexts": []}
    tagged = _tag_opinion("macro", opinion)
    print(f"[Chair] macro 완료 → opinion: {tagged.get('opinion')}")
    return {"opinions": [tagged]}


def market_node(state: ChairState) -> dict[str, Any]:
    print("[Chair] market 에이전트 실행 중...")
    try:
        opinion = run_market_for_chair(state["company_dir"], state["company"])
    except Exception as exc:
        print(f"[Chair] market 실패 → 보유 fallback: {exc}")
        opinion = {"opinion": "보유", "claims": [f"market 실행 실패: {exc}"], "evidences": [], "source_contexts": []}
    tagged = _tag_opinion("market", opinion)
    print(f"[Chair] market 완료 → opinion: {tagged.get('opinion')}")
    return {"opinions": [tagged]}


def tech_node(state: ChairState) -> dict[str, Any]:
    print("[Chair] tech 에이전트 실행 중...")
    try:
        opinion = run_tech_for_chair(state["company_dir"], state["company"])
    except Exception as exc:
        print(f"[Chair] tech 실패 → 보유 fallback: {exc}")
        opinion = {"opinion": "보유", "claims": [f"tech 실행 실패: {exc}"], "evidences": [], "source_contexts": []}
    tagged = _tag_opinion("tech", opinion)
    print(f"[Chair] tech 완료 → opinion: {tagged.get('opinion')}")
    return {"opinions": [tagged]}


def valuation_node(state: ChairState) -> dict[str, Any]:
    print("[Chair] valuation 에이전트 실행 중...")
    try:
        opinion = run_valuation_for_chair(state["company_dir"], state["company"])
    except Exception as exc:
        print(f"[Chair] valuation 실패 → 보유 fallback: {exc}")
        opinion = {"opinion": "보유", "claims": [f"valuation 실행 실패: {exc}"], "evidences": [], "source_contexts": []}
    tagged = _tag_opinion("valuation", opinion)
    print(f"[Chair] valuation 완료 → opinion: {tagged.get('opinion')}")
    return {"opinions": [tagged]}


def auditor_hook_node(state: ChairState) -> dict[str, Any]:
    original_opinions = [o for o in list(state.get("opinions") or []) if isinstance(o, dict)]
    print(f"[Chair] First Auditor 시작 - 수집된 의견서: {[ _agent_name(o) for o in original_opinions ]}")

    audit_opinions, audit_input_meta = _prepare_opinions_for_first_auditor(original_opinions)
    if audit_input_meta.get("finance_ml_excluded_from_audit"):
        print(
            "[Chair] finance ML overlay는 보고서 보조 판단으로 유지하고 "
            f"First Auditor pass/fail 기준에서는 제외: {audit_input_meta.get('excluded_finance_ml_items')}건"
        )

    try:
        from auditor_agent.first_gate import run_first_auditor

        result = run_first_auditor(
            company_dir=state["company_dir"],
            company=state["company"],
            opinions=audit_opinions,
        )
    except TypeError:
        from auditor_agent.first_gate import run_first_auditor

        result = run_first_auditor(state["company_dir"], state["company"], audit_opinions)
    except Exception as exc:
        print("[Chair] First Auditor 실행 오류")
        print(traceback.format_exc())
        raise RuntimeError(f"First Auditor 실행 실패: {exc}") from exc

    if not isinstance(result, dict):
        result = _as_dict(result)
    result["audit_input_meta"] = audit_input_meta

    threshold_value = result.get("threshold")
    if threshold_value in (None, ""):
        threshold_value = os.getenv("AUDITOR_FIRST_PASS_THRESHOLD", "0.85")
    try:
        threshold_float = float(threshold_value)
    except Exception:
        threshold_float = 0.85

    print(
        "[Chair] First Auditor 결과: "
        f"passed={result.get('passed')} "
        f"min_actual_match={result.get('min_actual_match')} "
        f"threshold={threshold_float:.0%} "
        f"receipt={result.get('receipt_path') or result.get('receipt')}"
    )

    if not result.get("passed") and not _env_bool("AUDITOR_FIRST_FAIL_OPEN", False):
        failed_agents = result.get("failed_agents") or []
        raise RuntimeError(
            "First Auditor 검증 실패: "
            f"실제정보 일치율 {threshold_float:.0%} 기준 미통과. "
            f"failed_agents={failed_agents}, receipt={result.get('receipt_path') or result.get('receipt')}"
        )

    # 보고서에는 원본 opinion을 사용한다. audit_opinions는 pass/fail 전용이다.
    verified = _merge_auditor_metadata_into_original_opinions(original_opinions, result)

    return {"audited_opinions": verified, "auditor_result": result}


def final_report_node(state: ChairState) -> dict[str, Any]:
    company = state["company"]
    company_dir = state["company_dir"]
    opinions = list(state.get("audited_opinions") or state.get("opinions") or [])
    audit_result = state.get("auditor_result") or {}
    audit_summary = _build_auditor_summary(audit_result)

    print(f"[Chair] 최종 보고서 생성 중... ({len(opinions)}개 검증 의견서)")
    for op in opinions:
        if not isinstance(op, dict):
            continue
        agent = _agent_name(op)
        print(
            f"  - [{agent}] opinion={op.get('opinion')}, "
            f"auditor_status={op.get('auditor_status')}, "
            f"claims={len(_get_list(op, 'claims'))}, "
            f"evidences={len(_get_list(op, 'evidences', 'source_contexts'))}"
        )

    prompt = build_chair_prompt(company=company, opinions=opinions, auditor_summary=audit_summary)
    llm = _make_llm()
    report = ""
    if llm is not None:
        last_missing: list[str] = []
        for attempt in range(1, REPORT_MAX_RETRIES + 2):
            extra = "" if attempt == 1 else (
                "\n\n[재작성 지시]\n"
                f"이전 출력은 불완전했습니다. 누락 항목: {', '.join(last_missing)}.\n"
                "반드시 1~7번 전체 섹션과 각 하위 에이전트 소제목을 모두 작성하고, 마지막 줄에 완료 표식을 출력하세요."
            )
            try:
                candidate = _invoke_llm(llm, prompt + extra)
            except Exception as exc:
                print(f"[Chair] LLM 보고서 생성 실패 attempt={attempt}: {exc}")
                break
            complete, missing = _is_complete_report(candidate)
            report = candidate
            if complete:
                break
            last_missing = missing
            print(f"[Chair] 보고서 불완전 → 재시도 {attempt}/{REPORT_MAX_RETRIES + 1}, missing={missing}")

    report = _strip_end_marker(report)
    complete, missing = _is_complete_report(report)
    if not complete:
        print(f"[Chair] LLM 보고서가 짧거나 누락 섹션 있음 → deterministic fallback 사용: {missing}")
        report = _build_deterministic_report(company, opinions, audit_result)
        
    try:
        report = _inject_finance_summary_section(report, opinions)
        print("[Chair] 재무 분석 섹션 보조 ML 분리 반영 완료")
    except Exception as exc:
        print(f"[Chair] 재무 분석 섹션 보정 실패: {exc}")

    if inject_compact_tech_section is not None:
        try:
            report = inject_compact_tech_section(
                report,
                opinions=opinions,
                company_dir=company_dir,
                company=company,
            )
            print("[Chair] 기술 분석 compact summary 반영 완료")
        except Exception as exc:
            print(f"[Chair] 기술 분석 compact summary 반영 실패: {exc}")
    else:
        print("[Chair] tech_agent.chair_section 로드 실패: 기본 기술 섹션 유지")

    # 중요: 긴 Tech ML 표는 Chair에 붙이지 않는다.
    # - Tech Agent: workspace/outputs/<company_dir>/tech/<company_dir>_tech_full_appendix.md 생성
    # - First Auditor: Tech Agent claim/evidence 검증
    # - Chair: compact summary만 사용
    print("[Chair] Tech 상세 ML/Excel-frame 부록은 Tech Agent 산출물로 분리 유지")

    if inject_valuation_section is not None:
        try:
            report = inject_valuation_section(report, company_dir=company_dir, company=company)
            print("[Chair] Valuation Agent 보조 가치평가 섹션 반영 완료")
        except Exception as exc:
            print(f"[Chair] Valuation Agent 섹션 반영 실패: {exc}")
    else:
        print("[Chair] valuation_agent.chair_section 로드 실패: Valuation 섹션 생략")

    path = _write_report(company_dir, report)
    chair_json_files = _write_chair_json(
        company_dir,
        {
            "agent": "chair",
            "company": company,
            "company_dir": company_dir,
            "opinion": _extract_final_recommendation(report),
            "chair_report": report,
            "auditor_result": audit_result,
            "auditor_summary": audit_summary,
            "opinions": opinions,
            "output_files": {
                "chair_report_md": rel_project_path(path),
            },
        },
    )
    print(f"[Chair] 보고서 생성 완료 ({len(report)} chars)")
    print(f"[Chair] JSON 저장 완료: {chair_json_files.get('chair_json')}")
    print("\n" + "=" * 60)
    print(f" 최종 보고서 저장 완료: {path}")
    print("=" * 60 + "\n")
    print(report)

    return {"chair_report": report}


def build_chair_graph():
    graph = StateGraph(ChairState)

    graph.add_node("data_intake", data_intake_node)
    graph.add_node("finance", finance_node)
    graph.add_node("issue", issue_node)
    graph.add_node("macro", macro_node)
    graph.add_node("market", market_node)
    graph.add_node("tech", tech_node)
    graph.add_node("valuation", valuation_node)
    graph.add_node("auditor_hook", auditor_hook_node)
    graph.add_node("final_report", final_report_node)

    graph.add_edge(START, "data_intake")

    for node in ("finance", "issue", "macro", "market", "tech", "valuation"):
        graph.add_edge("data_intake", node)
        graph.add_edge(node, "auditor_hook")

    graph.add_edge("auditor_hook", "final_report")
    graph.add_edge("final_report", END)
    return graph.compile()
