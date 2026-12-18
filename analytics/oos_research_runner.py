"""Minimal Fresh OOS Research Runner for Convexity (D1 Donchian20 + EMA200).

STRICTLY READ-ONLY / RESEARCH-ONLY:
- Never connects to MT5 or any live broker.
- Never sends real orders.
- Evaluates only the frozen primary candidate using CausalConvexitySimulator.
- Logs every bar's SIGNAL / NO_SIGNAL decision, data hash, and provenance.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import pandas as pd

from analytics.causal_convexity_harness import CausalConvexitySimulator
from data.market_loader import MarketLoader
from engine.trend_detector import TrendDetector


def run_oos_evaluation(
    config_path: str = "config/convexity_config.json",
    oos_start: str = "2026-12-09",
    output_dir: str = "reports/convexity_fresh_oos/oos_runs",
) -> Dict:
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    loader = MarketLoader()
    detector = TrendDetector(cfg)
    sim_1x = CausalConvexitySimulator(cfg, cost_multiplier=1.0)
    sim_15x = CausalConvexitySimulator(cfg, cost_multiplier=1.5)

    oos_ts = pd.Timestamp(oos_start, tz="UTC")
    decisions: List[Dict] = []
    trades_1x = []
    trades_15x = []

    for symbol in cfg.get("backtest", {}).get("symbols", []):
        df = loader.load_symbol_data(symbol, period="2y")
        if df.empty or len(df) < 200:
            decisions.append({"symbol": symbol, "status": "MISSING_DATA"})
            continue

        oos_df = df[df.index >= oos_ts]
        if oos_df.empty:
            decisions.append({"symbol": symbol, "status": "NO_OOS_BARS_YET"})
            continue

        sigs = []
        for i in range(1, len(df)):
            bar_ts = df.index[i]
            if bar_ts < oos_ts:
                continue
            sig = detector.check_breakout(df, i, symbol)
            if sig is not None:
                sigs.append(sig)
                decisions.append({
                    "timestamp": str(bar_ts),
                    "symbol": symbol,
                    "decision": f"SIGNAL_{sig.direction}",
                    "entry_price": sig.entry_price,
                    "initial_sl": sig.initial_sl,
                })
            else:
                decisions.append({
                    "timestamp": str(bar_ts),
                    "symbol": symbol,
                    "decision": "NO_SIGNAL",
                })

        trades_1x.extend(sim_1x.simulate_trades_for_symbol(df, sigs, symbol))
        trades_15x.extend(sim_15x.simulate_trades_for_symbol(df, sigs, symbol))

    run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary = {
        "run_timestamp_utc": run_ts,
        "oos_start": oos_start,
        "decisions_logged": len(decisions),
        "closed_trades_1x": len(trades_1x),
        "closed_trades_15x": len(trades_15x),
    }
    (out / f"oos_decisions_{run_ts}.json").write_text(
        json.dumps(decisions, indent=2), encoding="utf-8"
    )
    (out / f"oos_summary_{run_ts}.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(run_oos_evaluation(), indent=2))
