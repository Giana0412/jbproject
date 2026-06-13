
from __future__ import annotations

"""Paper-grounded outcome targets for JB Dynamic Model Averaging.

This module is for code/docs only. Compact Agent JSON outputs must not embed paper names,
references, or DMA methodology text. The objects below map each Agent/component to the
realized outcome that should raise or lower its posterior weight after history exists.
"""

AGENTS = [
    "finance", "valuation", "liquidity", "market", "macro", "risk",
    "credit_collateral", "customer_contract", "facility_leasing", "tech", "jb_business",
]

DMA_CORE = {
    "posterior_update": "w_tk = prior_tk * predictive_likelihood_tk / sum_j(prior_tj * predictive_likelihood_tj)",
    "forgetting_update": "prior_next_k = posterior_tk ** alpha / sum_j(posterior_tj ** alpha)",
    "default_alpha": 0.99,
    "occam_floor_ratio": 0.05,
    "notes": [
        "Raftery-Karny-Ettler: model identity can change over time; use recursive predictive likelihood and forgetting.",
        "Catania-Nonejad/eDMA: economics and finance often have many predictors; store posterior inclusion probabilities and predictive log-likelihoods.",
        "Onorante-Raftery: in large model spaces, retain a dynamic subset of models with sufficient posterior mass.",
    ],
}

# Each outcome target is a column that can be filled in the outcome history CSV.
# sign means higher target should be interpreted as good(+1), bad(-1), or neutral/mixed(0) for that Agent/component.
AGENT_OUTCOME_TARGETS = {
    "finance": {
        "targets": ["cash_flow_deterioration_flag", "credit_event_flag", "net_debt_ebitda_next", "interest_coverage_next"],
        "good_when": "low cash_flow_deterioration_flag/credit_event_flag, lower next leverage, higher next interest coverage",
        "paper_logic": "Financial ratios are predictive of distress; profitability, liquidity, and solvency should be evaluated jointly rather than as isolated rules.",
    },
    "valuation": {
        "targets": ["next_60d_excess_return", "next_120d_excess_return", "max_drawdown_60d", "valuation_range_hit_flag"],
        "good_when": "valuation signal explains future excess return or avoids drawdown after expensive multiples",
        "paper_logic": "Multiple valuation models should be judged by subsequent pricing error and downside risk, not by fixed subjective weights.",
    },
    "liquidity": {
        "targets": ["next_20d_slippage_proxy", "volume_dry_up_flag", "exit_pressure_flag", "max_drawdown_during_rebalance"],
        "good_when": "liquidity signal predicts lower slippage, no volume dry-up, and lower rebalance drawdown",
        "paper_logic": "Amihud illiquidity measures price impact as absolute return per trading value; illiquidity raises required returns and can lower contemporaneous prices.",
    },
    "market": {
        "targets": ["next_20d_excess_return", "next_60d_excess_return", "sector_relative_return_next", "regime_reversal_flag"],
        "good_when": "momentum/relative strength signal explains next return while identifying reversal risk",
        "paper_logic": "Market predictors should be evaluated by realized return and regime-shift performance because relevant predictors change over time.",
    },
    "macro": {
        "targets": ["sector_return_next", "fx_sensitive_return_next", "credit_spread_change_next", "macro_stress_event_flag"],
        "good_when": "macro signal explains sector return or stress events under changing economic regimes",
        "paper_logic": "DMA is well suited to macro/finance settings where the useful predictor set changes over time.",
    },
    "risk": {
        "targets": ["future_hard_gate_flag", "restatement_next_flag", "trading_halt_next_flag", "drawdown_after_risk_event"],
        "good_when": "soft-risk components predict later hard-gate, restatement, halt, or drawdown; hard-gates remain constraints",
        "paper_logic": "Financial misrepresentation imposes large market and reputation penalties; accounting/audit events should not be diluted by averaging.",
    },
    "credit_collateral": {
        "targets": ["credit_enhancement_required_flag", "collateral_shortfall_flag", "contingent_liability_realized_flag", "condition_count"],
        "good_when": "collateral/guarantee signals explain actual credit enhancement or collateral shortfall decisions",
        "paper_logic": "Tangible collateral and enforceability constrain promises to pay and shape leverage/capital structure.",
    },
    "customer_contract": {
        "targets": ["revenue_persistence_next", "receivable_deterioration_flag", "contract_cancellation_flag", "customer_shock_return_next"],
        "good_when": "customer-contract signal explains revenue persistence, collection risk, and customer/supplier shock propagation",
        "paper_logic": "Material customer-supplier links are public, salient cash-flow information and can predict linked-firm outcomes.",
    },
    "facility_leasing": {
        "targets": ["facility_approval_flag", "residual_value_shortfall_flag", "repossession_quality_flag", "lease_capacity_used_next"],
        "good_when": "facility/leasing signal explains actual facility approval and recoverability/residual value outcomes",
        "paper_logic": "Leasing has higher debt capacity because repossession is easier than secured-loan foreclosure, but asset control/agency costs matter.",
    },
    "tech": {
        "targets": ["commercialization_event_next", "customer_contract_event_next", "citation_growth_next", "revenue_conversion_next"],
        "good_when": "IP components explain commercialization, customer adoption, citation growth, or revenue conversion",
        "paper_logic": "Patent citations and citation intensity proxy knowledge-stock importance better than raw patent counts alone.",
    },
    "jb_business": {
        "targets": ["actual_affiliate_assignment", "actual_committee_decision", "condition_count", "post_decision_risk_event", "deal_success_flag"],
        "good_when": "affiliate-fit model predicts actual assigned affiliate, decision, conditions, and post-decision risk",
        "paper_logic": "Treat each affiliate routing model as a candidate model; posterior weight rises only when realized outcomes validate the route.",
    },
}

AFFILIATE_OUTCOME_TARGETS = {
    "전북은행": ["actual_committee_decision", "credit_event_flag", "condition_count"],
    "광주은행": ["actual_committee_decision", "credit_event_flag", "condition_count"],
    "JB우리캐피탈": ["facility_approval_flag", "residual_value_shortfall_flag", "condition_count"],
    "JB자산운용": ["next_60d_excess_return", "volume_dry_up_flag", "max_drawdown_60d"],
    "JB인베스트먼트": ["commercialization_event_next", "deal_success_flag", "exit_followup_flag"],
    "JB금융지주": ["actual_affiliate_assignment", "post_decision_risk_event", "group_exposure_flag"],
}

# Public output unit rules are centralized here for future audits; Agent JSON should use concrete units only.
CANONICAL_OUTPUT_UNITS = {
    "percent": "%", "multiple": "배", "money": "KRW", "per_share": "원/주",
    "count": "건", "text_frequency": "회", "spread": "bp", "index": "index",
    "amihud": "|수익률|/거래대금",
}

FORBIDDEN_OUTPUT_TOKENS = [
    "schema_version", "runtime", "references", "method_references", "paper_basis",
    "domain_signal_meaning", "formula_catalog_file", "N/A", "null", "numeric_or_mentions",
    "KRW_or_ratio", "count_or_ratio", "관찰치", "방향 신호 산정", "DMA 평균",
]
