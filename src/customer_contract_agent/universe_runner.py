# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

try:
    from common.universe_targets import load_universe_targets
except Exception:
    load_universe_targets = None  # type: ignore

try:
    from .runner import run_customer_contract_agent
except Exception:
    from runner import run_customer_contract_agent  # type: ignore

AGENT = "customer_contract"

FALLBACK_TARGETS = [
    {"company_dir": "nepes", "company": "네패스", "ticker": "033640", "market": "KOSDAQ"},
    {"company_dir": "hanmi", "company": "한미반도체", "ticker": "042700", "market": "KOSPI"},
    {"company_dir": "hansol", "company": "한솔케미칼", "ticker": "014680", "market": "KOSPI"},
    {"company_dir": "duksan", "company": "덕산테코피아", "ticker": "317330", "market": "KOSDAQ"},
    {"company_dir": "ltc", "company": "엘티씨", "ticker": "170920", "market": "KOSDAQ"},
    {"company_dir": "dbhitek", "company": "DB하이텍", "ticker": "000990", "market": "KOSPI"},
    {"company_dir": "mico", "company": "미코", "ticker": "059090", "market": "KOSDAQ"},
    {"company_dir": "lxsemicon", "company": "LX세미콘", "ticker": "108320", "market": "KOSPI"},
    {"company_dir": "jeju_semicon", "company": "제주반도체", "ticker": "080220", "market": "KOSDAQ"},
    {"company_dir": "abov", "company": "어보브반도체", "ticker": "102120", "market": "KOSDAQ"},
    {"company_dir": "telechips", "company": "텔레칩스", "ticker": "054450", "market": "KOSDAQ"},
    {"company_dir": "coasia", "company": "코아시아", "ticker": "045970", "market": "KOSDAQ"},
    {"company_dir": "gaochips", "company": "가온칩스", "ticker": "399720", "market": "KOSDAQ"},
    {"company_dir": "wonik_ips", "company": "원익IPS", "ticker": "240810", "market": "KOSDAQ"},
    {"company_dir": "eugene_tech", "company": "유진테크", "ticker": "084370", "market": "KOSDAQ"},
    {"company_dir": "psk", "company": "피에스케이", "ticker": "319660", "market": "KOSDAQ"},
    {"company_dir": "tes", "company": "테스", "ticker": "095610", "market": "KOSDAQ"},
    {"company_dir": "gst", "company": "GST", "ticker": "083450", "market": "KOSDAQ"},
    {"company_dir": "sti", "company": "에스티아이", "ticker": "039440", "market": "KOSDAQ"},
    {"company_dir": "nextin", "company": "넥스틴", "ticker": "348210", "market": "KOSDAQ"},
    {"company_dir": "soulbrain", "company": "솔브레인", "ticker": "357780", "market": "KOSDAQ"},
    {"company_dir": "dongjin_semichem", "company": "동진쎄미켐", "ticker": "005290", "market": "KOSDAQ"},
    {"company_dir": "wonik_materials", "company": "원익머트리얼즈", "ticker": "104830", "market": "KOSDAQ"},
    {"company_dir": "enf_tech", "company": "이엔에프테크놀로지", "ticker": "102710", "market": "KOSDAQ"},
    {"company_dir": "tck", "company": "티씨케이", "ticker": "064760", "market": "KOSDAQ"},
    {"company_dir": "woldex", "company": "월덱스", "ticker": "101160", "market": "KOSDAQ"},
    {"company_dir": "isc", "company": "ISC", "ticker": "095340", "market": "KOSDAQ"},
    {"company_dir": "sfa_semicon", "company": "SFA반도체", "ticker": "036540", "market": "KOSDAQ"},
    {"company_dir": "doosan_tesna", "company": "두산테스나", "ticker": "131970", "market": "KOSDAQ"},
    {"company_dir": "leeno", "company": "리노공업", "ticker": "058470", "market": "KOSDAQ"},
]

def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")

def _targets(field: str, only: str = "") -> list[dict[str, Any]]:
    if load_universe_targets is not None:
        try:
            items = load_universe_targets(field, only=only or None, strict_count=None)
            out = [x.to_dict() if hasattr(x, "to_dict") else dict(x) for x in items]
            if out:
                return out
        except Exception:
            pass
    if only:
        raw = only.strip()
        return [t for t in FALLBACK_TARGETS if raw in {t["company_dir"], t["company"], t["ticker"]}]
    return list(FALLBACK_TARGETS)

def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    keys: list[str] = []
    for r in rows:
        for k in r.keys():
            if k not in keys:
                keys.append(k)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["status"])
        w.writeheader()
        for r in rows:
            w.writerow(r)

def _row(packet: dict[str, Any], target: dict[str, Any]) -> dict[str, Any]:
    metrics = packet.get("metrics") if isinstance(packet.get("metrics"), dict) else {}
    return {
        "company": packet.get("company") or target.get("company"),
        "company_dir": packet.get("company_dir") or target.get("company_dir"),
        "ticker": target.get("ticker") or packet.get("stock_code"),
        "status_value": packet.get("status"),
        "domain_label": packet.get("domain_label"),
        "domain_signal": packet.get("domain_signal"),
        "input_manifest_count": (packet.get("agent_input_manifest_context") or {}).get("input_manifest_count"),
        "customer_contract_intake_manifest": (packet.get("agent_input_manifest_context") or {}).get("customer_contract_intake_manifest"),
        "real_supply_contract_rows": metrics.get("real_supply_contract_rows"),
        "real_receivable_rows": metrics.get("real_receivable_rows"),
        "real_source_event_rows": metrics.get("real_source_event_rows"),
        "packet_json": (packet.get("output_files") or {}).get("agent_packet_json"),
        "manifest_json": (packet.get("output_files") or {}).get("manifest_json"),
        "status": "PASS",
    }

def run_universe(*, field: str = "반도체", only: str = "", max_workers: int = 1, allow_failures: bool = False) -> dict[str, Any]:
    targets = _targets(field, only)
    print(f"[Customer Contract Agent] {'병렬 실행 활성화: max_workers='+str(max_workers) if max_workers and max_workers > 1 else '순차 실행'}")
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    def one(t: dict[str, Any]) -> dict[str, Any]:
        print(f"[customer-contract-agent] {t.get('company')} ({t.get('ticker','')}) / manifest_output_files_bridge=True")
        p = run_customer_contract_agent(company_dir=str(t.get('company_dir') or ''), company=str(t.get('company') or ''), field=field)
        return _row(p, t)
    if max_workers and max_workers > 1 and len(targets) > 1:
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futs = {ex.submit(one, t): t for t in targets}
            for fut in as_completed(futs):
                t = futs[fut]
                try:
                    rows.append(fut.result())
                except Exception as exc:
                    print(f"[Customer Contract Agent][ERROR] {t.get('company')}: {exc}")
                    failures.append({"company": t.get("company"), "company_dir": t.get("company_dir"), "reason": str(exc)})
                    if not allow_failures:
                        pass
    else:
        for t in targets:
            try:
                rows.append(one(t))
            except Exception as exc:
                print(f"[Customer Contract Agent][ERROR] {t.get('company')}: {exc}")
                failures.append({"company": t.get("company"), "company_dir": t.get("company_dir"), "reason": str(exc)})
                if not allow_failures:
                    pass
    rows.sort(key=lambda r: [t.get('company_dir') for t in targets].index(r.get('company_dir')) if r.get('company_dir') in [t.get('company_dir') for t in targets] else 999)
    summary = {"agent": AGENT, "created_at": _now(), "field": field, "target_count": len(targets), "pass_count": len(rows), "fail_count": len(failures), "rows": rows, "failures": failures}
    out_dir = Path("data") / field / "_sector_common" / AGENT
    suffix = f"__only_{only}" if only else ""
    _write_json(out_dir / f"customer_contract_agent_30_run_summary{suffix}.json", summary)
    _write_csv(out_dir / f"customer_contract_agent_30_run_summary{suffix}.csv", rows)
    print(f"[Customer Contract Agent] 완료: pass_count={summary['pass_count']} fail_count={summary['fail_count']}")
    return summary

def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", default="반도체")
    ap.add_argument("--only", default="")
    ap.add_argument("--max-workers", type=int, default=1)
    ap.add_argument("--allow-failures", action="store_true")
    args = ap.parse_args(argv)
    summary = run_universe(field=args.field, only=args.only, max_workers=args.max_workers, allow_failures=args.allow_failures)
    return 0 if summary.get("fail_count") == 0 or args.allow_failures else 1

if __name__ == "__main__":
    raise SystemExit(main())
