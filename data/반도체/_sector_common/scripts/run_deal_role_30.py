from __future__ import annotations

import argparse
import csv
import json
import os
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


from common.data_paths import (  # type: ignore
    company_agent_dir,
    company_root,
    decode_escaped_unicode,
    field_common_dir,
    field_dir,
)
from deal_role.runner import run_deal_role  # type: ignore

AGENT = "deal_role"
DEFAULT_UNIVERSE_NAME = "universe_30_semiconductor_20260514.csv"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _encode_u(text: str) -> str:
    out: list[str] = []
    for ch in str(text):
        if ord(ch) > 127:
            out.append(f"#U{ord(ch):04x}")
        else:
            out.append(ch)
    return "".join(out)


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


def _iter_company_yaml_dirs(slug: str, company_name: str) -> list[Path]:
    # Search existing uploaded/local layout first so this script does not create a
    # duplicate Korean/escaped data tree when a project already has one layout.
    data = ROOT / "data"
    needles = {slug, company_name, _encode_u(company_name)}
    hits: list[Path] = []
    for yp in data.glob("*/ */_company_common/company.yaml".replace(" ", "")):
        parent = yp.parent.parent
        try:
            text = yp.read_text(encoding="utf-8")
        except Exception:
            text = ""
        decoded_parent = decode_escaped_unicode(parent.name)
        if parent.name in needles or decoded_parent in needles or f'slug: "{slug}"' in text or f"slug: {slug}" in text:
            hits.append(parent)
    return hits


def _resolve_company_out_dir(slug: str, company_name: str, field: str, layout: str) -> Path | None:
    if layout == "canonical":
        return None
    hits = _iter_company_yaml_dirs(slug, company_name)
    if hits:
        p = hits[0] / AGENT
        p.mkdir(parents=True, exist_ok=True)
        return p
    if layout == "existing":
        # fallback to common.data_paths canonical behavior
        return None
    if layout == "escaped":
        p = ROOT / "data" / _encode_u(field) / _encode_u(company_name) / AGENT
        p.mkdir(parents=True, exist_ok=True)
        return p
    return None


def _sector_out_dir(field: str, universe_csv: Path, layout: str) -> Path:
    if layout in {"existing", "escaped"}:
        # Prefer the same field folder that contains the universe csv.
        try:
            # data/<field>/_sector_common/universe/file.csv
            p = universe_csv.parents[1] / AGENT
            p.mkdir(parents=True, exist_ok=True)
            return p
        except Exception:
            pass
    p = field_common_dir(AGENT, field=field, create=True)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _role_seed_for_peer_group(company: str, market: str, peer_group: str) -> dict[str, Any]:
    pg = str(peer_group or "").strip()
    lower = pg.lower()

    # 0-step seed: use only universe/business-profile metadata, not Specialist Agent outputs.
    listed_context = "상장기업" if market else "딥테크 기업"

    if any(k in pg for k in ["장비", "검사장비", "테스트", "소켓", "후공정", "패키징", "파운드리", "제조"]):
        role_hint = "R2_FACILITY_LEASING_FINANCE"
        summary = (
            f"{company}은 {market} {listed_context}이며 반도체 {pg} 후보군에 속한다. "
            "0단계에서는 CAPEX, 설비투자, 장비 도입, 유형자산, 리스 가능성, 잔존가치, 회수권을 중심으로 "
            "설비금융·리스 업무 렌즈를 우선 검토한다. 상장기업 특성상 포트폴리오 편입 가능성은 후속 보조 검토로 남긴다."
        )
        signals = [
            "CAPEX", "설비투자", "장비", "리스", "잔존가치", "회수권", "유형자산", "시설투자",
            "상장", "포트폴리오",
        ]
    elif any(k in pg for k in ["팹리스", "설계", "디자인", "차량용"]):
        role_hint = "R4_VENTURE_STRATEGIC_INVESTMENT"
        summary = (
            f"{company}은 {market} {listed_context}이며 반도체 {pg} 후보군에 속한다. "
            "0단계에서는 특허/IP, R&D, 기술사업화, 고객채택, PoC, 양산, 전략투자, 회수 가능성을 중심으로 "
            "벤처·전략투자 업무 렌즈를 우선 검토한다. 상장기업 특성상 포트폴리오 편입 가능성은 보조 검토로 남긴다."
        )
        signals = [
            "특허", "IP", "R&D", "기술사업화", "고객채택", "PoC", "양산", "전략투자", "exit", "회수",
            "상장", "포트폴리오",
        ]
    elif any(k in pg for k in ["소재", "부품"]):
        role_hint = "R1_BANK_CREDIT_SCREENING"
        summary = (
            f"{company}은 {market} {listed_context}이며 반도체 {pg} 후보군에 속한다. "
            "0단계에서는 운전자금, 기업여신, 차입금, 이자보상배율, 상환재원, 담보, 보증, 현금흐름을 중심으로 "
            "은행 기업여신 업무 렌즈를 우선 검토한다. 소재·부품 공급망 특성상 매출채권 및 고객계약 기반 금융은 보조 검토로 남긴다."
        )
        signals = [
            "운전자금", "기업여신", "차입금", "이자보상배율", "상환재원", "담보", "보증", "현금흐름", "부채비율",
            "매출채권", "고객사", "상장",
        ]
    else:
        role_hint = "R1_BANK_CREDIT_SCREENING"
        summary = (
            f"{company}은 {market} {listed_context}이며 반도체 {pg or '일반'} 후보군에 속한다. "
            "0단계에서는 기업여신 상환능력, 설비금융 가능성, 포트폴리오 편입 가능성, 전략투자 가능성을 구분하기 위해 "
            "가장 기본적인 기업여신 업무 렌즈를 우선 적용한다."
        )
        signals = ["기업여신", "상환재원", "차입금", "현금흐름", "담보", "상장"]

    return {
        "expected_primary_role_hint": role_hint,
        "deal_summary": summary,
        "routing_signals": signals,
        "seed_basis": {
            "source": "universe_30_semiconductor_20260514.csv",
            "peer_group": pg,
            "market": market,
            "note": "0-step pre-agent seed based on universe metadata and src/deal_role/README routing signal taxonomy. Specialist Agent outputs are not read here.",
        },
    }


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def _md_summary(rows: list[dict[str, Any]], role_counts: Counter[str], failures: list[dict[str, Any]]) -> str:
    lines = [
        "# Deal Role 30 Universe Run Summary",
        "",
        f"- generated_at: {_now()}",
        f"- total_companies: {len(rows)}",
        f"- failed_companies: {len(failures)}",
        "- scope: 0. Deal Role & Business Opportunity Lens only",
        "- core_files_changed: none under src/deal_role",
        "",
        "## Primary Role Distribution",
        "",
    ]
    for role, count in role_counts.most_common():
        lines.append(f"- {role}: {count}")
    lines.extend(["", "## Company Results", "", "| company | company_dir | peer_group | primary_role | secondary_roles | role_confidence |", "|---|---|---|---|---|---|"])
    for row in rows:
        lines.append(
            f"| {row.get('company')} | {row.get('company_dir')} | {row.get('peer_group')} | "
            f"{row.get('primary_role')} | {row.get('secondary_roles')} | {row.get('role_confidence')} |"
        )
    if failures:
        lines.extend(["", "## Failures", ""])
        for item in failures:
            lines.append(f"- {item.get('company')} ({item.get('company_dir')}): {item.get('error')}")
    return "\n".join(lines) + "\n"


def run_universe(*, field: str, universe_csv: str | None, layout: str, dry_run: bool) -> dict[str, Any]:
    u_path = _find_universe_csv(field, universe_csv)
    universe = [row for row in _read_csv(u_path) if str(row.get("include_in_evaluation", "1")).strip() not in {"0", "false", "False"}]
    if len(universe) != 30:
        raise ValueError(f"expected 30 companies, got {len(universe)} from {u_path}")

    sector_dir = _sector_out_dir(field, u_path, layout)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    seeds: list[dict[str, Any]] = []

    for item in universe:
        company = str(item.get("company_name") or "").strip()
        slug = str(item.get("company_dir") or "").strip()
        market = str(item.get("market") or "").strip()
        peer_group = str(item.get("peer_group") or "").strip()
        seed = _role_seed_for_peer_group(company, market, peer_group)
        seeds.append({"company": company, "company_dir": slug, **seed})
        try:
            out_dir = _resolve_company_out_dir(slug, company, field, layout)
            result = run_deal_role(
                company_dir=slug,
                company=company,
                field=field,
                deal_summary=seed["deal_summary"],
                routing_signals=seed["routing_signals"],
                out_dir=str(out_dir) if out_dir else None,
                write_files=not dry_run,
            )
            ctx = result.get("deal_role_policy_context", {})
            rows.append({
                "company": company,
                "company_dir": slug,
                "stock_code": item.get("stock_code", ""),
                "market": market,
                "peer_group": peer_group,
                "expected_primary_role_hint": seed["expected_primary_role_hint"],
                "primary_role": ctx.get("primary_role", ""),
                "secondary_roles": ",".join(ctx.get("secondary_roles") or []),
                "role_confidence": ctx.get("role_confidence", ""),
                "primary_affiliates": ",".join((ctx.get("affiliate_mapping_hint") or {}).get("primary") or []),
                "secondary_affiliates": ",".join((ctx.get("affiliate_mapping_hint") or {}).get("secondary") or []),
                "json_path": (result.get("output_files") or {}).get("policy_context_json", "") if not dry_run else "DRY_RUN",
                "md_path": (result.get("output_files") or {}).get("policy_context_md", "") if not dry_run else "DRY_RUN",
            })
        except Exception as exc:  # noqa: BLE001
            failures.append({"company": company, "company_dir": slug, "error": repr(exc)})

    role_counts = Counter(str(row.get("primary_role") or "") for row in rows)
    summary = {
        "agent": AGENT,
        "scope": "0. Deal Role & Business Opportunity Lens",
        "generated_at": _now(),
        "field": field,
        "universe_csv": str(u_path),
        "total_companies": len(universe),
        "success_count": len(rows),
        "failure_count": len(failures),
        "primary_role_distribution": dict(role_counts),
        "layout": layout,
        "dry_run": dry_run,
        "core_deal_role_files_changed": False,
        "rows": rows,
        "failures": failures,
    }

    if not dry_run:
        (sector_dir / "deal_role_30_run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        (sector_dir / "deal_role_30_run_seeds.json").write_text(json.dumps(seeds, ensure_ascii=False, indent=2), encoding="utf-8")
        _write_csv(
            sector_dir / "deal_role_30_run_summary.csv",
            rows,
            [
                "company", "company_dir", "stock_code", "market", "peer_group", "expected_primary_role_hint",
                "primary_role", "secondary_roles", "role_confidence", "primary_affiliates", "secondary_affiliates", "json_path", "md_path",
            ],
        )
        (sector_dir / "deal_role_30_run_summary.md").write_text(_md_summary(rows, role_counts, failures), encoding="utf-8")

    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run existing 0-step deal_role for the 30-company semiconductor universe.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--universe-csv", default=None)
    parser.add_argument("--layout", choices=["existing", "canonical", "escaped"], default="existing", help="existing preserves the current data tree if found.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    result = run_universe(field=args.field, universe_csv=args.universe_csv, layout=args.layout, dry_run=args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("failure_count") == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
