# COST MODEL SPECIFICATION

- **Status**: `CONFIG_ASSUMPTION` (Venue-verified tick/commission/swap data is not yet attached; `NET_PNL_NOT_VERIFIABLE` applies to real-money net PnL until broker/venue cost telemetry is connected).
- **Primary Cost Model**: `0.05R` per closed trade (`commission_spread_r_per_trade` in `config/convexity_config.json`).
- **1.5x Stress Model**: `0.075R` per closed trade.
- **Configured Slippage Pips** (`mechanics.slippage_pips`): Defined per symbol in `config/convexity_config.json` (e.g., `EURUSD: 0.5`, `XAUUSD: 2.0`, `BTCUSD: 10.0`), but not yet dynamically converted to R in the simulator.
- **Break-Even Cost Threshold**: On the 5-year causal discovery set (`mean_r = 0.3359R`), break-even cost is `0.3359R/trade`.
