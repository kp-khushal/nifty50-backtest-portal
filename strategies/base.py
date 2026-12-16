from abc import ABC, abstractmethod
import pandas as pd


class BaseStrategy(ABC):
    """Base class for all backtesting strategies."""

    name: str = "Base Strategy"
    description: str = ""

    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Given an OHLCV DataFrame, return a copy with at least a 'signal' column:
          1  = Buy / Long entry
         -1  = Sell / Exit
          0  = Hold
        """
        raise NotImplementedError

