import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RiskConfigContractTests(unittest.TestCase):
    def test_backtest_and_execution_risk_are_explicit_and_aligned(self):
        config = json.loads((ROOT / "config" / "convexity_config.json").read_text(encoding="utf-8"))
        backtest_risk = config["backtest"]["risk_per_trade_pct"]
        execution_risk = config["execution"]["risk_per_trade_pct"]
        self.assertIsInstance(backtest_risk, (int, float))
        self.assertGreater(backtest_risk, 0)
        self.assertEqual(backtest_risk, execution_risk)

    def test_live_safety_flags_are_explicit(self):
        config = json.loads((ROOT / "config" / "convexity_config.json").read_text(encoding="utf-8"))
        execution = config["execution"]
        self.assertIsInstance(execution["shadow_mode"], bool)
        self.assertIsInstance(execution["allow_real_orders"], bool)
        self.assertTrue(execution["shadow_mode"])
        self.assertFalse(execution["allow_real_orders"])

    def test_backtest_banner_uses_configured_risk_not_hardcoded_half_percent(self):
        source = (ROOT / "run_convexity_backtest.py").read_text(encoding="utf-8")
        self.assertIn('config.get("backtest", {}).get("risk_per_trade_pct"', source)
        self.assertNotIn("İşlem Başı Portföyün Tam %0.5'i", source)

    def test_clean_12_universe_and_active_rotational_config(self):
        config = json.loads((ROOT / "config" / "convexity_config.json").read_text(encoding="utf-8"))
        symbols = config["backtest"]["symbols"]
        self.assertEqual(len(symbols), 12)
        for chop in ("USDCAD", "GBPJPY", "EURJPY", "AUDUSD"):
            self.assertNotIn(chop, symbols)
        rot = config["rotational_selection"]
        self.assertEqual(rot["max_active_universe"], 8)
        self.assertEqual(rot["admission_rank_threshold"], 8)
        self.assertEqual(rot["eviction_rank_threshold"], 10)
        self.assertTrue(rot["eviction_rules"]["allow_bidirectional_trends"])

    def test_wick_fakeout_shield_blocks_bull_trap_at_close(self):
        import pandas as pd
        from engine.trend_detector import TrendDetector
        config = json.loads((ROOT / "config" / "convexity_config.json").read_text(encoding="utf-8"))
        detector = TrendDetector(config)
        df = pd.DataFrame([
            {"open": 100.0, "high": 104.0, "low": 99.0, "close": 103.0, "donchian_high_20": 105.0, "donchian_low_20": 95.0, "atr14": 2.0, "ema200": 98.0},
            # Bull trap: spiked to 106.0 (> 105.0) intrabar, but closed back at 102.0 (< 105.0)
            {"open": 103.5, "high": 106.0, "low": 101.5, "close": 102.0, "donchian_high_20": 105.0, "donchian_low_20": 95.0, "atr14": 2.0, "ema200": 98.0},
        ], index=pd.date_range("2026-01-01", periods=2, freq="D", tz="UTC"))
        # Close confirmation (00:10 daemon scan) MUST reject the bull-trap wick
        sig_close = detector.check_breakout(df, 1, "XAUUSD", require_close_confirmation=True)
        self.assertIsNone(sig_close)

    def test_bidirectional_rotational_admits_strong_bear_trend(self):
        import pandas as pd
        from datetime import datetime
        from engine.rotational_engine import RotationalSelectionEngine
        config = json.loads((ROOT / "config" / "convexity_config.json").read_text(encoding="utf-8"))
        rot = RotationalSelectionEngine(config)
        dates = pd.date_range("2026-01-01", periods=70, freq="D", tz="UTC")
        # Strong bear trend below 200 EMA (100 -> 80)
        prices = [100.0 - (0.3 * i) for i in range(70)]
        df = pd.DataFrame({
            "open": prices, "high": [p + 1.0 for p in prices], "low": [p - 1.0 for p in prices],
            "close": prices, "ema200": [105.0] * 70, "atr14": [1.5] * 70
        }, index=dates)
        active, _ = rot.evaluate_and_rebalance(dates[-1].to_pydatetime(), {"EURUSD": df}, set())
        self.assertIn("EURUSD", active)
        self.assertEqual(rot.active_regime_dir.get("EURUSD"), "SHORT")

    def test_macro_gate_v2_and_beta_exposure_cap(self):
        from execution.macro_gate_adapter import MacroGateAdapter
        gate = MacroGateAdapter()
        payload = {
            "primary_regime": "Goldilocks",
            "volatility_risk_score": 0.25,
            "recommended_risk_multiplier": 1.0,
            "deterministic_execution_bias_gates": {"EURUSD": "LONG_ONLY"},
            "gate_conviction_multipliers": {"EURUSD": 1.15},
            "regime_state": {}
        }
        # 1. Aligned trade gets conviction multiplier
        res_ok = gate.evaluate_candidate("EURUSD", "LONG", custom_payload=payload)
        self.assertTrue(res_ok.allowed)
        self.assertAlmostEqual(res_ok.risk_multiplier, 1.15, places=2)
        # 2. 3rd USD-Short trade is blocked by PORTFOLIO_EXPOSURE_CAP
        active_pos = [{"symbol": "GBPUSD", "direction": "LONG"}, {"symbol": "AUDUSD", "direction": "LONG"}]
        res_cap = gate.evaluate_candidate("EURUSD", "LONG", custom_payload=payload, active_positions=active_pos)
        self.assertFalse(res_cap.allowed)
        self.assertEqual(res_cap.macro_bias, "PORTFOLIO_EXPOSURE_CAP")


if __name__ == "__main__":
    unittest.main()
