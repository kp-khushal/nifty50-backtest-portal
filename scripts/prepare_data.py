import os
import pandas as pd

KAGGLE_CACHE_DIR = r"C:\Users\KhushalPatil\.cache\kagglehub\datasets\shreyashautomation\nifty50-1min-data\versions\1"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

TOP_10_STOCKS = [
    "HDFCBANK-EQ",
    "ICICIBANK-EQ",
    "RELIANCE-EQ",
    "BHARTIARTL-EQ",
    "LT-EQ",
    "SBIN-EQ",
    "BAJFINANCE-EQ",
    "INFY-EQ",
    "BEL-EQ",
    "AXISBANK-EQ",
]

HIGH_VOLATILITY_STOCKS = [
    "ADANIENT-EQ",
    "ADANIPORTS-EQ",
    "BAJFINANCE-EQ",
    "ETERNAL-EQ",
    "HINDALCO-EQ",
    "TRENT-EQ",
    "TATASTEEL-EQ",
]

ALL_STOCKS = sorted(set(TOP_10_STOCKS + HIGH_VOLATILITY_STOCKS))

TIMEFRAMES = {
    "5min": "5min",
    "15min": "15min",
    "1hr": "60min",
}


def resample_ohlcv(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Resample 1-min OHLCV data to higher timeframe aligned to NSE 09:15 IST."""
    resampled = (
        df.resample(rule, origin="start_day", offset="15min", label="left", closed="left")
        .agg(
            {
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum",
            }
        )
        .dropna(subset=["open", "close"])
    )
    return resampled


def main():
    os.makedirs(os.path.join(DATA_DIR, "1min"), exist_ok=True)
    for tf in TIMEFRAMES:
        os.makedirs(os.path.join(DATA_DIR, tf), exist_ok=True)
    os.makedirs(os.path.join(DATA_DIR, "daily"), exist_ok=True)

    for symbol in ALL_STOCKS:
        src_file = os.path.join(KAGGLE_CACHE_DIR, f"{symbol}_1min.csv")
        if not os.path.exists(src_file):
            print(f"[SKIP] Missing: {src_file}")
            continue

        df = pd.read_csv(src_file, usecols=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.drop_duplicates(subset=["timestamp"]).sort_values("timestamp").set_index("timestamp")

        # Save 1min
        df.to_parquet(os.path.join(DATA_DIR, "1min", f"{symbol}.parquet"))

        # Resample & save 5min, 15min, 1hr
        for tf, rule in TIMEFRAMES.items():
            df_tf = resample_ohlcv(df, rule)
            df_tf.to_parquet(os.path.join(DATA_DIR, tf, f"{symbol}.parquet"))

        print(f"[OK] {symbol}: 1min={len(df)} rows | from={df.index.min().date()} to={df.index.max().date()}")

    print("\nAll 16 stocks processed. Daily folder ready at:", os.path.join(DATA_DIR, "daily"))


if __name__ == "__main__":
    main()

