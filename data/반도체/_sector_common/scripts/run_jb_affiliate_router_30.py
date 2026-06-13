from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

# Script lives under data/<field>/_sector_common/scripts. Walk upward so
# it also works if copied to the old root scripts/ folder.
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
from jb_affiliate_router.runner import run_jb_affiliate_router  # type: ignore

AGENT = "jb_affiliate_router"
DEFAULT_UNIVERSE_NAME = "universe_30_semiconductor_20260514.csv"
AFFILIATES = ["전북은행", "광주은행", "JB우리캐피탈", "JB자산운용", "JB인베스트먼트", "JB금융지주"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _encode_u(text: str) -> str:
    return "".join(f"#U{ord(ch):04x}" if ord(ch) > 127 else ch for ch in str(text))


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(row) for row in csv.DictReader(f)]


def _find_universe_csv(field: str, universe_csv: str | None = None) -> Path:
    if universe_csv:
        p = Path(universe_csv)
        if not p.is_absolute():
            p = ROOT / p
        if not p.exists():
            raise FileNotFoundError(f"universe csv not found: {p}")
        return p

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
    raise FileNotFoundError(f"{DEFAULT_UNIVERSE_NAME} not found under data/")


def _find_company_root(slug: str, company: str, field: str) -> Path | None:
    """Prefer the user's existing data layout to avoid duplicate Korean/escaped trees."""
    data = ROOT / "data"
    encoded_company = _encode_u(company)
    encoded_field = _encode_u(field)

    # Most reliable: company.yaml under an existing company folder.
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

    # Fallbacks used after the local 0-step runner creates Korean folders.
    candidates = [
        ROOT / "data" / field / company,
        ROOT / "data" / encoded_field / encoded_company,
        ROOT / "data" / field / slug,
        ROOT / "data" / encoded_field / slug,
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _sector_out_dir(field: str, universe_csv: Path, layout: str) -> Path:
    if layout in {"existing", "escaped"}:
        try:
            p = universe_csv.parents[1] / AGENT
            p.mkdir(parents=True, exist_ok=True)
            return p
        except Exception:
            pass
    p = field_common_dir(AGENT, field=field, create=True)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(x) for x in value if str(x)]
    return [str(value)] if str(value).strip() else []


def _extract_ctx(payload: dict[str, Any]) -> dict[str, Any]:
    ctx = payload.get("jb_affiliate_routing_context")
    return ctx if isinstance(ctx, dict) else payload


def _md_summary(rows: list[dict[str, Any]], failures: list[dict[str, Any]], primary_counts: Counter[str], group_counts: Counter[str]) -> str:
    lines = [
        "# JB Affiliate Router 30 Universe Run Summary",
        "",
        f"- generated_at: {_now()}",
        f"- total_companies: {len(rows)}",
        f"- failed_companies: {len(failures)}",
        "- scope: 1. JB Affiliate Router only",
        "- core_files_changed: none under src/jb_affiliate_router",
        "- input: data/<field>/<company>/deal_role/deal_role_policy_context.json",
        "",
        "## Primary Affiliate Candidate Distribution",
        "",
    ]
    for affiliate, count in primary_counts.most_common():
        lines.append(f"- {affiliate}: {count}")
    lines.extend(["", "## Group Coordinator Distribution", ""])
    for affiliate, count in group_counts.most_common():
        lines.append(f"- {affiliate}: {count}")
    lines.extend([
        "",
        "## Company Results",
        "",
        "| company | company_dir | primary_role | primary_affiliates | secondary_affiliates | group_coordinators | joint_review_required |",
        "|---|---|---|---|---|---|---|",
    ])
    for row in rows:
        lines.append(
            f"| {row.get('company')} | {row.get('company_dir')} | {row.get('primary_role')} | "
            f"{row.get('primary_affiliates')} | {row.get('secondary_affiliates')} | {row.get('group_coordinators')} | {row.get('joint_review_required')} |"
        )
    if failures:
        lines.extend(["", "## Failures", ""])
        for item in failures:
            lines.append(f"- {item.get('company')} ({item.get('company_dir')}): {item.get('error')}")
    return "\n".join(lines) + "\n"


def run_universe(*, field: str, universe_csv: str | None, layout: str, dry_run: bool, compat_copy_to_jb_business: bool) -> dict[str, Any]:
    u_path = _find_universe_csv(field, universe_csv)
    universe = [row for row in _read_csv(u_path) if str(row.get("include_in_evaluation", "1")).strip() not in {"0", "false", "False"}]
    if len(universe) != 30:
        raise ValueError(f"expected 30 companies, got {len(universe)} from {u_path}")

    sector_dir = _sector_out_dir(field, u_path, layout)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    primary_counts: Counter[str] = Counter()
    group_counts: Counter[str] = Counter()

    for item in universe:
        company = str(item.get("company_name") or "").strip()
        slug = str(item.get("company_dir") or "").strip()
        root = _find_company_root(slug, company, field)
        if root is None:
            failures.append({"company": company, "company_dir": slug, "error": "company root not found"})
            continue

        deal_role_path = root / "deal_role" / "deal_role_policy_context.json"
        if not deal_role_path.exists():
            failures.append({"company": company, "company_dir": slug, "error": "missing deal_role_policy_context.json", "path": str(deal_role_path)})
            continue

        out_dir = root / AGENT
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            result = run_jb_affiliate_router(
                company_dir=slug,
                company=company,
                field=field,
                deal_role_json=str(deal_role_path),
                out_dir=str(out_dir),
                write_files=not dry_run,
                compat_copy_to_jb_business=False,
            )
            ctx = _extract_ctx(result)
            role_inputs = ctx.get("role_inputs") if isinstance(ctx.get("role_inputs"), dict) else {}
            primary_affiliates = _as_list(ctx.get("primary_affiliate_candidates"))
            secondary_affiliates = _as_list(ctx.get("secondary_affiliate_candidates"))
            group_coordinators = _as_list(ctx.get("group_coordinator_candidates"))

            for aff in primary_affiliates:
                primary_counts[aff] += 1
            for aff in group_coordinators:
                group_counts[aff] += 1

            json_path = out_dir / "jb_affiliate_routing_context.json"
            compat_path = ""
            if compat_copy_to_jb_business and not dry_run and json_path.exists():
                compat_dir = root / "jb_business"
                compat_dir.mkdir(parents=True, exist_ok=True)
                compat = compat_dir / "jb_affiliate_routing_context.json"
                shutil.copy2(json_path, compat)
                compat_path = str(compat)

            rows.append({
                "company": company,
                "company_dir": slug,
                "stock_code": item.get("stock_code", ""),
                "market": item.get("market", ""),
                "peer_group": item.get("peer_group", ""),
                "primary_role": role_inputs.get("primary_role"),
                "secondary_roles": ",".join(_as_list(role_inputs.get("secondary_roles"))),
                "primary_affiliates": ",".join(primary_affiliates),
                "secondary_affiliates": ",".join(secondary_affiliates),
                "group_coordinators": ",".join(group_coordinators),
                "monitor_only_affiliates": ",".join(_as_list(ctx.get("monitor_only_affiliates"))),
                "deferred_affiliates": ",".join(_as_list(ctx.get("deferred_affiliates"))),
                "joint_review_required": ctx.get("joint_review_required"),
                "router_policy_version": ctx.get("router_policy_version"),
                "json_path": str(json_path),
                "md_path": str(out_dir / "jb_affiliate_routing_context.md"),
                "compat_jb_business_copy": compat_path,
            })
        except Exception as exc:  # noqa: BLE001
            failures.append({"company": company, "company_dir": slug, "error": repr(exc), "path": str(deal_role_path)})

    summary = {
        "agent": "jb_affiliate_router",
        "scope": "1. JB Affiliate Router",
        "generated_at": _now(),
        "field": field,
        "universe_csv": str(u_path),
        "total_companies": len(universe),
        "success_count": len(rows),
        "failure_count": len(failures),
        "primary_affiliate_distribution": dict(primary_counts),
        "group_coordinator_distribution": dict(group_counts),
        "layout": layout,
        "dry_run": dry_run,
        "compat_copy_to_jb_business": compat_copy_to_jb_business,
        "core_jb_affiliate_router_files_changed": True,
        "rows": rows,
        "failures": failures,
    }

    if not dry_run:
        (sector_dir / "jb_affiliate_router_30_run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        _write_csv(
            sector_dir / "jb_affiliate_router_30_run_summary.csv",
            rows,
            [
                "company", "company_dir", "stock_code", "market", "peer_group", "primary_role", "secondary_roles",
                "primary_affiliates", "secondary_affiliates", "group_coordinators", "monitor_only_affiliates",
                "deferred_affiliates", "joint_review_required", "router_policy_version", "json_path", "md_path", "compat_jb_business_copy",
            ],
        )
        (sector_dir / "jb_affiliate_router_30_run_summary.md").write_text(
            _md_summary(rows, failures, primary_counts, group_counts), encoding="utf-8"
        )

    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 1-step JB Affiliate Router for 30-company semiconductor universe.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--universe-csv")
    parser.add_argument("--layout", choices=["existing", "canonical", "escaped"], default="existing")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--compat-copy-to-jb-business",
        action="store_true",
        help="Also copy each routing JSON to the same company's jb_business folder for downstream compatibility.",
    )
    args = parser.parse_args()
    result = run_universe(
        field=args.field,
        universe_csv=args.universe_csv,
        layout=args.layout,
        dry_run=args.dry_run,
        compat_copy_to_jb_business=args.compat_copy_to_jb_business,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["failure_count"] == 0 and result["success_count"] == 30 else 1


if __name__ == "__main__":
    raise SystemExit(main())
