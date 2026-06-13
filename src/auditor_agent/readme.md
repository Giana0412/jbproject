# First Auditor 4-Step LLM-driven module — step4e

This module implements the JB Future Deal Screening AI First Auditor layer.

## Design boundary

- Gemini 3.1 Flash-Lite is the Auditor judgment generator.
- The model may generate Auditor handoff judgments only inside the evidence boundary:
  latest 11 Specialist/JB packets, JB Business packet, Deal Role, Router, DMA weights,
  `domain_signal_matrix`, source refs, data gaps, and follow-ups.
- Python deterministic code does not create the final Auditor judgment.  It performs
  schema checks, prohibited phrase cleanup, all-agent reload orchestration, advisory vs
  fatal repair classification, and artifact persistence.

## Step loop

Steps 1-3 are strict all-agent bidirectional loops:

1. Format / scope / numeric-unit verification
2. Source / official-reference verification
3. Domain-logic cross-agent verification

For each of these steps, the packet must contain `per_agent_interactions` for all 11 agents:

- finance
- facility_leasing
- liquidity
- risk
- macro
- credit_collateral
- customer_contract
- tech
- valuation
- market
- jb_business

After each of Steps 1-3, the Auditor reloads the latest 11 packets.  If Gemini raises a
recheck/follow-up/manual-verification item, the Auditor first attempts auto-repair by
re-reading the latest agent packets.  Non-fatal issues are preserved as advisory items;
only structural failures remain hard `REPAIR_REQUIRED`.

Fatal examples:

- missing specialist packet
- invalid JSON or unparseable packet
- missing required per-agent interaction trace
- LLM call failure / invalid JSON response
- missing Step 4 required judgment schema

Advisory examples:

- manual verification recommended
- supplementary document needed
- CAPEX plan disclosure gap
- customer concentration not confirmed
- risk event source-ref review requested

## Step 4 domain signal

Step 4 receives:

- compact 11-agent evidence
- DMA evidence weights
- `domain_signal_matrix` for all 11 agents
- Step 1-3 interaction/reload/advisory traces

Step 4 generates the Auditor handoff candidate:

- best affiliate fit
- affiliate fit scores
- 승인 / 조건부 승인 / 유보·보완요청 / 부결
- why
- conditional conditions
- requested supplementary documents
- group strategy linkage
- joint review candidates

The Chair remains the final decision owner.
