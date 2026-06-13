from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from common.data_paths import company_agent_dir, rel_project_path
from data_intake.valuation_intake.runner import run_valuation_intake

from .advanced_valuation import build_advanced_valuation
from .dashboard_payload import build_dashboard_payload
from .data_loader import has_required_intake, intake_quality, load_context, valuation_dir
from .dcf import build_dcf, build_sensitivity
from .ml_overlay import build_ml_overlay
from .multiples import compute_peer_multiples
from .normalizer import latest_row, normalize_financials
from .reporter import build_report
from .scorecard import build_valuation_scorecard
from .prompts import (
    VALUATION_PROMPT_VERSION,
    VALUATION_SUMMARY_JSON_SCHEMA,
    build_valuation_prompt_preview,
)
from .schemas import ValuationResult
from .utils import read_json, write_json
from .validator import validate_valuation
from .wacc import compute_wacc


def _price_summary(price_rows: list[dict[str, Any]], shares_outstanding: Any = None) -> dict[str, Any]:
    # Avoid importing intake sources at valuation runtime except through runner.
    try:
        from data_intake.valuation_intake.sources import compute_price_summary
        return compute_price_summary(price_rows, shares_outstanding)
    except Exception:
        return {"price_rows": len(price_rows), "shares_outstanding": shares_outstanding}





def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _safe_rel(path: Path | str | None) -> str | None:
    if path is None:
        return None
    try:
        return rel_project_path(Path(path))
    except Exception:
        try:
            return str(Path(path))
        except Exception:
            return str(path)


def _read_json_safe(path: Path) -> dict[str, Any]:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {}
    except Exception:
        try:
            obj = json.loads(path.read_text(encoding="utf-8-sig"))
            return obj if isinstance(obj, dict) else {}
        except Exception:
            return {}


def _resolve_manifest_path(value: Any) -> Path | None:
    if value in (None, ""):
        return None
    text = str(value).strip().strip('"').strip("'")
    if not text:
        return None
    p = Path(text)
    if p.is_absolute():
        return p
    return _project_root() / p


def _iter_manifest_output_values(obj: dict[str, Any]) -> list[tuple[str, Any]]:
    out: list[tuple[str, Any]] = []
    for key in ("output_files", "outputs", "files", "input_files"):
        block = obj.get(key)
        if isinstance(block, dict):
            out.extend([(f"{key}.{k}", v) for k, v in block.items()])
    for key in ("all_csv_files", "csv_files", "input_csv_files"):
        block = obj.get(key)
        if isinstance(block, list):
            out.extend([(key, v) for v in block])
    return out


def _preview_csv(path: Path, max_rows: int = 5) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows: list[dict[str, Any]] = []
            total = 0
            for row in reader:
                total += 1
                if len(rows) < max_rows:
                    rows.append({k: row.get(k) for k in list(row.keys())[:30]})
        return {
            "type": "csv",
            "exists": True,
            "row_count": total,
            "columns": list(rows[0].keys()) if rows else (reader.fieldnames or []),
            "preview_rows": rows,
        }
    except Exception as exc:
        return {"type": "csv", "exists": path.exists(), "error": str(exc)}


def _preview_file(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _preview_csv(path)
    if suffix == ".json":
        obj = _read_json_safe(path)
        return {
            "type": "json",
            "exists": path.exists(),
            "top_level_keys": list(obj.keys())[:50] if isinstance(obj, dict) else [],
            "preview": {k: obj.get(k) for k in list(obj.keys())[:12]} if isinstance(obj, dict) else None,
        }
    if suffix in {".md", ".txt"}:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
            return {"type": suffix.lstrip('.'), "exists": True, "snippet": text[:1200]}
        except Exception as exc:
            return {"type": suffix.lstrip('.'), "exists": path.exists(), "error": str(exc)}
    return {"type": suffix.lstrip('.') or "file", "exists": path.exists(), "size_bytes": path.stat().st_size if path.exists() else None}


def _collect_agent_input_manifest_context(company_dir: str, *, preferred_agent: str = "valuation") -> dict[str, Any]:
    """Collect every *manifest.json under the company folder and expand output_files/outputs.

    This is the Agent-stage bridge requested for JB: prompts.py can later read this
    single context and then open the files listed inside each intake manifest's
    output_files/outputs block rather than reading only the manifest body.
    """
    out_dir = valuation_dir(company_dir)
    company_root = out_dir.parent
    manifests = sorted(company_root.glob("**/*manifest.json"))
    manifest_items: list[dict[str, Any]] = []
    for mp in manifests:
        # Avoid treating the current valuation-agent manifest from a previous run as input evidence.
        if mp.name == "valuation_agent_manifest.json":
            continue
        obj = _read_json_safe(mp)
        raw_outputs = _iter_manifest_output_values(obj)
        output_items: list[dict[str, Any]] = []
        seen: set[str] = set()
        for key, value in raw_outputs:
            vals = value if isinstance(value, list) else [value]
            for v in vals:
                p = _resolve_manifest_path(v)
                if p is None:
                    continue
                skey = str(p.resolve()) if p.exists() else str(p)
                if skey in seen:
                    continue
                seen.add(skey)
                output_items.append({
                    "key": key,
                    "path": _safe_rel(p),
                    "exists": p.exists(),
                    "suffix": p.suffix.lower(),
                })
        # If a manifest has no explicit output_files/outputs, expose the local folder files.
        if not output_items:
            for p in sorted(mp.parent.glob("*")):
                if p.is_file() and p.suffix.lower() in {".csv", ".json", ".md", ".txt", ".xlsx"}:
                    output_items.append({"key": "folder_scan", "path": _safe_rel(p), "exists": True, "suffix": p.suffix.lower()})
        preview_targets = [x for x in output_items if x.get("exists") and x.get("suffix") in {".csv", ".json", ".md", ".txt"}]
        previews: list[dict[str, Any]] = []
        for item in preview_targets[:8]:
            p = _resolve_manifest_path(item.get("path"))
            if p and p.exists():
                pv = _preview_file(p)
                pv.update({"key": item.get("key"), "path": item.get("path")})
                previews.append(pv)
        manifest_items.append({
            "manifest_name": mp.name,
            "agent_or_stage": mp.parent.parent.name if mp.parent.name == "intake" else mp.parent.name,
            "path": _safe_rel(mp),
            "status": obj.get("status"),
            "pipeline": obj.get("pipeline") or obj.get("agent"),
            "created_at": obj.get("created_at"),
            "output_file_count": len(output_items),
            "output_files": output_items,
            "content_preview_keys": list(obj.keys())[:30],
            "file_previews": previews,
        })
    valuation_manifest = next((m for m in manifest_items if m.get("manifest_name") == "valuation_intake_manifest.json"), None)
    return {
        "bridge_version": "agent_manifest_output_files_bridge_v1.0",
        "agent": "valuation_agent",
        "preferred_intake_manifest": "valuation_intake_manifest.json",
        "company_root": _safe_rel(company_root),
        "input_manifest_count": len(manifest_items),
        "valuation_intake_manifest_found": bool(valuation_manifest),
        "valuation_intake_output_file_count": (valuation_manifest or {}).get("output_file_count", 0),
        "manifests": manifest_items,
    }


def _find_output_by_key(ctx: dict[str, Any], key_terms: Sequence[str]) -> str | None:
    terms = [str(x).lower() for x in key_terms]
    for manifest in ctx.get("manifests", []) or []:
        if manifest.get("manifest_name") != "valuation_intake_manifest.json":
            continue
        for item in manifest.get("output_files", []) or []:
            hay = f"{item.get('key','')} {item.get('path','')}".lower()
            if all(t in hay for t in terms) and item.get("exists"):
                return item.get("path")
    return None


def _csv_count(path_value: str | None) -> dict[str, Any]:
    p = _resolve_manifest_path(path_value)
    if not p or not p.exists():
        return {"path": path_value, "exists": False}
    pv = _preview_csv(p, max_rows=1)
    return {"path": _safe_rel(p), "exists": True, "row_count": pv.get("row_count"), "columns": pv.get("columns")}


def _build_valuation_csv_input_context(company_dir: str, manifest_context: dict[str, Any]) -> dict[str, Any]:
    out_dir = valuation_dir(company_dir)
    i = out_dir / "intake"
    key_files = {
        "normalized_financials_csv": _find_output_by_key(manifest_context, ["normalized", "financials"]) or _safe_rel(i / "valuation_normalized_financials.csv"),
        "price_history_csv": _find_output_by_key(manifest_context, ["price", "history"]) or _safe_rel(i / "valuation_price_history.csv"),
        "raw_dart_accounts_csv": _find_output_by_key(manifest_context, ["raw", "dart", "accounts"]) or _safe_rel(i / "valuation_raw_dart_accounts.csv"),
        "share_count_csv": _find_output_by_key(manifest_context, ["share", "count"]) or _safe_rel(i / "valuation_share_count.csv"),
        "peer_multiples_csv": _find_output_by_key(manifest_context, ["peer", "multiples"]) or _safe_rel(i / "valuation_peer_multiples.csv"),
        "market_snapshot_csv": _find_output_by_key(manifest_context, ["market", "snapshot", "csv"]) or _safe_rel(i / "valuation_market_snapshot.csv"),
        "fair_value_range_json": _find_output_by_key(manifest_context, ["fair", "value", "range"]) or _safe_rel(i / "valuation_fair_value_range.json"),
        "dilution_json": _find_output_by_key(manifest_context, ["dilution", "json"]) or _safe_rel(i / "valuation_dilution.json"),
    }
    return {
        "csv_enrichment_version": "valuation_agent_manifest_csv_bridge_v1.0",
        "key_input_files": key_files,
        "csv_file_diagnostics": {k: _csv_count(v) for k, v in key_files.items() if str(v or "").lower().endswith(".csv")},
    }


def _md_from_packet(packet: dict[str, Any]) -> str:
    lines = [f"# Valuation Agent Packet - {packet.get('company')}", ""]
    lines.append(f"- status: {packet.get('status')}")
    lines.append(f"- domain_label: {packet.get('domain_label')}")
    lines.append(f"- domain_signal: {packet.get('domain_signal')}")
    lines.append(f"- decision_candidate: {packet.get('decision_candidate')}")
    lines.append(f"- final_decision_owner: {packet.get('final_decision_owner')}")
    lines.append("")
    lines.append("## Summary")
    lines.append(str(packet.get('summary') or ''))
    lines.append("")
    lines.append("## Agent Input Manifest Context")
    ctx = packet.get('agent_input_manifest_context') or {}
    lines.append(f"- input_manifest_count: {ctx.get('input_manifest_count')}")
    lines.append(f"- valuation_intake_manifest_found: {ctx.get('valuation_intake_manifest_found')}")
    lines.append(f"- valuation_intake_output_file_count: {ctx.get('valuation_intake_output_file_count')}")
    lines.append("")
    lines.append("## Claims")
    for c in packet.get('claims') or []:
        lines.append(f"- {c.get('claim_id')}: {c.get('text')}")
    return "\n".join(lines).strip() + "\n"


def _safe_float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _fmt_pct(value: Any) -> str:
    num = _safe_float(value)
    if num is None:
        return "해당 없음"
    return f"{num * 100:.2f}%"


def _fmt_money(value: Any) -> str:
    num = _safe_float(value)
    if num is None:
        return "해당 없음"
    return f"{num:,.0f}원"


def _valuation_domain_signal(validation_status: str, dcf: dict[str, Any], scorecard: dict[str, Any] | None = None) -> dict[str, Any]:
    """JB screening label, not a stock recommendation and not a final approval decision."""
    status = str(validation_status or "").upper()
    upside = _safe_float(dcf.get("upside_downside_pct"))
    score = _safe_float((scorecard or {}).get("score"))
    if status not in {"PASS", "OK", "PASS_WITH_WARNINGS"}:
        return {
            "domain_label": "insufficient",
            "domain_signal": 0.0,
            "decision_candidate": "유보·보완요청 후보",
            "signal_reason": "valuation validation status가 PASS 계열이 아니므로 보수적으로 보완요청 후보로 둡니다.",
        }
    points = 0.0
    reasons: list[str] = []
    if upside is not None:
        if upside >= 0.20:
            points += 0.35
            reasons.append("DCF/가치범위 기준 안전마진이 20% 이상입니다.")
        elif upside >= 0.05:
            points += 0.15
            reasons.append("현재가 대비 가치평가 여력이 일부 확인됩니다.")
        elif upside <= -0.20:
            points -= 0.35
            reasons.append("현재가가 가치평가 범위 대비 부담입니다.")
        elif upside <= -0.05:
            points -= 0.15
            reasons.append("가치평가상 소폭 부담이 있습니다.")
    else:
        reasons.append("DCF 괴리율이 산출되지 않아 peer/fair value 보조 신호를 함께 확인해야 합니다.")
    if score is not None:
        if score >= 72:
            points += 0.30
            reasons.append("Valuation scorecard가 우호 구간입니다.")
        elif score >= 58:
            points += 0.10
            reasons.append("Valuation scorecard가 중립 이상입니다.")
        elif score < 45:
            points -= 0.25
            reasons.append("Valuation scorecard가 보수 검토 구간입니다.")
    points = max(-1.0, min(1.0, points))
    if points >= 0.35:
        label = "positive"
        candidate = "승인 후보"
    elif points >= 0.10:
        label = "neutral"
        candidate = "조건부 승인 후보"
    elif points <= -0.35:
        label = "critical"
        candidate = "부결 후보"
    elif points < -0.10:
        label = "caution"
        candidate = "유보·보완요청 후보"
    else:
        label = "neutral"
        candidate = "유보·보완요청 후보"
    return {
        "domain_label": label,
        "domain_signal": round(points, 4),
        "decision_candidate": candidate,
        "signal_reason": " ".join(reasons) or "복수 valuation 지표가 중립권입니다.",
    }


_STOCK_LABEL_REPLACEMENTS = {
    "매수": "가치평가 우호",
    "보유": "가치평가 중립",
    "매도": "가치평가 부담",
    "BUY": "POSITIVE",
    "HOLD": "NEUTRAL",
    "SELL": "CAUTION",
    "투자의견": "심사 보조의견",
    "목표가": "적정가 범위",
}


def _sanitize_stock_recommendation_text(text: str) -> str:
    out = text
    for old, new in _STOCK_LABEL_REPLACEMENTS.items():
        out = out.replace(old, new)
    return out


def _sanitize_stock_recommendations(obj: Any) -> Any:
    if isinstance(obj, str):
        return _sanitize_stock_recommendation_text(obj)
    if isinstance(obj, list):
        return [_sanitize_stock_recommendations(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _sanitize_stock_recommendations(v) for k, v in obj.items()}
    return obj


def run_valuation(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    auto_intake: bool = False,
    skip_network: bool = False,
    years: int = 5,
    as_of_date: str | None = None,
) -> dict[str, Any]:
    print(f"[Valuation Agent] 시작: {company} / {company_dir}")
    agent_input_manifest_context = _collect_agent_input_manifest_context(company_dir, preferred_agent="valuation")
    valuation_csv_input_context = _build_valuation_csv_input_context(company_dir, agent_input_manifest_context)
    print(f"[Valuation Agent] input manifests: {agent_input_manifest_context.get('input_manifest_count')}")
    print(f"[Valuation Agent] valuation_intake_manifest: {'FOUND' if agent_input_manifest_context.get('valuation_intake_manifest_found') else 'MISSING'}")
    key_files = valuation_csv_input_context.get('key_input_files') or {}
    print("[Valuation Agent] valuation_csv_inputs: " + ", ".join(f"{k}={v}" for k, v in key_files.items() if v))
    if auto_intake:
        quality = intake_quality(company_dir, as_of_date=as_of_date)
        needs_intake = (not has_required_intake(company_dir)) or quality.get("financial_rows", 0) == 0
        # 가격 CSV가 없거나 비어 있으면 valuation 자체 검증/대시보드 품질이 크게 떨어지므로
        # 기존 finance/market 산출물을 읽지 말고 valuation-intake를 한 번 더 실행해 자체 데이터를 복구합니다.
        if quality.get("price_rows_loaded", 0) == 0 and not skip_network:
            needs_intake = True
        if needs_intake:
            print(f"[Valuation Agent] intake 보강 필요 → valuation-intake 자동 실행: {quality}")
            run_valuation_intake(company_dir=company_dir, company=company, field=field, years=years, skip_network=skip_network)

    context = load_context(company_dir, company, as_of_date=as_of_date)
    dilution = getattr(context, "dilution", {}) or {}
    peer_multiples_summary = getattr(context, "peer_multiples_summary", {}) or {}
    fair_value_range = getattr(context, "fair_value_range", {}) or {}
    # Keep DCF assumptions synchronized with valuation-intake price/share summary.
    if context.price_summary:
        for k in ("latest_close", "market_cap", "shares_outstanding"):
            if context.assumptions.get(k) in (None, "") and context.price_summary.get(k) is not None:
                context.assumptions[k] = context.price_summary.get(k)
    normalized = normalize_financials(context.financials)
    latest = latest_row(normalized)
    wacc = compute_wacc(latest, context.assumptions)
    dcf = build_dcf(normalized, context.assumptions, wacc)
    sensitivity = build_sensitivity(dcf)
    peer = compute_peer_multiples(context.peers, peer_multiples_summary=peer_multiples_summary)
    price_summary = _price_summary(context.price_history, context.assumptions.get("shares_outstanding"))
    # If the CSV could not be loaded but valuation-intake created a summary JSON, use it rather than
    # producing a false NO_PRICE_HISTORY warning.  Full price rows remain preferred for charts.
    if (not context.price_history or price_summary.get("price_rows", 0) == 0) and context.price_summary:
        price_summary = {**context.price_summary, **{k: v for k, v in price_summary.items() if v not in (None, 0)}}
    # Attach share/market-cap assumptions collected by valuation-intake.
    if context.assumptions.get("shares_outstanding") is not None:
        price_summary["shares_outstanding"] = context.assumptions.get("shares_outstanding")
    if context.assumptions.get("market_cap") is not None:
        price_summary["market_cap"] = context.assumptions.get("market_cap")
    ml = build_ml_overlay(
        normalized,
        peer.get("peer_rows") or context.peers,
        price_summary,
        peer_comps=peer,
        reference_universe=getattr(context, "reference_universe", []) or [],
        company_dir=company_dir,
        company=company,
    )
    advanced = build_advanced_valuation(
        normalized=normalized,
        dcf=dcf,
        peer=peer,
        price_summary=price_summary,
        wacc=wacc,
        reference_summary=getattr(context, "reference_summary", {}) or {},
        market_snapshot=getattr(context, "market_snapshot", {}) or {},
    )

    out_dir = valuation_dir(company_dir)
    workbook_path = out_dir / f"{company_dir}_valuation_workbook.xlsx"
    metrics_path = out_dir / f"{company_dir}_valuation_metrics.json"
    dashboard_path = out_dir / f"{company_dir}_dashboard_payload.json"
    validation_path = out_dir / f"{company_dir}_valuation_validation.json"
    report_path = out_dir / f"{company_dir}_valuation_report.md"
    source_map_path = out_dir / f"{company_dir}_source_map.json"

    validation_pre = validate_valuation(context, normalized, wacc, dcf)
    scorecard = build_valuation_scorecard(
        dcf=dcf,
        peer=peer,
        ml=ml,
        price_summary=price_summary,
        reference_summary=getattr(context, "reference_summary", {}) or {},
        validation=validation_pre,
        advanced=advanced,
        dilution=dilution,
        fair_value_range=fair_value_range,
    )
    dashboard = build_dashboard_payload(
        company_dir, company, normalized, wacc, dcf, peer, ml, validation_pre,
        price_history=context.price_history,
        price_summary=price_summary,
        reference_universe=getattr(context, "reference_universe", []) or [],
        reference_focus=getattr(context, "reference_focus", []) or [],
        reference_summary=getattr(context, "reference_summary", {}) or {},
        scorecard=scorecard,
        advanced=advanced,
        dilution=dilution,
        peer_multiples_summary=peer_multiples_summary,
        fair_value_range=fair_value_range,
    )
    workbook_existed_before = workbook_path.exists()
    workbook_policy = {
        "write_enabled": False,
        "status": "PRESERVED_EXISTING_WORKBOOK" if workbook_existed_before else "SKIPPED_WORKBOOK_WRITE",
        "note": "Valuation workbook xlsx files are never created, overwritten, or modified by the pipeline.",
    }
    print(
        "[Valuation Agent] workbook write skipped: "
        f"{workbook_policy['status']} ({workbook_path})"
    )
    validation_workbook_path = workbook_path if workbook_path.exists() else None
    validation = validate_valuation(context, normalized, wacc, dcf, workbook_path=validation_workbook_path)
    scorecard = build_valuation_scorecard(
        dcf=dcf,
        peer=peer,
        ml=ml,
        price_summary=price_summary,
        reference_summary=getattr(context, "reference_summary", {}) or {},
        validation=validation,
        advanced=advanced,
        dilution=dilution,
        fair_value_range=fair_value_range,
    )
    domain_signal = _valuation_domain_signal(str(validation.get("status") or validation_pre.get("status")), dcf, scorecard)
    dashboard = build_dashboard_payload(
        company_dir, company, normalized, wacc, dcf, peer, ml, validation,
        price_history=context.price_history,
        price_summary=price_summary,
        reference_universe=getattr(context, "reference_universe", []) or [],
        reference_focus=getattr(context, "reference_focus", []) or [],
        reference_summary=getattr(context, "reference_summary", {}) or {},
        scorecard=scorecard,
        advanced=advanced,
        dilution=dilution,
        peer_multiples_summary=peer_multiples_summary,
        fair_value_range=fair_value_range,
    )
    metrics = {
        "agent": "valuation",
        "company_dir": company_dir,
        "company": company,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "data_cutoff_applied": ((context.source_map.get("loader_diagnostics") or {}).get("data_cutoff_applied") if isinstance(context.source_map, dict) else None),
        "data_principle": "valuation_agent reads valuation_intake_manifest.json and expands its outputs/output_files; finance_agent outputs are not used as valuation source.",
        "agent_input_manifest_context": agent_input_manifest_context,
        "valuation_csv_input_context": valuation_csv_input_context,
        "wacc": wacc,
        "dcf": dcf,
        "sensitivity": sensitivity,
        "peer_comps": peer,
        "price_summary": price_summary,
        "ml_overlay": ml,
        "reference_universe_summary": getattr(context, "reference_summary", {}) or {},
        "reference_universe_focus_rows": getattr(context, "reference_focus", []) or [],
        "workbook_write_policy": workbook_policy,
        "validation_status": validation.get("status"),
        "scorecard": scorecard,
        "advanced_valuation": advanced,
        "dilution": dilution,
        "peer_multiples_summary": peer_multiples_summary,
        "fair_value_range": fair_value_range,
        "market_snapshot": getattr(context, "market_snapshot", {}) or {},
        "prompt_version": VALUATION_PROMPT_VERSION,
        "domain_label": domain_signal["domain_label"],
        "domain_signal": domain_signal["domain_signal"],
        "decision_candidate": domain_signal["decision_candidate"],
        "signal_reason": domain_signal["signal_reason"],
        "is_final_decision": False,
        "final_decision_owner": "Auditor Step 4 and Chair",
        "forbidden_stock_recommendation_policy": "NO_STOCK_RECOMMENDATION_LABELS",
        "affiliate_implications": {
            "jb_asset_management": [
                "PER/PBR/EV_EBITDA와 fair value range는 포트폴리오 편입 가격 부담 및 비중 제한 검토의 보조 신호입니다.",
                "유동성·리스크 최종 판단은 Liquidity/Risk Agent와 Auditor가 함께 검토합니다.",
            ],
            "jb_investment": [
                "희석률·overhang·exit multiple은 전략투자 회수 가능성 및 투자조건 조정의 보조 신호입니다.",
                "기술성·사업화 최종 판단은 Tech/Customer/Macro 결과와 결합해야 합니다.",
            ],
            "jb_financial_group": [
                "밸류에이션 부담 또는 데이터 공백은 그룹 배분 및 공동검토 조건으로 전달됩니다.",
            ],
        },
    }
    metrics = _sanitize_stock_recommendations(metrics)
    price_summary_for_claim = price_summary or {}
    chair_json = {
        "agent": "valuation",
        "company_dir": company_dir,
        "company": company,
        "domain_label": domain_signal["domain_label"],
        "domain_signal": domain_signal["domain_signal"],
        "decision_candidate": domain_signal["decision_candidate"],
        "is_final_decision": False,
        "final_decision_owner": "Auditor Step 4 and Chair",
        "agent_input_manifest_context": agent_input_manifest_context,
        "valuation_csv_input_context": valuation_csv_input_context,
        "summary": (
            f"{company} Valuation Agent는 독립 DART·주가·발행주식 수 intake 기반으로 "
            f"WACC {_fmt_pct(wacc.get('wacc'))}, DCF 내재주가 {_fmt_money(dcf.get('implied_price'))}, "
            f"현재가 대비 괴리율 {_fmt_pct(dcf.get('upside_downside_pct'))}, "
            f"P/S {peer.get('target_psr', '해당 없음')}배, "
            f"보조 가치평가 스코어 {scorecard.get('score', '해당 없음')}/100, "
            f"가치범위 중앙값 {((advanced.get('football_field') or {}).get('base_price') or '해당 없음')}원을 산출했습니다."
        ),
        "claims": [
            {
                "claim_id": "VAL_RUNNER_DCF",
                "text": (
                    f"{company}의 DCF 내재주가는 {_fmt_money(dcf.get('implied_price'))}이고 "
                    f"현재가 대비 괴리율은 {_fmt_pct(dcf.get('upside_downside_pct'))}입니다."
                ),
                "evidence_ids": ["VAL_RUNNER_METRICS"],
            },
            {
                "claim_id": "VAL_RUNNER_PRICE",
                "text": (
                    f"{company}의 valuation 전용 주가 데이터는 {price_summary_for_claim.get('price_rows', '해당 없음')}행이며 "
                    f"시가총액은 {_fmt_money(price_summary_for_claim.get('market_cap'))}입니다."
                ),
                "evidence_ids": ["VAL_RUNNER_PRICE"],
            },
            {
                "claim_id": "VAL_RUNNER_PSR_UNIVERSE",
                "text": (
                    f"{company}의 P/S는 {peer.get('target_psr', '해당 없음')}배이고, "
                    f"비교 피어 P/S 중앙값은 {peer.get('median_psr', '해당 없음')}배입니다. "
                    f"208개 reference universe 행 수는 {(getattr(context, 'reference_summary', {}) or {}).get('reference_universe_rows', '해당 없음')}개입니다."
                ),
                "evidence_ids": ["VAL_RUNNER_PSR", "VAL_RUNNER_REFERENCE_UNIVERSE"],
            },
            {
                "claim_id": "VAL_RUNNER_ADVANCED",
                "text": (
                    f"{company}의 다중 가치평가 교차검증은 가치범위표, 역산 DCF, 오너 이익/EPV를 포함하며 "
                    f"종합 가치평가 점수는 {advanced.get('advanced_valuation_score', '해당 없음')}/100입니다."
                ),
                "evidence_ids": ["VAL_RUNNER_ADVANCED"],
            },
            {
                "claim_id": "VAL_RUNNER_SCORECARD",
                "text": (
                    f"{company}의 Valuation 보조 스코어는 {scorecard.get('score', '해당 없음')}/100이며 "
                    f"라벨은 {scorecard.get('label_kr', '해당 없음')}입니다."
                ),
                "evidence_ids": ["VAL_RUNNER_SCORECARD"],
            },
        ],
        "evidences": [
            {
                "evidence_id": "VAL_RUNNER_METRICS",
                "source_type": "valuation_metrics_json",
                "source_name": f"{company_dir}_valuation_metrics.json",
                "snippet": (
                    f"WACC={_fmt_pct(wacc.get('wacc'))}, DCF 내재주가={_fmt_money(dcf.get('implied_price'))}, "
                    f"현재가 대비 괴리율={_fmt_pct(dcf.get('upside_downside_pct'))}, validation={validation.get('status')}."
                ),
            },
            {
                "evidence_id": "VAL_RUNNER_PRICE",
                "source_type": "valuation_price_history",
                "source_name": "valuation_price_history.csv / price_summary",
                "snippet": (
                    f"price_rows={price_summary_for_claim.get('price_rows', '해당 없음')}, "
                    f"market_cap={_fmt_money(price_summary_for_claim.get('market_cap'))}, "
                    f"shares_outstanding={price_summary_for_claim.get('shares_outstanding', '해당 없음')}."
                ),
            },
            {
                "evidence_id": "VAL_RUNNER_PSR",
                "source_type": "valuation_peer_input",
                "source_name": "valuation_peer_input.csv / peer_comps",
                "snippet": (
                    f"target_psr={peer.get('target_psr', '해당 없음')}, median_psr={peer.get('median_psr', '해당 없음')}, "
                    f"psr_signal={peer.get('psr_signal_kr', '해당 없음')}."
                ),
            },
            {
                "evidence_id": "VAL_RUNNER_REFERENCE_UNIVERSE",
                "source_type": "valuation_reference_universe",
                "source_name": "valuation_reference_universe_208.csv / valuation_reference_universe_summary.json",
                "snippet": (
                    f"reference_universe_rows={(getattr(context, 'reference_summary', {}) or {}).get('reference_universe_rows', '해당 없음')}, "
                    f"target_peer_group={(getattr(context, 'reference_summary', {}) or {}).get('target_peer_group', '해당 없음')}."
                ),
            },
            {
                "evidence_id": "VAL_RUNNER_ADVANCED",
                "source_type": "advanced_valuation",
                "source_name": f"{company_dir}_valuation_metrics.json / advanced_valuation",
                "snippet": (
                    f"advanced_score={advanced.get('advanced_valuation_score', '해당 없음')}, "
                    f"valuation_range={(advanced.get('football_field') or {})}, "
                    f"reverse_dcf={(advanced.get('reverse_dcf') or {})}"
                ),
            },
            {
                "evidence_id": "VAL_RUNNER_SCORECARD",
                "source_type": "valuation_scorecard",
                "source_name": f"{company_dir}_valuation_metrics.json / scorecard",
                "snippet": (
                    f"score={scorecard.get('score', '해당 없음')}, "
                    f"label={scorecard.get('label_kr', '해당 없음')}, "
                    f"method={scorecard.get('method_kr', 'DCF/PSR/품질/Universe/유동성/검증')}"
                ),
            },
        ],
    }

    source_map = {
        "company_dir": company_dir,
        "company": company,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "data_cutoff_applied": ((context.source_map.get("loader_diagnostics") or {}).get("data_cutoff_applied") if isinstance(context.source_map, dict) else None),
        "input_source_map": context.source_map,
        "agent_input_manifest_context": agent_input_manifest_context,
        "valuation_csv_input_context": valuation_csv_input_context,
        "workbook_write_policy": workbook_policy,
        "output_files": {
            "workbook_xlsx": rel_project_path(workbook_path),
            "metrics_json": rel_project_path(metrics_path),
            "dashboard_payload_json": rel_project_path(dashboard_path),
            "validation_json": rel_project_path(validation_path),
            "report_md": rel_project_path(report_path),
        },
    }
    chair_json = _sanitize_stock_recommendations(chair_json)
    report = _sanitize_stock_recommendation_text(build_report(company, company_dir, metrics, validation))
    write_json(metrics_path, metrics)
    write_json(dashboard_path, dashboard)
    write_json(validation_path, validation)
    write_json(source_map_path, source_map)
    report_path.write_text(report, encoding="utf-8")

    packet_path = out_dir / "valuation_agent_packet.json"
    compat_packet_path = out_dir / f"{company_dir}_valuation_agent_packet.json"
    summary_path = out_dir / "valuation_agent_summary.json"
    manifest_path = out_dir / "valuation_agent_manifest.json"
    packet_md_path = out_dir / f"{company_dir}_valuation_agent_packet.md"
    packet = {
        **chair_json,
        "status": str(validation.get("status")),
        "valuation_metrics_file": rel_project_path(metrics_path),
        "valuation_report_file": rel_project_path(report_path),
        "validation_file": rel_project_path(validation_path),
        "source_map_file": rel_project_path(source_map_path),
        "decision_label_scope": "valuation_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair",
    }
    summary_json = {
        "agent": "valuation_agent",
        "company_dir": company_dir,
        "company": company,
        "status": str(validation.get("status")),
        "domain_label": domain_signal["domain_label"],
        "domain_signal": domain_signal["domain_signal"],
        "decision_candidate": domain_signal["decision_candidate"],
        "summary": packet.get("summary"),
        "agent_input_manifest_count": agent_input_manifest_context.get("input_manifest_count"),
        "valuation_intake_manifest_found": agent_input_manifest_context.get("valuation_intake_manifest_found"),
    }
    output_files = source_map["output_files"] | {
        "source_map_json": rel_project_path(source_map_path),
        "valuation_agent_packet_json": rel_project_path(packet_path),
        "compat_valuation_agent_packet_json": rel_project_path(compat_packet_path),
        "valuation_agent_summary_json": rel_project_path(summary_path),
        "valuation_agent_manifest_json": rel_project_path(manifest_path),
        "valuation_agent_packet_md": rel_project_path(packet_md_path),
    }
    manifest_json = {
        "agent": "valuation_agent",
        "status": str(validation.get("status")),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "agent_input_manifest_context": agent_input_manifest_context,
        "valuation_csv_input_context": valuation_csv_input_context,
        "decision_label_scope": "valuation_agent_domain_signal_only__approval_labels_reserved_for_auditor_and_chair",
        "output_files": output_files,
    }
    write_json(packet_path, packet)
    write_json(compat_packet_path, packet)
    write_json(summary_path, summary_json)
    write_json(manifest_path, manifest_json)
    packet_md_path.write_text(_md_from_packet(packet), encoding="utf-8")

    result = ValuationResult(
        company_dir=company_dir,
        company=company,
        status=str(validation.get("status")),
        metrics=metrics,
        dashboard_payload=dashboard,
        validation=validation,
        output_files=output_files,
    )
    print(f"[Valuation Agent] 완료: status={result.status}")
    print(f"[Valuation Agent] workbook={workbook_path} ({workbook_policy['status']})")
    return {
        "agent": "valuation",
        "company_dir": company_dir,
        "company": company,
        "status": result.status,
        "domain_label": domain_signal["domain_label"],
        "domain_signal": domain_signal["domain_signal"],
        "decision_candidate": domain_signal["decision_candidate"],
        "chair_json": chair_json,
        "_audit_packet": chair_json,
        "metrics": metrics,
        "dashboard_payload": dashboard,
        "validation": validation,
        "output_files": output_files,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Independent Valuation Agent")
    parser.add_argument("--company-dir", required=False)
    parser.add_argument("--company", required=False)
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--show-schema", action="store_true", help="Print Valuation Agent JSON schema and exit.")
    parser.add_argument("--show-prompt", action="store_true", help="Print Valuation Agent system/user prompt preview and exit.")
    parser.add_argument("--years", type=int, default=5)
    parser.add_argument("--as-of-date", default=None, help="Use only valuation intake rows on or before this date/month/year, e.g. 2025-06-30 or 2025-06.")
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--auto-intake", action="store_true", help="Run valuation-intake first only when explicitly requested.")
    parser.add_argument("--no-auto-intake", action="store_true", help="Deprecated; auto-intake is off by default in JB agent stage.")
    args = parser.parse_args(argv)
    if args.show_schema:
        import json
        print(json.dumps(VALUATION_SUMMARY_JSON_SCHEMA, ensure_ascii=False, indent=2))
        return 0
    if args.show_prompt:
        import json
        preview = build_valuation_prompt_preview(company_name=args.company or "네패스", field=args.field)
        print(json.dumps(preview, ensure_ascii=False, indent=2))
        return 0
    if not args.company_dir or not args.company:
        parser.error("--company-dir and --company are required unless --show-schema or --show-prompt is used")
    run_valuation(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        years=args.years,
        as_of_date=args.as_of_date,
        skip_network=args.skip_network,
        auto_intake=bool(args.auto_intake and not args.no_auto_intake),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
