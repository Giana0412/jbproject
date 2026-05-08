from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from common.output_paths import agent_output_dir, output_candidates, read_json_first

ROOT = Path(__file__).resolve().parents[2]


def _rel_project_path(value: Any) -> str:
    """Return a project-relative path string for repo portability."""
    if value is None:
        return ""
    raw = str(value).strip()
    if not raw:
        return ""
    raw = raw.replace("\\", "/")
    try:
        p = Path(raw)
        if p.is_absolute():
            return str(p.resolve().relative_to(ROOT)).replace("\\", "/")
    except Exception:
        pass
    m = re.search(r"(?:^|.*?)(data[\/].*)$", raw)
    if m:
        return m.group(1).replace("\\", "/")
    m = re.search(r"(?:^|.*?)(workspace[\/].*)$", raw)
    if m:
        return m.group(1).replace("\\", "/")
    m = re.search(r"(?:^|.*?)(src[\/].*)$", raw)
    if m:
        return m.group(1).replace("\\", "/")
    return raw.replace("\\", "/")


def _relativize_dict_paths(data: Any) -> Any:
    if isinstance(data, dict):
        return {k: _relativize_dict_paths(v) for k, v in data.items()}
    if isinstance(data, list):
        return [_relativize_dict_paths(v) for v in data]
    if isinstance(data, (str, Path)):
        s = str(data)
        if "data" in s or "workspace" in s or ":\\" in s or ":/" in s or s.startswith("/"):
            return _rel_project_path(s)
    return data


GRADE_LABELS = {
    "VALUE_CONVERSION_CONFIRMED": "가치 전환 확인형",
    "COMMERCIALIZATION_WATCH": "사업화 추적형",
    "TECH_FINANCE_GAP": "기술-재무 괴리형",
    "TECH_EVIDENCE_WEAK": "근거 보강 필요형",
    "DISTINCTIVE_TECH_LEADER": "차별화 선도형",
    "DIFFERENTIATED_TECH_POSITION": "차별화 확인형",
    "MODERATE_DIFFERENTIATION": "보통 차별화형",
    "LIMITED_DIFFERENTIATION": "차별화 제한형",
}

DIMENSION_LABELS = {
    "customer_adoption": "고객 채택",
    "mass_production": "양산",
    "revenue_conversion": "매출 전환",
    "fcf_cashflow": "FCF/현금흐름",
}

STATUS_LABELS = {
    "DIRECT_CONFIRMED": "직접 근거",
    "DIRECT_BUT_LIMITED": "직접 근거 일부",
    "INDIRECT_ONLY": "간접 근거",
    "NOT_CONFIRMED": "확인 제한",
    "CONFIRMED": "직접 근거",
    "PARTIAL": "부분 확인",
    "WEAK": "간접 근거",
}

NOISE_PATTERNS = [
    r"0\s*(회|개|건)",
    r"agent_output_unverified",
    r"self_generated",
    r"unverified",
]


def _read_json(path: Path) -> Optional[Any]:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return None


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _clean(text: Any, limit: int = 240) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if not s:
        return "확인 제한"
    # URL 끝 따옴표/괄호 깨짐 정리
    s = s.replace('"', "").replace("`", "")
    # 보고서 가독성 저해 표현 정리
    for pat in NOISE_PATTERNS:
        s = re.sub(pat, "확인 제한", s, flags=re.IGNORECASE)
    return s[:limit] + ("..." if len(s) > limit else "")


def _as_float(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(str(value).replace(",", "").replace("%", ""))
    except Exception:
        return None


def _fmt_score(value: Any, suffix: str = "/100") -> str:
    x = _as_float(value)
    if x is None:
        return "확인 제한"
    return f"{x:.2f}{suffix}"


def _fmt_num(value: Any, digits: int = 0, suffix: str = "") -> str:
    x = _as_float(value)
    if x is None:
        return "확인 제한"
    if digits <= 0:
        return f"{x:,.0f}{suffix}"
    return f"{x:,.{digits}f}{suffix}"


def _label_grade(grade: Any) -> str:
    raw = str(grade or "").strip()
    if not raw:
        return "확인 제한"
    return f"{GRADE_LABELS.get(raw, raw)}({raw})" if raw in GRADE_LABELS else raw


def _first_dict(*values: Any) -> Dict[str, Any]:
    for v in values:
        if isinstance(v, dict):
            return v
    return {}


def _load_packet(company_dir: str, filename: str) -> Dict[str, Any]:
    candidates = [agent_output_dir(company_dir, "tech", root=ROOT) / filename]
    candidates.extend(output_candidates(company_dir, "tech", filename, root=ROOT))
    data = read_json_first(candidates)
    return data if isinstance(data, dict) else {}


def _extract_excel_frame(sections: List[Dict[str, Any]], limit: int = 7) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for sec in sections or []:
        if not isinstance(sec, dict):
            continue
        category = sec.get("category") or sec.get("title") or sec.get("name") or "기술 항목"
        item = sec.get("item") or sec.get("metric_name") or sec.get("subtitle") or category
        quant = sec.get("quantification") or sec.get("quantitative_expression") or sec.get("metric_value") or sec.get("score")
        evidence = sec.get("evidence") or sec.get("basis") or sec.get("basis_text") or sec.get("summary") or sec.get("result_sentence")
        note = sec.get("note") or sec.get("limitation") or sec.get("remark")
        score = sec.get("score") or sec.get("raw_score") or sec.get("rating")
        # 5/5 남발 방지: Chair에는 정확한 5/5보다 강/중/약 해석을 우선 노출
        score_num = _as_float(score)
        if score_num is None:
            grade = "정성 확인"
        elif score_num >= 4.5:
            grade = "강"
        elif score_num >= 3.2:
            grade = "중"
        else:
            grade = "보강 필요"
        rows.append(
            {
                "category": _clean(category, 60),
                "item": _clean(item, 70),
                "quantification": _clean(quant, 100) if quant not in (None, "") else "정량화 가능 자료 확인 필요",
                "evidence": _clean(evidence, 150),
                "grade": grade,
                "note": _clean(note, 120) if note not in (None, "") else "필요 시 원천 근거 확인",
            }
        )
    return rows[:limit]


def _extract_ip_signals(ip_ml: Dict[str, Any], patent_harvest: Dict[str, Any]) -> Dict[str, Any]:
    raw = _first_dict(ip_ml.get("raw_metrics"), ip_ml.get("raw_signals"), ip_ml.get("source_signals"), patent_harvest)
    return {
        "normalized_patent_text_records": raw.get("normalized_patent_text_records") or raw.get("normalized_patent_records") or raw.get("normalized_records") or raw.get("normalized_record_count") or patent_harvest.get("normalized_record_count"),
        "company_matched_patents": raw.get("company_matched_patents") or raw.get("company_matched_records") or raw.get("company_matched_record_count") or patent_harvest.get("company_matched_record_count"),
        "registered_patents": raw.get("registered_patents") or patent_harvest.get("registered_patent_count"),
        "alive_patents": raw.get("alive_patents") or raw.get("active_patents") or patent_harvest.get("alive_patent_count"),
        "recent_5y_patents": raw.get("recent_5y_patents") or patent_harvest.get("recent_5y_patent_count"),
        "ipc_cpc_classes": raw.get("ipc_cpc_classes") or raw.get("ipc_diversity") or patent_harvest.get("ipc_cpc_class_count"),
        "core_ipc_h01l_patents": raw.get("core_ipc_h01l_patents") or patent_harvest.get("core_ipc_h01l_patent_count"),
        "keyword_matches": raw.get("patent_keyword_matches") or patent_harvest.get("keyword_match_count"),
    }


def _extract_business_gate(momentum: Dict[str, Any]) -> List[Dict[str, Any]]:
    ev = momentum.get("tech_to_value_evidence_confidence") or momentum.get("evidence_confidence") or {}
    dims = ev.get("dimensions") if isinstance(ev.get("dimensions"), dict) else {}
    rows: List[Dict[str, Any]] = []
    for key in ("customer_adoption", "mass_production", "revenue_conversion", "fcf_cashflow"):
        row = dims.get(key) if isinstance(dims.get(key), dict) else {}
        status = row.get("status_kr") or STATUS_LABELS.get(str(row.get("status") or ""), "확인 제한")
        rows.append(
            {
                "dimension": DIMENSION_LABELS.get(key, key),
                "status": status,
                "score": row.get("score"),
                "direct_evidence_count": row.get("direct_evidence_count"),
                "indirect_evidence_count": row.get("indirect_evidence_count"),
                "limited_evidence_count": row.get("limited_evidence_count"),
            }
        )
    return rows


def _extract_selected_ml(
    peer_pct: Dict[str, Any],
    ip_ml: Dict[str, Any],
    diff: Dict[str, Any],
    momentum: Dict[str, Any],
) -> Dict[str, Any]:
    pm = momentum.get("patent_momentum") or {}
    conf = momentum.get("tech_to_value_evidence_confidence") or momentum.get("evidence_confidence") or {}
    return {
        "peer_ml": {
            "peer_adjusted_bridge_score": peer_pct.get("peer_adjusted_bridge_score"),
            "peer_composite_percentile": peer_pct.get("peer_composite_percentile"),
            "peer_adjusted_grade": peer_pct.get("peer_adjusted_grade"),
            "cluster_name": peer_pct.get("cluster_name"),
        },
        "tech_ip_strength": {
            "score": ip_ml.get("tech_ip_strength_index") or ip_ml.get("tech_ip_strength_score"),
            "percentile": ip_ml.get("tech_ip_strength_percentile"),
            "patent_momentum_score": ip_ml.get("patent_momentum_score"),
            "dominant_topic": ((ip_ml.get("dominant_topics") or [{}])[0] or {}).get("topic_label") if isinstance(ip_ml.get("dominant_topics"), list) else None,
        },
        "technology_differentiation": {
            "score": diff.get("technology_differentiation_score"),
            "percentile": diff.get("technology_differentiation_percentile") or diff.get("reference_percentile") or diff.get("percentile"),
            "grade": diff.get("technology_differentiation_grade") or diff.get("grade"),
            "nearest_peer": (diff.get("nearest_peer") or {}).get("company_name") if isinstance(diff.get("nearest_peer"), dict) else diff.get("nearest_peer"),
            "dominant_topic": (diff.get("dominant_topic") or {}).get("topic_label") if isinstance(diff.get("dominant_topic"), dict) else (diff.get("dominant_topic") or diff.get("dominant_nmf_topic")),
        },
        "patent_momentum": {
            "score": pm.get("patent_momentum_score"),
            "grade": pm.get("grade"),
        },
        "evidence_confidence": {
            "score": conf.get("tech_to_value_evidence_confidence_score") or conf.get("score"),
            "grade": conf.get("grade"),
            "direct_dimension_count": conf.get("direct_dimension_count"),
        },
    }


def build_tech_chair_summary(
    *,
    company_dir: str,
    company_name: str,
    opinion: str,
    sections: List[Dict[str, Any]],
    score_report: Dict[str, Any],
    bridge: Dict[str, Any],
    patent_harvest: Dict[str, Any],
    output_files: Dict[str, Any],
) -> Dict[str, Any]:
    """Build and save compact Chair summary + detailed Tech appendix."""
    peer_pct = _load_packet(company_dir, "tech_peer_percentile_bridge.json")
    ip_ml = _load_packet(company_dir, "tech_ip_ml.json")
    diff = _load_packet(company_dir, "tech_differentiation.json")
    momentum = _load_packet(company_dir, "tech_momentum_confidence.json")

    raw_score = bridge.get("tech_agent_raw_score") or score_report.get("total_score")
    auditor_score = bridge.get("auditor_adjusted_score") or bridge.get("score")
    base_bridge_score = bridge.get("score")
    base_bridge_grade = bridge.get("grade")
    peer_score = peer_pct.get("peer_adjusted_bridge_score") or base_bridge_score
    peer_grade = peer_pct.get("peer_adjusted_grade") or base_bridge_grade

    excel_rows = _extract_excel_frame(sections, limit=7)
    ip_signals = _extract_ip_signals(ip_ml, patent_harvest)
    selected_ml = _extract_selected_ml(peer_pct, ip_ml, diff, momentum)
    business_gate = _extract_business_gate(momentum)

    primary_ml_choice = (
        "Technology Differentiation Score + Tech-to-Value Evidence Confidence"
    )
    primary_ml_reason = (
        "차별화 점수는 peer 대비 기술/IP 포트폴리오의 구별성을, Evidence Confidence는 고객 채택·양산·매출·FCF 연결 근거의 직접성을 보수적으로 확인하므로 Chair 요약에 가장 적합합니다."
    )

    summary: Dict[str, Any] = {
        "agent": "tech",
        "summary_version": "tech_compact_chair_v1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "company": company_name,
        "company_dir": company_dir,
        "opinion": opinion,
        "tech_to_value": {
            "tech_agent_raw_score": raw_score,
            "auditor_adjusted_score": auditor_score,
            "base_bridge_score": base_bridge_score,
            "base_bridge_grade": base_bridge_grade,
            "peer_adjusted_bridge_score": peer_score,
            "peer_adjusted_grade": peer_grade,
            "commercialization_watch_meaning": "기술성은 확인되지만 고객 채택·양산·매출 전환·FCF 개선까지 이어지는 연결고리를 계속 추적해야 하는 상태",
            "tech_finance_gap_meaning": "기술 포트폴리오는 존재하지만 수익성·현금흐름·재무안정성으로 전환되는 직접 근거가 약한 상태",
        },
        "excel_frame_summary": excel_rows,
        "ip_quant_signals": ip_signals,
        "selected_ml": selected_ml,
        "primary_ml_choice": primary_ml_choice,
        "primary_ml_reason": primary_ml_reason,
        "businessization_gate": business_gate,
        "chair_policy": [
            "Chair 최종 보고서에는 Tech 상세 표 전체를 붙이지 않고 compact summary만 반영합니다.",
            "상세 Excel-frame/ML 표는 Tech Agent 산출물과 부록 파일에서 확인합니다.",
            "기술 우위가 확인되어도 고객 채택·양산·매출 전환·FCF 직접 근거가 약하면 보수적으로 반영합니다.",
        ],
        "detail_files": _relativize_dict_paths(output_files),
    }

    out_dir = agent_output_dir(company_dir, "tech", root=ROOT)
    summary_json = out_dir / "tech_chair_summary.json"
    summary_md = out_dir / f"{company_dir}_tech_chair_summary.md"
    deep_dive_md = out_dir / f"{company_dir}_tech_deep_dive.md"

    _write_json(summary_json, summary)
    _write_text(summary_md, render_tech_chair_summary_md(summary))
    _write_text(deep_dive_md, render_tech_deep_dive_md(summary))

    summary["summary_files"] = {
        "chair_summary_json": _rel_project_path(summary_json),
        "chair_summary_md": _rel_project_path(summary_md),
        "tech_deep_dive_md": _rel_project_path(deep_dive_md),
    }
    # save once more with file paths included
    _write_json(summary_json, summary)
    return summary


def render_tech_chair_summary_md(summary: Dict[str, Any]) -> str:
    c = summary.get("company") or summary.get("company_dir") or "기업"
    tv = summary.get("tech_to_value") or {}
    ml = summary.get("selected_ml") or {}
    diff = ml.get("technology_differentiation") or {}
    conf = ml.get("evidence_confidence") or {}
    pm = ml.get("patent_momentum") or {}
    peer = ml.get("peer_ml") or {}
    ip = summary.get("ip_quant_signals") or {}

    lines: List[str] = [
        f"# {c} Tech Chair Compact Summary",
        "",
        "## 1. Chair 반영용 핵심 판단",
        f"- **의견:** {summary.get('opinion') or '확인 제한'}",
        f"- **Tech-to-Value:** base {_fmt_score(tv.get('base_bridge_score'))} / {_label_grade(tv.get('base_bridge_grade'))}",
        f"- **Peer-adjusted:** {_fmt_score(tv.get('peer_adjusted_bridge_score'))} / {_label_grade(tv.get('peer_adjusted_grade'))}",
        f"- **ML 우선 반영:** {summary.get('primary_ml_choice')}",
        f"- **해석:** {summary.get('primary_ml_reason')}",
        "",
        "## 2. Excel-frame 핵심 요약",
        "| 대분류 | 항목 | 정량화 | 근거 | 등급 | 비고 |",
        "|---|---|---|---|---|---|",
    ]
    for row in summary.get("excel_frame_summary") or []:
        lines.append(
            f"| {row.get('category')} | {row.get('item')} | {row.get('quantification')} | {row.get('evidence')} | {row.get('grade')} | {row.get('note')} |"
        )

    lines += [
        "",
        "## 3. 선택 ML 요약",
        "| ML 신호 | 값 | Chair 해석 |",
        "|---|---:|---|",
        f"| Technology Differentiation Score | {_fmt_score(diff.get('score'))} / {_fmt_num(diff.get('percentile'), 2, '%ile')} | peer 대비 기술/IP 포트폴리오 차별성 |",
        f"| Evidence Confidence | {_fmt_score(conf.get('score'))} | 고객 채택·양산·매출·FCF 근거의 직접성 |",
        f"| Patent Momentum | {_fmt_score(pm.get('score'))} | 최근 특허 활동의 현재성·지속성 |",
        f"| Peer-adjusted Bridge | {_fmt_score(peer.get('peer_adjusted_bridge_score'))} | Reference Universe, KMeans, Cosine Similarity, UMAP, Peer Percentile 기반 보정 |",
        "",
        "## 4. KIPRIS/IP 정량 신호",
        "| 원천 신호 | 값 |",
        "|---|---:|",
        f"| 정규화 특허 텍스트 레코드 | {_fmt_num(ip.get('normalized_patent_text_records'), 0, '건')} |",
        f"| 회사 출원인/권리자 매칭 | {_fmt_num(ip.get('company_matched_patents'), 0, '건')} |",
        f"| 등록 특허 | {_fmt_num(ip.get('registered_patents'), 0, '건')} |",
        f"| 존속 가능 특허 | {_fmt_num(ip.get('alive_patents'), 0, '건')} |",
        f"| 최근 5년 특허 | {_fmt_num(ip.get('recent_5y_patents'), 0, '건')} |",
        f"| IPC/CPC 다양성 | {_fmt_num(ip.get('ipc_cpc_classes'), 0, '개')} |",
        f"| H01L 등 핵심 IPC 특허 | {_fmt_num(ip.get('core_ipc_h01l_patents'), 0, '건')} |",
        "",
        "## 5. 사업화 연결 체크",
        "| 연결 항목 | 상태 | 점수 | 직접 | 간접 | 확인 제한 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in summary.get("businessization_gate") or []:
        lines.append(
            f"| {row.get('dimension')} | {row.get('status')} | {_fmt_score(row.get('score'))} | {_fmt_num(row.get('direct_evidence_count'), 0, '건')} | {_fmt_num(row.get('indirect_evidence_count'), 0, '건')} | {_fmt_num(row.get('limited_evidence_count'), 0, '건')} |"
        )

    lines += [
        "",
        "## 6. Chair 반영 원칙",
    ]
    for policy in summary.get("chair_policy") or []:
        lines.append(f"- {policy}")
    return "\n".join(lines).strip() + "\n"


def render_tech_deep_dive_md(summary: Dict[str, Any]) -> str:
    """A reviewer-facing appendix.  It remains outside the Chair main report."""
    c = summary.get("company") or summary.get("company_dir") or "기업"
    files = summary.get("detail_files") or {}
    lines = [
        f"# {c} Tech Deep-Dive Appendix",
        "",
        "이 파일은 Chair 최종 보고서에 길게 삽입하지 않고, Tech Agent 상세 산출물로 별도 보관합니다.",
        "",
        "## 1. Chair Compact Summary",
        render_tech_chair_summary_md(summary),
        "",
        "## 2. 원천 상세 파일 위치",
        "| 구분 | 경로 |",
        "|---|---|",
    ]
    for k, v in files.items():
        lines.append(f"| {k} | `{_rel_project_path(v)}` |")
    lines += [
        "",
        "## 3. 운영 원칙",
        "- Tech의 상세 Excel-frame, KIPRIS/IP, Peer ML, NMF, Differentiation, Momentum, Evidence Confidence는 Tech Agent 쪽에서 산출합니다.",
        "- First Auditor는 Tech Agent가 Chair에 넘긴 claim/evidence를 검증합니다.",
        "- Chair는 상세 부록을 반복 삽입하지 않고, 요약·충돌·최종 판단만 수행합니다.",
    ]
    return "\n".join(lines).strip() + "\n"
