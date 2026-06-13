from __future__ import annotations

"""Group risk bridge for JB Business Agent.

This module converts the already-completed Risk Agent packet into two JB금융지주
planning metrics requested in the project plan:

- 평판 리스크: Risk Agent event evidence viewed from a holding-company/group
  reputation lens.
- 규제 리스크: Risk Agent event evidence combined with JB Business
  law/internal-control alignment viewed from a compliance/governance lens.

The bridge is deterministic and does not make a final approval/rejection
judgment.  It only creates Auditor/Chair handoff metrics.
"""

import json
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    from common.data_paths import DATA_DIR, field_dir, normalize_field_name, safe_name, company_root as canonical_company_root
except Exception:  # pragma: no cover - isolated execution fallback
    DATA_DIR = Path.cwd() / "data"

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        text = str(value or "").strip().replace("/", "_").replace("\\", "_")
        return text or default

    def field_dir(field: str | None = None, *, create: bool = True) -> Path:
        path = DATA_DIR / safe_name(normalize_field_name(field or "반도체"), "반도체")
        if create:
            path.mkdir(parents=True, exist_ok=True)
        return path

try:
    from .schemas import (
        CONDITIONAL_CANDIDATE,
        REJECT_CANDIDATE,
        SUPPLEMENT_REQUEST_CANDIDATE,
    )
except Exception:  # pragma: no cover
    CONDITIONAL_CANDIDATE = "conditional_candidate"
    REJECT_CANDIDATE = "group_risk_committee_review_candidate"
    SUPPLEMENT_REQUEST_CANDIDATE = "supplement_request_candidate"

GROUP_RISK_BRIDGE_VERSION = "jb_group_risk_bridge_v1.2_finance_risk_connected"

REPUTATION_METRICS: tuple[str, ...] = (
    "litigation",
    "sanction",
    "unfaithful_disclosure",
    "trading_halt_warning",
    "audit_opinion",
    "going_concern",
    "restatement_correction_events",
    "internal_control_weakness_events",
)

REGULATORY_METRICS: tuple[str, ...] = (
    "sanction",
    "unfaithful_disclosure",
    "trading_halt_warning",
    "audit_opinion",
    "going_concern",
    "restatement_correction_events",
    "internal_control_weakness_events",
    "financing_overhang_events",
)

REPUTATION_METRIC_INTERPRETATION: dict[str, str] = {
    "litigation": "소송·분쟁·횡령·배임은 그룹 평판 및 고객·투자자 신뢰 훼손 가능성을 높이는 핵심 사건이다.",
    "sanction": "제재·과징금·영업정지는 외부 이해관계자가 인식하는 준법·평판 리스크로 연결된다.",
    "unfaithful_disclosure": "불성실공시는 공시 신뢰성과 시장 평판 저하 가능성을 높인다.",
    "trading_halt_warning": "거래정지·관리종목·투자주의/경고/위험은 시장 신뢰도와 그룹 평판 관제 대상이다.",
    "audit_opinion": "감사의견 및 감사보고서 제출 지연은 재무보고 신뢰성과 대외 평판 확인 대상이다.",
    "going_concern": "계속기업 불확실성은 거래상대방·투자자 신뢰 훼손 가능성을 높인다.",
    "restatement_correction_events": "정정공시·재작성은 정보품질과 reporting credibility 관점의 평판 보조 신호다.",
    "internal_control_weakness_events": "내부회계관리제도 실제 취약점은 지배구조·통제 신뢰성 관련 평판 보조 신호다.",
}

REGULATORY_METRIC_INTERPRETATION: dict[str, str] = {
    "sanction": "제재·과징금·행정처분·영업정지는 직접적인 규제·준법 리스크 확인 대상이다.",
    "unfaithful_disclosure": "불성실공시는 공시규정 준수 및 시장조치 관점의 규제 리스크다.",
    "trading_halt_warning": "거래정지·관리종목·투자주의/경고/위험은 거래가능성뿐 아니라 감독·시장조치 정합성 확인 대상이다.",
    "audit_opinion": "감사의견·감사보고서 제출 지연은 회계·공시 준수와 내부통제 검토로 연결된다.",
    "going_concern": "계속기업 불확실성은 여신·투자 취급 전 법규 및 내부정책상 보수적 검토가 필요한 신호다.",
    "restatement_correction_events": "정정공시·재작성은 정보품질 및 내부통제 체계 점검을 요구하는 보조 규제 신호다.",
    "internal_control_weakness_events": "내부회계관리제도 실제 취약점은 지배구조·내부통제 정합성 점검 대상이다.",
    "financing_overhang_events": "CB/BW/유상증자 등 투자조건·희석 이벤트는 투자자보호·공시충실성 관점의 확인 대상이다.",
}


# -----------------------------------------------------------------------------
# Literature-grounded, Risk-Agent-only group-risk lanes
# -----------------------------------------------------------------------------
# These lanes deliberately use only the Risk Agent packet. They do not depend on
# the project-plan DOCX, law_api_results, FISIS, or JB public-disclosure snippets.
# The references below are bibliographic anchors used in the metric payload so
# Auditor/Chair can explain why a specific Risk Agent event is classified as a
# group-level risk. They are not treated as company-specific evidence.

RISK_ONLY_GROUP_RISK_METRICS: dict[str, dict[str, Any]] = {
    "operational_event_risk": {
        "metric_name": "group_operational_event_risk",
        "display_name": "운영 리스크 이벤트",
        "unit": "basel_operational_risk_event_signal",
        "metrics": (
            "internal_control_weakness_events",
            "restatement_correction_events",
            "audit_opinion",
            "going_concern",
            "litigation",
            "sanction",
            "unfaithful_disclosure",
            "trading_halt_warning",
        ),
        "interpretation": (
            "BCBS operational risk 원칙의 governance·risk management environment·monitoring/reporting 관점에 맞춰 "
            "Risk Agent의 내부통제·공시·감사·법적 사건을 그룹 운영 리스크 이벤트로 재분류한다. "
            "이는 최종 금융손실 추정이 아니라 Auditor가 볼 KRI 성격의 사건 신호다."
        ),
        "literature_basis": [
            {
                "source_type": "supervisory_standard",
                "title": "BCBS, Principles for the Sound Management of Operational Risk and the Role of Supervision",
                "year": "2011/2021 update context",
                "use_in_metric": "operational risk management framework, common taxonomy, monitoring/reporting, disclosure, group-wide integration",
                "mapped_metrics": [
                    "internal_control_weakness_events",
                    "restatement_correction_events",
                    "audit_opinion",
                    "litigation",
                    "sanction",
                    "unfaithful_disclosure",
                ],
            }
        ],
    },
    "reporting_control_risk": {
        "metric_name": "group_reporting_control_risk",
        "display_name": "재무보고·내부통제 리스크",
        "unit": "reporting_control_event_signal",
        "metrics": (
            "audit_opinion",
            "going_concern",
            "restatement_correction_events",
            "internal_control_weakness_events",
        ),
        "interpretation": (
            "감사의견·계속기업·정정공시·내부회계관리제도 취약점은 재무보고 신뢰성과 통제 품질을 나타내는 사건이다. "
            "투자자 반응 연구와 ICFR 연구가 이러한 공시의 정보효과를 보여주므로 그룹 차원의 reporting/control KRI로 본다."
        ),
        "literature_basis": [
            {
                "source_type": "peer_reviewed_accounting_paper",
                "title": "Hammersley, Myers & Shakespeare, Market Reactions to the Disclosure of Internal Control Weaknesses",
                "year": "2008",
                "use_in_metric": "internal-control weakness characteristics are information-bearing for investors",
                "mapped_metrics": ["internal_control_weakness_events", "restatement_correction_events"],
            },
            {
                "source_type": "audit_reporting_reference",
                "title": "Going concern audit opinion / audit-report delay literature",
                "year": "multiple",
                "use_in_metric": "going-concern and audit-report delay events are treated as reporting uncertainty signals",
                "mapped_metrics": ["audit_opinion", "going_concern"],
            },
        ],
    },
    "legal_enforcement_risk": {
        "metric_name": "group_legal_enforcement_risk",
        "display_name": "법적·제재 집행 리스크",
        "unit": "legal_enforcement_event_signal",
        "metrics": (
            "litigation",
            "sanction",
            "unfaithful_disclosure",
            "trading_halt_warning",
        ),
        "interpretation": (
            "소송·제재·시장조치·불성실공시는 직접적인 법적/집행 리스크이며, 연구상 벌금 자체보다 평판·시장가치 손실이 더 클 수 있다. "
            "Risk Agent 사건만으로도 그룹 차원의 legal/enforcement watch lane을 만들 수 있다."
        ),
        "literature_basis": [
            {
                "source_type": "peer_reviewed_finance_law_paper",
                "title": "Karpoff, Lee & Martin, The Cost to Firms of Cooking the Books",
                "year": "2008",
                "use_in_metric": "financial misrepresentation enforcement events imply legal and reputational penalties",
                "mapped_metrics": ["sanction", "litigation", "unfaithful_disclosure"],
            },
            {
                "source_type": "peer_reviewed_regulation_paper",
                "title": "Armour, Mayer & Polo, Regulatory Sanctions and Reputational Damage in Financial Markets",
                "year": "2017",
                "use_in_metric": "regulatory fines create market/reputational losses, especially when customers or investors are harmed",
                "mapped_metrics": ["sanction", "litigation"],
            },
        ],
    },
    "market_integrity_disclosure_risk": {
        "metric_name": "group_market_integrity_disclosure_risk",
        "display_name": "시장건전성·공시 신뢰 리스크",
        "unit": "market_integrity_disclosure_event_signal",
        "metrics": (
            "unfaithful_disclosure",
            "trading_halt_warning",
            "restatement_correction_events",
            "audit_opinion",
            "financing_overhang_events",
        ),
        "interpretation": (
            "불성실공시·거래정지·관리종목·정정공시·감사보고서 지연·희석성 자금조달은 시장정보 신뢰와 투자자보호 관점의 리스크다. "
            "JB자산운용·JB인베스트먼트·JB금융지주의 사전 관제 항목으로 넘긴다."
        ),
        "literature_basis": [
            {
                "source_type": "supervisory_standard",
                "title": "BCBS operational risk disclosure principle",
                "year": "2011/2021 update context",
                "use_in_metric": "public disclosure and controls over the disclosure process are part of operational risk governance",
                "mapped_metrics": ["unfaithful_disclosure", "restatement_correction_events", "audit_opinion"],
            },
            {
                "source_type": "peer_reviewed_accounting_paper",
                "title": "Hammersley, Myers & Shakespeare, ICW disclosure market reaction",
                "year": "2008",
                "use_in_metric": "weak disclosure/control quality affects investor interpretation",
                "mapped_metrics": ["internal_control_weakness_events", "restatement_correction_events"],
            },
        ],
    },
    "capital_market_financing_risk": {
        "metric_name": "group_capital_market_financing_risk",
        "display_name": "자본시장 자금조달·희석 이벤트 리스크",
        "unit": "capital_market_financing_event_signal",
        "metrics": (
            "financing_overhang_events",
            "unfaithful_disclosure",
            "trading_halt_warning",
            "audit_opinion",
        ),
        "interpretation": (
            "CB/BW/유상증자 등 잠재 희석성 자금조달 이벤트는 자본시장 신뢰, 기존 투자자 희석, 후속 투자조건 조정과 연결된다. "
            "Risk Agent의 공시 이벤트만 이용해 Valuation/Investment 이전 단계의 그룹 watch lane으로 분리한다."
        ),
        "literature_basis": [
            {
                "source_type": "peer_reviewed_corporate_finance_paper",
                "title": "Asquith & Mullins, Equity Issues and Offering Dilution",
                "year": "1986",
                "use_in_metric": "seasoned equity offering announcements are associated with negative price reactions and dilution concerns",
                "mapped_metrics": ["financing_overhang_events"],
            }
        ],
    },
}


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "to_dict"):
        try:
            converted = value.to_dict()
            return converted if isinstance(converted, dict) else {}
        except Exception:
            return {}
    return {}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _str_list(value: Any) -> list[str]:
    result: list[str] = []
    for item in _as_list(value):
        text = str(item or "").strip()
        if text and text not in result:
            result.append(text)
    return result



def _to_float(value: Any, default: float | None = None) -> float | None:
    """Best-effort numeric converter for group financial risk metrics.

    Finance/Risk bridge packets may contain ints, floats, None, NaN-like strings,
    comma-separated strings, percent strings, or Korean/English text around a number.
    This helper keeps the group risk bridge deterministic and prevents a missing
    converter from collapsing into MISSING_INTAKE_BUNDLE fallback.
    """
    if value is None:
        return default
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        try:
            if value != value:  # NaN
                return default
        except Exception:
            pass
        return float(value)

    text = str(value).strip()
    if not text:
        return default
    lowered = text.lower()
    if lowered in {"nan", "none", "null", "missing", "n/a", "na", "-"}:
        return default

    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]

    text = text.replace(",", "").replace("%", "").replace("배", "")

    # Extract the first numeric token while tolerating surrounding Korean text.
    import re
    match = re.search(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", text)
    if not match:
        return default
    try:
        number = float(match.group(0))
        return -number if negative and number > 0 else number
    except Exception:
        return default

def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def _escape_unicode_folder(value: Any) -> str:
    text = str(value or "")
    return "".join(f"#U{ord(ch):04x}" if ord(ch) > 127 else ch for ch in text)


def _company_root_candidates(bundle: Mapping[str, Any]) -> list[Path]:
    field = normalize_field_name(bundle.get("field") or "반도체", "반도체")
    company_dir = safe_name(bundle.get("company_dir") or "company", "company")
    company = safe_name(bundle.get("company") or company_dir, company_dir)
    roots: list[Path] = []

    canonical = str(bundle.get("canonical_company_root") or "").strip()
    if canonical:
        roots.append(Path(canonical))

    try:
        roots.append(canonical_company_root(company_dir, field=field, create=False))
        roots.append(field_dir(field, create=False) / company)
        # Legacy slug folder fallback. Do not write new files here.
        roots.append(field_dir(field, create=False) / company_dir)
    except Exception:
        pass

    # Packaged zip exports sometimes keep escaped Korean folder names such as
    # data/#Ubc18#Ub3c4#Uccb4/#Ub124#Ud328#Uc2a4.  Keep these as read-only
    # fallbacks so this bridge can reuse existing Risk Agent outputs.
    escaped_field = _escape_unicode_folder(field)
    escaped_company = _escape_unicode_folder(company)
    roots.append(DATA_DIR / escaped_field / company_dir)
    roots.append(DATA_DIR / escaped_field / escaped_company)

    for pattern in (f"*/{company_dir}", f"*/{company}", f"*/{escaped_company}"):
        try:
            roots.extend(DATA_DIR.glob(pattern))
        except Exception:
            pass

    seen: set[str] = set()
    unique: list[Path] = []
    for path in roots:
        key = str(path.resolve()) if path.exists() else str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _risk_hint_path(bundle: Mapping[str, Any]) -> str:
    hints = _as_dict(bundle.get("agent_summary_file_hints"))
    risk_hint = _as_dict(hints.get("risk"))
    return str(risk_hint.get("path") or "").strip()


def _candidate_risk_packet_paths(bundle: Mapping[str, Any]) -> list[Path]:
    company_dir = safe_name(bundle.get("company_dir") or "company", "company")
    company = safe_name(bundle.get("company") or company_dir, company_dir)
    names = [
        "risk_agent_packet.json",
        f"{company_dir}_risk_agent_packet.json",
        f"{company}_risk_agent_packet.json",
        f"{company_dir}_risk_packet.json",
        f"{company}_risk_packet.json",
    ]
    candidates: list[Path] = []
    hint = _risk_hint_path(bundle)
    if hint:
        candidates.append(Path(hint))
    for root in _company_root_candidates(bundle):
        for name in names:
            candidates.append(root / "risk" / name)
        risk_dir = root / "risk"
        if risk_dir.exists():
            candidates.extend(sorted(risk_dir.glob("*risk_agent_packet.json")))
            candidates.extend(sorted(risk_dir.glob("*risk_packet.json")))
    seen: set[str] = set()
    unique: list[Path] = []
    for path in candidates:
        key = str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def load_risk_agent_packet(bundle: Mapping[str, Any]) -> tuple[dict[str, Any], str, list[str]]:
    checked: list[str] = []
    for path in _candidate_risk_packet_paths(bundle):
        checked.append(str(path))
        try:
            if path.exists() and path.is_file():
                payload = _read_json(path)
                if payload:
                    return payload, str(path), checked
        except Exception:
            continue
    return {}, "", checked


def _event_metric_key(event: Mapping[str, Any]) -> str:
    return str(event.get("metric_key") or event.get("metric") or "").strip()


def _event_source_ref(event: Mapping[str, Any], *, risk_packet_path: str = "") -> dict[str, Any]:
    return {
        "source_type": str(event.get("source_type") or "risk_agent_event"),
        "source_agent": "risk",
        "source_packet": risk_packet_path,
        "metric_key": _event_metric_key(event),
        "risk_level": event.get("risk_level", ""),
        "event_type": event.get("event_type", ""),
        "event_scope": event.get("event_scope", ""),
        "title": event.get("title", ""),
        "date": event.get("date", ""),
        "rcept_no": event.get("rcept_no", ""),
        "official_url": event.get("official_url", ""),
        "authority_score": event.get("authority_score", ""),
    }


def _metric_source_ref(snapshot: Mapping[str, Any], *, risk_packet_path: str = "") -> dict[str, Any]:
    return {
        "source_type": "risk_metric_snapshot",
        "source_agent": "risk",
        "source_packet": risk_packet_path,
        "metric_key": snapshot.get("name", ""),
        "display_name": snapshot.get("display_name", ""),
        "period": snapshot.get("period", ""),
        "risk_label": snapshot.get("risk_label", ""),
        "risk_signal": snapshot.get("risk_signal", ""),
        "value": snapshot.get("value", ""),
        "unit": snapshot.get("unit", ""),
        "hard_gate_count": snapshot.get("hard_gate_count", 0),
        "elevated_count": snapshot.get("elevated_count", 0),
    }


def _source_refs_for_law_alignment(law_policy_alignment: Mapping[str, Any]) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for affiliate, item in law_policy_alignment.items():
        data = _as_dict(item)
        for ref in _as_list(data.get("source_refs")):
            ref_dict = _as_dict(ref)
            if ref_dict:
                ref_dict.setdefault("affiliate", str(affiliate))
                if ref_dict not in refs:
                    refs.append(ref_dict)
    return refs


def _events_for_metrics(risk_packet: Mapping[str, Any], metric_keys: Sequence[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    wanted = set(metric_keys)
    hard_gate: list[dict[str, Any]] = []
    elevated: list[dict[str, Any]] = []
    for item in _as_list(risk_packet.get("hard_gate_events")):
        data = _as_dict(item)
        if _event_metric_key(data) in wanted:
            hard_gate.append(data)
    for item in _as_list(risk_packet.get("elevated_events")):
        data = _as_dict(item)
        if _event_metric_key(data) in wanted:
            elevated.append(data)
    return hard_gate, elevated


def _metric_snapshots_for_metrics(risk_packet: Mapping[str, Any], metric_keys: Sequence[str]) -> list[dict[str, Any]]:
    wanted = set(metric_keys)
    out: list[dict[str, Any]] = []
    for item in _as_list(risk_packet.get("metric_snapshots")):
        data = _as_dict(item)
        name = str(data.get("name") or "").strip()
        if name in wanted:
            out.append(data)
    return out


def _watch_count_for_metrics(risk_packet: Mapping[str, Any], metric_keys: Sequence[str]) -> int:
    summary = _as_dict(risk_packet.get("watch_events_summary"))
    by_metric = _as_dict(summary.get("by_metric"))
    total = 0
    for key in metric_keys:
        try:
            total += int(by_metric.get(key) or 0)
        except Exception:
            pass
    return total


def _risk_signal_from_counts(*, hard_gate_count: int, elevated_count: int, watch_count: int) -> float:
    if hard_gate_count:
        return -1.0
    if elevated_count:
        return max(-0.9, -0.45 - min(0.35, 0.08 * elevated_count))
    if watch_count:
        return max(-0.45, -0.15 - min(0.25, 0.01 * watch_count))
    return 0.1


def _risk_level_from_counts(*, hard_gate_count: int, elevated_count: int, watch_count: int) -> str:
    if hard_gate_count:
        return "critical"
    if elevated_count:
        return "caution"
    if watch_count:
        return "watch"
    return "neutral"


def _candidate_effect_from_level(level: str) -> str:
    if level == "critical":
        return REJECT_CANDIDATE
    if level == "caution":
        return CONDITIONAL_CANDIDATE
    return SUPPLEMENT_REQUEST_CANDIDATE


def _shorten(text: Any, limit: int = 180) -> str:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(value) <= limit:
        return value
    return value[: max(0, limit - 1)].rstrip() + "…"


def _representative_events(events: Sequence[Mapping[str, Any]], *, limit: int = 8) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for event in events[:limit]:
        data = _as_dict(event)
        out.append(
            {
                "metric_key": _event_metric_key(data),
                "risk_level": data.get("risk_level", ""),
                "event_type": data.get("event_type", ""),
                "event_scope": data.get("event_scope", ""),
                "title": data.get("title", ""),
                "date": data.get("date", ""),
                "rcept_no": data.get("rcept_no", ""),
                "official_url": data.get("official_url", ""),
                "matched_keywords": _str_list(data.get("matched_keywords")),
                "snippet": _shorten(data.get("snippet", ""), 220),
            }
        )
    return out


def _metric_overview(snapshots: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    overview: list[dict[str, Any]] = []
    for snapshot in snapshots:
        data = _as_dict(snapshot)
        overview.append(
            {
                "metric_key": data.get("name", ""),
                "display_name": data.get("display_name", ""),
                "risk_label": data.get("risk_label", ""),
                "risk_signal": data.get("risk_signal", 0),
                "value": data.get("value", 0),
                "unit": data.get("unit", ""),
                "period": data.get("period", ""),
                "hard_gate_count": data.get("hard_gate_count", 0),
                "elevated_count": data.get("elevated_count", 0),
                "interpretation": data.get("interpretation", ""),
            }
        )
    return overview


def _followups_for_reputation(level: str, events: Sequence[Mapping[str, Any]]) -> list[str]:
    if level == "neutral":
        return ["Risk Agent 수집 범위 내 중대 평판 사건은 직접 확인되지 않았으나, Chair 단계에서 최근 공시·뉴스와 교차 확인한다."]
    followups = [
        "Risk Agent의 hard_gate/elevated 사건이 그룹 평판·고객신뢰·투자자 신뢰에 미치는 영향을 Auditor가 재확인한다.",
        "대표 사건의 공식 공시 원문과 최근 진행상태를 확인해 계열사 공동검토 여부를 정한다.",
    ]
    titles = [str(_as_dict(event).get("title") or "") for event in events[:3]]
    for title in titles:
        if title:
            followups.append(f"평판 리스크 세부 확인: {title}")
    return list(dict.fromkeys(followups))


def _followups_for_regulatory(
    level: str,
    events: Sequence[Mapping[str, Any]],
    *,
    law_ref_count: int,
    internal_control_unresolved: Sequence[str],
) -> list[str]:
    followups = [
        "Risk Agent의 제재·공시·시장조치 evidence와 JB Business 법령/API alignment를 함께 검증한다.",
        "JB금융지주 관점에서 금융지주회사법·감독규정·지배구조·소비자보호·내부통제 기준과 충돌 여부를 Auditor가 확인한다.",
    ]
    if law_ref_count == 0:
        followups.append("규제 리스크 판단에 필요한 법령/API 또는 공개문서 source_ref가 부족하므로 law_api_client/group_strategy_client 재수집이 필요하다.")
    for item in internal_control_unresolved:
        followups.append(str(item))
    if level in {"critical", "caution"}:
        for event in events[:3]:
            title = str(_as_dict(event).get("title") or "")
            if title:
                followups.append(f"규제 리스크 세부 확인: {title}")
    return list(dict.fromkeys([x for x in followups if x]))


def _build_reputation_risk(
    risk_packet: Mapping[str, Any],
    *,
    risk_packet_path: str,
) -> dict[str, Any]:
    hard_events, elevated_events = _events_for_metrics(risk_packet, REPUTATION_METRICS)
    watch_count = _watch_count_for_metrics(risk_packet, REPUTATION_METRICS)
    all_events = hard_events + elevated_events
    level = _risk_level_from_counts(
        hard_gate_count=len(hard_events), elevated_count=len(elevated_events), watch_count=watch_count
    )
    signal = _risk_signal_from_counts(
        hard_gate_count=len(hard_events), elevated_count=len(elevated_events), watch_count=watch_count
    )
    snapshots = _metric_snapshots_for_metrics(risk_packet, REPUTATION_METRICS)
    source_refs = [_event_source_ref(event, risk_packet_path=risk_packet_path) for event in all_events]
    if not source_refs:
        source_refs = [_metric_source_ref(snapshot, risk_packet_path=risk_packet_path) for snapshot in snapshots[:10]]
    return {
        "status": "ready",
        "risk_type": "reputation_risk",
        "display_name": "평판 리스크",
        "risk_level": level,
        "group_signal": signal,
        "candidate_label_effect": _candidate_effect_from_level(level),
        "source_agent": "risk",
        "risk_packet_path": risk_packet_path,
        "metrics_used": list(REPUTATION_METRICS),
        "metric_interpretation": REPUTATION_METRIC_INTERPRETATION,
        "hard_gate_count": len(hard_events),
        "elevated_count": len(elevated_events),
        "watch_event_count": watch_count,
        "representative_events": _representative_events(all_events),
        "metric_overview": _metric_overview(snapshots),
        "source_refs": source_refs,
        "key_risks": [
            f"평판 리스크 {level}: hard_gate {len(hard_events)}건, elevated {len(elevated_events)}건, watch {watch_count}건",
            *[_shorten(event.get("title", ""), 180) for event in all_events[:5] if _as_dict(event).get("title")],
        ],
        "required_followups": _followups_for_reputation(level, all_events),
        "interpretation": (
            "Risk Agent의 감사·소송·제재·불성실공시·시장조치·정정공시·내부통제 이벤트를 "
            "JB금융지주 그룹 평판 관제 신호로 변환했다. 최종 제한 여부는 Auditor/Chair가 결정한다."
        ),
    }


def _build_regulatory_risk(
    risk_packet: Mapping[str, Any],
    *,
    risk_packet_path: str,
    law_policy_alignment: Mapping[str, Any],
    internal_control_status: Mapping[str, Any],
) -> dict[str, Any]:
    hard_events, elevated_events = _events_for_metrics(risk_packet, REGULATORY_METRICS)
    watch_count = _watch_count_for_metrics(risk_packet, REGULATORY_METRICS)
    all_events = hard_events + elevated_events
    snapshots = _metric_snapshots_for_metrics(risk_packet, REGULATORY_METRICS)
    law_refs = _source_refs_for_law_alignment(law_policy_alignment)
    unresolved = _str_list(internal_control_status.get("unresolved_items"))
    law_ref_count = len(law_refs)

    level = _risk_level_from_counts(
        hard_gate_count=len(hard_events), elevated_count=len(elevated_events), watch_count=watch_count
    )
    # If no direct event exists but internal-control/law collection is still weak,
    # mark it as watch rather than neutral.  This is a data-quality/regulatory
    # follow-up, not an adverse company finding.
    if level == "neutral" and unresolved:
        level = "watch"
    signal = _risk_signal_from_counts(
        hard_gate_count=len(hard_events), elevated_count=len(elevated_events), watch_count=watch_count + len(unresolved)
    )

    risk_event_refs = [_event_source_ref(event, risk_packet_path=risk_packet_path) for event in all_events]
    if not risk_event_refs:
        risk_event_refs = [_metric_source_ref(snapshot, risk_packet_path=risk_packet_path) for snapshot in snapshots[:10]]
    source_refs = risk_event_refs + [ref for ref in law_refs if ref not in risk_event_refs]
    return {
        "status": "ready",
        "risk_type": "regulatory_risk",
        "display_name": "규제 리스크",
        "risk_level": level,
        "group_signal": signal,
        "candidate_label_effect": _candidate_effect_from_level(level),
        "source_agent": "risk + jb_business",
        "risk_packet_path": risk_packet_path,
        "metrics_used": list(REGULATORY_METRICS),
        "metric_interpretation": REGULATORY_METRIC_INTERPRETATION,
        "hard_gate_count": len(hard_events),
        "elevated_count": len(elevated_events),
        "watch_event_count": watch_count,
        "law_policy_source_ref_count": law_ref_count,
        "internal_control_collection_status": dict(internal_control_status),
        "internal_control_unresolved_count": len(unresolved),
        "representative_events": _representative_events(all_events),
        "metric_overview": _metric_overview(snapshots),
        "source_refs": source_refs,
        "key_risks": [
            f"규제 리스크 {level}: hard_gate {len(hard_events)}건, elevated {len(elevated_events)}건, watch {watch_count}건, law_source_ref {law_ref_count}건",
            *[_shorten(event.get("title", ""), 180) for event in all_events[:5] if _as_dict(event).get("title")],
        ],
        "required_followups": _followups_for_regulatory(
            level,
            all_events,
            law_ref_count=law_ref_count,
            internal_control_unresolved=unresolved,
        ),
        "interpretation": (
            "Risk Agent의 제재·공시·시장조치·감사·내부통제 이벤트를 JB Business의 법령/API·내부통제 alignment와 결합해 "
            "JB금융지주 규제 정합성 점검 신호로 변환했다. 최종 취급 제한 여부는 Auditor/Chair가 결정한다."
        ),
    }




def _followups_for_risk_only_lane(
    *,
    display_name: str,
    level: str,
    events: Sequence[Mapping[str, Any]],
    metric_keys: Sequence[str],
) -> list[str]:
    if level == "neutral":
        return [f"{display_name}: Risk Agent 수집 범위 내 중대 사건은 직접 확인되지 않았으나, Auditor 단계에서 최신 공시와 교차 확인한다."]
    followups = [
        f"{display_name}: Risk Agent 사건의 공식 공시 원문·최근 진행상태·계열사 영향 범위를 Auditor가 재확인한다.",
        f"{display_name}: 사용 metric={', '.join(metric_keys)} 기준의 hard/elevated/watch 분류가 과대·과소평가되지 않았는지 확인한다.",
    ]
    for event in events[:3]:
        title = str(_as_dict(event).get("title") or "").strip()
        if title:
            followups.append(f"{display_name} 세부 확인: {title}")
    return list(dict.fromkeys(followups))


def _build_risk_only_group_lane(
    risk_packet: Mapping[str, Any],
    *,
    lane_key: str,
    risk_packet_path: str,
) -> dict[str, Any]:
    cfg = _as_dict(RISK_ONLY_GROUP_RISK_METRICS.get(lane_key))
    metric_keys = tuple(str(x) for x in _as_list(cfg.get("metrics")) if str(x).strip())
    hard_events, elevated_events = _events_for_metrics(risk_packet, metric_keys)
    watch_count = _watch_count_for_metrics(risk_packet, metric_keys)
    all_events = hard_events + elevated_events
    snapshots = _metric_snapshots_for_metrics(risk_packet, metric_keys)
    level = _risk_level_from_counts(
        hard_gate_count=len(hard_events), elevated_count=len(elevated_events), watch_count=watch_count
    )
    signal = _risk_signal_from_counts(
        hard_gate_count=len(hard_events), elevated_count=len(elevated_events), watch_count=watch_count
    )
    source_refs = [_event_source_ref(event, risk_packet_path=risk_packet_path) for event in all_events]
    if not source_refs:
        source_refs = [_metric_source_ref(snapshot, risk_packet_path=risk_packet_path) for snapshot in snapshots[:10]]
    display_name = str(cfg.get("display_name") or lane_key)
    return {
        "status": "ready",
        "risk_type": lane_key,
        "display_name": display_name,
        "metric_name": str(cfg.get("metric_name") or f"group_{lane_key}"),
        "risk_level": level,
        "group_signal": signal,
        "candidate_label_effect": _candidate_effect_from_level(level),
        "source_agent": "risk",
        "risk_packet_path": risk_packet_path,
        "metrics_used": list(metric_keys),
        "hard_gate_count": len(hard_events),
        "elevated_count": len(elevated_events),
        "watch_event_count": watch_count,
        "representative_events": _representative_events(all_events),
        "metric_overview": _metric_overview(snapshots),
        "literature_basis": _as_list(cfg.get("literature_basis")),
        "source_refs": source_refs,
        "key_risks": [
            f"{display_name} {level}: hard_gate {len(hard_events)}건, elevated {len(elevated_events)}건, watch {watch_count}건",
            *[_shorten(event.get("title", ""), 180) for event in all_events[:5] if _as_dict(event).get("title")],
        ],
        "required_followups": _followups_for_risk_only_lane(
            display_name=display_name, level=level, events=all_events, metric_keys=metric_keys
        ),
        "interpretation": str(cfg.get("interpretation") or "Risk Agent 사건을 그룹 리스크 보조 신호로 변환했다."),
        "decision_boundary": {
            "final_decision_allowed": False,
            "owner": "Auditor Step 3~4 and Chair",
            "note": "Risk Agent packet만 사용한 보조 그룹 리스크 신호이며, 최종 승인/부결 판단은 하지 않는다.",
        },
    }


def _missing_risk_only_group_lane(lane_key: str) -> dict[str, Any]:
    cfg = _as_dict(RISK_ONLY_GROUP_RISK_METRICS.get(lane_key))
    return {
        "status": "missing_risk_packet",
        "risk_type": lane_key,
        "display_name": str(cfg.get("display_name") or lane_key),
        "metric_name": str(cfg.get("metric_name") or f"group_{lane_key}"),
        "risk_level": "insufficient",
        "group_signal": 0.0,
        "source_agent": "risk",
        "metrics_used": list(_as_list(cfg.get("metrics"))),
        "literature_basis": _as_list(cfg.get("literature_basis")),
        "required_followups": ["Risk Agent packet을 먼저 생성한 뒤 JB Business Agent를 재실행한다."],
    }


def _additional_risk_only_lanes(
    risk_packet: Mapping[str, Any],
    *,
    risk_packet_path: str,
) -> dict[str, dict[str, Any]]:
    return {
        lane_key: _build_risk_only_group_lane(risk_packet, lane_key=lane_key, risk_packet_path=risk_packet_path)
        for lane_key in RISK_ONLY_GROUP_RISK_METRICS
    }


def _missing_additional_risk_only_lanes() -> dict[str, dict[str, Any]]:
    return {lane_key: _missing_risk_only_group_lane(lane_key) for lane_key in RISK_ONLY_GROUP_RISK_METRICS}

FINANCIAL_RISK_EVENT_METRICS: tuple[str, ...] = (
    "audit_opinion",
    "going_concern",
    "restatement_correction_events",
    "internal_control_weakness_events",
    "financing_overhang_events",
    "unfaithful_disclosure",
    "trading_halt_warning",
)

FINANCIAL_RISK_FINANCE_METRICS: tuple[str, ...] = (
    "debt_ratio",
    "current_ratio",
    "ocf_coverage",
    "net_debt_to_ebitda",
    "ebitda_interest_coverage",
    "debt_due_within_1y_ratio",
    "fcf",
    "sales_growth",
    "operating_margin",
    "rnd_intensity",
)

FINANCIAL_RISK_LITERATURE_BASIS: list[dict[str, Any]] = [
    {
        "source_type": "supervisory_standard",
        "title": "Basel Committee principles for credit risk management",
        "use_in_metric": "재무 안정성·상환능력·차입금 구조를 그룹 차원의 신용위험 관제 신호로 연결",
        "mapped_metrics": ["debt_ratio", "current_ratio", "ocf_coverage", "net_debt_to_ebitda", "debt_due_within_1y_ratio"],
    },
    {
        "source_type": "financial_distress_literature",
        "title": "Beaver 1966 / Altman 1968 / Ohlson 1980 financial-ratio distress literature",
        "use_in_metric": "현금흐름·레버리지·유동성·수익성 지표를 부실위험 KRI로 해석",
        "mapped_metrics": ["ocf_coverage", "debt_ratio", "current_ratio", "operating_margin", "fcf"],
    },
    {
        "source_type": "accounting_internal_control_literature",
        "title": "ICFR / restatement / going-concern disclosure literature",
        "use_in_metric": "재무보고 신뢰성·계속기업·정정공시 사건을 그룹 재무 리스크 보조 신호로 결합",
        "mapped_metrics": ["audit_opinion", "going_concern", "restatement_correction_events", "internal_control_weakness_events"],
    },
    {
        "source_type": "corporate_finance_literature",
        "title": "Asquith & Mullins 1986 equity issue and dilution literature",
        "use_in_metric": "CB/BW/유상증자 등 희석성 자금조달 이벤트를 그룹 재무 리스크·후속 투자조건 확인 신호로 연결",
        "mapped_metrics": ["financing_overhang_events"],
    },
]


def _finance_bridge_from_bundle(bundle: Mapping[str, Any]) -> dict[str, Any]:
    try:
        from .finance_bridge import build_finance_credit_bridge
    except Exception as exc:  # pragma: no cover
        return {
            "status": "missing",
            "found": False,
            "data_gaps": [f"finance_bridge_import_error: {exc}"],
            "required_followups": ["Finance bridge import 오류를 확인하고 JB Business를 재실행한다."],
            "source_refs": [],
        }

    company_dir = str(bundle.get("company_dir") or bundle.get("company") or "company")
    company = str(bundle.get("company") or company_dir)
    field = str(bundle.get("field") or "반도체")
    try:
        return build_finance_credit_bridge(company_dir=company_dir, company=company, field=field)
    except Exception as exc:  # pragma: no cover
        return {
            "status": "missing",
            "found": False,
            "data_gaps": [f"finance_bridge_build_error: {exc}"],
            "required_followups": ["Finance Agent packet 연결 오류를 확인하고 JB Business를 재실행한다."],
            "source_refs": [],
        }


def _risk_points_from_finance_metrics(metrics: Mapping[str, Any]) -> tuple[float, list[str]]:
    points = 0.0
    reasons: list[str] = []

    def add(condition: bool, weight: float, reason: str) -> None:
        nonlocal points
        if condition:
            points += weight
            reasons.append(reason)

    label = str(metrics.get("domain_label") or "").lower()
    score = _to_float(metrics.get("finance_credit_score"))
    debt_ratio = _to_float(metrics.get("debt_ratio"))
    current_ratio = _to_float(metrics.get("current_ratio"))
    ocf_coverage = _to_float(metrics.get("ocf_coverage"))
    net_debt_to_ebitda = _to_float(metrics.get("net_debt_to_ebitda"))
    ebitda_interest_coverage = _to_float(metrics.get("ebitda_interest_coverage"))
    due_1y = _to_float(metrics.get("debt_due_within_1y_ratio"))
    fcf = _to_float(metrics.get("fcf"))
    operating_margin = _to_float(metrics.get("operating_margin"))
    missing_critical_count = _to_float(metrics.get("missing_critical_count"), 0.0) or 0.0

    add(label == "critical", 4.0, "finance_domain_label_critical")
    add(label == "caution", 2.0, "finance_domain_label_caution")
    add(label == "insufficient", 2.0, "finance_domain_label_insufficient")
    add(score is not None and score < 35, 3.0, "finance_credit_score_lt_35")
    add(score is not None and 35 <= score < 50, 2.0, "finance_credit_score_35_50")
    add(debt_ratio is not None and debt_ratio >= 200, 2.0, "debt_ratio_ge_200")
    add(debt_ratio is not None and 150 <= debt_ratio < 200, 1.0, "debt_ratio_ge_150")
    add(current_ratio is not None and current_ratio < 80, 2.0, "current_ratio_lt_80")
    add(current_ratio is not None and 80 <= current_ratio < 100, 1.0, "current_ratio_lt_100")
    add(ocf_coverage is None, 1.0, "ocf_coverage_missing")
    add(ocf_coverage is not None and ocf_coverage < 0.2, 2.0, "ocf_coverage_lt_0_2")
    add(ocf_coverage is not None and 0.2 <= ocf_coverage < 0.4, 1.0, "ocf_coverage_lt_0_4")
    add(net_debt_to_ebitda is not None and net_debt_to_ebitda > 4, 2.0, "net_debt_to_ebitda_gt_4")
    add(net_debt_to_ebitda is not None and 3 < net_debt_to_ebitda <= 4, 1.0, "net_debt_to_ebitda_gt_3")
    add(ebitda_interest_coverage is not None and ebitda_interest_coverage < 1.5, 2.0, "ebitda_interest_coverage_lt_1_5")
    add(ebitda_interest_coverage is not None and 1.5 <= ebitda_interest_coverage < 3, 1.0, "ebitda_interest_coverage_lt_3")
    add(due_1y is None, 1.0, "debt_due_within_1y_missing")
    add(due_1y is not None and due_1y >= 60, 2.0, "debt_due_within_1y_ge_60")
    add(due_1y is not None and 40 <= due_1y < 60, 1.0, "debt_due_within_1y_ge_40")
    add(fcf is not None and fcf < 0, 2.0, "fcf_negative")
    add(operating_margin is not None and operating_margin < 0, 1.0, "operating_margin_negative")
    add(missing_critical_count > 0, min(2.0, missing_critical_count), "finance_missing_critical_metric_exists")
    return points, reasons


def _financial_risk_level_and_signal(*, finance_points: float, hard_gate_count: int, elevated_count: int, watch_count: int) -> tuple[str, float]:
    total = finance_points + hard_gate_count * 4.0 + elevated_count * 2.0 + min(3.0, watch_count * 0.25)
    if hard_gate_count or total >= 9.0:
        return "critical", -1.0
    if total >= 5.0:
        return "caution", max(-0.9, -0.45 - min(0.35, 0.04 * total))
    if total >= 2.0 or watch_count:
        return "watch", max(-0.45, -0.15 - min(0.2, 0.03 * total))
    return "neutral", 0.1


def _build_missing_financial_risk(finance_bridge: Mapping[str, Any] | None = None, *, reason: str = "missing_required_packet") -> dict[str, Any]:
    bridge = _as_dict(finance_bridge)
    followups = _str_list(bridge.get("required_followups")) or ["Finance Agent와 Risk Agent packet을 생성한 뒤 JB Business Agent를 재실행한다."]
    data_gaps = _str_list(bridge.get("data_gaps")) or [reason]
    return {
        "status": "missing",
        "risk_type": "financial_risk",
        "display_name": "재무 리스크",
        "risk_level": "insufficient",
        "group_signal": 0.0,
        "candidate_label_effect": SUPPLEMENT_REQUEST_CANDIDATE,
        "source_agent": "finance + risk",
        "finance_bridge_status": bridge.get("status"),
        "data_gaps": data_gaps,
        "required_followups": followups,
        "interpretation": "Finance + Risk 기반 그룹 재무 리스크 산출에 필요한 packet 또는 핵심 지표가 부족하다.",
    }


def _build_financial_risk(
    finance_bridge: Mapping[str, Any],
    risk_packet: Mapping[str, Any],
    *,
    risk_packet_path: str,
) -> dict[str, Any]:
    bridge = _as_dict(finance_bridge)
    if bridge.get("status") != "ready":
        return _build_missing_financial_risk(bridge, reason="Finance Agent bridge not ready")

    finance_metrics = _as_dict(bridge.get("key_metrics"))
    finance_points, finance_reasons = _risk_points_from_finance_metrics(finance_metrics)

    hard_events, elevated_events = _events_for_metrics(risk_packet, FINANCIAL_RISK_EVENT_METRICS)
    watch_count = _watch_count_for_metrics(risk_packet, FINANCIAL_RISK_EVENT_METRICS)
    all_events = hard_events + elevated_events
    snapshots = _metric_snapshots_for_metrics(risk_packet, FINANCIAL_RISK_EVENT_METRICS)
    level, signal = _financial_risk_level_and_signal(
        finance_points=finance_points,
        hard_gate_count=len(hard_events),
        elevated_count=len(elevated_events),
        watch_count=watch_count,
    )

    risk_event_refs = [_event_source_ref(event, risk_packet_path=risk_packet_path) for event in all_events]
    if not risk_event_refs:
        risk_event_refs = [_metric_source_ref(snapshot, risk_packet_path=risk_packet_path) for snapshot in snapshots[:10]]

    source_refs: list[dict[str, Any]] = []
    for ref in _as_list(bridge.get("source_refs")) + risk_event_refs:
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in source_refs:
            source_refs.append(ref_dict)

    key_risks = [
        f"재무 리스크 {level}: finance_points={round(finance_points, 2)}, hard_gate {len(hard_events)}건, elevated {len(elevated_events)}건, watch {watch_count}건",
    ]
    for reason in finance_reasons[:8]:
        key_risks.append(f"Finance ratio signal: {reason}")
    for event in all_events[:5]:
        title = str(_as_dict(event).get("title") or "").strip()
        if title:
            key_risks.append(_shorten(title, 180))

    required_followups = [
        "Finance Agent의 상환능력·차입금 구조와 Risk Agent의 재무보고/자금조달/시장조치 사건을 Auditor가 교차 검증한다.",
        "JB금융지주 관점에서 해당 기업의 재무 리스크가 전북은행·광주은행·JB우리캐피탈 공동검토 조건에 미치는 영향을 확인한다.",
    ]
    if level in {"critical", "caution"}:
        required_followups.append("차입금 만기구조, 차환 가능성, 담보/보증 보강, 최근 감사·정정·공시 사건의 현재 진행상태를 추가 확인한다.")
    for reason in finance_reasons[:5]:
        required_followups.append(f"재무 리스크 세부 확인: {reason}")

    return {
        "status": "ready",
        "risk_type": "financial_risk",
        "display_name": "재무 리스크",
        "risk_level": level,
        "group_signal": signal,
        "candidate_label_effect": _candidate_effect_from_level(level),
        "source_agent": "finance + risk",
        "finance_bridge_status": bridge.get("status"),
        "finance_packet_path": bridge.get("packet_path"),
        "risk_packet_path": risk_packet_path,
        "finance_domain_label": bridge.get("domain_label"),
        "finance_domain_signal": bridge.get("domain_signal"),
        "finance_credit_score": bridge.get("finance_credit_score"),
        "finance_points": round(finance_points, 2),
        "finance_score_reasons": finance_reasons,
        "risk_event_metrics_used": list(FINANCIAL_RISK_EVENT_METRICS),
        "finance_metrics_used": list(FINANCIAL_RISK_FINANCE_METRICS),
        "hard_gate_count": len(hard_events),
        "elevated_count": len(elevated_events),
        "watch_event_count": watch_count,
        "finance_metric_overview": {key: finance_metrics.get(key) for key in FINANCIAL_RISK_FINANCE_METRICS},
        "finance_metric_policy": finance_metrics.get("finance_metric_policy"),
        "annual_screening_period": finance_metrics.get("annual_screening_period"),
        "interim_reference_period": finance_metrics.get("interim_reference_period"),
        "representative_events": _representative_events(all_events),
        "metric_overview": _metric_overview(snapshots),
        "source_refs": source_refs,
        "literature_basis": FINANCIAL_RISK_LITERATURE_BASIS,
        "key_risks": list(dict.fromkeys(key_risks)),
        "required_followups": list(dict.fromkeys(required_followups)),
        "interpretation": (
            "기획안 Step 2의 JB금융지주 그룹 리스크 중 재무 리스크 항목을 Finance Agent의 "
            "상환능력·차입금 구조·재무 안정성 지표와 Risk Agent의 감사/정정/자금조달/시장조치 사건을 결합해 산출했다. "
            "이는 그룹 관제용 KRI이며 최종 승인/부결은 Auditor/Chair가 결정한다."
        ),
    }


def _build_deferred_financial_risk() -> dict[str, Any]:
    # Backward-compatible alias for old imports/tests. New runs should call
    # _build_financial_risk() through build_group_risk_assessment().
    return _build_missing_financial_risk(reason="legacy_deferred_financial_risk_placeholder")


def build_group_risk_assessment(
    bundle: Mapping[str, Any],
    *,
    law_policy_alignment: Mapping[str, Any],
    internal_control_status: Mapping[str, Any],
) -> dict[str, Any]:
    """Build JB금융지주 group-risk handoff metrics.

    This function now produces three Step 2 group-risk lanes:
    reputation_risk, regulatory_risk, and financial_risk.  The financial risk
    lane combines Finance Agent repayment/debt-structure signals with Risk
    Agent financial-reporting/capital-market events.
    """

    finance_bridge = _finance_bridge_from_bundle(bundle)
    risk_packet, risk_packet_path, checked_paths = load_risk_agent_packet(bundle)
    if not risk_packet:
        return {
            "version": GROUP_RISK_BRIDGE_VERSION,
            "status": "INSUFFICIENT_RISK_PACKET",
            "scope": "JB금융지주 그룹 리스크: 평판 리스크·규제 리스크·재무 리스크 연결",
            "risk_packet_found": False,
            "checked_paths": checked_paths,
            "reputation_risk": {
                "status": "missing_risk_packet",
                "risk_type": "reputation_risk",
                "display_name": "평판 리스크",
                "risk_level": "insufficient",
                "group_signal": 0.0,
                "source_agent": "risk",
                "required_followups": ["Risk Agent packet을 먼저 생성한 뒤 JB Business Agent를 재실행한다."],
            },
            "regulatory_risk": {
                "status": "missing_risk_packet",
                "risk_type": "regulatory_risk",
                "display_name": "규제 리스크",
                "risk_level": "insufficient",
                "group_signal": 0.0,
                "source_agent": "risk + jb_business",
                "required_followups": ["Risk Agent packet과 JB Business 법령/API alignment를 함께 확인한다."],
            },
            "financial_risk": _build_missing_financial_risk(finance_bridge, reason="Risk Agent packet not found for Finance + Risk financial risk"),
            "risk_only_group_risks": _missing_additional_risk_only_lanes(),
            "source_refs": [],
            "data_gaps": ["Risk Agent packet not found for group risk assessment"],
            "required_followups": ["Run risk_agent before jb_business_agent for group risk assessment"],
            "decision_boundary": {
                "final_decision_allowed": False,
                "owner": "Auditor Step 3~4 and Chair",
            },
        }

    reputation = _build_reputation_risk(risk_packet, risk_packet_path=risk_packet_path)
    regulatory = _build_regulatory_risk(
        risk_packet,
        risk_packet_path=risk_packet_path,
        law_policy_alignment=law_policy_alignment,
        internal_control_status=internal_control_status,
    )
    risk_only_group_risks = _additional_risk_only_lanes(risk_packet, risk_packet_path=risk_packet_path)
    financial = _build_financial_risk(finance_bridge, risk_packet, risk_packet_path=risk_packet_path)
    source_refs: list[dict[str, Any]] = []
    for block in (reputation, regulatory, financial, *risk_only_group_risks.values()):
        for ref in _as_list(block.get("source_refs")):
            ref_dict = _as_dict(ref)
            if ref_dict and ref_dict not in source_refs:
                source_refs.append(ref_dict)

    data_gaps: list[str] = []
    if reputation.get("risk_level") == "insufficient":
        data_gaps.append("평판 리스크 산출을 위한 Risk Agent event evidence 부족")
    if regulatory.get("risk_level") == "insufficient":
        data_gaps.append("규제 리스크 산출을 위한 Risk Agent/JB Business alignment evidence 부족")
    if financial.get("risk_level") == "insufficient":
        data_gaps.append("재무 리스크 산출을 위한 Finance Agent/Risk Agent evidence 부족")

    return {
        "version": GROUP_RISK_BRIDGE_VERSION,
        "status": "GROUP_RISK_ASSESSMENT_READY",
        "scope": "JB금융지주 그룹 리스크: 평판 리스크·규제 리스크·재무 리스크 연결",
        "risk_packet_found": True,
        "risk_packet_path": risk_packet_path,
        "risk_agent_status": risk_packet.get("status", ""),
        "risk_agent_domain_label": risk_packet.get("domain_label", ""),
        "risk_agent_domain_signal": risk_packet.get("domain_signal", 0),
        "reputation_risk": reputation,
        "regulatory_risk": regulatory,
        "financial_risk": financial,
        "risk_only_group_risks": risk_only_group_risks,
        "source_refs": source_refs,
        "data_gaps": data_gaps,
        "required_followups": list(
            dict.fromkeys(
                _str_list(reputation.get("required_followups"))
                + _str_list(regulatory.get("required_followups"))
                + [x for lane in risk_only_group_risks.values() for x in _str_list(lane.get("required_followups"))]
            )
        ),
        "decision_boundary": {
            "final_decision_allowed": False,
            "owner": "Auditor Step 3~4 and Chair",
            "note": "JB Business Agent는 그룹 리스크 후보 신호만 생성하고 최종 취급 제한 판단은 하지 않는다.",
        },
    }


def group_risk_source_refs(group_risk_assessment: Mapping[str, Any]) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for ref in _as_list(_as_dict(group_risk_assessment).get("source_refs")):
        ref_dict = _as_dict(ref)
        if ref_dict and ref_dict not in refs:
            refs.append(ref_dict)
    return refs
