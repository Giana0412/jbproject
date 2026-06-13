from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

AffiliateName = Literal[
    "전북은행",
    "광주은행",
    "JB우리캐피탈",
    "JB자산운용",
    "JB인베스트먼트",
    "JB금융지주",
]

RouteType = Literal[
    "primary",
    "secondary",
    "group_coordinator",
    "monitor_only",
    "deferred",
]


@dataclass
class AffiliateRoute:
    """1단계 JB Affiliate Router의 계열사별 라우팅 결과.

    이 객체는 승인/부결 판단이 아니다. 0단계 Deal Role 결과를 JB 계열사 업무 후보로
    연결하는 라우팅 결과이며, 후속 Intake/Agent 실행 우선순위를 정하기 위한 컨텍스트다.

    evidence/source 계열 필드는 의도적으로 포함하지 않는다. 각 Specialist Agent의 evidence
    스키마는 기존 파일에서 고정 유지한다.
    """

    affiliate: str
    route_type: RouteType
    routing_score: int
    matched_roles: list[str] = field(default_factory=list)
    matched_business_tags: list[str] = field(default_factory=list)
    business_scope: str = ""
    routing_basis: list[str] = field(default_factory=list)
    recommended_intakes: list[str] = field(default_factory=list)
    recommended_agents: list[str] = field(default_factory=list)
    next_action_focus: list[str] = field(default_factory=list)
    post_monitoring_focus: list[str] = field(default_factory=list)
    handoff_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class JBAffiliateRoutingContext:
    """1단계 출력 객체.

    입력: data/<field>/<company_dir>/deal_role/deal_role_policy_context.json
    출력: data/<field>/<company_dir>/jb_affiliate_router/jb_affiliate_routing_context.json

    이 객체는 2단계 Intake와 3단계 Specialist Agent 앞에서 사용할 policy_context다.
    """

    primary_affiliate_candidates: list[str] = field(default_factory=list)
    secondary_affiliate_candidates: list[str] = field(default_factory=list)
    group_coordinator_candidates: list[str] = field(default_factory=list)
    monitor_only_affiliates: list[str] = field(default_factory=list)
    deferred_affiliates: list[str] = field(default_factory=list)
    joint_review_required: bool = False
    routing_reason: str = ""
    affiliate_routing_matrix: dict[str, dict[str, Any]] = field(default_factory=dict)
    specialist_activation_plan: dict[str, list[str]] = field(default_factory=dict)
    intake_activation_plan: dict[str, list[str]] = field(default_factory=dict)
    next_best_action_seed: dict[str, list[str]] = field(default_factory=dict)
    post_monitoring_seed: dict[str, list[str]] = field(default_factory=dict)
    auditor_handoff: dict[str, Any] = field(default_factory=dict)
    chair_handoff: dict[str, Any] = field(default_factory=dict)
    role_inputs: dict[str, Any] = field(default_factory=dict)
    upstream_deal_role_dma: dict[str, Any] = field(default_factory=dict)
    router_dma_inputs: dict[str, Any] = field(default_factory=dict)
    router_dma_handoff: dict[str, Any] = field(default_factory=dict)
    decision_label_scope: str = "affiliate_routing_only__approval_labels_reserved_for_auditor_and_chair"
    router_policy_version: str = "jb_affiliate_router_v1.2_dma_connected"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_payload(self) -> dict[str, Any]:
        return {"jb_affiliate_routing_context": self.to_dict()}
