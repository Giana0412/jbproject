from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from common.data_paths import KNOWN_COMPANY_DIRS, company_name, normalize_field_name
from common.jb_agent_outcome_targets import AGENTS, TARGET_SPECS
from common.jb_dma_posterior_update import row_likelihood


def _escaped_unicode_folder(text: str) -> str:
    return "".join(f"#U{ord(ch):04x}" for ch in str(text))


def _evaluation_dir(field: str) -> Path:
    direct = PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation"
    escaped = PROJECT_ROOT / "data" / _escaped_unicode_folder(field) / "_sector_common" / "evaluation"
    if direct.exists() or not escaped.exists():
        return direct
    return escaped


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            with path.open("r", newline="", encoding=enc) as f:
                return list(csv.DictReader(f))
        except Exception:
            continue
    return []


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _date_text(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    for fmt in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except Exception:
            pass
    return text[:10]


def _date_obj(value: Any):
    text = _date_text(value)
    if not text:
        return None
    try:
        return datetime.strptime(text[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def _filled(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [r for r in rows if str(r.get("target_value") or "").strip()]


def _target_date_leaks(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    bad = []
    for r in _filled(rows):
        sd = _date_obj(r.get("signal_date") or r.get("as_of") or r.get("data_cut_off"))
        od = _date_obj(r.get("outcome_date"))
        if sd is not None and od is not None and od <= sd:
            bad.append(r)
    return bad


def _source_cutoff_bad(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    bad = []
    for r in rows:
        status = str(r.get("data_cut_off_status") or "")
        if status.startswith("SOURCE_"):
            bad.append(r)
    return bad


def _company_coverage_signal(rows: list[dict[str, Any]]) -> dict[str, Any]:
    companies = sorted({str(r.get("company") or "").strip() for r in rows if str(r.get("company") or "").strip()})
    agents = sorted({str(r.get("agent") or "").strip() for r in rows if str(r.get("agent") or "").strip()})
    expected_companies = [company_name(x) for x in KNOWN_COMPANY_DIRS]
    missing_companies = sorted(set(expected_companies) - set(companies))
    missing_pairs = []
    by_pair = {(r.get("company"), r.get("agent")) for r in rows}
    for c in expected_companies:
        for a in AGENTS:
            if (c, a) not in by_pair:
                missing_pairs.append({"company": c, "agent": a})
    return {
        "company_count": len(companies),
        "agent_count": len(agents),
        "companies": companies,
        "agents": agents,
        "missing_company_count": len(missing_companies),
        "missing_companies": missing_companies,
        "missing_company_agent_pairs_count": len(missing_pairs),
        "missing_company_agent_pairs_sample": missing_pairs[:30],
    }


def _weights_scope_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    scope_counts = Counter(str(r.get("scope") or "") for r in rows)
    blank_company_by_scope = Counter(str(r.get("scope") or "") for r in rows if not str(r.get("company") or "").strip())
    return {
        "rows": len(rows),
        "scope_counts": dict(scope_counts),
        "blank_company_rows_by_scope": dict(blank_company_by_scope),
        "note": "agent/portfolio_fit/affiliate are aggregate rows, so blank company/ticker is normal. company_* scopes should have company/ticker filled.",
    }


def audit(field: str, *, out: str = "") -> dict[str, Any]:
    field = normalize_field_name(field, "반도체")
    base = _evaluation_dir(field)
    signal = _read_csv(base / "agent_signal_export.csv")
    agent_hist = _read_csv(base / "agent_outcome_history.csv")
    aff_hist = _read_csv(base / "affiliate_outcome_history.csv")
    weights = _read_csv(base / "dma_posterior_weights.csv")

    agent_filled = _filled(agent_hist)
    aff_filled = _filled(aff_hist)
    unknown_targets = Counter(r.get("target_name", "") for r in agent_hist if str(r.get("target_name") or "") not in TARGET_SPECS)
    unknown_targets_filled = Counter(r.get("target_name", "") for r in agent_filled if str(r.get("target_name") or "") not in TARGET_SPECS)

    report = {
        "field": field,
        "evaluation_dir": str(base),
        "agent_signal_export": {
            "rows": len(signal),
            "as_of_counts": dict(Counter(_date_text(r.get("as_of")) for r in signal)),
            "data_cut_off_counts": dict(Counter(_date_text(r.get("data_cut_off")) for r in signal)),
            "source_as_of_counts": dict(Counter(_date_text(r.get("source_as_of")) for r in signal if "source_as_of" in r)),
            "data_cut_off_status_counts": dict(Counter(str(r.get("data_cut_off_status") or "") for r in signal if "data_cut_off_status" in r)),
            "source_cutoff_mismatch_rows": len(_source_cutoff_bad(signal)),
            "coverage": _company_coverage_signal(signal),
        },
        "agent_outcome_history": {
            "rows": len(agent_hist),
            "filled_target_value": len(agent_filled),
            "valid_likelihood_rows": sum(1 for r in agent_hist if row_likelihood(r) is not None),
            "as_of_counts": dict(Counter(_date_text(r.get("as_of")) for r in agent_hist)),
            "data_cut_off_counts": dict(Counter(_date_text(r.get("data_cut_off")) for r in agent_hist)),
            "signal_date_counts": dict(Counter(_date_text(r.get("signal_date")) for r in agent_hist)),
            "target_status_counts": dict(Counter(str(r.get("target_status") or "") for r in agent_hist)),
            "filled_by_as_of": dict(Counter(_date_text(r.get("as_of")) for r in agent_filled)),
            "filled_by_agent": dict(Counter(str(r.get("agent") or "") for r in agent_filled)),
            "filled_by_target": dict(Counter(str(r.get("target_name") or "") for r in agent_filled)),
            "unknown_target_counts": dict(unknown_targets),
            "unknown_filled_target_counts": dict(unknown_targets_filled),
            "outcome_date_not_after_signal_date_count": len(_target_date_leaks(agent_hist)),
        },
        "affiliate_outcome_history": {
            "rows": len(aff_hist),
            "filled_target_value": len(aff_filled),
            "valid_likelihood_rows": sum(1 for r in aff_hist if row_likelihood(r) is not None),
            "as_of_counts": dict(Counter(_date_text(r.get("as_of")) for r in aff_hist)),
            "data_cut_off_counts": dict(Counter(_date_text(r.get("data_cut_off")) for r in aff_hist)),
            "target_status_counts": dict(Counter(str(r.get("target_status") or "") for r in aff_hist)),
            "outcome_date_not_after_signal_date_count": len(_target_date_leaks(aff_hist)),
        },
        "dma_posterior_weights": _weights_scope_summary(weights),
    }
    output = Path(out) if out else base / "dma_evaluation_audit.json"
    _write_json(output, report)
    print(f"[dma-audit] report={output}")
    print(f"[dma-audit] signal_rows={len(signal)} companies={report['agent_signal_export']['coverage']['company_count']} agents={report['agent_signal_export']['coverage']['agent_count']} source_cutoff_mismatch_rows={report['agent_signal_export']['source_cutoff_mismatch_rows']}")
    print(f"[dma-audit] agent_history rows={len(agent_hist)} filled={len(agent_filled)} valid_likelihood={report['agent_outcome_history']['valid_likelihood_rows']}")
    print(f"[dma-audit] agent_history as_of_counts={report['agent_outcome_history']['as_of_counts']} data_cut_off_counts={report['agent_outcome_history']['data_cut_off_counts']}")
    print(f"[dma-audit] weights scopes={report['dma_posterior_weights']['scope_counts']}")
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Audit JB DMA evaluation CSVs for date/cutoff coverage, target_value fill, and weight scope issues.")
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    audit(args.field, out=args.out.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
