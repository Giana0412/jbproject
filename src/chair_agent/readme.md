# Chair Agent — JB Future Deal Screening AI

## Role

The Chair Agent is Step 5 of the pipeline:

```text
0. Deal Role & Business Opportunity Lens
1. JB Affiliate Router
2. 11 Intake modules
3. 11 Specialist Agents
4. First Auditor 4-Step bidirectional verification loop
5. Chair Agent
```

The Chair does not collect new data and does not override the First Auditor. It converts the verified Auditor packet into a human-readable handoff report for review by JB affiliates.

## LLM

The Chair uses a dedicated NVIDIA-compatible LLM configuration:

```powershell
$env:CHAIR_LLM_PROVIDER="nvidia"
$env:CHAIR_LLM_API_KEY="nvapi-..."
$env:CHAIR_LLM_BASE_URL="https://integrate.api.nvidia.com/v1"
$env:CHAIR_LLM_MODEL="deepseek-ai/deepseek-v4-pro"
```

The API key must remain in `.env` or the local PowerShell session. Do not commit it.

## Input files

For each company, the Chair reads:

```text
data/<field>/<company>/deal_role/deal_role_policy_context.json
data/<field>/<company>/jb_affiliate_router/jb_affiliate_routing_context.json
data/<field>/<company>/jb_business/jb_business_agent_packet.json
data/<field>/<company>/auditor/first_auditor/first_auditor_4step_packet.json
```

The First Auditor packet is the binding pre-Chair evidence source.

## Output structure

The Chair report keeps the original planning structure with small expansions:

1. Final review opinion
2. Recommended affiliate and reason
3. Decision label and reason
4. Core evidence, usually 3-5 items
5. Key risks, usually 3-6 items
6. Additional requested materials, usually 3-8 items
7. Affiliate review points for all five canonical affiliates, each with reasons

## Canonical affiliates

```text
JB우리캐피탈
전북은행
JB자산운용
JB인베스트먼트
JB금융지주
```

Gwangju Bank can appear as a joint-review bank candidate, but the canonical best affiliate remains `전북은행` for bank-credit routing.

## Methodology basis

The prompts connect the Chair to DMA and explainable credit review literature:

- Dynamic Model Averaging for changing model/agent relevance.
- Dynamic Occam's Window for compact evidence under large evidence spaces.
- Explainable and auditable credit-scoring literature for human-readable reasoning.

## Legacy cleanup guidance

The old Chair files were AlphaProve/investor-report oriented. The new runner no longer depends on them.

Recommended cleanup candidates after applying this patch:

```text
src/chair_agent/adapters.py
src/chair_agent/schemas.py
src/chair_agent/tech_section.py
src/chair_agent/report_quality.py
```

Keep these files:

```text
src/chair_agent/__init__.py
src/chair_agent/graph.py
src/chair_agent/prompts.py
src/chair_agent/llm_client.py
src/chair_agent/runner.py
src/chair_agent/readme.md
```

If you want a safe cleanup command, run:

```powershell
python scripts\cleanup_legacy_chair_agent.py --dry-run
python scripts\cleanup_legacy_chair_agent.py
```
