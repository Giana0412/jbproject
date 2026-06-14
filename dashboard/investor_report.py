import json
import re
from html import escape
from pathlib import Path
from textwrap import dedent
from typing import Any

import streamlit as st

from dashboard.state import get_chair_report_dir


DECISION_TONES = {
    "승인": "approved",
    "조건부 승인": "conditional",
    "추가 정보 요청": "requested",
    "부결": "rejected",
}


def _html(markup: str) -> str:
    text = dedent(markup).strip()
    return re.sub(r"\n[ \t]+(?=<)", "\n", text)


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _rank_number(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    match = re.search(r"\d+", str(value or ""))
    return int(match.group(0)) if match else None


def _brief_text(value: Any, max_chars: int = 170) -> str:
    text = _clean_text(value)
    if len(text) <= max_chars:
        return text

    sentences = re.split(r"(?<=[.!?。])\s+", text)
    summary = ""
    for sentence in sentences:
        candidate = f"{summary} {sentence}".strip()
        if len(candidate) > max_chars:
            break
        summary = candidate

    if not summary:
        summary = text[:max_chars].rstrip()
    return summary.rstrip("., ") + "..."


def _nested(data: dict[str, Any], *keys: str) -> Any:
    value: Any = data
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _chair_handoff(data: dict[str, Any]) -> dict[str, Any]:
    value = data.get("chair_handoff")
    return value if isinstance(value, dict) else {}


def _dashboard_payload(data: dict[str, Any]) -> dict[str, Any]:
    value = data.get("dashboard_payload")
    return value if isinstance(value, dict) else {}


def _overview(data: dict[str, Any]) -> dict[str, Any]:
    value = _nested(_dashboard_payload(data), "company_overview_and_overall_opinion")
    return value if isinstance(value, dict) else {}


def _first_ranked(items: list[Any], rank: int) -> dict[str, Any]:
    for item in items:
        if isinstance(item, dict) and _rank_number(item.get("rank")) == rank:
            return item
    return {}


def _ranked_items(items: list[Any], ranks: set[int]) -> list[dict[str, Any]]:
    rows = [
        item
        for item in items
        if isinstance(item, dict) and (_rank_number(item.get("rank")) in ranks)
    ]
    return sorted(rows, key=lambda item: _rank_number(item.get("rank")) or 99)


@st.cache_data(show_spinner=False)
def load_report_data(company_dir: Path, company_name: str) -> tuple[dict[str, Any], str]:
    json_path = company_dir / f"{company_name}_chair.json"
    if not json_path.exists():
        json_files = sorted(
            company_dir.glob("*_chair.json"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        json_path = json_files[0] if json_files else json_path

    data: dict[str, Any] = {}
    if json_path.exists():
        with open(json_path, encoding="utf-8") as f:
            data = json.load(f)

    report_path = company_dir / f"{company_name}_chair_report.md"
    if not report_path.exists():
        report_files = sorted(
            company_dir.glob("*_chair_report.md"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        report_path = report_files[0] if report_files else report_path

    report_markdown = report_path.read_text(encoding="utf-8") if report_path.exists() else ""
    return data, report_markdown


def _markdown_section(markdown: str, title: str) -> str:
    if not markdown:
        return ""

    pattern = re.compile(rf"^##\s+\d+\.\s+{re.escape(title)}\s*$")
    lines = markdown.splitlines()
    captured: list[str] = []
    in_section = False
    for line in lines:
        stripped = line.strip()
        if pattern.match(stripped):
            in_section = True
            continue
        if in_section and stripped.startswith("## "):
            break
        if in_section:
            captured.append(line)
    return "\n".join(captured).strip()


def _markdown_first_paragraph(markdown: str, title: str) -> str:
    section = _markdown_section(markdown, title)
    for block in re.split(r"\n\s*\n", section):
        cleaned = _clean_text(re.sub(r"^#+\s*", "", block))
        if cleaned and not cleaned.startswith("- "):
            return cleaned
    return ""


def _final_review_opinion(data: dict[str, Any], report_markdown: str) -> str:
    handoff = _chair_handoff(data)
    one_line = (
        _nested(handoff, "final_review_opinion", "one_line")
        or _overview(data).get("one_line")
        or data.get("one_line")
    )
    return _brief_text(one_line or _markdown_first_paragraph(report_markdown, "최종 심사의견"), 220)


def _priority_ranking(data: dict[str, Any]) -> list[dict[str, Any]]:
    handoff = _chair_handoff(data)
    ranking = (
        _nested(handoff, "recommended_affiliate", "priority_ranking")
        or data.get("priority_ranking")
        or []
    )
    rows = [item for item in _as_list(ranking) if isinstance(item, dict)]
    return sorted(rows, key=lambda item: _rank_number(item.get("rank")) or 99)


def _raw_decision_label(data: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    handoff = _chair_handoff(data)
    value = handoff.get("decision_label") or data.get("decision_label")
    if isinstance(value, dict):
        return _clean_text(value.get("label")), value
    if value:
        return _clean_text(value), {}
    return _clean_text(_overview(data).get("decision_label")), {}


def _decision_status(data: dict[str, Any]) -> tuple[str, str, list[str], list[str]]:
    raw_label, detail = _raw_decision_label(data)
    lower_label = raw_label.lower()
    if "reject" in lower_label or "부결" in raw_label or "반려" in raw_label:
        normalized = "부결"
    elif "conditional" in lower_label or "조건" in raw_label:
        normalized = "조건부 승인"
    elif (
        "additional" in lower_label
        or "request" in lower_label
        or "유보" in raw_label
        or "보완" in raw_label
    ):
        normalized = "추가 정보 요청"
    elif "approved" in lower_label or "승인" in raw_label:
        normalized = "승인"
    else:
        normalized = raw_label or "판단 정보 없음"

    reasons = [_brief_text(item, 130) for item in _as_list(detail.get("reasons")) if _clean_text(item)]
    if not reasons and detail.get("reason"):
        reasons = [_brief_text(detail.get("reason"), 130)]

    conditions = [_brief_text(item, 120) for item in _as_list(detail.get("conditions")) if _clean_text(item)]
    return normalized, raw_label, reasons[:3], conditions[:3]


def _core_evidence_rank_one(data: dict[str, Any]) -> dict[str, Any]:
    evidence = _chair_handoff(data).get("core_evidence") or data.get("core_evidence") or []
    return _first_ranked(_as_list(evidence), 1)


def _major_risk_rank_one(data: dict[str, Any]) -> dict[str, Any]:
    risks = _chair_handoff(data).get("key_risks") or data.get("key_risks") or []
    return _first_ranked(_as_list(risks), 1)


def _requested_materials(data: dict[str, Any]) -> list[dict[str, Any]]:
    materials = (
        _chair_handoff(data).get("additional_requested_materials")
        or data.get("additional_requested_materials")
        or []
    )
    return _ranked_items(_as_list(materials), {1, 2, 3})


def _first_affiliate_fit(data: dict[str, Any]) -> dict[str, Any]:
    payload = _dashboard_payload(data)
    tabs = payload.get("affiliate_fit_tabs") or data.get("affiliate_fit_tabs") or []
    if not tabs:
        tabs = _chair_handoff(data).get("affiliate_review_points") or []
    rows = [item for item in _as_list(tabs) if isinstance(item, dict)]
    return rows[0] if rows else {}


def _card(title: str, body: str, extra_class: str = "") -> str:
    return _html(
        f"""
        <section class="summary-card {extra_class}">
            <h2>{escape(title)}</h2>
            {body}
        </section>
        """
    )


def _empty(message: str) -> str:
    return f'<div class="summary-empty">{escape(message)}</div>'


def _list_html(items: list[str], ordered: bool = False) -> str:
    clean_items = [item for item in items if _clean_text(item)]
    if not clean_items:
        return _empty("표시할 요약 정보가 없습니다.")

    tag = "ol" if ordered else "ul"
    body = "".join(f"<li>{escape(item)}</li>" for item in clean_items)
    return f'<{tag} class="summary-list">{body}</{tag}>'


def _final_review_card(data: dict[str, Any], report_markdown: str) -> str:
    opinion = _final_review_opinion(data, report_markdown)
    body = (
        f'<p class="summary-lead">{escape(opinion)}</p>'
        if opinion
        else _empty("최종 심사의견을 찾을 수 없습니다.")
    )
    return _card("최종 심사의견", body, "summary-card-primary")


def _recommended_affiliate_card(data: dict[str, Any]) -> str:
    rows = _priority_ranking(data)
    if not rows:
        return _card("추천 계열사", _empty("추천 계열사 순위를 찾을 수 없습니다."))

    row_html = []
    for item in rows:
        rank = _clean_text(item.get("rank")) or "순위 미정"
        affiliate = _clean_text(item.get("affiliate")) or "계열사 미정"
        reason = _brief_text(item.get("reason"), 150)
        review_method = _brief_text(item.get("review_method"), 90)
        detail_parts = [part for part in (reason, review_method) if part]
        detail = " ".join(detail_parts) or "요약 사유가 없습니다."
        row_html.append(
            _html(
                f"""
                <div class="summary-rank-row">
                    <span class="summary-rank-badge">{escape(rank)}</span>
                    <div>
                        <strong>{escape(affiliate)}</strong>
                        <p>{escape(detail)}</p>
                    </div>
                </div>
                """
            )
        )

    return _card("추천 계열사", f'<div class="summary-rank-list">{"".join(row_html)}</div>')


def _decision_status_card(data: dict[str, Any]) -> str:
    normalized, raw_label, reasons, conditions = _decision_status(data)
    tone = DECISION_TONES.get(normalized, "requested")
    raw = f'<span class="summary-muted">원문 판단: {escape(raw_label)}</span>' if raw_label and raw_label != normalized else ""

    details = []
    if reasons:
        details.append("<h3>판단 근거</h3>" + _list_html(reasons))
    if conditions:
        details.append("<h3>전제 조건</h3>" + _list_html(conditions))

    body = _html(
        f"""
        <div class="decision-line">
            <span class="decision-badge {tone}">{escape(normalized)}</span>
            {raw}
        </div>
        {"".join(details) if details else _empty("판단 사유 또는 조건 정보가 없습니다.")}
        """
    )
    return _card("결정 상태", body)


def _key_evidence_card(data: dict[str, Any]) -> str:
    evidence = _core_evidence_rank_one(data)
    if not evidence:
        return _card("핵심 근거", _empty("1순위 핵심 근거를 찾을 수 없습니다."))

    title = _clean_text(evidence.get("title"))
    implication = _brief_text(evidence.get("review_implication"), 170)
    agent_details = [
        item for item in _as_list(evidence.get("agent_evidence_details")) if isinstance(item, dict)
    ]

    details_html = []
    for item in agent_details:
        agent_name = _clean_text(item.get("agent_name") or item.get("agent") or "Agent")
        summary = _brief_text(item.get("summary"), 170)
        if not summary:
            continue
        details_html.append(
            _html(
                f"""
                <div class="evidence-row">
                    <strong>{escape(agent_name)}</strong>
                    <p>{escape(summary)}</p>
                </div>
                """
            )
        )

    body = _html(
        f"""
        <p class="summary-section-note">{escape(title)}</p>
        {"".join(details_html) if details_html else _empty("Agent별 핵심 근거 요약이 없습니다.")}
        {f'<p class="summary-implication">{escape(implication)}</p>' if implication else ""}
        """
    )
    return _card("핵심 근거", body)


def _major_risk_card(data: dict[str, Any]) -> str:
    risk = _major_risk_rank_one(data)
    if not risk:
        return _card("주요 리스크", _empty("1순위 주요 리스크를 찾을 수 없습니다."))

    items = []
    risk_text = _brief_text(risk.get("risk"), 180)
    impact = _brief_text(risk.get("review_impact"), 160)
    response = _brief_text(risk.get("required_response"), 160)
    if risk_text:
        items.append(f"리스크: {risk_text}")
    if impact:
        items.append(f"심사 영향: {impact}")
    if response:
        items.append(f"필요 대응: {response}")

    title = _clean_text(risk.get("title"))
    body = _html(
        f"""
        {f'<p class="summary-section-note">{escape(title)}</p>' if title else ""}
        {_list_html(items)}
        """
    )
    return _card("주요 리스크", body)


def _requested_materials_card(data: dict[str, Any]) -> str:
    materials = _requested_materials(data)
    if not materials:
        return _card("추가 요청자료", _empty("1~3순위 추가 요청자료를 찾을 수 없습니다."))

    rows = []
    for item in materials:
        rank = _rank_number(item.get("rank"))
        material = _brief_text(item.get("material"), 120)
        reason = _brief_text(item.get("reason"), 120)
        if material:
            rows.append(f"{rank}순위. {material}" + (f" - {reason}" if reason else ""))
    return _card("추가 요청자료", _list_html(rows, ordered=False))


def _affiliate_points_card(data: dict[str, Any]) -> str:
    affiliate = _first_affiliate_fit(data)
    if not affiliate:
        return _card("계열사별 검토 포인트", _empty("계열사별 검토 포인트를 찾을 수 없습니다."))

    name = _clean_text(affiliate.get("affiliate"))
    status = _clean_text(affiliate.get("review_status"))
    points = [_brief_text(item, 140) for item in _as_list(affiliate.get("key_check_items"))]
    header_parts = [part for part in (name, status) if part]
    body = _html(
        f"""
        {f'<p class="summary-section-note">{" / ".join(escape(part) for part in header_parts)}</p>' if header_parts else ""}
        {_list_html(points)}
        """
    )
    return _card("계열사별 검토 포인트", body)


def _render_empty_state(selected_sector: str) -> None:
    st.markdown(
        _html(
            f"""
            <main class="main-shell investor-shell report-summary-shell">
                <div class="summary-header">
                    <div class="selection-row">
                        <span class="selection-pill neutral">{escape(selected_sector or "분야 미선택")}</span>
                    </div>
                    <h1 class="page-title">보고서 요약</h1>
                    <p class="page-copy">사이드바에서 기업을 선택하면 Chair 요약 보고서가 표시됩니다.</p>
                </div>
            </main>
            """
        ),
        unsafe_allow_html=True,
    )


def render_investor_report() -> None:
    selected_sector = st.session_state.selected_sector or ""
    selected_company_name = st.session_state.company_name or ""
    company_dir = get_chair_report_dir()

    if company_dir is None or not selected_company_name:
        _render_empty_state(selected_sector)
        return

    data, report_markdown = load_report_data(company_dir, selected_company_name)
    if not data:
        _render_empty_state(selected_sector)
        return

    cards = [
        _final_review_card(data, report_markdown),
        _recommended_affiliate_card(data),
        _decision_status_card(data),
        _key_evidence_card(data),
        _major_risk_card(data),
        _requested_materials_card(data),
        _affiliate_points_card(data),
    ]

    st.markdown(
        _html(
            f"""
            <main class="main-shell investor-shell report-summary-shell">
                <header class="summary-header">
                    <div class="selection-row">
                        <span class="selection-pill neutral">{escape(selected_sector)}</span>
                    </div>
                    <h1 class="page-title">{escape(selected_company_name)} 보고서 요약</h1>
                    <p class="page-copy">Chair 최종 심사의견을 경영진 검토용으로 간결하게 정리했습니다.</p>
                </header>
                <div class="summary-grid">
                    {"".join(cards)}
                </div>
            </main>
            """
        ),
        unsafe_allow_html=True,
    )
