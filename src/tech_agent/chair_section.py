from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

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


def _read_json(path: Path) -> Optional[Any]:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return None


def _clean(text: Any, limit: int = 180) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if not s:
        return "확인 제한"
    s = s.replace('"', "").replace("`", "")
    s = re.sub(r"0\s*(회|개|건)", "확인 제한", s)
    s = re.sub(r"agent_output_unverified|self_generated|unverified", "확인 제한", s, flags=re.IGNORECASE)
    return s[:limit] + ("..." if len(s) > limit else "")


def _num(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(str(value).replace(",", "").replace("%", ""))
    except Exception:
        return None


def _fmt_score(value: Any, suffix: str = "/100") -> str:
    x = _num(value)
    return "확인 제한" if x is None else f"{x:.2f}{suffix}"


def _fmt_pct(value: Any) -> str:
    x = _num(value)
    return "확인 제한" if x is None else f"{x:.2f}%"


def _fmt_count(value: Any, suffix: str = "건") -> str:
    x = _num(value)
    return "확인 제한" if x is None else f"{x:,.0f}{suffix}"


def _grade(raw: Any) -> str:
    g = str(raw or "").strip()
    if not g:
        return "확인 제한"
    return f"{GRADE_LABELS.get(g, g)}({g})" if g in GRADE_LABELS else g


def _find_tech_opinion(opinions: Sequence[Dict[str, Any]] | None) -> Dict[str, Any]:
    for op in opinions or []:
        if str(op.get("agent") or "").lower() == "tech":
            return op
    return {}


def _load_summary(company_dir: str, opinions: Sequence[Dict[str, Any]] | None) -> Dict[str, Any]:
    tech_op = _find_tech_opinion(opinions)
    embedded = tech_op.get("tech_chair_summary")
    if isinstance(embedded, dict) and embedded:
        return embedded

    candidates = [agent_output_dir(company_dir, "tech", root=ROOT) / "tech_chair_summary.json"]
    candidates.extend(output_candidates(company_dir, "tech", f"{company_dir}_tech_chair_summary.json", root=ROOT))
    data = read_json_first(candidates)
    if isinstance(data, dict) and data:
        return data

    # Fallback for older runs: build minimal summary from tech packet.
    tech_packet = _read_json(agent_output_dir(company_dir, "tech", root=ROOT) / "tech.json") or {}
    if not isinstance(tech_packet, dict):
        tech_packet = {}
    return {
        "company": tech_packet.get("company") or company_dir,
        "company_dir": company_dir,
        "opinion": tech_packet.get("opinion") or tech_op.get("opinion") or "보유",
        "tech_to_value": tech_packet.get("tech_to_value_inputs") or {},
        "excel_frame_summary": tech_packet.get("categories") or [],
        "ip_quant_signals": {},
        "selected_ml": {},
        "businessization_gate": [],
        "chair_policy": [
            "Tech compact summary가 아직 생성되지 않았습니다. `python main.py tech --company-dir <company_dir> --company-name <회사명>` 실행 후 Chair를 다시 실행하세요.",
        ],
    }


def _extract_rows(summary: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for r in summary.get("excel_frame_summary") or []:
        if not isinstance(r, dict):
            continue
        rows.append(
            {
                "category": _clean(r.get("category") or r.get("title") or r.get("name") or "기술 항목", 40),
                "item": _clean(r.get("item") or r.get("metric_name") or r.get("category") or "핵심 항목", 50),
                "quantification": _clean(r.get("quantification") or r.get("metric_value") or "정량화 가능 자료 확인 필요", 70),
                "evidence": _clean(r.get("evidence") or r.get("basis") or r.get("summary") or "원천 근거 확인 필요", 85),
                "grade": _clean(r.get("grade") or r.get("score") or "정성 확인", 30),
                "note": _clean(r.get("note") or r.get("limitation") or "필요 시 원천 근거 확인", 60),
            }
        )
    return rows[:7]


def _render_compact_tech_section(summary: Dict[str, Any], company: str) -> str:
    company = company or summary.get("company") or summary.get("company_dir") or "기업"
    opinion = summary.get("opinion") or "보유"
    tv = summary.get("tech_to_value") or {}
    ip = summary.get("ip_quant_signals") or {}
    ml = summary.get("selected_ml") or {}
    peer = ml.get("peer_ml") or {}
    diff = ml.get("technology_differentiation") or {}
    conf = ml.get("evidence_confidence") or {}
    pm = ml.get("patent_momentum") or {}
    ipml = ml.get("tech_ip_strength") or {}
    rows = _extract_rows(summary)
    files = summary.get("summary_files") or summary.get("detail_files") or {}

    lines: List[str] = [
        "### 기술 분석",
        f"- **의견:** {opinion}",
        "- **요약 방식:** 상세 Excel-frame·KIPRIS/IP·Tech ML 표는 Tech Agent 산출물에 보관하고, Chair에는 검증 후 핵심 신호만 요약합니다.",
        "",
        "#### 1) Tech-to-Value Bridge 판정",
        "| 항목 | 값 | 해석 |",
        "|---|---:|---|",
        f"| Tech Agent 원점수 | {_fmt_score(tv.get('tech_agent_raw_score'))} | Tech Agent 내부 원점수입니다. |",
        f"| Auditor 보수 반영 점수 | {_fmt_score(tv.get('auditor_adjusted_score'))} | claim/evidence 검증 후 보수적으로 반영한 점수입니다. |",
        f"| Base Bridge Score | {_fmt_score(tv.get('base_bridge_score'))} | 기본 Tech-to-Value Bridge 판정입니다. |",
        f"| Peer-adjusted Bridge Score | {_fmt_score(tv.get('peer_adjusted_bridge_score'))} | Reference Universe, KMeans, Cosine Similarity, UMAP, Peer Percentile 기반 보정 신호입니다. |",
        f"| 최종 Tech-to-Value 판정 | {_grade(tv.get('peer_adjusted_grade') or tv.get('base_bridge_grade'))} | Chair는 기술성보다 사업화·재무 전환 근거를 우선합니다. |",
        "",
        "- **COMMERCIALIZATION_WATCH:** 사업화 추적형. 기술성은 확인되지만 고객 채택·양산·매출 전환·FCF 개선까지 이어지는 연결고리를 계속 추적해야 하는 상태입니다.",
        "- **TECH_FINANCE_GAP:** 기술-재무 괴리형. 기술/IP 포트폴리오는 존재하지만 수익성·현금흐름·재무안정성으로 전환되는 직접 근거가 약한 상태입니다.",
        "",
        "#### 2) Excel-frame 기반 기술 포지션 요약",
        "| 대분류 | 항목 | 정량화 | 핵심 근거 | 등급 | 비고 |",
        "|---|---|---|---|---|---|",
    ]
    if rows:
        for r in rows:
            lines.append(f"| {r['category']} | {r['item']} | {r['quantification']} | {r['evidence']} | {r['grade']} | {r['note']} |")
    else:
        lines.append("| 확인 제한 | 확인 제한 | 정량화 가능 자료 확인 필요 | Tech compact summary 생성 필요 | 확인 제한 | `python main.py tech` 실행 필요 |")

    lines += [
        "",
        "#### 3) KIPRIS/특허 기반 IP 정량 신호",
        "| 원천 신호 | 값 |",
        "|---|---:|",
        f"| 정규화 특허 텍스트 레코드 | {_fmt_count(ip.get('normalized_patent_text_records'))} |",
        f"| 회사 출원인/권리자 매칭 | {_fmt_count(ip.get('company_matched_patents'))} |",
        f"| 등록 특허 | {_fmt_count(ip.get('registered_patents'))} |",
        f"| 존속 가능 특허 | {_fmt_count(ip.get('alive_patents'))} |",
        f"| 최근 5년 특허 | {_fmt_count(ip.get('recent_5y_patents'))} |",
        f"| IPC/CPC 다양성 | {_fmt_count(ip.get('ipc_cpc_classes'), '개')} |",
        f"| H01L 등 핵심 IPC 특허 | {_fmt_count(ip.get('core_ipc_h01l_patents'))} |",
        "",
        "#### 4) 사업화 연결 체크",
        "| 연결 항목 | 상태 | 점수 | 직접/간접/확인 제한 |",
        "|---|---|---:|---|",
    ]
    gate = summary.get("businessization_gate") or []
    if gate:
        for g in gate:
            direct = _fmt_count(g.get("direct_evidence_count"))
            indirect = _fmt_count(g.get("indirect_evidence_count"))
            limited = _fmt_count(g.get("limited_evidence_count"))
            lines.append(f"| {g.get('dimension')} | {g.get('status')} | {_fmt_score(g.get('score'))} | 직접 {direct} / 간접 {indirect} / 확인 제한 {limited} |")
    else:
        lines.append("| 고객 채택·양산·매출 전환·FCF/현금흐름 | 확인 제한 | 확인 제한 | Tech-to-Value Evidence Confidence 산출 필요 |")

    lines += [
        "",
        "#### 5) 선택 ML 신호 요약",
        "| ML 신호 | 값 | Chair 반영 의미 |",
        "|---|---:|---|",
        f"| Technology Differentiation Score | {_fmt_score(diff.get('score'))} / {_fmt_pct(diff.get('percentile'))} | peer 대비 특허/IP 포트폴리오의 구별성입니다. |",
        f"| Tech-to-Value Evidence Confidence | {_fmt_score(conf.get('score'))} | 고객 채택·양산·매출·FCF 근거의 직접성을 보수적으로 평가합니다. |",
        f"| Patent Momentum Score | {_fmt_score(pm.get('score'))} | 최근 특허 활동과 기술 지속성 신호입니다. |",
        f"| Tech/IP Strength Index + NMF Topic Modeling | {_fmt_score(ipml.get('score'))} / topic={_clean(ipml.get('dominant_topic'), 80)} | 특허/IP 포트폴리오 강도와 기술 주제 집중도를 설명합니다. |",
        "",
        "#### 6) Tech Peer ML 통합 보정",
        f"- **Peer ML 구성:** Reference Universe 기반 KMeans peer group, 5개 focal 기업 Cosine Similarity, UMAP 2D Peer Map, Peer Percentile 기반 Tech-to-Value Bridge 보정.",
        f"- **Peer-adjusted Bridge:** {_fmt_score(peer.get('peer_adjusted_bridge_score') or tv.get('peer_adjusted_bridge_score'))}, percentile={_fmt_pct(peer.get('peer_composite_percentile'))}, cluster={_clean(peer.get('cluster_name'), 80)}.",
        "- **해석:** 이 ML 신호는 미래 수익률 예측이 아니라 기술/IP 포트폴리오의 상대 위치와 차별성을 설명하기 위한 return-free 보조 지표입니다.",
        "",
        "#### 7) Chair 반영 원칙",
    ]
    policies = summary.get("chair_policy") or []
    if policies:
        for policy in policies[:4]:
            lines.append(f"- {policy}")
    else:
        lines.append("- 기술 점수는 단독 투자 근거가 아니라 고객 채택·양산·매출 전환·FCF 개선 근거와 결합될 때만 가치평가 보조 신호로 반영합니다.")

    detail_md = files.get("tech_full_appendix_md") or files.get("tech_deep_dive_md") or files.get("chair_summary_md")
    if detail_md:
        lines.append(f"- **상세 부록:** `{_rel_project_path(detail_md)}`")
    return "\n".join(lines).strip() + "\n"


def _replace_tech_section(report: str, new_section: str) -> str:
    # Replace from ### 기술 분석 until next ### agent section or ## top-level section.
    pat = re.compile(r"(?ms)^###\s*기술\s*분석\s*\n.*?(?=^###\s*(?:이슈\s*분석|거시경제|시장\s*분석|재무\s*분석)\s*$|^##\s+)")
    if pat.search(report):
        return pat.sub(lambda _m: new_section.rstrip() + "\n\n", report, count=1)

    # If no tech subsection exists, insert before issue section or section 5.
    for marker in ["### 이슈 분석", "### 거시경제", "## 5. 충돌 지점 및 해석"]:
        idx = report.find(marker)
        if idx >= 0:
            return report[:idx].rstrip() + "\n\n" + new_section.rstrip() + "\n\n" + report[idx:]
    return report.rstrip() + "\n\n" + new_section.rstrip() + "\n"


def inject_compact_tech_section(
    report: str,
    opinions: Sequence[Dict[str, Any]] | None = None,
    company_dir: str = "",
    company: str = "",
) -> str:
    summary = _load_summary(company_dir, opinions)
    section = _render_compact_tech_section(summary, company or summary.get("company") or company_dir)
    return _replace_tech_section(report, section)


# Backward-compatible function name.  graph.py can import either name.
def inject_high_quality_tech_section(
    report: str,
    opinions: Sequence[Dict[str, Any]] | None = None,
    company_dir: str = "",
    company: str = "",
) -> str:
    return inject_compact_tech_section(report, opinions=opinions, company_dir=company_dir, company=company)
