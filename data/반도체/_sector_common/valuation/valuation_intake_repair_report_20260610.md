# Valuation Intake Repair Report (20260610)

Scope: pre-agent valuation intake artifacts only. Valuation Agent outputs/prompts/compact packets were not modified.

## Generated per company
- valuation_peer_multiples.csv
- valuation_peer_multiples_summary.json
- valuation_dilution.json
- valuation_dilution_securities.csv
- valuation_fair_value_range.json
- valuation_impact.json

## Formula policy
- PER = market capitalization / positive net income
- PBR = market capitalization / book equity
- EV/EBITDA = enterprise value / EBITDA. When EBITDA or net-debt source is missing, the output is explicitly marked as proxy.
- Overhang = potential new shares / current shares
- Post-issuance dilution = potential new shares / (current shares + potential new shares)
- Valuation impact = (basic fair price - fully diluted fair price) / basic fair price

## QC summary
- companies: 30
- companies with valid PBR peer rows: 29
- companies with valid EV/EBITDA proxy peer rows: 29
- companies with fair value floor: 29
- companies with actual potential new shares: 0

## Limitations
- EBITDA was not directly available in the current normalized financials, so EV/EBITDA is flagged as proxy when operating profit is used.
- Net debt details are incomplete; EV proxy quality is preserved in every row.
- Existing Valuation Agent outputs containing legacy investment opinion labels were intentionally left untouched because this patch stops before agent.
