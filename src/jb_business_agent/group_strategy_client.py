from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    from common.data_paths import DATA_DIR, field_dir, normalize_field_name, safe_name, company_root as canonical_company_root
except Exception:  # pragma: no cover
    DATA_DIR = Path.cwd() / "data"

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        text = str(value or "").strip().replace("/", "_").replace("\\", "_")
        return text or default

    def field_dir(field: str | None = None, *, create: bool = True) -> Path:
        path = DATA_DIR / safe_name(normalize_field_name(field or "반도체"), "반도체")
        if create:
            path.mkdir(parents=True, exist_ok=True)
        return path

from .group_strategy_targets import (
    AFFILIATE_STRATEGIC_LINKAGE_MAP,
    GROUP_STRATEGY_TARGET_VERSION,
    build_group_strategy_target_reference,
    get_group_strategy_targets,
)
from .public_disclosure_extractor import (
    DEFAULT_MAX_DOCUMENT_LINKS,
    DEFAULT_MAX_SNIPPETS,
    DEFAULT_TIMEOUT_SECONDS as DEFAULT_DISCLOSURE_TIMEOUT_SECONDS,
    build_public_disclosure_extraction_payload,
    write_public_disclosure_extraction_markdown,
)

GROUP_STRATEGY_CLIENT_VERSION = "jb_group_strategy_client_v1.1_public_disclosure_text_extraction"
AGENT_NAME = "jb_business_group_strategy_client"
DISPLAY_NAME = "JB Business Group Strategy Client"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _str_list(value: Any) -> list[str]:
    out: list[str] = []
    for item in _as_list(value):
        text = str(item or "").strip()
        if text and text not in out:
            out.append(text)
    return out


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    raw = path.read_bytes()
    for enc in ("utf-8", "utf-8-sig", "cp949", "euc-kr"):
        try:
            return json.loads(raw.decode(enc))
        except Exception:
            continue
    return {}


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_markdown(path: Path, payload: Mapping[str, Any]) -> None:
    inner = _as_dict(payload.get("group_strategy_results"))
    summary = _as_dict(inner.get("strategic_alignment_summary"))
    holding = _as_dict(summary.get("JB금융지주"))
    lines = [
        "# JB Group Strategy Results",
        "",
        f"- client_version: {payload.get('client_version', '')}",
        f"- generated_at: {payload.get('generated_at', '')}",
        f"- status: {payload.get('status', '')}",
        f"- company_dir: {payload.get('company_dir', '')}",
        f"- company: {payload.get('company', '')}",
        f"- field: {payload.get('field', '')}",
        "",
        "## JB금융지주 전략성 매핑",
        f"- alignment_status: {holding.get('alignment_status', '')}",
        f"- group_strategy: {holding.get('group_strategy', '')}",
        f"- enterprise_finance_linkage: {holding.get('enterprise_finance_linkage', {})}",
        f"- investment_business_linkage: {holding.get('investment_business_linkage', {})}",
        "",
        "## Official source refs",
    ]
    for ref in _as_list(inner.get("source_refs")):
        data = _as_dict(ref)
        lines.append(f"- {data.get('reference_name')}: {data.get('official_url')}")

    extraction = _as_dict(inner.get("public_disclosure_text_extraction"))
    if extraction:
        lines.extend(
            [
                "",
                "## Public disclosure text extraction",
                f"- extraction_status: {extraction.get('status', '')}",
                f"- fetch_pages: {extraction.get('fetch_pages', False)}",
                f"- fetch_documents: {extraction.get('fetch_documents', False)}",
                f"- target_count: {extraction.get('target_count', 0)}",
                f"- snippet_target_count: {extraction.get('snippet_target_count', 0)}",
                f"- detail_source_ref_count: {len(_as_list(extraction.get('detail_source_refs')))}",
            ]
        )
        for item in _as_list(extraction.get("results")):
            data = _as_dict(item)
            if not data:
                continue
            lines.append(
                f"- {data.get('reference_name', '')}: "
                f"fetch_status={data.get('fetch_status', '')}, "
                f"extraction_level={data.get('extraction_level', '')}, "
                f"page_snippets={len(_as_list(data.get('page_snippets')))}, "
                f"document_links={len(_as_list(data.get('document_links')))}"
            )

    lines.extend(["", "## Data gaps / followups"])
    for gap in _str_list(inner.get("data_gaps")):
        lines.append(f"- {gap}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _company_root(company_dir: str, field: str) -> Path:
    try:
        return canonical_company_root(company_dir, field=field, create=True)
    except Exception:
        return field_dir(field, create=True) / safe_name(company_dir, company_dir or "company")


def _candidate_roots(company_dir: str, company: str, field: str) -> list[Path]:
    direct_roots = [
        _company_root(company_dir, field),
        field_dir(field, create=True) / safe_name(company, company or company_dir),
        # Legacy slug folder fallback.
        field_dir(field, create=False) / safe_name(company_dir, company_dir or company),
    ]
    # Some packaged datasets contain encoded Korean field/company directories.
    # Keep these as read-only fallback roots so the client can still summarize
    # existing artifacts without requiring a re-run.
    for pattern in (f"*/{safe_name(company_dir, company_dir or 'company')}", f"*/{safe_name(company, company or company_dir)}"):
        for candidate in DATA_DIR.glob(pattern):
            if candidate not in direct_roots:
                direct_roots.append(candidate)
    seen: set[str] = set()
    roots: list[Path] = []
    for root in direct_roots:
        key = str(root.resolve()) if root.exists() else str(root)
        if key not in seen:
            roots.append(root)
            seen.add(key)
    return roots


def _load_upstream(company_dir: str, company: str, field: str) -> dict[str, Any]:
    roots = _candidate_roots(company_dir, company, field)
    candidates = {
        "deal_role": [root / "deal_role" / "deal_role_policy_context.json" for root in roots],
        "jb_affiliate_router": [path for root in roots for path in (
            root / "jb_affiliate_router" / "jb_affiliate_routing_context.json",
            root / "jb_business" / "jb_affiliate_routing_context.json",
        )],
        "law_api_results": [root / "jb_business" / "law_api_results.json" for root in roots],
        "financial_statistics_results": [root / "jb_business" / "financial_statistics_results.json" for root in roots],
    }
    out: dict[str, Any] = {}
    paths: dict[str, str] = {}
    for key, path_list in candidates.items():
        for path in path_list:
            payload = _read_json(path)
            if payload:
                out[key] = payload
                paths[key] = str(path)
                break
        out.setdefault(key, {})
        paths.setdefault(key, "")
    out["_paths"] = paths
    return out


def _router_inner(router_payload: Mapping[str, Any]) -> dict[str, Any]:
    payload = _as_dict(router_payload)
    inner = payload.get("jb_affiliate_routing_context")
    return _as_dict(inner if isinstance(inner, dict) else payload)


def _deal_role_inner(deal_payload: Mapping[str, Any]) -> dict[str, Any]:
    payload = _as_dict(deal_payload)
    inner = payload.get("deal_role_policy_context")
    return _as_dict(inner if isinstance(inner, dict) else payload)


def _financial_inner(financial_payload: Mapping[str, Any]) -> dict[str, Any]:
    payload = _as_dict(financial_payload)
    inner = payload.get("financial_statistics_results")
    return _as_dict(inner if isinstance(inner, dict) else payload)


def _financial_holding_compact(financial_payload: Mapping[str, Any]) -> dict[str, Any]:
    inner = _financial_inner(financial_payload)
    for item in _as_list(inner.get("fetched_targets")):
        data = _as_dict(item)
        if data.get("affiliate") == "JB금융지주":
            return {
                "lookup_status": data.get("lookup_status"),
                "finance_cd_candidates": data.get("finance_cd_candidates", []),
                "sample_count": len(_as_list(data.get("statistics_samples"))),
                "source_ref_count": len(_as_list(data.get("source_refs"))),
                "covers_metrics": data.get("covers_metrics") or data.get("metrics") or [],
                "data_gaps": data.get("data_gaps", []),
            }
    return {}


def _law_compact(law_payload: Mapping[str, Any]) -> dict[str, Any]:
    root = _as_dict(law_payload)
    inner = _as_dict(root.get("law_api_results")) or root
    fetched = [
        _as_dict(item)
        for item in _as_list(inner.get("fetched_targets"))
        if _as_dict(item).get("affiliate") == "JB금융지주"
    ]
    manual = [
        _as_dict(item)
        for item in _as_list(inner.get("manual_reference_targets"))
        if _as_dict(item).get("affiliate") == "JB금융지주"
    ]
    return {
        "fetched_target_count": len(fetched),
        "manual_reference_target_count": len(manual),
        "fetched_reference_names": _str_list([item.get("reference_name") for item in fetched]),
        "manual_reference_names": _str_list([item.get("reference_name") for item in manual]),
        "law_api_source_ref_count": sum(len(_as_list(item.get("source_refs"))) for item in fetched),
    }


def _linkage_status(router_ctx: Mapping[str, Any], axis: str) -> dict[str, Any]:
    plan = _as_dict(AFFILIATE_STRATEGIC_LINKAGE_MAP.get(axis))
    affiliates = _str_list(plan.get("affiliates"))
    matrix = _as_dict(router_ctx.get("affiliate_routing_matrix"))
    mapped: list[dict[str, Any]] = []
    for affiliate in affiliates:
        route_info = _as_dict(matrix.get(affiliate))
        route_type = str(route_info.get("route_type") or "").strip()
        if not route_type:
            if affiliate in _str_list(router_ctx.get("primary_affiliate_candidates")):
                route_type = "primary"
            elif affiliate in _str_list(router_ctx.get("secondary_affiliate_candidates")):
                route_type = "secondary"
            elif affiliate in _str_list(router_ctx.get("group_coordinator_candidates")):
                route_type = "group_coordinator"
            elif affiliate in _str_list(router_ctx.get("deferred_affiliates")) or affiliate in _str_list(router_ctx.get("deferred_affiliate_candidates")):
                route_type = "deferred"
            else:
                route_type = "unrouted"
        mapped.append(
            {
                "affiliate": affiliate,
                "route_type": route_type,
                "matched_roles": _str_list(route_info.get("matched_roles")),
                "business_scope": route_info.get("business_scope", ""),
            }
        )
    active = [x for x in mapped if x.get("route_type") in {"primary", "secondary", "group_coordinator"}]
    status = "mapped_active" if active else "mapped_deferred_or_unrouted"
    if axis == "investment_business_linkage" and any(x.get("route_type") in {"deferred", "unrouted"} for x in mapped):
        status = "mapped_reference_available_specialist_summary_pending"
    return {
        "status": status,
        "connection": plan.get("connection", ""),
        "affiliates": mapped,
        "required_specialist_agents": plan.get("required_specialist_agents", []),
    }


def build_group_strategy_results(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    out_dir: str | None = None,
    write_files: bool = True,
    fetch_pages: bool = True,
    fetch_documents: bool = False,
    timeout: int = DEFAULT_DISCLOSURE_TIMEOUT_SECONDS,
    max_snippets: int = DEFAULT_MAX_SNIPPETS,
    max_document_links: int = DEFAULT_MAX_DOCUMENT_LINKS,
) -> dict[str, Any]:
    """Build and optionally persist group-strategy results."""

    field_value = normalize_field_name(field, "반도체")
    root = _company_root(company_dir, field_value)
    jb_dir = Path(out_dir) if out_dir else root / "jb_business"
    upstream = _load_upstream(company_dir, company, field_value)
    router_ctx = _router_inner(_as_dict(upstream.get("jb_affiliate_router")))
    deal_ctx = _deal_role_inner(_as_dict(upstream.get("deal_role")))
    financial_compact = _financial_holding_compact(_as_dict(upstream.get("financial_statistics_results")))
    law_compact = _law_compact(_as_dict(upstream.get("law_api_results")))

    targets = get_group_strategy_targets()
    source_refs = [target.to_source_ref() for target in targets]
    public_disclosure_text_extraction = build_public_disclosure_extraction_payload(
        targets,
        company_dir=company_dir,
        company=company,
        field=field_value,
        fetch_pages=fetch_pages,
        fetch_documents=fetch_documents,
        timeout=timeout,
        max_snippets=max_snippets,
        max_document_links=max_document_links,
    )
    public_disclosure_detail_source_refs = [
        _as_dict(ref)
        for ref in _as_list(public_disclosure_text_extraction.get("detail_source_refs"))
        if _as_dict(ref)
    ]
    enterprise = _linkage_status(router_ctx, "enterprise_finance_linkage")
    investment = _linkage_status(router_ctx, "investment_business_linkage")
    group = _linkage_status(router_ctx, "group_strategy_linkage")

    primary_role = str(deal_ctx.get("primary_role") or "").strip()
    business_tags = _str_list(deal_ctx.get("business_opportunity_tags"))
    data_gaps: list[str] = []
    followups: list[str] = []
    if investment.get("status") == "mapped_reference_available_specialist_summary_pending":
        followups.append(
            "투자사업 연결성은 JB금융그룹 공식 public disclosure source_ref와 계열사 기준으로 매핑 완료. 다만 최종 편입/전략투자 판단은 Liquidity/Risk/Customer Contract 등 Specialist summary가 들어온 뒤 Auditor가 검증한다."
        )
    if not financial_compact:
        data_gaps.append("JB금융지주 FISIS group capacity compact context가 없으면 계열사 취급 여력 판단을 보강해야 한다.")
    if not law_compact.get("fetched_target_count"):
        data_gaps.append("JB금융지주 법령/API fetched target이 없으면 그룹 전략성·내부통제 source authority를 보강해야 한다.")
    if public_disclosure_text_extraction.get("status") != "TEXT_SNIPPETS_AVAILABLE":
        data_gaps.append("JB금융그룹 공개문서 source_ref는 있으나 내부통제·위험관리 문장 단위 snippet 추출이 충분하지 않다.")
    for followup in _str_list(public_disclosure_text_extraction.get("required_followups")):
        if followup not in followups:
            followups.append(followup)

    result = {
        "agent": AGENT_NAME,
        "agent_display_name": DISPLAY_NAME,
        "client_version": GROUP_STRATEGY_CLIENT_VERSION,
        "target_version": GROUP_STRATEGY_TARGET_VERSION,
        "status": "GROUP_STRATEGY_PUBLIC_DISCLOSURE_TEXT_READY" if public_disclosure_text_extraction.get("status") == "TEXT_SNIPPETS_AVAILABLE" else "GROUP_STRATEGY_PUBLIC_DISCLOSURE_READY",
        "generated_at": _now(),
        "company_dir": company_dir,
        "company": company,
        "field": field_value,
        "collection_mode": "official_public_disclosure_reference_mapping_with_text_extraction",
        "upstream_files": upstream.get("_paths", {}),
        "group_strategy_results": {
            "target_reference": build_group_strategy_target_reference(),
            "collected_targets": [target.to_dict() for target in targets],
            "source_refs": source_refs,
            "public_disclosure_text_extraction": public_disclosure_text_extraction,
            "public_disclosure_detail_source_refs": public_disclosure_detail_source_refs,
            "strategic_alignment_summary": {
                "JB금융지주": {
                    "alignment_status": "source_ref_available",
                    "group_strategy": "반도체·딥테크 딜을 JB금융지주가 group_coordinator로 관제하고, 실행 계열사는 기업금융/설비금융/자산운용/전략투자 렌즈로 배분한다.",
                    "primary_role": primary_role,
                    "business_opportunity_tags": business_tags,
                    "jb_business_direction_match": {
                        "status": "mapped_to_contest_definition_and_public_disclosure_targets",
                        "definition": "JB 사업방향/공모전 정의 1:1 매칭: 딥테크 기업을 JB 계열사별 금융·투자 검토 후보로 라우팅하고, JB금융지주는 그룹 전략성·계열사 배분·그룹 리스크를 관제한다.",
                        "official_public_source_ref_count": len(source_refs),
                    },
                    "enterprise_finance_linkage": enterprise,
                    "investment_business_linkage": investment,
                    "group_coordination_linkage": group,
                    "law_internal_control_context": law_compact,
                    "fisis_group_capacity_context": financial_compact,
                    "source_refs": source_refs,
                    "public_disclosure_detail_source_refs": public_disclosure_detail_source_refs,
                    "public_disclosure_text_extraction_status": public_disclosure_text_extraction.get("status"),
                    "public_disclosure_snippet_target_count": public_disclosure_text_extraction.get("snippet_target_count", 0),
                    "data_gaps": data_gaps,
                    "followups": followups,
                }
            },
            "status_by_item": {
                "group_strategy": "collected_public_disclosure_reference_and_mapped",
                "enterprise_finance_linkage": enterprise.get("status"),
                "investment_business_linkage": investment.get("status"),
                "jb_business_direction_match": "collected_public_disclosure_reference_and_mapped",
                "internal_control_public_text_extraction": public_disclosure_text_extraction.get("status"),
            },
            "data_gaps": data_gaps,
            "followups": followups,
            "notes": [
                "이 결과는 공식 공개문서 source_ref와 기존 router/law/FISIS 산출물을 1:1 매핑하고, 가능한 경우 공개문서 본문 snippet까지 추출한 JB금융지주 그룹 전략성 context이다.",
                "투자사업 연결성은 source_ref와 계열사 기준은 수집·매핑되었지만, 최종 판단은 Liquidity/Risk/Customer Contract 등 Specialist summary가 들어온 뒤 Auditor가 검증한다.",
                "JB Business Agent는 최종 승인/조건부/유보/부결을 확정하지 않는다.",
            ],
        },
        "auditor_handoff": {
            "auditor_stage": "Step 3. Policy/Affiliate Fit",
            "final_decision_allowed": False,
            "usage": "JB금융지주의 그룹 전략성, 기업금융 연결성, 투자사업 연결성, 공모전 정의 1:1 매칭을 공식 public disclosure source_ref로 검증하는 보조자료",
        },
        "output_files": {},
    }

    if write_files:
        json_path = jb_dir / "group_strategy_results.json"
        md_path = jb_dir / "group_strategy_results.md"
        extraction_md_path = jb_dir / "group_public_disclosure_text_extraction.md"
        _write_json(json_path, result)
        _write_markdown(md_path, result)
        write_public_disclosure_extraction_markdown(extraction_md_path, public_disclosure_text_extraction)
        result["output_files"] = {
            "group_strategy_results_json": str(json_path),
            "group_strategy_results_md": str(md_path),
            "group_public_disclosure_text_extraction_md": str(extraction_md_path),
        }
        _write_json(json_path, result)
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build JB금융지주 group strategy public-disclosure alignment results")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--no-fetch-pages", action="store_true", help="Skip official page text extraction and keep source_ref-only mapping")
    parser.add_argument("--fetch-documents", action="store_true", help="Fetch linked public documents/PDFs when possible and extract snippets")
    parser.add_argument("--timeout", type=int, default=DEFAULT_DISCLOSURE_TIMEOUT_SECONDS)
    parser.add_argument("--max-snippets", type=int, default=DEFAULT_MAX_SNIPPETS)
    parser.add_argument("--max-document-links", type=int, default=DEFAULT_MAX_DOCUMENT_LINKS)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    payload = build_group_strategy_results(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        out_dir=args.out_dir,
        write_files=not args.no_write,
        fetch_pages=not args.no_fetch_pages,
        fetch_documents=args.fetch_documents,
        timeout=args.timeout,
        max_snippets=args.max_snippets,
        max_document_links=args.max_document_links,
    )
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("[JB Group Strategy Client] completed")
        for key, value in _as_dict(payload.get("output_files")).items():
            print(f"- {key}: {value}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = ["GROUP_STRATEGY_CLIENT_VERSION", "build_group_strategy_results", "main"]
