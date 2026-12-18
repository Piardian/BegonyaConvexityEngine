# NEXT EXPERIMENT RECOMMENDATION

1. **Do NOT launch live/real-money trading**.
2. Run `analytics/oos_research_runner.py` periodically on fresh D1 bars starting `2026-12-09T00:00:00Z` to accumulate `>= 100` (target `364`) closed trades.
3. Attach verified broker spread/commission/swap logs to upgrade `COST_MODEL_SPEC.md` from `CONFIG_ASSUMPTION` to `VERIFIED_BROKER_DATA`.
4. Evaluate Net Expectancy with 10,000-resample block bootstrap (by symbol and date cluster) only after reaching the minimum sample size.
