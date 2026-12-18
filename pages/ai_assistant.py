import os
import pandas as pd
import streamlit as st
from google import genai
from google.genai import types
from strategies import STRATEGY_REGISTRY
from engine import run_backtest

st.set_page_config(page_title="AI Backtest Assistant", layout="wide")
st.title("AI Backtest Assistant")
st.caption("Ask in plain English—e.g. *'Give me backtesting for 15min and 1hr for HDFCBANK from 2024-01-01 to 2025-01-01 using 300 MA'*")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
VALID_TIMEFRAMES = ["1min", "5min", "15min", "1hr", "daily"]


def _find_stock_file(stock: str, timeframe: str) -> str | None:
    tf_dir = os.path.join(DATA_DIR, timeframe)
    if not os.path.exists(tf_dir):
        return None
    stock_upper = stock.strip().upper().replace("-EQ", "")
    for fname in sorted(os.listdir(tf_dir)):
        if fname.upper().startswith(stock_upper):
            return os.path.join(tf_dir, fname)
    return None


def _load_df(file_path: str) -> pd.DataFrame:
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


def run_strategy_backtest(
    stock: str,
    timeframe: str = "daily",
    strategy: str = "300 MA",
    start_date: str = "",
    end_date: str = "",
    initial_capital: float = 100000.0,
    fixed_qty: int = 0,
) -> dict:
    """
    Run a backtest on a Nifty 50 stock using the local backtesting engine.

    Args:
        stock: Stock symbol, e.g. 'HDFCBANK', 'RELIANCE', 'ADANIENT', 'SBIN'.
        timeframe: One of '1min', '5min', '15min', '1hr', 'daily'.
        strategy: Strategy name, e.g. '300 MA' or '50 MA'.
        start_date: Optional start date (YYYY-MM-DD). Leave empty for earliest available.
        end_date: Optional end date (YYYY-MM-DD). Leave empty for latest available.
        initial_capital: Starting capital in INR (default 100000).
        fixed_qty: Fixed share quantity per trade (0 = auto max using capital).
    """
    if timeframe not in VALID_TIMEFRAMES:
        return {"error": f"Invalid timeframe '{timeframe}'. Choose from {VALID_TIMEFRAMES}."}
    if strategy not in STRATEGY_REGISTRY:
        return {"error": f"Unknown strategy '{strategy}'. Available: {list(STRATEGY_REGISTRY.keys())}."}

    file_path = _find_stock_file(stock, timeframe)
    if not file_path:
        return {"error": f"Stock '{stock}' not found in '{timeframe}' data."}

    df = _load_df(file_path)
    strat = STRATEGY_REGISTRY[strategy]()
    df_sig = strat.generate_signals(df)

    s_date = start_date if start_date else str(df_sig.index.min().date())
    e_date = end_date if end_date else str(df_sig.index.max().date())
    df_sig = df_sig.loc[s_date:e_date]

    if df_sig.empty:
        return {"error": f"No data for {stock} ({timeframe}) between {s_date} and {e_date}."}

    res = run_backtest(df_sig, initial_capital=float(initial_capital), fixed_qty=int(fixed_qty))
    return {
        "stock": stock.upper(),
        "timeframe": timeframe,
        "strategy": strategy,
        "date_range": f"{s_date} to {e_date}",
        "bars": len(df_sig),
        **res["metrics"],
    }


def run_all_stocks_backtest(
    timeframe: str = "daily",
    strategy: str = "300 MA",
    start_date: str = "",
    end_date: str = "",
    initial_capital: float = 100000.0,
    fixed_qty: int = 0,
) -> list[dict]:
    """
    Run a backtest across ALL available stocks in a single call.
    Use this whenever the user asks for results across 'all stocks' or multiple stocks.
    """
    tf_dir = os.path.join(DATA_DIR, timeframe)
    if not os.path.exists(tf_dir):
        return [{"error": f"Timeframe '{timeframe}' not found."}]
    results = []
    for fname in sorted(os.listdir(tf_dir)):
        stock_name = fname.split("_")[0].replace("-EQ.parquet", "")
        results.append(
            run_strategy_backtest(
                stock=stock_name,
                timeframe=timeframe,
                strategy=strategy,
                start_date=start_date,
                end_date=end_date,
                initial_capital=initial_capital,
                fixed_qty=fixed_qty,
            )
        )
    return results


# Get API key from Streamlit Secrets or persistent session_state
if "gemini_api_key" not in st.session_state:
    try:
        st.session_state["gemini_api_key"] = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        st.session_state["gemini_api_key"] = ""

if not st.session_state["gemini_api_key"]:
    entered_key = st.sidebar.text_input("Gemini API Key", type="password", help="Saved for this session.")
    if entered_key:
        st.session_state["gemini_api_key"] = entered_key

api_key = st.session_state["gemini_api_key"]
if not api_key:
    st.info("Enter your **Gemini API Key** in the sidebar (or configure `GEMINI_API_KEY` in Streamlit Secrets) to start chatting.")
    st.stop()

if "ai_messages" not in st.session_state:
    st.session_state.ai_messages = []

for msg in st.session_state.ai_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask for a backtest (e.g., Compare 15min and 1hr for RELIANCE using 300 MA)"):
    st.session_state.ai_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Running backtest & generating response..."):
            client = genai.Client(api_key=api_key)
            system_instruction = (
                "You are a quantitative backtesting assistant for Nifty 50 stocks. "
                "Always use `run_all_stocks_backtest` when asked for all stocks, or `run_strategy_backtest` for specific stocks—never guess numbers. "
                f"Available strategies: {list(STRATEGY_REGISTRY.keys())}. "
                f"Available timeframes: {VALID_TIMEFRAMES}. "
                "Present results clearly in words and markdown tables."
            )
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        tools=[run_strategy_backtest, run_all_stocks_backtest],
                    ),
                )
                reply = response.text or "No response generated."
            except Exception as e:
                reply = f"API Error: {e}"
            st.markdown(reply)
            st.session_state.ai_messages.append({"role": "assistant", "content": reply})
