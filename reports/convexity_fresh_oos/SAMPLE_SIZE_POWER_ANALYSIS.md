# SAMPLE SIZE & POWER ANALYSIS

- **Discovery Variance**: From causal discovery run (`n=510`), `std_r = 1.7033R`.
- **Parameters**: Two-sided `alpha = 0.05` (`Z = 1.96`), `power = 0.80` (`Z = 0.8416`).
- **Required Independent Trades**:
  - For minimum economically meaningful edge `delta = 0.25R`: `N = ((1.96 + 0.8416) * 1.7033 / 0.25)^2 = 364` independent closed trades.
  - For `delta = 0.20R`: `N = 569` independent closed trades.
- **Calendar Horizon**: At ~102 trades/year across 12 symbols, 364 trades requires ~3.5 years; 100 trades (~1 year) is the minimum floor but provides ~31% power for `0.25R`.
- **Rule**: Do not declare `CONFIRMED POSITIVE EDGE` below `N = 100` closed trades or if 95% block-bootstrap CI lower bound `<= 0`.
