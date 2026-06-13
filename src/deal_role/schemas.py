from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

RoleCode = Literal[
    "R1_BANK_CREDIT_SCREENING",
    "R2_FACILITY_LEASING_FINANCE",
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT",
    "R4_VENTURE_STRATEGIC_INVESTMENT",
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE",
    "R6_GROUP_STRATEGIC_ALLOCATION",
    "UNCLASSIFIED_REQUIRES_REVIEW",
]


@dataclass(frozen=True)
class RoleDefinition:
    """0단계 Role Lens에서 사용하는 금융업무 역할 정의.

    주의:
    - 이 모듈은 sources.py를 사용하지 않는다.
    - 이 모듈은 각 Specialist Agent의 evidence/source schema를 대체하지 않는다.
    - 이 모듈은 required_evidence, missing_evidence, source_catalog, research_basis를 출력하지 않는다. DMA 보조 필드는 role prior와 품질 신호만 제공한다.
    - 문헌에서 도출한 업무 원칙은 Role 정의·질문·금지규칙·라우팅 키워드에만 녹인다.
    """

    code: str
    name_ko: str
    name_en: str
    definition: str
    core_question: str
    literature_principles: tuple[str, ...]
    decision_questions: tuple[str, ...]
    trigger_keywords: tuple[str, ...]
    strong_trigger_keywords: tuple[str, ...]
    primary_agents: tuple[str, ...]
    supporting_agents: tuple[str, ...]
    affiliate_hint_primary: tuple[str, ...]
    affiliate_hint_secondary: tuple[str, ...]
    default_business_tags: tuple[str, ...]
    exclusion_rules: tuple[str, ...]
    scoring_dimensions: tuple[str, ...]
    risk_flags: tuple[str, ...]
    next_best_action_focus: tuple[str, ...]
    post_monitoring_focus: tuple[str, ...]
    priority: int

    def to_prompt_dict(self) -> dict[str, Any]:
        """Prompt snapshot용 정의.

        policy_context 출력에는 직접 포함하지 않는다.
        """
        return asdict(self)


@dataclass
class DealRolePolicyContext:
    """0단계 출력 객체.

    이 객체는 Specialist Agent summary JSON이 아니다.
    후속 JB Affiliate Router가 참고하는 policy_context이며,
    기존 11개 Agent JSON schema를 변경하지 않는다.
    """

    primary_role: str
    secondary_roles: list[str] = field(default_factory=list)
    business_opportunity_tags: list[str] = field(default_factory=list)
    role_reason: str = ""
    core_question: str = ""
    role_confidence: float = 0.0
    primary_agents: list[str] = field(default_factory=list)
    supporting_agents: list[str] = field(default_factory=list)
    affiliate_mapping_hint: dict[str, list[str]] = field(default_factory=dict)
    jb_affiliate_alignment: dict[str, Any] = field(default_factory=dict)
    decision_questions: list[str] = field(default_factory=list)
    exclusion_rules: list[str] = field(default_factory=list)
    scoring_dimensions: list[str] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)
    next_best_action_focus: list[str] = field(default_factory=list)
    post_monitoring_focus: list[str] = field(default_factory=list)
    next_router_instruction: str = ""
    auditor_handoff: dict[str, Any] = field(default_factory=dict)
    role_scores: dict[str, int] = field(default_factory=dict)
    role_trigger_hits: dict[str, list[str]] = field(default_factory=dict)
    dma_role_priors: dict[str, float] = field(default_factory=dict)
    dma_inputs: dict[str, Any] = field(default_factory=dict)
    dma_handoff: dict[str, Any] = field(default_factory=dict)
    decision_label_scope: str = "role_routing_only_not_final_approval"
    source_policy_version: str = "deal_role_v2.0_dma_role_lens"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_policy_payload(self) -> dict[str, Any]:
        return {"deal_role_policy_context": self.to_dict()}
