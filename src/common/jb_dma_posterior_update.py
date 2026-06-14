from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Iterable

DEFAULT_ALPHA = 0.99
DEFAULT_OCCAM_RATIO = 0.05


def _f(x: Any, default: float | None = None) -> float | None:
    try:
        if x is None or str(x).strip() == "":
            return default
        v = float(str(x).replace(",", ""))
        if math.isnan(v) or math.isinf(v):
            return default
        return v
    except Exception:
        return default


def _now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).date().isoformat()


def _as_of(value: str | None = None) -> str:
    v = str(value or "").strip()
    return v or _now()


def normalize_weights(raw: dict[str, float]) -> dict[str, float]:
    cleaned = {str(k): max(0.0, float(v)) for k, v in raw.items() if str(k).strip()}
    total = sum(cleaned.values())
    if total <= 0 and cleaned:
        return {k: round(1.0 / len(cleaned), 8) for k in cleaned}
    return {k: round(v / total, 8) for k, v in cleaned.items()}


def equal_prior(models: Iterable[str]) -> dict[str, float]:
    xs = [str(m) for m in models if str(m).strip()]
    return normalize_weights({m: 1.0 for m in xs})


def gaussian_likelihood(error: float, *, sigma: float = 0.50) -> float:
    sigma = max(float(sigma), 1e-6)
    return math.exp(-0.5 * (error / sigma) ** 2) / (sigma * math.sqrt(2.0 * math.pi))


def _unit(row: dict[str, Any]) -> str:
    return str(row.get("target_unit") or row.get("unit") or "").strip().lower()


def _is_binary_target(row: dict[str, Any]) -> bool:
    name = str(row.get("target_name") or "").lower()
    unit = _unit(row)
    return unit in {"0/1", "flag", "binary"} or name.endswith("_flag") or "flag" in name or name.endswith("_decision") or name.endswith("_assignment")


def normalized_target_value(row: dict[str, Any]) -> float | None:
    """Normalize realized outcome target to a bounded scale.

    target_value must be a realized outcome after signal_date/data_cut_off, not a raw
    input value used by an Agent. This function prevents accidental large numbers
    from dominating the likelihood. Direction is applied by realized_directional_score.
    """
    v = _f(row.get("target_value"))
    if v is None:
        return None
    unit = _unit(row)
    name = str(row.get("target_name") or "").lower()

    if _is_binary_target(row):
        return 1.0 if v >= 0.5 else 0.0
    if unit in {"%", "percent", "pct", "%p", "pp"}:
        # 20 percentage points is treated as a very strong realized signal.
        return max(-1.0, min(1.0, v / 20.0))
    if unit == "bp" or "spread" in name:
        return max(-1.0, min(1.0, v / 500.0))
    if unit in {"배", "x", "multiple"}:
        return math.tanh(v / 5.0)
    if unit in {"건", "회", "count"} or "count" in name or "event" in name:
        return math.tanh(v / 5.0)
    if unit in {"krw", "원", "원/주"}:
        # Raw money is not recommended for target_value. Log-scale fallback keeps
        # accidental KRW inputs from saturating all likelihoods.
        sign = 1.0 if v >= 0 else -1.0
        return sign * min(1.0, math.log1p(abs(v)) / 25.0)
    return math.tanh(v)


def realized_directional_score(row: dict[str, Any]) -> float | None:
    """Return realized outcome score on [-1, 1] after applying target_direction.

    Binary target examples:
    - residual_value_shortfall_flag=0 and target_direction=-1 is favorable -> +1
    - future_hard_gate_flag=1 and target_direction=-1 is unfavorable -> -1
    """
    norm = normalized_target_value(row)
    if norm is None:
        return None
    direction = _f(row.get("target_direction"), 1.0) or 1.0
    if _is_binary_target(row):
        occurred = norm >= 0.5
        if direction >= 0:
            return 1.0 if occurred else -1.0
        return -1.0 if occurred else 1.0
    return max(-1.0, min(1.0, float(norm))) * (1.0 if direction >= 0 else -1.0)


def directional_error(signal: float, realized_score: float) -> float:
    """Error between model signal [-1,1] and realized directional score [-1,1]."""
    s = max(-1.0, min(1.0, float(signal)))
    tv = max(-1.0, min(1.0, float(realized_score)))
    return s - tv


def row_likelihood(row: dict[str, Any], *, sigma: float = 0.50) -> float | None:
    status = str(row.get("target_status") or "").strip().upper()
    if status in {"PENDING_REALIZED_OUTCOME", "INSUFFICIENT_FUTURE_WINDOW", "MANUAL_REQUIRED", "NO_SOURCE", "SKIPPED"}:
        return None
    sig = _f(row.get("component_signal"), _f(row.get("domain_signal"), _f(row.get("agent_signal"))))
    realized = realized_directional_score(row)
    if sig is None or realized is None:
        return None
    err = directional_error(sig, realized)
    return gaussian_likelihood(err, sigma=sigma)


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            with path.open("r", newline="", encoding=enc) as f:
                return list(csv.DictReader(f))
        except Exception:
            continue
    return []


def model_name_from_row(row: dict[str, Any], *, scope: str) -> str:
    # portfolio_fit is a report/view built from the same agent-level history rows.
    if scope in {"agent", "portfolio_fit"}:
        return str(row.get("agent") or row.get("agent_model") or row.get("model_name") or "").strip()
    if scope == "component":
        return str(row.get("component_name") or row.get("model_name") or "").strip()
    if scope == "affiliate":
        return str(row.get("affiliate") or row.get("model_name") or "").strip()
    return str(row.get("model_name") or "").strip()


@dataclass
class PosteriorResult:
    scope: str
    weights: dict[str, float]
    likelihoods: dict[str, float]
    history_rows: dict[str, int]
    history_used: bool
    pruned: list[str]
    priors: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "scope": self.scope,
            "prior_weights": self.priors,
            "weights": self.weights,
            "likelihoods": self.likelihoods,
            "history_rows": self.history_rows,
            "history_used": self.history_used,
            "pruned_by_dynamic_occam_window": self.pruned,
            "note": "Models with zero realized target rows receive neutral likelihood and remain near prior until target_value history exists.",
        }


def update_posterior_from_history(
    models: Iterable[str],
    rows: list[dict[str, Any]],
    *,
    scope: str = "agent",
    prior: dict[str, float] | None = None,
    alpha: float = DEFAULT_ALPHA,
    sigma: float = 0.50,
    occam_ratio: float = DEFAULT_OCCAM_RATIO,
) -> PosteriorResult:
    models = [str(m) for m in models if str(m).strip()]
    prior_w = normalize_weights(prior or equal_prior(models))
    grouped: dict[str, list[float]] = {m: [] for m in models}
    for row in rows:
        m = model_name_from_row(row, scope=scope)
        if not m or m not in grouped:
            continue
        lk = row_likelihood(row, sigma=sigma)
        if lk is not None:
            grouped[m].append(max(lk, 1e-12))

    likelihoods: dict[str, float] = {}
    observed_likelihoods: list[float] = []
    for m in models:
        lks = grouped.get(m, [])
        if lks:
            # Geometric mean avoids one model dominating only because it has more rows.
            val = math.exp(sum(math.log(x) for x in lks) / len(lks))
            likelihoods[m] = val
            observed_likelihoods.append(val)

    if observed_likelihoods:
        # Models with no realized target rows must not be rewarded or penalized yet.
        # Neutral likelihood keeps them close to their prior until their own target_value history exists.
        neutral = math.exp(sum(math.log(max(x, 1e-12)) for x in observed_likelihoods) / len(observed_likelihoods))
    else:
        neutral = 1.0
    for m in models:
        if m not in likelihoods:
            likelihoods[m] = neutral

    unnorm = {m: prior_w.get(m, 0.0) * likelihoods.get(m, neutral) for m in models}
    posterior = normalize_weights(unnorm)

    # Forgetting converts current posterior to next-period prior.
    next_prior = normalize_weights({m: posterior[m] ** max(0.5, min(1.0, alpha)) for m in posterior})
    best = max(next_prior.values()) if next_prior else 0.0
    pruned = [m for m, w in next_prior.items() if best > 0 and w < best * occam_ratio]
    kept = {m: w for m, w in next_prior.items() if m not in pruned}
    if kept:
        next_prior = normalize_weights(kept)

    return PosteriorResult(
        scope=scope,
        weights=next_prior,
        likelihoods={m: round(v, 10) for m, v in likelihoods.items()},
        history_rows={m: len(grouped.get(m, [])) for m in models},
        history_used=any(grouped.get(m) for m in models),
        pruned=pruned,
        priors=prior_w,
    )


def write_weight_report(path: Path, reports: dict[str, Any], *, as_of: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"as_of": _as_of(as_of), "reports": reports}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def flatten_weight_rows(reports: dict[str, PosteriorResult], *, field: str = "반도체", as_of: str | None = None) -> list[dict[str, Any]]:
    rows = []
    as_of_value = _as_of(as_of)
    for report_key, res in reports.items():
        # Use the report key as the CSV scope so portfolio_fit is not shown as duplicate agent rows.
        csv_scope = str(report_key or res.scope).strip() or res.scope
        for model, weight in res.weights.items():
            model_history_rows = int(res.history_rows.get(model, 0) or 0)
            rows.append({
                "as_of": as_of_value,
                "scope": csv_scope,
                "field": field,
                "company": "",
                "ticker": "",
                "agent": model if csv_scope in {"agent", "component", "portfolio_fit"} else "",
                "affiliate": model if csv_scope == "affiliate" else "",
                "model_name": model,
                "prior_weight": res.priors.get(model, ""),
                "predictive_likelihood": res.likelihoods.get(model, ""),
                "posterior_weight": weight,
                "history_rows": model_history_rows,
                "history_used": model_history_rows > 0,
                "pruned_by_occam_window": model in res.pruned,
            })
    return rows
