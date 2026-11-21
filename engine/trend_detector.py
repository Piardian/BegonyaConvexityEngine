from dataclasses import dataclass
from typing import Optional, Literal
import pandas as pd

@dataclass
class BreakoutSignal:
    timestamp: pd.Timestamp
    symbol: str
    direction: Literal["LONG", "SHORT"]
    entry_price: float
    initial_sl: float
    atr: float
    risk_distance: float

class TrendDetector:
    def __init__(self, config: dict):
        self.config = config
        self.mech = config.get("mechanics", {})
        self.sl_atr_mult = self.mech.get("sl_atr_multiplier", 1.5)
        self.require_ema200 = self.mech.get("require_ema200_alignment", True)

    def check_breakout(
        self,
        df: pd.DataFrame,
        current_idx: int,
        symbol: str,
        require_close_confirmation: bool = False
    ) -> Optional[BreakoutSignal]:
        """
        D1 barında 20 günlük Donchian zirvesinin veya dibinin kırıldığını tespit eder.
        Sıfır lookahead: Donchian kanalları shift(1) ile dünün barlarından gelir,
        intrabar stop-entry modunda dünün kapanmış ATR(14) ve EMA(200) değerleri kullanılır.
        require_close_confirmation=True (Gece 00:10 D1 kapanış taraması) ise sahte iğneleri (wick fakeout)
        elemek için mumun kanal dışında ve kırılım yönünde kapanmış olması şarttır.
        """
        if current_idx < 1:
            return None

        today = df.iloc[current_idx]
        yesterday = df.iloc[current_idx - 1]

        high_20 = today["donchian_high_20"]
        low_20 = today["donchian_low_20"]
        # Sıfır Lookahead ATR: Intrabar kırılımda dünün ATR'si, kapanış onayında bugünün kapanmış ATR'si
        atr_prev = yesterday.get("atr14", today["atr14"])
        atr = float(today["atr14"]) if require_close_confirmation or pd.isna(atr_prev) or atr_prev <= 0 else float(atr_prev)
        ema200_ref = yesterday.get("ema200", today.get("ema200", None))

        if pd.isna(high_20) or pd.isna(low_20) or pd.isna(atr) or atr <= 0:
            return None

        # 1. YUKARI KIRILIM (LONG SİNYALİ)
        if yesterday["high"] <= high_20 and today["high"] > high_20:
            if self.require_ema200 and ema200_ref is not None and not pd.isna(ema200_ref):
                if yesterday["close"] < ema200_ref:
                    return None

            if require_close_confirmation:
                # İğne (Wick Fakeout) Kalkanı: Gece 00:10'da mum kanalın içinde veya kırmızı kapattıysa GİRME!
                if today["close"] <= high_20 or today["close"] <= today["open"]:
                    return None
                # Aşırı Uzama (Over-Extension) Kalkanı: Mum zaten > 1.5x ATR kanal üstüne uçmuşsa tepeden kovalama
                if (today["close"] - high_20) > 1.50 * atr:
                    return None
                entry = float(today["close"])
            else:
                entry = float(max(today["open"], high_20))

            sl = entry - (self.sl_atr_mult * atr)
            risk = entry - sl
            if risk > 0:
                return BreakoutSignal(
                    timestamp=today.name,
                    symbol=symbol,
                    direction="LONG",
                    entry_price=entry,
                    initial_sl=sl,
                    atr=atr,
                    risk_distance=risk
                )

        # 2. AŞAĞI KIRILIM (SHORT SİNYALİ)
        elif yesterday["low"] >= low_20 and today["low"] < low_20:
            if self.require_ema200 and ema200_ref is not None and not pd.isna(ema200_ref):
                if yesterday["close"] > ema200_ref:
                    return None

            if require_close_confirmation:
                # İğne (Wick Fakeout) Kalkanı: Gece 00:10'da mum kanalın içinde veya yeşil kapattıysa GİRME!
                if today["close"] >= low_20 or today["close"] >= today["open"]:
                    return None
                if (low_20 - today["close"]) > 1.50 * atr:
                    return None
                entry = float(today["close"])
            else:
                entry = float(min(today["open"], low_20))

            sl = entry + (self.sl_atr_mult * atr)
            risk = sl - entry
            if risk > 0:
                return BreakoutSignal(
                    timestamp=today.name,
                    symbol=symbol,
                    direction="SHORT",
                    entry_price=entry,
                    initial_sl=sl,
                    atr=atr,
                    risk_distance=risk
                )

        return None

    def check_live_tick_breakout(
        self,
        df: pd.DataFrame,
        current_price: float,
        symbol: str
    ) -> Optional[BreakoutSignal]:
        """
        Gün içinde (60sn daemon döngüsünde) canlı MT5 fiyatının son 20 tamamlanmış D1 barının
        Donchian zirve/dibini kırdığı anı sıfır gecikmeyle (True Stop-Entry) yakalar.
        """
        if df is None or len(df) < 25 or current_price <= 0:
            return None

        last_closed = df.iloc[-1]
        # Son 20 kapanmış D1 barının zirve ve dibi
        high_20 = float(df["high"].iloc[-20:].max())
        low_20 = float(df["low"].iloc[-20:].min())
        atr = float(last_closed["atr14"])
        ema200 = last_closed.get("ema200", None)

        if pd.isna(high_20) or pd.isna(low_20) or pd.isna(atr) or atr <= 0:
            return None

        # Aşırı slipaj / gap koruması: Fiyat kırılım seviyesinden > 0.5x ATR uzaktaysa geç kalınmıştır
        if current_price > high_20 and (current_price - high_20) <= 0.50 * atr:
            if self.require_ema200 and ema200 is not None and not pd.isna(ema200):
                if float(last_closed["close"]) < float(ema200):
                    return None
            sl = current_price - (self.sl_atr_mult * atr)
            risk = current_price - sl
            if risk > 0:
                return BreakoutSignal(
                    timestamp=pd.Timestamp.now(tz="UTC"),
                    symbol=symbol,
                    direction="LONG",
                    entry_price=float(current_price),
                    initial_sl=float(sl),
                    atr=atr,
                    risk_distance=float(risk)
                )

        elif current_price < low_20 and (low_20 - current_price) <= 0.50 * atr:
            if self.require_ema200 and ema200 is not None and not pd.isna(ema200):
                if float(last_closed["close"]) > float(ema200):
                    return None
            sl = current_price + (self.sl_atr_mult * atr)
            risk = sl - current_price
            if risk > 0:
                return BreakoutSignal(
                    timestamp=pd.Timestamp.now(tz="UTC"),
                    symbol=symbol,
                    direction="SHORT",
                    entry_price=float(current_price),
                    initial_sl=float(sl),
                    atr=atr,
                    risk_distance=float(risk)
                )

        return None
