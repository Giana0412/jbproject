from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    from common.data_paths import DATA_DIR, field_dir, normalize_field_name, safe_name, company_root as canonical_company_root
except Exception:  # pragma: no cover - isolated execution fallback
    DATA_DIR = Path.cwd() / "data"

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        text = str(value or "").strip()
        return text or default

    def field_dir(field: str | None = None, *, create: bool = True) -> Path:
        path = DATA_DIR / safe_name(normalize_field_name(field or "반도체"), "반도체")
        if create:
            path.mkdir(parents=True, exist_ok=True)
        return path

from .affiliate_policy import get_affiliate_policy, list_affiliates

try:
    from .affiliate_fit_literature import (
        apply_affiliate_fit_literature_bridge,
        build_affiliate_fit_literature_metric_value,
    )
except Exception:  # pragma: no cover - optional literature bridge fallback
    apply_affiliate_fit_literature_bridge = None  # type: ignore
    build_affiliate_fit_literature_metric_value = None  # type: ignore

try:
    from .group_risk import build_group_risk_assessment, group_risk_source_refs
except Exception:  # pragma: no cover - optional group risk bridge fallback
    build_group_risk_assessment = None  # type: ignore
    group_risk_source_refs = None  # type: ignore
from .schemas import (
    AGENT_DISPLAY_NAME,
    AGENT_NAME,
    APPROVE_CANDIDATE,
    CONDITIONAL_CANDIDATE,
    REJECT_CANDIDATE,
    SUPPLEMENT_REQUEST_CANDIDATE,
    DEFAULT_AFFILIATE_LENS,
    DMAInputs,
    JBBusinessAgentPacket,
    LawPolicyAlignment,
    RoutingAlignment,
    build_routing_alignment_from_router,
    candidate_label_ko,
    clamp_domain_signal,
    make_affiliate_policy_precheck,
    make_law_policy_alignment,
    make_metric_snapshot,
    make_policy_precheck_metric,
    normalize_candidate_label,
    normalize_domain_label,
    to_plain_dict,
    validate_jb_business_packet,
)

RULES_VERSION = "jb_business_rules_v2.0_group_risk_top_level_auditor_chair"
AUDITOR_STAGE = "Step 3. Policy/Affiliate Fit"

# Internal Agent keys used by agent_summary_file_hints in the intake bundle.
AFFILIATE_REQUIRED_AGENT_KEYS: dict[str, list[str]] = {
    "전북은행": ["finance", "credit_collateral", "customer_contract", "risk"],
    "광주은행": ["finance", "credit_collateral", "customer_contract", "risk"],
    "JB우리캐피탈": ["facility_leasing", "finance", "credit_collateral", "risk"],
    "JB자산운용": ["liquidity", "valuation", "risk"],
    "JB인베스트먼트": ["tech", "customer_contract", "valuation", "risk"],
    "JB금융지주": ["risk", "macro"],
}

AFFILIATE_SUPPORTING_AGENT_KEYS: dict[str, list[str]] = {
    "전북은행": ["macro"],
    "광주은행": ["macro"],
    "JB우리캐피탈": ["customer_contract", "macro"],
    "JB자산운용": ["market", "macro"],
    "JB인베스트먼트": ["market", "liquidity", "macro"],
    "JB금융지주": [
        "finance",
        "credit_collateral",
        "facility_leasing",
        "liquidity",
        "tech",
        "customer_contract",
        "valuation",
        "market",
    ],
}

ROUTE_PRIORITY: dict[str, int] = {
    "primary": 4,
    "group_coordinator": 3,
    "secondary": 2,
    "deferred": 1,
    "unrouted": 0,
}

LABEL_SIGNAL: dict[str, float] = {
    APPROVE_CANDIDATE: 0.50,
    CONDITIONAL_CANDIDATE: 0.15,
    SUPPLEMENT_REQUEST_CANDIDATE: -0.15,
    REJECT_CANDIDATE: -0.80,
}

AFFILIATE_CATEGORY_FIT_MAP: dict[str, dict[str, Any]] = {
    "bank_fit": {
        "display_name": "은행 적합도",
        "category": "banking_enterprise_finance",
        "affiliates": ["전북은행", "광주은행"],
        "strategy_linkage_key": "enterprise_finance_linkage",
        "category_interpretation": "전북은행·광주은행의 기업여신, 운전자금, 시설자금, 지역·중소기업 금융지원 적합도를 묶어 본다.",
    },
    "capital_fit": {
        "display_name": "캐피탈 적합도",
        "category": "specialized_credit_finance_and_leasing",
        "affiliates": ["JB우리캐피탈"],
        "strategy_linkage_key": "enterprise_finance_linkage",
        "category_interpretation": "JB우리캐피탈의 설비금융·리스·장비금융·캐피탈성 기업금융 적합도를 본다.",
    },
    "asset_management_fit": {
        "display_name": "자산운용 적합도",
        "category": "asset_management_portfolio_fit",
        "affiliates": ["JB자산운용"],
        "strategy_linkage_key": "investment_business_linkage",
        "category_interpretation": "JB자산운용의 포트폴리오 편입, 펀드 운용, 유동성·변동성·환매 리스크 관리 적합도를 본다.",
    },
    "investment_fit": {
        "display_name": "인베스트먼트 적합도",
        "category": "venture_and_strategic_investment_fit",
        "affiliates": ["JB인베스트먼트"],
        "strategy_linkage_key": "investment_business_linkage",
        "category_interpretation": "JB인베스트먼트의 벤처·전략투자, 신기술·신성장 사업 발굴, 투자 후 모니터링 적합도를 본다.",
    },
}

ROUTE_TYPE_KO: dict[str, str] = {
    "primary": "1차 담당 후보",
    "secondary": "공동/보조 담당 후보",
    "group_coordinator": "그룹 관제 후보",
    "deferred": "보류/후속 검토 후보",
    "unrouted": "비라우팅 후보",
}

CRITICAL_RISK_KEYWORDS: tuple[str, ...] = (
    "부적합",
    "불량",
    "상환재원 불명확",
    "회수 가능성 낮",
    "현금흐름 불안정",
    "중대 리스크",
    "감사의견 리스크",
    "법규 및 내부정책 부적합",
)

CONDITION_KEYWORDS: tuple[str, ...] = (
    "조건",
    "조정",
    "보강",
    "만기",
    "한도",
    "담보",
    "보증",
    "추가 확인",
    "확인 필요",
)


def _canonical_company_root(company_dir: str, field: str) -> Path:
    """Return canonical display-name company root, e.g. data/반도체/네패스."""

    try:
        return canonical_company_root(company_dir, field=field, create=True)
    except Exception:
        return field_dir(field, create=True) / safe_name(company_dir, company_dir or "company")


def infer_intake_bundle_path(*, company_dir: str, field: str = "반도체") -> Path:
    """Return the canonical intake bundle path for ``company_dir``."""

    return (
        _canonical_company_root(company_dir, normalize_field_name(field, "반도체"))
        / AGENT_NAME
        / "intake"
        / "jb_business_intake_bundle.json"
    )


def _canonical_router_context_path(*, company_dir: str, field: str = "반도체") -> Path:
    """Return the company_dir-based canonical JB Affiliate Router output path."""

    return (
        _canonical_company_root(company_dir, normalize_field_name(field, "반도체"))
        / "jb_affiliate_router"
        / "jb_affiliate_routing_context.json"
    )


def load_intake_bundle(path: str | Path) -> dict[str, Any]:
    """Load a JB Business Intake bundle from JSON."""

    p = Path(path)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"intake bundle must be a JSON object: {p}")
    return data


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    return {}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _str_list(value: Any) -> list[str]:
    result: list[str] = []
    for item in _as_list(value):
        text = str(item or "").strip()
        if text and text not in result:
            result.append(text)
    return result


def _compact_summary(info: Mapping[str, Any] | None) -> dict[str, Any]:
    info_dict = _as_dict(info)
    return _as_dict(info_dict.get("compact_summary"))


def _agent_found(agent_hints: Mapping[str, Any], agent_key: str) -> bool:
    info = _as_dict(agent_hints.get(agent_key))
    if bool(info.get("found")):
        return True
    compact = _compact_summary(info)
    return bool(compact.get("present"))


def _agent_label(agent_hints: Mapping[str, Any], agent_key: str) -> str:
    compact = _compact_summary(_as_dict(agent_hints.get(agent_key)))
    return normalize_domain_label(compact.get("domain_label"), default="insufficient")


def _agent_summary_text(agent_hints: Mapping[str, Any], agent_key: str) -> str:
    compact = _compact_summary(_as_dict(agent_hints.get(agent_key)))
    parts: list[str] = []
    summary = str(compact.get("summary") or "")
    if summary:
        parts.append(summary)
    for key in ["key_findings", "key_risks", "condition_candidates", "required_followups", "data_gaps"]:
        parts.extend(str(item) for item in _as_list(compact.get(key)))
    return "\n".join(parts)


def _agent_has_critical_risk(agent_hints: Mapping[str, Any], agent_key: str) -> bool:
    label = _agent_label(agent_hints, agent_key)
    if label == "critical":
        return True
    text = _agent_summary_text(agent_hints, agent_key)
    return any(keyword in text for keyword in CRITICAL_RISK_KEYWORDS)


def _agent_has_condition_signal(agent_hints: Mapping[str, Any], agent_key: str) -> bool:
    text = _agent_summary_text(agent_hints, agent_key)
    return any(keyword in text for keyword in CONDITION_KEYWORDS)


def _source_refs_for_affiliate(law_api_results: Mapping[str, Any], affiliate: str) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    root = _as_dict(law_api_results)
    result_block = _as_dict(root.get("law_api_results")) or root
    for item in _as_list(result_block.get("fetched_targets")):
        target = _as_dict(item)
        if target.get("affiliate") != affiliate:
            continue
        for ref in _as_list(target.get("source_refs")):
            ref_dict = _as_dict(ref)
            if ref_dict:
                refs.append(dict(ref_dict))
    return refs


def _fetched_targets_for_affiliate(law_api_results: Mapping[str, Any], affiliate: str) -> list[dict[str, Any]]:
    root = _as_dict(law_api_results)
    result_block = _as_dict(root.get("law_api_results")) or root
    return [
        _as_dict(item)
        for item in _as_list(result_block.get("fetched_targets"))
        if _as_dict(item).get("affiliate") == affiliate
    ]


def _manual_targets_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> list[dict[str, Any]]:
    targets: list[dict[str, Any]] = []
    law_api_results = _as_dict(bundle.get("law_api_results"))
    result_block = _as_dict(law_api_results.get("law_api_results")) or law_api_results
    for item in _as_list(result_block.get("manual_reference_targets")):
        target = _as_dict(item)
        if target.get("affiliate") == affiliate:
            targets.append(target)

    law_target_reference = _as_dict(bundle.get("law_target_reference"))
    for item in _as_list(law_target_reference.get("manual_reference_targets")):
        target = _as_dict(item)
        if target.get("affiliate") == affiliate:
            existing_ids = {t.get("target_id") for t in targets}
            if target.get("target_id") not in existing_ids:
                targets.append(target)
    return targets


def _group_strategy_detail_refs(bundle: Mapping[str, Any]) -> list[dict[str, Any]]:
    inner = _group_strategy_inner(bundle)
    refs: list[dict[str, Any]] = []
    for ref in _as_list(inner.get("public_disclosure_detail_source_refs")):
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in refs:
            refs.append(dict(ref_dict))
    extraction = _as_dict(inner.get("public_disclosure_text_extraction"))
    for ref in _as_list(extraction.get("detail_source_refs")):
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in refs:
            refs.append(dict(ref_dict))
    holding = _as_dict(_as_dict(inner.get("strategic_alignment_summary")).get("JB금융지주"))
    for ref in _as_list(holding.get("public_disclosure_detail_source_refs")):
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in refs:
            refs.append(dict(ref_dict))
    return refs


def _manual_source_refs_for_target(bundle: Mapping[str, Any], target: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Resolve manual/public law targets with JB Group public-disclosure refs.

    Manual targets should not remain opaque when official public-disclosure
    source refs or text-extraction refs can support them.  This does not claim
    that a non-public internal regulation has been obtained; it only records the
    public-document evidence layer that backs the internal-control/risk lens.
    """

    target_id = str(target.get("target_id") or "")
    ref_name = str(target.get("reference_name") or "")
    article_hint = str(target.get("article_hint") or "")
    api_target = str(target.get("api_target") or "")
    keywords = [ref_name, article_hint, *[str(x) for x in _as_list(target.get("keywords"))]]
    group_refs = _group_strategy_source_refs(bundle)
    detail_refs = _group_strategy_detail_refs(bundle)
    combined = [*group_refs, *detail_refs]

    matched: list[dict[str, Any]] = []
    for ref in combined:
        ref_dict = _as_dict(ref)
        if not ref_dict:
            continue
        haystack = " ".join(
            str(ref_dict.get(key) or "")
            for key in ["reference_name", "reference_type", "strategy_axis", "policy_connection", "official_url", "extraction_level"]
        )
        haystack += " " + " ".join(str(x) for x in _as_list(ref_dict.get("linkage_scope")))
        haystack += " " + " ".join(str(x) for x in _as_list(ref_dict.get("evidence_keywords")))
        if target.get("affiliate") == "JB금융지주" and (
            "내부통제" in ref_name
            or "위험관리" in ref_name
            or "지배구조" in ref_name
            or "ESG" in ref_name
            or "IR" in ref_name
            or api_target in {"public_disclosure_reference", "manual_or_internal_reference"}
        ):
            if any(token in haystack for token in ["내부통제", "위험관리", "지배구조", "ESG", "IR", "사업보고서", "공시"]):
                matched.append(ref_dict)
                continue
        if any(token and token in haystack for token in keywords):
            matched.append(ref_dict)

    deduped: list[dict[str, Any]] = []
    for ref in matched:
        if ref not in deduped:
            ref_copy = dict(ref)
            ref_copy.setdefault("manual_target_id", target_id)
            ref_copy.setdefault("manual_target_reference_name", ref_name)
            deduped.append(ref_copy)
    return deduped


def _law_api_source_refs_from_bundle(bundle: Mapping[str, Any]) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    law_api_results = _as_dict(bundle.get("law_api_results"))
    result_block = _as_dict(law_api_results.get("law_api_results")) or law_api_results
    for target in _as_list(result_block.get("fetched_targets")):
        for ref in _as_list(_as_dict(target).get("source_refs")):
            ref_dict = _as_dict(ref)
            if ref_dict and ref_dict.get("source_type") == "law_api" and ref_dict not in refs:
                refs.append(dict(ref_dict))
    return refs


def _internal_control_collection_status(bundle: Mapping[str, Any]) -> dict[str, Any]:
    status = _as_dict(bundle.get("internal_control_collection_status"))
    if status:
        return status
    law_api_results = _as_dict(bundle.get("law_api_results"))
    result_block = _as_dict(law_api_results.get("law_api_results")) or law_api_results
    detail_summary = _as_dict(result_block.get("detail_completion_summary"))
    group_inner = _group_strategy_inner(bundle)
    extraction = _as_dict(group_inner.get("public_disclosure_text_extraction"))
    law_refs = _law_api_source_refs_from_bundle(bundle)
    group_refs = _group_strategy_source_refs(bundle)
    detail_refs = _group_strategy_detail_refs(bundle)
    return {
        "status": "derived_in_rules",
        "scope": "내부통제 / 법령·감독규정·내부통제 기준과의 정합성",
        "law_api_source_ref_count": len(law_refs),
        "law_api_detail_completion_summary": detail_summary,
        "group_public_disclosure_source_ref_count": len(group_refs),
        "group_public_disclosure_detail_source_ref_count": len(detail_refs),
        "group_public_disclosure_text_extraction_status": extraction.get("status") if extraction else "missing",
        "group_public_disclosure_snippet_target_count": extraction.get("snippet_target_count", 0) if extraction else 0,
        "manual_reference_resolution": "public_disclosure_text_or_source_ref_backed" if group_refs or detail_refs else "manual_reference_only",
        "required_followups": [],
        "unresolved_items": [],
    }


def _law_alignments_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> list[LawPolicyAlignment]:
    law_api_results = _as_dict(bundle.get("law_api_results"))
    alignments: list[LawPolicyAlignment] = []
    for target in _fetched_targets_for_affiliate(law_api_results, affiliate):
        selected = _as_dict(target.get("selected_item"))
        source_refs = [_as_dict(ref) for ref in _as_list(target.get("source_refs")) if _as_dict(ref)]
        alignments.append(
            make_law_policy_alignment(
                affiliate=affiliate,
                role_code=str(target.get("role_code") or ""),
                reference_name=str(target.get("reference_name") or ""),
                expected_law_name=str(target.get("expected_law_name") or target.get("reference_name") or ""),
                selected_law_name=str(selected.get("law_name") or ""),
                api_target=str(target.get("request_params_public", {}).get("target") or selected.get("api_target") or ""),
                lookup_status=str(target.get("lookup_status") or "not_checked"),
                source_refs=source_refs,
                manual_reference_only=False,
                notes=[str(target.get("policy_connection") or "")],
            )
        )

    for target in _manual_targets_for_affiliate(bundle, affiliate):
        manual_source_refs = _manual_source_refs_for_target(bundle, target)
        alignments.append(
            make_law_policy_alignment(
                affiliate=affiliate,
                role_code=str(target.get("role_code") or ""),
                reference_name=str(target.get("reference_name") or ""),
                expected_law_name=str(target.get("expected_law_name") or ""),
                selected_law_name="",
                api_target=str(target.get("api_target") or "manual_or_internal_reference"),
                lookup_status="manual_reference_backed_by_public_disclosure" if manual_source_refs else "manual_reference_only",
                source_refs=manual_source_refs,
                manual_reference_only=not bool(manual_source_refs),
                notes=[
                    str(target.get("notes") or target.get("policy_connection") or ""),
                    "manual/public target을 JB금융그룹 공개문서 source_ref/detail snippet으로 보강" if manual_source_refs else "manual/public target은 아직 별도 공개문서 source_ref로 보강되지 않음",
                ],
            )
        )
    return alignments


def _merged_law_alignment(alignments: Sequence[LawPolicyAlignment], affiliate: str) -> LawPolicyAlignment:
    if not alignments:
        return make_law_policy_alignment(
            affiliate=affiliate,
            lookup_status="not_checked",
            notes=["법령/API 또는 manual reference target을 찾지 못했다."],
        )

    # Prefer an API source_ref alignment over manual-only references.
    sorted_items = sorted(
        alignments,
        key=lambda item: (
            0 if item.has_usable_source_ref else 1,
            0 if not item.manual_reference_only else 1,
        ),
    )
    chosen = sorted_items[0]
    refs: list[dict[str, Any]] = []
    notes: list[str] = []
    for item in alignments:
        refs.extend(item.source_refs)
        notes.extend(item.notes)
    chosen.source_refs = refs
    chosen.notes = [note for note in notes if note]
    chosen.has_usable_source_ref = bool(refs)
    if chosen.manual_reference_only and not refs:
        chosen.alignment_status = "manual_reference_only"
    elif refs:
        chosen.alignment_status = "source_ref_available"
    return chosen


def _router_context(bundle: Mapping[str, Any]) -> dict[str, Any]:
    return _as_dict(bundle.get("jb_affiliate_routing_context"))


def _router_inner_context(bundle: Mapping[str, Any]) -> dict[str, Any]:
    router = _router_context(bundle)
    return _as_dict(router.get("jb_affiliate_routing_context")) or router


def _router_source_path_for_packet(
    bundle: Mapping[str, Any],
    *,
    company_dir: str | None = None,
    field: str | None = None,
) -> str:
    """Return the canonical display-name router source path.

    Older pipeline runs sometimes placed 0/1/JB Business outputs under the
    slug folder, for example ``data/<field>/nepes``.  The canonical folder is
    now the display-name universe folder, for example ``data/<field>/네패스``.
    If the bundle already contains a router payload but the canonical file is
    missing, write a copy there so downstream Auditor/Chair steps can follow
    one stable path.
    """

    company_dir_value = str(company_dir or bundle.get("company_dir") or "").strip()
    field_value = normalize_field_name(field or bundle.get("field") or "반도체", "반도체")
    upstream_path = str(_as_dict(bundle.get("upstream_files")).get("jb_affiliate_routing_context_json") or "").strip()

    if not company_dir_value:
        return upstream_path

    canonical = _canonical_router_context_path(company_dir=company_dir_value, field=field_value)
    if canonical.exists():
        return str(canonical)

    router_payload = _router_context(bundle)
    if router_payload:
        try:
            canonical.parent.mkdir(parents=True, exist_ok=True)
            canonical.write_text(json.dumps(router_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            return str(canonical)
        except Exception:
            # Keep the rules engine non-fatal.  Path normalization is helpful,
            # but candidate opinion generation must still continue if writing
            # the compatibility copy fails.
            pass

    return upstream_path or str(canonical)


def _route_type_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> str:
    ctx = _router_inner_context(bundle)
    matrix = _as_dict(ctx.get("affiliate_routing_matrix"))
    item = _as_dict(matrix.get(affiliate))
    route_type = str(item.get("route_type") or "").strip()
    if route_type:
        return route_type
    if affiliate in _str_list(ctx.get("primary_affiliate_candidates")):
        return "primary"
    if affiliate in _str_list(ctx.get("secondary_affiliate_candidates")):
        return "secondary"
    if affiliate in _str_list(ctx.get("group_coordinator_candidates")):
        return "group_coordinator"
    if affiliate in _str_list(ctx.get("deferred_affiliate_candidates")):
        return "deferred"
    return "unrouted"


def _matched_roles_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> list[str]:
    ctx = _router_inner_context(bundle)
    matrix = _as_dict(ctx.get("affiliate_routing_matrix"))
    item = _as_dict(matrix.get(affiliate))
    roles = _str_list(item.get("matched_roles"))
    if roles:
        return roles

    deal_role = _as_dict(bundle.get("deal_role_context"))
    role_ctx = _as_dict(deal_role.get("deal_role_policy_context")) or deal_role
    roles = _str_list(role_ctx.get("primary_role")) + _str_list(role_ctx.get("secondary_roles"))
    return roles


def _routed_affiliates(bundle: Mapping[str, Any], routing_alignment: RoutingAlignment) -> list[str]:
    names: list[str] = []
    for affiliate in routing_alignment.routed_affiliates:
        if affiliate not in names:
            names.append(affiliate)
    ctx = _router_inner_context(bundle)
    matrix = _as_dict(ctx.get("affiliate_routing_matrix"))
    for affiliate in matrix.keys():
        if affiliate not in names:
            names.append(str(affiliate))
    if not names:
        names = list(DEFAULT_AFFILIATE_LENS)
    # Keep policies first, unknown names last.
    known = [name for name in list_affiliates() if name in names]
    unknown = [name for name in names if name not in known]
    return known + unknown


def _coverage_for_affiliate(agent_hints: Mapping[str, Any], affiliate: str) -> tuple[list[str], list[str], list[str], list[str]]:
    required = AFFILIATE_REQUIRED_AGENT_KEYS.get(affiliate, [])
    supporting = AFFILIATE_SUPPORTING_AGENT_KEYS.get(affiliate, [])
    available_required = [agent for agent in required if _agent_found(agent_hints, agent)]
    missing_required = [agent for agent in required if agent not in available_required]
    available_supporting = [agent for agent in supporting if _agent_found(agent_hints, agent)]
    missing_supporting = [agent for agent in supporting if agent not in available_supporting]
    return available_required + available_supporting, missing_required, required, missing_supporting


def _critical_agent_risk(agent_hints: Mapping[str, Any], affiliate: str) -> bool:
    required = AFFILIATE_REQUIRED_AGENT_KEYS.get(affiliate, [])
    supporting = AFFILIATE_SUPPORTING_AGENT_KEYS.get(affiliate, [])
    for agent in required + supporting:
        if _agent_found(agent_hints, agent) and _agent_has_critical_risk(agent_hints, agent):
            return True
    return False


def _condition_agent_signal(agent_hints: Mapping[str, Any], affiliate: str) -> bool:
    required = AFFILIATE_REQUIRED_AGENT_KEYS.get(affiliate, [])
    supporting = AFFILIATE_SUPPORTING_AGENT_KEYS.get(affiliate, [])
    for agent in required + supporting:
        if _agent_found(agent_hints, agent) and _agent_has_condition_signal(agent_hints, agent):
            return True
    return False


def _choose_candidate_label(
    *,
    affiliate: str,
    route_type: str,
    law_alignment: LawPolicyAlignment,
    available_required: Sequence[str],
    missing_required: Sequence[str],
    critical_risk: bool,
    condition_signal: bool,
) -> str:
    """Select a preliminary candidate label using conservative deterministic rules."""

    if critical_risk:
        return REJECT_CANDIDATE

    if route_type in {"unrouted", "deferred"}:
        return SUPPLEMENT_REQUEST_CANDIDATE

    has_law_basis = bool(law_alignment.has_usable_source_ref or law_alignment.manual_reference_only)
    missing_count = len(missing_required)
    required_count = len(AFFILIATE_REQUIRED_AGENT_KEYS.get(affiliate, []))
    available_count = len(available_required)

    if not has_law_basis:
        return SUPPLEMENT_REQUEST_CANDIDATE

    # The JB Business Agent itself is not expected to be already present before this rules.py runs.
    effective_missing = [agent for agent in missing_required if agent != "jb_business"]
    effective_missing_count = len(effective_missing)

    if required_count and available_count >= required_count and not condition_signal:
        return APPROVE_CANDIDATE

    if route_type in {"primary", "group_coordinator"} and effective_missing_count <= 1:
        return CONDITIONAL_CANDIDATE

    if route_type == "secondary" and effective_missing_count <= 2:
        return CONDITIONAL_CANDIDATE

    return SUPPLEMENT_REQUEST_CANDIDATE


def _criterion_details(affiliate: str, label: str) -> tuple[list[str], list[str], list[str], list[str]]:
    try:
        policy = get_affiliate_policy(affiliate)
        criterion = policy.get_criterion(normalize_candidate_label(label))
        basis = [criterion.planning_criterion]
        conditions = list(criterion.typical_conditions)
        followups = list(criterion.typical_followups)
        risk_notes = list(criterion.typical_risk_notes)
        return basis, conditions, followups, risk_notes
    except Exception:
        return [], [], [], []


def _policy_basis_for_affiliate(affiliate: str) -> list[str]:
    try:
        return list(get_affiliate_policy(affiliate).source_basis)
    except Exception:
        return []


def _law_basis_names(alignment: LawPolicyAlignment) -> list[str]:
    names: list[str] = []
    for ref in alignment.source_refs:
        name = str(ref.get("law_name") or ref.get("reference_name") or "").strip()
        if name and name not in names:
            names.append(name)
    if not names and alignment.reference_name:
        names.append(alignment.reference_name)
    if not names and alignment.manual_reference_only:
        names.append("manual/internal reference")
    return names


def _data_gap_notes(
    *,
    affiliate: str,
    route_type: str,
    law_alignment: LawPolicyAlignment,
    missing_required: Sequence[str],
    missing_supporting: Sequence[str],
) -> list[str]:
    gaps: list[str] = []
    if route_type in {"unrouted", "deferred"}:
        gaps.append(f"{affiliate}: JB Affiliate Router에서 active route로 지정되지 않음")
    if not law_alignment.has_usable_source_ref and not law_alignment.manual_reference_only:
        gaps.append(f"{affiliate}: 법령/API source_ref 또는 manual reference 부족")
    for agent in missing_required:
        if agent == "jb_business":
            continue
        gaps.append(f"{affiliate}: required agent '{agent}' summary 없음")
    for agent in missing_supporting[:3]:
        if agent == "jb_business":
            continue
        gaps.append(f"{affiliate}: supporting agent '{agent}' summary 없음")
    return gaps


def build_law_policy_alignment(bundle: Mapping[str, Any], affiliates: Sequence[str]) -> dict[str, LawPolicyAlignment]:
    """Build one merged law/manual alignment per affiliate."""

    result: dict[str, LawPolicyAlignment] = {}
    for affiliate in affiliates:
        result[affiliate] = _merged_law_alignment(_law_alignments_for_affiliate(bundle, affiliate), affiliate)
    return result


def build_affiliate_policy_precheck(
    bundle: Mapping[str, Any],
    *,
    affiliates: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Build preliminary affiliate candidate opinions from the intake bundle."""

    agent_hints = _as_dict(bundle.get("agent_summary_file_hints"))
    router_source_path = _router_source_path_for_packet(bundle)
    routing_alignment = build_routing_alignment_from_router(_router_context(bundle), source_path=router_source_path)
    selected_affiliates = list(affiliates or _routed_affiliates(bundle, routing_alignment))
    law_alignments = build_law_policy_alignment(bundle, selected_affiliates)

    precheck: dict[str, Any] = {}
    for affiliate in selected_affiliates:
        route_type = _route_type_for_affiliate(bundle, affiliate)
        matched_roles = _matched_roles_for_affiliate(bundle, affiliate)
        available_agents, missing_required, required_agents, missing_supporting = _coverage_for_affiliate(agent_hints, affiliate)
        critical_risk = _critical_agent_risk(agent_hints, affiliate)
        condition_signal = _condition_agent_signal(agent_hints, affiliate)
        law_alignment = law_alignments.get(affiliate) or make_law_policy_alignment(affiliate=affiliate)
        label = _choose_candidate_label(
            affiliate=affiliate,
            route_type=route_type,
            law_alignment=law_alignment,
            available_required=[a for a in available_agents if a in required_agents],
            missing_required=missing_required,
            critical_risk=critical_risk,
            condition_signal=condition_signal,
        )
        basis, conditions, followups, risk_notes = _criterion_details(affiliate, label)
        data_gaps = _data_gap_notes(
            affiliate=affiliate,
            route_type=route_type,
            law_alignment=law_alignment,
            missing_required=missing_required,
            missing_supporting=missing_supporting,
        )
        if condition_signal and label != REJECT_CANDIDATE:
            conditions.append("Specialist Agent summary에 조건·확인 필요 신호가 있어 Auditor 조건 검토 필요")
        if critical_risk:
            risk_notes.append("Specialist Agent summary에 critical 또는 부적합 위험 신호가 존재")

        precheck[affiliate] = make_affiliate_policy_precheck(
            affiliate=affiliate,
            candidate_label=label,
            route_type=route_type,
            matched_roles=matched_roles,
            policy_basis=_policy_basis_for_affiliate(affiliate),
            law_basis=_law_basis_names(law_alignment),
            agent_basis=available_agents,
            basis=basis,
            conditions=conditions,
            followups=followups,
            risk_notes=risk_notes,
            data_gaps=data_gaps,
            available_agent_checks=available_agents,
            missing_agent_checks=[
                agent
                for agent in list(missing_required) + list(missing_supporting)
                if agent != AGENT_NAME
            ],
            source_refs=law_alignment.source_refs,
        )
    return precheck





def _group_strategy_results(bundle: Mapping[str, Any]) -> dict[str, Any]:
    """Return group_strategy_results payload from the intake bundle.

    v1.4.0 of the intake runner marked ``group_strategy_results_found=true`` but
    did not embed the loaded payload in the bundle.  Keep the agent resilient by
    first reading the in-bundle payload, then falling back to the upstream file
    path or the canonical ``jb_business/group_strategy_results.json`` path.
    """

    payload = _as_dict(bundle.get("group_strategy_results"))
    if payload:
        return payload

    upstream_files = _as_dict(bundle.get("upstream_files"))
    candidate_paths = [
        upstream_files.get("group_strategy_results_json"),
    ]

    canonical_root = str(bundle.get("canonical_company_root") or "").strip()
    if canonical_root:
        candidate_paths.append(str(Path(canonical_root) / "jb_business" / "group_strategy_results.json"))

    field_value = normalize_field_name(bundle.get("field") or "반도체", "반도체")
    company_dir_value = str(bundle.get("company_dir") or "").strip()
    if company_dir_value:
        candidate_paths.append(str(_canonical_company_root(company_dir_value, field_value) / "jb_business" / "group_strategy_results.json"))
        # Legacy slug folder fallback.
        candidate_paths.append(str(field_dir(field_value, create=False) / safe_name(company_dir_value, company_dir_value) / "jb_business" / "group_strategy_results.json"))

    for path_value in candidate_paths:
        if not path_value:
            continue
        try:
            path = Path(str(path_value))
            if path.exists():
                loaded = json.loads(path.read_text(encoding="utf-8"))
                loaded_dict = _as_dict(loaded)
                if loaded_dict:
                    return loaded_dict
        except Exception:
            continue
    return {}


def _group_strategy_inner(bundle: Mapping[str, Any]) -> dict[str, Any]:
    payload = _group_strategy_results(bundle)
    inner = payload.get("group_strategy_results")
    return _as_dict(inner if isinstance(inner, dict) else payload)


def _group_strategy_source_refs(bundle: Mapping[str, Any]) -> list[dict[str, Any]]:
    inner = _group_strategy_inner(bundle)
    refs: list[dict[str, Any]] = []

    def add_ref(ref: Any) -> None:
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in refs:
            refs.append(ref_dict)

    for ref in _as_list(inner.get("source_refs")):
        add_ref(ref)
    summary = _as_dict(inner.get("strategic_alignment_summary"))
    for item in summary.values():
        for ref in _as_list(_as_dict(item).get("source_refs")):
            add_ref(ref)

    # Defensive fallback: if a malformed/older group_strategy_results payload
    # has collected_targets but no source_refs, convert collected_targets to the
    # compact source_ref shape expected by JB Business Agent packet.
    for target in _as_list(inner.get("collected_targets")):
        target_dict = _as_dict(target)
        if not target_dict:
            continue
        add_ref(
            {
                "source_type": "jb_group_public_disclosure",
                "target_id": target_dict.get("target_id", ""),
                "affiliate": target_dict.get("affiliate", "JB금융지주"),
                "reference_name": target_dict.get("reference_name", ""),
                "reference_type": target_dict.get("reference_type", ""),
                "official_source_type": target_dict.get("official_source_type", ""),
                "official_url": target_dict.get("official_url", ""),
                "strategy_axis": target_dict.get("strategy_axis", ""),
                "linkage_scope": _as_list(target_dict.get("linkage_scope")),
                "policy_connection": target_dict.get("policy_connection", ""),
                "evidence_keywords": _as_list(target_dict.get("evidence_keywords")),
            }
        )
    return refs


def build_group_strategy_alignment(bundle: Mapping[str, Any]) -> dict[str, Any]:
    """Build a compact group strategy alignment map from group_strategy_results."""

    payload = _group_strategy_results(bundle)
    inner = _group_strategy_inner(bundle)
    summary = _as_dict(inner.get("strategic_alignment_summary"))
    holding = _as_dict(summary.get("JB금융지주"))
    refs = _group_strategy_source_refs(bundle)
    if not holding:
        return {
            "JB금융지주": {
                "affiliate": "JB금융지주",
                "alignment_status": "not_checked",
                "has_usable_source_ref": False,
                "source_refs": [],
                "data_gaps": ["JB금융지주: group_strategy_results 없음"],
            }
        }
    return {
        "JB금융지주": {
            "affiliate": "JB금융지주",
            "client_version": payload.get("client_version", ""),
            "target_version": payload.get("target_version", ""),
            "alignment_status": holding.get("alignment_status", "source_ref_available"),
            "has_usable_source_ref": bool(refs),
            "group_strategy": holding.get("group_strategy", ""),
            "jb_business_direction_match": holding.get("jb_business_direction_match", {}),
            "enterprise_finance_linkage": holding.get("enterprise_finance_linkage", {}),
            "investment_business_linkage": holding.get("investment_business_linkage", {}),
            "group_coordination_linkage": holding.get("group_coordination_linkage", {}),
            "law_internal_control_context": holding.get("law_internal_control_context", {}),
            "fisis_group_capacity_context": holding.get("fisis_group_capacity_context", {}),
            "status_by_item": inner.get("status_by_item", {}),
            "source_refs": refs,
            "data_gaps": _str_list(holding.get("data_gaps") or inner.get("data_gaps")),
            "notes": _str_list(inner.get("notes")),
        }
    }


def _enhance_precheck_with_group_strategy(precheck: Mapping[str, Any], group_strategy_alignment: Mapping[str, Any]) -> None:
    """Add group strategy source_refs and basis text to JB금융지주 precheck."""

    holding = _as_dict(group_strategy_alignment.get("JB금융지주"))
    if not holding or not holding.get("has_usable_source_ref"):
        return
    item = precheck.get("JB금융지주")
    if item is None:
        return
    refs = [_as_dict(ref) for ref in _as_list(holding.get("source_refs")) if _as_dict(ref)]
    basis_text = "JB금융지주 그룹 전략성은 JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG public disclosure source_ref와 deal_role·router·FISIS·law 결과를 1:1 매핑해 보강했다."
    condition_text = "기업금융 연결성은 전북은행·광주은행·JB우리캐피탈 active route와 연결하고, 투자사업 연결성은 JB자산운용·JB인베스트먼트 기준으로 보존하되 Liquidity/Risk/Customer Contract summary 확인 후 Auditor가 최종 검증한다."
    if hasattr(item, "basis"):
        if basis_text not in item.basis:
            item.basis.append(basis_text)
        if condition_text not in item.conditions:
            item.conditions.append(condition_text)
        for ref in refs:
            if ref not in item.source_refs:
                item.source_refs.append(ref)
        for name in ["JB금융그룹 공식 IR/공시", "JB금융그룹 사업보고서", "JB금융그룹 ESG·지배구조 공시"]:
            if name not in item.law_basis:
                item.law_basis.append(name)
        return
    data = _as_dict(item)
    data.setdefault("basis", []).append(basis_text)
    data.setdefault("conditions", []).append(condition_text)
    data.setdefault("source_refs", []).extend(refs)

def _financial_statistics_results(bundle: Mapping[str, Any]) -> dict[str, Any]:
    return _as_dict(bundle.get("financial_statistics_results"))



def _router_matrix_item(bundle: Mapping[str, Any], affiliate: str) -> dict[str, Any]:
    ctx = _router_inner_context(bundle)
    return _as_dict(_as_dict(ctx.get("affiliate_routing_matrix")).get(affiliate))


def _router_score_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> int:
    item = _router_matrix_item(bundle, affiliate)
    try:
        return int(float(item.get("routing_score") or 0))
    except Exception:
        return 0


def _business_scope_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> str:
    return str(_router_matrix_item(bundle, affiliate).get("business_scope") or "").strip()


def _routing_basis_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> list[str]:
    return _str_list(_router_matrix_item(bundle, affiliate).get("routing_basis"))


def _safe_precheck_dict(precheck: Mapping[str, Any], affiliate: str) -> dict[str, Any]:
    item = precheck.get(affiliate)
    if hasattr(item, "to_dict"):
        try:
            return item.to_dict()
        except Exception:
            return _as_dict(item)
    return _as_dict(item)


def _category_status_from_route(route_type: str, score: int, has_strategy_linkage: bool) -> str:
    if route_type == "primary":
        return "primary_best_fit"
    if route_type == "secondary":
        return "secondary_fit"
    if route_type == "group_coordinator":
        return "group_coordination_fit"
    if route_type == "deferred" and has_strategy_linkage:
        return "deferred_reference_fit_specialist_pending"
    if score > 0:
        return "candidate_fit"
    return "reference_only_or_not_routed"


def _category_confidence_from_inputs(
    *,
    route_type: str,
    score: int,
    has_strategy_linkage: bool,
    has_law_or_policy_ref: bool,
    has_fisis_sample: bool,
    missing_required_count: int,
) -> str:
    if route_type == "primary" and score >= 80 and has_law_or_policy_ref and has_fisis_sample:
        return "high"
    if route_type in {"secondary", "group_coordinator"} and score >= 40 and (has_law_or_policy_ref or has_fisis_sample):
        return "medium"
    if route_type == "deferred" and has_strategy_linkage:
        return "low_until_specialist_summary"
    if missing_required_count:
        return "low_until_specialist_summary"
    return "low"


def _best_affiliate_for_category(category_items: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    candidates = [_as_dict(item) for item in category_items]
    if not candidates:
        return {}
    def sort_key(item: Mapping[str, Any]) -> tuple[int, int, int]:
        route_type = str(item.get("route_type") or "unrouted")
        score = int(item.get("routing_score") or 0)
        usable = 1 if item.get("has_fisis_sample") or item.get("has_law_or_policy_ref") else 0
        return (ROUTE_PRIORITY.get(route_type, 0), score, usable)
    return dict(sorted(candidates, key=sort_key, reverse=True)[0])


def build_affiliate_category_fit(
    bundle: Mapping[str, Any],
    *,
    precheck: Mapping[str, Any],
    financial_statistics_alignment: Mapping[str, Any],
    group_strategy_alignment: Mapping[str, Any],
) -> dict[str, Any]:
    """Normalize router-level affiliate allocation into category-level fit metrics.

    The JB Affiliate Router already contains affiliate-level ``routing_score`` and
    ``route_type``.  This function re-groups those raw routing facts into the
    four reporting categories requested by the JB Business design: bank,
    capital, asset management, and investment fit.  It does not create a final
    approval decision; it only makes the existing routing/group-strategy data
    easier for Auditor and Chair to read.
    """

    holding_strategy = _as_dict(group_strategy_alignment.get("JB금융지주"))
    category_fits: dict[str, Any] = {}
    all_items: list[dict[str, Any]] = []

    for fit_key, config in AFFILIATE_CATEGORY_FIT_MAP.items():
        affiliates = _str_list(config.get("affiliates"))
        linkage_key = str(config.get("strategy_linkage_key") or "")
        strategy_linkage = _as_dict(holding_strategy.get(linkage_key))
        linked_affiliates = [str(item.get("affiliate") or "") for item in _as_list(strategy_linkage.get("affiliates")) if isinstance(item, dict)]
        linked_affiliates += _str_list(strategy_linkage.get("affiliates"))
        has_strategy_linkage = bool(strategy_linkage) and any(affiliate in linked_affiliates for affiliate in affiliates)
        category_items: list[dict[str, Any]] = []

        for affiliate in affiliates:
            pre = _safe_precheck_dict(precheck, affiliate)
            fin = _as_dict(financial_statistics_alignment.get(affiliate))
            route_type = str(pre.get("route_type") or _route_type_for_affiliate(bundle, affiliate) or "unrouted")
            routing_score = _router_score_for_affiliate(bundle, affiliate)
            missing_required = [item for item in _str_list(pre.get("missing_agent_checks")) if item in AFFILIATE_REQUIRED_AGENT_KEYS.get(affiliate, [])]
            source_refs = [_as_dict(ref) for ref in _as_list(pre.get("source_refs")) if _as_dict(ref)]
            usable_sample_count = int(fin.get("usable_sample_summary_count") or 0)
            has_law_or_policy_ref = bool(source_refs) or route_type in {"primary", "secondary", "group_coordinator"}
            has_fisis_sample = usable_sample_count > 0
            affiliate_item = {
                "affiliate": affiliate,
                "route_type": route_type,
                "route_type_ko": ROUTE_TYPE_KO.get(route_type, route_type),
                "routing_score": routing_score,
                "matched_roles": _str_list(pre.get("matched_roles")) or _matched_roles_for_affiliate(bundle, affiliate),
                "business_scope": _business_scope_for_affiliate(bundle, affiliate),
                "routing_basis": _routing_basis_for_affiliate(bundle, affiliate),
                "candidate_label": pre.get("candidate_label", ""),
                "korean_label": pre.get("korean_label", ""),
                "has_law_or_policy_ref": has_law_or_policy_ref,
                "source_ref_count": len(source_refs),
                "has_fisis_sample": has_fisis_sample,
                "fisis_usable_sample_summary_count": usable_sample_count,
                "missing_required_agent_summaries": missing_required,
                "missing_required_count": len(missing_required),
                "fit_status": _category_status_from_route(route_type, routing_score, has_strategy_linkage),
                "fit_confidence": _category_confidence_from_inputs(
                    route_type=route_type,
                    score=routing_score,
                    has_strategy_linkage=has_strategy_linkage,
                    has_law_or_policy_ref=has_law_or_policy_ref,
                    has_fisis_sample=has_fisis_sample,
                    missing_required_count=len(missing_required),
                ),
            }
            category_items.append(affiliate_item)
            all_items.append(affiliate_item)

        best = _best_affiliate_for_category(category_items)
        category_score = max([int(item.get("routing_score") or 0) for item in category_items] or [0])
        category_fits[fit_key] = {
            "fit_key": fit_key,
            "display_name": config.get("display_name", fit_key),
            "category": config.get("category", fit_key),
            "category_interpretation": config.get("category_interpretation", ""),
            "category_score": category_score,
            "category_status": best.get("fit_status", "not_checked") if best else "not_checked",
            "best_affiliate": best.get("affiliate", "") if best else "",
            "best_route_type": best.get("route_type", "") if best else "",
            "best_route_type_ko": best.get("route_type_ko", "") if best else "",
            "has_strategy_linkage": has_strategy_linkage,
            "strategy_linkage_status": strategy_linkage.get("status", "") if strategy_linkage else "not_checked",
            "strategy_connection": strategy_linkage.get("connection", "") if strategy_linkage else "",
            "required_specialist_agents": _str_list(strategy_linkage.get("required_specialist_agents")) if strategy_linkage else [],
            "affiliates": category_items,
            "notes": [
                "점수는 JB Affiliate Router의 routing_score를 category 단위로 정규화한 값이다.",
                "이 결과는 계열사 배분/적합도 후보 정리이며 최종 승인·부결 판단이 아니다.",
            ],
        }

    best_overall = _best_affiliate_for_category(all_items)
    category_fits["optimal_allocation"] = {
        "recommended_primary_affiliate": best_overall.get("affiliate", ""),
        "route_type": best_overall.get("route_type", ""),
        "route_type_ko": best_overall.get("route_type_ko", ""),
        "routing_score": best_overall.get("routing_score", 0),
        "matched_roles": best_overall.get("matched_roles", []),
        "basis": [
            "JB Affiliate Router routing_score/route_type 기준 최상위 계열사를 1차 담당 후보로 정규화했다.",
            "group_strategy_alignment의 기업금융/투자사업 연결성은 계열사 배분 근거로 보조 반영했다.",
            "Specialist summary 부족은 최종 판단 전에 Auditor가 재검증한다.",
        ],
    }
    if apply_affiliate_fit_literature_bridge is not None:
        category_fits = apply_affiliate_fit_literature_bridge(category_fits)
    return category_fits


def _affiliate_category_fit_source_refs(precheck: Mapping[str, Any], group_strategy_source_refs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for item in precheck.values():
        data = item.to_dict() if hasattr(item, "to_dict") else _as_dict(item)
        for ref in _as_list(data.get("source_refs")):
            ref_dict = _as_dict(ref)
            if ref_dict and ref_dict not in refs:
                refs.append(ref_dict)
    for ref in group_strategy_source_refs:
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in refs:
            refs.append(ref_dict)
    return refs

def _financial_statistics_inner(bundle: Mapping[str, Any]) -> dict[str, Any]:
    payload = _financial_statistics_results(bundle)
    inner = payload.get("financial_statistics_results")
    return _as_dict(inner if isinstance(inner, dict) else payload)


def _financial_statistics_targets_reference(bundle: Mapping[str, Any]) -> dict[str, Any]:
    return _as_dict(bundle.get("financial_statistics_target_reference"))


def _financial_statistics_items_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> list[dict[str, Any]]:
    inner = _financial_statistics_inner(bundle)
    items: list[dict[str, Any]] = []
    for item in _as_list(inner.get("fetched_targets")):
        data = _as_dict(item)
        if data.get("affiliate") == affiliate:
            items.append(data)
    return items


def _financial_statistics_manual_plan_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> dict[str, Any]:
    ref = _financial_statistics_targets_reference(bundle)
    for item in _as_list(ref.get("manual_reference_targets")):
        data = _as_dict(item)
        if data.get("affiliate") == affiliate:
            return data
    return {}


def _financial_statistics_query_plan_for_affiliate(bundle: Mapping[str, Any], affiliate: str) -> dict[str, Any]:
    ref = _financial_statistics_targets_reference(bundle)
    for item in _as_list(ref.get("query_plan")):
        data = _as_dict(item)
        if data.get("affiliate") == affiliate:
            return data
    for item in _as_list(ref.get("api_lookup_targets")):
        data = _as_dict(item)
        if data.get("affiliate") == affiliate:
            return data
    return {}


FISIS_COMPACT_ACCOUNT_KEYWORDS: dict[str, list[str]] = {
    "asset_management_balance_sheet": [
        "자산총계",
        "부채총계",
        "자본총계",
        "현금 및 예치금",
        "유가증권",
        "대출채권",
        "차입부채",
    ],
    "asset_management_sector_stability": [
        "수수료손익",
        "수수료수익",
        "자산관리수수료",
        "집합투자기구운용보수",
        "투자일임수수료",
        "일임수수료",
        "고정이하자산비율",
    ],
    "financial_holding_asset_scale": [
        "자산총계",
        "현금 및 예치금",
        "유가증권",
        "대출채권",
        "원화대출금",
        "부채총계",
        "자본총계",
        "예수부채",
    ],
    "financial_holding_capital_structure": [
        "BIS기준 자기자본비율",
        "기본자본 비율",
        "보통주자본 비율",
        "총자본비율",
        "자기자본",
        "위험가중자산",
    ],
    "financial_holding_consolidated_stability": [
        "총여신",
        "고정이하여신",
        "(고정이하여신비율)",
        "요주의",
        "정상",
        "대손충당금",
        "수익성",
        "재무구조 안정성",
    ],
    "affiliate_capacity_map": [
        "영업수익",
        "이자수익",
        "수수료수익",
        "당기순이익",
        "영업활동으로 인한 현금흐름",
        "투자활동으로 인한 현금흐름",
        "재무활동으로 인한 현금흐름",
    ],
}


def _number_or_raw(value: Any) -> Any:
    """Return a JSON-friendly numeric value when FISIS provides a number string.

    FISIS rows often use blanks such as " " for ratio headers.  In that case
    preserve the original value instead of forcing a misleading zero.
    """

    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if text == "":
        return None
    try:
        number = float(text)
    except Exception:
        return value
    if number.is_integer() and "." not in text:
        return int(number)
    return number


def _base_month_sort_key(value: Any) -> tuple[int, str]:
    text = str(value or "").strip()
    digits = "".join(ch for ch in text if ch.isdigit())
    if not digits:
        return (0, text)
    try:
        return (int(digits), text)
    except Exception:
        return (0, text)


def _latest_period_from_rows(rows: Sequence[Mapping[str, Any]]) -> str:
    periods = [str(_as_dict(row).get("base_month") or "").strip() for row in rows]
    periods = [p for p in periods if p]
    if not periods:
        return ""
    return sorted(periods, key=_base_month_sort_key)[-1]


def _sample_status(sample: Mapping[str, Any]) -> str:
    lookup_status = str(sample.get("lookup_status") or "").strip()
    rows = _as_list(sample.get("rows"))
    total_count = int(sample.get("total_count") or 0)
    if lookup_status == "success" and rows:
        return "collected_usable"
    if lookup_status == "success" and total_count == 0:
        return "official_source_ref_available_but_sample_empty"
    if lookup_status and lookup_status != "success":
        return "official_api_call_not_usable"
    return "not_checked"


def _account_priority(metric_id: str, account_name: str) -> tuple[int, int, str]:
    keywords = FISIS_COMPACT_ACCOUNT_KEYWORDS.get(metric_id, [])
    name = str(account_name or "")
    for idx, keyword in enumerate(keywords):
        if keyword and keyword in name:
            return (0, idx, name)
    return (1, 999, name)


def _compact_account_values(metric_id: str, rows: Sequence[Mapping[str, Any]], *, max_accounts: int = 12) -> list[dict[str, Any]]:
    """Select the most relevant account rows from one latest FISIS period.

    This is extraction/normalization only.  It deliberately does not interpret
    whether a ratio or amount is good/bad; Auditor/Chair decide that later.
    """

    normalized_rows = [_as_dict(row) for row in rows]
    prioritized = sorted(
        normalized_rows,
        key=lambda row: _account_priority(metric_id, str(row.get("account_nm") or "")),
    )
    selected: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for row in prioritized:
        account_name = str(row.get("account_nm") or "").strip()
        if not account_name or account_name in seen_names:
            continue
        a_raw = row.get("a")
        b_raw = row.get("b")
        # Keep rows that have at least one official value.  Blank section rows
        # are not useful in the compact JB Business packet.
        if str(a_raw or "").strip() == "" and str(b_raw or "").strip() == "":
            continue
        selected.append(
            {
                "account_cd": row.get("account_cd", ""),
                "account_nm": account_name,
                "a": _number_or_raw(a_raw),
                "b": _number_or_raw(b_raw),
                "raw_a": a_raw,
                "raw_b": b_raw,
            }
        )
        seen_names.add(account_name)
        if len(selected) >= max_accounts:
            break
    return selected


def _sample_source_ref(sample: Mapping[str, Any], affiliate: str) -> dict[str, Any]:
    return {
        "source_type": "fisis_open_api",
        "affiliate": affiliate,
        "finance_cd": sample.get("finance_cd", ""),
        "finance_nm": sample.get("finance_nm", ""),
        "part_div": sample.get("part_div", ""),
        "list_no": sample.get("list_no", ""),
        "list_nm": str(sample.get("list_nm") or sample.get("metric_name_ko") or ""),
        "metric_id": sample.get("metric_id", ""),
        "api_service": "statisticsInfoSearch",
        "api_source": "금융통계정보시스템 FISIS Open API",
    }


def _summarize_statistics_samples(
    affiliate: str,
    samples: Sequence[Mapping[str, Any]],
    *,
    max_samples: int = 20,
    max_accounts: int = 12,
) -> list[dict[str, Any]]:
    """Compact raw FISIS statisticsInfoSearch rows for the JB Business packet.

    The financial_statistics_api_client stores raw rows under statistics_samples.
    This helper turns those rows into latest-period account snapshots so the
    JB Business Agent and Auditor can actually consume the numbers without
    rereading thousands of raw FISIS rows.
    """

    summaries: list[dict[str, Any]] = []
    for sample in [_as_dict(item) for item in samples][:max_samples]:
        rows = [_as_dict(row) for row in _as_list(sample.get("rows")) if _as_dict(row)]
        total_count = int(sample.get("total_count") or 0)
        metric_id = str(sample.get("metric_id") or "")
        latest_period = _latest_period_from_rows(rows)
        latest_rows = [row for row in rows if str(row.get("base_month") or "").strip() == latest_period]
        status = _sample_status(sample)
        source_ref = _sample_source_ref(sample, affiliate)
        truncation_resolved = bool(sample.get("sample_truncated_resolved"))
        sample_truncated = bool(total_count and len(rows) < total_count and not truncation_resolved)
        notes: list[str] = []
        if truncation_resolved:
            notes.append(
                "max_rows truncation 가능성은 latest-window period split retry로 보강되었으므로 P3 재수집 대상에서 제외한다."
            )
        elif sample_truncated:
            notes.append(
                "sample_truncated=true이면 API max_rows 제한 때문에 latest_sample_period가 전체 조회기간의 최신 확정 분기와 다를 수 있다. 필요한 경우 --max-rows를 늘리거나 기간 분할로 재수집한다."
            )
        summaries.append(
            {
                "affiliate": affiliate,
                "metric_id": metric_id,
                "metric_name_ko": sample.get("metric_name_ko", ""),
                "status": status,
                "lookup_status": sample.get("lookup_status", ""),
                "finance_cd": sample.get("finance_cd", ""),
                "finance_nm": sample.get("finance_nm", ""),
                "finance_path": sample.get("finance_path", ""),
                "part_div": sample.get("part_div", ""),
                "list_no": sample.get("list_no", ""),
                "list_nm": source_ref.get("list_nm", ""),
                "total_count": total_count,
                "sample_row_count": len(rows),
                "original_sample_row_count": sample.get("original_sample_row_count", len(rows)),
                "effective_sample_row_count": sample.get("effective_sample_row_count", len(rows)),
                "sample_truncated": sample_truncated,
                "sample_truncated_resolved": truncation_resolved,
                "truncation_retry_status": sample.get("truncation_retry_status", ""),
                "latest_window_start_base_mm": sample.get("latest_window_start_base_mm", ""),
                "latest_window_end_base_mm": sample.get("latest_window_end_base_mm", ""),
                "latest_window_row_count": sample.get("latest_window_row_count", 0),
                "latest_sample_period": latest_period,
                "latest_period_row_count": len(latest_rows),
                "latest_accounts": _compact_account_values(metric_id, latest_rows, max_accounts=max_accounts),
                "source_refs": [source_ref],
                "notes": notes,
            }
        )
    return summaries


def _compact_financial_statistics_value(financial_alignment: Mapping[str, Any]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for affiliate, item in financial_alignment.items():
        data = _as_dict(item)
        summaries = [_as_dict(x) for x in _as_list(data.get("sample_summaries"))]
        if not summaries:
            continue
        value[str(affiliate)] = {
            "alignment_status": data.get("alignment_status"),
            "api_target_type": data.get("api_target_type"),
            "usable_sample_summary_count": data.get("usable_sample_summary_count", 0),
            "latest_sample_periods": data.get("latest_sample_periods", []),
            "sample_summaries": summaries,
        }
    return value


def build_financial_statistics_alignment(bundle: Mapping[str, Any], affiliates: Sequence[str]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for affiliate in affiliates:
        fetched = _financial_statistics_items_for_affiliate(bundle, affiliate)
        manual = _financial_statistics_manual_plan_for_affiliate(bundle, affiliate)
        plan = _financial_statistics_query_plan_for_affiliate(bundle, affiliate)
        source_refs: list[dict[str, Any]] = []
        official_fallback_sources: list[dict[str, Any]] = []
        data_gap_classifications: list[dict[str, Any]] = []
        data_gap_resolution_plan: list[dict[str, Any]] = []
        metric_matches: list[dict[str, Any]] = []
        data_gaps: list[str] = []
        samples: list[dict[str, Any]] = []
        lookup_status = "not_checked"
        for item in fetched:
            lookup_status = str(item.get("lookup_status") or lookup_status)
            for ref in _as_list(item.get("source_refs")):
                ref_dict = _as_dict(ref)
                if ref_dict and ref_dict not in source_refs:
                    source_refs.append(ref_dict)
            for source in _as_list(item.get("official_fallback_sources")):
                source_dict = _as_dict(source)
                if source_dict and source_dict not in official_fallback_sources:
                    official_fallback_sources.append(source_dict)
            data_gap_classifications.extend([_as_dict(x) for x in _as_list(item.get("data_gap_classifications"))])
            data_gap_resolution_plan.extend([_as_dict(x) for x in _as_list(item.get("data_gap_resolution_plan"))])
            metric_matches.extend([_as_dict(x) for x in _as_list(item.get("metric_matches"))])
            samples.extend([_as_dict(x) for x in _as_list(item.get("statistics_samples"))])
            data_gaps.extend(_str_list(item.get("data_gaps")))
        sample_summaries = _summarize_statistics_samples(affiliate, samples)
        usable_sample_summary_count = sum(
            1 for sample in sample_summaries if sample.get("status") == "collected_usable"
        )
        latest_sample_periods = sorted(
            {
                str(sample.get("latest_sample_period") or "")
                for sample in sample_summaries
                if str(sample.get("latest_sample_period") or "").strip()
            },
            key=_base_month_sort_key,
        )
        manual_reference_only = bool(manual) and not fetched
        if manual_reference_only:
            lookup_status = "manual_agent_output_linkage"
        has_source = bool(source_refs or samples)
        has_official_fallback = bool(official_fallback_sources)
        if has_source:
            alignment_status = "source_ref_available"
        elif has_official_fallback:
            alignment_status = "official_fallback_available"
        elif manual_reference_only:
            alignment_status = "manual_reference_only"
        elif plan:
            alignment_status = "planned_but_results_missing"
            data_gaps.append(f"{affiliate}: 금융통계정보시스템 financial_statistics_results 없음 또는 source_ref 부족")
        else:
            alignment_status = "not_applicable"
        result[affiliate] = {
            "affiliate": affiliate,
            "role_code": plan.get("role_code") or manual.get("role_code") or "",
            "business_lens": plan.get("business_lens") or manual.get("business_lens") or "",
            "api_target_type": plan.get("api_target_type") or manual.get("api_target_type") or "",
            "lookup_status": lookup_status,
            "alignment_status": alignment_status,
            "has_usable_source_ref": has_source,
            "has_official_fallback": has_official_fallback,
            "manual_reference_only": manual_reference_only,
            "metric_match_count": sum(len(_as_list(x.get("matches"))) for x in metric_matches),
            "metric_matches": metric_matches[:20],
            "statistics_sample_count": len(samples),
            "sample_summaries": sample_summaries,
            "usable_sample_summary_count": usable_sample_summary_count,
            "latest_sample_periods": latest_sample_periods,
            "source_refs": source_refs,
            "official_fallback_sources": official_fallback_sources,
            "data_gap_classifications": data_gap_classifications,
            "data_gap_resolution_plan": data_gap_resolution_plan,
            "data_gaps": list(dict.fromkeys(data_gaps)),
            "notes": _str_list(plan.get("notes") or manual.get("notes")),
        }
    return result


def _financial_statistics_source_refs(alignment: Mapping[str, Any]) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for item in alignment.values():
        for ref in _as_list(_as_dict(item).get("source_refs")):
            ref_dict = _as_dict(ref)
            if ref_dict and ref_dict not in refs:
                refs.append(ref_dict)
    return refs


def _industry_capacity_context(financial_alignment: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for affiliate, item in financial_alignment.items():
        data = _as_dict(item)
        out[str(affiliate)] = {
            "alignment_status": data.get("alignment_status"),
            "api_target_type": data.get("api_target_type"),
            "business_lens": data.get("business_lens"),
            "metric_match_count": data.get("metric_match_count", 0),
            "statistics_sample_count": data.get("statistics_sample_count", 0),
            "usable_sample_summary_count": data.get("usable_sample_summary_count", 0),
            "latest_sample_periods": data.get("latest_sample_periods", []),
            "has_usable_source_ref": data.get("has_usable_source_ref", False),
            "has_official_fallback": data.get("has_official_fallback", False),
            "manual_reference_only": data.get("manual_reference_only", False),
            "data_gap_classifications": data.get("data_gap_classifications", []),
            "data_gaps": data.get("data_gaps", []),
        }
    return out


def _group_capacity_context(financial_alignment: Mapping[str, Any]) -> dict[str, Any]:
    holding = _as_dict(financial_alignment.get("JB금융지주"))
    return {
        "group_capacity_available": bool(holding.get("has_usable_source_ref") or holding.get("metric_match_count")),
        "holding_alignment_status": holding.get("alignment_status", "not_checked"),
        "uses_affiliate_capacity_map": True,
        "usable_sample_summary_count": holding.get("usable_sample_summary_count", 0),
        "latest_sample_periods": holding.get("latest_sample_periods", []),
        "sample_summaries": holding.get("sample_summaries", []),
        "notes": [
            "JB금융지주 관점에서는 금융지주·은행·여전·자산운용 업권 통계를 함께 묶어 계열사 배분 여력 context로 사용한다.",
            "재무 리스크 자체의 최종 해석은 Finance/Risk Agent와 Auditor가 담당한다.",
        ],
    }


def _coverage_metric(agent_hints: Mapping[str, Any]) -> dict[str, Any]:
    total = 0
    found = 0
    by_agent: dict[str, bool] = {}
    for agent, info in agent_hints.items():
        agent_key = str(agent)
        if agent_key == AGENT_NAME:
            continue
        total += 1
        is_found = bool(_as_dict(info).get("found"))
        if is_found:
            found += 1
        by_agent[agent_key] = is_found
    ratio = found / total if total else 0.0
    return {"found_count": found, "total_count": total, "coverage_ratio": round(ratio, 4), "by_agent": by_agent}


def _label_counts(precheck: Mapping[str, Any]) -> dict[str, int]:
    counts = {
        APPROVE_CANDIDATE: 0,
        CONDITIONAL_CANDIDATE: 0,
        SUPPLEMENT_REQUEST_CANDIDATE: 0,
        REJECT_CANDIDATE: 0,
    }
    for item in precheck.values():
        if hasattr(item, "candidate_label"):
            label = normalize_candidate_label(getattr(item, "candidate_label"))
        else:
            label = normalize_candidate_label(_as_dict(item).get("candidate_label"))
        counts[label] += 1
    return counts


def _domain_from_precheck(precheck: Mapping[str, Any], missing_critical_count: int) -> tuple[str, float]:
    if not precheck:
        return "insufficient", 0.0
    labels: list[str] = []
    for item in precheck.values():
        if hasattr(item, "candidate_label"):
            labels.append(normalize_candidate_label(getattr(item, "candidate_label")))
        else:
            labels.append(normalize_candidate_label(_as_dict(item).get("candidate_label")))

    avg = sum(LABEL_SIGNAL[label] for label in labels) / max(1, len(labels))
    avg -= min(0.25, 0.03 * max(0, missing_critical_count))
    signal = clamp_domain_signal(avg)

    if REJECT_CANDIDATE in labels:
        return "critical", signal
    if labels and all(label == SUPPLEMENT_REQUEST_CANDIDATE for label in labels):
        return "insufficient", signal
    if missing_critical_count >= 4:
        return "caution", signal
    if APPROVE_CANDIDATE in labels and missing_critical_count == 0:
        return "positive", signal
    if CONDITIONAL_CANDIDATE in labels or SUPPLEMENT_REQUEST_CANDIDATE in labels:
        return "caution", signal
    return "neutral", signal


def _summary_text(precheck: Mapping[str, Any], routing_alignment: RoutingAlignment) -> str:
    if not precheck:
        return "JB Business Agent가 계열사별 후보 의견을 생성할 입력이 부족합니다."
    parts = []
    for affiliate, item in precheck.items():
        if hasattr(item, "candidate_label"):
            label = getattr(item, "candidate_label")
            route_type = getattr(item, "route_type")
        else:
            data = _as_dict(item)
            label = data.get("candidate_label")
            route_type = data.get("route_type")
        parts.append(f"{affiliate}: {candidate_label_ko(str(label))}({route_type})")
    joint = "공동검토 필요" if routing_alignment.joint_review_required else "공동검토 신호 제한적"
    return "JB Business Agent는 계열사별 preliminary candidate opinion을 생성했습니다. " + "; ".join(parts) + f". Router 기준 {joint}."



# -----------------------------------------------------------------------------
# Full group-risk integration surfaces for Auditor / Chair / Dashboard
# -----------------------------------------------------------------------------
# PATCH_MARKER_JB_GROUP_RISK_FULL_INTEGRATION_START

GROUP_RISK_METRIC_NAMES: tuple[str, ...] = (
    "group_reputation_risk",
    "group_regulatory_risk",
    "group_financial_risk",
    "group_operational_event_risk",
    "group_reporting_control_risk",
    "group_legal_enforcement_risk",
    "group_market_integrity_disclosure_risk",
    "group_capital_market_financing_risk",
)


def _dedupe_dict_refs(value: Any) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for item in _as_list(value):
        ref = _as_dict(item)
        if ref and ref not in refs:
            refs.append(ref)
    return refs


def _group_risk_block_by_metric_name(group_risk_assessment: Mapping[str, Any], metric_name: str) -> dict[str, Any]:
    gra = _as_dict(group_risk_assessment)
    direct_map = {
        "group_reputation_risk": "reputation_risk",
        "group_regulatory_risk": "regulatory_risk",
        "group_financial_risk": "financial_risk",
    }
    if metric_name in direct_map:
        return _as_dict(gra.get(direct_map[metric_name]))
    for lane in _as_dict(gra.get("risk_only_group_risks")).values():
        lane_dict = _as_dict(lane)
        if str(lane_dict.get("metric_name") or "") == metric_name:
            return lane_dict
    return {}


def _build_group_risk_top_level(group_risk_assessment: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize all eight group-risk KRI lanes into one top-level block."""
    gra = _as_dict(group_risk_assessment)
    lanes: dict[str, Any] = {
        "reputation_risk": _as_dict(gra.get("reputation_risk")),
        "regulatory_risk": _as_dict(gra.get("regulatory_risk")),
        "financial_risk": _as_dict(gra.get("financial_risk")),
        "risk_only_group_risks": _as_dict(gra.get("risk_only_group_risks")),
    }
    source_refs: list[dict[str, Any]] = []
    followups: list[str] = []
    data_gaps: list[str] = []
    for block in [lanes["reputation_risk"], lanes["regulatory_risk"], lanes["financial_risk"], *_as_dict(lanes["risk_only_group_risks"]).values()]:
        block_dict = _as_dict(block)
        source_refs.extend(_dedupe_dict_refs(block_dict.get("source_refs")))
        followups.extend(_str_list(block_dict.get("required_followups")))
        data_gaps.extend(_str_list(block_dict.get("data_gaps")))
    source_refs = list(dict.fromkeys([json.dumps(ref, ensure_ascii=False, sort_keys=True) for ref in source_refs]))
    source_refs = [json.loads(item) for item in source_refs]
    return {
        "status": "GROUP_RISK_ASSESSMENT_READY" if gra.get("status") == "GROUP_RISK_ASSESSMENT_READY" else str(gra.get("status") or "GROUP_RISK_ASSESSMENT_READY"),
        "version": gra.get("version"),
        "scope": gra.get("scope") or "JB금융지주 그룹 리스크 8개 KRI top-level block",
        "risk_packet_found": bool(gra.get("risk_packet_found", True)),
        "risk_packet_path": gra.get("risk_packet_path"),
        "risk_agent_status": gra.get("risk_agent_status"),
        "risk_agent_domain_label": gra.get("risk_agent_domain_label"),
        "risk_agent_domain_signal": gra.get("risk_agent_domain_signal"),
        **lanes,
        "kri_metric_names": list(GROUP_RISK_METRIC_NAMES),
        "source_refs": source_refs,
        "required_followups": list(dict.fromkeys(_str_list(gra.get("required_followups")) + followups)),
        "data_gaps": list(dict.fromkeys(_str_list(gra.get("data_gaps")) + data_gaps)),
        "decision_boundary": gra.get("decision_boundary") or {
            "final_decision_allowed": False,
            "owner": "Auditor Step 3~4 and Chair",
        },
        "dashboard_usage": "Dashboard can read this top-level block directly without scanning metric_snapshots.",
        "chair_usage": "Chair should render JB금융지주 그룹 리스크 관제 section from this block.",
        "auditor_usage": "Auditor validates each KRI lane as a separate group-risk block.",
    }


def _level_rank(level: Any) -> int:
    return {"insufficient": 0, "neutral": 1, "watch": 2, "caution": 3, "critical": 4}.get(str(level or "").lower(), 0)


def _build_group_financial_risk_effect(group_risk_assessment: Mapping[str, Any]) -> dict[str, Any]:
    financial = _as_dict(_as_dict(group_risk_assessment).get("financial_risk"))
    level = str(financial.get("risk_level") or "insufficient").lower()
    reasons = _str_list(financial.get("finance_score_reasons"))
    metric_overview = _as_dict(financial.get("finance_metric_overview"))
    source_refs = _dedupe_dict_refs(financial.get("source_refs"))
    if level == "critical":
        bank_effect = "supplement_request_candidate"
        capital_effect = "conditional_or_supplement_request_candidate"
        group_effect = "group_risk_committee_review_required"
        severity = "high"
    elif level == "caution":
        bank_effect = "conditional_or_supplement_request_candidate"
        capital_effect = "conditional_candidate_with_collateral_check"
        group_effect = "group_risk_watch_required"
        severity = "medium_high"
    elif level == "watch":
        bank_effect = "watch_candidate"
        capital_effect = "watch_candidate"
        group_effect = "group_monitoring_required"
        severity = "medium"
    else:
        bank_effect = "no_direct_downgrade_candidate"
        capital_effect = "no_direct_downgrade_candidate"
        group_effect = "routine_monitoring"
        severity = "low"
    reason_text = ", ".join(reasons[:6]) if reasons else "Finance + Risk group KRI"
    followups = _str_list(financial.get("required_followups"))
    if level in {"critical", "caution"}:
        followups.extend([
            "전북은행·광주은행 여신 검토 시 차입금 만기구조, 차환 가능성, OCF coverage, 담보/보증 보강 조건을 확인한다.",
            "JB우리캐피탈 설비금융 검토 시 한도 축소, 담보권/보험/소유권, 장비 회수가능성 조건을 병행 확인한다.",
            "JB금융지주는 평판·규제 리스크와 함께 그룹 리스크 위원회/공동검토 필요 여부를 확인한다.",
        ])
    return {
        "status": "ready" if financial.get("status") == "ready" else "missing",
        "source_metric": "group_financial_risk",
        "risk_level": level,
        "group_signal": financial.get("group_signal"),
        "candidate_label_effect": financial.get("candidate_label_effect"),
        "severity": severity,
        "bank_fit_effect": bank_effect,
        "capital_fit_effect": capital_effect,
        "group_fit_effect": group_effect,
        "reason": reason_text,
        "finance_score_reasons": reasons,
        "finance_metric_overview": metric_overview,
        "required_followups": list(dict.fromkeys(followups)),
        "source_refs": source_refs,
        "decision_boundary": {
            "final_decision_allowed": False,
            "effect_type": "candidate_label_effect_only",
            "owner": "Auditor Step 3~4 and Chair",
            "note": "이 효과는 계열사 후보조건/보완요청 강화를 위한 신호이며, 즉시 부결을 만들지 않는다.",
        },
    }


def _append_unique_attr(obj: Any, attr: str, text: str) -> None:
    if not text:
        return
    current = getattr(obj, attr, None)
    if current is None:
        try:
            setattr(obj, attr, [text])
        except Exception:
            return
        return
    if isinstance(current, list):
        if text not in current:
            current.append(text)
    else:
        try:
            setattr(obj, attr, list(dict.fromkeys(_str_list(current) + [text])))
        except Exception:
            pass


def _append_unique_dict_list(obj: dict[str, Any], key: str, text: str) -> None:
    if not text:
        return
    values = _str_list(obj.get(key))
    if text not in values:
        values.append(text)
    obj[key] = values


def _set_nested_effect(container: dict[str, Any], key: str, effect: Mapping[str, Any]) -> None:
    block = container.get(key)
    if not isinstance(block, dict):
        return
    block["group_financial_risk_effect"] = dict(effect)
    block.setdefault("risk_adjustment_policy", "candidate_label_effect_only; no final rejection by JB Business Agent")


def _apply_group_financial_risk_effect_to_packet_inputs(
    precheck: Mapping[str, Any],
    affiliate_category_fit: dict[str, Any],
    group_risk_assessment: Mapping[str, Any],
) -> dict[str, Any]:
    effect = _build_group_financial_risk_effect(group_risk_assessment)
    financial = _as_dict(_as_dict(group_risk_assessment).get("financial_risk"))
    level = str(effect.get("risk_level") or "insufficient").lower()
    if effect.get("status") != "ready":
        return effect

    risk_note = f"그룹 재무 리스크 {level}: {effect.get('reason')}"
    bank_followup = "그룹 재무 리스크 반영: 은행 여신 검토 시 차입금 만기구조, 차환 가능성, OCF coverage, 담보/보증 보강 조건을 확인한다."
    capital_followup = "그룹 재무 리스크 반영: 캐피탈 설비금융 검토 시 한도 축소, 담보권/보험/소유권, 장비 회수가능성 조건을 확인한다."
    group_followup = "그룹 재무 리스크 반영: JB금융지주 관점에서 공동검토·리스크위원회 review 필요 여부를 확인한다."

    if level in {"critical", "caution", "watch"}:
        for affiliate in ("전북은행", "광주은행"):
            item = precheck.get(affiliate) if isinstance(precheck, Mapping) else None
            if item is not None:
                _append_unique_attr(item, "risk_notes", risk_note)
                _append_unique_attr(item, "followups", bank_followup)
                _append_unique_attr(item, "conditions", "재무 리스크 수준에 따라 한도·만기·담보·보증 조건을 보수적으로 조정한다.")
        item = precheck.get("JB우리캐피탈") if isinstance(precheck, Mapping) else None
        if item is not None:
            _append_unique_attr(item, "risk_notes", risk_note)
            _append_unique_attr(item, "followups", capital_followup)
            _append_unique_attr(item, "conditions", "설비금융 조건에 담보권 설정, 보험, 소유권, 잔존가치, 선수금 또는 보증 조건을 반영한다.")
        item = precheck.get("JB금융지주") if isinstance(precheck, Mapping) else None
        if item is not None:
            _append_unique_attr(item, "risk_notes", risk_note)
            _append_unique_attr(item, "followups", group_followup)
            _append_unique_attr(item, "conditions", "그룹 평판·규제·재무 리스크를 함께 본 뒤 주관 계열사와 공동검토 구조를 확정한다.")

    affiliate_category_fit.setdefault("group_financial_risk_effect", effect)
    affiliate_category_fit.setdefault("risk_adjustment_effects", {})["group_financial_risk"] = effect
    _set_nested_effect(affiliate_category_fit, "bank_fit", effect)
    _set_nested_effect(affiliate_category_fit, "capital_fit", effect)
    _set_nested_effect(affiliate_category_fit, "group_fit", effect)
    _set_nested_effect(affiliate_category_fit, "holding_company_fit", effect)

    # Preserve a compact summary for dashboards that do not inspect nested fit maps.
    affiliate_category_fit.setdefault("group_risk_dashboard_fields", {})["financial_risk"] = {
        "risk_level": level,
        "group_signal": financial.get("group_signal"),
        "finance_points": financial.get("finance_points"),
        "hard_gate_count": financial.get("hard_gate_count"),
        "elevated_count": financial.get("elevated_count"),
        "watch_event_count": financial.get("watch_event_count"),
        "bank_fit_effect": effect.get("bank_fit_effect"),
        "capital_fit_effect": effect.get("capital_fit_effect"),
        "group_fit_effect": effect.get("group_fit_effect"),
    }
    return effect


def _build_group_risk_auditor_rules(group_risk_assessment: Mapping[str, Any]) -> list[dict[str, Any]]:
    financial = _as_dict(_as_dict(group_risk_assessment).get("financial_risk"))
    overview = _as_dict(financial.get("finance_metric_overview"))
    critical_core_missing = [k for k in ("debt_ratio", "current_ratio", "ocf_coverage", "debt_due_within_1y_ratio") if overview.get(k) in (None, "", "nan", "NaN")]
    return [
        {
            "rule_id": "GFR_CONFLICT_FINANCE_POSITIVE_BUT_GROUP_CRITICAL",
            "target": "group_financial_risk + finance_bridge",
            "status": "watch" if financial.get("risk_level") == "critical" and str(financial.get("finance_domain_label") or "").lower() == "positive" else "not_triggered",
            "failure_action": "Finance positive와 그룹 재무리스크 critical 충돌 사유를 key_risks/Chair에 노출",
        },
        {
            "rule_id": "GFR_CRITICAL_REQUIRES_SOURCE_REFS",
            "target": "group_financial_risk.source_refs",
            "status": "pass" if financial.get("risk_level") not in {"critical", "caution"} or bool(_as_list(financial.get("source_refs"))) else "fail",
            "failure_action": "source_refs 보완 전까지 group_financial_risk를 insufficient로 취급",
        },
        {
            "rule_id": "GFR_CORE_FINANCE_METRICS_NOT_NULL",
            "target": "group_financial_risk.finance_metric_overview",
            "status": "pass" if not critical_core_missing else "fail",
            "missing_metrics": critical_core_missing,
            "failure_action": "핵심 재무지표 결측 시 Finance 재수집/재실행",
        },
        {
            "rule_id": "GFR_RISK_EVENT_REQUIRES_EVENT_SOURCE",
            "target": "group_financial_risk.representative_events/source_refs",
            "status": "pass" if financial.get("risk_level") not in {"critical", "caution"} or bool(_as_list(financial.get("source_refs")) or _as_list(financial.get("representative_events"))) else "fail",
            "failure_action": "Risk event 근거가 없으면 Risk Agent packet 재검증",
        },
        {
            "rule_id": "CHAIR_INCLUDE_GROUP_FINANCIAL_RISK_IF_CRITICAL",
            "target": "chair_report",
            "status": "required" if financial.get("risk_level") == "critical" else "optional",
            "failure_action": "Chair JB금융지주 그룹 리스크 관제 섹션에 재무 리스크를 강제 삽입",
        },
    ]

# PATCH_MARKER_JB_GROUP_RISK_FULL_INTEGRATION_END


# -----------------------------------------------------------------------------
# Portable output sanitizer for group-risk / JB packet source references
# -----------------------------------------------------------------------------
# PATCH_MARKER_JB_GROUP_RISK_SAFE_OUTPUT_START

def _portable_project_path(value: Any) -> Any:
    """Convert local absolute project paths to portable repo-relative paths.

    Examples:
    - C:\\Agent_6.9\\data\\반도체\\네패스\\risk\\... -> data/반도체/네패스/risk/...
    - /home/user/team-a-JB-main/data/... -> data/...
    URLs and ordinary text are preserved.
    """
    if not isinstance(value, str):
        return value
    raw = value
    if raw.startswith(("http://", "https://", "mailto:")):
        return raw
    s = raw.replace("\\", "/")
    # Normalize common project-root segments while staying OS agnostic.
    markers = (
        "/data/",
        "/src/",
        "/scripts/",
        "/workspace/",
        "data/",
        "src/",
        "scripts/",
        "workspace/",
    )
    for marker in markers:
        idx = s.find(marker)
        if idx >= 0:
            rel = s[idx + (1 if marker.startswith("/") else 0):]
            return rel.lstrip("/")
    # As an extra guard, strip well-known Windows drive prefix only when a
    # repository folder marker follows. Otherwise leave ordinary text intact.
    lowered = s.lower()
    for project_marker in ("agent_6.9/", "team-a-jb-main/", "team-a-jb/"):
        idx = lowered.find(project_marker)
        if idx >= 0:
            tail = s[idx + len(project_marker):]
            for prefix in ("data/", "src/", "scripts/", "workspace/"):
                pidx = tail.find(prefix)
                if pidx >= 0:
                    return tail[pidx:].lstrip("/")
    return raw


def _sanitize_portable_paths(value: Any) -> Any:
    """Recursively sanitize dict/list/dataclass paths in a packet object."""
    if isinstance(value, dict):
        return {k: _sanitize_portable_paths(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize_portable_paths(v) for v in value]
    if isinstance(value, tuple):
        return tuple(_sanitize_portable_paths(v) for v in value)
    if isinstance(value, str):
        return _portable_project_path(value)
    # Dataclass packets are mutable; sanitize their attributes in place.
    fields = getattr(value, "__dataclass_fields__", None)
    if fields:
        for field_name in fields:
            try:
                setattr(value, field_name, _sanitize_portable_paths(getattr(value, field_name)))
            except Exception:
                pass
        return value
    return value


def _sanitize_group_risk_output_packet(packet: Any) -> Any:
    """Final safety pass before packet validation/serialization."""
    packet = _sanitize_portable_paths(packet)
    # If a prior version already emitted the too-strong wording, normalize it
    # even inside nested dictionaries/lists.
    def normalize_label(v: Any) -> Any:
        if isinstance(v, dict):
            return {k: normalize_label(val) for k, val in v.items()}
        if isinstance(v, list):
            return [normalize_label(x) for x in v]
        if isinstance(v, tuple):
            return tuple(normalize_label(x) for x in v)
        if isinstance(v, str) and v == "reject_candidate":
            return "group_risk_committee_review_candidate"
        fields = getattr(v, "__dataclass_fields__", None)
        if fields:
            for field_name in fields:
                try:
                    setattr(v, field_name, normalize_label(getattr(v, field_name)))
                except Exception:
                    pass
            return v
        return v
    return normalize_label(packet)

# PATCH_MARKER_JB_GROUP_RISK_SAFE_OUTPUT_END

def build_jb_business_agent_packet_from_bundle(
    bundle: Mapping[str, Any],
    *,
    input_bundle_path: str = "",
    company_dir: str | None = None,
    company: str | None = None,
    field: str | None = None,
) -> JBBusinessAgentPacket:
    """Build the canonical JB Business Agent packet from an intake bundle."""

    company_dir_value = company_dir or str(bundle.get("company_dir") or "")
    company_value = company or str(bundle.get("company") or "")
    field_value = normalize_field_name(field or bundle.get("field") or "반도체", "반도체")

    router_source_path = _router_source_path_for_packet(
        bundle,
        company_dir=company_dir_value,
        field=field_value,
    )
    routing_alignment = build_routing_alignment_from_router(_router_context(bundle), source_path=router_source_path)
    affiliates = _routed_affiliates(bundle, routing_alignment)
    law_alignments = build_law_policy_alignment(bundle, affiliates)
    financial_statistics_alignment = build_financial_statistics_alignment(bundle, affiliates)
    group_strategy_alignment = build_group_strategy_alignment(bundle)
    compact_financial_statistics_value = _compact_financial_statistics_value(financial_statistics_alignment)
    precheck = build_affiliate_policy_precheck(bundle, affiliates=affiliates)
    _enhance_precheck_with_group_strategy(precheck, group_strategy_alignment)
    affiliate_category_fit = build_affiliate_category_fit(
        bundle,
        precheck=precheck,
        financial_statistics_alignment=financial_statistics_alignment,
        group_strategy_alignment=group_strategy_alignment,
    )

    # The upstream router output can leave deferred_affiliate_candidates empty
    # while the routing matrix still marks some affiliates as deferred.  Keep the
    # compact routing_alignment consistent with the generated precheck so Auditor
    # Step 3 sees the same deferred/unrouted affiliates in both places.
    inferred_deferred_affiliates = [
        affiliate
        for affiliate, item in precheck.items()
        if (getattr(item, "route_type", "") if hasattr(item, "route_type") else _as_dict(item).get("route_type"))
        in {"deferred", "unrouted"}
    ]
    routing_alignment.deferred_affiliate_candidates = list(
        dict.fromkeys(list(routing_alignment.deferred_affiliate_candidates) + inferred_deferred_affiliates)
    )

    agent_hints = _as_dict(bundle.get("agent_summary_file_hints"))
    coverage = _coverage_metric(agent_hints)
    all_data_gaps: list[str] = []
    all_followups: list[str] = []
    all_conditions: list[str] = []
    all_risks: list[str] = []
    source_refs: list[dict[str, Any]] = []
    financial_statistics_source_refs = _financial_statistics_source_refs(financial_statistics_alignment)
    law_api_source_refs = _law_api_source_refs_from_bundle(bundle)
    group_strategy_source_refs = _group_strategy_source_refs(bundle)
    group_strategy_detail_source_refs = _group_strategy_detail_refs(bundle)
    internal_control_status = _internal_control_collection_status(bundle)
    group_risk_assessment = (
        build_group_risk_assessment(
            bundle,
            law_policy_alignment={affiliate: item.to_dict() for affiliate, item in law_alignments.items()},
            internal_control_status=internal_control_status,
        )
        if build_group_risk_assessment is not None
        else {
            "status": "GROUP_RISK_BRIDGE_UNAVAILABLE",
            "reputation_risk": {"status": "unavailable", "risk_level": "insufficient", "group_signal": 0.0},
            "regulatory_risk": {"status": "unavailable", "risk_level": "insufficient", "group_signal": 0.0},
            "financial_risk": {"status": "deferred"},
            "risk_only_group_risks": {},
            "source_refs": [],
            "required_followups": ["jb_business_agent.group_risk import 실패"],
            "data_gaps": ["group_risk_bridge_unavailable"],
        }
    )
    group_risk_assessment_top_level = _build_group_risk_top_level(group_risk_assessment)
    group_financial_risk_effect = _apply_group_financial_risk_effect_to_packet_inputs(
        precheck,
        affiliate_category_fit,
        group_risk_assessment,
    )
    group_risk_auditor_rules = _build_group_risk_auditor_rules(group_risk_assessment)
    group_risk_refs = (group_risk_source_refs(group_risk_assessment) if group_risk_source_refs is not None else [])
    affiliate_category_fit_source_refs = _affiliate_category_fit_source_refs(precheck, group_strategy_source_refs)
    compact_sample_count = sum(
        int(_as_dict(item).get("usable_sample_summary_count") or 0)
        for item in financial_statistics_alignment.values()
    )

    for item in precheck.values():
        item_dict = item.to_dict() if hasattr(item, "to_dict") else _as_dict(item)
        all_data_gaps.extend(_str_list(item_dict.get("data_gaps")))
        all_followups.extend(_str_list(item_dict.get("followups")))
        all_conditions.extend(_str_list(item_dict.get("conditions")))
        all_risks.extend(_str_list(item_dict.get("risk_notes")))
        for ref in _as_list(item_dict.get("source_refs")):
            ref_dict = _as_dict(ref)
            if ref_dict and ref_dict not in source_refs:
                source_refs.append(ref_dict)

    for ref in group_strategy_source_refs:
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in source_refs:
            source_refs.append(ref_dict)
    for ref in group_strategy_detail_source_refs:
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in source_refs:
            source_refs.append(ref_dict)
    for ref in group_risk_refs:
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in source_refs:
            source_refs.append(ref_dict)

    for item in financial_statistics_alignment.values():
        all_data_gaps.extend(_str_list(_as_dict(item).get("data_gaps")))
    for item in group_strategy_alignment.values():
        all_data_gaps.extend(_str_list(_as_dict(item).get("data_gaps")))
    missing_critical_count = len([gap for gap in all_data_gaps if "required agent" in gap or "source_ref" in gap])
    domain_label, domain_signal = _domain_from_precheck(precheck, missing_critical_count)
    counts = _label_counts(precheck)

    metric_snapshots = [
        make_policy_precheck_metric(precheck),
        make_metric_snapshot(
            name="law_policy_alignment",
            value={affiliate: item.to_dict() for affiliate, item in law_alignments.items()},
            unit="law_alignment_map",
            formula="law_api_results + law_target_reference",
            source_refs=source_refs,
            missing=not bool(source_refs),
            interpretation="계열사별 법령/API 또는 manual reference 정합성 확인용",
        ),
        make_metric_snapshot(
            name="financial_statistics_alignment",
            value=financial_statistics_alignment,
            unit="financial_statistics_alignment_map",
            formula="financial_statistics_results + financial_statistics_target_reference",
            source_refs=financial_statistics_source_refs,
            missing=not bool(financial_statistics_source_refs),
            interpretation="금융통계정보시스템/FISIS 기반 업권 여력·계열사 capacity context 확인용",
        ),
        make_metric_snapshot(
            name="financial_statistics_compact_samples",
            value=compact_financial_statistics_value,
            unit="fisis_compact_sample_map",
            formula="financial_statistics_results.statistics_samples grouped by affiliate/listNo/latest base_month/account_nm",
            source_refs=financial_statistics_source_refs,
            missing=not bool(compact_financial_statistics_value),
            interpretation="raw FISIS statisticsInfoSearch rows를 JB Business Agent와 Auditor가 바로 읽을 수 있는 계열사별 compact metric으로 정규화",
        ),
        make_metric_snapshot(
            name="industry_capacity",
            value=_industry_capacity_context(financial_statistics_alignment),
            unit="industry_capacity_context",
            formula="financial_statistics_alignment summarized by affiliate",
            source_refs=financial_statistics_source_refs,
            missing=not bool(financial_statistics_alignment),
            interpretation="전북은행·광주은행·JB우리캐피탈·JB자산운용·JB금융지주별 업권 환경 및 취급 여력 context",
        ),
        make_metric_snapshot(
            name="group_capacity_context",
            value=_group_capacity_context(financial_statistics_alignment),
            unit="group_capacity_context",
            formula="JB금융지주 financial statistics alignment + affiliate capacity map",
            source_refs=financial_statistics_source_refs,
            missing=not bool(financial_statistics_alignment.get("JB금융지주")),
            interpretation="JB금융지주 관점의 그룹 자산 규모·자본 구조·연결 안정성·계열사 확장 여력 context",
        ),
        make_metric_snapshot(
            name="group_strategy_alignment",
            value=group_strategy_alignment,
            unit="group_strategy_alignment_map",
            formula="group_strategy_results + deal_role + jb_affiliate_router + law_api_results + financial_statistics_results",
            source_refs=group_strategy_source_refs,
            missing=not bool(group_strategy_source_refs),
            interpretation="JB금융지주 그룹 전략성, 기업금융 연결성, 투자사업 연결성, JB 사업방향/공모전 정의 1:1 매칭 보강 context",
        ),
        make_metric_snapshot(
            name="internal_control_policy_alignment",
            value=internal_control_status,
            unit="law_detail_and_public_disclosure_extraction_status",
            period="current_run",
            formula="law_api_results.detail_completion_summary + group_strategy_results.public_disclosure_text_extraction + manual_reference target resolution",
            source_refs=[*law_api_source_refs, *group_strategy_source_refs, *group_strategy_detail_source_refs],
            missing=not bool(law_api_source_refs or group_strategy_source_refs or group_strategy_detail_source_refs),
            interpretation="내부통제/법령·감독규정·내부통제 기준 정합성 항목의 source_ref, 조문 snippet, 공개문서 snippet 수집 상태를 분리한 Auditor Step 3 확인용 metric",
        ),
        make_metric_snapshot(
            name="group_reputation_risk",
            value=_as_dict(group_risk_assessment.get("reputation_risk")),
            unit="holding_company_reputation_risk",
            period="current_run",
            formula="Risk Agent hard_gate/elevated/watch events grouped by reputation metrics",
            source_refs=_as_list(_as_dict(group_risk_assessment.get("reputation_risk")).get("source_refs")),
            missing=not bool(_as_dict(group_risk_assessment.get("reputation_risk")).get("status") == "ready"),
            interpretation="JB금융지주 관점의 평판 리스크 1차 연결 metric. 최종 취급 제한 판단은 Auditor/Chair가 수행한다.",
        ),
        make_metric_snapshot(
            name="group_regulatory_risk",
            value=_as_dict(group_risk_assessment.get("regulatory_risk")),
            unit="holding_company_regulatory_risk",
            period="current_run",
            formula="Risk Agent regulatory event metrics + JB Business law/internal-control alignment",
            source_refs=_as_list(_as_dict(group_risk_assessment.get("regulatory_risk")).get("source_refs")),
            missing=not bool(_as_dict(group_risk_assessment.get("regulatory_risk")).get("status") == "ready"),
            interpretation="Risk Agent 결과와 JB Business 법령/API·내부통제 alignment를 결합한 규제 리스크 1차 연결 metric. 최종 판단은 Auditor/Chair가 수행한다.",
        ),
        make_metric_snapshot(
            name="group_financial_risk",
            value=_as_dict(group_risk_assessment.get("financial_risk")),
            unit="holding_company_financial_risk",
            period="current_run",
            formula="Finance Agent repayment/debt-structure/stability metrics + Risk Agent financial-reporting/capital-market events",
            source_refs=_as_list(_as_dict(group_risk_assessment.get("financial_risk")).get("source_refs")),
            missing=not bool(_as_dict(group_risk_assessment.get("financial_risk")).get("status") == "ready"),
            interpretation="기획안 Step 2의 JB금융지주 그룹 리스크 중 재무 리스크를 Finance + Risk 결과로 결합한 Auditor/Chair handoff metric",
        ),
        *[
            make_metric_snapshot(
                name=str(_as_dict(lane).get("metric_name") or f"group_{lane_key}"),
                value=_as_dict(lane),
                unit=str(_as_dict(lane).get("unit") or "risk_agent_only_group_risk"),
                period="current_run",
                formula="Risk Agent packet only: hard_gate/elevated/watch events grouped by literature-grounded risk lane",
                source_refs=_as_list(_as_dict(lane).get("source_refs")),
                missing=not bool(_as_dict(lane).get("status") == "ready"),
                interpretation=str(_as_dict(lane).get("interpretation") or "Risk Agent 사건만으로 산출한 문헌 근거형 그룹 리스크 보조 metric"),
            )
            for lane_key, lane in _as_dict(group_risk_assessment.get("risk_only_group_risks")).items()
        ],
        make_metric_snapshot(
            name="affiliate_category_fit",
            value=affiliate_category_fit,
            unit="affiliate_category_fit_map",
            formula="jb_affiliate_router.routing_score/route_type + group_strategy_alignment + law/FISIS/source_refs + Specialist summary coverage + 참고논문 기반 criteria_blueprint",
            source_refs=affiliate_category_fit_source_refs,
            missing=not bool(affiliate_category_fit),
            interpretation="은행·캐피탈·자산운용·인베스트먼트 category 단위의 계열사 배분/적합도 정규화 결과",
        ),
        make_metric_snapshot(
            name="affiliate_category_fit_literature_bridge",
            value=build_affiliate_fit_literature_metric_value(affiliate_category_fit) if build_affiliate_fit_literature_metric_value is not None else {},
            unit="affiliate_fit_reference_paper_bridge",
            formula="참고논문 -> criteria_blueprint / literature_required_followups / Auditor checklist; no direct routing_score adjustment",
            source_refs=affiliate_category_fit_source_refs,
            missing=not bool(affiliate_category_fit),
            interpretation="계열사 배분 2차 고도화를 위해 은행·캐피탈·자산운용·인베스트먼트 적합도별 참고논문과 시스템 체크항목을 연결한 bridge",
        ),
        make_metric_snapshot(
            name="routing_alignment",
            value=routing_alignment.to_dict(),
            unit="routing_context",
            formula="jb_affiliate_router output",
            missing=not bool(routing_alignment.routed_affiliates),
            interpretation="0단계 Deal Role과 1단계 JB Affiliate Router 결과의 계열사 연결 요약",
        ),
        make_metric_snapshot(
            name="specialist_agent_coverage",
            value=coverage,
            unit="coverage_ratio",
            formula="agent_summary_file_hints found_count / total_count",
            missing=coverage["found_count"] == 0,
            interpretation="JB Business Agent 후보 의견에 활용 가능한 Specialist Agent summary 존재 여부",
        ),
        make_metric_snapshot(
            name="candidate_label_counts",
            value=counts,
            unit="count",
            formula="affiliate_policy_precheck candidate_label aggregation",
            missing=not bool(precheck),
            interpretation="계열사별 preliminary candidate opinion 라벨 분포",
        ),
    ]

    active_routed_affiliates = list(dict.fromkeys(routing_alignment.routed_affiliates))
    deferred_affiliates = list(routing_alignment.deferred_affiliate_candidates)

    key_findings = [
        f"전체 계열사 후보 {len(affiliates)}개에 대해 preliminary candidate opinion을 생성했다.",
        f"active 라우팅 계열사 {len(active_routed_affiliates)}개: " + ", ".join(active_routed_affiliates) if active_routed_affiliates else "active 라우팅 계열사 없음",
        f"법령/API source_ref {len(law_api_source_refs)}건과 JB금융그룹 공개문서 source_ref {len(group_strategy_source_refs)}건을 분리해 정책 정합성 후보 근거로 연결했다.",
        f"법령/API detail snippet 상태: {internal_control_status.get('law_api_detail_completion_summary', {}).get('completion_status', 'not_available')}",
        f"JB금융그룹 공개문서 본문 snippet 대상 {internal_control_status.get('group_public_disclosure_snippet_target_count', 0)}건을 내부통제/위험관리 확인 보조근거로 연결했다.",
        f"금융통계정보시스템/FISIS source_ref {len(financial_statistics_source_refs)}건을 업권 여력 후보 근거로 연결했다.",
        f"FISIS statisticsInfoSearch compact sample {compact_sample_count}건을 metric snapshot으로 정규화했다.",
        f"JB금융지주 그룹 전략성 public disclosure source_ref {len(group_strategy_source_refs)}건을 기업금융/투자사업 연결성 근거로 연결했다.",
        f"그룹 평판 리스크는 {_as_dict(group_risk_assessment.get('reputation_risk')).get('risk_level', 'insufficient')}로 1차 연결했다.",
        f"그룹 규제 리스크는 {_as_dict(group_risk_assessment.get('regulatory_risk')).get('risk_level', 'insufficient')}로 1차 연결했다.",
        f"그룹 재무 리스크는 {_as_dict(group_risk_assessment.get('financial_risk')).get('risk_level', 'insufficient')}로 Finance + Risk 결과를 결합해 연결했다.",
        f"Risk Agent만으로 산출한 추가 그룹 리스크 {len(_as_dict(group_risk_assessment.get('risk_only_group_risks')))}개를 문헌 근거형 KRI로 추가했다.",
        "계열사 배분 category fit을 bank_fit/capital_fit/asset_management_fit/investment_fit 4개 축으로 정규화했다.",
        f"최적 담당 계열사 후보는 {affiliate_category_fit.get('optimal_allocation', {}).get('recommended_primary_affiliate', '') or '미정'}로 정규화했다.",
        f"Specialist Agent summary coverage는 {coverage['found_count']}/{coverage['total_count']}이다.",
    ]
    if deferred_affiliates:
        key_findings.append("deferred/unrouted 계열사 후보: " + ", ".join(deferred_affiliates))
    if routing_alignment.primary_affiliate_candidates:
        key_findings.append("1차 라우팅 후보: " + ", ".join(routing_alignment.primary_affiliate_candidates))
    if routing_alignment.group_coordinator_candidates:
        key_findings.append("그룹 관제 후보: " + ", ".join(routing_alignment.group_coordinator_candidates))

    internal_unresolved = [str(x) for x in _as_list(internal_control_status.get("unresolved_items")) if str(x)]
    group_risk_gaps = _str_list(group_risk_assessment.get("data_gaps"))
    group_risk_followups = _str_list(group_risk_assessment.get("required_followups"))
    risk_only_group_risks = _as_dict(group_risk_assessment.get("risk_only_group_risks"))
    group_risk_key_risks = (
        _str_list(_as_dict(group_risk_assessment.get("reputation_risk")).get("key_risks"))
        + _str_list(_as_dict(group_risk_assessment.get("regulatory_risk")).get("key_risks"))
        + _str_list(_as_dict(group_risk_assessment.get("financial_risk")).get("key_risks"))
        + [risk for lane in risk_only_group_risks.values() for risk in _str_list(_as_dict(lane).get("key_risks"))]
    )
    data_gaps = list(dict.fromkeys(all_data_gaps + internal_unresolved + group_risk_gaps))
    condition_candidates = list(dict.fromkeys(all_conditions))
    required_followups = list(
        dict.fromkeys(
            all_followups
            + _as_list(internal_control_status.get("required_followups"))
            + group_risk_followups
            + _str_list(group_financial_risk_effect.get("required_followups"))
            + [
                f"Auditor group-risk rule 확인: {rule.get('rule_id')} -> {rule.get('failure_action')}"
                for rule in group_risk_auditor_rules
                if _as_dict(rule).get("status") in {"fail", "watch", "required"}
            ]
            + data_gaps
        )
    )
    key_risks = list(dict.fromkeys(all_risks + group_risk_key_risks))

    packet = JBBusinessAgentPacket(
        status="PRELIMINARY_POLICY_PRECHECK_READY",
        company_dir=company_dir_value,
        company=company_value,
        company_name=company_value,
        field=field_value,
        input_bundle_path=input_bundle_path,
        affiliate_lens=list(affiliates),
        summary=_summary_text(precheck, routing_alignment),
        domain_label=normalize_domain_label(domain_label),
        domain_signal=domain_signal,
        routing_alignment=routing_alignment,
        affiliate_policy_precheck=precheck,
        law_policy_alignment=law_alignments,
        financial_statistics_alignment=financial_statistics_alignment,
        group_strategy_alignment=group_strategy_alignment,
        affiliate_category_fit=affiliate_category_fit,
        group_risk_assessment=group_risk_assessment_top_level,
        group_financial_risk_effect=group_financial_risk_effect,
        group_risk_auditor_rules=group_risk_auditor_rules,
        metric_snapshots=metric_snapshots,
        key_findings=key_findings,
        key_risks=key_risks,
        condition_candidates=condition_candidates,
        required_followups=required_followups,
        data_gaps=data_gaps,
        dma_inputs=DMAInputs(
            data_coverage=float(coverage["coverage_ratio"]),
            source_authority_score=1.0 if (source_refs and financial_statistics_source_refs and group_strategy_source_refs) else (0.8 if source_refs or financial_statistics_source_refs or group_strategy_source_refs else 0.5),
            recency_score=1.0 if (source_refs or financial_statistics_source_refs or group_strategy_source_refs) else 0.5,
            conflict_count=0,
            missing_critical_count=missing_critical_count,
            notes=[
                "JB Business Agent는 최종 판단을 하지 않는다.",
                "그룹 평판/규제/재무 리스크와 추가 Risk-only 그룹 리스크는 Auditor/Chair로 넘기는 후보 KRI이며 최종 판단이 아니다.",
                "Finance + Risk 기반 재무 리스크는 Finance Agent 재무비율·상환능력과 Risk Agent 재무보고/자금조달 이벤트를 결합한 그룹 관제 신호다.",
                "missing_critical_count는 법령/FISIS source_ref 및 required agent summary 부족 기준으로 산정했다. JB Business Agent 자기 자신은 coverage/missing check에서 제외했다.",
            ],
        ),
        source_refs=source_refs,
    )
    if group_financial_risk_effect:
        effect_level = str(group_financial_risk_effect.get("risk_level") or "insufficient")
        effect_summary = (
            f"그룹 재무 리스크 효과는 {effect_level}이며 "
            f"은행={group_financial_risk_effect.get('bank_fit_effect')}, "
            f"캐피탈={group_financial_risk_effect.get('capital_fit_effect')}, "
            f"지주={group_financial_risk_effect.get('group_fit_effect')}로 후보조건에 반영했다."
        )
        if effect_summary not in packet.key_findings:
            packet.key_findings.append(effect_summary)
    packet = _sanitize_group_risk_output_packet(packet)
    warnings = validate_jb_business_packet(packet)
    if warnings:
        packet.data_gaps.extend([f"schema_warning: {warning}" for warning in warnings])
    return packet


def build_jb_business_agent_payload_from_bundle(
    bundle: Mapping[str, Any],
    *,
    input_bundle_path: str = "",
    company_dir: str | None = None,
    company: str | None = None,
    field: str | None = None,
) -> dict[str, Any]:
    """Return a JSON-serializable JB Business Agent payload."""

    packet = build_jb_business_agent_packet_from_bundle(
        bundle,
        input_bundle_path=input_bundle_path,
        company_dir=company_dir,
        company=company,
        field=field,
    )
    return packet.to_dict()


def run_jb_business_rules(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    input_bundle_path: str | None = None,
) -> dict[str, Any]:
    """Load the canonical intake bundle and return a JB Business Agent payload."""

    path = Path(input_bundle_path) if input_bundle_path else infer_intake_bundle_path(
        company_dir=company_dir,
        field=field,
    )
    bundle = load_intake_bundle(path)
    return build_jb_business_agent_payload_from_bundle(
        bundle,
        input_bundle_path=str(path),
        company_dir=company_dir,
        company=company,
        field=field,
    )


__all__ = [
    "RULES_VERSION",
    "AUDITOR_STAGE",
    "AFFILIATE_REQUIRED_AGENT_KEYS",
    "AFFILIATE_SUPPORTING_AGENT_KEYS",
    "infer_intake_bundle_path",
    "load_intake_bundle",
    "build_law_policy_alignment",
    "build_financial_statistics_alignment",
    "build_group_strategy_alignment",
    "build_affiliate_category_fit",
    "build_affiliate_policy_precheck",
    "build_jb_business_agent_packet_from_bundle",
    "build_jb_business_agent_payload_from_bundle",
    "run_jb_business_rules",
]
