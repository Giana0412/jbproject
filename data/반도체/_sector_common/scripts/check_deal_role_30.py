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
FORBIDDEN_OUTPUT_KEYS = {
    "research_basis", "source_catalog", "active_source_basis", "required_evidence", "missing_evidence",
    "evidence_to_collect", "commercial_evidence", "role_evidence_hits", "required_evidence_by_role", "risk_flags_by_role",
}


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
    for yp in data.glob("*/ */_company_common/company.yaml".replace(" ", "")):
        parent = yp.parent.parent
        decoded_parent = decode_escaped_unicode(parent.name)
        try:
            text = yp.read_text(encoding="utf-8")
        except Exception:
            text = ""
        if parent.name == _encode_u(company) or decoded_parent == company or f'slug: "{slug}"' in text or f"slug: {slug}" in text:
            return parent
    candidates = [
        field_dir(field, create=False) / company,
        ROOT / "data" / _encode_u(field) / _encode_u(company),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _walk_forbidden(value: Any, path: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(value, dict):
        for k, v in value.items():
            new_path = f"{path}.{k}" if path else k
            if k in FORBIDDEN_OUTPUT_KEYS:
                hits.append(new_path)
            hits.extend(_walk_forbidden(v, new_path))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            hits.extend(_walk_forbidden(item, f"{path}[{i}]"))
    return hits


def check(field: str) -> dict[str, Any]:
    universe = [row for row in _read_csv(_find_universe_csv(field)) if str(row.get("include_in_evaluation", "1")).strip() not in {"0", "false", "False"}]
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    role_counts: Counter[str] = Counter()

    for item in universe:
        company = str(item.get("company_name") or "").strip()
        slug = str(item.get("company_dir") or "").strip()
        root = _find_company_root(slug, company, field)
        path = root / "deal_role" / "deal_role_policy_context.json" if root else None
        if not path or not path.exists():
            failures.append({"company": company, "company_dir": slug, "error": "missing deal_role_policy_context.json"})
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            ctx = data.get("deal_role_policy_context", {})
            primary = ctx.get("primary_role")
            forbidden = _walk_forbidden(data)
            if not primary:
                failures.append({"company": company, "company_dir": slug, "error": "missing primary_role", "path": str(path)})
                continue
            if forbidden:
                failures.append({"company": company, "company_dir": slug, "error": f"forbidden keys: {forbidden}", "path": str(path)})
                continue
            role_counts[str(primary)] += 1
            rows.append({
                "company": company,
                "company_dir": slug,
                "primary_role": primary,
                "secondary_roles": ",".join(ctx.get("secondary_roles") or []),
                "role_confidence": ctx.get("role_confidence"),
                "path": str(path),
            })
        except Exception as exc:  # noqa: BLE001
            failures.append({"company": company, "company_dir": slug, "error": repr(exc), "path": str(path)})

    return {
        "field": field,
        "expected_companies": len(universe),
        "pass_count": len(rows),
        "fail_count": len(failures),
        "primary_role_distribution": dict(role_counts),
        "rows": rows,
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate 30 deal_role outputs.")
    parser.add_argument("--field", default="반도체")
    args = parser.parse_args()
    result = check(args.field)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["fail_count"] == 0 and result["pass_count"] == 30 else 1


if __name__ == "__main__":
    raise SystemExit(main())
