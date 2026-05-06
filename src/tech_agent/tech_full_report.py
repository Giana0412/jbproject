from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from common.output_paths import agent_output_dir, agent_output_path, output_candidates, read_json_first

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


def _read_json(path: Path) -> Optional[Any]:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return None


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _clean(value: Any, limit: int = 220) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if not text:
        return "확인 제한"
    text = text.replace('"', "").replace("`", "")
    text = re.sub(r"0\s*(회|개|건)", "확인 제한", text)
    text = re.sub(r"agent_output_unverified|self_generated|unverified", "확인 제한", text, flags=re.IGNORECASE)
    return text[:limit] + ("..." if len(text) > limit else "")


def _num(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(str(value).replace(",", "").replace("%", ""))
    except Exception:
        return None


def _fmt(value: Any, digits: int = 2, suffix: str = "") -> str:
    x = _num(value)
    if x is None:
        return "확인 제한"
    if digits <= 0:
        return f"{x:,.0f}{suffix}"
    return f"{x:,.{digits}f}{suffix}"


def _fmt_score(value: Any) -> str:
    return _fmt(value, 2, "/100")


def _grade(raw: Any) -> str:
    key = str(raw or "").strip()
    if not key:
        return "확인 제한"
    label = GRADE_LABELS.get(key, key)
    return f"{label} (`{key}`)" if key in GRADE_LABELS else label


def _load_packet(company_dir: str, filename: str) -> Dict[str, Any]:
    candidates = [agent_output_dir(company_dir, "tech", root=ROOT) / filename]
    candidates.extend(output_candidates(company_dir, "tech", filename, root=ROOT))
    data = read_json_first(candidates)
    return data if isinstance(data, dict) else {}


def _first_dict(*values: Any) -> Dict[str, Any]:
    for value in values:
        if isinstance(value, dict):
            return value
    return {}


def _extract_ip_signals(ip_ml: Dict[str, Any], patent_harvest: Dict[str, Any], summary: Dict[str, Any]) -> Dict[str, Any]:
    summary_ip = summary.get("ip_quant_signals") if isinstance(summary.get("ip_quant_signals"), dict) else {}
    raw = _first_dict(ip_ml.get("raw_metrics"), ip_ml.get("raw_signals"), ip_ml.get("source_signals"), patent_harvest, summary_ip)
    normalized_records = (
        raw.get("normalized_patent_text_records")
        or raw.get("normalized_patent_records")
        or raw.get("normalized_records")
        or raw.get("normalized_record_count")
        or summary_ip.get("normalized_patent_text_records")
        or patent_harvest.get("normalized_record_count")
    )
    return {
        "normalized_patent_text_records": normalized_records,
        "company_matched_patents": raw.get("company_matched_patents") or raw.get("company_matched_records") or raw.get("company_matched_record_count") or summary_ip.get("company_matched_patents") or patent_harvest.get("company_matched_record_count"),
        "registered_patents": raw.get("registered_patents") or summary_ip.get("registered_patents") or patent_harvest.get("registered_patent_count"),
        "alive_patents": raw.get("alive_patents") or raw.get("active_patents") or summary_ip.get("alive_patents") or patent_harvest.get("alive_patent_count"),
        "recent_5y_patents": raw.get("recent_5y_patents") or summary_ip.get("recent_5y_patents") or patent_harvest.get("recent_5y_patent_count"),
        "ipc_cpc_classes": raw.get("ipc_cpc_classes") or raw.get("ipc_diversity") or summary_ip.get("ipc_cpc_classes") or patent_harvest.get("ipc_cpc_class_count"),
        "core_ipc_h01l_patents": raw.get("core_ipc_h01l_patents") or summary_ip.get("core_ipc_h01l_patents") or patent_harvest.get("core_ipc_h01l_patent_count"),
        "keyword_matches": raw.get("patent_keyword_matches") or summary_ip.get("keyword_matches") or patent_harvest.get("keyword_match_count"),
    }


def _render_excel_frame(summary: Dict[str, Any]) -> List[str]:
    rows = summary.get("excel_frame_summary") if isinstance(summary.get("excel_frame_summary"), list) else []
    lines = [
        "#### A. Excel-frame 기반 기술 항목 요약",
        "| 대분류 | 항목 | 정량화 | 핵심 근거 | 등급 | 비고 |",
        "|---|---|---|---|---|---|",
    ]
    if not rows:
        lines.append("| 확인 제한 | 확인 제한 | 정량화 가능 자료 확인 필요 | Tech Agent 실행 또는 산출물 확인 필요 | 확인 제한 | 산출물 미생성 |")
        return lines
    for row in rows[:12]:
        if not isinstance(row, dict):
            continue
        lines.append(
            "| {category} | {item} | {quantification} | {evidence} | {grade} | {note} |".format(
                category=_clean(row.get("category"), 50),
                item=_clean(row.get("item"), 60),
                quantification=_clean(row.get("quantification"), 90),
                evidence=_clean(row.get("evidence"), 130),
                grade=_clean(row.get("grade"), 40),
                note=_clean(row.get("note"), 90),
            )
        )
    return lines


def _render_business_gate(summary: Dict[str, Any]) -> List[str]:
    rows = summary.get("businessization_gate") if isinstance(summary.get("businessization_gate"), list) else []
    lines = [
        "#### B. 사업화 연결 체크",
        "| 연결 항목 | 상태 | 점수 | 직접 근거 | 간접 근거 | 확인 제한 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    if not rows:
        lines.append("| 고객 채택·양산·매출 전환·FCF/현금흐름 | 확인 제한 | 확인 제한 | 확인 제한 | 확인 제한 | 확인 제한 |")
        return lines
    for row in rows:
        if not isinstance(row, dict):
            continue
        lines.append(
            f"| {_clean(row.get('dimension'), 40)} | {_clean(row.get('status'), 40)} | {_fmt_score(row.get('score'))} | {_fmt(row.get('direct_evidence_count'), 0, '건')} | {_fmt(row.get('indirect_evidence_count'), 0, '건')} | {_fmt(row.get('limited_evidence_count'), 0, '건')} |"
        )
    return lines


def _render_ip_section(ip_ml: Dict[str, Any], ip_signals: Dict[str, Any]) -> List[str]:
    topics = ip_ml.get("dominant_topics") if isinstance(ip_ml.get("dominant_topics"), list) else []
    lines = [
        "#### C. Tech/IP Strength Index + NMF Topic Modeling",
        "| 항목 | 값 | 해석 |",
        "|---|---:|---|",
        f"| Tech/IP Strength Index | {_fmt_score(ip_ml.get('tech_ip_strength_index') or ip_ml.get('tech_ip_strength_score'))} | 특허 등록률·존속성·최근성·IPC/CPC 다양성·핵심기술 키워드 밀도 점수를 통합한 IP 강도 지표 |",
        f"| Reference Universe Percentile | {_fmt(ip_ml.get('tech_ip_strength_percentile'), 2, '%')} | reference universe 안에서의 상대적 기술/IP 위치 |",
        f"| Patent Momentum Score | {_fmt_score(ip_ml.get('patent_momentum_score'))} | 최근 특허 활동과 기술 포트폴리오 지속성 |",
        "",
        "| 원천 신호 | 값 |",
        "|---|---:|",
        f"| 정규화 특허 텍스트 레코드 | {_fmt(ip_signals.get('normalized_patent_text_records'), 0, '건')} |",
        f"| 회사 출원인/권리자 매칭 | {_fmt(ip_signals.get('company_matched_patents'), 0, '건')} |",
        f"| 등록 특허 | {_fmt(ip_signals.get('registered_patents'), 0, '건')} |",
        f"| 존속 가능 특허 | {_fmt(ip_signals.get('alive_patents'), 0, '건')} |",
        f"| 최근 5년 특허 | {_fmt(ip_signals.get('recent_5y_patents'), 0, '건')} |",
        f"| IPC/CPC 다양성 | {_fmt(ip_signals.get('ipc_cpc_classes'), 0, '개')} |",
        f"| H01L 등 핵심 IPC 특허 | {_fmt(ip_signals.get('core_ipc_h01l_patents'), 0, '건')} |",
        f"| 핵심기술 키워드 매칭 | {_fmt(ip_signals.get('keyword_matches'), 0, '회')} |",
        "",
        "| Topic | 비중/점수 | 대표 키워드 |",
        "|---|---:|---|",
    ]
    if topics:
        for topic in topics[:5]:
            if not isinstance(topic, dict):
                continue
            label = _clean(topic.get("topic_label") or topic.get("label"), 80)
            terms = topic.get("top_terms") or topic.get("terms") or []
            if isinstance(terms, list):
                term_text = ", ".join([_clean(t, 20) for t in terms[:6]])
            else:
                term_text = _clean(terms, 100)
            lines.append(f"| Topic {topic.get('topic_id', '')}: {label} | {_fmt(topic.get('weight') or topic.get('topic_weight') or topic.get('score'), 3)} | {term_text} |")
    else:
        lines.append("| 확인 제한 | 확인 제한 | NMF Topic Modeling 산출물 미생성 |")
    return lines


def _render_peer_section(peer_pct: Dict[str, Any]) -> List[str]:
    lines = [
        "#### D. Reference Universe / Peer ML 보정",
        "| 항목 | 값 | 해석 |",
        "|---|---:|---|",
        f"| Peer-adjusted Bridge Score | {_fmt_score(peer_pct.get('peer_adjusted_bridge_score'))} | peer percentile 기반 Tech-to-Value Bridge 보정 점수 |",
        f"| Peer Composite Percentile | {_fmt(peer_pct.get('peer_composite_percentile'), 2, '%')} | reference universe 내 상대 위치 |",
        f"| Peer-adjusted Grade | {_grade(peer_pct.get('peer_adjusted_grade'))} | 사업화·기술·peer 위치를 함께 반영한 판정 |",
        f"| Cluster | {_clean(peer_pct.get('cluster_name') or peer_pct.get('cluster_id'), 80)} | company-level KMeans peer group |",
        "",
        "- **활용 방식:** Reference Universe KMeans, Cosine Similarity, UMAP 2D Peer Map, Peer Percentile 결과는 Chair에서 긴 표로 반복하지 않고 Tech Agent 부록에 보관합니다.",
    ]
    return lines


def _render_diff_section(diff: Dict[str, Any]) -> List[str]:
    nearest = diff.get("nearest_peer") if isinstance(diff.get("nearest_peer"), dict) else {}
    topic = diff.get("dominant_topic") if isinstance(diff.get("dominant_topic"), dict) else {}
    unique_terms = diff.get("unique_terms") or diff.get("differentiation_keywords") or diff.get("unique_keywords") or []
    if isinstance(unique_terms, list):
        term_text = ", ".join([_clean(t, 24) for t in unique_terms[:14]])
    else:
        term_text = _clean(unique_terms, 200)
    comp = diff.get("component_scores") if isinstance(diff.get("component_scores"), dict) else {}
    lines = [
        "#### E. Technology Differentiation Score",
        "| 항목 | 값 | 해석 |",
        "|---|---:|---|",
        f"| Technology Differentiation Score | {_fmt_score(diff.get('technology_differentiation_score'))} | peer 대비 특허/IP 포트폴리오 차별성 |",
        f"| Reference Percentile | {_fmt(diff.get('technology_differentiation_percentile') or diff.get('reference_percentile') or diff.get('percentile'), 2, '%')} | 분석 universe 안에서의 상대 차별화 위치 |",
        f"| Grade | {_grade(diff.get('technology_differentiation_grade') or diff.get('grade'))} | 차별화 판정 |",
        f"| Nearest Tech Peer | {_clean(nearest.get('company_name') or diff.get('nearest_peer'), 60)} | cosine={_fmt(nearest.get('cosine_similarity'), 4)}, distance={_fmt(nearest.get('technology_distance'), 4)} |",
        f"| Dominant NMF Topic | {_clean(topic.get('topic_label') or diff.get('dominant_nmf_topic'), 90)} | topic weight={_fmt(topic.get('topic_weight') or topic.get('weight'), 4)} |",
        "",
        "| 구성 요소 | 값 |",
        "|---|---:|",
        f"| Peer uniqueness | {_fmt_score(comp.get('peer_uniqueness'))} |",
        f"| Topic distinctiveness | {_fmt_score(comp.get('topic_distinctiveness'))} |",
        f"| IPC specialization | {_fmt_score(comp.get('ipc_specialization'))} |",
        f"| Keyword uniqueness | {_fmt_score(comp.get('keyword_uniqueness'))} |",
        "",
        f"- **고유 기술어 / 차별화 키워드:** {term_text}",
    ]
    return lines


def _render_momentum_confidence(momentum: Dict[str, Any]) -> List[str]:
    pm = momentum.get("patent_momentum") if isinstance(momentum.get("patent_momentum"), dict) else {}
    conf = momentum.get("tech_to_value_evidence_confidence") or momentum.get("evidence_confidence") or {}
    if not isinstance(conf, dict):
        conf = {}
    dims = conf.get("dimensions") if isinstance(conf.get("dimensions"), dict) else {}
    lines = [
        "#### F. Patent Momentum Score + Tech-to-Value Evidence Confidence",
        "| 항목 | 값 | 해석 |",
        "|---|---:|---|",
        f"| Patent Momentum Score | {_fmt_score(pm.get('patent_momentum_score'))} | 최근 특허 활동과 IP 포트폴리오 지속성 |",
        f"| Momentum Grade | {_grade(pm.get('grade'))} | 최근성 판정 |",
        f"| Evidence Confidence | {_fmt_score(conf.get('tech_to_value_evidence_confidence_score') or conf.get('score'))} | 고객 채택·양산·매출·FCF 연결 근거의 직접성 |",
        f"| Confidence Grade | {_grade(conf.get('grade'))} | 근거 직접성 판정 |",
        "",
        "| 연결 항목 | 상태 | 점수 | 직접 | 간접 | 확인 제한 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    if dims:
        for key in ("customer_adoption", "mass_production", "revenue_conversion", "fcf_cashflow"):
            d = dims.get(key) if isinstance(dims.get(key), dict) else {}
            status = d.get("status_kr") or STATUS_LABELS.get(str(d.get("status") or ""), "확인 제한")
            lines.append(
                f"| {DIMENSION_LABELS.get(key, key)} | {status} | {_fmt_score(d.get('score'))} | {_fmt(d.get('direct_evidence_count'), 0, '건')} | {_fmt(d.get('indirect_evidence_count'), 0, '건')} | {_fmt(d.get('limited_evidence_count'), 0, '건')} |"
            )
    else:
        lines.append("| 고객 채택·양산·매출 전환·FCF/현금흐름 | 확인 제한 | 확인 제한 | 확인 제한 | 확인 제한 | 확인 제한 |")
    lines += [
        "",
        "- **보수화 원칙:** DART/IR/공시/재무 CSV 직접 수치만 강한 근거로 인정하고, agent_output·생성 보고서·2차 산출물은 감점합니다.",
    ]
    return lines


def build_tech_full_report(
    *,
    company_dir: str,
    company_name: str,
    opinion: str,
    score_report: Dict[str, Any],
    bridge: Dict[str, Any],
    patent_harvest: Dict[str, Any],
    chair_summary: Dict[str, Any],
    output_files: Dict[str, Any],
    save: bool = True,
) -> Dict[str, Any]:
    """Create a long Tech-owned appendix; Chair only receives tech_chair_summary.json.

    This function intentionally lives in tech_agent, not chair_agent.  It keeps
    Excel-frame detail and ML detail in Tech outputs so the Chair graph remains
    compact and easier for teammates to maintain.
    """
    peer_pct = _load_packet(company_dir, "tech_peer_percentile_bridge.json")
    ip_ml = _load_packet(company_dir, "tech_ip_ml.json")
    diff = _load_packet(company_dir, "tech_differentiation.json")
    momentum = _load_packet(company_dir, "tech_momentum_confidence.json")
    ip_signals = _extract_ip_signals(ip_ml, patent_harvest, chair_summary)

    lines: List[str] = [
        f"# {company_name} Tech Agent Full Appendix",
        "",
        f"- **생성 시각:** {datetime.now().isoformat(timespec='seconds')}",
        f"- **Tech 의견:** {opinion}",
        f"- **Tech Agent 원점수:** {_fmt_score(score_report.get('total_score'))}",
        f"- **Tech-to-Value Bridge:** {_fmt_score(bridge.get('score'))} / {_grade(bridge.get('grade'))}",
        "- **운영 원칙:** 이 긴 부록은 Tech Agent 산출물입니다. First Auditor는 Tech Agent의 claim/evidence를 검증하고, Chair는 `tech_chair_summary.json`의 compact summary만 요약합니다.",
        "",
        "## 1. Excel-frame / KIPRIS / Tech ML 풀버전",
        "",
    ]
    lines += _render_excel_frame(chair_summary)
    lines += [""]
    lines += _render_business_gate(chair_summary)
    lines += [""]
    lines += _render_ip_section(ip_ml, ip_signals)
    lines += [""]
    lines += _render_peer_section(peer_pct)
    lines += [""]
    lines += _render_diff_section(diff)
    lines += [""]
    lines += _render_momentum_confidence(momentum)
    lines += [
        "",
        "## 2. Chair 전달용 요약 파일",
        "| 파일 | 경로 |",
        "|---|---|",
    ]
    for key in ("chair_summary_json", "chair_summary_md", "tech_deep_dive_md"):
        value = (chair_summary.get("summary_files") or {}).get(key)
        if value:
            lines.append(f"| {key} | `{_rel_project_path(value)}` |")
    lines += [
        "",
        "## 3. 상세 산출물 위치",
        "| 구분 | 경로 |",
        "|---|---|",
    ]
    for key, value in sorted((output_files or {}).items()):
        lines.append(f"| {key} | `{_rel_project_path(value)}` |")

    report_md = "\n".join(lines).strip() + "\n"
    output_path = agent_output_path(company_dir, "tech", f"{company_dir}_tech_full_appendix.md", root=ROOT)
    meta_path = agent_output_dir(company_dir, "tech", root=ROOT) / "tech_full_appendix.json"
    payload = {
        "company": company_name,
        "company_dir": company_dir,
        "opinion": opinion,
        "path": _rel_project_path(output_path),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "purpose": "Tech-owned long appendix; Chair uses compact summary only.",
        "included_sections": [
            "Excel-frame",
            "Businessization gate",
            "Tech/IP Strength + NMF",
            "Reference Universe / Peer ML",
            "Technology Differentiation",
            "Patent Momentum + Evidence Confidence",
        ],
    }
    if save:
        _write_text(output_path, report_md)
        _write_json(meta_path, payload)
    return {"markdown": report_md, "path": _rel_project_path(output_path), "meta_path": _rel_project_path(meta_path), "payload": payload}
