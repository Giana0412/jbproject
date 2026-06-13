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


def normalized_target_value(row: dict[str, Any]) -> float | None:
    """Normalize realized outcome target to a [-1,1]-compatible scale.

    This is deliberately not a public-output transformation.  It prevents raw
    values such as 8.15 (%) or 4,949,488,623 (KRW) from saturating the DMA
    likelihood through tanh.  Users should still fill target_value with realized
    outcome values in the unit named by target_unit.
    """
    v = _f(row.get("target_value"))
    if v is None:
        return None
    unit = _unit(row)
    name = str(row.get("target_name") or "").lower()

    if unit in {"0/1", "flag", "binary"} or name.endswith("_flag") or "flag" in name:
        return 1.0 if v >= 0.5 else 0.0
    if unit in {"%", "percent", "pct", "%p", "pp"}:
        return max(-1.0, min(1.0, v / 100.0))
    if unit == "bp" or "spread" in name:
        # 100bp = 1 percentage point.  Keep it modest on [-1,1].
        return max(-1.0, min(1.0, v / 1000.0))
    if unit in {"배", "x", "multiple"}:
        return math.tanh(v / 5.0)
    if unit in {"건", "회", "count"} or "count" in name or "event" in name:
        return math.tanh(v / 10.0)
    if unit in {"krw", "원", "원/주"}:
        # Raw money is not recommended for target_value.  Log-scale fallback keeps
        # accidental KRW inputs from dominating all likelihoods.
        sign = 1.0 if v >= 0 else -1.0
        return sign * min(1.0, math.log1p(abs(v)) / 25.0)
    return math.tanh(v)


def directional_error(signal: float, normalized_target: float, target_direction: float) -> float:
    """Error between model signal [-1,1] and realized target direction.

    target_direction: +1 means high target is good, -1 means high target is bad.
    normalized_target must already be on a comparable scale.
    """
    s = max(-1.0, min(1.0, float(signal)))
    tv = max(-1.0, min(1.0, float(normalized_target))) * (1.0 if target_direction >= 0 else -1.0)
    return s - tv


def row_likelihood(row: dict[str, Any], *, sigma: float = 0.50) -> float | None:
    sig = _f(row.get("component_signal"), _f(row.get("domain_signal"), _f(row.get("agent_signal"))))
    target_norm = normalized_target_value(row)
    if sig is None or target_norm is None:
        return None
    direction = _f(row.get("target_direction"), 1.0) or 1.0
    err = directional_error(sig, target_norm, direction)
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
    if scope == "component":
        return str(row.get("component_name") or row.get("model_name") or "").strip()
    if scope == "agent":
        return str(row.get("agent") or row.get("agent_model") or row.get("model_name") or "").strip()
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

    def to_dict(self) -> dict[str, Any]:
        return {
            "scope": self.scope,
            "weights": self.weights,
            "likelihoods": self.likelihoods,
            "history_rows": self.history_rows,
            "history_used": self.history_used,
            "pruned_by_dynamic_occam_window": self.pruned,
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
    for m in models:
        lks = grouped.get(m, [])
        if not lks:
            likelihoods[m] = 1.0
        else:
            # Geometric mean avoids one model dominating only because it has more rows.
            likelihoods[m] = math.exp(sum(math.log(x) for x in lks) / len(lks))
    unnorm = {m: prior_w.get(m, 0.0) * likelihoods.get(m, 1.0) for m in models}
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
    )


def write_weight_report(path: Path, reports: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"as_of": _now(), "reports": reports}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def flatten_weight_rows(reports: dict[str, PosteriorResult], *, field: str = "반도체") -> list[dict[str, Any]]:
    rows = []
    as_of = _now()
    for _key, res in reports.items():
        for model, weight in res.weights.items():
            rows.append({
                "as_of": as_of,
                "scope": res.scope,
                "field": field,
                "company": "",
                "ticker": "",
                "agent": model if res.scope in {"agent", "component"} else "",
                "affiliate": model if res.scope == "affiliate" else "",
                "model_name": model,
                "prior_weight": "",
                "predictive_likelihood": res.likelihoods.get(model, ""),
                "posterior_weight": weight,
                "history_rows": res.history_rows.get(model, 0),
                "history_used": res.history_used,
                "pruned_by_occam_window": model in res.pruned,
            })
    return rows
