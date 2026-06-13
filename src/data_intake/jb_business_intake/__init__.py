"""JB Business intake bundle builder.

This intake gathers deal_role, JB Affiliate Router, law API, and existing
Specialist Agent outputs for the JB Business/Fit Agent. It does not make final
or preliminary approval decisions.
"""

from .runner import run_jb_business_intake, run_intake

__all__ = ["run_jb_business_intake", "run_intake"]
