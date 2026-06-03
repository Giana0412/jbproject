from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class ChairState(TypedDict, total=False):
    """Chair 그래프 전체 상태."""

    # ── 입력 ──
    company_dir: str
    company: str
    run_data_intake: bool
    data_intake_result: dict[str, Any]

    # ── 0/1단계 파이프라인 컨텍스트 ──
    # deal_role과 jb_affiliate_router가 이미 생성한 파일을 Chair가 읽어
    # 최종 보고서에 업무 역할/계열사 라우팅 맥락으로만 반영한다.
    pre_chair_pipeline_context: dict[str, Any]

    # ── 병렬 노드가 누적하는 의견서 목록 ──
    # 각 노드는 {"opinions": [dict]} 를 반환하고, reducer가 list를 합친다.
    opinions: Annotated[list[dict[str, Any]], operator.add]

    # ── Auditor 관련 ──
    auditor_result: dict[str, Any]
    audited_opinions: list[dict[str, Any]]

    # ── Chair 최종 출력 ──
    chair_report: str
