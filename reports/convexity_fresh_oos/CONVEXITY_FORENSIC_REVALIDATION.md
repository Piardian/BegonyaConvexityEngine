# CONVEXITY FORENSIC REVALIDATION

## 1. Scope & Registry Findings
- **Repository**: `begonya_convexity_engine`
- **External Registry IDs (`P2F-CNV-03`, `CNV-06`, `CNV-07`, `CNV-09`)**: Not present in this repository. Similarly, the aggregate `648 trades, +96.6991R, PF 1.237` and `Holm` correction tables are not stored in `begonya_convexity_engine`.
- **Local Benchmark Registry (`analytics/benchmarks/backtest_history.json`)**: Contains 11 historical runs, including:
  - Entry 0 (`2026-09-10T23:04:58.454703`): 672 trades, `+94.38R`
  - Entry 1 (`2026-09-10T23:09:58.495945`): 84 trades, `-13.78R`, PF `0.78` (YTD 16-symbol evaluation)
  - Entry 10 (`2026-10-19T18:08:51.742602`): 539 trades, `+96.74R`

## 2. Revalidation on Current 12-Symbol Universe (2021–2026)
- **Legacy Simulator (`engine/convexity_simulator.py`)**: `n=534`, `sum_r=+130.64R`, `mean_r=+0.2446R`, `std_r=1.5690`, `WR=43.3%` (Gross, zero cost deducted).
- **Causal Harness (`analytics/causal_convexity_harness.py`)**:
  - `CAUSAL_GROSS`: `n=510`, `sum_r=+171.30R`, `mean_r=+0.3359R`, `std_r=1.7033`, `WR=43.3%`
  - `CAUSAL_NET_1.0X` (`0.05R/trade`): `n=510`, `sum_r=+145.80R`, `mean_r=+0.2859R`
  - `CAUSAL_NET_1.5X` (`0.075R/trade`): `n=510`, `sum_r=+133.05R`, `mean_r=+0.2609R`
- **Conclusion**: Legacy `+96.6991R` / `+130.64R` figures are **not** accepted as verified net performance; only the frozen causal harness with explicit cost deduction is valid for forward OOS.
