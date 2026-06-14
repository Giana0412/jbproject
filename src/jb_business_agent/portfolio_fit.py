
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from common.jb_agent_signal_formulas import equal_weights, weighted_average, signal_to_label
except Exception:  # pragma: no cover
    def equal_weights(names):
        xs=list(names); return {x: 1/len(xs) for x in xs} if xs else {}
    def weighted_average(signals, weights=None):
        weights = weights or equal_weights(signals.keys())
        used = sum(float(weights.get(k,0)) for k in signals) or 1.0
        return sum(float(signals[k]) * float(weights.get(k,0)) for k in signals)/used
    def signal_to_label(x, insufficient=False):
        return 'insufficient' if insufficient else 'positive' if x >= .2 else 'neutral' if x > -.2 else 'caution' if x > -.6 else 'critical'

PORTFOLIO_FIT_METHOD = "asset_management_portfolio_fit_posterior_ready_v4"


def _signal(value: Any) -> float:
    if isinstance(value, dict):
        value = value.get("value", value.get("domain_signal", 0.0))
    try:
        return max(-1.0, min(1.0, float(value)))
    except Exception:
        return 0.0


def _read_weight_file() -> dict[str, Any]:
    candidates = [
        Path.cwd() / "data" / "반도체" / "_sector_common" / "evaluation" / "dma_posterior_weights.json",
        Path(__file__).resolve().parents[2] / "data" / "반도체" / "_sector_common" / "evaluation" / "dma_posterior_weights.json",
    ]
    for p in candidates:
        try:
            if p.exists():
                return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
    return {}


def _portfolio_weights(components: dict[str, float], posterior_weights: dict[str, Any] | None = None) -> dict[str, float]:
    posterior_weights = posterior_weights or _read_weight_file()
    # Expected structure: {"reports":{"portfolio_fit":{"weights":{"liquidity":...}}}}
    try:
        w = posterior_weights.get("reports", {}).get("portfolio_fit", {}).get("weights", {})
        usable = {k: float(v) for k, v in w.items() if k in components}
        if usable:
            s = sum(max(0.0, v) for v in usable.values()) or 1.0
            return {k: round(max(0.0, v) / s, 8) for k, v in usable.items()}
    except Exception:
        pass
    return equal_weights(components.keys())


def compute_portfolio_fit_dma(
    *,
    liquidity_signal: Any = 0.0,
    risk_signal: Any = 0.0,
    market_signal: Any = 0.0,
    valuation_signal: Any = 0.0,
    hard_gate: bool = False,
    posterior_weights: dict[str, Any] | None = None,
) -> dict[str, Any]:
    components = {
        "liquidity": _signal(liquidity_signal),
        "risk": _signal(risk_signal),
        "market": _signal(market_signal),
        "valuation": _signal(valuation_signal),
    }
    weights = _portfolio_weights(components, posterior_weights)
    signal = weighted_average(components, weights)
    if hard_gate:
        signal = min(signal, -0.20)
    return {
        "method": PORTFOLIO_FIT_METHOD,
        "domain_signal": round(signal, 4),
        "domain_label": signal_to_label(signal, insufficient=False),
        "component_models": components,
        "component_weights": weights,
        "hard_gate_constraint_applied": bool(hard_gate),
    }


def apply_portfolio_fit_to_jb_payload(payload: dict[str, Any]) -> dict[str, Any]:
    bridges = payload.get("specialist_bridge_audit", {}).get("packet_matrix", {}) if isinstance(payload, dict) else {}
    def get(agent: str) -> float:
        item = bridges.get(agent, {}) if isinstance(bridges, dict) else {}
        return _signal(item.get("domain_signal", 0.0))
    hard_gate = get("risk") <= -0.60
    payload["asset_management_portfolio_fit"] = compute_portfolio_fit_dma(
        liquidity_signal=get("liquidity"),
        risk_signal=get("risk"),
        market_signal=get("market"),
        valuation_signal=get("valuation"),
        hard_gate=hard_gate,
    )
    return payload


# ─────────────────────────────────────────────────────────────
# 고정 가중치 버전 (베이스라인 비교용)
# DMA 백테스트 결과와 비교하기 위한 고정 가중치
# ─────────────────────────────────────────────────────────────

FIXED_WEIGHTS: dict[str, float] = {
    "liquidity": 0.25,
    "risk":      0.25,
    "market":    0.25,
    "valuation": 0.25,
}

PORTFOLIO_FIT_FIXED_METHOD = "asset_management_portfolio_fit_fixed_weight_baseline_v1"


def compute_portfolio_fit_fixed(
    *,
    liquidity_signal: Any = 0.0,
    risk_signal: Any = 0.0,
    market_signal: Any = 0.0,
    valuation_signal: Any = 0.0,
    hard_gate: bool = False,
) -> dict[str, Any]:
    """고정 가중치 Portfolio Fit (DMA 베이스라인 비교용).

    DMA와 달리 가중치가 히스토리에 따라 변하지 않고 고정됩니다.
    성능 비교:
        고정(베이스라인) vs DMA(동적) → 어느 쪽이 심사 결론을 더 잘 반영하는지 측정
    """
    components = {
        "liquidity": _signal(liquidity_signal),
        "risk":      _signal(risk_signal),
        "market":    _signal(market_signal),
        "valuation": _signal(valuation_signal),
    }
    signal = weighted_average(components, FIXED_WEIGHTS)
    if hard_gate:
        signal = min(signal, -0.20)

    return {
        "method":                        PORTFOLIO_FIT_FIXED_METHOD,
        "domain_signal":                 round(signal, 4),
        "domain_label":                  signal_to_label(signal, insufficient=False),
        "component_models":              components,
        "component_weights":             FIXED_WEIGHTS,
        "hard_gate_constraint_applied":  bool(hard_gate),
    }


def apply_portfolio_fit_fixed_to_jb_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """고정 가중치 버전을 JB payload에 적용."""
    bridges = payload.get("specialist_bridge_audit", {}).get("packet_matrix", {}) if isinstance(payload, dict) else {}

    def get(agent: str) -> float:
        item = bridges.get(agent, {}) if isinstance(bridges, dict) else {}
        return _signal(item.get("domain_signal", 0.0))

    hard_gate = get("risk") <= -0.60
    payload["asset_management_portfolio_fit_fixed"] = compute_portfolio_fit_fixed(
        liquidity_signal=get("liquidity"),
        risk_signal=get("risk"),
        market_signal=get("market"),
        valuation_signal=get("valuation"),
        hard_gate=hard_gate,
    )
    return payload
