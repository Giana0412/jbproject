"""Deal Role & Business Opportunity Lens for JB Future Business Deal AI.

0단계 모듈입니다. 기존 11개 Agent JSON schema를 변경하지 않고,
입력 딜의 금융업무 역할과 JB Affiliate Router용 policy_context만 생성합니다.

v2.0은 sources.py를 사용하지 않으며, source_catalog/research_basis/required_evidence 계열
출력 필드를 생성하지 않습니다. 문헌·법령 기반 원칙은 Role 정의, 판단 질문, 금지 규칙,
라우팅 키워드, scoring_dimensions, risk_flags에만 반영합니다. 추가로 DMA용
role prior와 보수적 품질 신호를 Auditor Step 4로 handoff합니다.
"""

from .rules import JB_AFFILIATE_ALIGNMENT, POLICY_VERSION, ROLE_DEFINITIONS, build_policy_context, classify_roles
from .schemas import DealRolePolicyContext, RoleDefinition

__all__ = [
    "DealRolePolicyContext",
    "RoleDefinition",
    "ROLE_DEFINITIONS",
    "JB_AFFILIATE_ALIGNMENT",
    "POLICY_VERSION",
    "build_policy_context",
    "classify_roles",
]
