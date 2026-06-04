"""JB affiliate-level policy criteria for JB Business/Fit Agent.

This module is a static policy table used by ``jb_business_agent`` to prepare
preliminary affiliate opinions for Auditor Step 3: Policy/Affiliate Fit.

Important responsibility boundary
---------------------------------
- This file does not make a final decision.
- This file does not approve loans, investments, leases, or portfolio inclusion.
- It only exposes the affiliate-specific criteria provided in the planning
  document as structured data.
- Auditor and Chair remain responsible for final labels and human-readable
  final opinions.

Label vocabulary
----------------
The labels in this file are candidate labels only:
- approve_candidate: 승인 후보
- conditional_candidate: 조건부 승인 후보
- supplement_request_candidate: 유보·보완요청 후보
- reject_candidate: 부결 후보

The criteria text is intentionally written in Korean and mirrors the planning
criteria so that prompts, rule logic, Auditor handoff, and Chair reporting use
one consistent source of truth.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional


# -----------------------------------------------------------------------------
# Candidate label constants
# -----------------------------------------------------------------------------

APPROVE_CANDIDATE = "approve_candidate"
CONDITIONAL_CANDIDATE = "conditional_candidate"
SUPPLEMENT_REQUEST_CANDIDATE = "supplement_request_candidate"
REJECT_CANDIDATE = "reject_candidate"

POLICY_LABEL_ORDER: List[str] = [
    APPROVE_CANDIDATE,
    CONDITIONAL_CANDIDATE,
    SUPPLEMENT_REQUEST_CANDIDATE,
    REJECT_CANDIDATE,
]

POLICY_LABEL_KO: Dict[str, str] = {
    APPROVE_CANDIDATE: "승인 후보",
    CONDITIONAL_CANDIDATE: "조건부 승인 후보",
    SUPPLEMENT_REQUEST_CANDIDATE: "유보·보완요청 후보",
    REJECT_CANDIDATE: "부결 후보",
}

POLICY_LABEL_DESCRIPTION: Dict[str, str] = {
    APPROVE_CANDIDATE: (
        "계열사별 기준상 검토 가치가 높고, Auditor가 최종 승인 가능성을 검토할 수 있는 후보 상태"
    ),
    CONDITIONAL_CANDIDATE: (
        "기본 검토 가능성은 있으나 한도, 담보, 보증, 비중, 조건, 추가 실사 등 조정 조건이 필요한 후보 상태"
    ),
    SUPPLEMENT_REQUEST_CANDIDATE: (
        "자료 부족, 질의사항 불명확, 검토 구조 미확정 등으로 즉시 동의/부결을 결정하기 어려운 후보 상태"
    ),
    REJECT_CANDIDATE: (
        "계열사별 검토 기준상 취급 또는 편입 또는 전략 검토가 부적합할 가능성이 높은 후보 상태"
    ),
}


# -----------------------------------------------------------------------------
# Dataclasses
# -----------------------------------------------------------------------------

@dataclass(frozen=True)
class PolicyCriterion:
    """One candidate-label criterion for one affiliate."""

    candidate_label: str
    korean_label: str
    planning_criterion: str
    allowed_phrase: str
    auditor_handoff_note: str
    typical_conditions: List[str] = field(default_factory=list)
    typical_followups: List[str] = field(default_factory=list)
    typical_risk_notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AffiliatePolicy:
    """Static policy criteria for one JB affiliate."""

    affiliate: str
    affiliate_type: str
    business_scope: str
    decision_scope_note: str
    source_basis: List[str]
    related_roles: List[str]
    primary_agents: List[str]
    supporting_agents: List[str]
    criteria: Mapping[str, PolicyCriterion]
    forbidden_phrases: List[str] = field(default_factory=list)
    auditor_usage: str = (
        "Auditor Step 3 Policy/Affiliate Fit에서 계열사별 후보 의견으로만 사용한다. "
        "최종 승인/조건부 승인/유보·보완요청/부결은 Auditor와 Chair가 정리한다."
    )

    def get_criterion(self, candidate_label: str) -> PolicyCriterion:
        if candidate_label not in self.criteria:
            allowed = ", ".join(self.criteria.keys())
            raise KeyError(f"unknown candidate_label={candidate_label!r}; allowed={allowed}")
        return self.criteria[candidate_label]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "affiliate": self.affiliate,
            "affiliate_type": self.affiliate_type,
            "business_scope": self.business_scope,
            "decision_scope_note": self.decision_scope_note,
            "source_basis": list(self.source_basis),
            "related_roles": list(self.related_roles),
            "primary_agents": list(self.primary_agents),
            "supporting_agents": list(self.supporting_agents),
            "criteria": {key: value.to_dict() for key, value in self.criteria.items()},
            "forbidden_phrases": list(self.forbidden_phrases),
            "auditor_usage": self.auditor_usage,
        }


# -----------------------------------------------------------------------------
# Shared forbidden phrases
# -----------------------------------------------------------------------------

FINAL_DECISION_FORBIDDEN_PHRASES: List[str] = [
    "대출 승인 확정",
    "여신 승인 확정",
    "투자 확정",
    "편입 확정",
    "리스 승인 확정",
    "최종 승인",
    "최종 부결",
]


# -----------------------------------------------------------------------------
# General bank/capital disclosure label mapping from planning memo
# -----------------------------------------------------------------------------

GENERAL_BANK_CAPITAL_DISCLOSURE_LABELS: Dict[str, Dict[str, str]] = {
    APPROVE_CANDIDATE: {
        "public_disclosure_label": "동의/승인",
        "planning_definition": (
            "차주 자격, 신용 기록, 재무제표, 시장지위, 핵심 기술, 신용등급, 자금목적, "
            "여신조건, 상환재원, 신용보강, 법규 준수 여부를 종합 검토하여 내부 리스크 "
            "정책에 적합하고 여신 취급 가능"
        ),
    },
    CONDITIONAL_CANDIDATE: {
        "public_disclosure_label": "조정/조건부 승인",
        "planning_definition": (
            "기본적으로 여신 취급이 가능하지만, 여신 방안의 조정 또는 조건 추가가 필요한 경우. "
            "예: 한도 조정, 담보·보증 보강, 금리·만기 조정, 추가 자료 확인, 수주계약 및 상환재원 확인"
        ),
    },
    SUPPLEMENT_REQUEST_CANDIDATE: {
        "public_disclosure_label": "유보/보완요청",
        "planning_definition": (
            "신청자료가 불충분하거나 질의사항이 불명확하거나 신청 방안의 대폭 수정이 필요해서 "
            "즉시 동의 및 부결을 결정하기 어려운 경우"
        ),
    },
    REJECT_CANDIDATE: {
        "public_disclosure_label": "부결",
        "planning_definition": (
            "신규 여신이 관련 법규나 규정에 부합하지 아니하고 심사 항목상 신용위험이 "
            "수용 가능 범위를 벗어나 여신 취급이 부적합한 경우"
        ),
    },
}


# -----------------------------------------------------------------------------
# Affiliate policy definitions
# -----------------------------------------------------------------------------

def _criterion(
    candidate_label: str,
    planning_criterion: str,
    *,
    allowed_phrase: Optional[str] = None,
    auditor_handoff_note: Optional[str] = None,
    typical_conditions: Optional[Iterable[str]] = None,
    typical_followups: Optional[Iterable[str]] = None,
    typical_risk_notes: Optional[Iterable[str]] = None,
) -> PolicyCriterion:
    return PolicyCriterion(
        candidate_label=candidate_label,
        korean_label=POLICY_LABEL_KO[candidate_label],
        planning_criterion=planning_criterion,
        allowed_phrase=allowed_phrase or POLICY_LABEL_KO[candidate_label],
        auditor_handoff_note=auditor_handoff_note
        or "Auditor가 최종 라벨 판단 시 참고하는 계열사별 후보 기준이다.",
        typical_conditions=list(typical_conditions or []),
        typical_followups=list(typical_followups or []),
        typical_risk_notes=list(typical_risk_notes or []),
    )


BANK_POLICY_CRITERIA: Dict[str, PolicyCriterion] = {
    APPROVE_CANDIDATE: _criterion(
        APPROVE_CANDIDATE,
        "신용기록, 재무제표, 상환재원, 자금목적, 여신조건, 신용보강, 법규 준수 여부가 대체로 충족되고 기업여신 취급 가능",
        allowed_phrase="기업여신 취급 검토 가능 후보",
    ),
    CONDITIONAL_CANDIDATE: _criterion(
        CONDITIONAL_CANDIDATE,
        "상환능력은 일정 수준 확인되나, 한도 축소, 담보 및 보증 보강, 금리 가산, 만기 조정, 확약서, 수주계약 확인 등 조건 필요",
        allowed_phrase="조건부 기업여신 검토 후보",
        typical_conditions=["한도 축소", "담보 및 보증 보강", "금리 가산", "만기 조정", "확약서", "수주계약 확인"],
    ),
    SUPPLEMENT_REQUEST_CANDIDATE: _criterion(
        SUPPLEMENT_REQUEST_CANDIDATE,
        "최근 재무제표, 현금흐름, 차입금 만기구조, 매출채권 회수 가능성, 주요 고객사 계약, 담보자료가 부족하여 판단 보류",
        allowed_phrase="기업여신 보완요청 후보",
        typical_followups=["최근 재무제표", "현금흐름", "차입금 만기구조", "매출채권 회수 가능성", "주요 고객사 계약", "담보자료"],
    ),
    REJECT_CANDIDATE: _criterion(
        REJECT_CANDIDATE,
        "신용 기록 불량, 상환재원 불명확, 과도한 차입부담, 법규 및 내부정책 부적합, 신용보강 부족 등으로 여신 취급 부적합",
        allowed_phrase="기업여신 부적합 후보",
        typical_risk_notes=["신용 기록 불량", "상환재원 불명확", "과도한 차입부담", "법규 및 내부정책 부적합", "신용보강 부족"],
    ),
}

WOORI_CAPITAL_POLICY_CRITERIA: Dict[str, PolicyCriterion] = {
    APPROVE_CANDIDATE: _criterion(
        APPROVE_CANDIDATE,
        "설비 투자 목적이 명확하고 해당 설비의 사업 관련성 및 담보성, 리스 가능성, 현금흐름 상환능력이 확인됨",
        allowed_phrase="설비금융·리스 취급 검토 가능 후보",
    ),
    CONDITIONAL_CANDIDATE: _criterion(
        CONDITIONAL_CANDIDATE,
        "설비 금융 가능성은 존재하나, 설비 목록, 감정가, 담보권 설정, 선수금, 보증, 리스기간, 잔존가치 확인 등 조건 필요",
        allowed_phrase="조건부 설비금융·리스 검토 후보",
        typical_conditions=["설비 목록 확인", "감정가 확인", "담보권 설정", "선수금", "보증", "리스기간 확인", "잔존가치 확인"],
    ),
    SUPPLEMENT_REQUEST_CANDIDATE: _criterion(
        SUPPLEMENT_REQUEST_CANDIDATE,
        "CAPEX 계획, 장비 견적서, 설비 도입 일정, 담보 가능성, 보험 및 소유권 자료, 상환재원 자료가 부족",
        allowed_phrase="설비금융·리스 보완요청 후보",
        typical_followups=["CAPEX 계획", "장비 견적서", "설비 도입 일정", "담보 가능성", "보험 및 소유권 자료", "상환재원 자료"],
    ),
    REJECT_CANDIDATE: _criterion(
        REJECT_CANDIDATE,
        "설비의 담보/회수 가능성이 낮거나, 현금흐름이 불안정하거나 차주의 경영내용 및 신용상태가 취급 기준에 부적합",
        allowed_phrase="설비금융·리스 부적합 후보",
        typical_risk_notes=["설비 담보/회수 가능성 낮음", "현금흐름 불안정", "차주 경영내용 부적합", "차주 신용상태 부적합"],
    ),
}

ASSET_MANAGEMENT_POLICY_CRITERIA: Dict[str, PolicyCriterion] = {
    APPROVE_CANDIDATE: _criterion(
        APPROVE_CANDIDATE,
        "시가총액 및 거래대금, 유동성, 변동성, 밸류에이션이 포트폴리오 편입 기준에 부합하고 중대 리스크가 낮음",
        allowed_phrase="포트폴리오 편입 검토 가능 후보",
    ),
    CONDITIONAL_CANDIDATE: _criterion(
        CONDITIONAL_CANDIDATE,
        "편입 가능성은 존재하나 편입 비중 제한, 손절 및 리밸런싱 조건, 변동성 한도, 추가 리스크 점검 필요",
        allowed_phrase="조건부 포트폴리오 편입 검토 후보",
        typical_conditions=["편입 비중 제한", "손절 및 리밸런싱 조건", "변동성 한도", "추가 리스크 점검"],
    ),
    SUPPLEMENT_REQUEST_CANDIDATE: _criterion(
        SUPPLEMENT_REQUEST_CANDIDATE,
        "밸류에이션 근거, 유동성 검증, 최근 주가 급등락 사유, 공시 및 이슈 확인, 리스크 한도 자료가 부족",
        allowed_phrase="포트폴리오 편입 보완요청 후보",
        typical_followups=["밸류에이션 근거", "유동성 검증", "최근 주가 급등락 사유", "공시 및 이슈 확인", "리스크 한도 자료"],
    ),
    REJECT_CANDIDATE: _criterion(
        REJECT_CANDIDATE,
        "유동성 부족, 과도한 변동성, 밸류에이션 과열, 중대 공시 및 소송, 감사의견 리스크 등으로 편입 부적합",
        allowed_phrase="포트폴리오 편입 부적합 후보",
        typical_risk_notes=["유동성 부족", "과도한 변동성", "밸류에이션 과열", "중대 공시 및 소송", "감사의견 리스크"],
    ),
}

INVESTMENT_POLICY_CRITERIA: Dict[str, PolicyCriterion] = {
    APPROVE_CANDIDATE: _criterion(
        APPROVE_CANDIDATE,
        "기술/IP, 시장성, 사업화 근거, 고객사 채택, 성장 잠재력, 회수 가능성이 확인되어 전략투자 검토 가능",
        allowed_phrase="전략투자 검토 가능 후보",
    ),
    CONDITIONAL_CANDIDATE: _criterion(
        CONDITIONAL_CANDIDATE,
        "기술성은 높으나 매출 전환, 고객사 계약, 특허 권리 안정성, 후속투자 계획, 밸류에이션 조정 조건 필요",
        allowed_phrase="조건부 전략투자 검토 후보",
        typical_conditions=["매출 전환 확인", "고객사 계약 확인", "특허 권리 안정성 확인", "후속투자 계획", "밸류에이션 조정"],
    ),
    SUPPLEMENT_REQUEST_CANDIDATE: _criterion(
        SUPPLEMENT_REQUEST_CANDIDATE,
        "특허/IP 근거, PoC/양산 자료, 고객사 검증, 매출 파이프라인, 투자조건, 회수전략 자료 부족",
        allowed_phrase="전략투자 보완요청 후보",
        typical_followups=["특허/IP 근거", "PoC/양산 자료", "고객사 검증", "매출 파이프라인", "투자조건", "회수전략 자료"],
    ),
    REJECT_CANDIDATE: _criterion(
        REJECT_CANDIDATE,
        "기술 사업화 근거 부족, 시장성 부족, 특허 권리 불안정, 밸류에이션 과열, 회수가능성 부족, 중대 리스크 존재",
        allowed_phrase="전략투자 부적합 후보",
        typical_risk_notes=["기술 사업화 근거 부족", "시장성 부족", "특허 권리 불안정", "밸류에이션 과열", "회수가능성 부족", "중대 리스크 존재"],
    ),
}

HOLDING_POLICY_CRITERIA: Dict[str, PolicyCriterion] = {
    APPROVE_CANDIDATE: _criterion(
        APPROVE_CANDIDATE,
        "그룹 미래사업 방향과 맞고, 1개 이상 실행 계열사와 명확히 연결되면, 그룹 차원의 전략 및 리스크 관점에서 검토 가치 높음",
        allowed_phrase="그룹 전략 검토 가치 높음 후보",
    ),
    CONDITIONAL_CANDIDATE: _criterion(
        CONDITIONAL_CANDIDATE,
        "전략성은 존재하나 계열사 배분, 리스크 한도, 공동검토 구조, 추가 실사 조건을 정해야 함",
        allowed_phrase="조건부 그룹 전략 검토 후보",
        typical_conditions=["계열사 배분", "리스크 한도", "공동검토 구조", "추가 실사 조건"],
    ),
    SUPPLEMENT_REQUEST_CANDIDATE: _criterion(
        SUPPLEMENT_REQUEST_CANDIDATE,
        "어떤 계열사가 주관해야 하는지 불명확하거나, 그룹 시너지, 전략성, 리스크 자료의 부족",
        allowed_phrase="그룹 전략 보완요청 후보",
        typical_followups=["주관 계열사 명확화", "그룹 시너지", "전략성", "리스크 자료"],
    ),
    REJECT_CANDIDATE: _criterion(
        REJECT_CANDIDATE,
        "그룹 전략과 연결성이 낮거나, 평판 및 규제 및 재무 리스크가 커서 계열사 연계 검토 부적합",
        allowed_phrase="그룹 전략 연계 부적합 후보",
        typical_risk_notes=["그룹 전략 연결성 낮음", "평판 리스크", "규제 리스크", "재무 리스크", "계열사 연계 검토 부적합"],
    ),
}


AFFILIATE_POLICIES: Dict[str, AffiliatePolicy] = {
    "전북은행": AffiliatePolicy(
        affiliate="전북은행",
        affiliate_type="bank",
        business_scope="기업여신, 운전자금, 시설자금, 중소·중견기업 금융지원",
        decision_scope_note="은행 여신 관점의 후보 의견만 생성한다. 최종 여신 판단은 Auditor와 Chair 단계에서 수행한다.",
        source_basis=["은행업감독업무시행세칙 제48조", "기획안의 전북/광주은행 계열사별 판단 기준"],
        related_roles=["R1_BANK_CREDIT_SCREENING", "R2_FACILITY_LEASING_FINANCE", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"],
        primary_agents=["Finance", "Credit & Collateral", "Customer Contract", "Risk"],
        supporting_agents=["Macro", "JB Business/Fit"],
        criteria=BANK_POLICY_CRITERIA,
        forbidden_phrases=FINAL_DECISION_FORBIDDEN_PHRASES,
    ),
    "광주은행": AffiliatePolicy(
        affiliate="광주은행",
        affiliate_type="bank",
        business_scope="기업여신, 지역·중소·중견기업 금융지원, 거래관계 기반 기업금융",
        decision_scope_note="은행 여신 관점의 후보 의견만 생성한다. 최종 여신 판단은 Auditor와 Chair 단계에서 수행한다.",
        source_basis=["은행업감독업무시행세칙 제48조", "기획안의 전북/광주은행 계열사별 판단 기준"],
        related_roles=["R1_BANK_CREDIT_SCREENING", "R2_FACILITY_LEASING_FINANCE", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"],
        primary_agents=["Finance", "Credit & Collateral", "Customer Contract", "Risk"],
        supporting_agents=["Macro", "JB Business/Fit"],
        criteria=BANK_POLICY_CRITERIA,
        forbidden_phrases=FINAL_DECISION_FORBIDDEN_PHRASES,
    ),
    "JB우리캐피탈": AffiliatePolicy(
        affiliate="JB우리캐피탈",
        affiliate_type="capital",
        business_scope="설비금융, 리스, 장비금융, 캐피탈성 기업금융, 구조화금융 검토",
        decision_scope_note="설비금융·리스 취급 가능성에 대한 후보 의견만 생성한다. 최종 취급 판단은 Auditor와 Chair 단계에서 수행한다.",
        source_basis=["여신전문금융업감독규정", "기획안의 JB우리캐피탈 계열사별 판단 기준"],
        related_roles=["R2_FACILITY_LEASING_FINANCE", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE", "R6_GROUP_STRATEGIC_ALLOCATION"],
        primary_agents=["Facility & Leasing", "Finance", "Credit & Collateral", "Risk"],
        supporting_agents=["Customer Contract", "Macro", "JB Business/Fit"],
        criteria=WOORI_CAPITAL_POLICY_CRITERIA,
        forbidden_phrases=FINAL_DECISION_FORBIDDEN_PHRASES,
    ),
    "JB자산운용": AffiliatePolicy(
        affiliate="JB자산운용",
        affiliate_type="asset_management",
        business_scope="상장자산 포트폴리오 편입, 펀드 운용, 유동성·변동성·환매 리스크 관리",
        decision_scope_note="대출 승인이 아니라 포트폴리오 편입 가능성 검토 후보 의견만 생성한다. 최종 편입 판단은 Auditor와 Chair 단계에서 수행한다.",
        source_basis=["금융투자회사 컴플라이언스 매뉴얼 및 내부통제 관점", "기획안의 JB자산운용 계열사별 판단 기준"],
        related_roles=["R3_ASSET_MANAGEMENT_PORTFOLIO_FIT", "R6_GROUP_STRATEGIC_ALLOCATION"],
        primary_agents=["Liquidity", "Valuation", "Risk"],
        supporting_agents=["Market", "Macro", "JB Business/Fit"],
        criteria=ASSET_MANAGEMENT_POLICY_CRITERIA,
        forbidden_phrases=FINAL_DECISION_FORBIDDEN_PHRASES,
    ),
    "JB인베스트먼트": AffiliatePolicy(
        affiliate="JB인베스트먼트",
        affiliate_type="investment",
        business_scope="벤처·전략투자, 신기술·신성장 사업 발굴, 투자 후 모니터링",
        decision_scope_note="전략투자 검토 가능성에 대한 후보 의견만 생성한다. 최종 투자 판단은 Auditor와 Chair 단계에서 수행한다.",
        source_basis=["기획안의 JB인베스트먼트 계열사별 판단 기준", "핵심 기술, 핵심 경쟁력, 시장 지위, 내외 신용평가등급 등 심사 항목 관점"],
        related_roles=["R4_VENTURE_STRATEGIC_INVESTMENT", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE", "R6_GROUP_STRATEGIC_ALLOCATION"],
        primary_agents=["Tech/IP", "Customer Contract", "Valuation", "Risk"],
        supporting_agents=["Market", "Liquidity", "Macro", "JB Business/Fit"],
        criteria=INVESTMENT_POLICY_CRITERIA,
        forbidden_phrases=FINAL_DECISION_FORBIDDEN_PHRASES,
    ),
    "JB금융지주": AffiliatePolicy(
        affiliate="JB금융지주",
        affiliate_type="holding_company",
        business_scope="그룹 미래사업 전략, 계열사 배분, 공동검토 구조, 그룹 리스크 및 내부통제 관제",
        decision_scope_note="개별 계열사 승인자가 아니라 그룹 전략·계열사 배분·리스크 관제 후보 의견만 생성한다. 최종 판단은 Auditor와 Chair 단계에서 수행한다.",
        source_basis=["금융지주회사법 시행령 제11조", "내부통제규정", "기획안의 JB금융지주 계열사별 판단 기준"],
        related_roles=["R6_GROUP_STRATEGIC_ALLOCATION", "R1_BANK_CREDIT_SCREENING", "R2_FACILITY_LEASING_FINANCE", "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT", "R4_VENTURE_STRATEGIC_INVESTMENT", "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE"],
        primary_agents=["JB Business/Fit", "Risk", "Macro"],
        supporting_agents=["Finance", "Credit & Collateral", "Facility & Leasing", "Liquidity", "Tech/IP", "Customer Contract", "Valuation", "Market"],
        criteria=HOLDING_POLICY_CRITERIA,
        forbidden_phrases=FINAL_DECISION_FORBIDDEN_PHRASES,
    ),
}


# -----------------------------------------------------------------------------
# Public helpers
# -----------------------------------------------------------------------------


def list_affiliates() -> List[str]:
    """Return JB affiliate names in policy order."""
    return list(AFFILIATE_POLICIES.keys())



def get_affiliate_policy(affiliate: str) -> AffiliatePolicy:
    """Return one affiliate policy by Korean affiliate name."""
    if affiliate not in AFFILIATE_POLICIES:
        allowed = ", ".join(list_affiliates())
        raise KeyError(f"unknown affiliate={affiliate!r}; allowed={allowed}")
    return AFFILIATE_POLICIES[affiliate]



def get_policy_label_definition(candidate_label: str) -> Dict[str, str]:
    """Return Korean label and definition for one candidate label."""
    if candidate_label not in POLICY_LABEL_KO:
        allowed = ", ".join(POLICY_LABEL_ORDER)
        raise KeyError(f"unknown candidate_label={candidate_label!r}; allowed={allowed}")
    return {
        "candidate_label": candidate_label,
        "korean_label": POLICY_LABEL_KO[candidate_label],
        "description": POLICY_LABEL_DESCRIPTION[candidate_label],
    }



def export_all_policies() -> Dict[str, Any]:
    """Return all affiliate policy criteria as a JSON-serializable dict."""
    return {
        "policy_scope": "jb_business_agent_preliminary_affiliate_policy",
        "responsibility_boundary": (
            "계열사별 후보 의견만 제공하며, 최종 승인/조건부 승인/유보·보완요청/부결은 Auditor와 Chair가 수행한다."
        ),
        "candidate_labels": {
            label: get_policy_label_definition(label) for label in POLICY_LABEL_ORDER
        },
        "general_bank_capital_disclosure_labels": GENERAL_BANK_CAPITAL_DISCLOSURE_LABELS,
        "affiliates": {name: policy.to_dict() for name, policy in AFFILIATE_POLICIES.items()},
    }



def build_affiliate_policy_prompt_block(affiliates: Optional[Iterable[str]] = None) -> str:
    """Build a deterministic Korean prompt block for jb_business_agent/prompts.py.

    The returned text can be inserted into a system prompt so the LLM sees the
    same policy table that the rule engine uses.
    """
    selected = list(affiliates) if affiliates is not None else list_affiliates()
    lines: List[str] = []
    lines.append("[JB 계열사별 후보 판정 기준]")
    lines.append("이 기준은 최종 승인 판단이 아니라 Auditor에게 넘길 preliminary affiliate opinion 생성 기준이다.")
    lines.append("허용 라벨: 승인 후보, 조건부 승인 후보, 유보·보완요청 후보, 부결 후보")
    lines.append("금지 표현: 대출 승인 확정, 투자 확정, 편입 확정, 최종 승인, 최종 부결")
    lines.append("")

    for affiliate in selected:
        policy = get_affiliate_policy(affiliate)
        lines.append(f"## {policy.affiliate}")
        lines.append(f"- 업무 범위: {policy.business_scope}")
        lines.append(f"- 판단 범위: {policy.decision_scope_note}")
        lines.append(f"- 연결 근거: {', '.join(policy.source_basis)}")
        lines.append(f"- 관련 Role: {', '.join(policy.related_roles)}")
        lines.append(f"- 주 Agent: {', '.join(policy.primary_agents)}")
        if policy.supporting_agents:
            lines.append(f"- 보조 Agent: {', '.join(policy.supporting_agents)}")
        for label in POLICY_LABEL_ORDER:
            criterion = policy.get_criterion(label)
            lines.append(f"  - {criterion.korean_label}: {criterion.planning_criterion}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"



def build_auditor_policy_payload(affiliates: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    """Build compact policy payload for Auditor Step 3 handoff."""
    selected = list(affiliates) if affiliates is not None else list_affiliates()
    return {
        "payload_type": "affiliate_policy_precheck_reference",
        "auditor_stage": "step_3_policy_affiliate_fit",
        "is_final_decision": False,
        "candidate_labels": {
            label: POLICY_LABEL_KO[label] for label in POLICY_LABEL_ORDER
        },
        "forbidden_phrases": list(FINAL_DECISION_FORBIDDEN_PHRASES),
        "affiliate_policies": {
            affiliate: get_affiliate_policy(affiliate).to_dict() for affiliate in selected
        },
    }



def normalize_candidate_label(label: str) -> str:
    """Normalize Korean or internal candidate label into internal label code."""
    normalized = (label or "").strip()
    if normalized in POLICY_LABEL_ORDER:
        return normalized

    ko_to_code = {value: key for key, value in POLICY_LABEL_KO.items()}
    if normalized in ko_to_code:
        return ko_to_code[normalized]

    aliases = {
        "승인": APPROVE_CANDIDATE,
        "동의": APPROVE_CANDIDATE,
        "동의/승인": APPROVE_CANDIDATE,
        "조건부 승인": CONDITIONAL_CANDIDATE,
        "조정/조건부 승인": CONDITIONAL_CANDIDATE,
        "유보": SUPPLEMENT_REQUEST_CANDIDATE,
        "보완요청": SUPPLEMENT_REQUEST_CANDIDATE,
        "유보/보완요청": SUPPLEMENT_REQUEST_CANDIDATE,
        "유보·보완요청": SUPPLEMENT_REQUEST_CANDIDATE,
        "부결": REJECT_CANDIDATE,
    }
    if normalized in aliases:
        return aliases[normalized]

    allowed = ", ".join(POLICY_LABEL_ORDER + list(POLICY_LABEL_KO.values()))
    raise ValueError(f"unknown policy label={label!r}; allowed={allowed}")


__all__ = [
    "APPROVE_CANDIDATE",
    "CONDITIONAL_CANDIDATE",
    "SUPPLEMENT_REQUEST_CANDIDATE",
    "REJECT_CANDIDATE",
    "POLICY_LABEL_ORDER",
    "POLICY_LABEL_KO",
    "POLICY_LABEL_DESCRIPTION",
    "FINAL_DECISION_FORBIDDEN_PHRASES",
    "GENERAL_BANK_CAPITAL_DISCLOSURE_LABELS",
    "PolicyCriterion",
    "AffiliatePolicy",
    "AFFILIATE_POLICIES",
    "list_affiliates",
    "get_affiliate_policy",
    "get_policy_label_definition",
    "export_all_policies",
    "build_affiliate_policy_prompt_block",
    "build_auditor_policy_payload",
    "normalize_candidate_label",
]
