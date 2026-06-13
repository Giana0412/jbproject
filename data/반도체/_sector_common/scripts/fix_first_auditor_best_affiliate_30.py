from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _set_nested_best(packet: dict[str, Any], best: str, rerank: dict[str, Any]) -> bool:
    changed = False
    old = packet.get("auditor_output", {}).get("best_affiliate_fit") if isinstance(packet.get("auditor_output"), dict) else None
    if old != best:
        packet.setdefault("auditor_output", {})["raw_best_affiliate_fit_before_operational_guardrail"] = old
        packet.setdefault("auditor_output", {})["best_affiliate_fit"] = best
        packet.setdefault("auditor_output", {})["operational_affiliate_rerank"] = rerank
        changed = True

    s4 = packet.get("step4_dma_evidence_weighted_recommendation")
    if isinstance(s4, dict):
        if s4.get("best_affiliate_fit") != best:
            s4["raw_best_affiliate_fit_before_operational_guardrail"] = s4.get("best_affiliate_fit")
            s4["best_affiliate_fit"] = best
            changed = True
        extra = s4.setdefault("extra", {}) if isinstance(s4.setdefault("extra", {}), dict) else {}
        extra["operational_affiliate_rerank"] = rerank
        # Some packets put Step 4 fields directly in extra only.
        if extra.get("best_affiliate_fit") != best:
            extra["raw_best_affiliate_fit_before_operational_guardrail"] = extra.get("best_affiliate_fit")
            extra["best_affiliate_fit"] = best
            changed = True

    audit = packet.setdefault("domain_signal_audit", {})
    if isinstance(audit, dict):
        audit["operational_affiliate_rerank"] = rerank
    return changed


def main(argv: Sequence[str] | None = None) -> int:
    pa = argparse.ArgumentParser(description="Fix already-generated First Auditor best_affiliate_fit using latest operational affiliate rerank evidence without rerunning LLM.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--only", default="")
    pa.add_argument("--dry-run", action="store_true")
    args = pa.parse_args(argv)

    from auditor_agent.runner import (
        field_root_candidates,
        find_company_root,
        load_context_files,
        load_specialist_packets,
        build_compact_evidence,
        derive_operational_affiliate_rerank,
        HOLDING_AFFILIATE,
        now_iso,
    )
    from common.universe_targets import load_universe_targets

    rows: list[dict[str, Any]] = []
    for target in load_universe_targets(args.field, only=args.only or None, strict_count=None):
        company = getattr(target, "company", "")
        company_dir = getattr(target, "company_dir", "")
        root = find_company_root(args.field, company, company_dir, create=False)
        packet_path = root / "auditor" / "first_auditor" / "first_auditor_4step_packet.json"
        compat_path = root / "auditor" / "auditor_packet.json"
        receipt_path = root / "auditor" / "first_auditor" / "first_auditor_receipt.json"
        if not packet_path.exists():
            rows.append({"company": company, "status": "missing_packet", "path": str(packet_path)})
            continue

        packet = _read_json(packet_path)
        old_best = packet.get("auditor_output", {}).get("best_affiliate_fit") if isinstance(packet.get("auditor_output"), dict) else ""
        context = load_context_files(root)
        packets, _ = load_specialist_packets(root)
        compact, _dma = build_compact_evidence(packets)
        rerank = derive_operational_affiliate_rerank(packets, context, compact)
        new_best = str(rerank.get("canonical_best_affiliate_fit") or "").strip()
        selected = str(rerank.get("selected_operating_affiliate") or "").strip()
        changed = False
        if rerank.get("operating_lead_available") and new_best and old_best == HOLDING_AFFILIATE:
            changed = _set_nested_best(packet, new_best, rerank)
            packet.setdefault("post_generation_fixes", []).append({
                "fixed_at": now_iso(),
                "fix": "operational_affiliate_guardrail_existing_packet",
                "old_best_affiliate_fit": old_best,
                "new_best_affiliate_fit": new_best,
                "selected_operating_affiliate": selected,
                "note": "LLM output already existed; best affiliate was normalized from holding company default to operating affiliate using latest jb_business.affiliate_fit evidence.",
            })
            if not args.dry_run:
                _write_json(packet_path, packet)
                _write_json(compat_path, packet)
                if receipt_path.exists():
                    receipt = _read_json(receipt_path)
                    receipt["raw_best_affiliate_fit_before_operational_guardrail"] = old_best
                    receipt["best_affiliate_fit"] = new_best
                    receipt["operational_affiliate_rerank"] = rerank
                    _write_json(receipt_path, receipt)
        rows.append({
            "company": company,
            "company_dir": company_dir,
            "old_best_affiliate_fit": old_best,
            "new_best_affiliate_fit": new_best if changed else old_best,
            "selected_operating_affiliate": selected,
            "changed": changed,
            "packet_path": str(packet_path),
        })

    # Update summary files after patching, so CLI/dashboard summary does not keep stale JB금융지주.
    roots = field_root_candidates(args.field)
    field_root = roots[0] if roots else ROOT / "data" / args.field
    out_dir = field_root / "_sector_common" / "pipeline_quality"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / "first_auditor_best_affiliate_fix_summary.json"
    out_csv = out_dir / "first_auditor_best_affiliate_fix_summary.csv"
    summary = {
        "field": args.field,
        "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "dry_run": args.dry_run,
        "changed_count": sum(1 for r in rows if r.get("changed")),
        "rows": rows,
    }
    if not args.dry_run:
        _write_json(out_json, summary)
        with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
            fieldnames = ["company", "company_dir", "old_best_affiliate_fit", "new_best_affiliate_fit", "selected_operating_affiliate", "changed", "packet_path"]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows:
                writer.writerow({k: r.get(k, "") for k in fieldnames})
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
