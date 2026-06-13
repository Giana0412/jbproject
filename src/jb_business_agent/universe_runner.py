# -*- coding: utf-8 -*-
from __future__ import annotations

"""Strict universe runner for JB Business Agent.

Keeps the legacy package API name while using the latest actual-agent-packet
bridge validation.  This runner does not create compatibility specialist
packets by default.
"""

import argparse, csv, json
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

try:
    from common.data_paths import field_dir, normalize_field_name, rel_project_path  # type: ignore
except Exception:
    from common.data_paths import field_dir, normalize_field_name  # type: ignore
    def rel_project_path(path: Path) -> str:
        try: return str(path.resolve().relative_to(Path.cwd().resolve()))
        except Exception: return str(path)
from common.universe_targets import load_universe_targets
from .runner import run_jb_business_agent

DEFAULT_FIELD = "반도체"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def run_jb_business_liquidity_bridge_universe(*, field: str = DEFAULT_FIELD, only: str | None = None, allow_failures: bool = False) -> dict[str, Any]:
    normalized_field = normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD)
    targets = load_universe_targets(normalized_field, only=only, strict_count=None)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for target in targets:
        row = {"company": target.company, "company_dir": target.company_dir, "ticker": target.ticker}
        try:
            packet = run_jb_business_agent(company_dir=target.company_dir, company=target.company, field=normalized_field)
            audit = packet.get("specialist_bridge_audit") if isinstance(packet.get("specialist_bridge_audit"), dict) else {}
            matrix = audit.get("packet_matrix") if isinstance(audit.get("packet_matrix"), dict) else {}
            row.update({
                "jb_business_status": packet.get("status"),
                "jb_business_domain_label": packet.get("domain_label"),
                "jb_business_domain_signal": packet.get("domain_signal"),
                "post_bridge_domain_label": packet.get("post_bridge_domain_label"),
                "post_bridge_domain_signal": packet.get("post_bridge_domain_signal"),
                "specialist_bridge_ready_count": audit.get("actual_agent_packet_ready_count"),
                "specialist_bridge_expected_count": audit.get("expected_count"),
                "specialist_bridge_all_ready": audit.get("all_actual_agent_packets_ready"),
                "finance_bridge_status": (matrix.get("finance") or {}).get("status") if isinstance(matrix.get("finance"), dict) else "missing",
                "finance_label": (matrix.get("finance") or {}).get("domain_label") if isinstance(matrix.get("finance"), dict) else "",
                "finance_signal": (matrix.get("finance") or {}).get("domain_signal") if isinstance(matrix.get("finance"), dict) else "",
                "credit_collateral_bridge_status": (matrix.get("credit_collateral") or {}).get("status") if isinstance(matrix.get("credit_collateral"), dict) else "missing",
                "credit_collateral_label": (matrix.get("credit_collateral") or {}).get("domain_label") if isinstance(matrix.get("credit_collateral"), dict) else "",
                "credit_collateral_signal": (matrix.get("credit_collateral") or {}).get("domain_signal") if isinstance(matrix.get("credit_collateral"), dict) else "",
                "facility_leasing_bridge_status": (matrix.get("facility_leasing") or {}).get("status") if isinstance(matrix.get("facility_leasing"), dict) else "missing",
                "facility_leasing_label": (matrix.get("facility_leasing") or {}).get("domain_label") if isinstance(matrix.get("facility_leasing"), dict) else "",
                "facility_leasing_signal": (matrix.get("facility_leasing") or {}).get("domain_signal") if isinstance(matrix.get("facility_leasing"), dict) else "",
                "macro_bridge_status": (matrix.get("macro") or {}).get("status") if isinstance(matrix.get("macro"), dict) else "missing",
                "macro_label": (matrix.get("macro") or {}).get("domain_label") if isinstance(matrix.get("macro"), dict) else "",
                "macro_signal": (matrix.get("macro") or {}).get("domain_signal") if isinstance(matrix.get("macro"), dict) else "",
                "market_bridge_status": (matrix.get("market") or {}).get("status") if isinstance(matrix.get("market"), dict) else "missing",
                "risk_bridge_status": (matrix.get("risk") or {}).get("status") if isinstance(matrix.get("risk"), dict) else "missing",
                "liquidity_bridge_status": (matrix.get("liquidity") or {}).get("status") if isinstance(matrix.get("liquidity"), dict) else "missing",
                "customer_contract_bridge_status": (matrix.get("customer_contract") or {}).get("status") if isinstance(matrix.get("customer_contract"), dict) else "missing",
                "tech_bridge_status": (matrix.get("tech") or {}).get("status") if isinstance(matrix.get("tech"), dict) else "missing",
                "valuation_bridge_status": (matrix.get("valuation") or {}).get("status") if isinstance(matrix.get("valuation"), dict) else "missing",
                "packet_json": (packet.get("output_files") or {}).get("latest_agent_packet_json"),
                "error": "",
            })
        except Exception as exc:
            row.update({"error": str(exc)})
            failures.append(row)
        rows.append(row)
    out_dir = field_dir(normalized_field, create=True) / "_sector_common" / "jb_business"
    out_dir.mkdir(parents=True, exist_ok=True)
    status = "JB_BUSINESS_STRICT_BRIDGE_UNIVERSE_READY" if not failures else "JB_BUSINESS_STRICT_BRIDGE_UNIVERSE_PARTIAL"
    payload = {"agent": "jb_business", "status": status, "created_at": _now(), "field": normalized_field, "target_count": len(targets), "success_count": len(rows)-len(failures), "error_count": len(failures), "rows": rows, "failures": failures}
    json_path = out_dir / "jb_business_strict_bridge_universe_summary.json"
    csv_path = out_dir / "jb_business_strict_bridge_universe_summary.csv"
    payload["output_files"] = {"summary_json": rel_project_path(json_path), "summary_csv": rel_project_path(csv_path)}
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    cols = sorted({k for r in rows for k in r})
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader(); writer.writerows([{c: r.get(c, "") for c in cols} for r in rows])
    if failures and not allow_failures:
        raise SystemExit(1)
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run strict JB Business Agent universe bridge summary.")
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--only", default=None)
    parser.add_argument("--allow-failures", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    payload = run_jb_business_liquidity_bridge_universe(field=args.field, only=args.only, allow_failures=args.allow_failures)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
