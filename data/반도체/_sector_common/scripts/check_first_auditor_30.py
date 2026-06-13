from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

try:
    from common.universe_targets import load_universe_targets, field_root_candidates, encode_escaped_unicode
    from common.data_paths import safe_name, normalize_field_name
except Exception:  # pragma: no cover
    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")
    def safe_name(value: Any, default: str = "output") -> str:
        return str(value or default or "output").replace("/", "_").replace("\\", "_")
    def encode_escaped_unicode(text: Any) -> str:
        return "".join(f"#U{ord(ch):04x}" if ("가" <= ch <= "힣" or ord(ch) > 127) else ch for ch in str(text or ""))
    def field_root_candidates(field: str = "반도체") -> list[Path]:
        return [ROOT / "data" / str(field), ROOT / "data" / encode_escaped_unicode(field)]
    def load_universe_targets(field: str = "반도체", *, only: str | None = None, strict_count: int | None = None) -> list[Any]:
        return []

SPECIALIST_AGENTS = (
    "finance", "facility_leasing", "liquidity", "risk", "macro", "credit_collateral",
    "customer_contract", "tech", "valuation", "market", "jb_business",
)
ALLOWED_STATUSES = {"FIRST_AUDITOR_4STEP_READY", "FIRST_AUDITOR_REPAIR_REQUESTED"}


def _norm(value: Any) -> str:
    return re.sub(r"[^0-9a-zA-Z가-힣]+", "", str(value or "").lower())


def _candidate_roots(field: str, company: str, company_dir: str) -> list[Path]:
    roots = []
    for root in field_root_candidates(field):
        for name in {company, company_dir, safe_name(company, company), safe_name(company_dir, company_dir), encode_escaped_unicode(company), encode_escaped_unicode(company_dir)}:
            if name:
                p = root / name
                if p.exists() and p.is_dir() and p not in roots:
                    roots.append(p)
        if root.exists():
            want = {_norm(company), _norm(company_dir)}
            for child in root.iterdir():
                if child.is_dir() and _norm(child.name) in want and child not in roots:
                    roots.append(child)
    return roots


def _find_company_root(field: str, company: str, company_dir: str) -> Path:
    candidates = _candidate_roots(field, company, company_dir)
    if candidates:
        def score(p: Path) -> tuple[int, str]:
            return (sum(1 for a in SPECIALIST_AGENTS if (p / a).exists()), str(p))
        return sorted(candidates, key=score, reverse=True)[0]
    return field_root_candidates(field)[0] / safe_name(company, company_dir or company)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _check_packet(path: Path, require_ready: bool = False) -> list[str]:
    issues: list[str] = []
    if not path.exists():
        return [f"missing_auditor_packet:{path}"]
    try:
        packet = _read_json(path)
    except Exception as exc:
        return [f"auditor_packet_parse_error:{path}:{exc}"]
    status = str(packet.get("status") or packet.get("packet_status") or "")
    if status not in ALLOWED_STATUSES:
        issues.append(f"invalid_status:{path}:{status}")
    if require_ready and status != "FIRST_AUDITOR_4STEP_READY":
        issues.append(f"not_ready:{path}:{status}")
    for key in [
        "step1_format_scope_numeric_verification",
        "step2_source_scope_official_reference_verification",
        "step3_domain_logic_bidirectional_repair_loop",
        "step4_dma_evidence_weighted_recommendation",
        "auditor_output",
        "domain_signal_audit",
    ]:
        if key not in packet:
            issues.append(f"missing_key:{path}:{key}")
    matrix = packet.get("domain_signal_audit", {}).get("matrix") if isinstance(packet.get("domain_signal_audit"), dict) else {}
    if isinstance(matrix, dict):
        missing_agents = [a for a in SPECIALIST_AGENTS if a not in matrix]
        if missing_agents:
            issues.append(f"missing_domain_signal_matrix_agents:{path}:{','.join(missing_agents)}")
    return issues


def main(argv: Sequence[str] | None = None) -> int:
    pa = argparse.ArgumentParser(description="Check JB First Auditor 4-Step outputs.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--only", default="")
    pa.add_argument("--require-ready", action="store_true", help="Treat FIRST_AUDITOR_REPAIR_REQUESTED as failure.")
    args = pa.parse_args(argv)
    field = normalize_field_name(args.field, "반도체")
    targets = load_universe_targets(field, only=args.only or None, strict_count=None)
    issues: list[str] = []
    checked = 0
    for t in targets:
        company = getattr(t, "company", None) or (t.get("company") if isinstance(t, dict) else "")
        company_dir = getattr(t, "company_dir", None) or (t.get("company_dir") if isinstance(t, dict) else "")
        root = _find_company_root(field, company, company_dir)
        packet = root / "auditor" / "first_auditor" / "first_auditor_4step_packet.json"
        issues.extend(_check_packet(packet, require_ready=args.require_ready))
        checked += 1
    result = {"checked_companies": checked, "issue_count": len(issues), "issues": issues[:200]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
