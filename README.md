# Nifty 50 Backtesting & Strategy Portal

Backtesting framework and interactive web portal for Nifty 50 stocks across multiple timeframes (`1min`, `5min`, `15min`, `1hr`, and `daily` EOD).

## Stock Universe

### Top 10 Nifty 50 Stocks
- `HDFCBANK-EQ`
- `ICICIBANK-EQ`
- `RELIANCE-EQ`
- `BHARTIARTL-EQ`
- `LT-EQ`
- `SBIN-EQ`
- `BAJFINANCE-EQ`
- `INFY-EQ`
- `BEL-EQ`
- `AXISBANK-EQ`

### High Volatility Stocks
- `ADANIENT-EQ`
- `ADANIPORTS-EQ`
- `BAJFINANCE-EQ`
- `ETERNAL-EQ`
- `HINDALCO-EQ`
- `TRENT-EQ`
- `TATASTEEL-EQ`

## Project Structure

```text
├── app.py                  # Streamlit web portal (charts, metrics, trade log)
├── requirements.txt        # Dependencies for local & free cloud hosting
├── scripts/
│   └── prepare_data.py     # Extracts 1min data & resamples to 5min, 15min, 1hr
├── strategies/
│   ├── __init__.py         # Strategy registry (supports multiple strategies)
│   └── base.py             # Base strategy interface
├── engine/
│   ├── __init__.py
│   └── backtester.py       # Backtesting engine (no lookahead bias)
└── data/
    ├── 1min/               # 1-minute OHLCV (.parquet)
    ├── 5min/               # 5-minute OHLCV (.parquet)
    ├── 15min/              # 15-minute OHLCV (.parquet)
    ├── 1hr/                # 1-hour OHLCV (.parquet, aligned to 09:15 IST)
    └── daily/              # Daily EOD .xlsx files (e.g. HDFCBANK_Historical_01012021_to_16122026.xlsx)
```

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Free Hosting
Ready to deploy on **Streamlit Community Cloud**, **Render**, or **Hugging Face Spaces** directly from a GitHub repository using `app.py` and `requirements.txt`.

