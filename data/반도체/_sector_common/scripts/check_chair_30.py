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
    from common.data_paths import KNOWN_COMPANY_DIRS, KNOWN_COMPANY_DIR_TO_NAME, KNOWN_COMPANY_NAME_TO_DIR, normalize_field_name, safe_name
except Exception:  # pragma: no cover
    KNOWN_COMPANY_DIRS=[]; KNOWN_COMPANY_DIR_TO_NAME={}; KNOWN_COMPANY_NAME_TO_DIR={}
    def normalize_field_name(value: Any=None, default: str="반도체") -> str: return str(value or default or "반도체")
    def safe_name(value: Any, default: str="output") -> str: return str(value or default or "output").replace("/","_").replace("\\","_")

REQUIRED_TOP = ["agent", "company", "field", "status", "chair_handoff", "dashboard_payload"]
REQUIRED_HANDOFF = ["final_review_opinion", "recommended_affiliate", "decision_label", "core_evidence", "key_risks", "additional_requested_materials", "affiliate_review_points"]
FORBIDDEN_KEYS = {"schema_version", "runtime", "references", "paper_basis", "method_references"}
FORBIDDEN_TEXT = ["매수", "매도", "목표가", "투자의견", "numeric_or_mentions", "KRW_or_ratio", "N/A", "null"]


def _norm(s: Any) -> str:
    return re.sub(r"[^0-9a-zA-Z가-힣]+", "", str(s or "").lower())


def _company_roots(field: str, only: str | None) -> list[tuple[str,Path]]:
    root = ROOT / "data" / normalize_field_name(field, "반도체")
    if only:
        d = KNOWN_COMPANY_NAME_TO_DIR.get(only) or only
        name = KNOWN_COMPANY_DIR_TO_NAME.get(d, only)
        cands = [root/name, root/d]
        if root.exists(): cands += [p for p in root.iterdir() if p.is_dir() and _norm(p.name) in {_norm(only),_norm(d),_norm(name)}]
        for p in cands:
            if p.exists(): return [(name,p)]
        return [(name, root/name)]
    rows=[]
    for d in KNOWN_COMPANY_DIRS:
        name=KNOWN_COMPANY_DIR_TO_NAME.get(d,d)
        p=root/name if (root/name).exists() else root/d
        if p.exists(): rows.append((name,p))
    if not rows and root.exists():
        rows=[(p.name,p) for p in root.iterdir() if p.is_dir() and not p.name.startswith("_")]
    return rows


def _scan_forbidden(obj: Any, issues: list[str], path: str="") -> None:
    if isinstance(obj, dict):
        for k,v in obj.items():
            if k in FORBIDDEN_KEYS:
                issues.append(f"forbidden_key:{path}.{k}")
            _scan_forbidden(v, issues, f"{path}.{k}")
    elif isinstance(obj, list):
        for i,v in enumerate(obj): _scan_forbidden(v, issues, f"{path}[{i}]")
    elif isinstance(obj, str):
        for t in FORBIDDEN_TEXT:
            if t in obj:
                issues.append(f"forbidden_text:{path}:{t}")


def _check_file(path: Path) -> list[str]:
    issues=[]
    if not path.exists(): return [f"missing:{path}"]
    try: obj=json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as e: return [f"parse_error:{path}:{e}"]
    for k in REQUIRED_TOP:
        if k not in obj: issues.append(f"missing_key:{path}:{k}")
    handoff=obj.get("chair_handoff") if isinstance(obj.get("chair_handoff"), dict) else {}
    for k in REQUIRED_HANDOFF:
        if k not in handoff: issues.append(f"missing_handoff_key:{path}:{k}")
    if len(handoff.get("core_evidence") or []) < 3: issues.append(f"core_evidence_lt3:{path}")
    if len(handoff.get("affiliate_review_points") or []) < 6: issues.append(f"affiliate_review_points_lt6:{path}")
    dash=obj.get("dashboard_payload") if isinstance(obj.get("dashboard_payload"), dict) else {}
    for k in ["company_overview_and_overall_opinion","affiliate_fit_tabs","agent_analysis_results","dma_weight_visualization"]:
        if k not in dash: issues.append(f"missing_dashboard_key:{path}:{k}")
    _scan_forbidden(obj, issues)
    return issues


def main(argv: Sequence[str] | None=None) -> int:
    pa=argparse.ArgumentParser(description="Check Chair outputs.")
    pa.add_argument("--field", default="반도체")
    pa.add_argument("--only", default="")
    pa.add_argument("--require-ready", action="store_true")
    args=pa.parse_args(argv)
    all_issues=[]; checked=0
    for name,root in _company_roots(args.field, args.only.strip() or None):
        prefix=safe_name(name,name).lower()
        path=root/"chair"/f"{prefix}_chair.json"
        issues=_check_file(path)
        checked += 1
        all_issues += issues
    result={"checked_files":checked,"issue_count":len(all_issues),"issues":all_issues[:200]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not all_issues else 1

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
