"""Logic layer: calculations.

Definitions (from the assignment):
  Historical return = (Final adjusted close - Initial adjusted close) / Initial adjusted close
Definitions used by this project:
  Daily return = price_t / price_(t-1) - 1
  Volatility   = sample standard deviation (ddof=1) of daily returns x sqrt(252)
"""
import math
from typing import List, Sequence

import pandas as pd

from models import StockMeta, StockStats

TRADING_DAYS = 252


def compute_stats(prices: pd.DataFrame, meta: Sequence[StockMeta]) -> List[StockStats]:
    """Historical return and annualized volatility for every stock."""
    if len(prices) < 3:
        raise ValueError("At least 3 price rows are needed to compute volatility.")
    daily = (prices / prices.shift(1) - 1).iloc[1:]
    stats = []
    for m in meta:
        series = prices[m.ticker]
        first, last = float(series.iloc[0]), float(series.iloc[-1])
        historical_return = (last - first) / first
        volatility = float(daily[m.ticker].std(ddof=1)) * math.sqrt(TRADING_DAYS)
        stats.append(StockStats(m.ticker, m.name, m.sector, historical_return, volatility))
    return stats