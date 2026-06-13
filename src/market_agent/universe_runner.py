from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .runner import run_market_agent

DEFAULT_UNIVERSE = [
    ("nepes", "네패스", "033640"),
    ("hanmi", "한미반도체", "042700"),
    ("hansol", "한솔케미칼", "014680"),
    ("duksan", "덕산테코피아", "317330"),
    ("ltc", "엘티씨", "170920"),
    ("dbhitek", "DB하이텍", "000990"),
    ("mico", "미코", "059090"),
    ("lxsemicon", "LX세미콘", "108320"),
    ("jeju_semicon", "제주반도체", "080220"),
    ("abov", "어보브반도체", "102120"),
    ("telechips", "텔레칩스", "054450"),
    ("coasia", "코아시아", "045970"),
    ("gaochips", "가온칩스", "399720"),
    ("wonik_ips", "원익IPS", "240810"),
    ("eugene_tech", "유진테크", "084370"),
    ("psk", "피에스케이", "319660"),
    ("tes", "테스", "095610"),
    ("gst", "GST", "083450"),
    ("sti", "에스티아이", "039440"),
    ("nextin", "넥스틴", "348210"),
    ("soulbrain", "솔브레인", "357780"),
    ("dongjin_semichem", "동진쎄미켐", "005290"),
    ("wonik_materials", "원익머트리얼즈", "104830"),
    ("enf_tech", "이엔에프테크놀로지", "102710"),
    ("tck", "티씨케이", "064760"),
    ("woldex", "월덱스", "101160"),
    ("isc", "ISC", "095340"),
    ("sfa_semicon", "SFA반도체", "036540"),
    ("doosan_tesna", "두산테스나", "131970"),
    ("leeno", "리노공업", "058470"),
]


def _get_universe(field: str) -> List[tuple[str, str, str]]:
    try:
        from common.universe_targets import get_universe_targets  # type: ignore
        targets = get_universe_targets(field=field)
        out = []
        for t in targets:
            out.append((t.get("company_dir") or t.get("slug") or "", t.get("company") or t.get("name") or "", t.get("ticker") or t.get("stock_code") or ""))
        if out:
            return out
    except Exception:
        pass
    return DEFAULT_UNIVERSE


def _flatten_row(packet: Dict[str, Any]) -> Dict[str, Any]:
    comps = packet.get("domain_components") or {}
    def sig(name: str):
        return (comps.get(name) or {}).get("signal")
    def stat(name: str):
        return (comps.get(name) or {}).get("status")
    basis_rel = ((comps.get("relative_sector_momentum_signal") or {}).get("basis") or {})
    basis_price = ((comps.get("price_momentum_signal") or {}).get("basis") or {})
    basis_ms = ((comps.get("market_sensitivity_signal") or {}).get("basis") or {})
    basis_sent = ((comps.get("sentiment_overheating_signal") or {}).get("basis") or {})
    return {
        "company_dir": packet.get("company_dir"),
        "company": packet.get("company"),
        "ticker": packet.get("stock_code"),
        "status": packet.get("status"),
        "domain_label": packet.get("domain_label"),
        "domain_signal": packet.get("domain_signal"),
        "price_momentum_signal": sig("price_momentum_signal"),
        "relative_sector_momentum_signal": sig("relative_sector_momentum_signal"),
        "market_sensitivity_signal": sig("market_sensitivity_signal"),
        "lead_lag_signal": sig("lead_lag_signal"),
        "sentiment_overheating_signal": sig("sentiment_overheating_signal"),
        "price_status": stat("price_momentum_signal"),
        "relative_status": stat("relative_sector_momentum_signal"),
        "sensitivity_status": stat("market_sensitivity_signal"),
        "lead_lag_status": stat("lead_lag_signal"),
        "sentiment_status": stat("sentiment_overheating_signal"),
        "return_3m": basis_price.get("return_3m"),
        "return_3m_pct_display": basis_price.get("return_3m_pct_display"),
        "relative_return_vs_peer_3m": basis_rel.get("relative_return_vs_peer_3m"),
        "relative_return_vs_sox_3m": basis_rel.get("relative_return_vs_sox_3m"),
        "peer_rank_return_3m": basis_rel.get("peer_rank_return_3m"),
        "beta_semiconductor_peer_252d": basis_ms.get("beta_semiconductor_peer_252d"),
        "correlation_semiconductor_peer_252d": basis_ms.get("correlation_semiconductor_peer_252d"),
        "beta_sox_252d": basis_ms.get("beta_sox_252d"),
        "correlation_sox_252d": basis_ms.get("correlation_sox_252d"),
        "attention_source_status": basis_sent.get("attention_source_status"),
        "search_interest_status": basis_sent.get("search_interest_status"),
        "overheating_warning_flag": basis_sent.get("overheating_warning_flag"),
        "neglected_stock_flag": basis_sent.get("neglected_stock_flag"),
        "data_coverage": (packet.get("dma_inputs") or {}).get("data_coverage"),
        "missing_critical_count": (packet.get("dma_inputs") or {}).get("missing_critical_count"),
        "packet_json": (packet.get("output_files") or {}).get("packet_json"),
        "summary_json": (packet.get("output_files") or {}).get("summary_json"),
        "packet_md": (packet.get("output_files") or {}).get("packet_md"),
        "error": "",
    }


def run_market_agent_universe(field: str = "반도체", allow_failures: bool = False, filter_only: str = "") -> Dict[str, Any]:
    targets = _get_universe(field)
    if filter_only:
        targets = [t for t in targets if filter_only in t[0] or filter_only in t[1]]
    rows: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    label_counts: Counter[str] = Counter()
    print(f"[Market Agent Universe] field={field}")
    print(f"[Market Agent Universe] target_count={len(targets)}")
    print("=" * 100)
    for i, (company_dir, company, ticker) in enumerate(targets, 1):
        try:
            print(f"[{i}/{len(targets)}] {company} / company_dir={company_dir}")
            packet = run_market_agent(company_dir=company_dir, company=company, field=field, stock=ticker)
            row = _flatten_row(packet)
            rows.append(row)
            label_counts[str(packet.get("domain_label"))] += 1
            print(f"[OK] {company}: label={packet.get('domain_label')} signal={packet.get('domain_signal')} status={packet.get('status')}")
        except Exception as exc:
            err = {"company_dir": company_dir, "company": company, "ticker": ticker, "error": str(exc)}
            errors.append(err)
            rows.append({"company_dir": company_dir, "company": company, "ticker": ticker, "status": "ERROR", "error": str(exc)})
            print(f"[ERROR] {company}: {exc}")
            if not allow_failures:
                raise
        print("=" * 100)

    summary = {
        "agent": "market",
        "status": "MARKET_AGENT_UNIVERSE_READY" if not errors else "MARKET_AGENT_UNIVERSE_PARTIAL",
        "created_at": datetime.now().replace(microsecond=0).isoformat(),
        "field": field,
        "target_count": len(targets),
        "success_count": len(targets) - len(errors),
        "error_count": len(errors),
        "label_counts": dict(label_counts),
        "rows": rows,
        "errors": errors,
    }
    out_dir = Path("data") / field / "_sector_common" / "market"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "market_agent_universe_summary.json"
    csv_path = out_dir / "market_agent_universe_summary.csv"
    md_path = out_dir / "market_agent_universe_summary.md"
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    if rows:
        keys = list(rows[0].keys())
        for r in rows:
            for k in r.keys():
                if k not in keys:
                    keys.append(k)
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader(); w.writerows(rows)
    md_path.write_text(_render_universe_md(summary), encoding="utf-8")
    summary["output_files"] = {"summary_json": str(json_path).replace("\\", "/"), "summary_csv": str(csv_path).replace("\\", "/"), "summary_md": str(md_path).replace("\\", "/")}
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Market Agent Universe] status={summary['status']}")
    print(f"[Market Agent Universe] success_count={summary['success_count']} error_count={summary['error_count']}")
    print(f"[Market Agent Universe] summary={json_path}")
    return summary


def _render_universe_md(summary: Dict[str, Any]) -> str:
    lines = ["# Market Agent Universe Summary", ""]
    for k in ["status", "target_count", "success_count", "error_count"]:
        lines.append(f"- {k}: `{summary.get(k)}`")
    lines.append(f"- label_counts: `{summary.get('label_counts')}`")
    lines.append("")
    lines.append("## Scope")
    lines.append("- Market Agent는 market_normalized.json만 읽고 domain_label/domain_signal만 생성한다.")
    lines.append("- 최종 승인/부결, 매수/보유/매도, 목표주가/적정가는 생성하지 않는다.")
    lines.append("- 뉴스/search attention이 not_found이면 뉴스 부재가 아니라 source 부재로 해석한다.")
    lines.append("")
    lines.append("## Rows")
    cols = ["company", "status", "domain_label", "domain_signal", "price_momentum_signal", "relative_sector_momentum_signal", "market_sensitivity_signal", "lead_lag_signal", "sentiment_overheating_signal"]
    lines.append("| " + " | ".join(cols) + " |")
    lines.append("|" + "|".join(["---"] * len(cols)) + "|")
    for r in summary.get("rows") or []:
        lines.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(lines) + "\n"


def main_cli(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run Market Agent universe")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--allow-failures", action="store_true")
    parser.add_argument("--filter-only", default="")
    args = parser.parse_args(argv)
    run_market_agent_universe(field=args.field, allow_failures=args.allow_failures, filter_only=args.filter_only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
