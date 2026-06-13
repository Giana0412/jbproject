# Valuation Agent Prompt / Label / Loader Patch Report

## Scope
- Added `src/valuation_agent/prompts.py` with JB Future Deal Screening AI specialist-agent style prompt/schema.
- Updated `valuation_agent` loader to normalize valuation intake expected files:
  - `valuation_peer_multiples_summary.json`
  - `valuation_dilution.json`
  - `valuation_fair_value_range.json`
  - `valuation_impact.json`
- Updated runner labels from stock-recommendation style to JB screening support labels:
  - `domain_label`
  - `domain_signal`
  - `decision_candidate`
  - `is_final_decision=false`
  - `final_decision_owner=Auditor Step 4 and Chair`
- Added `valuation-all` / `valuation_all` command via `src/valuation_agent/universe_runner.py` and `main.py` mapping.
- Existing xlsx workbooks are preserved; runner does not create/overwrite workbook files.

## Validation
- `python -m py_compile src/valuation_agent/*.py main.py` passed.
- `python main.py valuation --show-schema` passed.
- `python main.py valuation --show-prompt --company-dir nepes --company 네패스` passed.
- `python main.py valuation --company-dir nepes --company 네패스 --field 반도체 --no-auto-intake --skip-network` passed.
- `python main.py valuation-all --field 반도체 --no-auto-intake --skip-network --allow-failures` passed with success_count=30 error_count=0 in sandbox.

## Notes
- This patch changes Valuation Agent source/loader/labels only. It does not create or modify valuation intake files.
- To refresh local valuation outputs, run `python main.py valuation-all --field 반도체 --no-auto-intake --skip-network --allow-failures` after applying the patch.
