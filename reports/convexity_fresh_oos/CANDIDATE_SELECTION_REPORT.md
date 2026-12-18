# CANDIDATE SELECTION REPORT

- **Primary Candidate**: `D1_DONCHIAN20_EMA200_SCALING_OUT` (Single primary candidate; no OOS parameter sweep).
- **Source**: `engine/trend_detector.py` (hash `9315120082282360`) + `analytics/causal_convexity_harness.py` (hash `c6efea698535159e`).
- **Config**: `config/convexity_config.json` (hash `19962c8f127328c4`).
- **Parameters**:
  - Timeframe: `1d`
  - Donchian breakout period: `20` (with `shift(1)`)
  - EMA alignment: `200` (`require_ema200_alignment: true`)
  - ATR period: `14`, SL multiplier: `1.5`
  - Partial TP: `2.0R` (`50%` close, SL moved to `entry + 0.05R`)
  - Trailing ATR multiplier: `2.5` (using yesterday's `atr14`)
- **Selection Bias Note**: Because `P2F-CNV-03`, `CNV-06`, `CNV-07`, `CNV-09` are absent locally, the single production-configured candidate in `config/convexity_config.json` is frozen as the sole primary candidate. No multiple-testing across candidates is required on the fresh OOS.
