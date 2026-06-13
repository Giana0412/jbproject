from __future__ import annotations

from jb_affiliate_router.rules import build_jb_affiliate_routing_context


def test_router_reads_deal_role_dma_and_routes_r2():
    ctx = {
        "primary_role": "R2_FACILITY_LEASING_FINANCE",
        "secondary_roles": ["R3_ASSET_MANAGEMENT_PORTFOLIO_FIT"],
        "business_opportunity_tags": ["facility_leasing_opportunity", "portfolio_inclusion_opportunity"],
        "affiliate_mapping_hint": {"primary": ["JB우리캐피탈"], "secondary": ["전북은행", "광주은행", "JB금융지주"]},
        "role_scores": {"R2_FACILITY_LEASING_FINANCE": 15, "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 6},
        "dma_role_priors": {"R2_FACILITY_LEASING_FINANCE": 0.6, "R3_ASSET_MANAGEMENT_PORTFOLIO_FIT": 0.3, "R6_GROUP_STRATEGIC_ALLOCATION": 0.1},
        "dma_inputs": {"data_coverage": 0.87, "source_authority_score": 0.65, "recency_score": 0.5},
        "dma_handoff": {"target_stage": "Auditor Step 4 - DMA Reconciliation"},
        "decision_label_scope": "role_routing_only__approval_labels_reserved_for_auditor_and_chair",
    }
    out = build_jb_affiliate_routing_context(ctx).to_dict()
    assert "JB우리캐피탈" in out["primary_affiliate_candidates"]
    assert "JB금융지주" in out["group_coordinator_candidates"]
    assert out["auditor_handoff"]["use_in_step_3_policy_affiliate_fit"] is True
    assert out["auditor_handoff"]["use_in_step_4_dma_reconciliation"] is True
    assert out["router_dma_handoff"]["not_decision_label"] is True
    assert "affiliate_priors" in out["router_dma_handoff"]
    assert out["decision_label_scope"].startswith("affiliate_routing_only")
