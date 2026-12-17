import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from strategies import STRATEGY_REGISTRY
from engine import run_backtest

st.set_page_config(page_title="Nifty 50 Backtest Portal", layout="wide")
st.title("Nifty 50 Backtesting & Strategy Portal")

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
TIMEFRAMES = ["1min", "5min", "15min", "1hr", "daily"]


@st.cache_data(show_spinner=False)
def load_data(file_path: str) -> pd.DataFrame:
    if file_path.endswith(".parquet"):
        return pd.read_parquet(file_path)
    if file_path.endswith(".xlsx"):
        df = pd.read_excel(file_path)
        df.columns = [c.strip().lower() for c in df.columns]
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
            df = df.drop_duplicates(subset=["date"]).sort_values("date").set_index("date")
        return df
    return pd.read_csv(file_path)


@st.cache_data(show_spinner=False)
def execute_backtest(file_path: str, strat_name: str, initial_capital: float, fixed_qty: int, start_date: str, end_date: str):
    df = load_data(file_path)
    strat = STRATEGY_REGISTRY[strat_name]()
    df_sig = strat.generate_signals(df)
    df_sig = df_sig.loc[start_date:end_date]
    res = run_backtest(df_sig, initial_capital=initial_capital, fixed_qty=fixed_qty)
    return df_sig, res


# Sidebar Controls
tf = st.sidebar.selectbox("Timeframe", TIMEFRAMES, index=4)
tf_dir = os.path.join(DATA_DIR, tf)

available_files = sorted(os.listdir(tf_dir)) if os.path.exists(tf_dir) else []
if not available_files:
    st.warning(f"No data files found in `data/{tf}/`.")
    st.stop()

selected_file = st.sidebar.selectbox("Stock", available_files)
file_path = os.path.join(tf_dir, selected_file)

if not STRATEGY_REGISTRY:
    st.info("No strategies registered yet. Add a strategy in `strategies/` to run backtests.")
    st.stop()

strat_name = st.sidebar.selectbox("Strategy", list(STRATEGY_REGISTRY.keys()))
initial_capital = st.sidebar.number_input("Initial Capital (₹)", min_value=1000.0, value=100000.0, step=10000.0)
fixed_qty = st.sidebar.number_input("Quantity (0 = Auto Max)", min_value=0, value=0, step=1)

df_raw = load_data(file_path)
min_date = df_raw.index.min().date()
max_date = df_raw.index.max().date()
default_start = max(min_date, (df_raw.index.max() - pd.Timedelta(days=30)).date()) if tf in ["1min", "5min"] else min_date
date_range = st.sidebar.date_input("Backtest Date Range", value=(default_start, max_date), min_value=min_date, max_value=max_date)

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_d, end_d = str(date_range[0]), str(date_range[1])
else:
    start_d, end_d = str(min_date), str(max_date)

with st.spinner("Running backtest..."):
    df_sig, res = execute_backtest(file_path, strat_name, float(initial_capital), int(fixed_qty), start_d, end_d)

st.subheader(f"{selected_file} ({tf}) — {len(df_sig):,} bars")

m = res["metrics"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Final Capital", f"₹{m['final_capital']:,.2f}")
c2.metric("Total Return", f"{m['total_return_pct']}%")
c3.metric("Max Drawdown", f"{m['max_drawdown_pct']}%")
c4.metric("Win Rate", f"{m['win_rate_pct']}%")

c5, c6, c7 = st.columns(3)
c5.metric("Total Trades", m["total_trades"])
c6.metric("Winning Trades", m["winning_trades"])
c7.metric("Losing Trades", m["losing_trades"])

plot_df = df_sig
start_ts = plot_df.index.min() if not plot_df.empty else df_sig.index.min()
end_ts = plot_df.index.max() if not plot_df.empty else df_sig.index.max()

fig_candle = go.Figure(
    data=[
        go.Candlestick(
            x=plot_df.index,
            open=plot_df["open"],
            high=plot_df["high"],
            low=plot_df["low"],
            close=plot_df["close"],
            name="Price",
        )
    ]
)

if "ma_300" in plot_df.columns:
    fig_candle.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["ma_300"],
            mode="lines",
            line=dict(color="orange", width=1.5),
            name="300 MA",
        )
    )
if "ma_50" in plot_df.columns:
    fig_candle.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["ma_50"],
            mode="lines",
            line=dict(color="cyan", width=1.5),
            name="50 MA",
        )
    )

if not res["trades"].empty:
    trades_df = res["trades"]
    buys = trades_df[(trades_df["entry_time"] >= start_ts) & (trades_df["entry_time"] <= end_ts)]
    sells = trades_df[(trades_df["exit_time"] >= start_ts) & (trades_df["exit_time"] <= end_ts)]

    if not buys.empty:
        fig_candle.add_trace(
            go.Scatter(
                x=buys["entry_time"],
                y=buys["entry_price"],
                mode="markers",
                marker=dict(symbol="triangle-up", size=12, color="green"),
                name="Buy",
            )
        )
    if not sells.empty:
        fig_candle.add_trace(
            go.Scatter(
                x=sells["exit_time"],
                y=sells["exit_price"],
                mode="markers",
                marker=dict(symbol="triangle-down", size=12, color="red"),
                name="Sell",
            )
        )

fig_candle.update_layout(
    xaxis_rangeslider_visible=False,
    height=500,
    title=f"{selected_file} — Last {len(plot_df)} Candles & Buy/Sell Signals",
)
st.plotly_chart(fig_candle, width="stretch")

fig_eq = go.Figure(
    go.Scatter(x=res["equity_curve"].index, y=res["equity_curve"]["equity"], name="Equity")
)
fig_eq.update_layout(title="Equity Curve", height=350)
st.plotly_chart(fig_eq, width="stretch")

st.subheader("Trade Log")
st.dataframe(res["trades"], width="stretch")
