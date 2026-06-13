from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .schemas import AffiliateRoute, JBAffiliateRoutingContext

ROUTER_POLICY_VERSION = "jb_affiliate_router_v1.2_dma_connected"

AFFILIATE_ORDER: tuple[str, ...] = (
    "전북은행",
    "광주은행",
    "JB우리캐피탈",
    "JB자산운용",
    "JB인베스트먼트",
    "JB금융지주",
)

BUSINESS_AFFILIATES: tuple[str, ...] = (
    "전북은행",
    "광주은행",
    "JB우리캐피탈",
    "JB자산운용",
    "JB인베스트먼트",
)

GROUP_AFFILIATE = "JB금융지주"

AFFILIATE_DEFINITIONS: dict[str, dict[str, Any]] = {
    "전북은행": {
        "business_scope": "은행 기업여신, 운전자금, 시설자금, 거래관계 기반 중소·중견기업 금융지원",
        "recommended_intakes": ["finance", "credit_collateral", "customer_contract", "risk", "macro", "jb_business"],
        "recommended_agents": ["Finance", "Credit & Collateral", "Customer Contract", "Risk", "Macro", "JB Business/Fit"],
        "next_action_focus": ["기업여신 상담 후보", "운전자금/시설자금 공동검토", "여신조건 사전검토"],
        "post_monitoring_focus": ["현금흐름 변화", "차입금 증가", "연체·부실 조기경보", "주요 거래처 변화"],
    },
    "광주은행": {
        "business_scope": "은행 기업여신, 지역·중소·중견기업 금융지원, 거래관계 기반 기업금융",
        "recommended_intakes": ["finance", "credit_collateral", "customer_contract", "risk", "macro", "jb_business"],
        "recommended_agents": ["Finance", "Credit & Collateral", "Customer Contract", "Risk", "Macro", "JB Business/Fit"],
        "next_action_focus": ["기업여신 상담 후보", "지역/중소기업 금융지원 관점 검토", "공동여신 가능성 검토"],
        "post_monitoring_focus": ["현금흐름 변화", "차입금 증가", "연체·부실 조기경보", "거래관계 변화"],
    },
    "JB우리캐피탈": {
        "business_scope": "설비금융, 리스, 장비금융, 캐피탈성 기업금융, 구조화금융 검토",
        "recommended_intakes": ["facility_leasing", "finance", "credit_collateral", "risk", "customer_contract", "jb_business"],
        "recommended_agents": ["Facility & Leasing", "Finance", "Credit & Collateral", "Risk", "Customer Contract", "JB Business/Fit"],
        "next_action_focus": ["설비금융/리스 후보", "장비금융 구조 검토", "은행 시설자금 공동검토 여부 판단"],
        "post_monitoring_focus": ["리스료 연체", "설비 가동률", "자산가치 변화", "차주 신용 변화"],
    },
    "JB자산운용": {
        "business_scope": "상장자산 포트폴리오 편입, 펀드 운용, 유동성·변동성·환매 리스크 관리",
        "recommended_intakes": ["liquidity", "valuation", "market", "risk", "macro", "jb_business"],
        "recommended_agents": ["Liquidity", "Valuation", "Market", "Risk", "Macro", "JB Business/Fit"],
        "next_action_focus": ["포트폴리오 편입 후보", "운용 한도 검토", "유동성·변동성 관점 검토"],
        "post_monitoring_focus": ["거래대금 변화", "변동성 확대", "MDD 확대", "거래정지·공시 리스크"],
    },
    "JB인베스트먼트": {
        "business_scope": "벤처·전략투자, 신기술·신성장 사업 발굴, 투자 후 모니터링",
        "recommended_intakes": ["tech", "customer_contract", "valuation", "market", "risk", "jb_business"],
        "recommended_agents": ["Tech/IP", "Customer Contract", "Valuation", "Market", "Risk", "JB Business/Fit"],
        "next_action_focus": ["전략투자 후보", "투자검토 메모 후보", "기술/IP·사업화 관점 검토"],
        "post_monitoring_focus": ["기술사업화 지연", "고객채택 변화", "후속투자·희석 이벤트", "회수 가능성 변화"],
    },
    "JB금융지주": {
        "business_scope": "그룹 포트폴리오 배분, 계열사 공동검토, 위험전이·이해상충·내부통제 관제",
        "recommended_intakes": ["jb_business", "risk", "macro"],
        "recommended_agents": ["JB Business/Fit", "Risk", "Macro"],
        "next_action_focus": ["그룹 공동검토 관제", "주관/공동검토 계열사 배분", "그룹 리스크 관제"],
        "post_monitoring_focus": ["그룹 익스포저 집중", "위험전이", "이해상충", "내부통제 이슈"],
    },
}

ROLE_TO_AFFILIATE_RULES: dict[str, dict[str, tuple[str, ...]]] = {
    "R1_BANK_CREDIT_SCREENING": {
        "primary": ("전북은행", "광주은행"),
        "secondary": (),
        "group": (GROUP_AFFILIATE,),
    },
    "R2_FACILITY_LEASING_FINANCE": {
        "primary": ("JB우리캐피탈",),
        "secondary": ("전북은행", "광주은행"),
        "group": (GROUP_AFFILIATE,),
    },
    "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": {
        "primary": ("JB자산운용",),
        "secondary": (),
        "group": (GROUP_AFFILIATE,),
    },
    "R4_VENTURE_STRATEGIC_INVESTMENT": {
        "primary": ("JB인베스트먼트",),
        "secondary": (),
        "group": (GROUP_AFFILIATE,),
    },
    "R5_CUSTOMER_CONTRACT_SUPPLY_CHAIN_FINANCE": {
        "primary": ("전북은행", "광주은행", "JB우리캐피탈"),
        "secondary": (),
        "group": (GROUP_AFFILIATE,),
    },
    "R6_GROUP_STRATEGIC_ALLOCATION": {
        "primary": (GROUP_AFFILIATE,),
        "secondary": (),
        "group": (),
    },
}

TAG_TO_AFFILIATE_BONUS: dict[str, dict[str, int]] = {
    "working_capital_opportunity": {"전북은행": 15, "광주은행": 15},
    "facility_loan_opportunity": {"전북은행": 12, "광주은행": 12, "JB우리캐피탈": 8},
    "facility_leasing_opportunity": {"JB우리캐피탈": 18},
    "equipment_leasing_opportunity": {"JB우리캐피탈": 18},
    "asset_repossession_based_finance": {"JB우리캐피탈": 12},
    "structured_finance_opportunity": {"JB우리캐피탈": 12, "JB금융지주": 8},
    "portfolio_inclusion_opportunity": {"JB자산운용": 18},
    "asset_management_opportunity": {"JB자산운용": 18},
    "strategic_investment_opportunity": {"JB인베스트먼트": 18, "JB금융지주": 8},
    "venture_investment_opportunity": {"JB인베스트먼트": 18},
    "technology_partnership_opportunity": {"JB인베스트먼트": 12, "JB금융지주": 10},
    "supply_chain_finance_opportunity": {"전북은행": 10, "광주은행": 10, "JB우리캐피탈": 12},
    "customer_contract_finance_opportunity": {"전북은행": 10, "광주은행": 10, "JB우리캐피탈": 12},
    "joint_affiliate_review_required": {"JB금융지주": 25},
    "post_monitoring_required": {"JB금융지주": 8},
    "group_allocation_required": {"JB금융지주": 25},
}

ALL_INTAKES: tuple[str, ...] = (
    "finance",
    "facility_leasing",
    "liquidity",
    "risk",
    "macro",
    "jb_business",
    "credit_collateral",
    "customer_contract",
    "tech",
    "valuation",
    "market",
)

ALL_AGENTS: tuple[str, ...] = (
    "Finance",
    "Facility & Leasing",
    "Liquidity",
    "Risk",
    "Macro",
    "JB Business/Fit",
    "Credit & Collateral",
    "Customer Contract",
    "Tech/IP",
    "Valuation",
    "Market",
)


def _clamp(value: int, low: int = 0, high: int = 100) -> int:
    return max(low, min(high, int(value)))


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value).strip()] if str(value).strip() else []




def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _role_prior_bonus(state: dict[str, dict[str, Any]], ctx: dict[str, Any]) -> None:
    """Carry 0-step DMA role priors into affiliate routing without overriding role ownership.

    The bonus is intentionally smaller than the deterministic primary-role rule.
    It keeps material secondary role priors visible for Auditor Step 4 while
    preserving the Router's responsibility boundary.
    """
    priors = _as_dict(ctx.get("dma_role_priors"))
    if not priors:
        return
    for role, raw_prior in priors.items():
        prior = max(0.0, min(1.0, _safe_float(raw_prior)))
        if prior <= 0:
            continue
        rules = ROLE_TO_AFFILIATE_RULES.get(str(role)) or {}
        primary_bonus = int(round(prior * 24))
        secondary_bonus = int(round(prior * 12))
        group_bonus = int(round(prior * 10))
        for affiliate in rules.get("primary", ()):  # type: ignore[arg-type]
            if primary_bonus > 0:
                _add_route_score(state, affiliate, primary_bonus, role=str(role), basis=f"dma_role_prior:{role}={prior:.4f}")
        for affiliate in rules.get("secondary", ()):  # type: ignore[arg-type]
            if secondary_bonus > 0:
                _add_route_score(state, affiliate, secondary_bonus, role=str(role), basis=f"dma_role_prior_secondary:{role}={prior:.4f}")
        for affiliate in rules.get("group", ()):  # type: ignore[arg-type]
            if group_bonus > 0:
                _add_route_score(state, affiliate, group_bonus, role=str(role), basis=f"dma_role_prior_group:{role}={prior:.4f}")


def _affiliate_priors_from_routes(routes: list[AffiliateRoute]) -> dict[str, float]:
    scores = {route.affiliate: max(0, int(route.routing_score)) for route in routes}
    total = sum(scores.values())
    if total <= 0:
        return {affiliate: 0.0 for affiliate in AFFILIATE_ORDER}
    return {affiliate: round(scores.get(affiliate, 0) / total, 4) for affiliate in AFFILIATE_ORDER}


def _router_dma_inputs(ctx: dict[str, Any], routes: list[AffiliateRoute], joint_review: bool) -> dict[str, Any]:
    upstream_inputs = _as_dict(ctx.get("dma_inputs"))
    upstream_coverage = _safe_float(upstream_inputs.get("data_coverage"), 0.5)
    upstream_authority = _safe_float(upstream_inputs.get("source_authority_score"), 0.5)
    upstream_recency = _safe_float(upstream_inputs.get("recency_score"), 0.5)
    active_routes = [r for r in routes if r.route_type in {"primary", "secondary", "group_coordinator", "monitor_only"}]
    primary_count = len([r for r in routes if r.route_type == "primary"])
    group_count = len([r for r in routes if r.route_type == "group_coordinator"])
    score_total = sum(max(0, r.routing_score) for r in routes)
    route_coverage = min(1.0, len(active_routes) / max(1, len(AFFILIATE_ORDER)))
    primary_strength = min(1.0, max((r.routing_score for r in routes if r.route_type == "primary"), default=0) / 100)
    return {
        "upstream_data_coverage": round(upstream_coverage, 3),
        "upstream_source_authority_score": round(upstream_authority, 3),
        "upstream_recency_score": round(upstream_recency, 3),
        "router_route_coverage": round(route_coverage, 3),
        "router_primary_strength": round(primary_strength, 3),
        "router_score_total": score_total,
        "primary_affiliate_count": primary_count,
        "group_coordinator_count": group_count,
        "joint_review_required": bool(joint_review),
        "missing_critical_count": 0 if primary_count > 0 and group_count > 0 else 1,
        "reset_policy": upstream_inputs.get("reset_policy") or {},
        "dynamic_occams_window_hint": upstream_inputs.get("dynamic_occams_window_hint") or {
            "prune_if_prior_below": 0.1,
            "never_prune_if_hard_gate_or_group_risk_triggered": True,
        },
    }


def _upstream_deal_role_dma(ctx: dict[str, Any]) -> dict[str, Any]:
    return {
        "deal_role_policy_version": ctx.get("source_policy_version"),
        "decision_label_scope": ctx.get("decision_label_scope"),
        "dma_role_priors": ctx.get("dma_role_priors") or {},
        "dma_inputs": ctx.get("dma_inputs") or {},
        "dma_handoff": ctx.get("dma_handoff") or {},
    }


def _router_dma_handoff(
    *,
    ctx: dict[str, Any],
    routes: list[AffiliateRoute],
    router_dma_inputs: dict[str, Any],
) -> dict[str, Any]:
    affiliate_priors = _affiliate_priors_from_routes(routes)
    return {
        "target_stage": "Auditor Step 3 Policy/Affiliate Fit + Step 4 DMA Reconciliation",
        "purpose": "0단계 Role prior를 1단계 계열사 routing prior로 연결하여 후속 11개 Intake/Agent 실행 우선순위와 Auditor DMA 조정에 전달",
        "not_decision_label": True,
        "upstream_role_priors": ctx.get("dma_role_priors") or {},
        "affiliate_priors": affiliate_priors,
        "active_affiliates": [r.affiliate for r in routes if r.route_type in {"primary", "secondary", "group_coordinator", "monitor_only"}],
        "primary_affiliates": [r.affiliate for r in routes if r.route_type == "primary"],
        "secondary_affiliates": [r.affiliate for r in routes if r.route_type == "secondary"],
        "group_coordinators": [r.affiliate for r in routes if r.route_type == "group_coordinator"],
        "quality_inputs": {
            "upstream_data_coverage": router_dma_inputs.get("upstream_data_coverage"),
            "upstream_source_authority_score": router_dma_inputs.get("upstream_source_authority_score"),
            "router_route_coverage": router_dma_inputs.get("router_route_coverage"),
            "router_primary_strength": router_dma_inputs.get("router_primary_strength"),
            "missing_critical_count": router_dma_inputs.get("missing_critical_count"),
        },
        "reset_policy": router_dma_inputs.get("reset_policy") or {},
        "model_space_control": router_dma_inputs.get("dynamic_occams_window_hint") or {},
    }


def _unique(items: list[str] | tuple[str, ...]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def extract_deal_role_context(payload: dict[str, Any]) -> dict[str, Any]:
    """Return the inner deal_role_policy_context from several compatible payload shapes."""
    if not isinstance(payload, dict):
        return {}
    inner = payload.get("deal_role_policy_context")
    if isinstance(inner, dict):
        return inner
    return payload


def load_deal_role_context(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"deal_role context not found: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("deal_role context JSON must be an object")
    return extract_deal_role_context(data)


def _add_route_score(
    state: dict[str, dict[str, Any]],
    affiliate: str,
    amount: int,
    *,
    role: str | None = None,
    tag: str | None = None,
    basis: str,
) -> None:
    if affiliate not in state:
        return
    state[affiliate]["score"] += int(amount)
    state[affiliate]["basis"].append(basis)
    if role:
        state[affiliate]["roles"].append(role)
    if tag:
        state[affiliate]["tags"].append(tag)


def _score_from_roles(ctx: dict[str, Any]) -> dict[str, dict[str, Any]]:
    state: dict[str, dict[str, Any]] = {
        affiliate: {"score": 0, "roles": [], "tags": [], "basis": []} for affiliate in AFFILIATE_ORDER
    }

    primary_role = str(ctx.get("primary_role") or "").strip()
    secondary_roles = _as_list(ctx.get("secondary_roles"))
    business_tags = _as_list(ctx.get("business_opportunity_tags"))
    hint = ctx.get("affiliate_mapping_hint") if isinstance(ctx.get("affiliate_mapping_hint"), dict) else {}

    # 1) Role-based routing. Primary role drives route; secondary roles add weaker candidates.
    roles_in_order = [primary_role] + [r for r in secondary_roles if r and r != primary_role]
    for idx, role in enumerate(roles_in_order):
        if not role or role not in ROLE_TO_AFFILIATE_RULES:
            continue
        is_primary_role = idx == 0
        rules = ROLE_TO_AFFILIATE_RULES[role]
        primary_points = 70 if is_primary_role else 35
        secondary_points = 35 if is_primary_role else 18
        group_points = 30 if is_primary_role else 18

        for affiliate in rules.get("primary", ()):  # type: ignore[arg-type]
            _add_route_score(
                state,
                affiliate,
                primary_points,
                role=role,
                basis=f"{role} {'primary' if is_primary_role else 'secondary'} role primary affiliate rule",
            )
        for affiliate in rules.get("secondary", ()):  # type: ignore[arg-type]
            _add_route_score(
                state,
                affiliate,
                secondary_points,
                role=role,
                basis=f"{role} {'primary' if is_primary_role else 'secondary'} role secondary affiliate rule",
            )
        for affiliate in rules.get("group", ()):  # type: ignore[arg-type]
            _add_route_score(
                state,
                affiliate,
                group_points,
                role=role,
                basis=f"{role} group coordinator rule",
            )

    # 2) 0-step affiliate hint bonus. This does not override role mapping; it nudges it.
    for affiliate in _as_list(hint.get("primary") if isinstance(hint, dict) else None):
        _add_route_score(state, affiliate, 15, basis="deal_role affiliate_mapping_hint.primary")
    for affiliate in _as_list(hint.get("secondary") if isinstance(hint, dict) else None):
        _add_route_score(state, affiliate, 8, basis="deal_role affiliate_mapping_hint.secondary")

    # 3) Business opportunity tags.
    for tag in business_tags:
        for affiliate, points in TAG_TO_AFFILIATE_BONUS.get(tag, {}).items():
            _add_route_score(state, affiliate, points, tag=tag, basis=f"business_opportunity_tag:{tag}")

    # 4) 0-step DMA role priors: keep material downstream role probabilities visible.
    _role_prior_bonus(state, ctx)

    # 5) R4 may become secondary JB우리캐피탈 only when structured finance signals exist.
    structured_tags = {"structured_finance_opportunity", "facility_loan_opportunity"}
    if primary_role == "R4_VENTURE_STRATEGIC_INVESTMENT" and structured_tags.intersection(business_tags):
        _add_route_score(
            state,
            "JB우리캐피탈",
            15,
            role=primary_role,
            basis="R4 with structured/capital finance tag enables JB우리캐피탈 secondary candidate",
        )

    # 6) If multiple business affiliates are active, add group coordinator.
    active_business_count = sum(1 for a in BUSINESS_AFFILIATES if state[a]["score"] > 0)
    if active_business_count >= 2:
        _add_route_score(
            state,
            GROUP_AFFILIATE,
            25,
            basis="multiple business affiliates active, group coordination required",
        )

    return state


def _primary_affiliates_for_role(primary_role: str) -> list[str]:
    rules = ROLE_TO_AFFILIATE_RULES.get(primary_role) or {}
    return list(rules.get("primary", ()))


def _secondary_affiliates_for_role(primary_role: str) -> list[str]:
    rules = ROLE_TO_AFFILIATE_RULES.get(primary_role) or {}
    return list(rules.get("secondary", ()))


def _determine_route_type(
    affiliate: str,
    score: int,
    *,
    primary_role: str,
    hint_primary: list[str],
    hint_secondary: list[str],
    joint_review: bool,
) -> str:
    """Return a stable route type.

    The previous score-only logic could demote the highest-scoring business affiliate to
    `secondary` in some local environments. This function makes the role mapping explicit:
    if the 0-step primary_role maps an affiliate as a primary business owner, it remains
    `primary` whenever the score is positive. Scores still rank strength, but they do not
    override the role-to-affiliate responsibility boundary.
    """
    if affiliate == GROUP_AFFILIATE:
        if score >= 45 or joint_review or primary_role == "R6_GROUP_STRATEGIC_ALLOCATION":
            return "group_coordinator"
        if score > 0:
            return "monitor_only"
        return "deferred"

    primary_affiliates = _primary_affiliates_for_role(primary_role)
    secondary_affiliates = _secondary_affiliates_for_role(primary_role)

    if score > 0 and (affiliate in primary_affiliates or affiliate in hint_primary):
        return "primary"
    if score > 0 and (affiliate in secondary_affiliates or affiliate in hint_secondary):
        return "secondary"
    if score >= 70:
        return "primary"
    if score >= 25:
        return "secondary"
    if score > 0:
        return "monitor_only"
    return "deferred"

def _make_affiliate_route(affiliate: str, raw: dict[str, Any], route_type: str, score: int) -> AffiliateRoute:
    definition = AFFILIATE_DEFINITIONS[affiliate]
    return AffiliateRoute(
        affiliate=affiliate,
        route_type=route_type,  # type: ignore[arg-type]
        routing_score=score,
        matched_roles=_unique(raw.get("roles") or []),
        matched_business_tags=_unique(raw.get("tags") or []),
        business_scope=str(definition.get("business_scope") or ""),
        routing_basis=_unique(raw.get("basis") or []),
        recommended_intakes=list(definition.get("recommended_intakes") or []),
        recommended_agents=list(definition.get("recommended_agents") or []),
        next_action_focus=list(definition.get("next_action_focus") or []),
        post_monitoring_focus=list(definition.get("post_monitoring_focus") or []),
        handoff_note=(
            "계열사 최종 배정 또는 승인 판단이 아니라, 후속 Intake/Agent 실행과 Chair 보고서 작성을 위한 후보 라우팅입니다."
        ),
    )


def _build_activation_plan(routes: list[AffiliateRoute]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    priority_routes = [r for r in routes if r.route_type in {"primary", "group_coordinator"}]
    supporting_routes = [r for r in routes if r.route_type in {"secondary", "monitor_only"}]

    priority_agents = _unique([agent for route in priority_routes for agent in route.recommended_agents])
    supporting_agents = _unique([agent for route in supporting_routes for agent in route.recommended_agents if agent not in priority_agents])
    deferred_agents = [agent for agent in ALL_AGENTS if agent not in priority_agents and agent not in supporting_agents]

    priority_intakes = _unique([item for route in priority_routes for item in route.recommended_intakes])
    supporting_intakes = _unique([item for route in supporting_routes for item in route.recommended_intakes if item not in priority_intakes])
    deferred_intakes = [item for item in ALL_INTAKES if item not in priority_intakes and item not in supporting_intakes]

    specialist_activation_plan = {
        "priority_agents": priority_agents,
        "supporting_agents": supporting_agents,
        "deferred_agents": deferred_agents,
    }
    intake_activation_plan = {
        "priority_intakes": priority_intakes,
        "supporting_intakes": supporting_intakes,
        "deferred_intakes": deferred_intakes,
    }
    return specialist_activation_plan, intake_activation_plan


def build_jb_affiliate_routing_context(deal_role_context: dict[str, Any]) -> JBAffiliateRoutingContext:
    ctx = extract_deal_role_context(deal_role_context)
    score_state = _score_from_roles(ctx)

    business_scores = [score_state[a]["score"] for a in BUSINESS_AFFILIATES]
    max_business_score = max(business_scores) if business_scores else 0
    active_business = [a for a in BUSINESS_AFFILIATES if score_state[a]["score"] >= 25]
    business_tags = _as_list(ctx.get("business_opportunity_tags"))
    roles = _unique([str(ctx.get("primary_role") or "")] + _as_list(ctx.get("secondary_roles")))
    joint_review = (
        len(active_business) >= 2
        or "R6_GROUP_STRATEGIC_ALLOCATION" in roles
        or "joint_affiliate_review_required" in business_tags
        or score_state[GROUP_AFFILIATE]["score"] >= 45
    )

    hint = ctx.get("affiliate_mapping_hint") if isinstance(ctx.get("affiliate_mapping_hint"), dict) else {}
    hint_primary = _as_list(hint.get("primary") if isinstance(hint, dict) else None)
    hint_secondary = _as_list(hint.get("secondary") if isinstance(hint, dict) else None)

    routes: list[AffiliateRoute] = []
    for affiliate in AFFILIATE_ORDER:
        score = _clamp(score_state[affiliate]["score"])
        route_type = _determine_route_type(
            affiliate,
            score,
            primary_role=str(ctx.get("primary_role") or ""),
            hint_primary=hint_primary,
            hint_secondary=hint_secondary,
            joint_review=joint_review,
        )
        routes.append(_make_affiliate_route(affiliate, score_state[affiliate], route_type, score))

    primary_candidates = [r.affiliate for r in routes if r.route_type == "primary"]
    secondary_candidates = [r.affiliate for r in routes if r.route_type == "secondary"]
    group_candidates = [r.affiliate for r in routes if r.route_type == "group_coordinator"]
    monitor_only = [r.affiliate for r in routes if r.route_type == "monitor_only"]
    deferred = [r.affiliate for r in routes if r.route_type == "deferred"]

    # Ensure a strong group role is never omitted.
    if joint_review and GROUP_AFFILIATE not in group_candidates:
        group_candidates.append(GROUP_AFFILIATE)

    specialist_plan, intake_plan = _build_activation_plan(routes)
    router_dma_inputs = _router_dma_inputs(ctx, routes, joint_review)
    router_dma_handoff = _router_dma_handoff(ctx=ctx, routes=routes, router_dma_inputs=router_dma_inputs)

    matrix = {route.affiliate: route.to_dict() for route in routes}
    next_seed = {
        route.affiliate: route.next_action_focus
        for route in routes
        if route.route_type in {"primary", "secondary", "group_coordinator"}
    }
    monitoring_seed = {
        route.affiliate: route.post_monitoring_focus
        for route in routes
        if route.route_type in {"primary", "secondary", "group_coordinator", "monitor_only"}
    }

    primary_role = str(ctx.get("primary_role") or "UNCLASSIFIED_REQUIRES_REVIEW")
    routing_reason = _build_routing_reason(primary_role, primary_candidates, secondary_candidates, group_candidates, joint_review)

    return JBAffiliateRoutingContext(
        primary_affiliate_candidates=primary_candidates,
        secondary_affiliate_candidates=secondary_candidates,
        group_coordinator_candidates=group_candidates,
        monitor_only_affiliates=monitor_only,
        deferred_affiliates=deferred,
        joint_review_required=joint_review,
        routing_reason=routing_reason,
        affiliate_routing_matrix=matrix,
        specialist_activation_plan=specialist_plan,
        intake_activation_plan=intake_plan,
        next_best_action_seed=next_seed,
        post_monitoring_seed=monitoring_seed,
        auditor_handoff={
            "use_in_step_1_data_integrity": False,
            "use_in_step_2_domain_logic": False,
            "use_in_step_3_policy_affiliate_fit": True,
            "use_in_step_4_dma_reconciliation": True,
            "router_output_is_final_decision": False,
            "upstream_role_priors": ctx.get("dma_role_priors") or {},
            "router_dma_handoff": router_dma_handoff,
            "note": "JB Affiliate Router는 계열사 후보와 공동검토 흐름 및 DMA affiliate prior만 제공한다.",
        },
        chair_handoff={
            "report_sections": [
                "추천 계열사 후보",
                "공동검토 계열사",
                "계열사별 검토 포인트",
                "후속 액션 seed",
                "사후관리 seed",
            ],
            "allowed_phrases": [
                "1차 검토 후보",
                "공동검토 가능",
                "그룹 관제 필요",
                "후속 검토 대상",
            ],
            "forbidden_phrases": [
                "대출 승인",
                "투자 확정",
                "편입 확정",
                "최종 승인",
            ],
        },
        role_inputs={
            "primary_role": primary_role,
            "secondary_roles": _as_list(ctx.get("secondary_roles")),
            "business_opportunity_tags": business_tags,
            "role_confidence": ctx.get("role_confidence"),
            "role_scores": ctx.get("role_scores") or {},
            "role_trigger_hits": ctx.get("role_trigger_hits") or {},
            "next_router_instruction": ctx.get("next_router_instruction") or "",
            "upstream_decision_label_scope": ctx.get("decision_label_scope") or "",
        },
        upstream_deal_role_dma=_upstream_deal_role_dma(ctx),
        router_dma_inputs=router_dma_inputs,
        router_dma_handoff=router_dma_handoff,
        decision_label_scope="affiliate_routing_only__approval_labels_reserved_for_auditor_and_chair",
        router_policy_version=ROUTER_POLICY_VERSION,
    )


def _build_routing_reason(
    primary_role: str,
    primary_candidates: list[str],
    secondary_candidates: list[str],
    group_candidates: list[str],
    joint_review: bool,
) -> str:
    primary_text = ", ".join(primary_candidates) if primary_candidates else "없음"
    secondary_text = ", ".join(secondary_candidates) if secondary_candidates else "없음"
    group_text = ", ".join(group_candidates) if group_candidates else "없음"
    joint_text = "공동검토 필요" if joint_review else "단일/제한적 후보 검토"
    return (
        f"0단계 primary_role={primary_role} 기준으로 1차 후보는 {primary_text}, "
        f"2차 후보는 {secondary_text}, 그룹 관제 후보는 {group_text}로 라우팅했다. "
        f"라우팅 상태는 {joint_text}이며, 이 결과는 승인 판단이 아니라 후속 Intake/Agent 실행 우선순위와 Chair 보고서의 계열사 후보 설명에 사용된다."
    )
