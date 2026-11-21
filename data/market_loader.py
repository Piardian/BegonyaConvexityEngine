import os
import json
import logging
from pathlib import Path
from typing import Dict, Optional
import pandas as pd
import numpy as np
import yfinance as yf

logger = logging.getLogger("MarketLoader")

TICKER_MAP = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "JPY=X",
    "AUDUSD": "AUDUSD=X",
    "USDCAD": "CAD=X",
    "USDCHF": "CHF=X",
    "EURJPY": "EURJPY=X",
    "GBPJPY": "GBPJPY=X",
    "XAUUSD": "GC=F",       # Altın Vadeli
    "CL_OIL": "CL=F",       # Ham Petrol Vadeli
    "SILVER": "SI=F",       # Gümüş Vadeli
    "NAS100": "NQ=F",       # Nasdaq 100 Vadeli
    "SP500": "ES=F",        # S&P 500 Vadeli
    "BTCUSD": "BTC-USD",    # Bitcoin
    "ETHUSD": "ETH-USD",    # Ethereum
    "SOLUSD": "SOL-USD"     # Solana
}

def get_pip_factor(symbol: str) -> float:
    s = symbol.upper()
    if "JPY" in s:
        return 100.0
    if "XAU" in s or "GOLD" in s or "SILVER" in s:
        return 10.0
    if "CL_OIL" in s:
        return 100.0  # 1 sent = 1 pip
    if any(c in s for c in ["BTC", "ETH", "NAS", "NQ", "SP500", "ES"]):
        return 1.0
    if "SOL" in s:
        return 10.0
    return 10000.0

class MarketLoader:
    def __init__(self, cache_dir: Optional[Path] = None):
        self.cache_dir = cache_dir or (Path(__file__).resolve().parent.parent / "cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def validate_symbol_data(self, df: pd.DataFrame, min_bars: int = 50) -> tuple[bool, str]:
        """D1 bar verisi bütünlüğünü ve yeterliliğini kontrol eder."""
        if df is None or df.empty:
            return False, "INSUFFICIENT_DATA: Veri seti boş"
        if len(df) < min_bars:
            return False, f"INSUFFICIENT_DATA: Yetersiz bar ({len(df)} < min {min_bars})"
        for col in ["open", "high", "low", "close"]:
            if col not in df.columns:
                return False, f"INSUFFICIENT_DATA: Eksik kolon {col}"
            if df[col].isnull().any():
                return False, f"INSUFFICIENT_DATA: NaN değer bulundu ({col})"
            if (df[col] <= 0).any():
                return False, f"INSUFFICIENT_DATA: Sıfır veya negatif fiyat ({col})"
        return True, "OK"

    def _fetch_mt5_d1_bars(self, symbol: str, n_bars: int = 400) -> pd.DataFrame:
        """
        MT5 terminali açıksa vadeli (futures) basis kaymasını önlemek için doğrudan
        broker Spot CFD D1 mumlarını çeker (Tamamen salt-okunur / read-only).
        """
        try:
            import MetaTrader5 as mt5
            from execution.symbol_mapper import SymbolMapper
            if not mt5.initialize():
                return pd.DataFrame()
            mapper = SymbolMapper()
            broker_sym = mapper.resolve(symbol)
            if not broker_sym:
                return pd.DataFrame()
            rates = mt5.copy_rates_from_pos(broker_sym, mt5.TIMEFRAME_D1, 0, n_bars)
            if rates is None or len(rates) < 210:
                return pd.DataFrame()
            df = pd.DataFrame(rates)
            df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
            df.set_index("time", inplace=True)
            df.sort_index(inplace=True)
            for col in ["open", "high", "low", "close"]:
                df[col] = df[col].astype(float)
            return df[["open", "high", "low", "close"]]
        except Exception:
            return pd.DataFrame()

    def _compute_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        high = df["high"]
        low = df["low"]
        close_prev = df["close"].shift(1)
        tr = pd.concat([
            high - low,
            (high - close_prev).abs(),
            (low - close_prev).abs()
        ], axis=1).max(axis=1)
        df["atr14"] = tr.rolling(window=14).mean()

        # Donchian 20 Günlük Kanalı (Lookahead-Free: shift(1) ile dünün zirve ve dibi)
        df["donchian_high_20"] = df["high"].rolling(window=20).max().shift(1)
        df["donchian_low_20"] = df["low"].rolling(window=20).min().shift(1)

        # 20 ve 200 Günlük EMA
        df["ema20"] = df["close"].ewm(span=20, adjust=False).mean()
        df["ema200"] = df["close"].ewm(span=200, adjust=False).mean()

        df.dropna(subset=["atr14", "donchian_high_20", "donchian_low_20"], inplace=True)
        return df

    def load_symbol_data(
        self,
        symbol: str,
        period: str = "5y",
        force_refresh: bool = False,
        prefer_mt5: bool = False
    ) -> pd.DataFrame:
        """
        prefer_mt5=True (Canlı/Gölge Daemon) ise önce doğrudan MT5 Spot CFD D1 barlarını çeker,
        MT5 kapalıysa veya 5 yıllık backtest (period='5y') koşuluyorsa akıllı önbellek / yfinance kullanır.
        """
        if prefer_mt5:
            mt5_df = self._fetch_mt5_d1_bars(symbol, n_bars=400)
            if not mt5_df.empty and len(mt5_df) >= 210:
                return self._compute_indicators(mt5_df)

        ticker = TICKER_MAP.get(symbol.upper(), symbol)
        cache_file = self.cache_dir / f"{symbol.upper()}_1d.csv"

        df = pd.DataFrame()
        need_download = force_refresh

        if cache_file.exists() and not force_refresh:
            try:
                df = pd.read_csv(cache_file, index_col=0, parse_dates=True)
                if df.empty or len(df) < 500:
                    need_download = True
                else:
                    last_date = df.index[-1]
                    now_utc = pd.Timestamp.now(tz="UTC")
                    if getattr(last_date, "tzinfo", None) is None:
                        last_date = pd.Timestamp(last_date).tz_localize("UTC")
                    if (now_utc - last_date).days >= 4:
                        need_download = True
            except Exception:
                need_download = True
                df = pd.DataFrame()
        else:
            need_download = True

        if need_download:
            try:
                # 5 yıllık önbelleğin 1y çağrılarıyla ezilmesini önlemek için her zaman 5y indirilir
                dl_period = "5y" if period in ("1y", "2y", "5y") else period
                logger.info(f"📡 [{symbol}] Güncel D1 verisi çekiliyor ({ticker}, {dl_period})...")
                dl_df = yf.download(ticker, period=dl_period, interval="1d", progress=False)
                if not dl_df.empty:
                    df = dl_df
                    if isinstance(df.columns, pd.MultiIndex):
                        df.columns = [c[0].lower() for c in df.columns]
                    else:
                        df.columns = [c.lower() for c in df.columns]

                    if df.index.tz is None:
                        df.index = df.index.tz_localize("UTC")
                    else:
                        df.index = df.index.tz_convert("UTC")

                    df.sort_index(inplace=True)
                    for col in ["open", "high", "low", "close"]:
                        df[col] = df[col].astype(float)

                    df.to_csv(cache_file)
                elif df.empty:
                    logger.warning(f"⚠️ [{symbol}] Veri boş döndü.")
                    return pd.DataFrame()
            except Exception as e:
                logger.error(f"Veri çekme hatası ({symbol}): {e}")
                if df.empty:
                    return pd.DataFrame()

        return self._compute_indicators(df)
