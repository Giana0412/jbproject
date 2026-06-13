# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Valuation Agent output into JB Business affiliate fit.

This module is deterministic post-processing only.  It does not recollect KRX,
DART, peer, or dilution data.  It reads the already-created Valuation Agent
metrics packet and injects compact, Auditor-readable bridge blocks into the JB
Business packet so that:

- JB자산운용 can use fair-value range, peer-multiple gap, and dilution burden as
  portfolio-entry price burden / weight-limit support.
- JB인베스트먼트 can use dilution, overhang, exit multiple, and valuation impact
  as strategic-investment term-sheet / recovery-feasibility support.
- JB금융지주 can use valuation burden, data gaps, and proxy-quality notes as
  group-allocation and joint-review signals.

The output remains a specialist bridge.  It never issues a final approval,
rejection, investment opinion, or price recommendation.
"""

import json
import math
from pathlib import Path
from typing import Any, Mapping

try:
    from common.data_paths import (
        DATA_DIR,
        KNOWN_COMPANY_DIR_TO_NAME,
        company_name,
        company_slug,
        normalize_field_name,
        safe_name,
    )
    from common.output_paths import rel_project_path
except Exception:  # pragma: no cover
    DATA_DIR = Path.cwd() / "data"
    KNOWN_COMPANY_DIR_TO_NAME: dict[str, str] = {}

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        text = str(value or default or "output").replace("/", "_").replace("\\", "_")
        return text or default

    def company_slug(value: Any, default: str | None = None) -> str:
        return safe_name(value or default or "company")

    def company_name(value: Any) -> str:
        return safe_name(value or "company")

    def rel_project_path(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(Path.cwd().resolve()))
        except Exception:
            return str(path)

try:
    from .schemas import (
        APPROVE_CANDIDATE,
        CONDITIONAL_CANDIDATE,
        REJECT_CANDIDATE,
        SUPPLEMENT_REQUEST_CANDIDATE,
        candidate_label_ko,
    )
except Exception:  # pragma: no cover
    APPROVE_CANDIDATE = "approve_candidate"
    CONDITIONAL_CANDIDATE = "conditional_candidate"
    SUPPLEMENT_REQUEST_CANDIDATE = "supplement_request_candidate"
    REJECT_CANDIDATE = "reject_candidate"

    def candidate_label_ko(value: str) -> str:
        return {
            APPROVE_CANDIDATE: "승인 후보",
            CONDITIONAL_CANDIDATE: "조건부 승인 후보",
            SUPPLEMENT_REQUEST_CANDIDATE: "유보·보완요청 후보",
            REJECT_CANDIDATE: "부결 후보",
        }.get(value, value)

BRIDGE_METRIC_NAME = "valuation_bridge"
VALUATION_AGENT_KEY = "valuation"
ASSET_MANAGEMENT_AFFILIATES = ("JB자산운용",)
INVESTMENT_AFFILIATES = ("JB인베스트먼트",)
GROUP_AFFILIATES = ("JB금융지주",)
BANK_AFFILIATES = ("전북은행", "광주은행")
CAPITAL_AFFILIATES = ("JB우리캐피탈",)

METHODOLOGY_BASIS = [
    {
        "id": "PEER_MULTIPLE_RELATIVE_VALUATION",
        "title": "Peer multiple relative valuation",
        "bridge_use": "PER/PBR/EV_EBITDA proxy와 peer median을 포트폴리오 가격부담·전략투자 회수가능성 보조 신호로만 사용한다.",
    },
    {
        "id": "DILUTION_OVERHANG_CHECK",
        "title": "Dilution and overhang check",
        "bridge_use": "CB/BW/유상증자/스톡옵션 잠재신주수와 overhang은 투자조건 조정·보완자료 요청 신호로 연결한다.",
    },
    {
        "id": "FAIR_VALUE_RANGE_PROXY",
        "title": "Fair value range proxy",
        "bridge_use": "하단/상단 fair value range는 비중 제한·가격부담 점검용이며 최종 가격 판단이나 투자 권유로 사용하지 않는다.",
    },
]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _str_list(value: Any) -> list[str]:
    out: list[str] = []
    for item in _as_list(value):
        text = str(item or "").strip()
        if text and text not in out:
            out.append(text)
    return out


def _append_unique(items: list[Any], value: Any) -> None:
    if value and value not in items:
        items.append(value)


def _remove_values(values: Any, targets: set[str]) -> list[Any]:
    out: list[Any] = []
    lowered_targets = {t.lower() for t in targets}
    for value in _as_list(values):
        text = str(value or "")
        lowered = text.lower()
        if text in targets or lowered in lowered_targets:
            continue
        if "valuation" in lowered and ("summary 없음" in text or "summary missing" in lowered):
            continue
        out.append(value)
    return out


def _deep_get(data: Mapping[str, Any] | None, path: str, default: Any = None) -> Any:
    cur: Any = data or {}
    for part in path.split("."):
        if isinstance(cur, Mapping) and part in cur:
            cur = cur.get(part)
        else:
            return default
    return cur


def _first_present(*values: Any, default: Any = None) -> Any:
    for value in values:
        if value is not None and value != "":
            return value
    return default


def _to_float(value: Any, default: float | None = None) -> float | None:
    if value in (None, ""):
        return default
    try:
        number = float(value)
    except Exception:
        return default
    if math.isnan(number) or math.isinf(number):
        return default
    return number


def _clamp(value: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def _score_to_signal(score: Any, default: float = 0.0) -> float:
    value = _to_float(score)
    if value is None:
        return default
    return round(_clamp((value - 50.0) / 50.0), 4)


def _field_dir(field: str) -> Path:
    return DATA_DIR / safe_name(normalize_field_name(field or "반도체", "반도체"), "반도체")


def _folder_candidates(company_dir: str, company: str) -> list[str]:
    values = [
        company,
        company_dir,
        company_name(company),
        company_name(company_dir),
        company_slug(company),
        company_slug(company_dir),
        KNOWN_COMPANY_DIR_TO_NAME.get(company_dir, ""),
    ]
    out: list[str] = []
    for value in values:
        text = str(value or "").strip()
        if text and text not in out:
            out.append(text)
        safe = safe_name(text, text or "company")
        if safe and safe not in out:
            out.append(safe)
    return out


def infer_valuation_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    """Find Valuation Agent metrics packet using canonical and fallback paths."""

    root = _field_dir(field)
    candidates: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "valuation"
        for stem in [
            safe_name(company_dir, company_dir),
            company_slug(company_dir),
            company_slug(company),
            safe_name(company, company),
        ]:
            if stem:
                candidates.append(base / f"{stem}_valuation_metrics.json")
        candidates.extend([
            base / "valuation_metrics.json",
            base / "valuation_agent_packet.json",
            base / "valuation_agent_summary.json",
        ])

    for candidate in candidates:
        if candidate.exists():
            return candidate

    tokens = {str(company_dir or "").strip(), str(company or "").strip(), company_slug(company_dir), company_slug(company)}
    tokens = {t for t in tokens if t}
    if root.exists():
        for path in root.rglob("valuation/*_valuation_metrics.json"):
            try:
                payload = _read_json(path)
            except Exception:
                continue
            payload_tokens = {
                str(payload.get("company_dir") or "").strip(),
                str(payload.get("company") or "").strip(),
                str(_deep_get(payload, "company.name") or "").strip(),
            }
            if tokens.intersection({t for t in payload_tokens if t}):
                return path
    return None


def _normalize_candidate_from_ko(value: Any, label: str, signal: float | None) -> str:
    text = str(value or "").strip()
    if "부결" in text:
        return REJECT_CANDIDATE
    if "유보" in text or "보완" in text:
        return SUPPLEMENT_REQUEST_CANDIDATE
    if "조건부" in text:
        return CONDITIONAL_CANDIDATE
    if "승인" in text:
        return APPROVE_CANDIDATE
    if label == "critical":
        return REJECT_CANDIDATE
    if label in {"insufficient", "caution"}:
        return SUPPLEMENT_REQUEST_CANDIDATE
    if signal is not None and signal >= 0.35:
        return APPROVE_CANDIDATE
    return CONDITIONAL_CANDIDATE


def _bridge_score(label: str, signal: float | None, scorecard_score: float | None) -> float:
    if scorecard_score is not None:
        return round(max(0.0, min(100.0, scorecard_score)), 2)
    if signal is not None:
        return round(max(0.0, min(100.0, 50.0 + signal * 50.0)), 2)
    return {"positive": 70.0, "neutral": 50.0, "caution": 35.0, "critical": 20.0}.get(label, 25.0)


def build_valuation_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    path = infer_valuation_packet_path(company_dir=company_dir, company=company, field=field)
    if path is None:
        return {
            "status": "missing",
            "agent": VALUATION_AGENT_KEY,
            "company_dir": company_dir,
            "company": company,
            "source_path": None,
            "domain_label": "insufficient",
            "domain_signal": 0.0,
            "candidate_label_hint": SUPPLEMENT_REQUEST_CANDIDATE,
            "candidate_label_hint_ko": candidate_label_ko(SUPPLEMENT_REQUEST_CANDIDATE),
            "key_metrics": {},
            "data_gaps": ["Valuation Agent metrics packet not found"],
            "required_followups": ["Valuation Agent를 실행한 뒤 JB Business를 재실행하세요."],
            "decision_boundary": "valuation_bridge는 보조 신호이며 최종 판단은 Auditor Step 4와 Chair가 수행한다.",
        }

    try:
        packet = _read_json(path)
    except Exception as exc:
        return {
            "status": "error",
            "agent": VALUATION_AGENT_KEY,
            "company_dir": company_dir,
            "company": company,
            "source_path": str(path),
            "domain_label": "insufficient",
            "domain_signal": 0.0,
            "candidate_label_hint": SUPPLEMENT_REQUEST_CANDIDATE,
            "candidate_label_hint_ko": candidate_label_ko(SUPPLEMENT_REQUEST_CANDIDATE),
            "key_metrics": {},
            "data_gaps": [f"Valuation Agent metrics packet read error: {exc}"],
            "required_followups": ["Valuation Agent packet JSON 형식을 확인하고 JB Business를 재실행하세요."],
            "decision_boundary": "valuation_bridge는 보조 신호이며 최종 판단은 Auditor Step 4와 Chair가 수행한다.",
        }

    scorecard = _as_dict(packet.get("scorecard"))
    peer = _as_dict(packet.get("peer_multiples_summary"))
    peer_target = _as_dict(peer.get("target"))
    peer_counts = _as_dict(peer.get("peer_counts"))
    peer_avg = _as_dict(peer.get("peer_averages"))
    fair = _as_dict(packet.get("fair_value_range"))
    dilution_block = _as_dict(packet.get("dilution"))
    dilution = _as_dict(dilution_block.get("dilution")) or dilution_block
    market_snapshot = _as_dict(packet.get("market_snapshot"))
    validation_status = str(packet.get("validation_status") or "")

    label = str(packet.get("domain_label") or "insufficient").strip().lower()
    if label not in {"positive", "neutral", "caution", "critical", "insufficient"}:
        label = "insufficient"
    signal = _to_float(packet.get("domain_signal"), 0.0)
    signal = 0.0 if signal is None else round(_clamp(signal), 4)
    score = _bridge_score(label, signal, _to_float(scorecard.get("score")))
    candidate = _normalize_candidate_from_ko(packet.get("decision_candidate"), label, signal)

    current_price = _first_present(
        fair.get("current_stock_price"),
        peer.get("target_current_price"),
        peer_target.get("current_price"),
        market_snapshot.get("latest_close_auto"),
    )
    current_position = str(fair.get("current_price_position") or "").strip()
    upside_to_floor = _to_float(fair.get("upside_to_floor_pct"))
    upside_to_ceiling = _to_float(fair.get("upside_to_ceiling_pct"))
    fair_low = _first_present(fair.get("fair_value_low"), fair.get("floor_price"), fair.get("low_price"))
    fair_high = _first_present(fair.get("fair_value_high"), fair.get("ceiling_price"), fair.get("high_price"))
    primary_method = str(fair.get("primary_method") or "")

    overhang = _first_present(
        dilution.get("overhang_ratio_pct"),
        dilution_block.get("overhang_ratio_pct"),
        dilution_block.get("dilution_ratio_vs_existing_pct"),
    )
    post_dilution = _first_present(
        dilution.get("post_issuance_dilution_pct"),
        dilution_block.get("post_issuance_dilution_pct"),
    )
    potential_new_shares = _first_present(
        dilution.get("potential_new_shares"),
        dilution.get("potential_new_shares_actual"),
        dilution_block.get("potential_new_shares"),
        dilution_block.get("potential_shares"),
    )
    valuation_impact_pct = _first_present(
        fair.get("valuation_impact_pct"),
        dilution.get("valuation_impact_pct_from_existing_equity_value"),
        dilution_block.get("diluted_price_impact"),
    )

    uses_ebitda_proxy = bool(_deep_get(peer, "data_quality.uses_ebitda_proxy") or _deep_get(fair, "data_quality.uses_ebitda_proxy"))
    uses_net_debt_proxy = bool(_deep_get(peer, "data_quality.uses_net_debt_proxy") or _deep_get(fair, "data_quality.uses_net_debt_proxy"))
    proxy_warnings: list[str] = []
    for value in [
        _deep_get(peer, "data_quality.warning"),
        _deep_get(fair, "data_quality.warning"),
        _deep_get(peer_target, "ebitda_proxy_quality"),
        _deep_get(peer_target, "net_debt_quality"),
    ]:
        for item in _str_list(value):
            _append_unique(proxy_warnings, item)

    data_gaps: list[str] = []
    followups: list[str] = []
    conditions: list[str] = []
    key_risks: list[str] = []
    key_findings: list[str] = []

    if primary_method in {"", "NONE"} or fair_low in (None, "") or fair_high in (None, ""):
        data_gaps.append("fair_value_range unavailable or primary_method=NONE")
        followups.append("Peer multiple 산출근거와 fair value range 입력값을 확인하세요.")
    else:
        key_findings.append(f"Valuation fair value range 산출 완료: method={primary_method}, current_position={current_position or 'n/a'}.")

    if uses_ebitda_proxy or uses_net_debt_proxy:
        conditions.append("EV_EBITDA 및 EV bridge는 D&A 또는 순차입금 세부값이 부족한 proxy이므로 원천 주석 확인 조건을 둔다.")
    if current_position == "above_ceiling" or (upside_to_ceiling is not None and upside_to_ceiling < 0):
        conditions.append("현재 가격이 fair value ceiling보다 높은 구간으로 표시되어 편입 비중·진입 시점·가격부담 점검이 필요하다.")
        key_risks.append("valuation_price_burden_above_ceiling")
    if current_position == "below_floor" or (upside_to_floor is not None and upside_to_floor > 0):
        key_findings.append("현재 가격이 fair value floor 이하 또는 하단 여력 구간으로 표시되어 추가 검토 여지가 있다.")

    overhang_f = _to_float(overhang)
    post_dilution_f = _to_float(post_dilution)
    if overhang_f is not None and overhang_f >= 20:
        conditions.append(f"overhang_ratio_pct={overhang_f:.2f}%로 희석 부담이 커서 투자조건 조정 또는 보완자료 확인이 필요하다.")
        key_risks.append("dilution_overhang_high")
    elif overhang_f is not None and overhang_f > 0:
        conditions.append(f"overhang_ratio_pct={overhang_f:.2f}% 잠재 희석 영향 확인 필요")

    if label == "critical" or candidate == REJECT_CANDIDATE:
        key_risks.append("valuation_domain_critical_or_reject_hint")
    if label == "insufficient":
        data_gaps.append("valuation_domain_label=insufficient")

    source_refs = [
        {
            "source_type": "local_json",
            "source_name": "Valuation Agent metrics",
            "path": rel_project_path(path),
            "agent": VALUATION_AGENT_KEY,
            "status": label,
        }
    ]

    key_metrics = {
        "valuation_score": score,
        "scorecard_label": scorecard.get("label"),
        "scorecard_label_kr": scorecard.get("label_kr"),
        "scorecard_method": scorecard.get("method"),
        "target_per": _first_present(peer.get("target_per"), peer_target.get("per_calc")),
        "target_pbr": _first_present(peer.get("target_pbr"), peer_target.get("pbr_calc")),
        "target_psr": _first_present(peer.get("target_psr"), peer_target.get("psr_calc")),
        "target_ev_ebitda": _first_present(peer.get("target_ev_ebitda"), peer_target.get("ev_ebitda_calc")),
        "peer_median_per": peer.get("peer_median_per") or peer_avg.get("peer_median_per"),
        "peer_median_pbr": peer.get("peer_median_pbr") or peer_avg.get("peer_median_pbr"),
        "peer_median_ev_ebitda_proxy": peer.get("peer_median_ev_ebitda_proxy") or peer_avg.get("peer_median_ev_ebitda_proxy"),
        "peer_count": peer.get("peer_count") or peer_counts.get("peer_rows"),
        "valid_per_count": peer_counts.get("valid_per"),
        "valid_pbr_count": peer_counts.get("valid_pbr"),
        "valid_ev_ebitda_proxy_count": peer_counts.get("valid_ev_ebitda_proxy"),
        "fair_value_primary_method": primary_method,
        "fair_value_low": fair_low,
        "fair_value_high": fair_high,
        "fair_value_basic": _first_present(fair.get("fair_value_basic"), fair.get("basic_fair_price")),
        "fair_value_diluted": _first_present(fair.get("fair_value_diluted"), fair.get("fully_diluted_fair_price")),
        "current_price": current_price,
        "current_price_position": current_position,
        "upside_to_floor_pct": upside_to_floor,
        "upside_to_ceiling_pct": upside_to_ceiling,
        "current_shares": _first_present(dilution.get("current_shares"), dilution_block.get("current_shares"), peer.get("target_current_shares")),
        "potential_new_shares": potential_new_shares,
        "fully_diluted_shares": _first_present(dilution.get("fully_diluted_shares"), dilution_block.get("fully_diluted_shares")),
        "overhang_ratio_pct": overhang,
        "post_issuance_dilution_pct": post_dilution,
        "valuation_impact_pct": valuation_impact_pct,
        "exit_multiple_used": _deep_get(peer, "exit_multiple.exit_multiple_used"),
        "exit_equity_value_via_per": _deep_get(peer, "exit_multiple.exit_equity_value_via_per"),
        "uses_ebitda_proxy": uses_ebitda_proxy,
        "uses_net_debt_proxy": uses_net_debt_proxy,
        "validation_status": validation_status,
    }

    return {
        "status": "ready",
        "agent": VALUATION_AGENT_KEY,
        "metric_name": BRIDGE_METRIC_NAME,
        "company_dir": company_dir,
        "company": company,
        "source_path": rel_project_path(path),
        "domain_label": label,
        "domain_signal": signal,
        "valuation_score": score,
        "candidate_label_hint": candidate,
        "candidate_label_hint_ko": candidate_label_ko(candidate),
        "asset_management_candidate_label_hint": candidate,
        "asset_management_candidate_label_hint_ko": candidate_label_ko(candidate),
        "investment_candidate_label_hint": candidate,
        "investment_candidate_label_hint_ko": candidate_label_ko(candidate),
        "group_candidate_label_hint": candidate if candidate != APPROVE_CANDIDATE else CONDITIONAL_CANDIDATE,
        "group_candidate_label_hint_ko": candidate_label_ko(candidate if candidate != APPROVE_CANDIDATE else CONDITIONAL_CANDIDATE),
        "key_metrics": key_metrics,
        "key_findings": key_findings,
        "key_risks": key_risks,
        "conditions": conditions,
        "required_followups": followups,
        "data_gaps": data_gaps,
        "proxy_warnings": proxy_warnings,
        "source_refs": source_refs,
        "affiliate_implications": _as_dict(packet.get("affiliate_implications")),
        "methodology_basis": METHODOLOGY_BASIS,
        "is_final_decision": False,
        "final_decision_owner": "Auditor Step 4 and Chair",
        "decision_boundary": "Valuation bridge는 JB자산운용·JB인베스트먼트·JB금융지주에 넘기는 보조 신호이며 최종 승인/부결 판단이 아니다.",
    }


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_METRIC_NAME,
        "value": {
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "valuation_score": bridge.get("valuation_score"),
            "candidate_label_hint": bridge.get("candidate_label_hint"),
            "key_metrics": bridge.get("key_metrics"),
        },
        "unit": "valuation_bridge_hint",
        "period": "current_run",
        "formula": "Valuation Agent PER/PBR/EV_EBITDA + fair value range + dilution/overhang -> JB asset/investment/group bridge",
        "source_refs": bridge.get("source_refs") or [],
        "missing": bridge.get("status") != "ready",
        "interpretation": "Valuation Agent 결과를 JB자산운용 포트폴리오 가격부담, JB인베스트먼트 투자조건/회수가능성, JB금융지주 그룹 배분 보조 신호로 변환한 metric",
    }


def _update_category_fit(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    acf = _as_dict(payload.get("affiliate_category_fit"))
    asset_fit = _as_dict(acf.get("asset_management_fit"))
    investment_fit = _as_dict(acf.get("investment_fit"))
    group_fit = _as_dict(acf.get("group_holding_fit"))

    key_metrics = _as_dict(bridge.get("key_metrics"))
    candidate = str(bridge.get("candidate_label_hint") or SUPPLEMENT_REQUEST_CANDIDATE)
    candidate_ko = str(bridge.get("candidate_label_hint_ko") or candidate_label_ko(candidate))

    for fit, fit_name in [
        (asset_fit, "asset_management"),
        (investment_fit, "investment"),
        (group_fit, "group_holding"),
    ]:
        if not fit:
            continue
        fit["valuation_bridge_status"] = bridge.get("status")
        fit["valuation_agent_domain_label"] = bridge.get("domain_label")
        fit["valuation_agent_domain_signal"] = bridge.get("domain_signal")
        fit["valuation_score"] = bridge.get("valuation_score")
        fit["valuation_candidate_label_hint"] = candidate
        fit["valuation_candidate_label_hint_ko"] = candidate_ko
        fit["valuation_bridge"] = bridge
        fit["valuation_fair_value_low"] = key_metrics.get("fair_value_low")
        fit["valuation_fair_value_high"] = key_metrics.get("fair_value_high")
        fit["valuation_current_price_position"] = key_metrics.get("current_price_position")
        fit["valuation_overhang_ratio_pct"] = key_metrics.get("overhang_ratio_pct")
        fit["valuation_impact_pct"] = key_metrics.get("valuation_impact_pct")

        notes = fit.setdefault("notes", [])
        if isinstance(notes, list):
            if fit_name == "asset_management":
                _append_unique(notes, "Valuation Agent 결과를 포트폴리오 편입 가격부담·비중 제한·fair value range 보조 신호로 연결했다.")
            elif fit_name == "investment":
                _append_unique(notes, "Valuation Agent 결과를 전략투자 조건·희석률·회수가능성 보조 신호로 연결했다.")
            else:
                _append_unique(notes, "Valuation Agent 결과를 그룹 차원의 계열사 배분·공동검토 조건 보조 신호로 연결했다.")

        conditions = fit.setdefault("conditions", [])
        if isinstance(conditions, list):
            for condition in _str_list(bridge.get("conditions"))[:4]:
                _append_unique(conditions, condition)
        followups = fit.setdefault("required_followups", [])
        if isinstance(followups, list):
            for followup in _str_list(bridge.get("required_followups"))[:4]:
                _append_unique(followups, followup)
        risk_notes = fit.setdefault("risk_notes", [])
        if isinstance(risk_notes, list):
            for risk in _str_list(bridge.get("key_risks"))[:4]:
                _append_unique(risk_notes, risk)

        for affiliate_item in _as_list(fit.get("affiliates")):
            item = _as_dict(affiliate_item)
            aff = item.get("affiliate")
            if fit_name == "asset_management" and aff not in ASSET_MANAGEMENT_AFFILIATES:
                continue
            if fit_name == "investment" and aff not in INVESTMENT_AFFILIATES:
                continue
            if fit_name == "group_holding" and aff not in GROUP_AFFILIATES:
                continue
            item["valuation_bridge_status"] = bridge.get("status")
            item["valuation_agent_domain_label"] = bridge.get("domain_label")
            item["valuation_agent_domain_signal"] = bridge.get("domain_signal")
            item["valuation_score"] = bridge.get("valuation_score")
            item["valuation_candidate_label_hint"] = candidate
            item["valuation_candidate_label_hint_ko"] = candidate_ko
            item["available_specialist_agent_summaries"] = _str_list(item.get("available_specialist_agent_summaries"))
            _append_unique(item["available_specialist_agent_summaries"], VALUATION_AGENT_KEY)
            item["missing_required_agent_summaries"] = _remove_values(item.get("missing_required_agent_summaries"), {VALUATION_AGENT_KEY, "valuation_agent"})
            item["missing_required_count"] = len(item.get("missing_required_agent_summaries") or [])
            item.setdefault("basis", [])
            if isinstance(item["basis"], list):
                _append_unique(item["basis"], "Valuation Agent의 peer multiple, fair value range, dilution/overhang 보조 신호를 연결했다.")

    if asset_fit:
        # Do not overwrite hard risk/liquidity blockers.  Valuation only refines
        # conditions and category confidence.
        if candidate == REJECT_CANDIDATE and asset_fit.get("category_status") not in {"portfolio_fit_reject_risk_or_liquidity_blocker"}:
            asset_fit["category_status"] = "valuation_price_burden_or_dilution_blocker_check_required"
            asset_fit["fit_confidence"] = "low_until_valuation_issue_cleared"
        elif candidate == SUPPLEMENT_REQUEST_CANDIDATE and asset_fit.get("category_status") not in {"portfolio_fit_reject_risk_or_liquidity_blocker"}:
            asset_fit["category_status"] = "valuation_followup_required"
            asset_fit["fit_confidence"] = "medium_low_until_valuation_followup"
        elif candidate == CONDITIONAL_CANDIDATE and asset_fit.get("category_status") in {"portfolio_fit_positive_until_valuation_check", "portfolio_fit_positive"}:
            asset_fit["category_status"] = "portfolio_fit_conditional_with_valuation"
            asset_fit["fit_confidence"] = "medium_with_valuation_conditions"

    acf["asset_management_fit"] = asset_fit
    acf["investment_fit"] = investment_fit
    if group_fit:
        acf["group_holding_fit"] = group_fit
    payload["affiliate_category_fit"] = acf


def _update_precheck(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    primary_affiliates = set(ASSET_MANAGEMENT_AFFILIATES + INVESTMENT_AFFILIATES + GROUP_AFFILIATES)
    supplementary_affiliates = set(BANK_AFFILIATES + CAPITAL_AFFILIATES)
    candidate = str(bridge.get("candidate_label_hint") or SUPPLEMENT_REQUEST_CANDIDATE)
    candidate_ko = str(bridge.get("candidate_label_hint_ko") or candidate_label_ko(candidate))

    for affiliate, value in list(precheck.items()):
        item = _as_dict(value)
        if not item:
            continue
        if affiliate in primary_affiliates:
            item["available_agent_checks"] = _str_list(item.get("available_agent_checks"))
            _append_unique(item["available_agent_checks"], VALUATION_AGENT_KEY)
            item["missing_agent_checks"] = _remove_values(item.get("missing_agent_checks"), {VALUATION_AGENT_KEY})
            item.setdefault("basis", [])
            if isinstance(item["basis"], list):
                if affiliate == "JB자산운용":
                    _append_unique(item["basis"], "Valuation Agent가 포트폴리오 편입 가격부담·fair value range·희석률 보조 신호를 제공했다.")
                elif affiliate == "JB인베스트먼트":
                    _append_unique(item["basis"], "Valuation Agent가 전략투자 조건·희석률·exit multiple 보조 신호를 제공했다.")
                else:
                    _append_unique(item["basis"], "Valuation Agent 결과를 그룹 계열사 배분과 공동검토 조건 보조 신호로 연결했다.")
            if affiliate in ASSET_MANAGEMENT_AFFILIATES + INVESTMENT_AFFILIATES:
                if candidate == REJECT_CANDIDATE:
                    item["candidate_label"] = REJECT_CANDIDATE
                    item["korean_label"] = candidate_label_ko(REJECT_CANDIDATE)
                elif candidate == SUPPLEMENT_REQUEST_CANDIDATE and item.get("candidate_label") not in {REJECT_CANDIDATE}:
                    item["candidate_label"] = SUPPLEMENT_REQUEST_CANDIDATE
                    item["korean_label"] = candidate_label_ko(SUPPLEMENT_REQUEST_CANDIDATE)
                elif candidate in {APPROVE_CANDIDATE, CONDITIONAL_CANDIDATE} and item.get("candidate_label") not in {REJECT_CANDIDATE, SUPPLEMENT_REQUEST_CANDIDATE}:
                    item["candidate_label"] = candidate
                    item["korean_label"] = candidate_ko
            item.setdefault("conditions", [])
            if isinstance(item["conditions"], list):
                for condition in _str_list(bridge.get("conditions"))[:3]:
                    _append_unique(item["conditions"], condition)
            item.setdefault("followups", [])
            if isinstance(item["followups"], list):
                for followup in _str_list(bridge.get("required_followups"))[:3]:
                    _append_unique(item["followups"], followup)
        elif affiliate in supplementary_affiliates:
            item.setdefault("risk_notes", [])
            if isinstance(item["risk_notes"], list):
                _append_unique(item["risk_notes"], "Valuation Agent 결과는 은행/캐피탈 판단에서 가격부담·희석률 보조 risk note로만 사용한다.")
        precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck


def _cleanup_ready_valuation_gap_state(payload: dict[str, Any]) -> None:
    payload["data_gaps"] = _remove_values(payload.get("data_gaps"), {VALUATION_AGENT_KEY, "valuation_agent"})
    acf = _as_dict(payload.get("affiliate_category_fit"))
    for fit in acf.values():
        item = _as_dict(fit)
        if not item:
            continue
        item["required_specialist_agents"] = _str_list(item.get("required_specialist_agents"))
        if VALUATION_AGENT_KEY in item["required_specialist_agents"]:
            item["available_specialist_agents"] = _str_list(item.get("available_specialist_agents"))
            _append_unique(item["available_specialist_agents"], VALUATION_AGENT_KEY)
        for affiliate_item in _as_list(item.get("affiliates")):
            aff = _as_dict(affiliate_item)
            if not aff:
                continue
            aff["available_specialist_agent_summaries"] = _str_list(aff.get("available_specialist_agent_summaries"))
            _append_unique(aff["available_specialist_agent_summaries"], VALUATION_AGENT_KEY)
            aff["missing_required_agent_summaries"] = _remove_values(aff.get("missing_required_agent_summaries"), {VALUATION_AGENT_KEY})
            aff["missing_required_count"] = len(aff.get("missing_required_agent_summaries") or [])
    payload["affiliate_category_fit"] = acf


def apply_valuation_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_valuation_bridge(company_dir=company_dir, company=company, field=field)
    payload["valuation_bridge"] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_METRIC_NAME)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"Valuation bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    _update_category_fit(payload, bridge)
    _update_precheck(payload, bridge)
    _cleanup_ready_valuation_gap_state(payload)

    payload["group_valuation_bridge"] = {
        "status": bridge.get("status"),
        "domain_label": bridge.get("domain_label"),
        "domain_signal": bridge.get("domain_signal"),
        "valuation_score": bridge.get("valuation_score"),
        "candidate_label_hint": bridge.get("group_candidate_label_hint"),
        "candidate_label_hint_ko": bridge.get("group_candidate_label_hint_ko"),
        "summary": "JB금융지주 계열사 배분 시 valuation 부담·희석률·proxy-quality를 보조 신호로 사용한다.",
        "key_metrics": bridge.get("key_metrics"),
    }

    payload.setdefault("key_findings", [])
    _append_unique(
        payload["key_findings"],
        f"JB자산운용/JB인베스트먼트/JB금융지주 판단에 Valuation Agent 결과를 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}, score={bridge.get('valuation_score')}.",
    )
    for finding in _str_list(bridge.get("key_findings"))[:5]:
        _append_unique(payload["key_findings"], f"Valuation bridge: {finding}")

    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks"))[:6]:
        _append_unique(payload["key_risks"], f"Valuation bridge: {risk}")

    payload.setdefault("condition_candidates", [])
    for condition in _str_list(bridge.get("conditions"))[:5]:
        _append_unique(payload["condition_candidates"], f"Valuation: {condition}")

    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups"))[:5]:
        _append_unique(payload["required_followups"], f"Valuation: {followup}")

    dma = _as_dict(payload.get("dma_inputs"))
    notes = dma.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Valuation Agent packet을 asset_management_fit, investment_fit, group_holding_fit, group allocation handoff에 post-run bridge로 연결했다.")
    bridge_inputs = dma.setdefault("specialist_bridge_inputs", {})
    if isinstance(bridge_inputs, dict):
        bridge_inputs[VALUATION_AGENT_KEY] = {
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "valuation_score": bridge.get("valuation_score"),
            "candidate_label_hint": bridge.get("candidate_label_hint"),
            "asset_management_candidate_label_hint": bridge.get("asset_management_candidate_label_hint"),
            "investment_candidate_label_hint": bridge.get("investment_candidate_label_hint"),
            "group_candidate_label_hint": bridge.get("group_candidate_label_hint"),
            "key_metrics": bridge.get("key_metrics"),
        }
    payload["dma_inputs"] = dma
    return payload


__all__ = [
    "build_valuation_bridge",
    "apply_valuation_bridge_to_jb_payload",
    "infer_valuation_packet_path",
]
