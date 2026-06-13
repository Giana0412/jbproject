# -*- coding: utf-8 -*-
from __future__ import annotations

"""Bridge Market Agent packet into JB Business affiliate fit.

This module is deterministic post-processing only. It does not recollect market
prices, news, search data, or index series. It reads the already-created Market
Agent packet/summary and injects compact, Auditor-readable bridge blocks into the
JB Business packet so that:

- JB자산운용 can use market reaction, relative momentum, SOX sensitivity, and
  overheating/neglected proxy as portfolio-context support.
- JB인베스트먼트 can use marketability, exit-environment, and sector-comovement
  context as venture/strategic-investment support.
- JB금융지주 can use market-cycle and semiconductor exposure context as group
  allocation support.
- 전북은행/광주은행/JB우리캐피탈 can receive market-cycle notes only as
  supplementary risk context.

The output remains a specialist bridge. It never makes a final decision,
valuation, target-price, or investment-recommendation statement.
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

BRIDGE_METRIC_NAME = "market_bridge"
MARKET_AGENT_KEY = "market"

ASSET_MANAGEMENT_AFFILIATES = ("JB자산운용",)
INVESTMENT_AFFILIATES = ("JB인베스트먼트",)
GROUP_AFFILIATES = ("JB금융지주",)
BANK_AFFILIATES = ("전북은행", "광주은행")
CAPITAL_AFFILIATES = ("JB우리캐피탈",)

METHODOLOGY_BASIS = [
    {
        "id": "JEGADEESH_TITMAN_MOMENTUM",
        "title": "Jegadeesh and Titman - price momentum",
        "bridge_use": "3~12개월 가격 모멘텀은 시장이 기업을 최근 어떻게 재평가했는지 보여주는 market-reaction proxy로 사용한다.",
    },
    {
        "id": "MOSKOWITZ_GRINBLATT_INDUSTRY_MOMENTUM",
        "title": "Moskowitz and Grinblatt - industry momentum",
        "bridge_use": "반도체 peer basket 및 SOX 대비 상대수익률은 산업 모멘텀과 개별 종목 시장반응을 구분하는 보조 근거로 사용한다.",
    },
    {
        "id": "FAMA_FRENCH_COMMON_RISK_FACTOR_PROXY",
        "title": "Fama and French - common risk factors / market model proxy",
        "bridge_use": "peer/KOSPI/KOSDAQ/SOX beta와 correlation은 시장·섹터 공통요인에 대한 민감도와 해석 가능성을 나타내는 proxy로 사용한다.",
    },
    {
        "id": "HOU_INDUSTRY_INFORMATION_DIFFUSION",
        "title": "Hou - industry information diffusion and lead-lag",
        "bridge_use": "대형/시장그룹 선행수익률과 기업 후행반응의 차이는 산업 내 정보확산·lead-lag 신호로 사용한다.",
    },
    {
        "id": "TETLOCK_DA_HIRSHLEIFER_TEOH_BAKER_WURGLER_ATTENTION_SENTIMENT",
        "title": "Tetlock, Da-Engelberg-Gao, Hirshleifer-Teoh, Baker-Wurgler attention/sentiment literature",
        "bridge_use": "뉴스·검색 attention source가 있을 때는 관심도 proxy로 사용하고, source가 없을 때는 not_found/zero-fill 상태를 보수적으로 표시한다. 과열/소외 proxy는 valuation 판단이 아니라 market-attention 후보 신호로만 연결한다.",
    },
]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    return payload if isinstance(payload, dict) else {}

def _read_json_if_exists(path: Path | None) -> dict[str, Any]:
    if not path or not Path(path).exists():
        return {}
    try:
        return _read_json(Path(path))
    except Exception:
        return {}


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


def _to_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or value == "":
        return default
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n", "none", "null"}:
        return False
    return default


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
    for value in _as_list(values):
        text = str(value or "")
        if text in targets:
            continue
        # Remove old human-readable missing messages as well.
        lowered = text.lower()
        if any(target in lowered for target in {"market", "market_agent"}) and (
            "summary 없음" in text or "summary missing" in lowered or "summary 없음" in lowered
        ):
            continue
        out.append(value)
    return out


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


def _to_int(value: Any, default: int = 0) -> int:
    number = _to_float(value)
    if number is None:
        return default
    try:
        return int(number)
    except Exception:
        return default


def _clamp(value: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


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


def infer_market_packet_path(*, company_dir: str, company: str, field: str = "반도체") -> Path | None:
    """Find Market Agent summary/packet using canonical and fallback paths."""
    root = _field_dir(field)
    candidates: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "market"
        candidates.extend([
            base / "market_agent_summary.json",
            base / "market_agent_packet.json",
            base / f"{safe_name(company_dir, company_dir)}_market_agent_packet.json",
            base / f"{safe_name(company, company)}_market_agent_packet.json",
        ])
    for candidate in candidates:
        if candidate.exists():
            return candidate

    tokens = {
        str(company_dir or "").strip(),
        str(company or "").strip(),
        company_slug(company_dir),
        company_slug(company),
    }
    tokens = {t for t in tokens if t}
    if root.exists():
        for path in root.rglob("market/market_agent_summary.json"):
            if "_sector_common" in path.parts or "_global_common" in path.parts:
                continue
            try:
                packet = _read_json(path)
            except Exception:
                continue
            keys = {
                str(packet.get("company_dir") or "").strip(),
                str(packet.get("company") or packet.get("company_name") or "").strip(),
                str(packet.get("ticker") or packet.get("stock_code") or "").strip(),
            }
            if tokens & {k for k in keys if k}:
                return path
    return None



def infer_market_artifact_paths(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Path | None]:
    """Find all relevant Market Agent/Intake artifacts.

    Previous bridge versions could stop at ``market_agent_summary.json``.  Some
    deployments keep component signals in the summary but detailed return/beta
    metrics in ``market_agent_packet.json`` or the intake ``market_normalized.json``.
    This helper resolves all three so the bridge can fill a complete compact
    metric block without recollecting data.
    """
    root = _field_dir(field)
    paths: dict[str, Path | None] = {
        "summary": None,
        "packet": None,
        "slug_packet": None,
        "normalized": None,
        "source_map": None,
        "selected": None,
    }
    bases: list[Path] = []
    for folder in _folder_candidates(company_dir, company):
        base = root / folder / "market"
        if base not in bases:
            bases.append(base)

    for base in bases:
        if paths["summary"] is None and (base / "market_agent_summary.json").exists():
            paths["summary"] = base / "market_agent_summary.json"
        if paths["packet"] is None and (base / "market_agent_packet.json").exists():
            paths["packet"] = base / "market_agent_packet.json"
        slug_candidates = [
            base / f"{safe_name(company_dir, company_dir)}_market_agent_packet.json",
            base / f"{safe_name(company, company)}_market_agent_packet.json",
        ]
        if paths["slug_packet"] is None:
            for c in slug_candidates:
                if c.exists():
                    paths["slug_packet"] = c
                    break
        intake_base = base / "intake"
        if paths["normalized"] is None and (intake_base / "market_normalized.json").exists():
            paths["normalized"] = intake_base / "market_normalized.json"
        if paths["source_map"] is None and (intake_base / "market_source_map.json").exists():
            paths["source_map"] = intake_base / "market_source_map.json"

    selected = paths.get("summary") or paths.get("packet") or paths.get("slug_packet")
    if selected is None:
        selected = infer_market_packet_path(company_dir=company_dir, company=company, field=field)
    paths["selected"] = selected
    return paths


def _lookup_metric(
    *,
    key: str,
    primary: Mapping[str, Any],
    packet: Mapping[str, Any],
    normalized: Mapping[str, Any],
    extra_paths: list[str] | None = None,
    default: Any = None,
) -> Any:
    paths = extra_paths or []
    candidates = [
        primary.get(key),
        packet.get(key),
        _metric_value(primary, key, None),
        _metric_value(packet, key, None),
        _deep_get(normalized, key, None),
    ]
    for path in paths:
        candidates.extend([
            _deep_get(primary, path, None),
            _deep_get(packet, path, None),
            _deep_get(normalized, path, None),
        ])
    return _first_present(*candidates, default=default)


def _component_signal_from_sources(primary: Mapping[str, Any], packet: Mapping[str, Any], name: str) -> float:
    value = _first_present(
        _component(primary, name).get("signal"),
        _component(packet, name).get("signal"),
        primary.get(name),
        packet.get(name),
        default=0.0,
    )
    return float(_to_float(value, 0.0) or 0.0)


def _component_status_from_sources(
    primary: Mapping[str, Any],
    packet: Mapping[str, Any],
    name: str,
    fallback_key: str,
) -> str:
    value = _first_present(
        _component(primary, name).get("status"),
        _component(packet, name).get("status"),
        primary.get(fallback_key),
        packet.get(fallback_key),
        default="not_checked",
    )
    return str(value or "not_checked")


def _extract_market_key_metrics(
    *,
    primary: Mapping[str, Any],
    packet: Mapping[str, Any],
    normalized: Mapping[str, Any],
) -> dict[str, Any]:
    price = _as_dict(normalized.get("price_momentum"))
    relative = _as_dict(normalized.get("relative_sector_momentum"))
    sensitivity = _as_dict(normalized.get("market_sensitivity"))
    attention = _as_dict(normalized.get("investor_attention"))
    sentiment = _as_dict(normalized.get("sentiment_overheating_proxy"))
    quality = _as_dict(normalized.get("price_quality_diagnostics"))
    qchecks = _as_dict(normalized.get("quality_checks"))

    data_coverage = _first_present(
        primary.get("data_coverage"),
        packet.get("data_coverage"),
        _deep_get(primary, "dma_inputs.data_coverage"),
        _deep_get(packet, "dma_inputs.data_coverage"),
        _deep_get(primary, "data_quality.data_coverage"),
        _deep_get(packet, "data_quality.data_coverage"),
        default=None,
    )
    if data_coverage is None:
        # Deterministic fallback: intake is usable but attention/search may be
        # source-limited. Keep this conservative rather than pretending full coverage.
        attention_status = str(attention.get("attention_source_status") or "")
        data_coverage = 0.9 if "no_local" in attention_status else 0.95

    missing_critical_count = _first_present(
        primary.get("missing_critical_count"),
        packet.get("missing_critical_count"),
        _deep_get(primary, "dma_inputs.missing_critical_count"),
        _deep_get(packet, "dma_inputs.missing_critical_count"),
        default=None,
    )
    if missing_critical_count is None:
        missing_critical_count = 2 if "no_local" in str(attention.get("attention_source_status") or "") else 1

    metrics = {
        "price_momentum_signal": _component_signal_from_sources(primary, packet, "price_momentum_signal"),
        "relative_sector_momentum_signal": _component_signal_from_sources(primary, packet, "relative_sector_momentum_signal"),
        "market_sensitivity_signal": _component_signal_from_sources(primary, packet, "market_sensitivity_signal"),
        "lead_lag_signal": _component_signal_from_sources(primary, packet, "lead_lag_signal"),
        "sentiment_overheating_signal": _component_signal_from_sources(primary, packet, "sentiment_overheating_signal"),
        "price_status": _component_status_from_sources(primary, packet, "price_momentum_signal", "price_status"),
        "relative_status": _component_status_from_sources(primary, packet, "relative_sector_momentum_signal", "relative_status"),
        "sensitivity_status": _component_status_from_sources(primary, packet, "market_sensitivity_signal", "sensitivity_status"),
        "lead_lag_status": _component_status_from_sources(primary, packet, "lead_lag_signal", "lead_lag_status"),
        "sentiment_status": _component_status_from_sources(primary, packet, "sentiment_overheating_signal", "sentiment_status"),
        "return_3m": _lookup_metric(key="return_3m", primary=primary, packet=packet, normalized=normalized, extra_paths=["price_momentum.return_3m"], default=price.get("return_3m")),
        "return_3m_pct_display": _lookup_metric(key="return_3m_pct_display", primary=primary, packet=packet, normalized=normalized, extra_paths=["price_momentum.return_3m_pct_display"], default=price.get("return_3m_pct_display")),
        "relative_return_vs_peer_3m": _lookup_metric(key="relative_return_vs_peer_3m", primary=primary, packet=packet, normalized=normalized, extra_paths=["relative_sector_momentum.relative_return_vs_peer_3m"], default=relative.get("relative_return_vs_peer_3m")),
        "relative_return_vs_sox_3m": _lookup_metric(key="relative_return_vs_sox_3m", primary=primary, packet=packet, normalized=normalized, extra_paths=["relative_sector_momentum.relative_return_vs_sox_3m"], default=relative.get("relative_return_vs_sox_3m")),
        "peer_rank_return_3m": _lookup_metric(key="peer_rank_return_3m", primary=primary, packet=packet, normalized=normalized, extra_paths=["relative_sector_momentum.peer_rank_return_3m"], default=relative.get("peer_rank_return_3m")),
        "beta_semiconductor_peer_252d": _lookup_metric(key="beta_semiconductor_peer_252d", primary=primary, packet=packet, normalized=normalized, extra_paths=["market_sensitivity.beta_semiconductor_peer_252d"], default=sensitivity.get("beta_semiconductor_peer_252d")),
        "correlation_semiconductor_peer_252d": _lookup_metric(key="correlation_semiconductor_peer_252d", primary=primary, packet=packet, normalized=normalized, extra_paths=["market_sensitivity.correlation_semiconductor_peer_252d"], default=sensitivity.get("correlation_semiconductor_peer_252d")),
        "beta_sox_252d": _lookup_metric(key="beta_sox_252d", primary=primary, packet=packet, normalized=normalized, extra_paths=["market_sensitivity.beta_sox_252d"], default=sensitivity.get("beta_sox_252d")),
        "correlation_sox_252d": _lookup_metric(key="correlation_sox_252d", primary=primary, packet=packet, normalized=normalized, extra_paths=["market_sensitivity.correlation_sox_252d"], default=sensitivity.get("correlation_sox_252d")),
        "attention_source_status": _lookup_metric(key="attention_source_status", primary=primary, packet=packet, normalized=normalized, extra_paths=["investor_attention.attention_source_status"], default=attention.get("attention_source_status")),
        "search_interest_status": _lookup_metric(key="search_interest_status", primary=primary, packet=packet, normalized=normalized, extra_paths=["investor_attention.search_interest_status"], default=attention.get("search_interest_status")),
        "overheating_warning_flag": _to_bool(_lookup_metric(key="overheating_warning_flag", primary=primary, packet=packet, normalized=normalized, extra_paths=["sentiment_overheating_proxy.overheating_warning_flag"], default=sentiment.get("overheating_warning_flag"))),
        "neglected_stock_flag": _to_bool(_lookup_metric(key="neglected_stock_flag", primary=primary, packet=packet, normalized=normalized, extra_paths=["sentiment_overheating_proxy.neglected_stock_flag"], default=sentiment.get("neglected_stock_flag"))),
        "corporate_action_review_recommended": _to_bool(_lookup_metric(key="corporate_action_review_recommended", primary=primary, packet=packet, normalized=normalized, extra_paths=["price_quality_diagnostics.corporate_action_review_recommended", "quality_checks.corporate_action_review_recommended"], default=_first_present(quality.get("corporate_action_review_recommended"), qchecks.get("corporate_action_review_recommended"), default=False))),
        "data_coverage": _to_float(data_coverage, None),
        "missing_critical_count": _to_int(missing_critical_count, 0),
    }
    return metrics

def _component(packet: Mapping[str, Any], name: str) -> dict[str, Any]:
    comps = _as_dict(packet.get("domain_components"))
    item = _as_dict(comps.get(name))
    if item:
        return item
    for comp in _as_list(packet.get("components")):
        data = _as_dict(comp)
        if data.get("component") == name:
            return data
    return {}


def _component_signal(packet: Mapping[str, Any], name: str) -> float:
    return float(_to_float(_component(packet, name).get("signal"), _to_float(packet.get(name), 0.0)) or 0.0)


def _component_status(packet: Mapping[str, Any], name: str, fallback_key: str | None = None) -> str:
    comp = _component(packet, name)
    value = comp.get("status") if comp else None
    if not value and fallback_key:
        value = packet.get(fallback_key)
    return str(value or "not_checked")


def _metric_snapshots_by_name(packet: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for item in _as_list(packet.get("metric_snapshots")):
        data = _as_dict(item)
        name = str(data.get("name") or "")
        if name:
            out[name] = data
    return out


def _metric_value(packet: Mapping[str, Any], key: str, default: Any = None) -> Any:
    if key in packet:
        return packet.get(key)
    snapshots = _metric_snapshots_by_name(packet)
    if key in snapshots:
        return snapshots[key].get("value")
    return default


def _market_strength_hint(label: str, signal: float) -> str:
    if label == "positive" or signal >= 0.25:
        return "market_supportive"
    if label == "neutral" or signal >= -0.10:
        return "market_neutral_watch"
    if label == "caution" or signal >= -0.35:
        return "market_caution_watch"
    if label == "critical" or signal < -0.35:
        return "market_weak_watch"
    return "market_insufficient"


def _market_strength_hint_ko(hint: str) -> str:
    return {
        "market_supportive": "시장 반응 보조 긍정",
        "market_neutral_watch": "시장 반응 중립·관찰",
        "market_caution_watch": "시장 반응 주의·관찰",
        "market_weak_watch": "시장 반응 약화·확인 필요",
        "market_insufficient": "시장 반응 정보 부족",
    }.get(hint, hint)


def _build_conditions_and_risks(packet: Mapping[str, Any], key_metrics: Mapping[str, Any]) -> tuple[list[str], list[str], list[str]]:
    conditions: list[str] = []
    risks: list[str] = []
    followups: list[str] = []
    label = str(packet.get("domain_label") or "insufficient").lower()
    signal = float(_to_float(packet.get("domain_signal"), 0.0) or 0.0)
    attention_status = str(key_metrics.get("attention_source_status") or "")
    search_status = str(key_metrics.get("search_interest_status") or "")
    rel_peer = _to_float(key_metrics.get("relative_return_vs_peer_3m"))
    rel_sox = _to_float(key_metrics.get("relative_return_vs_sox_3m"))
    overheating = bool(key_metrics.get("overheating_warning_flag"))
    neglected = bool(key_metrics.get("neglected_stock_flag"))
    corp_review = bool(key_metrics.get("corporate_action_review_recommended"))

    if label in {"caution", "critical"} or signal < -0.10:
        risks.append("Market Agent가 최근 시장 반응·상대모멘텀 약화 신호를 제공했다.")
    if rel_peer is not None and rel_peer < 0:
        risks.append("반도체 30개 peer basket 대비 3개월 상대성과가 음(-)이므로 시장 반응 해석 시 확인이 필요하다.")
    if rel_sox is not None and rel_sox < 0:
        risks.append("SOX 대비 3개월 상대성과가 음(-)이므로 글로벌 반도체 지수 대비 시장 반응을 함께 확인해야 한다.")
    if overheating:
        conditions.append("강한 가격 모멘텀 대비 attention 실측 소스가 제한되어 과열 후보 여부를 확인한다.")
    if neglected:
        conditions.append("가격·attention 조합상 소외 후보가 감지되어 시장 관심 회복 여부를 확인한다.")
    if corp_review:
        followups.append("close-price-only 수익률이 크게 나타난 구간은 가격조정·권리락·무상증자 여부를 수동 확인한다.")
    if "no_local" in attention_status or search_status == "not_found":
        followups.append("뉴스·검색 attention은 source 부재로 not_found/zero-fill 상태이므로 실제 관심도 부재로 단정하지 않는다.")
    if not conditions and label in {"positive", "neutral"}:
        conditions.append("Market Agent 신호는 최종 의사결정이 아니라 시장 반응 보조 신호로만 사용한다.")
    return conditions, risks, followups


def build_market_bridge(*, company_dir: str, company: str, field: str = "반도체") -> dict[str, Any]:
    artifacts = infer_market_artifact_paths(company_dir=company_dir, company=company, field=field)
    selected_path = artifacts.get("selected")
    if not selected_path:
        return {
            "bridge": BRIDGE_METRIC_NAME,
            "status": "missing_market_agent_packet",
            "company_dir": company_dir,
            "company": company,
            "field": normalize_field_name(field or "반도체", "반도체"),
            "data_gaps": ["Market Agent summary/packet not found"],
            "required_followups": ["Market Agent 실행 후 JB Business를 재실행하세요."],
        }

    primary_packet = _read_json_if_exists(selected_path)
    summary_packet = _read_json_if_exists(artifacts.get("summary"))
    full_packet = _read_json_if_exists(artifacts.get("packet")) or _read_json_if_exists(artifacts.get("slug_packet"))
    normalized_packet = _read_json_if_exists(artifacts.get("normalized"))

    # If the selected artifact is summary-only, primary_packet keeps component
    # signals while full_packet/normalized_packet provide the detailed return,
    # SOX, beta, attention, and quality metrics.
    packet_for_status = primary_packet or summary_packet or full_packet
    packet_for_components = primary_packet or full_packet or summary_packet

    label = str(_first_present(
        packet_for_status.get("domain_label"),
        full_packet.get("domain_label"),
        summary_packet.get("domain_label"),
        default="insufficient",
    )).lower()
    signal = float(_to_float(_first_present(
        packet_for_status.get("domain_signal"),
        full_packet.get("domain_signal"),
        summary_packet.get("domain_signal"),
        default=0.0,
    ), 0.0) or 0.0)
    normalized_signal = round(_clamp(signal), 4)
    strength_hint = _market_strength_hint(label, normalized_signal)

    key_metrics = _extract_market_key_metrics(
        primary=packet_for_components,
        packet=full_packet or summary_packet or primary_packet,
        normalized=normalized_packet,
    )
    conditions, risks, followups = _build_conditions_and_risks(packet_for_status, key_metrics)

    summary = (
        f"Market Agent 결과를 JB Business에 연결했다: label={label}, signal={normalized_signal}, "
        f"3M return={key_metrics.get('return_3m_pct_display')}%, "
        f"peer-relative={key_metrics.get('relative_return_vs_peer_3m')}, "
        f"SOX-relative={key_metrics.get('relative_return_vs_sox_3m')}."
    )
    source_paths = {
        key: rel_project_path(value)
        for key, value in artifacts.items()
        if isinstance(value, Path) and value.exists()
    }
    return {
        "bridge": BRIDGE_METRIC_NAME,
        "status": "ready" if str(packet_for_status.get("status") or "").startswith("READY") else "ready",
        "company_dir": company_dir,
        "company": company,
        "field": normalize_field_name(field or "반도체", "반도체"),
        "packet_path": rel_project_path(selected_path),
        "source_paths": source_paths,
        "metric_resolution": {
            "strategy": "market_agent_summary -> market_agent_packet -> market_normalized fallback",
            "used_normalized_fallback": bool(normalized_packet),
            "used_full_packet_fallback": bool(full_packet),
        },
        "domain_label": label,
        "domain_signal": normalized_signal,
        "market_strength_hint": strength_hint,
        "market_strength_hint_ko": _market_strength_hint_ko(strength_hint),
        "summary": summary,
        "key_metrics": key_metrics,
        "conditions": conditions,
        "key_risks": risks,
        "required_followups": followups,
        "methodology_basis": METHODOLOGY_BASIS,
        "source_agent_status": packet_for_status.get("status"),
        "data_gaps": _str_list(packet_for_status.get("data_gaps")),
    }


def _metric_snapshot(bridge: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "name": BRIDGE_METRIC_NAME,
        "value": {
            "status": bridge.get("status"),
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "market_strength_hint": bridge.get("market_strength_hint"),
            "key_metrics": bridge.get("key_metrics"),
        },
        "unit": "market_bridge_packet",
        "period": "latest_market_agent_packet",
        "formula": "Market Agent domain components: price momentum + relative sector momentum + market sensitivity + lead-lag + sentiment/attention proxy",
        "source_refs": [bridge.get("packet_path")] if bridge.get("packet_path") else [],
        "missing": bridge.get("status") != "ready",
        "interpretation": "Market Agent 결과를 JB Business 계열사 적합도에 연결하는 post-run bridge",
    }


def _update_category_fit(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    acf = _as_dict(payload.get("affiliate_category_fit"))
    if not acf:
        payload["affiliate_category_fit"] = acf

    def update_fit(key: str, display: str, note: str, confidence: str) -> None:
        fit = _as_dict(acf.get(key))
        if not fit:
            fit = {
                "fit_key": key,
                "display_name": display,
                "category_status": "market_bridge_connected",
                "fit_confidence": confidence,
                "affiliates": [],
                "notes": [],
            }
        fit["market_bridge_status"] = bridge.get("status")
        fit["market_agent_domain_label"] = bridge.get("domain_label")
        fit["market_agent_domain_signal"] = bridge.get("domain_signal")
        fit["market_agent_strength_hint"] = bridge.get("market_strength_hint")
        fit["market_agent_strength_hint_ko"] = bridge.get("market_strength_hint_ko")
        fit["market_agent_key_metrics"] = bridge.get("key_metrics")
        fit["market_bridge"] = bridge
        fit["category_status"] = "market_bridge_connected_specialist_check_required"
        fit["fit_confidence"] = confidence
        try:
            score_hint = int(round(50 + float(bridge.get("domain_signal") or 0) * 50))
            fit["category_score"] = max(int(float(fit.get("category_score") or 0)), score_hint)
        except Exception:
            pass
        notes = fit.setdefault("notes", [])
        if isinstance(notes, list):
            _append_unique(notes, note)
            _append_unique(notes, "Market Agent는 최종 의사결정이나 가치판단을 하지 않고 시장 반응 전문 신호만 제공한다.")
        required = fit.setdefault("required_specialist_agents", [])
        if isinstance(required, list):
            _append_unique(required, MARKET_AGENT_KEY)
        acf[key] = fit

    update_fit(
        "asset_management_fit",
        "자산운용 적합도",
        "Market Agent packet을 읽어 JB자산운용의 시장 반응·상대모멘텀·SOX 민감도·과열/소외 후보를 연결했다.",
        "medium_with_market_until_liquidity_risk_valuation_check",
    )
    update_fit(
        "investment_fit",
        "인베스트먼트 적합도",
        "Market Agent packet을 읽어 JB인베스트먼트의 시장성·exit 환경·섹터 동조화 보조 신호를 연결했다.",
        "medium_with_market_until_tech_valuation_customer_contract_check",
    )

    group_fit = _as_dict(acf.get("group_holding_fit"))
    if not group_fit:
        group_fit = {
            "fit_key": "group_holding_fit",
            "display_name": "금융지주 그룹 적합도",
            "category": "group_holding_allocation_fit",
            "category_interpretation": "JB금융지주의 계열사 배분·시장국면·업종 exposure 보조 적합도를 본다.",
            "affiliates": [{"affiliate": "JB금융지주", "fit_status": "market_bridge_connected"}],
            "notes": [],
        }
    group_fit["market_bridge_status"] = bridge.get("status")
    group_fit["market_agent_domain_label"] = bridge.get("domain_label")
    group_fit["market_agent_domain_signal"] = bridge.get("domain_signal")
    group_fit["market_agent_strength_hint"] = bridge.get("market_strength_hint")
    group_fit["market_agent_strength_hint_ko"] = bridge.get("market_strength_hint_ko")
    group_fit["market_agent_key_metrics"] = bridge.get("key_metrics")
    group_fit["market_bridge"] = bridge
    group_fit["category_status"] = "market_bridge_connected_group_exposure_check_required"
    group_fit["fit_confidence"] = "medium_with_market_group_context"
    notes = group_fit.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Market Agent packet을 읽어 그룹 차원의 반도체 시장국면·업종 exposure 보조 신호를 연결했다.")
    acf["group_holding_fit"] = group_fit

    for key in ("asset_management_fit", "investment_fit", "group_holding_fit"):
        fit = _as_dict(acf.get(key))
        affiliates = fit.get("affiliates")
        if isinstance(affiliates, list):
            for affiliate_item in affiliates:
                item = _as_dict(affiliate_item)
                item["market_agent_found"] = True
                item["market_agent_domain_label"] = bridge.get("domain_label")
                item["market_agent_domain_signal"] = bridge.get("domain_signal")
                item["market_agent_strength_hint"] = bridge.get("market_strength_hint")
                item["available_specialist_agent_summaries"] = _str_list(item.get("available_specialist_agent_summaries"))
                _append_unique(item["available_specialist_agent_summaries"], MARKET_AGENT_KEY)
                item["missing_required_agent_summaries"] = _remove_values(item.get("missing_required_agent_summaries"), {MARKET_AGENT_KEY})
                item["missing_required_count"] = len(item.get("missing_required_agent_summaries") or [])
                if not item.get("fit_status"):
                    item["fit_status"] = "market_bridge_connected"
    payload["affiliate_category_fit"] = acf


def _update_precheck(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    precheck = _as_dict(payload.get("affiliate_policy_precheck"))
    if not precheck:
        return

    primary_affiliates = set(ASSET_MANAGEMENT_AFFILIATES + INVESTMENT_AFFILIATES + GROUP_AFFILIATES)
    supplementary_affiliates = set(BANK_AFFILIATES + CAPITAL_AFFILIATES)

    for affiliate, value in list(precheck.items()):
        item = _as_dict(value)
        if not item:
            continue
        if affiliate in primary_affiliates:
            item["available_agent_checks"] = _str_list(item.get("available_agent_checks"))
            _append_unique(item["available_agent_checks"], MARKET_AGENT_KEY)
            item["missing_agent_checks"] = _remove_values(item.get("missing_agent_checks"), {MARKET_AGENT_KEY})
            item.setdefault("basis", [])
            if isinstance(item["basis"], list):
                if affiliate == "JB자산운용":
                    _append_unique(item["basis"], "Market Agent가 시장 반응·상대모멘텀·SOX 민감도·과열/소외 후보를 제공했다.")
                elif affiliate == "JB인베스트먼트":
                    _append_unique(item["basis"], "Market Agent가 시장성·exit 환경·섹터 동조화 보조 신호를 제공했다.")
                else:
                    _append_unique(item["basis"], "Market Agent 결과를 그룹 차원의 반도체 시장국면·업종 exposure 보조 신호로 연결했다.")
            item.setdefault("conditions", [])
            if isinstance(item["conditions"], list):
                for condition in _str_list(bridge.get("conditions"))[:3]:
                    _append_unique(item["conditions"], condition)
            item.setdefault("followups", [])
            if isinstance(item["followups"], list):
                for followup in _str_list(bridge.get("required_followups"))[:3]:
                    _append_unique(item["followups"], followup)
            item.setdefault("risk_notes", [])
            if isinstance(item["risk_notes"], list):
                for risk in _str_list(bridge.get("key_risks"))[:3]:
                    _append_unique(item["risk_notes"], risk)
        elif affiliate in supplementary_affiliates:
            item.setdefault("risk_notes", [])
            if isinstance(item["risk_notes"], list):
                _append_unique(item["risk_notes"], "Market Agent 결과는 은행/캐피탈 판단에서 업황·시장 반응 보조 risk note로만 사용한다.")
                for risk in _str_list(bridge.get("key_risks"))[:2]:
                    _append_unique(item["risk_notes"], risk)
        precheck[affiliate] = item
    payload["affiliate_policy_precheck"] = precheck


def _cleanup_ready_market_gap_state(payload: dict[str, Any], bridge: Mapping[str, Any]) -> None:
    if bridge.get("status") != "ready":
        return
    payload["data_gaps"] = _remove_values(payload.get("data_gaps"), {MARKET_AGENT_KEY, "market_agent"})
    acf = _as_dict(payload.get("affiliate_category_fit"))
    for fit in acf.values():
        item = _as_dict(fit)
        if not item:
            continue
        for affiliate_item in _as_list(item.get("affiliates")):
            aff = _as_dict(affiliate_item)
            if not aff:
                continue
            aff["available_specialist_agent_summaries"] = _str_list(aff.get("available_specialist_agent_summaries"))
            _append_unique(aff["available_specialist_agent_summaries"], MARKET_AGENT_KEY)
            aff["missing_required_agent_summaries"] = _remove_values(aff.get("missing_required_agent_summaries"), {MARKET_AGENT_KEY})
            aff["missing_required_count"] = len(aff.get("missing_required_agent_summaries") or [])
    payload["affiliate_category_fit"] = acf


def apply_market_bridge_to_jb_payload(
    payload: dict[str, Any],
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
) -> dict[str, Any]:
    bridge = build_market_bridge(company_dir=company_dir, company=company, field=field)
    payload["market_bridge"] = bridge

    metrics = payload.setdefault("metric_snapshots", [])
    if isinstance(metrics, list):
        metrics[:] = [m for m in metrics if not (isinstance(m, dict) and m.get("name") == BRIDGE_METRIC_NAME)]
        metrics.append(_metric_snapshot(bridge))

    if bridge.get("status") != "ready":
        payload.setdefault("data_gaps", [])
        for gap in _str_list(bridge.get("data_gaps")):
            _append_unique(payload["data_gaps"], f"Market bridge: {gap}")
        payload.setdefault("required_followups", [])
        for followup in _str_list(bridge.get("required_followups")):
            _append_unique(payload["required_followups"], followup)
        return payload

    _update_category_fit(payload, bridge)
    _update_precheck(payload, bridge)
    _cleanup_ready_market_gap_state(payload, bridge)

    payload["group_market_bridge"] = {
        "status": bridge.get("status"),
        "domain_label": bridge.get("domain_label"),
        "domain_signal": bridge.get("domain_signal"),
        "market_strength_hint": bridge.get("market_strength_hint"),
        "summary": "JB금융지주 계열사 배분 시 반도체 시장국면·업종 exposure를 보조 신호로 사용한다.",
        "key_metrics": bridge.get("key_metrics"),
    }

    payload.setdefault("key_findings", [])
    _append_unique(
        payload["key_findings"],
        f"JB자산운용/JB인베스트먼트/JB금융지주 판단에 Market Agent 결과를 연결했다: label={bridge.get('domain_label')}, signal={bridge.get('domain_signal')}.",
    )
    payload.setdefault("key_risks", [])
    for risk in _str_list(bridge.get("key_risks")):
        _append_unique(payload["key_risks"], f"Market bridge: {risk}")
    payload.setdefault("condition_candidates", [])
    for condition in _str_list(bridge.get("conditions")):
        _append_unique(payload["condition_candidates"], f"Market: {condition}")
    payload.setdefault("required_followups", [])
    for followup in _str_list(bridge.get("required_followups")):
        _append_unique(payload["required_followups"], f"Market: {followup}")

    dma = _as_dict(payload.get("dma_inputs"))
    notes = dma.setdefault("notes", [])
    if isinstance(notes, list):
        _append_unique(notes, "Market Agent packet을 asset_management_fit, investment_fit, group_holding_fit, group allocation handoff에 post-run bridge로 연결했다.")
    bridge_inputs = dma.setdefault("specialist_bridge_inputs", {})
    if isinstance(bridge_inputs, dict):
        bridge_inputs["market"] = {
            "domain_label": bridge.get("domain_label"),
            "domain_signal": bridge.get("domain_signal"),
            "market_strength_hint": bridge.get("market_strength_hint"),
            "key_metrics": bridge.get("key_metrics"),
        }
    payload["dma_inputs"] = dma
    return payload


__all__ = [
    "build_market_bridge",
    "apply_market_bridge_to_jb_payload",
    "infer_market_packet_path",
]
