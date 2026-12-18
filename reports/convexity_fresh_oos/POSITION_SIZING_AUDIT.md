# POSITION SIZING AUDIT

- **Risk per Trade**: `0.5%` of `initial_capital` (`$10,000.00` -> `$50.00` fixed per trade in backtest).
- **Initial Stop Distance**: `1.5 * ATR(14)` (using yesterday's closed ATR for intrabar stop-entry).
- **R-Unit Definition**: Stop-normalized price R (`(exit_price - entry_price) / risk_distance`), with `50%` partial close at `+2.0R` and `50%` runner trailed at `2.5 * ATR(14)`.
- **Audit Finding**: Backtest R is stop-normalized price R, not account-level compounded USD PnL (no dynamic equity compounding, no contract multiplier/lot rounding, no overnight swap/funding).
