import pandas as pd
from strategies.base import BaseStrategy


class Strategy300MA(BaseStrategy):
    """300-Period Moving Average Breakout Strategy."""

    name = "300 MA"
    description = (
        "Break above 300 MA -> wait for bullish candle -> Buy on break of its high, "
        "SL at its low, exit on 300 MA retest."
    )

    def __init__(self, period: int = 300):
        self.period = period

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        data = df.copy()
        data["ma_300"] = data["close"].rolling(window=self.period).mean()
        data["ma_50"] = data["close"].rolling(window=50).mean()

        signals = [0] * len(data)
        in_position = False
        broke_above = False
        conf_high = None
        conf_low = None

        opens = data["open"].values
        highs = data["high"].values
        lows = data["low"].values
        closes = data["close"].values
        mas = data["ma_300"].values

        for i in range(1, len(data)):
            ma = mas[i]
            prev_ma = mas[i - 1]
            if pd.isna(ma) or pd.isna(prev_ma):
                continue

            if not in_position:
                # 1. Check breakout above 300 MA
                if not broke_above:
                    if closes[i - 1] <= prev_ma and closes[i] > ma:
                        broke_above = True
                        conf_high = None
                        conf_low = None
                        # If breakout candle itself is bullish, it can serve as confirmation
                        if closes[i] > opens[i]:
                            conf_high = highs[i]
                            conf_low = lows[i]
                else:
                    # Reset if price falls back below 300 MA before entry
                    if closes[i] < ma:
                        broke_above = False
                        conf_high = None
                        conf_low = None
                        continue

                    # 2. Wait for bullish confirmation candle if not yet set
                    if conf_high is None:
                        if closes[i] > opens[i]:
                            conf_high = highs[i]
                            conf_low = lows[i]
                    else:
                        # 3. Buy entry when price breaks above confirmation candle high
                        if highs[i] > conf_high:
                            signals[i] = 1
                            in_position = True
                            broke_above = False
            else:
                # Exit on Stop Loss (confirmation candle low) OR 300 MA retest
                if lows[i] <= conf_low or lows[i] <= ma:
                    signals[i] = -1
                    in_position = False
                    conf_high = None
                    conf_low = None

        data["signal"] = signals
        return data


class Strategy50MA(Strategy300MA):
    """50-Period Moving Average Breakout Strategy."""

    name = "50 MA"
    description = (
        "Break above 50 MA -> wait for bullish candle -> Buy on break of its high, "
        "SL at its low, exit on 50 MA retest."
    )

    def __init__(self):
        super().__init__(period=50)

