import pandas as pd
import numpy as np


def run_backtest(
    df: pd.DataFrame,
    initial_capital: float = 100_000.0,
    commission_pct: float = 0.0003,
    fixed_qty: int = 0,
) -> dict:
    """
    Simple long-only backtest engine with no lookahead bias:
    Signals on bar t close execute at bar t+1 open.
    """
    data = df.copy()
    if "signal" not in data.columns:
        raise ValueError("DataFrame must contain a 'signal' column.")

    # Shift signal by 1 bar so bar t signal executes on bar t+1 open
    data["exec_signal"] = data["signal"].shift(1).fillna(0).astype(int)

    capital = initial_capital
    position = 0
    entry_price = 0.0
    entry_time = None
    trades = []
    equity_curve = []

    for ts, row in data.iterrows():
        sig = row["exec_signal"]
        price = float(row["open"])

        if sig == 1 and position == 0:
            qty = fixed_qty if fixed_qty > 0 else int(capital // (price * (1 + commission_pct)))
            if qty > 0 and capital >= qty * price * (1 + commission_pct):
                cost = qty * price * (1 + commission_pct)
                capital -= cost
                position = qty
                entry_price = price
                entry_time = ts

        elif sig == -1 and position > 0:
            proceeds = position * price * (1 - commission_pct)
            pnl = proceeds - (position * entry_price * (1 + commission_pct))
            capital += proceeds
            trades.append(
                {
                    "entry_time": entry_time,
                    "exit_time": ts,
                    "entry_price": entry_price,
                    "exit_price": price,
                    "qty": position,
                    "pnl": round(pnl, 2),
                    "return_pct": round((price / entry_price - 1) * 100, 2),
                }
            )
            position = 0
            entry_price = 0.0
            entry_time = None

        mark_to_market = capital + position * float(row["close"])
        equity_curve.append({"timestamp": ts, "equity": mark_to_market})

    equity_df = pd.DataFrame(equity_curve).set_index("timestamp")
    trades_df = pd.DataFrame(trades)

    total_return_pct = ((equity_df["equity"].iloc[-1] / initial_capital) - 1) * 100 if len(equity_df) else 0.0
    rolling_max = equity_df["equity"].cummax()
    max_drawdown_pct = (((equity_df["equity"] / rolling_max) - 1).min() * 100) if len(equity_df) else 0.0
    win_rate_pct = ((trades_df["pnl"] > 0).mean() * 100) if len(trades_df) else 0.0
    winning_trades = int((trades_df["pnl"] > 0).sum()) if len(trades_df) else 0
    losing_trades = int((trades_df["pnl"] <= 0).sum()) if len(trades_df) else 0

    return {
        "equity_curve": equity_df,
        "trades": trades_df,
        "metrics": {
            "final_capital": round(float(equity_df["equity"].iloc[-1]), 2) if len(equity_df) else initial_capital,
            "total_return_pct": round(float(total_return_pct), 2),
            "max_drawdown_pct": round(float(max_drawdown_pct), 2),
            "total_trades": len(trades_df),
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate_pct": round(float(win_rate_pct), 2),
        },
    }

