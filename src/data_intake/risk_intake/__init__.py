"""Risk Intake package for JB Future Deal Screening AI.

Risk Intake collects company-level hard-gate risk evidence for the semiconductor
universe: audit opinion, going-concern uncertainty, litigation, sanctions,
unfaithful disclosure, trading halt/management designation, and financing event
source references.
"""

from .source_map import get_source_map

__all__ = ["run_risk_intake", "run_risk_intake_universe", "run_intake", "get_source_map"]


def __getattr__(name: str):
    if name in {"run_risk_intake", "run_risk_intake_universe", "run_intake"}:
        from .runner import run_risk_intake, run_risk_intake_universe

        mapping = {
            "run_risk_intake": run_risk_intake,
            "run_risk_intake_universe": run_risk_intake_universe,
            "run_intake": run_risk_intake,
        }
        return mapping[name]
    raise AttributeError(name)
