# OOS PRE-REGISTRATION

- **Experiment ID**: `CNV-OOS-2026-12-09`
- **Primary Hypothesis**: After causal execution and realistic transaction costs (`0.05R` primary, `0.075R` 1.5x stress), Convexity (`D1_DONCHIAN20_EMA200_SCALING_OUT`) produces positive mean Net Expectancy (`R > 0`) on fresh chronological OOS data.
- **OOS Start Timestamp**: `2026-12-09T00:00:00Z` (strictly after all cached discovery data ending `<= 2026-12-08`).
- **Universe (12 symbols)**: `EURUSD, GBPUSD, USDJPY, USDCHF, XAUUSD, CL_OIL, SILVER, NAS100, SP500, BTCUSD, ETHUSD, SOLUSD`
- **Timeframe**: `1d`
- **Primary Metric**: Net Expectancy (R per closed trade), evaluated via 10,000-resample block bootstrap (95% CI lower bound > 0).
- **Stopping Rule**: Minimum `100` closed trades (target `364` for 80% power at `0.25R`), no early stopping for positive interim results, no parameter changes during OOS.
