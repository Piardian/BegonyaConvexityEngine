# LOOKAHEAD & EXECUTION AUDIT

## Findings in Legacy `engine/convexity_simulator.py` (hash `6900256703a150bc`)
1. **Same-Bar Optimistic TP/Trailing/SL Ordering (CRITICAL)**:
   - On bar `i`, `curr_bar["high"]` (or `low` for SHORT) is evaluated first to trigger `partial_tp_r` (2.0R), lock `+1.0R`, move SL to BE, and update `trailing_sl` *before* checking `curr_bar["low"] <= sl`.
   - When both SL and TP/trailing levels lie inside bar `i`'s range, the legacy engine always assumes the optimistic path.
2. **Intrabar ATR Look-Ahead**:
   - `curr_bar["atr14"]` is used for trailing stop calculation on bar `i`, even though `atr14` of bar `i` is unknown until bar `i` closes.
3. **Missing Cost Deduction**:
   - `commission_spread_r_per_trade: 0.05` in `config/convexity_config.json` is never subtracted in `ConvexitySimulator`.
4. **Causal Components Verified**:
   - `data/market_loader.py` computes `donchian_high_20` and `donchian_low_20` with `.shift(1)`.
   - `engine/trend_detector.py` checks `yesterday["close"]` against `ema200_ref` and uses `yesterday["atr14"]` for intrabar stop-entry.
