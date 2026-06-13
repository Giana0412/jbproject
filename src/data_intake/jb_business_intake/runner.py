from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Sequence

try:
    from common.data_paths import DATA_DIR, field_dir, normalize_field_name, safe_name, company_root as canonical_company_root
except Exception:  # pragma: no cover - fallback for isolated execution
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

try:
    from jb_business_agent.affiliate_policy import build_auditor_policy_payload
except Exception:  # pragma: no cover
    build_auditor_policy_payload = None  # type: ignore

try:
    from jb_business_agent.law_targets import build_auditor_law_target_payload
except Exception:  # pragma: no cover
    build_auditor_law_target_payload = None  # type: ignore

try:
    from jb_business_agent.financial_statistics_targets import build_auditor_financial_statistics_payload
except Exception:  # pragma: no cover
    build_auditor_financial_statistics_payload = None  # type: ignore

try:
    from jb_business_agent.group_strategy_targets import build_group_strategy_target_reference
except Exception:  # pragma: no cover
    build_group_strategy_target_reference = None  # type: ignore

AGENT_NAME = "jb_business"
INTAKE_NAME = "jb_business_intake"
DISPLAY_NAME = "JB Business Intake"
INTAKE_VERSION = "jb_business_intake_bundle_v1.6_group_risk_hint_paths"

DATA_OWNERSHIP = [
    "JB금융지주·전북은행·광주은행·JB우리캐피탈·JB자산운용·JB인베스트먼트의 계열사별 판단 기준",
    "0단계 deal_role과 1단계 jb_affiliate_router 산출물",
    "국가법령정보센터 법령·감독규정·내부통제 기준 조회 결과",
    "금융통계정보시스템/FISIS Open API 기반 은행권·여전업권·자산운용업권·금융지주 업권 여력 target 및 조회 결과",
    "JB금융지주 그룹 전략성·기업금융 연결성·투자사업 연결성 public disclosure source_ref 매핑 결과",
    "기존 Specialist Agent summary packet의 존재 여부와 compact summary",
]

SPECIALIST_AGENTS = [
    "finance",
    "credit_collateral",
    "facility_leasing",
    "customer_contract",
    "tech",
    "valuation",
    "market",
    "liquidity",
    "risk",
    "macro",
    "jb_business",
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _project_root() -> Path:
    return DATA_DIR.parent


def _escape_unicode_folder(value: Any) -> str:
    """Return zip-export fallback names such as '#Ubc18#Ub3c4#Uccb4'."""

    text = str(value or "")
    return "".join(f"#U{ord(ch):04x}" if ord(ch) > 127 else ch for ch in text)


def _canonical_company_root(company_dir: str, field: str) -> Path:
    """Return the canonical company display-name root.

    Canonical policy after path cleanup:
        data/<field>/<company_name>/...

    The CLI still uses ``company_dir`` as the stable slug, but all company-level
    artifacts are written under the Korean/display company folder so the 30-company
    universe does not split between ``nepes`` and ``네패스``.
    """

    try:
        return canonical_company_root(company_dir, field=field, create=True)
    except Exception:
        field_root = field_dir(field, create=True)
        return field_root / safe_name(company_dir, company_dir or "company")


def _legacy_company_roots(company_dir: str, company: str, field: str) -> list[Path]:
    """Return read-only fallback roots used by older agents or earlier patches."""

    field_root = field_dir(field, create=True)
    candidates = [
        _canonical_company_root(company_dir, field),
        field_root / safe_name(company, company or company_dir),
        # Legacy slug folder is read-only fallback only. New writes use the
        # display-name canonical root above.
        field_root / safe_name(company_dir, company_dir or company),
    ]
    escaped_field_root = DATA_DIR / _escape_unicode_folder(normalize_field_name(field, "반도체"))
    escaped_company = _escape_unicode_folder(safe_name(company, company or company_dir))
    candidates.extend(
        [
            escaped_field_root / safe_name(company_dir, company_dir or company),
            escaped_field_root / escaped_company,
        ]
    )
    # Some packaged zip exports contain encoded Korean directory names such as
    # ``data/#Ubc18#Ub3c4#Uccb4/nepes``.  Keep them as read-only fallbacks so a
    # fresh canonical output path can still reuse previously collected law/FISIS
    # artifacts without requiring the user to manually move files.
    for pattern in (
        f"*/{safe_name(company_dir, company_dir or 'company')}",
        f"*/{safe_name(company, company or company_dir)}",
        f"*/{_escape_unicode_folder(safe_name(company, company or company_dir))}",
    ):
        for candidate in DATA_DIR.glob(pattern):
            if candidate not in candidates:
                candidates.append(candidate)
    seen: set[str] = set()
    unique: list[Path] = []
    for path in candidates:
        key = str(path.resolve()) if path.exists() else str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        return data
    return {"_non_object_json": data}


def _load_first(candidates: Iterable[Path]) -> tuple[dict[str, Any], str, list[str]]:
    checked: list[str] = []
    for path in candidates:
        checked.append(str(path))
        if path.exists() and path.is_file():
            return _read_json(path), str(path), checked
    return {}, "", checked


def _deal_role_candidates(roots: list[Path]) -> list[Path]:
    return [root / "deal_role" / "deal_role_policy_context.json" for root in roots]


def _router_candidates(roots: list[Path]) -> list[Path]:
    candidates: list[Path] = []
    for root in roots:
        candidates.extend(
            [
                root / "jb_affiliate_router" / "jb_affiliate_routing_context.json",
                root / "jb_business" / "jb_affiliate_routing_context.json",
            ]
        )
    return candidates


def _law_api_candidates(roots: list[Path]) -> list[Path]:
    return [root / "jb_business" / "law_api_results.json" for root in roots]


def _financial_statistics_candidates(roots: list[Path]) -> list[Path]:
    return [root / "jb_business" / "financial_statistics_results.json" for root in roots]


def _group_strategy_candidates(roots: list[Path]) -> list[Path]:
    return [root / "jb_business" / "group_strategy_results.json" for root in roots]


def _build_internal_control_collection_status(
    law_payload: dict[str, Any],
    group_strategy_payload: dict[str, Any],
) -> dict[str, Any]:
    """Summarize collection status for internal-control/policy alignment.

    This separates four layers that were previously mixed together:
    1) law API search metadata,
    2) law detail/article snippet extraction,
    3) JB Group official public-document source refs,
    4) public-document page/PDF text extraction status.
    """

    law_inner = law_payload.get("law_api_results") if isinstance(law_payload, dict) else {}
    if not isinstance(law_inner, dict):
        law_inner = {}
    fetched = [item for item in _as_list(law_inner.get("fetched_targets")) if isinstance(item, dict)]
    law_source_ref_count = sum(len(_as_list(item.get("source_refs"))) for item in fetched)
    detail_summary = law_inner.get("detail_completion_summary") if isinstance(law_inner.get("detail_completion_summary"), dict) else {}

    group_inner = group_strategy_payload.get("group_strategy_results") if isinstance(group_strategy_payload, dict) else {}
    if not isinstance(group_inner, dict):
        group_inner = {}
    group_source_refs = [ref for ref in _as_list(group_inner.get("source_refs")) if isinstance(ref, dict)]
    extraction = group_inner.get("public_disclosure_text_extraction") if isinstance(group_inner.get("public_disclosure_text_extraction"), dict) else {}
    detail_source_refs = [ref for ref in _as_list(extraction.get("detail_source_refs")) if isinstance(ref, dict)]

    manual_targets = [item for item in _as_list(law_inner.get("manual_reference_targets")) if isinstance(item, dict)]
    internal_manual_targets = [
        item
        for item in manual_targets
        if item.get("affiliate") == "JB금융지주" or "내부통제" in str(item.get("reference_name") or item.get("article_hint") or "")
    ]

    detail_with_snippets = int(detail_summary.get("detail_with_snippets_count") or 0)
    public_snippet_targets = int(extraction.get("snippet_target_count") or 0)
    status = "1차 source_ref 연결 완료"
    if law_source_ref_count and group_source_refs and (detail_with_snippets or public_snippet_targets):
        status = "2차 본문 snippet 수집 일부 완료"
    if law_source_ref_count and group_source_refs and detail_with_snippets and public_snippet_targets:
        status = "2차 본문 snippet 수집 완료에 가까움"

    unresolved: list[str] = []
    if not detail_summary.get("detail_lookup_enabled"):
        unresolved.append("법령/API detail lookup이 비활성화되어 조문/본문 snippet 추출 상태를 확인하지 못했다.")
    elif not detail_with_snippets:
        unresolved.append("법령/API detail lookup은 수행됐지만 matching detail_snippets가 충분하지 않다.")
    if not extraction:
        unresolved.append("JB금융그룹 공개문서 본문 추출 payload가 group_strategy_results에 없다.")
    elif not public_snippet_targets:
        unresolved.append("JB금융그룹 공개문서 source_ref는 있으나 내부통제/위험관리 관련 문장 snippet이 충분하지 않다.")
    if internal_manual_targets and not (group_source_refs or detail_source_refs):
        unresolved.append("내부통제규정 및 그룹 위험관리 기준 target을 뒷받침하는 공개문서 source_ref가 부족하다.")

    return {
        "status": status,
        "scope": "내부통제 / 법령·감독규정·내부통제 기준과의 정합성",
        "law_api_source_ref_count": law_source_ref_count,
        "law_api_detail_completion_summary": detail_summary,
        "group_public_disclosure_source_ref_count": len(group_source_refs),
        "group_public_disclosure_detail_source_ref_count": len(detail_source_refs),
        "group_public_disclosure_text_extraction_status": extraction.get("status") if extraction else "missing",
        "group_public_disclosure_snippet_target_count": public_snippet_targets,
        "internal_control_manual_target_count": len(internal_manual_targets),
        "manual_reference_resolution": "public_disclosure_text_or_source_ref_backed" if (group_source_refs or detail_source_refs) else "manual_reference_only",
        "unresolved_items": unresolved,
        "required_followups": unresolved,
        "interpretation": "검색 성공, source_ref 연결, 본문 snippet 추출을 분리해 Auditor Step 3에 전달한다.",
    }


def _build_group_strategy_reference() -> dict[str, Any]:
    if build_group_strategy_target_reference is None:
        return {
            "payload_type": "group_strategy_target_reference",
            "group_strategy_target_version": "unavailable",
            "final_decision_allowed": False,
            "error": "jb_business_agent.group_strategy_targets를 import하지 못했습니다.",
        }
    return build_group_strategy_target_reference()


def _build_financial_statistics_reference(affiliates: list[str] | None = None) -> dict[str, Any]:
    if build_auditor_financial_statistics_payload is None:
        return {
            "payload_type": "financial_statistics_target_reference",
            "financial_statistics_target_version": "unavailable",
            "final_decision_allowed": False,
            "error": "jb_business_agent.financial_statistics_targets를 import하지 못했습니다.",
        }
    try:
        return build_auditor_financial_statistics_payload(affiliates=affiliates)
    except TypeError:
        return build_auditor_financial_statistics_payload(affiliates)  # type: ignore[misc]


def _write_financial_statistics_reference_markdown(path: Path, financial_statistics_reference: dict[str, Any]) -> None:
    lines = [
        "# JB Business Financial Statistics Reference",
        "",
        "이 문서는 금융통계정보시스템/FISIS Open API 기반 업권 여력 target 요약이다.",
        "최종 승인/조건부 승인/유보·보완요청/부결 판단을 수행하지 않는다.",
        "",
        "## API Lookup Targets",
    ]
    for target in _as_list(financial_statistics_reference.get("api_lookup_targets")):
        if not isinstance(target, dict):
            continue
        lines.append(f"- {target.get('affiliate')}: {target.get('business_lens')} / {target.get('api_target_type')}")
        metrics = [metric.get("metric_name_ko") for metric in _as_list(target.get("metrics")) if isinstance(metric, dict)]
        if metrics:
            lines.append("  - metrics: " + ", ".join([m for m in metrics if m]))
    lines.extend(["", "## Manual / Agent Output Linkage"])
    for target in _as_list(financial_statistics_reference.get("manual_reference_targets")):
        if not isinstance(target, dict):
            continue
        lines.append(f"- {target.get('affiliate')}: {target.get('collection_purpose')}")
        linked = target.get("linked_agent_outputs") or []
        if linked:
            lines.append("  - linked_agent_outputs: " + ", ".join([str(x) for x in linked]))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _compact_agent_summary(payload: dict[str, Any]) -> dict[str, Any]:
    if not payload:
        return {"present": False}

    company_value = payload.get("company")
    if isinstance(company_value, dict):
        company_obj = {"name": company_value.get("name") or company_value.get("company") or ""}
    else:
        company_obj = {"name": company_value or payload.get("company_name") or ""}

    summary = payload.get("summary") or payload.get("executive_summary") or ""
    if not isinstance(summary, str):
        summary = json.dumps(summary, ensure_ascii=False)[:1000]

    compact = {
        "present": True,
        "agent": payload.get("agent") or payload.get("intake"),
        "agent_display_name": payload.get("agent_display_name") or payload.get("display_name") or payload.get("intake"),
        "status": payload.get("status") or payload.get("domain_status"),
        "company": company_obj,
        "summary": summary[:1200],
        "domain_label": payload.get("domain_label"),
        "domain_signal": payload.get("domain_signal"),
        "key_findings": _as_list(payload.get("key_findings"))[:8],
        "key_risks": _as_list(payload.get("key_risks"))[:8],
        "condition_candidates": _as_list(payload.get("condition_candidates"))[:8],
        "required_followups": _as_list(payload.get("required_followups"))[:8],
        "data_gaps": _as_list(payload.get("data_gaps"))[:8],
        "dma_inputs": payload.get("dma_inputs") if isinstance(payload.get("dma_inputs"), dict) else {},
        "intake_evidence": {
            "intake": payload.get("intake"),
            "intake_version": payload.get("intake_version"),
            "created_at": payload.get("created_at"),
            "output_files": payload.get("output_files") if isinstance(payload.get("output_files"), dict) else {},
        },
    }
    return compact


def _specialist_intake_file_candidates(root: Path, agent: str) -> list[Path]:
    """Return latest Intake-level evidence paths for Specialist Agent hints.

    The legacy JB Business Intake originally scanned mostly Agent packet JSONs.
    In the latest pipeline, however, this stage is often executed right after
    the 11 Intake stages and before the Specialist Agent LLM stages.  Therefore
    ``finance: missing`` could be shown even when
    ``finance/intake/finance_intake_manifest.json`` exists.  These paths let JB
    Business Intake treat an Intake manifest/source map/bundle as valid upstream
    evidence without inventing any agent judgment.
    """

    mapping: dict[str, list[Path]] = {
        "finance": [
            root / "finance" / "intake" / "finance_intake_manifest.json",
            root / "finance" / "finance_intake_manifest.json",
            root / "finance" / "intake" / "finance_source_map.json",
        ],
        "credit_collateral": [
            root / "credit_collateral" / "intake" / "credit_collateral_intake_manifest.json",
            root / "credit_collateral" / "intake" / "credit_collateral_source_map.json",
            root / "credit_collateral" / "intake" / "credit_collateral_raw.json",
        ],
        "facility_leasing": [
            root / "facility_leasing" / "intake" / "facility_leasing_intake_manifest.json",
            root / "facility_leasing" / "intake" / "facility_leasing_source_map.json",
            root / "facility_leasing" / "intake" / "facility_leasing_raw.json",
        ],
        "customer_contract": [
            root / "customer_contract" / "intake" / "customer_contract_intake_manifest.json",
            root / "customer_contract" / "intake" / "customer_contract_source_map.json",
            root / "customer_contract" / "intake" / "customer_contract_normalized.json",
        ],
        "tech": [
            root / "tech" / "intake" / "tech_intake_manifest.json",
            root / "tech" / "intake" / "tech_source_map.json",
            root / "tech" / "intake" / "tech_intake_bundle.json",
        ],
        "valuation": [
            root / "valuation" / "intake" / "valuation_intake_manifest.json",
            root / "valuation" / "intake" / "valuation_source_map.json",
            root / "valuation" / "intake" / "valuation_fair_value_range.json",
        ],
        "market": [
            root / "market" / "intake" / "market_intake_manifest.json",
            root / "market" / "intake" / "market_source_map.json",
            root / "market" / "intake" / "market_intake_bundle.json",
        ],
        "liquidity": [
            root / "liquidity" / "intake" / "liquidity_intake_manifest.json",
            root / "liquidity" / "intake" / "liquidity_source_map.json",
            root / "liquidity" / "intake" / "liquidity_raw.json",
        ],
        "risk": [
            root / "risk" / "intake" / "risk_intake_manifest.json",
            root / "risk" / "intake" / "risk_source_map.json",
            root / "risk" / "intake" / "risk_intake_bundle.json",
        ],
        "macro": [
            root / "macro" / "intake" / "macro_intake_manifest.json",
            root / "macro" / "intake" / "macro_source_map.json",
            root / "macro" / "intake" / "macro_intake_bundle.json",
        ],
        "jb_business": [
            root / "jb_business" / "intake" / "jb_business_intake_manifest.json",
            root / "jb_business" / "intake" / "jb_business_intake_bundle.json",
            root / "jb_business" / "jb_business_agent_packet.json",
        ],
    }
    return mapping.get(agent, [])


def _agent_file_candidates(
    roots: list[Path],
    *,
    agent: str,
    company_dir: str,
    company: str,
) -> list[Path]:
    names = [
        f"{company_dir}_{agent}_agent_packet.json",
        f"{company}_{agent}_agent_packet.json",
        f"{company_dir}_{agent}_packet.json",
        f"{company}_{agent}_packet.json",
        f"{company_dir}_dashboard_payload.json",
        f"{company}_dashboard_payload.json",
        f"{agent}_agent_packet.json",
        f"{agent}_packet.json",
        "dashboard_payload.json",
    ]

    candidates: list[Path] = []
    for root in roots:
        # Latest pipeline: recognize Intake manifests/bundles first, because JB
        # Business Intake is normally run before the Specialist Agent LLM packets.
        candidates.extend(_specialist_intake_file_candidates(root, agent))

        agent_dir = root / agent
        for name in names:
            candidates.append(agent_dir / name)

        if agent_dir.exists():
            candidates.extend(sorted(agent_dir.glob("*_agent_packet.json")))
            candidates.extend(sorted(agent_dir.glob("*_packet.json")))
            candidates.extend(sorted(agent_dir.glob("*dashboard_payload.json")))
            candidates.extend(sorted(agent_dir.glob("*.json")))

    # Do not treat router/law/reference files as the JB Business specialist
    # packet, but allow jb_business/intake manifest/bundle as current-stage
    # evidence when it already exists from a previous run.
    if agent == "jb_business":
        blocked = {
            "jb_affiliate_routing_context.json",
            "law_api_results.json",
            "financial_statistics_results.json",
            "group_strategy_results.json",
        }
        candidates = [p for p in candidates if p.name not in blocked]

    seen: set[str] = set()
    unique: list[Path] = []
    for path in candidates:
        key = str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _build_agent_summary_hints(roots: list[Path], company_dir: str, company: str) -> dict[str, Any]:
    hints: dict[str, Any] = {}
    for agent in SPECIALIST_AGENTS:
        payload, path, checked = _load_first(
            _agent_file_candidates(roots, agent=agent, company_dir=company_dir, company=company)
        )
        hints[agent] = {
            "found": bool(path),
            "path": path,
            "checked_count": len(checked),
            "compact_summary": _compact_agent_summary(payload) if path else {"present": False},
        }
    return hints


def _build_policy_reference(affiliates: list[str] | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    if build_auditor_policy_payload is None:
        policy_payload = {
            "payload_type": "affiliate_policy_precheck_reference",
            "is_final_decision": False,
            "error": "jb_business_agent.affiliate_policy를 import하지 못했습니다.",
        }
    else:
        try:
            policy_payload = build_auditor_policy_payload(affiliates=affiliates)
        except TypeError:
            policy_payload = build_auditor_policy_payload(affiliates)  # type: ignore[misc]

    if build_auditor_law_target_payload is None:
        law_payload = {
            "law_target_version": "unavailable",
            "final_decision_allowed": False,
            "error": "jb_business_agent.law_targets를 import하지 못했습니다.",
        }
    else:
        try:
            law_payload = build_auditor_law_target_payload(affiliates=affiliates)
        except TypeError:
            law_payload = build_auditor_law_target_payload(affiliates)  # type: ignore[misc]

    return policy_payload, law_payload


def _extract_router_affiliates(router_payload: dict[str, Any]) -> list[str]:
    ctx = router_payload.get("jb_affiliate_routing_context", router_payload)
    names: list[str] = []
    for key in [
        "primary_affiliate_candidates",
        "secondary_affiliate_candidates",
        "group_coordinator_candidates",
    ]:
        for item in _as_list(ctx.get(key)):
            if isinstance(item, str) and item not in names:
                names.append(item)

    matrix = ctx.get("affiliate_routing_matrix")
    if isinstance(matrix, dict):
        for name in matrix.keys():
            if isinstance(name, str) and name not in names:
                names.append(name)
    return names


def _write_markdown(path: Path, bundle: dict[str, Any]) -> None:
    readiness = bundle.get("intake_readiness", {})
    agents = bundle.get("agent_summary_file_hints", {})
    lines = [
        "# JB Business Intake Bundle",
        "",
        f"- status: {bundle.get('status')}",
        f"- company_dir: {bundle.get('company_dir')}",
        f"- company: {bundle.get('company')}",
        f"- field: {bundle.get('field')}",
        f"- created_at: {bundle.get('created_at')}",
        "",
        "## Upstream Readiness",
    ]
    for key, value in readiness.items():
        lines.append(f"- {key}: {value}")

    lines.extend(["", "## Located Upstream Files"])
    for key, path_value in (bundle.get("upstream_files") or {}).items():
        lines.append(f"- {key}: {path_value or 'NOT_FOUND'}")

    lines.extend(["", "## Specialist Agent Hints"])
    for agent, info in agents.items():
        found = info.get("found")
        lines.append(f"- {agent}: {'found' if found else 'missing'}")

    internal_status = bundle.get("internal_control_collection_status") or {}
    if isinstance(internal_status, dict):
        lines.extend(
            [
                "",
                "## Internal Control / Law Detail Collection Status",
                f"- status: {internal_status.get('status', '')}",
                f"- law_api_source_ref_count: {internal_status.get('law_api_source_ref_count', 0)}",
                f"- group_public_disclosure_source_ref_count: {internal_status.get('group_public_disclosure_source_ref_count', 0)}",
                f"- group_public_disclosure_snippet_target_count: {internal_status.get('group_public_disclosure_snippet_target_count', 0)}",
                f"- manual_reference_resolution: {internal_status.get('manual_reference_resolution', '')}",
            ]
        )
        for item in _as_list(internal_status.get("unresolved_items")):
            lines.append(f"- unresolved: {item}")

    lines.extend(
        [
            "",
            "## Responsibility Boundary",
            "- 이 Intake는 최종 승인/조건부 승인/유보·보완요청/부결을 판단하지 않는다.",
            "- 이 Intake는 계열사별 candidate label을 생성하지 않는다.",
            "- JB Business Agent가 preliminary candidate opinion을 생성한다.",
            "- 최종 판단은 Auditor Step 3~4와 Chair가 수행한다.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_policy_reference_markdown(path: Path, policy_payload: dict[str, Any], law_payload: dict[str, Any]) -> None:
    lines = [
        "# JB Business Policy Reference",
        "",
        "이 문서는 JB Business Agent와 Auditor Step 3에서 참고할 정책 기준 요약이다.",
        "최종 판단을 수행하지 않는다.",
        "",
        "## Candidate Labels",
    ]
    labels = policy_payload.get("candidate_labels") if isinstance(policy_payload, dict) else {}
    if isinstance(labels, dict):
        for key, value in labels.items():
            lines.append(f"- {key}: {value}")

    lines.extend(["", "## Law API Targets"])
    for target in _as_list(law_payload.get("api_lookup_targets") if isinstance(law_payload, dict) else []):
        if not isinstance(target, dict):
            continue
        lines.append(
            f"- {target.get('affiliate')}: {target.get('reference_name')} "
            f"({target.get('api_target')}, expected={target.get('expected_law_name') or '-'})"
        )

    lines.extend(["", "## Manual/Internal Targets"])
    for target in _as_list(law_payload.get("manual_reference_targets") if isinstance(law_payload, dict) else []):
        if not isinstance(target, dict):
            continue
        lines.append(f"- {target.get('affiliate')}: {target.get('reference_name')}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_jb_business_intake(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    out_dir: str | None = None,
    include_agent_summaries: bool = True,
    **_: Any,
) -> dict[str, Any]:
    """Build the JB Business Agent input bundle.

    This intake does not make judgments. It only gathers upstream contexts for
    ``jb_business_agent``:

    - 0단계 deal_role policy context
    - 1단계 JB affiliate routing context
    - law_api_results generated by jb_business_agent.law_api_client
    - affiliate policy and law target reference payloads
    - compact hints for existing Specialist Agent packets

    Output is always written under ``data/<field>/<company_name>/jb_business`` while company_dir remains the stable slug in JSON metadata.
    unless ``out_dir`` is explicitly supplied.
    """

    canonical_root = _canonical_company_root(company_dir, field)
    canonical_root.mkdir(parents=True, exist_ok=True)
    roots = _legacy_company_roots(company_dir, company, field)

    output_dir = Path(out_dir) if out_dir else canonical_root / AGENT_NAME / "intake"
    output_dir.mkdir(parents=True, exist_ok=True)

    deal_role_payload, deal_role_path, deal_role_checked = _load_first(_deal_role_candidates(roots))
    router_payload, router_path, router_checked = _load_first(_router_candidates(roots))
    law_payload, law_path, law_checked = _load_first(_law_api_candidates(roots))
    financial_statistics_payload, financial_statistics_path, financial_statistics_checked = _load_first(_financial_statistics_candidates(roots))
    group_strategy_payload, group_strategy_path, group_strategy_checked = _load_first(_group_strategy_candidates(roots))

    routed_affiliates = _extract_router_affiliates(router_payload)
    policy_reference, law_target_reference = _build_policy_reference(routed_affiliates or None)
    financial_statistics_reference = _build_financial_statistics_reference(routed_affiliates or None)
    group_strategy_reference = _build_group_strategy_reference()
    internal_control_collection_status = _build_internal_control_collection_status(law_payload, group_strategy_payload)
    agent_hints = _build_agent_summary_hints(roots, company_dir, company) if include_agent_summaries else {}

    readiness = {
        "deal_role_found": bool(deal_role_path),
        "jb_affiliate_router_found": bool(router_path),
        "law_api_results_found": bool(law_path),
        "financial_statistics_results_found": bool(financial_statistics_path),
        "group_strategy_results_found": bool(group_strategy_path),
        "internal_control_collection_status_loaded": bool(internal_control_collection_status),
        "internal_control_public_text_or_detail_available": bool(
            internal_control_collection_status.get("law_api_detail_completion_summary", {}).get("detail_with_snippets_count")
            or internal_control_collection_status.get("group_public_disclosure_snippet_target_count")
        ),
        "affiliate_policy_reference_loaded": "error" not in policy_reference,
        "law_target_reference_loaded": "error" not in law_target_reference,
        "financial_statistics_target_reference_loaded": "error" not in financial_statistics_reference,
        "group_strategy_target_reference_loaded": "error" not in group_strategy_reference,
    }
    status = "BUNDLE_READY" if all(readiness[k] for k in ["deal_role_found", "jb_affiliate_router_found", "law_api_results_found", "financial_statistics_results_found", "group_strategy_results_found"]) else "PARTIAL_BUNDLE"

    bundle_path = output_dir / "jb_business_intake_bundle.json"
    bundle_md_path = output_dir / "jb_business_intake_bundle.md"
    manifest_path = output_dir / "jb_business_intake_manifest.json"
    policy_md_path = output_dir / "jb_business_policy_reference.md"
    financial_statistics_md_path = output_dir / "jb_business_financial_statistics_reference.md"

    bundle: dict[str, Any] = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "intake_version": INTAKE_VERSION,
        "status": status,
        "created_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": normalize_field_name(field, "반도체"),
        "canonical_company_root": str(canonical_root),
        "read_fallback_company_roots": [str(p) for p in roots],
        "data_ownership": DATA_OWNERSHIP,
        "collection_mode": "bundle_existing_outputs",
        "responsibility_boundary": {
            "intake_makes_final_decision": False,
            "intake_generates_candidate_label": False,
            "jb_business_agent_generates_preliminary_affiliate_opinion": True,
            "auditor_final_decision_owner": True,
            "chair_final_report_owner": True,
        },
        "intake_readiness": readiness,
        "upstream_files": {
            "deal_role_policy_context_json": deal_role_path,
            "jb_affiliate_routing_context_json": router_path,
            "law_api_results_json": law_path,
            "financial_statistics_results_json": financial_statistics_path,
            "group_strategy_results_json": group_strategy_path,
        },
        "checked_paths": {
            "deal_role": deal_role_checked,
            "jb_affiliate_router": router_checked,
            "law_api_results": law_checked,
            "financial_statistics_results": financial_statistics_checked,
            "group_strategy_results": group_strategy_checked,
        },
        "deal_role_context": deal_role_payload,
        "jb_affiliate_routing_context": router_payload,
        "law_api_results": law_payload,
        "financial_statistics_results": financial_statistics_payload,
        "group_strategy_results": group_strategy_payload,
        "internal_control_collection_status": internal_control_collection_status,
        "affiliate_policy_reference": policy_reference,
        "law_target_reference": law_target_reference,
        "financial_statistics_target_reference": financial_statistics_reference,
        "group_strategy_target_reference": group_strategy_reference,
        "industry_capacity_data_plan": financial_statistics_reference.get("query_plan") if isinstance(financial_statistics_reference, dict) else [],
        "agent_summary_file_hints": agent_hints,
        "next_agent_instruction": (
            "JB Business Agent는 이 bundle을 읽어 계열사별 preliminary candidate opinion을 생성한다. "
            "단, 최종 승인/조건부 승인/유보·보완요청/부결은 확정하지 않는다. "
            "Auditor Step 3 Policy/Affiliate Fit에서 policy_precheck와 법령 source_refs를 검증한다."
        ),
        "auditor_handoff": {
            "auditor_stage": "Step 3. Policy/Affiliate Fit",
            "final_decision_allowed": False,
            "use_bundle_for": [
                "deal_role과 계열사 라우팅 정합성 확인",
                "법령/API source_refs 존재 여부 확인",
                "법령/API detail_snippets와 JB금융그룹 공개문서 snippet 추출 여부 확인",
                "내부통제규정·그룹 위험관리 기준 target이 manual_reference_only인지 공개문서 source_ref로 보강됐는지 확인",
                "계열사별 후보 의견 생성을 위한 정책 기준 확인",
                "다른 Specialist Agent summary 존재 여부 확인",
            ],
        },
        "output_files": {
            "intake_bundle_json": str(bundle_path),
            "intake_bundle_md": str(bundle_md_path),
            "manifest_json": str(manifest_path),
            "policy_reference_md": str(policy_md_path),
            "financial_statistics_reference_md": str(financial_statistics_md_path),
            "group_strategy_results_json": group_strategy_path,
        },
    }

    manifest = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "intake_version": INTAKE_VERSION,
        "status": status,
        "created_at": bundle["created_at"],
        "company_dir": company_dir,
        "company": company,
        "field": bundle["field"],
        "canonical_company_root": str(canonical_root),
        "intake_readiness": readiness,
        "upstream_files": bundle["upstream_files"],
        "output_files": bundle["output_files"],
    }

    bundle_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(bundle_md_path, bundle)
    _write_policy_reference_markdown(policy_md_path, policy_reference, law_target_reference)
    _write_financial_statistics_reference_markdown(financial_statistics_md_path, financial_statistics_reference)

    return bundle


def run_intake(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    **kwargs: Any,
) -> dict[str, Any]:
    return run_jb_business_intake(company_dir=company_dir, company=company, field=field, **kwargs)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build JB Business Agent intake bundle.")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--out-dir", help="Optional explicit output directory")
    parser.add_argument("--no-agent-summaries", action="store_true", help="Do not scan Specialist Agent outputs")
    parser.add_argument("--json", action="store_true", help="Print full JSON bundle")
    args = parser.parse_args(argv)

    bundle = run_jb_business_intake(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        out_dir=args.out_dir,
        include_agent_summaries=not args.no_agent_summaries,
    )

    if args.json:
        print(json.dumps(bundle, ensure_ascii=False, indent=2))
    else:
        files = bundle.get("output_files", {})
        print(f"[Data Intake] {DISPLAY_NAME} status={bundle.get('status')}")
        print(f"[Data Intake] bundle saved: {files.get('intake_bundle_json')}")
        print(f"[Data Intake] manifest saved: {files.get('manifest_json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
