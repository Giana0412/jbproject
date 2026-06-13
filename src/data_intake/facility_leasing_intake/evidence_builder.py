# -*- coding: utf-8 -*-
from __future__ import annotations

"""Facility & Leasing DART-only evidence builder.

G2B/나라장터 가격·입찰 reference는 제외한다. 리스가능성은 DART 기반
CAPEX, 유형자산 세부주석, 리스주석, 장비 범용성 tag, 잔존가치 proxy,
설비자산 증가율 proxy와 30개 기업 내 상대 percentile로 저장한다.
"""

import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

try:
    from common.universe_targets import canonical_output_field_root
    from common.output_paths import rel_project_path
except Exception:  # pragma: no cover
    def canonical_output_field_root(field: str = "반도체", *, create: bool = True) -> Path:
        p = Path.cwd() / "data" / (field or "반도체")
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    def rel_project_path(path: Path) -> str:
        return str(path)

try:
    from .quality_check import (
        DEFAULT_FIELD,
        EQUIPMENT_TAG_KEYWORDS,
        OWNERSHIP_INSURANCE_KEYWORDS,
        PROPERTY_DETAIL_KEYWORDS,
        LEASE_DETAIL_KEYWORDS,
        _build_row,
        _capex_by_year,
        _contains_any,
        _detect_tags,
        _find_raw_files,
        _norm_text,
        _read_json,
        _year_quality,
    )
except Exception:  # pragma: no cover
    from data_intake.facility_leasing_intake.quality_check import (  # type: ignore
        DEFAULT_FIELD,
        EQUIPMENT_TAG_KEYWORDS,
        OWNERSHIP_INSURANCE_KEYWORDS,
        PROPERTY_DETAIL_KEYWORDS,
        LEASE_DETAIL_KEYWORDS,
        _build_row,
        _capex_by_year,
        _contains_any,
        _detect_tags,
        _find_raw_files,
        _norm_text,
        _read_json,
        _year_quality,
    )

AGENT_NAME = "facility_leasing"

METHODOLOGY_REFERENCES = [
    {
        "id": "SHARPE_NGUYEN_1995_LEASING_INCENTIVE",
        "title": "Sharpe & Nguyen (1995), Capital market imperfections and the incentive to lease",
        "why_used": "CAPEX execution, recent CAPEX growth and investment intensity are retained as evidence of external financing demand and equipment-finance need.",
    },
    {
        "id": "SMITH_WAKEMAN_1985_LEASE_POLICY",
        "title": "Smith & Wakeman (1985), Determinants of Corporate Leasing Policy",
        "why_used": "Lease-versus-purchase decisions depend on asset characteristics and contract incentives, so right-of-use assets, lease liabilities and lease terms are parsed separately.",
    },
    {
        "id": "EISFELDT_RAMPINI_2009_REPOSSESSION_DEBT_CAPACITY",
        "title": "Eisfeldt & Rampini (2009), Leasing, Ability to Repossess, and Debt Capacity",
        "why_used": "Recoverability, ownership, collateral, insurance and repossession-related signals are treated as core leasing evidence.",
    },
    {
        "id": "GAVAZZA_2011_REAL_ASSET_TRADING_FRICTIONS",
        "title": "Gavazza (2011), The Role of Trading Frictions in Real Asset Markets",
        "why_used": "Equipment generality and residual-value proxies are used as substitutes for secondary-market liquidity when market price references are unavailable.",
    },
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _short_excerpt(value: Any, max_len: int = 520) -> str:
    text = _norm_text(value)
    if len(text) <= max_len:
        return text
    return text[:max_len].rstrip() + " ..."


def _score_generality(tags: list[str]) -> int:
    score = 0
    weights = {
        "inspection_test_equipment": 20,
        "cleanroom_facility": 16,
        "packaging_equipment": 16,
        "utility_facility": 14,
        "generic_manufacturing_facility": 14,
        "semiconductor_equipment": 12,
        "high_specificity_process_equipment": -18,
    }
    for tag in set(tags):
        score += weights.get(tag, 0)
    return max(0, min(100, 35 + score))


def _score_growth(row: dict[str, Any]) -> int:
    recent = row.get("recent_capex_growth_rate_pct")
    overall = row.get("capex_growth_rate_pct")
    score = 45
    for value, weight in [(recent, 0.7), (overall, 0.3)]:
        try:
            v = float(value)
        except Exception:
            continue
        if v >= 100:
            score += int(35 * weight)
        elif v >= 30:
            score += int(25 * weight)
        elif v >= 0:
            score += int(12 * weight)
        elif v <= -50:
            score -= int(20 * weight)
        elif v < 0:
            score -= int(8 * weight)
    return max(0, min(100, score))


def _score_residual(raw: dict[str, Any], year_rows: list[dict[str, Any]], tags: list[str]) -> int:
    text = _norm_text(raw.get("property_asset_notes")) + " " + _norm_text(raw.get("facility_notes"))
    score = 50
    if any(r.get("property_asset_note_available") for r in year_rows):
        score += 20
    if _contains_any(text, ["기계장치", "건설중인자산", "장부금액", "취득"]):
        score += 12
    if _contains_any(text, ["처분"]):
        score += 6
    if _contains_any(text, ["손상차손"]):
        score -= 12
    if "high_specificity_process_equipment" in tags:
        score -= 10
    if any(t in tags for t in ["inspection_test_equipment", "cleanroom_facility", "packaging_equipment", "utility_facility"]):
        score += 8
    return max(0, min(100, score))


def _score_lease_structure(raw: dict[str, Any], year_rows: list[dict[str, Any]]) -> int:
    text = _norm_text(raw.get("lease_notes")) + " " + _norm_text(raw.get("lease_detail_notes"))
    hits = sum(1 for kw in LEASE_DETAIL_KEYWORDS if kw in text)
    score = 35 + min(45, hits * 7)
    if any(r.get("lease_note_available") for r in year_rows):
        score += 10
    if _contains_any(text, ["만기분석", "연장선택권", "해지선택권"]):
        score += 8
    return max(0, min(100, score))


def _score_ownership(raw: dict[str, Any], year_rows: list[dict[str, Any]]) -> int:
    text = _norm_text(raw.get("facility_notes")) + " " + _norm_text(raw.get("property_asset_notes")) + " " + _norm_text(raw.get("lease_notes"))
    hits = sum(1 for kw in OWNERSHIP_INSURANCE_KEYWORDS if kw in text)
    score = 35 + min(55, hits * 9)
    if any(r.get("ownership_or_insurance_signal") for r in year_rows):
        score += 10
    return max(0, min(100, score))


def _domain_label(score: float) -> tuple[str, float]:
    if score >= 78:
        return "positive", 0.35
    if score >= 62:
        return "neutral", 0.05
    if score >= 45:
        return "caution", -0.35
    return "insufficient", -0.2


def _percentiles(values: list[float]) -> list[float]:
    if not values:
        return []
    ordered = sorted(values)
    out = []
    for value in values:
        # average-rank style percentile, 0~100
        less = sum(1 for v in ordered if v < value)
        equal = sum(1 for v in ordered if v == value)
        out.append(round((less + 0.5 * equal) / len(values) * 100, 2))
    return out


def _build_prebundle(raw_path: Path) -> dict[str, Any]:
    raw = _read_json(raw_path)
    manifest = _read_json(raw_path.parent / "facility_leasing_intake_manifest.json")
    row, detail = _build_row(raw_path)
    year_rows = detail.get("year_quality") or []
    tags = sorted({tag for r in year_rows for tag in str(r.get("equipment_tags") or "").split("|") if tag})
    capex = _capex_by_year(raw)

    generality = _score_generality(tags)
    residual = _score_residual(raw, year_rows, tags)
    lease_structure = _score_lease_structure(raw, year_rows)
    growth = _score_growth(row)
    ownership = _score_ownership(raw, year_rows)
    rule_score = round(0.20 * growth + 0.25 * residual + 0.25 * lease_structure + 0.20 * generality + 0.10 * ownership, 2)

    data_gaps: list[str] = []
    if not row.get("capex_years"):
        data_gaps.append("CAPEX_EXECUTION_MISSING")
    if not row.get("facility_disclosure_years"):
        data_gaps.append("CAPEX_PLAN_DISCLOSURE_NOT_FOUND")
    if "PROPERTY_ASSET_DETAIL_WEAK" in str(row.get("issue_flags") or ""):
        data_gaps.append("PROPERTY_ASSET_DETAIL_WEAK")
    if "LEASE_DETAIL_WEAK" in str(row.get("issue_flags") or ""):
        data_gaps.append("LEASE_DETAIL_WEAK")
    if "NO_EQUIPMENT_TAGS" in str(row.get("issue_flags") or ""):
        data_gaps.append("EQUIPMENT_TAGS_MISSING")

    return {
        "raw_path": raw_path,
        "raw_json": rel_project_path(raw_path),
        "manifest_json": rel_project_path(raw_path.parent / "facility_leasing_intake_manifest.json"),
        "company_dir": manifest.get("company_dir", row.get("company_dir")),
        "company": manifest.get("company", row.get("company")),
        "stock_code": manifest.get("stock_code", row.get("stock_code")),
        "field": manifest.get("field", DEFAULT_FIELD),
        "quality_row": row,
        "year_rows": year_rows,
        "capex_by_year": capex,
        "scores": {
            "lease_recoverability_rule_score": rule_score,
            "equipment_generality_score": generality,
            "residual_value_proxy_score": residual,
            "lease_structure_score": lease_structure,
            "facility_asset_growth_score": growth,
            "ownership_or_insurance_score": ownership,
        },
        "equipment_generality_tags": tags,
        "data_gaps": data_gaps,
    }


def _year_evidence(pre: dict[str, Any]) -> list[dict[str, Any]]:
    raw = _read_json(pre["raw_path"])
    out = []
    for row in pre.get("year_rows") or []:
        y = str(row.get("year"))
        facility = (raw.get("facility_notes") or {}).get(y, "")
        prop = (raw.get("property_asset_notes") or {}).get(y, [])
        lease = (raw.get("lease_notes") or {}).get(y, "")
        lease_detail = (raw.get("lease_detail_notes") or {}).get(y, [])
        out.append({
            "year": y,
            "label": row.get("label"),
            "score": row.get("score"),
            "capex_amount": row.get("capex_amount"),
            "facility_disclosure_count": row.get("facility_disclosure_count"),
            "equipment_tags": [x for x in str(row.get("equipment_tags") or "").split("|") if x],
            "property_detail_signal": row.get("property_detail_signal"),
            "lease_detail_signal": row.get("lease_detail_signal"),
            "ownership_or_insurance_signal": row.get("ownership_or_insurance_signal"),
            "facility_excerpt": _short_excerpt(facility),
            "property_asset_excerpt": _short_excerpt(prop),
            "lease_excerpt": _short_excerpt(lease_detail or lease),
        })
    return out


def _key_findings(pre: dict[str, Any], percentile: float | None) -> list[str]:
    q = pre.get("quality_row") or {}
    s = pre.get("scores") or {}
    out = [
        f"DART 기반 Facility & Leasing evidence를 {q.get('years_total')}개년 기준으로 정제했습니다.",
        f"CAPEX 수집 연도: {q.get('capex_years') or '확인 제한'}, 최근 CAPEX 증가율: {q.get('recent_capex_growth_rate_pct')}%입니다.",
        f"유형자산·설비 세부 evidence 연도: {q.get('property_asset_note_years') or '확인 제한'}입니다.",
        f"리스 주석 evidence 연도: {q.get('lease_note_years') or '확인 제한'}입니다.",
        f"장비 범용성 tag: {', '.join(pre.get('equipment_generality_tags') or []) or '확인 제한'}입니다.",
        f"리스 회수가능성 rule score는 {s.get('lease_recoverability_rule_score')}/100입니다.",
    ]
    if percentile is not None:
        out.append(f"30개 기업 내 리스 회수가능성 percentile은 {percentile}입니다.")
    out.append("G2B 가격·입찰 reference는 파이프라인에서 제외하고 DART 기반 proxy로 제한했습니다.")
    return out


def _key_risks(pre: dict[str, Any]) -> list[str]:
    risks: list[str] = []
    gaps = set(pre.get("data_gaps") or [])
    if "CAPEX_PLAN_DISCLOSURE_NOT_FOUND" in gaps:
        risks.append("신규시설투자 등 직접적인 CAPEX 계획 공시가 확인되지 않아 투자목적·일정은 추가 확인이 필요합니다.")
    if "PROPERTY_ASSET_DETAIL_WEAK" in gaps:
        risks.append("유형자산 세부 주석 evidence가 약해 기계장치·건설중인자산·감가상각·손상 proxy의 신뢰도가 제한됩니다.")
    if "LEASE_DETAIL_WEAK" in gaps:
        risks.append("리스 세부 주석 evidence가 약해 사용권자산·리스부채·만기구조 확인이 제한됩니다.")
    if not risks:
        risks.append("명시적 중대 결함은 제한적이나 실제 리스 심사에는 장비 견적서·소유권·보험자료 확인이 필요합니다.")
    return risks


def _required_followups(pre: dict[str, Any]) -> list[str]:
    followups = [
        "장비 견적서, 장비명세서, 도입 일정, 공급업체 견적을 확인하세요.",
        "담보권 설정 가능성, 소유권 이전 조건, 보험 가입 여부를 확인하세요.",
        "유형자산 주석에서 기계장치·건설중인자산·감가상각누계액·손상차손·처분금액을 수동 대조하세요.",
        "리스 주석에서 사용권자산·리스부채·리스 만기·단기/소액리스 비용을 확인하세요.",
    ]
    if not (pre.get("quality_row") or {}).get("facility_disclosure_years"):
        followups.append("DART 수시공시의 신규시설투자등/유형자산취득/투자판단관련주요경영사항 후보를 수동 대조하세요.")
    return followups


def _bundle_md(bundle: dict[str, Any]) -> str:
    m = bundle.get("metric_snapshots") or {}
    lines = [
        f"# Facility & Leasing Evidence Bundle - {bundle.get('company')}",
        "",
        f"- company_dir: `{bundle.get('company_dir')}`",
        f"- stock_code: `{bundle.get('stock_code')}`",
        f"- domain_label: `{bundle.get('domain_label')}`",
        f"- domain_signal: `{bundle.get('domain_signal')}`",
        f"- lease_recoverability_rule_score: `{bundle.get('lease_recoverability_rule_score')}`",
        f"- lease_recoverability_percentile: `{bundle.get('lease_recoverability_percentile')}`",
        "- methodology_mode: `DART_ONLY_G2B_EXCLUDED`",
        "",
        "## Key findings",
    ]
    lines.extend([f"- {x}" for x in bundle.get("key_findings") or []])
    lines += ["", "## Key risks / follow-ups"]
    lines.extend([f"- {x}" for x in bundle.get("key_risks") or []])
    lines.extend([f"- Follow-up: {x}" for x in bundle.get("required_followups") or []])
    lines += [
        "",
        "## Metric snapshots",
        f"- equipment_generality_tags: `{m.get('equipment_generality_tags')}`",
        f"- equipment_generality_score: `{m.get('equipment_generality_score')}`",
        f"- residual_value_proxy_score: `{m.get('residual_value_proxy_score')}`",
        f"- lease_structure_score: `{m.get('lease_structure_score')}`",
        f"- facility_asset_growth_score: `{m.get('facility_asset_growth_score')}`",
        f"- ownership_or_insurance_score: `{m.get('ownership_or_insurance_score')}`",
        f"- capex_growth_rate_pct: `{m.get('capex_growth_rate_pct')}`",
        f"- recent_capex_growth_rate_pct: `{m.get('recent_capex_growth_rate_pct')}`",
        f"- capex_3y_average: `{m.get('capex_3y_average')}`",
        f"- capex_volatility_pct: `{m.get('capex_volatility_pct')}`",
        f"- capex_plan_years: `{m.get('capex_plan_years')}`",
        f"- external_price_reference_status: `{m.get('external_price_reference_status')}`",
        "",
        "## Year evidence summary",
        "| year | label | score | capex | disclosure_count | tags | property_detail | lease_detail | ownership/insurance |",
        "|---|---:|---:|---:|---:|---|---:|---:|---:|",
    ]
    for r in bundle.get("year_evidence") or []:
        lines.append(f"| {r.get('year')} | {r.get('label')} | {r.get('score')} | {r.get('capex_amount')} | {r.get('facility_disclosure_count')} | {','.join(r.get('equipment_tags') or [])} | {r.get('property_detail_signal')} | {r.get('lease_detail_signal')} | {r.get('ownership_or_insurance_signal')} |")
    lines += ["", "## Curated evidence excerpts"]
    for r in bundle.get("year_evidence") or []:
        lines.append(f"### {r.get('year')} - {r.get('label')} / {r.get('score')}")
        if r.get("facility_excerpt"):
            lines.append(f"- facility: {r.get('facility_excerpt')}")
        if r.get("property_asset_excerpt"):
            lines.append(f"- property_asset: {r.get('property_asset_excerpt')}")
        if r.get("lease_excerpt"):
            lines.append(f"- lease: {r.get('lease_excerpt')}")
    return "\n".join(lines) + "\n"


def _write_bundle(pre: dict[str, Any], percentile: float | None, out_root: Path) -> dict[str, Any]:
    score = float((pre.get("scores") or {}).get("lease_recoverability_rule_score") or 0)
    label, signal = _domain_label(score)
    q = pre.get("quality_row") or {}
    scores = pre.get("scores") or {}
    bundle = {
        "agent": AGENT_NAME,
        "status": "READY_WITH_DART_CURATED_EVIDENCE",
        "methodology_mode": "DART_ONLY_G2B_EXCLUDED",
        "created_at": _now(),
        "company_dir": pre.get("company_dir"),
        "company": pre.get("company"),
        "stock_code": pre.get("stock_code"),
        "field": pre.get("field"),
        "domain_label": label,
        "domain_signal": signal,
        "lease_recoverability_rule_score": score,
        "lease_recoverability_percentile": percentile,
        "methodology_references": METHODOLOGY_REFERENCES,
        "metric_snapshots": {
            "equipment_generality_tags": pre.get("equipment_generality_tags"),
            "equipment_generality_score": scores.get("equipment_generality_score"),
            "residual_value_proxy_score": scores.get("residual_value_proxy_score"),
            "lease_structure_score": scores.get("lease_structure_score"),
            "facility_asset_growth_score": scores.get("facility_asset_growth_score"),
            "ownership_or_insurance_score": scores.get("ownership_or_insurance_score"),
            "capex_growth_rate_pct": q.get("capex_growth_rate_pct"),
            "recent_capex_growth_rate_pct": q.get("recent_capex_growth_rate_pct"),
            "capex_3y_average": q.get("capex_3y_average"),
            "capex_volatility_pct": q.get("capex_volatility_pct"),
            "capex_plan_years": q.get("facility_disclosure_years"),
            "pass_years": q.get("pass_years"),
            "review_years": q.get("review_years"),
            "fail_years": q.get("fail_years"),
            "external_price_reference_status": "G2B_EXCLUDED_BY_DESIGN_DART_PROXY_USED",
        },
        "year_evidence": _year_evidence(pre),
        "key_findings": _key_findings(pre, percentile),
        "key_risks": _key_risks(pre),
        "required_followups": _required_followups(pre),
        "data_gaps": pre.get("data_gaps") or [],
        "source_refs": {
            "raw_json": pre.get("raw_json"),
            "manifest_json": pre.get("manifest_json"),
        },
    }
    out_dir = out_root / str(pre.get("company") or pre.get("company_dir")) / AGENT_NAME / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "facility_leasing_evidence_bundle.json"
    md_path = out_dir / "facility_leasing_evidence_bundle.md"
    bundle["output_files"] = {"bundle_json": rel_project_path(json_path), "bundle_md": rel_project_path(md_path)}
    json_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_bundle_md(bundle), encoding="utf-8")
    return bundle


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    cols = [
        "company_dir", "company", "stock_code", "domain_label", "domain_signal",
        "lease_recoverability_rule_score", "lease_recoverability_percentile",
        "equipment_generality_tags", "equipment_generality_score", "residual_value_proxy_score",
        "lease_structure_score", "facility_asset_growth_score", "ownership_or_insurance_score",
        "capex_growth_rate_pct", "recent_capex_growth_rate_pct", "capex_3y_average", "capex_volatility_pct",
        "capex_plan_years", "pass_years", "review_years", "fail_years",
        "external_price_reference_status", "data_gaps", "bundle_json", "bundle_md", "raw_json",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in cols})


def run_evidence_builder(field: str = DEFAULT_FIELD, only: str | None = None) -> dict[str, Any]:
    raw_files = _find_raw_files(field, only=only)
    print(f"[Facility & Leasing Evidence] field={field}")
    print(f"[Facility & Leasing Evidence] raw_files_found={len(raw_files)}")
    prebundles: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for p in raw_files:
        try:
            prebundles.append(_build_prebundle(p))
        except Exception as exc:
            errors.append({"raw_json": rel_project_path(p), "error": str(exc)})
            print(f"[EVIDENCE-ERROR] {p}: {exc}")
    percentiles = _percentiles([float(x.get("scores", {}).get("lease_recoverability_rule_score") or 0) for x in prebundles])
    out_root = canonical_output_field_root(field, create=True)
    rows: list[dict[str, Any]] = []
    for pre, pct in zip(prebundles, percentiles):
        bundle = _write_bundle(pre, pct, out_root)
        m = bundle.get("metric_snapshots") or {}
        row = {
            "company_dir": bundle.get("company_dir"),
            "company": bundle.get("company"),
            "stock_code": bundle.get("stock_code"),
            "domain_label": bundle.get("domain_label"),
            "domain_signal": bundle.get("domain_signal"),
            "lease_recoverability_rule_score": bundle.get("lease_recoverability_rule_score"),
            "lease_recoverability_percentile": bundle.get("lease_recoverability_percentile"),
            "equipment_generality_tags": "|".join(m.get("equipment_generality_tags") or []),
            "equipment_generality_score": m.get("equipment_generality_score"),
            "residual_value_proxy_score": m.get("residual_value_proxy_score"),
            "lease_structure_score": m.get("lease_structure_score"),
            "facility_asset_growth_score": m.get("facility_asset_growth_score"),
            "ownership_or_insurance_score": m.get("ownership_or_insurance_score"),
            "capex_growth_rate_pct": m.get("capex_growth_rate_pct"),
            "recent_capex_growth_rate_pct": m.get("recent_capex_growth_rate_pct"),
            "capex_3y_average": m.get("capex_3y_average"),
            "capex_volatility_pct": m.get("capex_volatility_pct"),
            "capex_plan_years": m.get("capex_plan_years"),
            "pass_years": m.get("pass_years"),
            "review_years": m.get("review_years"),
            "fail_years": m.get("fail_years"),
            "external_price_reference_status": m.get("external_price_reference_status"),
            "data_gaps": "|".join(bundle.get("data_gaps") or []),
            "bundle_json": bundle.get("output_files", {}).get("bundle_json"),
            "bundle_md": bundle.get("output_files", {}).get("bundle_md"),
            "raw_json": bundle.get("source_refs", {}).get("raw_json"),
        }
        rows.append(row)
        print(f"[EVIDENCE] {row.get('company')}: {row.get('domain_label')} score={row.get('lease_recoverability_rule_score')} percentile={row.get('lease_recoverability_percentile')}")

    out_dir = out_root / "_sector_common" / "facility_leasing"
    suffix = f"__only_{only}" if only else ""
    json_path = out_dir / f"facility_leasing_evidence_summary{suffix}.json"
    csv_path = out_dir / f"facility_leasing_evidence_summary{suffix}.csv"
    payload = {
        "agent": AGENT_NAME,
        "status": "FACILITY_LEASING_EVIDENCE_READY" if not errors else "FACILITY_LEASING_EVIDENCE_PARTIAL",
        "created_at": _now(),
        "field": field,
        "filter_only": only or "",
        "raw_files_found": len(raw_files),
        "row_count": len(rows),
        "error_count": len(errors),
        "methodology_mode": "DART_ONLY_G2B_EXCLUDED",
        "methodology_references": METHODOLOGY_REFERENCES,
        "label_counts": {label: sum(1 for r in rows if r.get("domain_label") == label) for label in ["positive", "neutral", "caution", "insufficient"]},
        "rows": rows,
        "errors": errors,
        "output_files": {"summary_json": rel_project_path(json_path), "summary_csv": rel_project_path(csv_path)},
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_csv(csv_path, rows)
    print("=" * 100)
    print(f"[Facility & Leasing Evidence] status={payload['status']} rows={len(rows)} errors={len(errors)}")
    print(f"[Facility & Leasing Evidence] summary={rel_project_path(json_path)}")
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Facility & Leasing DART-only curated evidence bundles.")
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--only", default=None)
    args = parser.parse_args(argv)
    run_evidence_builder(field=args.field, only=args.only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
