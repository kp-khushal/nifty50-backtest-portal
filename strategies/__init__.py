from typing import Dict, Type
from strategies.base import BaseStrategy
from strategies.ma_300 import Strategy300MA, Strategy50MA

# Register strategies here as they are added (Strategy 1, Strategy 2, Strategy 3, ...)
STRATEGY_REGISTRY: Dict[str, Type[BaseStrategy]] = {
    "300 MA": Strategy300MA,
    "50 MA": Strategy50MA,
}
