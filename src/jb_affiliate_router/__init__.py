"""JB Affiliate Router for JB Future Deal Screening AI.

1단계 모듈입니다. 0단계 deal_role_policy_context를 읽고 JB 계열사 후보,
공동검토 흐름, Intake/Agent activation plan, DMA affiliate handoff만 생성합니다.

주의:
- runner는 `python -m jb_affiliate_router.runner`로 직접 실행합니다.
- 이 __init__.py에서는 runner를 import하지 않습니다. runpy RuntimeWarning을 방지하기 위함입니다.
"""

from .rules import build_jb_affiliate_routing_context, load_deal_role_context
from .schemas import AffiliateRoute, JBAffiliateRoutingContext

__all__ = [
    "AffiliateRoute",
    "JBAffiliateRoutingContext",
    "build_jb_affiliate_routing_context",
    "load_deal_role_context",
]
