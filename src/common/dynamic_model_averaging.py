
from __future__ import annotations
from dataclasses import dataclass
from math import exp, isfinite
from typing import Any, Mapping, Sequence

try:
    from common.jb_dma_posterior_update import (
        equal_prior, update_posterior_from_history, gaussian_likelihood,
        normalize_weights, DEFAULT_ALPHA,
    )
except Exception:  # pragma: no cover
    equal_prior = None
    update_posterior_from_history = None
    gaussian_likelihood = None
    normalize_weights = None
    DEFAULT_ALPHA = 0.99

DMA_REFERENCE_PAPERS = [
    "Raftery, Kárný and Ettler (2010), Online Prediction Under Model Uncertainty via Dynamic Model Averaging",
    "Catania and Nonejad (2018), Dynamic Model Averaging for Practitioners in Economics and Finance: The eDMA Package",
    "Onorante and Raftery (2016), Dynamic Model Averaging in Large Model Spaces Using Dynamic Occam's Window",
]

@dataclass(frozen=True)
class DMAResult:
    weights: dict[str, float]
    history_used: bool
    method: str
    prior_policy: str
    references: list[str]

def _f(x: Any, default: float = 0.0) -> float:
    try:
        v = float(x); return v if isfinite(v) else default
    except Exception:
        return default

def equal_prior_weights(names: Sequence[str]) -> dict[str, float]:
    names = [str(n) for n in names if str(n).strip()]
    if not names: return {}
    if equal_prior:
        return equal_prior(names)
    w = 1.0 / len(names)
    return {n: round(w, 8) for n in names}

def softmax_likelihood_weights(likelihoods: Mapping[str, float], *, forgetting_factor: float = DEFAULT_ALPHA) -> DMAResult:
    names = [k for k in likelihoods if str(k).strip()]
    if not names:
        return DMAResult({}, False, "dynamic_model_averaging_equal_prior", "no_candidates", DMA_REFERENCE_PAPERS)
    lam = min(max(_f(forgetting_factor, DEFAULT_ALPHA), 0.50), 1.00)
    vals = {k: _f(likelihoods[k]) * lam for k in names}
    m = max(vals.values()) if vals else 0.0
    exps = {k: exp(v-m) for k, v in vals.items()}
    total = sum(exps.values()) or 1.0
    return DMAResult({k: round(v/total, 8) for k, v in exps.items()}, True, "dynamic_model_averaging_softmax_predictive_likelihood_proxy", "posterior_proxy_from_supplied_predictive_likelihoods", DMA_REFERENCE_PAPERS)

def dma_weights_or_equal_prior(signals: Mapping[str, Any], likelihoods: Mapping[str, Any] | None = None) -> DMAResult:
    names = [str(k) for k in signals.keys() if str(k).strip()]
    if likelihoods:
        usable = {k: _f(v) for k, v in likelihoods.items() if k in names}
        if usable:
            return softmax_likelihood_weights(usable)
    return DMAResult(equal_prior_weights(names), False, "dynamic_model_averaging_equal_prior_until_realized_history", "equal_prior_no_arbitrary_fixed_weight", DMA_REFERENCE_PAPERS)

def weighted_signal(signals: Mapping[str, Any], weights: Mapping[str, float]) -> float:
    total=0.0; used=0.0
    for k,w in weights.items():
        if k in signals:
            total += _f(signals[k]) * _f(w); used += _f(w)
    return max(-1.0, min(1.0, total/(used or 1.0)))
