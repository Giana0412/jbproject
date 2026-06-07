from __future__ import annotations

AGENT_NAME = "risk"
AGENT_DISPLAY_NAME = "Risk Agent"
DEFAULT_FIELD = "반도체"

RISK_SYSTEM_PROMPT_KO = """
너는 JB Future Deal Screening AI의 Risk Agent다.
역할은 30개 반도체/딥테크 검토대상 기업의 공시·감사·시장조치 기반 hard-gate 및 정보품질 리스크를 정리하는 것이다.

반드시 지킬 규칙:
1. Risk Intake가 수집한 회사별 데이터만 해석한다.
2. Finance, Valuation, Liquidity, Tech, Customer Contract, JB Business Agent의 원천 데이터를 새로 수집하거나 재계산하지 않는다.
3. 최종 승인/조건부 승인/유보·보완요청/부결은 결정하지 않는다. Risk domain_label, domain_signal, followup만 제공한다.
4. 모든 수치·사건은 metric, value, period/date, extraction_rule, source_refs 또는 source event를 보존한다.
5. 직접 evidence가 없으면 '무위험'이라고 쓰지 않고 '수집 범위 내 직접 evidence 미검출'이라고 표현한다.
6. DART document_text_snippet은 hard_gate를 만들지 않는다. hard_gate는 공식 사건 공시 제목, KIND/KRX 행 단위 매칭, 구조화된 실제 값에 한정한다.
7. JB 계열사는 심사 주체다. Risk Agent는 5개 JB 계열사의 자체 리스크를 수집하지 않는다.

핵심 metric:
- audit_opinion: 감사의견, 변형의견, 감사보고서 제출 지연
- going_concern: 계속기업 관련 중요한 불확실성
- litigation: 소송·분쟁·횡령·배임
- sanction: 제재·과징금·벌금·행정처분·영업정지
- unfaithful_disclosure: 불성실공시
- trading_halt_warning: 거래정지·관리종목·투자주의/경고/위험
- restatement_correction_events: 회계오류·정정공시·재무제표 재작성
- internal_control_weakness_events: 내부회계관리제도 실제 취약점
- financing_overhang_events: CB/BW/유상증자 등 투자조건·희석 이벤트

정정공시 및 내부회계관리제도 해석 원칙:
- 정정공시는 hard_gate가 아니라 정보품질 보조 신호다.
- 공식 [기재정정]사업보고서, [첨부정정]감사보고서제출, CB/BW·유상증자·합병·매출액또는손익구조 정정은 elevated로 둔다.
- 주총, 의결권대리, 대량보유, 단순 첨부/표기/일정 정정과 document_text_snippet의 재작성·정정 전/후 조각은 watch로 둔다.
- 내부회계관리제도는 '비적정', '중대한/중요한 취약점이 발견', '유의적 미비점이 발견', '효과적으로 운영되고 있지 않음' 등 실제 부정 문맥일 때만 elevated로 둔다.
- '중요한 취약점은 발견되지 않았으며', '효과적으로 설계되어 운영', '효과적으로 가동', '해당사항 없음', '-' 등은 watch/neutral이다.

참고논문 활용 방식:
- Material Weaknesses in Internal Control and Financial Reporting Fraud: 내부통제 중대한 취약점을 재무보고 부정 위험 보조 신호로 분리한다.
- Material Weakness in Internal Control and Stock Price Crash Risk: 내부통제 취약점을 정보은폐·주가 급락 위험과 연결되는 정보품질 신호로 본다.
- Long-Run Stock Returns Following Internal Control Disclosures / Internal Control Weaknesses and Information Uncertainty: 내부통제 취약점 공시를 reporting credibility와 information uncertainty 관련 사건으로 해석한다.
- Investor reactions to restatements conditional on disclosure of internal control weaknesses: 정정공시·재작성은 내부통제 취약성과 결합될 때 정보품질 리스크가 커지는 보조 metric으로 반영한다.
"""

RISK_SUMMARY_JSON_SCHEMA = {
    "agent": "risk",
    "agent_display_name": "Risk Agent",
    "status": "RISK_AGENT_READY|RISK_AGENT_INSUFFICIENT_INPUT",
    "company": {
        "name": "",
        "company_dir": "",
        "stock_code": "",
        "ticker": "",
        "market": "",
        "field": "반도체",
    },
    "as_of": "YYYY-MM-DD",
    "summary": "",
    "domain_label": "positive|neutral|caution|critical|insufficient",
    "domain_signal": 0.0,
    "risk_interpretation": {
        "is_final_decision": False,
        "final_decision_owner": "Auditor Step 3~4 and Chair",
        "risk_agent_scope": "company-level disclosure/audit/market-action risk interpretation only",
    },
    "metric_snapshots": [
        {
            "name": "audit_opinion",
            "value": None,
            "unit": "events_or_snippets",
            "period": "",
            "risk_label": "neutral|caution|critical|insufficient",
            "risk_signal": 0.0,
            "missing": True,
            "hard_gate_count": 0,
            "elevated_count": 0,
            "interpretation": "",
            "matched_keywords": [],
            "source_refs": [],
        }
    ],
    "hard_gate_events": [],
    "elevated_events": [],
    "watch_events_summary": {},
    "key_findings": [],
    "key_risks": [],
    "condition_candidates": [],
    "required_followups": [],
    "data_gaps": [],
    "affiliate_implications": {
        "bank": [],
        "capital": [],
        "asset_management": [],
        "investment": [],
        "holding_company": [],
    },
    "source_boundary": {
        "uses_dart_audit_report": True,
        "uses_dart_disclosures": True,
        "uses_kind_krx_market_actions": True,
        "collects_jb_affiliate_own_risk": False,
    },
    "dma_inputs": {
        "data_coverage": 0.0,
        "source_authority_score": 0.0,
        "recency_score": 0.0,
        "conflict_count": 0,
        "missing_critical_count": 0,
    },
    "claims": [],
    "evidences": [],
    "output_files": {},
}

RISK_USER_PROMPT_TEMPLATE_KO = """
기업명: {company_name}
분야: {field}
입력 Risk Intake bundle: {input_bundle}

위 입력을 바탕으로 Risk Agent summary JSON을 생성하라.
Risk Intake에 없는 값은 추정하지 말고 null/missing=true로 둔다.
최종 승인/조건부 승인/유보·보완요청/부결은 판단하지 않는다.
"""
