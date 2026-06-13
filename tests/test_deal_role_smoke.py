from deal_role.runner import run_deal_role


def test_deal_role_dma_fields():
    out = run_deal_role(
        company_dir="nepes",
        company="네패스",
        field="반도체",
        deal_summary="CAPEX 설비투자 장비 리스 잔존가치",
        routing_signals=["CAPEX", "설비투자", "장비", "리스", "잔존가치"],
        write_files=False,
    )
    ctx = out["deal_role_policy_context"]
    assert ctx["primary_role"] == "R2_FACILITY_LEASING_FINANCE"
    assert "dma_role_priors" in ctx
    assert "dma_inputs" in ctx
    assert "dma_handoff" in ctx
    assert ctx["decision_label_scope"].startswith("role_routing_only")
