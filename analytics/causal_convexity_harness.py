"""Causal Research Harness for Convexity (D1 Donchian20 + EMA200).

Isolated from engine/convexity_simulator.py to preserve original code.
Enforces:
1. Conservative/adverse same-bar SL-before-TP/trailing resolution.
2. Yesterday's ATR(14) for trailing stop updates (no bar-i ATR look-ahead).
3. Explicit cost deduction (primary 1.0x and 1.5x stress).
"""
from dataclasses import dataclass
from typing import List, Optional
import pandas as pd
from engine.trend_detector import BreakoutSignal
from engine.convexity_simulator import ConvexityTrade


class CausalConvexitySimulator:
    def __init__(self, config: dict, cost_multiplier: float = 1.0):
        self.config = config
        self.mech = config.get("mechanics", {})
        self.backtest_cfg = config.get("backtest", {})
        self.initial_capital = float(self.backtest_cfg.get("initial_capital", 10000.0))
        self.risk_pct = float(self.backtest_cfg.get("risk_per_trade_pct", 0.5)) / 100.0
        self.base_cost_r = float(self.backtest_cfg.get("commission_spread_r_per_trade", 0.05))
        self.cost_r = self.base_cost_r * cost_multiplier
        self.partial_tp_r = float(self.mech.get("partial_tp_r", 2.0))
        self.partial_ratio = float(self.mech.get("partial_close_ratio", 0.50))
        self.trailing_atr_mult = float(self.mech.get("trailing_atr_multiplier", 2.5))

    def simulate_trades_for_symbol(
        self, df: pd.DataFrame, signals: List[BreakoutSignal], symbol: str
    ) -> List[ConvexityTrade]:
        trades: List[ConvexityTrade] = []
        in_trade = False
        current_trade = None
        sig_map = {s.timestamp: s for s in signals}

        for i in range(1, len(df)):
            curr_date = df.index[i]
            curr_bar = df.iloc[i]
            prev_bar = df.iloc[i - 1]

            if in_trade and current_trade is not None:
                holding_days = (curr_date - current_trade["entry_time"]).days
                direction = current_trade["direction"]
                entry = current_trade["entry_price"]
                sl = current_trade["current_sl"]
                risk_dist = current_trade["risk_distance"]
                atr_causal = float(prev_bar["atr14"])

                if direction == "LONG":
                    # 1. CAUSAL ADVERSE CHECK FIRST: did low hit current SL before any intrabar favorable move?
                    if curr_bar["low"] <= sl:
                        exit_price = min(float(curr_bar["open"]), sl)
                        runner_r = (exit_price - entry) / risk_dist
                        gross_r = (
                            current_trade["realized_r"] + current_trade["remaining_ratio"] * runner_r
                            if current_trade["partial_taken"]
                            else runner_r
                        )
                        net_r = round(gross_r - self.cost_r, 4)
                        exit_reason = (
                            ("Trailing Runner TP" if runner_r > 0 else "Partial Lock + BE")
                            if current_trade["partial_taken"]
                            else "Stop Loss"
                        )
                        peak_r = (current_trade["max_extreme"] - entry) / risk_dist
                        trades.append(ConvexityTrade(
                            entry_date=str(current_trade["entry_time"].date()),
                            exit_date=str(curr_date.date()),
                            symbol=symbol,
                            direction=direction,
                            entry_price=entry,
                            initial_sl=current_trade["initial_sl"],
                            exit_price=exit_price,
                            holding_days=holding_days,
                            risk_dollars=current_trade["risk_dollars"],
                            pnl_dollars=round(net_r * current_trade["risk_dollars"], 2),
                            pnl_r=net_r,
                            exit_reason=exit_reason,
                            peak_r=round(peak_r, 2),
                            partial_taken=current_trade["partial_taken"],
                        ))
                        in_trade = False
                        current_trade = None
                        continue

                    # 2. Only if SL was NOT hit on bar i, update favorable extreme & trailing stop
                    max_high = max(current_trade["max_extreme"], float(curr_bar["high"]))
                    current_trade["max_extreme"] = max_high
                    peak_r = (max_high - entry) / risk_dist

                    if peak_r >= self.partial_tp_r and not current_trade["partial_taken"]:
                        current_trade["partial_taken"] = True
                        current_trade["realized_r"] = self.partial_ratio * self.partial_tp_r
                        current_trade["remaining_ratio"] = 1.0 - self.partial_ratio
                        sl = max(sl, entry + (0.05 * risk_dist))
                        current_trade["current_sl"] = sl

                    if current_trade["partial_taken"] and not pd.isna(atr_causal) and atr_causal > 0:
                        trailing_sl = max_high - (self.trailing_atr_mult * atr_causal)
                        if trailing_sl > sl:
                            current_trade["current_sl"] = trailing_sl

                elif direction == "SHORT":
                    if curr_bar["high"] >= sl:
                        exit_price = max(float(curr_bar["open"]), sl)
                        runner_r = (entry - exit_price) / risk_dist
                        gross_r = (
                            current_trade["realized_r"] + current_trade["remaining_ratio"] * runner_r
                            if current_trade["partial_taken"]
                            else runner_r
                        )
                        net_r = round(gross_r - self.cost_r, 4)
                        exit_reason = (
                            ("Trailing Runner TP" if runner_r > 0 else "Partial Lock + BE")
                            if current_trade["partial_taken"]
                            else "Stop Loss"
                        )
                        peak_r = (entry - current_trade["max_extreme"]) / risk_dist
                        trades.append(ConvexityTrade(
                            entry_date=str(current_trade["entry_time"].date()),
                            exit_date=str(curr_date.date()),
                            symbol=symbol,
                            direction=direction,
                            entry_price=entry,
                            initial_sl=current_trade["initial_sl"],
                            exit_price=exit_price,
                            holding_days=holding_days,
                            risk_dollars=current_trade["risk_dollars"],
                            pnl_dollars=round(net_r * current_trade["risk_dollars"], 2),
                            pnl_r=net_r,
                            exit_reason=exit_reason,
                            peak_r=round(peak_r, 2),
                            partial_taken=current_trade["partial_taken"],
                        ))
                        in_trade = False
                        current_trade = None
                        continue

                    min_low = min(current_trade["max_extreme"], float(curr_bar["low"]))
                    current_trade["max_extreme"] = min_low
                    peak_r = (entry - min_low) / risk_dist

                    if peak_r >= self.partial_tp_r and not current_trade["partial_taken"]:
                        current_trade["partial_taken"] = True
                        current_trade["realized_r"] = self.partial_ratio * self.partial_tp_r
                        current_trade["remaining_ratio"] = 1.0 - self.partial_ratio
                        sl = min(sl, entry - (0.05 * risk_dist))
                        current_trade["current_sl"] = sl

                    if current_trade["partial_taken"] and not pd.isna(atr_causal) and atr_causal > 0:
                        trailing_sl = min_low + (self.trailing_atr_mult * atr_causal)
                        if trailing_sl < sl:
                            current_trade["current_sl"] = trailing_sl

            if not in_trade and curr_date in sig_map:
                sig = sig_map[curr_date]
                risk_dollars = self.initial_capital * self.risk_pct
                current_trade = {
                    "entry_time": curr_date,
                    "direction": sig.direction,
                    "entry_price": sig.entry_price,
                    "initial_sl": sig.initial_sl,
                    "current_sl": sig.initial_sl,
                    "risk_distance": sig.risk_distance,
                    "risk_dollars": risk_dollars,
                    "max_extreme": sig.entry_price,
                    "partial_taken": False,
                    "realized_r": 0.0,
                    "remaining_ratio": 1.0,
                }
                in_trade = True

        return trades
