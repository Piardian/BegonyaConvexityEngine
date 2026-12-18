# CAUSAL EXECUTION SPECIFICATION

Implemented in `analytics/causal_convexity_harness.py` (SHA-256 prefix: `c6efea698535159e`):

1. **Donchian & EMA200**: Strictly `shift(1)` completed D1 bars.
2. **Same-Bar Conflict Resolution**: Conservative/adverse rule — check `curr_bar["low"] <= current_sl` (LONG) or `curr_bar["high"] >= current_sl` (SHORT) **first** before updating `max_extreme`, `partial_taken`, or `trailing_sl`.
3. **Trailing ATR**: Uses `prev_bar["atr14"]` (yesterday's closed ATR), never `curr_bar["atr14"]`.
4. **Entry Bar Isolation**: Entry occurs on bar `i`; trade management begins on bar `i+1`.
5. **Cost Deduction**: Explicit `commission_spread_r_per_trade * cost_multiplier` subtracted from every closed trade's `pnl_r`.
