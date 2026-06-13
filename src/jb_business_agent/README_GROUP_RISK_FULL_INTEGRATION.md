# JB Business Group Risk Full Integration

This patch adds the final group-risk integration layer requested in Step 2 of the JB Future Deal Screening AI plan.

## Added top-level JSON blocks

`jb_business_agent_packet.json` now exposes:

```json
{
  "group_risk_assessment": {
    "status": "GROUP_RISK_ASSESSMENT_READY",
    "reputation_risk": {},
    "regulatory_risk": {},
    "financial_risk": {},
    "risk_only_group_risks": {}
  },
  "group_financial_risk_effect": {},
  "group_risk_auditor_rules": []
}
```

The existing `metric_snapshots` entries remain for backward compatibility.

## 8 KRI lanes checked by scripts/check_jb_group_risk_30.py

- group_reputation_risk
- group_regulatory_risk
- group_financial_risk
- group_operational_event_risk
- group_reporting_control_risk
- group_legal_enforcement_risk
- group_market_integrity_disclosure_risk
- group_capital_market_financing_risk

## Decision boundary

The patch does **not** convert group-risk critical signals into automatic rejection. It only creates candidate-label effects and follow-up conditions for Auditor/Chair.

## Chair

The deterministic Chair report receives a section named `JB금융지주 그룹 리스크 관제`, summarizing reputation, regulatory, financial, and supplemental group KRI lanes.


## source_refs path policy

Group-risk source references must be portable repo-relative paths. Local absolute
paths such as `C:\Agent_6.9\...` are normalized to `data/...` before packet
serialization so the output can be shared through GitHub and used by teammates on
different machines.

The group financial risk effect uses `group_risk_committee_review_candidate`
instead of `reject_candidate`. JB Business does not make an immediate rejection;
it only strengthens supplement-request, collateral/limit-condition, and group
risk committee review candidates for Auditor and Chair.
