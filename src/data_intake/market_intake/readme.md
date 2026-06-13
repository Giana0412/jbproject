# Market Intake

Market Intake collects market-reaction evidence for the JB Future Deal Screening AI pipeline.
It does **not** generate final approve / conditional approve / defer / reject decisions. Those are reserved for Auditor and Chair.

Outputs are written to:

```text
data/<field>/<company>/market/intake/
```

Primary outputs:

- `market_price_timeseries.csv`
- `market_metrics.csv`
- `market_attention_events.csv`
- `market_normalized.json`
- `market_source_map.json`
- `market_intake_bundle.json`
- `market_intake_manifest.json`
- `market_intake_summary.md`

Source priority:

1. yfinance daily OHLCV and benchmark index data.
2. Local Finance Intake stock CSV fallback.
3. Local Liquidity Intake daily OHLCV fallback.
4. Local Valuation Intake price history fallback.

Market Intake focuses on price reaction, momentum, benchmark-relative performance, trading value, and attention placeholders.
