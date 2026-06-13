from __future__ import annotations

from dataclasses import asdict, dataclass, field as dc_field, is_dataclass
from datetime import datetime
from typing import Any, Mapping, MutableMapping, Sequence


# -----------------------------------------------------------------------------
# Identity and vocabulary
# -----------------------------------------------------------------------------

AGENT_NAME = "jb_business"
AGENT_DISPLAY_NAME = "JB Business Agent"
JB_BUSINESS_SCHEMA_VERSION = "jb_business_agent_schema_v1.4_group_risk_top_level_auditor_chair"
AUDITOR_STAGE = "Step 3. Policy/Affiliate Fit"

DOMAIN_LABELS: tuple[str, ...] = (
    "positive",
    "neutral",
    "caution",
    "critical",
    "insufficient",
)

APPROVE_CANDIDATE = "approve_candidate"
CONDITIONAL_CANDIDATE = "conditional_candidate"
SUPPLEMENT_REQUEST_CANDIDATE = "supplement_request_candidate"
REJECT_CANDIDATE = "reject_candidate"

CANDIDATE_LABELS: tuple[str, ...] = (
    APPROVE_CANDIDATE,
    CONDITIONAL_CANDIDATE,
    SUPPLEMENT_REQUEST_CANDIDATE,
    REJECT_CANDIDATE,
)

CANDIDATE_LABEL_KO: dict[str, str] = {
    APPROVE_CANDIDATE: "승인 후보",
    CONDITIONAL_CANDIDATE: "조건부 승인 후보",
    SUPPLEMENT_REQUEST_CANDIDATE: "유보·보완요청 후보",
    REJECT_CANDIDATE: "부결 후보",
}

FORBIDDEN_FINAL_DECISION_PHRASES: tuple[str, ...] = (
    "대출 승인 확정",
    "여신 승인 확정",
    "투자 확정",
    "편입 확정",
    "리스 승인 확정",
    "최종 승인",
    "최종 부결",
)

DEFAULT_AFFILIATE_LENS: tuple[str, ...] = (
    "전북은행",
    "광주은행",
    "JB우리캐피탈",
    "JB자산운용",
    "JB인베스트먼트",
    "JB금융지주",
)


# -----------------------------------------------------------------------------
# Generic helpers
# -----------------------------------------------------------------------------


def now_iso() -> str:
    """Return current local timestamp with second precision."""

    return datetime.now().isoformat(timespec="seconds")


def clamp_domain_signal(value: Any) -> float:
    """Return a float constrained to the common Agent signal range [-1.0, 1.0]."""

    try:
        number = float(value)
    except Exception:
        number = 0.0
    return max(-1.0, min(1.0, number))


def normalize_domain_label(value: Any, *, default: str = "insufficient") -> str:
    """Normalize an Agent domain label to the shared label vocabulary."""

    label = str(value or "").strip().lower()
    return label if label in DOMAIN_LABELS else default


def normalize_candidate_label(value: Any, *, default: str = SUPPLEMENT_REQUEST_CANDIDATE) -> str:
    """Normalize a preliminary affiliate candidate label."""

    label = str(value or "").strip()
    return label if label in CANDIDATE_LABELS else default


def candidate_label_ko(candidate_label: str) -> str:
    """Return Korean display label for a preliminary candidate label."""

    return CANDIDATE_LABEL_KO[normalize_candidate_label(candidate_label)]


def _list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _str_list(value: Any) -> list[str]:
    return [str(item) for item in _list(value) if str(item).strip()]


def _safe_dict(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    if is_dataclass(value):
        return asdict(value)
    return {"value": value}


def to_plain_dict(value: Any) -> Any:
    """Recursively convert dataclasses and containers into JSON-safe primitives."""

    if is_dataclass(value):
        return {key: to_plain_dict(val) for key, val in asdict(value).items()}
    if isinstance(value, Mapping):
        return {str(key): to_plain_dict(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_plain_dict(item) for item in value]
    return value


# -----------------------------------------------------------------------------
# Schema dataclasses
# -----------------------------------------------------------------------------


@dataclass
class MetricSnapshot:
    """Common metric snapshot used by Auditor and Chair."""

    name: str
    value: Any
    unit: str = ""
    period: str = "as_of_run"
    formula: str = ""
    source_refs: list[dict[str, Any]] = dc_field(default_factory=list)
    missing: bool = False
    interpretation: str = ""

    def to_dict(self) -> dict[str, Any]:
        return to_plain_dict(self)


@dataclass
class DMAInputs:
    """Common DMA inputs for downstream Auditor reconciliation."""

    data_coverage: float = 0.0
    source_authority_score: float = 0.0
    recency_score: float = 0.0
    conflict_count: int = 0
    missing_critical_count: int = 0
    notes: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = to_plain_dict(self)
        payload["data_coverage"] = max(0.0, min(1.0, float(payload.get("data_coverage") or 0.0)))
        payload["source_authority_score"] = max(
            0.0, min(1.0, float(payload.get("source_authority_score") or 0.0))
        )
        payload["recency_score"] = max(0.0, min(1.0, float(payload.get("recency_score") or 0.0)))
        payload["conflict_count"] = max(0, int(payload.get("conflict_count") or 0))
        payload["missing_critical_count"] = max(0, int(payload.get("missing_critical_count") or 0))
        return payload


@dataclass
class RoutingAlignment:
    """Compact use of JB Affiliate Router output."""

    primary_affiliate_candidates: list[str] = dc_field(default_factory=list)
    secondary_affiliate_candidates: list[str] = dc_field(default_factory=list)
    group_coordinator_candidates: list[str] = dc_field(default_factory=list)
    deferred_affiliate_candidates: list[str] = dc_field(default_factory=list)
    joint_review_required: bool = False
    routed_affiliates: list[str] = dc_field(default_factory=list)
    routing_reason: str = ""
    source_path: str = ""
    notes: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return to_plain_dict(self)


@dataclass
class LawPolicyAlignment:
    """Law/API or manual reference alignment for one affiliate."""

    affiliate: str
    role_code: str = ""
    reference_name: str = ""
    expected_law_name: str = ""
    selected_law_name: str = ""
    api_target: str = ""
    lookup_status: str = "not_checked"
    has_usable_source_ref: bool = False
    alignment_status: str = "missing"
    source_refs: list[dict[str, Any]] = dc_field(default_factory=list)
    manual_reference_only: bool = False
    notes: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return to_plain_dict(self)


@dataclass
class AffiliatePolicyPrecheck:
    """Preliminary candidate opinion for one JB affiliate.

    This is not a final approval/rejection decision. It is a structured handoff
    to Auditor Step 3.
    """

    affiliate: str
    candidate_label: str = SUPPLEMENT_REQUEST_CANDIDATE
    korean_label: str = "유보·보완요청 후보"
    route_type: str = "unrouted"
    matched_roles: list[str] = dc_field(default_factory=list)
    policy_basis: list[str] = dc_field(default_factory=list)
    law_basis: list[str] = dc_field(default_factory=list)
    agent_basis: list[str] = dc_field(default_factory=list)
    basis: list[str] = dc_field(default_factory=list)
    conditions: list[str] = dc_field(default_factory=list)
    followups: list[str] = dc_field(default_factory=list)
    risk_notes: list[str] = dc_field(default_factory=list)
    data_gaps: list[str] = dc_field(default_factory=list)
    available_agent_checks: list[str] = dc_field(default_factory=list)
    missing_agent_checks: list[str] = dc_field(default_factory=list)
    source_refs: list[dict[str, Any]] = dc_field(default_factory=list)
    is_final_decision: bool = False
    final_decision_owner: str = "auditor"
    auditor_handoff_note: str = (
        "JB Business Agent가 생성한 계열사별 후보 의견이다. "
        "최종 승인/조건부 승인/유보·보완요청/부결은 Auditor가 결정한다."
    )

    def __post_init__(self) -> None:
        normalized = normalize_candidate_label(self.candidate_label)
        self.candidate_label = normalized
        self.korean_label = CANDIDATE_LABEL_KO[normalized]
        self.is_final_decision = False
        self.final_decision_owner = "auditor"

    def to_dict(self) -> dict[str, Any]:
        payload = to_plain_dict(self)
        payload["candidate_label"] = normalize_candidate_label(payload.get("candidate_label"))
        payload["korean_label"] = CANDIDATE_LABEL_KO[payload["candidate_label"]]
        payload["is_final_decision"] = False
        payload["final_decision_owner"] = "auditor"
        return payload


@dataclass
class DecisionBoundary:
    """Explicit boundary between JB Business Agent, Auditor, and Chair."""

    agent_makes_final_decision: bool = False
    preliminary_candidate_opinion_only: bool = True
    auditor_final_decision_owner: bool = True
    chair_final_report_owner: bool = True
    forbidden_phrases: list[str] = dc_field(default_factory=lambda: list(FORBIDDEN_FINAL_DECISION_PHRASES))
    allowed_candidate_labels: dict[str, str] = dc_field(default_factory=lambda: dict(CANDIDATE_LABEL_KO))

    def to_dict(self) -> dict[str, Any]:
        return to_plain_dict(self)


@dataclass
class AuditorStep3Handoff:
    """Payload summary for Auditor Step 3."""

    auditor_stage: str = AUDITOR_STAGE
    final_decision_allowed: bool = False
    use_for: list[str] = dc_field(
        default_factory=lambda: [
            "deal_role과 계열사 라우팅 정합성 확인",
            "법령/API source_refs 존재 여부 확인",
            "금융통계정보시스템/FISIS 업권 여력 source_refs 존재 여부 확인",
            "계열사별 preliminary candidate opinion 검증",
            "Risk Agent 결과를 활용한 JB금융지주 평판 리스크 1차 연결 검증",
            "Risk Agent + JB Business 법령/API alignment 기반 규제 리스크 1차 연결 검증",
            "Finance Agent + Risk Agent 결과를 결합한 JB금융지주 재무 리스크 검증",
            "다른 Specialist Agent summary와 충돌 여부 확인",
            "DMA Reconciliation으로 넘길 data_gaps와 missing_critical_count 확인",
        ]
    )
    required_inputs: list[str] = dc_field(
        default_factory=lambda: [
            "jb_business_intake_bundle",
            "affiliate_policy_precheck",
            "law_policy_alignment",
            "financial_statistics_alignment",
            "group_strategy_alignment",
            "affiliate_category_fit",
            "group_reputation_risk",
            "group_regulatory_risk",
            "group_financial_risk",
            "agent_summary_file_hints",
        ]
    )
    validation_rules: list[dict[str, Any]] = dc_field(
        default_factory=lambda: [
            {
                "rule_id": "GFR_CONFLICT_FINANCE_POSITIVE_BUT_GROUP_CRITICAL",
                "description": "group_financial_risk가 critical인데 Finance domain_label이 positive이면 원인 충돌을 검증한다.",
                "target": "group_financial_risk + finance_bridge",
                "failure_action": "Auditor Step 3~4에서 충돌 사유를 Chair 주요 리스크 또는 보완요청으로 전달",
            },
            {
                "rule_id": "GFR_CRITICAL_REQUIRES_SOURCE_REFS",
                "description": "재무 리스크 critical/caution 사유는 source_refs 없이 통과시키지 않는다.",
                "target": "group_financial_risk.source_refs",
                "failure_action": "source_refs 보완 전까지 insufficient 또는 보완요청 후보",
            },
            {
                "rule_id": "GFR_CORE_FINANCE_METRICS_NOT_NULL",
                "description": "debt_ratio, current_ratio, ocf_coverage, debt_due_within_1y_ratio 핵심값 결측 여부를 검증한다.",
                "target": "group_financial_risk.finance_metric_overview",
                "failure_action": "핵심 결측값이 있으면 Finance 재수집/재실행 follow-up",
            },
            {
                "rule_id": "GFR_RISK_EVENT_REQUIRES_EVENT_SOURCE",
                "description": "Risk event 기반 critical/caution이면 event_id 또는 risk_packet_path/source_ref를 확인한다.",
                "target": "group_financial_risk.representative_events",
                "failure_action": "event evidence 없으면 Risk Agent packet 재검증",
            },
            {
                "rule_id": "Chair report must include group_financial_risk when critical",
                "description": "group_financial_risk critical이면 Chair 주요 리스크 3개 안에 재무 리스크 문단을 포함한다.",
                "target": "chair_report",
                "failure_action": "Chair JB금융지주 그룹 리스크 관제 섹션 강제 삽입",
            },
        ]
    )
    notes: str = (
        "JB Business Agent output은 Auditor Step 3의 정책·계열사 정합성 검증 재료이며 "
        "최종 승인/조건부 승인/유보·보완요청/부결 판단 그 자체가 아니다."
    )

    def to_dict(self) -> dict[str, Any]:
        return to_plain_dict(self)


@dataclass
class JBBusinessAgentPacket:
    """Canonical packet produced by ``jb_business_agent``."""

    agent: str = AGENT_NAME
    agent_name: str = AGENT_NAME
    agent_display_name: str = AGENT_DISPLAY_NAME
    schema_version: str = JB_BUSINESS_SCHEMA_VERSION
    status: str = "DRAFT_SCHEMA_ONLY"
    generated_at: str = dc_field(default_factory=now_iso)
    company_dir: str = ""
    company: str = ""
    company_name: str = ""
    field: str = "반도체"
    input_bundle_path: str = ""
    affiliate_lens: list[str] = dc_field(default_factory=lambda: list(DEFAULT_AFFILIATE_LENS))
    summary: str = ""
    domain_label: str = "insufficient"
    domain_signal: float = 0.0
    routing_alignment: RoutingAlignment = dc_field(default_factory=RoutingAlignment)
    affiliate_policy_precheck: dict[str, AffiliatePolicyPrecheck] = dc_field(default_factory=dict)
    law_policy_alignment: dict[str, LawPolicyAlignment] = dc_field(default_factory=dict)
    financial_statistics_alignment: dict[str, Any] = dc_field(default_factory=dict)
    group_strategy_alignment: dict[str, Any] = dc_field(default_factory=dict)
    affiliate_category_fit: dict[str, Any] = dc_field(default_factory=dict)
    # Top-level group-risk surfaces for Auditor, Chair and Dashboard.
    # The same blocks are still mirrored in metric_snapshots for backward compatibility.
    group_risk_assessment: dict[str, Any] = dc_field(default_factory=dict)
    group_financial_risk_effect: dict[str, Any] = dc_field(default_factory=dict)
    group_risk_auditor_rules: list[dict[str, Any]] = dc_field(default_factory=list)
    metric_snapshots: list[MetricSnapshot] = dc_field(default_factory=list)
    key_findings: list[str] = dc_field(default_factory=list)
    key_risks: list[str] = dc_field(default_factory=list)
    condition_candidates: list[str] = dc_field(default_factory=list)
    required_followups: list[str] = dc_field(default_factory=list)
    data_gaps: list[str] = dc_field(default_factory=list)
    dma_inputs: DMAInputs = dc_field(default_factory=DMAInputs)
    decision_boundary: DecisionBoundary = dc_field(default_factory=DecisionBoundary)
    auditor_step3_handoff: AuditorStep3Handoff = dc_field(default_factory=AuditorStep3Handoff)
    source_refs: list[dict[str, Any]] = dc_field(default_factory=list)
    output_files: dict[str, str] = dc_field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = to_plain_dict(self)
        payload["agent"] = AGENT_NAME
        payload["agent_name"] = AGENT_NAME
        payload["agent_display_name"] = AGENT_DISPLAY_NAME
        payload["domain_label"] = normalize_domain_label(payload.get("domain_label"))
        payload["domain_signal"] = clamp_domain_signal(payload.get("domain_signal"))
        payload["company_name"] = payload.get("company_name") or payload.get("company") or ""
        payload["decision_boundary"]["agent_makes_final_decision"] = False
        payload["decision_boundary"]["auditor_final_decision_owner"] = True
        payload["auditor_step3_handoff"]["final_decision_allowed"] = False
        return payload


# -----------------------------------------------------------------------------
# Builders used by upcoming rules.py / runner.py
# -----------------------------------------------------------------------------


def build_empty_dma_inputs(*, missing_critical_count: int = 0, notes: Sequence[str] | None = None) -> DMAInputs:
    """Create a conservative DMA input block for early-stage JB Business output."""

    return DMAInputs(
        data_coverage=0.0,
        source_authority_score=0.0,
        recency_score=0.0,
        conflict_count=0,
        missing_critical_count=max(0, int(missing_critical_count or 0)),
        notes=list(notes or []),
    )


def make_metric_snapshot(
    *,
    name: str,
    value: Any,
    unit: str = "",
    period: str = "as_of_run",
    formula: str = "",
    source_refs: Sequence[Mapping[str, Any]] | None = None,
    missing: bool = False,
    interpretation: str = "",
) -> MetricSnapshot:
    """Convenience builder for a common metric snapshot."""

    return MetricSnapshot(
        name=name,
        value=value,
        unit=unit,
        period=period,
        formula=formula,
        source_refs=[dict(item) for item in (source_refs or [])],
        missing=bool(missing),
        interpretation=interpretation,
    )


def make_affiliate_policy_precheck(
    *,
    affiliate: str,
    candidate_label: str = SUPPLEMENT_REQUEST_CANDIDATE,
    route_type: str = "unrouted",
    matched_roles: Sequence[str] | None = None,
    policy_basis: Sequence[str] | None = None,
    law_basis: Sequence[str] | None = None,
    agent_basis: Sequence[str] | None = None,
    basis: Sequence[str] | None = None,
    conditions: Sequence[str] | None = None,
    followups: Sequence[str] | None = None,
    risk_notes: Sequence[str] | None = None,
    data_gaps: Sequence[str] | None = None,
    available_agent_checks: Sequence[str] | None = None,
    missing_agent_checks: Sequence[str] | None = None,
    source_refs: Sequence[Mapping[str, Any]] | None = None,
) -> AffiliatePolicyPrecheck:
    """Create a normalized preliminary affiliate candidate opinion."""

    label = normalize_candidate_label(candidate_label)
    return AffiliatePolicyPrecheck(
        affiliate=affiliate,
        candidate_label=label,
        korean_label=CANDIDATE_LABEL_KO[label],
        route_type=route_type,
        matched_roles=_str_list(matched_roles),
        policy_basis=_str_list(policy_basis),
        law_basis=_str_list(law_basis),
        agent_basis=_str_list(agent_basis),
        basis=_str_list(basis),
        conditions=_str_list(conditions),
        followups=_str_list(followups),
        risk_notes=_str_list(risk_notes),
        data_gaps=_str_list(data_gaps),
        available_agent_checks=_str_list(available_agent_checks),
        missing_agent_checks=_str_list(missing_agent_checks),
        source_refs=[dict(item) for item in (source_refs or [])],
    )


def make_law_policy_alignment(
    *,
    affiliate: str,
    role_code: str = "",
    reference_name: str = "",
    expected_law_name: str = "",
    selected_law_name: str = "",
    api_target: str = "",
    lookup_status: str = "not_checked",
    source_refs: Sequence[Mapping[str, Any]] | None = None,
    manual_reference_only: bool = False,
    notes: Sequence[str] | None = None,
) -> LawPolicyAlignment:
    """Create a normalized law-policy alignment item."""

    refs = [dict(item) for item in (source_refs or [])]
    has_source = bool(refs)
    if manual_reference_only:
        status = "manual_reference_only"
    elif has_source and selected_law_name:
        status = "source_ref_available"
    elif lookup_status in {"success", "not_checked"} and not has_source:
        status = "missing_source_ref"
    else:
        status = "lookup_error"
    return LawPolicyAlignment(
        affiliate=affiliate,
        role_code=role_code,
        reference_name=reference_name,
        expected_law_name=expected_law_name,
        selected_law_name=selected_law_name,
        api_target=api_target,
        lookup_status=lookup_status,
        has_usable_source_ref=has_source,
        alignment_status=status,
        source_refs=refs,
        manual_reference_only=manual_reference_only,
        notes=_str_list(notes),
    )


def build_routing_alignment_from_router(router_payload: Mapping[str, Any] | None, *, source_path: str = "") -> RoutingAlignment:
    """Build a compact RoutingAlignment from jb_affiliate_router output."""

    payload = _safe_dict(router_payload)
    ctx = payload.get("jb_affiliate_routing_context") if isinstance(payload.get("jb_affiliate_routing_context"), dict) else payload
    primary = _str_list(ctx.get("primary_affiliate_candidates"))
    secondary = _str_list(ctx.get("secondary_affiliate_candidates"))
    group = _str_list(ctx.get("group_coordinator_candidates"))
    deferred = _str_list(ctx.get("deferred_affiliate_candidates"))
    routed: list[str] = []
    for item in primary + secondary + group:
        if item not in routed:
            routed.append(item)
    return RoutingAlignment(
        primary_affiliate_candidates=primary,
        secondary_affiliate_candidates=secondary,
        group_coordinator_candidates=group,
        deferred_affiliate_candidates=deferred,
        joint_review_required=bool(ctx.get("joint_review_required")),
        routed_affiliates=routed,
        routing_reason=str(ctx.get("routing_reason") or ""),
        source_path=source_path,
        notes=_str_list(ctx.get("notes")),
    )


def make_policy_precheck_metric(
    affiliate_policy_precheck: Mapping[str, AffiliatePolicyPrecheck | Mapping[str, Any]],
) -> MetricSnapshot:
    """Represent affiliate policy precheck as a common metric snapshot."""

    value: dict[str, Any] = {}
    for affiliate, item in affiliate_policy_precheck.items():
        item_dict = item.to_dict() if hasattr(item, "to_dict") else dict(item)  # type: ignore[arg-type]
        value[str(affiliate)] = {
            "candidate_label": normalize_candidate_label(item_dict.get("candidate_label")),
            "korean_label": CANDIDATE_LABEL_KO[normalize_candidate_label(item_dict.get("candidate_label"))],
            "route_type": item_dict.get("route_type", ""),
            "is_final_decision": False,
            "final_decision_owner": "auditor",
        }
    return MetricSnapshot(
        name="affiliate_policy_precheck",
        value=value,
        unit="policy_candidate_map",
        period="as_of_run",
        formula="affiliate_policy.py + law_api_results + jb_affiliate_router + specialist_agent_summaries",
        source_refs=[],
        missing=not bool(value),
        interpretation="Auditor Step 3 Policy/Affiliate Fit 검토용 계열사별 후보 의견",
    )


def build_default_packet(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    input_bundle_path: str = "",
    status: str = "SCHEMA_READY",
    summary: str | None = None,
) -> JBBusinessAgentPacket:
    """Create a conservative default JB Business Agent packet."""

    text = summary or (
        "JB Business Agent schema is ready. 실제 계열사별 후보 의견은 "
        "jb_business_intake_bundle, affiliate_policy, law_api_results, specialist agent summaries를 "
        "rules.py에서 해석한 뒤 생성한다."
    )
    return JBBusinessAgentPacket(
        status=status,
        company_dir=company_dir,
        company=company,
        company_name=company,
        field=field,
        input_bundle_path=input_bundle_path,
        summary=text,
        domain_label="insufficient",
        domain_signal=0.0,
        dma_inputs=build_empty_dma_inputs(
            missing_critical_count=1,
            notes=["schemas.py 단계에서는 실제 후보 의견을 생성하지 않는다."],
        ),
        data_gaps=["jb_business_agent.rules.py 미실행", "계열사별 preliminary candidate opinion 미생성"],
        required_followups=[
            "jb_business_agent.rules.py에서 affiliate_policy_precheck 생성",
            "jb_business_agent.runner.py에서 canonical packet 저장",
            "Auditor Step 3에서 affiliate_policy_precheck 검증",
        ],
    )


# -----------------------------------------------------------------------------
# Lightweight validation helpers
# -----------------------------------------------------------------------------


def collect_forbidden_phrase_hits(payload: Mapping[str, Any]) -> list[str]:
    """Return forbidden final-decision phrases found in serialized payload."""

    text = str(to_plain_dict(payload))
    return [phrase for phrase in FORBIDDEN_FINAL_DECISION_PHRASES if phrase in text]


def validate_jb_business_packet(packet: Mapping[str, Any] | JBBusinessAgentPacket) -> list[str]:
    """Return validation warnings for a JB Business Agent packet.

    Empty list means the packet satisfies the lightweight schema contract.
    This validator intentionally returns warnings rather than raising because
    early pipeline stages may operate with partial upstream inputs.
    """

    payload = packet.to_dict() if hasattr(packet, "to_dict") else dict(packet)  # type: ignore[arg-type]
    warnings: list[str] = []

    if payload.get("agent") != AGENT_NAME:
        warnings.append(f"agent must be {AGENT_NAME!r}")
    if payload.get("agent_display_name") != AGENT_DISPLAY_NAME:
        warnings.append(f"agent_display_name must be {AGENT_DISPLAY_NAME!r}")
    if normalize_domain_label(payload.get("domain_label")) != payload.get("domain_label"):
        warnings.append("domain_label is outside allowed vocabulary")
    signal = payload.get("domain_signal")
    try:
        if not -1.0 <= float(signal) <= 1.0:
            warnings.append("domain_signal must be between -1.0 and 1.0")
    except Exception:
        warnings.append("domain_signal must be numeric")

    boundary = payload.get("decision_boundary") or {}
    if boundary.get("agent_makes_final_decision") is not False:
        warnings.append("decision_boundary.agent_makes_final_decision must be false")
    if boundary.get("auditor_final_decision_owner") is not True:
        warnings.append("decision_boundary.auditor_final_decision_owner must be true")

    for affiliate, item in (payload.get("affiliate_policy_precheck") or {}).items():
        if normalize_candidate_label((item or {}).get("candidate_label")) != (item or {}).get("candidate_label"):
            warnings.append(f"affiliate_policy_precheck[{affiliate}] has invalid candidate_label")
        if (item or {}).get("is_final_decision") is not False:
            warnings.append(f"affiliate_policy_precheck[{affiliate}].is_final_decision must be false")

    forbidden_hits = collect_forbidden_phrase_hits(payload)
    # The exact forbidden phrase list is allowed inside decision_boundary as a policy guard.
    # Warn only when forbidden phrases appear outside the boundary block.
    boundary_text = str(boundary)
    for phrase in forbidden_hits:
        if phrase not in boundary_text:
            warnings.append(f"forbidden final-decision phrase found outside boundary: {phrase}")

    return warnings


__all__ = [
    "AGENT_NAME",
    "AGENT_DISPLAY_NAME",
    "JB_BUSINESS_SCHEMA_VERSION",
    "AUDITOR_STAGE",
    "DOMAIN_LABELS",
    "CANDIDATE_LABELS",
    "CANDIDATE_LABEL_KO",
    "FORBIDDEN_FINAL_DECISION_PHRASES",
    "DEFAULT_AFFILIATE_LENS",
    "MetricSnapshot",
    "DMAInputs",
    "RoutingAlignment",
    "LawPolicyAlignment",
    "AffiliatePolicyPrecheck",
    "DecisionBoundary",
    "AuditorStep3Handoff",
    "JBBusinessAgentPacket",
    "now_iso",
    "clamp_domain_signal",
    "normalize_domain_label",
    "normalize_candidate_label",
    "candidate_label_ko",
    "to_plain_dict",
    "build_empty_dma_inputs",
    "make_metric_snapshot",
    "make_affiliate_policy_precheck",
    "make_law_policy_alignment",
    "build_routing_alignment_from_router",
    "make_policy_precheck_metric",
    "build_default_packet",
    "collect_forbidden_phrase_hits",
    "validate_jb_business_packet",
]
