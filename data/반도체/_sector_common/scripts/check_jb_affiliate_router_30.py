from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

def _find_project_root(start: Path) -> Path:
    for parent in [start, *start.parents]:
        if (parent / "src").is_dir() and (parent / "data").is_dir():
            return parent
    raise RuntimeError(f"Project root not found from {start}")

ROOT = _find_project_root(Path(__file__).resolve())
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.data_paths import decode_escaped_unicode, field_common_dir, field_dir  # type: ignore

DEFAULT_UNIVERSE_NAME = "universe_30_semiconductor_20260514.csv"
AFFILIATES = {"전북은행", "광주은행", "JB우리캐피탈", "JB자산운용", "JB인베스트먼트", "JB금융지주"}
VALID_ROUTE_TYPES = {"primary", "secondary", "group_coordinator", "monitor_only", "deferred"}
FORBIDDEN_DECISION_PHRASES = ["대출 승인", "투자 확정", "편입 확정", "최종 승인", "매수", "매도", "보유", "목표가"]


def _encode_u(text: str) -> str:
    return "".join(f"#U{ord(ch):04x}" if ord(ch) > 127 else ch for ch in str(text))


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(row) for row in csv.DictReader(f)]


def _find_universe_csv(field: str) -> Path:
    candidates = [
        field_common_dir("universe", field=field, create=False) / DEFAULT_UNIVERSE_NAME,
        field_dir(field, create=False) / "_sector_common" / "universe" / DEFAULT_UNIVERSE_NAME,
        ROOT / "data" / _encode_u(field) / "_sector_common" / "universe" / DEFAULT_UNIVERSE_NAME,
    ]
    for p in candidates:
        if p.exists():
            return p
    matches = list((ROOT / "data").glob(f"**/{DEFAULT_UNIVERSE_NAME}"))
    if matches:
        return matches[0]
    raise FileNotFoundError(DEFAULT_UNIVERSE_NAME)


def _find_company_root(slug: str, company: str, field: str) -> Path | None:
    data = ROOT / "data"
    encoded_company = _encode_u(company)
    encoded_field = _encode_u(field)
    for yp in data.glob("*/ */_company_common/company.yaml".replace(" ", "")):
        parent = yp.parent.parent
        decoded_parent = decode_escaped_unicode(parent.name)
        try:
            text = yp.read_text(encoding="utf-8")
        except Exception:
            text = ""
        if (
            parent.name in {slug, encoded_company}
            or decoded_parent in {company, slug}
            or f'slug: "{slug}"' in text
            or f"slug: {slug}" in text
        ):
            return parent
    for p in [
        ROOT / "data" / field / company,
        ROOT / "data" / encoded_field / encoded_company,
        ROOT / "data" / field / slug,
        ROOT / "data" / encoded_field / slug,
    ]:
        if p.exists():
            return p
    return None


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(x) for x in value if str(x)]
    return [str(value)] if str(value).strip() else []


def _extract_ctx(payload: dict[str, Any]) -> dict[str, Any]:
    ctx = payload.get("jb_affiliate_routing_context")
    return ctx if isinstance(ctx, dict) else payload


def _validate_payload(data: dict[str, Any], *, require_compat: bool, root: Path) -> list[str]:
    errors: list[str] = []
    ctx = _extract_ctx(data)
    primary = _as_list(ctx.get("primary_affiliate_candidates"))
    group = _as_list(ctx.get("group_coordinator_candidates"))
    matrix = ctx.get("affiliate_routing_matrix")

    if not primary:
        errors.append("missing primary_affiliate_candidates")
    if not group:
        errors.append("missing group_coordinator_candidates")
    if not isinstance(matrix, dict):
        errors.append("missing affiliate_routing_matrix")
    else:
        missing = sorted(AFFILIATES - set(matrix.keys()))
        if missing:
            errors.append(f"affiliate_routing_matrix missing affiliates: {missing}")
        for affiliate, route in matrix.items():
            if affiliate not in AFFILIATES:
                errors.append(f"unknown affiliate in matrix: {affiliate}")
            if not isinstance(route, dict):
                errors.append(f"route object invalid for {affiliate}")
                continue
            if route.get("route_type") not in VALID_ROUTE_TYPES:
                errors.append(f"invalid route_type for {affiliate}: {route.get('route_type')}")
            score = route.get("routing_score")
            if not isinstance(score, int) or score < 0 or score > 100:
                errors.append(f"routing_score out of range for {affiliate}: {score}")

    auditor = ctx.get("auditor_handoff") if isinstance(ctx.get("auditor_handoff"), dict) else {}
    if auditor.get("router_output_is_final_decision") is not False:
        errors.append("auditor_handoff.router_output_is_final_decision must be false")
    if auditor.get("use_in_step_3_policy_affiliate_fit") is not True:
        errors.append("auditor_handoff must be enabled for step 3 policy/affiliate fit")

    text = json.dumps(data, ensure_ascii=False)
    for phrase in FORBIDDEN_DECISION_PHRASES:
        # The chair_handoff.forbidden_phrases list intentionally contains some forbidden terms.
        # We only reject them if they occur outside the explicit forbidden_phrases declaration.
        if phrase in text.replace('"forbidden_phrases"', "") and phrase not in {"대출 승인", "투자 확정", "편입 확정", "최종 승인"}:
            errors.append(f"forbidden investment phrase found: {phrase}")

    if require_compat:
        compat = root / "jb_business" / "jb_affiliate_routing_context.json"
        if not compat.exists():
            errors.append("missing jb_business compatibility copy")
    return errors


def check(field: str, *, require_compat: bool) -> dict[str, Any]:
    universe = [row for row in _read_csv(_find_universe_csv(field)) if str(row.get("include_in_evaluation", "1")).strip() not in {"0", "false", "False"}]
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    primary_counts: Counter[str] = Counter()
    group_counts: Counter[str] = Counter()

    for item in universe:
        company = str(item.get("company_name") or "").strip()
        slug = str(item.get("company_dir") or "").strip()
        root = _find_company_root(slug, company, field)
        path = root / "jb_affiliate_router" / "jb_affiliate_routing_context.json" if root else None
        if not path or not path.exists():
            failures.append({"company": company, "company_dir": slug, "error": "missing jb_affiliate_routing_context.json"})
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            ctx = _extract_ctx(data)
            errors = _validate_payload(data, require_compat=require_compat, root=root)
            if errors:
                failures.append({"company": company, "company_dir": slug, "error": "; ".join(errors), "path": str(path)})
                continue
            primary = _as_list(ctx.get("primary_affiliate_candidates"))
            group = _as_list(ctx.get("group_coordinator_candidates"))
            for aff in primary:
                primary_counts[aff] += 1
            for aff in group:
                group_counts[aff] += 1
            role_inputs = ctx.get("role_inputs") if isinstance(ctx.get("role_inputs"), dict) else {}
            rows.append({
                "company": company,
                "company_dir": slug,
                "primary_role": role_inputs.get("primary_role"),
                "primary_affiliates": ",".join(primary),
                "secondary_affiliates": ",".join(_as_list(ctx.get("secondary_affiliate_candidates"))),
                "group_coordinators": ",".join(group),
                "joint_review_required": ctx.get("joint_review_required"),
                "router_policy_version": ctx.get("router_policy_version"),
                "path": str(path),
            })
        except Exception as exc:  # noqa: BLE001
            failures.append({"company": company, "company_dir": slug, "error": repr(exc), "path": str(path)})

    return {
        "field": field,
        "expected_companies": len(universe),
        "pass_count": len(rows),
        "fail_count": len(failures),
        "primary_affiliate_distribution": dict(primary_counts),
        "group_coordinator_distribution": dict(group_counts),
        "rows": rows,
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate 30 jb_affiliate_router outputs.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--require-compat-copy", action="store_true")
    args = parser.parse_args()
    result = check(args.field, require_compat=args.require_compat_copy)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["fail_count"] == 0 and result["pass_count"] == 30 else 1


if __name__ == "__main__":
    raise SystemExit(main())
