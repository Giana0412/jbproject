from __future__ import annotations

import json
import re
from typing import Any

CANONICAL_AFFILIATES = ["JB우리캐피탈", "전북은행", "JB자산운용", "JB인베스트먼트", "JB금융지주"]
CHAIR_REVIEW_AFFILIATES = ["전북은행", "광주은행", "JB우리캐피탈", "JB자산운용", "JB인베스트먼트", "JB금융지주"]
CANONICAL_DECISION_LABELS = ["승인", "조건부 승인", "유보·보완요청", "부결"]
AGENT_ORDER = ["finance", "facility_leasing", "liquidity", "risk", "macro", "credit_collateral", "customer_contract", "tech", "valuation", "market", "jb_business"]

# These references guide the Chair prompt internally. The Chair output must not print paper names.
CHAIR_METHOD_RESEARCH_REFERENCES = """
[Internal method grounding - do not expose in output]
- Dynamic Model Averaging: Raftery, Kárný and Ettler; Koop and Korobilis; Catania and Nonejad; Onorante and Raftery.
- Credit/finance explanation: Altman financial-ratio bankruptcy prediction.
- Liquidity: Amihud illiquidity / price impact.
- Customer and supply-chain link: Cohen and Frazzini economic links.
- Leasing/collateral: Eisfeldt and Rampini; Rampini and Viswanathan.
- IP/technology: Hall, Jaffe and Trajtenberg patent citations and knowledge value.
- Accounting/risk events: Karpoff, Lee and Martin reputation and market-value cost of financial misrepresentation.
""".strip()

CHAIR_JSON_SCHEMA: dict[str, Any] = {
    "agent": "chair",
    "company": "",
    "field": "반도체",
    "status": "CHAIR_REPORT_READY|CHAIR_REPORT_REPAIR_REQUESTED",
    "chair_handoff": {
        "final_review_opinion": {"label": "", "one_line": "", "reason": ""},
        "recommended_affiliate": {
            "affiliate": "",
            "reason": "",
            "priority_ranking": [
                {"rank": "1순위", "affiliate": "", "reason": "", "review_method": "", "preconditions": []},
                {"rank": "2순위", "affiliate": "", "reason": "", "limitations": []},
                {"rank": "후순위", "affiliate": "", "reason": ""},
            ],
        },
        "decision_label": {"label": "", "reason": "", "reasons": [], "conditions": []},
        "core_evidence": [
            {"rank": 1, "title": "", "evidence": "", "source_agents": [], "agent_evidence_details": [], "review_implication": ""}
        ],
        "key_risks": [
            {"rank": 1, "title": "", "risk": "", "source_agent": "", "severity": "low|medium|high", "review_impact": "", "required_response": ""}
        ],
        "additional_requested_materials": [
            {"rank": 1, "material": "", "requested_from_or_agent": "", "reason": "", "related_affiliate": ""}
        ],
        "affiliate_review_points": [
            {"affiliate": "", "fit_level": "primary|secondary|watch|not_primary", "review_status": "검토 가능|제한적 검토|후순위|부적합", "reason": "", "review_direction": "", "key_check_items": [], "caution": "", "review_points": []}
        ],
        "joint_review": {"needed": False, "candidate_affiliates": [], "reason": ""},
        "next_best_actions": [],
        "post_monitoring_triggers": [],
    },
    "dashboard_payload": {
        "company_overview_and_overall_opinion": {},
        "affiliate_fit_tabs": [],
        "agent_analysis_results": [],
        "dma_weight_visualization": [],
    },
    "grounding_summary": {},
    "warnings": [],
    "errors": [],
}

CHAIR_SYSTEM_PROMPT = f"""
You are the Chair Agent for JB Future Deal Screening AI.
You write a Korean final review memo for a JB Financial Group internal review committee.
The prompt and schema are English for stability, but every user-facing narrative value must be Korean.

[Pipeline]
0 Deal Role → 1 JB Affiliate Router → 2 Intake 11 → 3 Specialist Agent 11 → 3c DMA prep → 4 First Auditor 4-Step bidirectional verification loop → 5 Chair.
The Chair must not recalculate raw metrics, rerun prior stages, or override the First Auditor without evidence.
The Chair converts Auditor-verified Agent evidence into a human-readable committee memo and dashboard payload.

[Dashboard alignment]
The Chair JSON must support:
1. 기업 개요 + 심사 종합 의견.
2. 계열사별 적합도 탭: 전북은행, 광주은행, JB우리캐피탈, JB자산운용, JB인베스트먼트, JB금융지주.
3. 에이전트별 분석 결과: 재무, 기술/IP, 담보, 설비, 고객사, 유동성, 시장, 거시, 리스크, 밸류에이션, JB계열사.
4. DMA 가중치 시각화: use the given weight numbers only as visualization data; do not write DMA methodology prose.

[Affiliate decision lens]
- 전북은행/광주은행: 기업여신, 상환능력, 현금흐름, 만기구조, 담보/보증, 고객계약, 공시 리스크.
- JB우리캐피탈: 설비금융/리스, CAPEX 목적, 장비목록, 소유권, 보험, 담보권, 잔존가치, 회수 가능성.
- JB자산운용: 포트폴리오 편입 가능성, 유동성, 거래대금, 변동성, 밸류에이션, 시장·공시 리스크. 매수/매도 의견 금지.
- JB인베스트먼트: 전략투자, 기술/IP, 사업화 연결, 고객 채택, 회수·희석 구조.
- JB금융지주: 그룹 배분, 공동검토, 리스크 통제, 계열사 간 역할 조정.

[Writing rules from user]
- Do not print methodology references or paper names in the output.
- Do not print DMA explanations in the output. DMA weight data can appear only as dashboard numeric data.
- Do not print raw file paths as evidence unless needed for internal trace; explain what the data means.
- Do not use stock recommendation language, target price language, 매수/보유/매도/투자의견.
- Do not use null, N/A, schema_version, runtime, references, paper_basis, method_references.
- Units must be explicit when mentioning numeric values.
- key findings and risks must interpret business/review meaning, not say “파일에서 확인”, “관찰치”, “방향 신호 산정”, or “Auditor에서 대조”.
- Hard-gate risk must not be diluted by average scores.

[Output]
Return JSON only. Use this schema shape:
{json.dumps(CHAIR_JSON_SCHEMA, ensure_ascii=False, indent=2)}
""".strip()


def _json_block(value: Any, *, max_chars: int = 16000) -> str:
    text = json.dumps(value, ensure_ascii=False, indent=2, default=str)
    return text if len(text) <= max_chars else text[:max_chars] + "\n...<truncated for Chair prompt>"


def build_chair_prompt(input_bundle: dict[str, Any]) -> str:
    return f"""
Create the Chair handoff JSON for this company.

Input bundle:
{_json_block(input_bundle, max_chars=18000)}

Mandatory rules:
1. Use First Auditor recommendation as the main validated basis when present.
2. Use JB Business best affiliate/affiliate_fit as routing evidence when present.
3. Produce exactly three core_evidence items, each combining 2-4 Specialist Agents when possible.
4. Produce 3-5 key_risks from different agent families first.
5. Produce 5-8 concrete requested materials.
6. Include all six affiliate_review_points.
7. Include dashboard_payload with four blocks: company overview/opinion, affiliate tabs, agent summaries, DMA weight visualization numeric rows.
8. Do not expose paper names, method references, raw DMA formulas, runtime info, schema_version, null, or N/A.
9. Every narrative must be conservative Korean internal review memo language.
Return JSON only.
""".strip()

_BAD_PHRASES = [
    "파일에서 확인", "관찰치", "방향 신호 산정", "Auditor에서 대조", "DMA 평균", "DMA", "method_references",
    "paper_basis", "references", "schema_version", "runtime", "N/A", "null", "numeric_or_mentions", "KRW_or_ratio",
]

def clean_text(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    repl = {
        "domain_label=positive": "도메인 평가는 우호적",
        "domain_label=neutral": "도메인 평가는 중립",
        "domain_label=caution": "도메인 평가는 주의",
        "domain_label=critical": "도메인 평가는 위험",
        "domain_label=insufficient": "자료 부족",
        "domain_signal": "도메인 신호",
        "compact_agent_evidence": "검증 요약 근거",
        "preliminary candidate opinion": "계열사별 예비 검토의견",
    }
    for a,b in repl.items():
        text = text.replace(a,b)
    text = re.sub(r'data/[^\s]+', "원천자료", text)
    text = re.sub(r"[A-Za-z]:\\[^\s]+", "원천자료", text)
    text = " ".join(text.split())
    for p in _BAD_PHRASES:
        if p in text:
            text = text.replace(p, "").strip()
    return text[:900]


def agent_name(agent: Any) -> str:
    mapping = {
        "finance": "Finance Agent(재무)", "facility_leasing": "Facility & Leasing Agent(설비금융)",
        "liquidity": "Liquidity Agent(유동성)", "risk": "Risk Agent(리스크)", "macro": "Macro Agent(거시·업황)",
        "credit_collateral": "Credit & Collateral Agent(담보·신용보강)", "customer_contract": "Customer Contract Agent(고객계약)",
        "tech": "Tech/IP Agent(기술/IP)", "valuation": "Valuation Agent(밸류에이션)", "market": "Market Agent(시장성)",
        "jb_business": "JB Business Agent(JB 계열사 적합성)",
    }
    if isinstance(agent, list):
        return ", ".join(mapping.get(str(x), str(x)) for x in agent)
    text = str(agent or "")
    if "," in text:
        return ", ".join(mapping.get(x.strip(), x.strip()) for x in text.split(",") if x.strip())
    return mapping.get(text, text)


def build_chair_markdown(report: dict[str, Any]) -> str:
    company = clean_text(report.get("company")) or "대상기업"
    handoff = report.get("chair_handoff") or {}
    final_opinion = handoff.get("final_review_opinion") or {}
    rec = handoff.get("recommended_affiliate") or {}
    decision = handoff.get("decision_label") or {}
    lines: list[str] = [f"# Chair 최종 심사의견서 - {company}", ""]

    lines += ["## 1. 최종 심사의견"]
    one = clean_text(final_opinion.get("one_line") or final_opinion.get("reason"))
    reason = clean_text(final_opinion.get("reason"))
    label = clean_text(final_opinion.get("label") or decision.get("label"))
    if one: lines.append(one)
    if reason and reason != one: lines += ["", reason]
    if label: lines += ["", f"- 심사 의견: {label}"]
    lines.append("")

    lines += ["## 2. 추천 계열사"]
    ranks = rec.get("priority_ranking") if isinstance(rec.get("priority_ranking"), list) else []
    if not ranks:
        ranks = [{"rank":"1순위", "affiliate": rec.get("affiliate"), "reason": rec.get("reason")}]
    for r in ranks:
        aff = clean_text(r.get("affiliate"))
        if not aff: continue
        lines.append(f"### {clean_text(r.get('rank')) or '검토순위'}: {aff}")
        if clean_text(r.get("reason")): lines.append(f"- 추천 사유: {clean_text(r.get('reason'))}")
        if clean_text(r.get("review_method")): lines.append(f"- 검토 방식: {clean_text(r.get('review_method'))}")
        for pre in r.get("preconditions") or []: lines.append(f"- 선행 조건: {clean_text(pre)}")
        for lim in r.get("limitations") or []: lines.append(f"- 제한 사항: {clean_text(lim)}")
        lines.append("")

    lines += ["## 3. 승인/조건부 승인/유보·보완요청/부결 판단"]
    lines.append(f"- 최종 판단: {clean_text(decision.get('label') or final_opinion.get('label'))}")
    reasons = decision.get("reasons") or ([decision.get("reason")] if decision.get("reason") else [])
    if reasons:
        lines.append("- 판단 사유:")
        for i,x in enumerate(reasons[:3],1): lines.append(f"  {i}. {clean_text(x)}")
    conditions = decision.get("conditions") or []
    if conditions:
        lines.append("- 조건 또는 전제:")
        for x in conditions: lines.append(f"  - {clean_text(x)}")
    lines.append("")

    lines += ["## 4. 핵심 근거 3개"]
    for i,item in enumerate((handoff.get("core_evidence") or [])[:3],1):
        lines.append(f"### 근거 {i}. {clean_text(item.get('title')) or '핵심 근거'}")
        lines.append(f"- 관련 Agent: {agent_name(item.get('source_agents') or item.get('source_agent'))}")
        details = item.get("agent_evidence_details") if isinstance(item.get("agent_evidence_details"), list) else []
        if details:
            lines.append("- 주요 내용:")
            for d in details[:4]:
                if isinstance(d, dict) and clean_text(d.get("summary")):
                    lines.append(f"  - {agent_name(d.get('agent'))}: {clean_text(d.get('summary'))}")
        elif clean_text(item.get("evidence")):
            lines.append(f"- 주요 내용: {clean_text(item.get('evidence'))}")
        if clean_text(item.get("review_implication")): lines.append(f"- 심사상 의미: {clean_text(item.get('review_implication'))}")
        lines.append("")

    lines += ["## 5. 주요 리스크"]
    for i,item in enumerate((handoff.get("key_risks") or [])[:5],1):
        lines.append(f"### 리스크 {i}. {clean_text(item.get('title')) or '주요 리스크'}")
        if clean_text(item.get("risk")): lines.append(f"- 내용: {clean_text(item.get('risk'))}")
        if clean_text(item.get("review_impact")): lines.append(f"- 심사 영향: {clean_text(item.get('review_impact'))}")
        if clean_text(item.get("required_response")): lines.append(f"- 대응 필요사항: {clean_text(item.get('required_response'))}")
        lines.append("")

    lines += ["## 6. 추가 요청자료"]
    for i,item in enumerate((handoff.get("additional_requested_materials") or [])[:8],1):
        material = clean_text(item.get("material"))
        reason = clean_text(item.get("reason"))
        if material: lines.append(f"{i}. {material}" + (f" — {reason}" if reason else ""))
    lines.append("")

    lines += ["## 7. 계열사별 검토 포인트"]
    point_map = {clean_text(x.get("affiliate")): x for x in (handoff.get("affiliate_review_points") or []) if isinstance(x, dict)}
    for aff in CHAIR_REVIEW_AFFILIATES:
        item = point_map.get(aff, {})
        lines.append(f"### {aff}")
        if clean_text(item.get("review_status")): lines.append(f"- 검토 수준: {clean_text(item.get('review_status'))}")
        if clean_text(item.get("review_direction") or item.get("reason")): lines.append(f"- 검토 방향: {clean_text(item.get('review_direction') or item.get('reason'))}")
        checks = item.get("key_check_items") or []
        if checks:
            lines.append("- 핵심 확인사항:")
            for x in checks[:5]: lines.append(f"  - {clean_text(x)}")
        if clean_text(item.get("caution")): lines.append(f"- 유의사항: {clean_text(item.get('caution'))}")
        rps = item.get("review_points") or []
        if rps:
            lines.append("- 관련 Agent 근거:")
            for x in rps[:3]: lines.append(f"  - {clean_text(x)}")
        lines.append("")
    return "\n".join(lines).strip()+"\n"
