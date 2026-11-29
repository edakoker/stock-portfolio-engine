"""Logic layer: calculations.

Definitions (from the assignment):
  Historical return = (Final adjusted close - Initial adjusted close) / Initial adjusted close
  Portfolio return  = weighted sum of the individual stock returns
Definitions used by this project:
  Daily return = price_t / price_(t-1) - 1
  Volatility   = sample standard deviation (ddof=1) of daily returns x sqrt(252)
  Final value  = investment x (1 + portfolio return)
"""
import math
from typing import List, Sequence

import pandas as pd

from models import Allocation, Comparison, Portfolio, ScenarioResult, StockMeta, StockStats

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


def allocate_dollars(amount: float, weights: Sequence[float]) -> List[float]:
    """Split `amount` by `weights` in whole cents. The rounding difference is added
    to the largest position, so the dollars always add up exactly to `amount`."""
    total_cents = int(round(amount * 100))
    cents = [int(round(w * total_cents)) for w in weights]
    difference = total_cents - sum(cents)
    largest = max(range(len(weights)), key=lambda i: (weights[i], -i))
    cents[largest] += difference
    return [c / 100.0 for c in cents]


def portfolio_return(allocations: Sequence[Allocation], stats: Sequence[StockStats]) -> float:
    """Weighted sum of the individual stock returns."""
    by_ticker = {s.ticker: s for s in stats}
    return sum(a.weight * by_ticker[a.ticker].historical_return for a in allocations)


def build_portfolio(profile: str, amount: float, selected: Sequence[StockStats],
                    weights: Sequence[float], reasons: Sequence[str], summary: str) -> Portfolio:
    """Create a Portfolio from selected stocks, weights and explanations."""
    if len(selected) != len(weights) or len(selected) != len(reasons):
        raise ValueError("selected, weights and reasons must have the same length.")
    if abs(sum(weights) - 1.0) > 1e-9:
        raise ValueError("Weights must add up to 100%.")
    dollars = allocate_dollars(amount, weights)
    allocations = [
        Allocation(s.ticker, s.name, s.sector, w, d, r)
        for s, w, d, r in zip(selected, weights, dollars, reasons)
    ]
    p_return = portfolio_return(allocations, selected)
    return Portfolio(profile, amount, allocations, p_return, round(amount * (1 + p_return), 2), summary)


def equal_weight(selected_stats: Sequence[StockStats], amount: float) -> Portfolio:
    """The comparison portfolio: the same stocks, equal weights (25% each for 4 stocks)."""
    n = len(selected_stats)
    weights = [1.0 / n] * n
    pct = 100.0 / n
    reasons = ["Equal weight: %.0f%% of the investment in each selected stock." % pct] * n
    summary = "Equal-weight portfolio: the same %d stocks, %.0f%% each." % (n, pct)
    return build_portfolio("Equal-weight", amount, selected_stats, weights, reasons, summary)


def compare(portfolio: Portfolio, equal_portfolio: Portfolio) -> Comparison:
    """Compare the suggested portfolio with the equal-weight portfolio."""
    value_difference = round(portfolio.final_value - equal_portfolio.final_value, 2)
    if value_difference > 0:
        better = "suggested"
    elif value_difference < 0:
        better = "equal-weight"
    else:
        better = "tie"
    return Comparison(
        portfolio_return=portfolio.portfolio_return,
        equal_return=equal_portfolio.portfolio_return,
        portfolio_final_value=portfolio.final_value,
        equal_final_value=equal_portfolio.final_value,
        return_difference=portfolio.portfolio_return - equal_portfolio.portfolio_return,
        value_difference=value_difference,
        better=better,
    )


def simulate_decline(portfolio: Portfolio, pct: float = 10.0) -> ScenarioResult:
    """What if every selected stock falls by `pct` percent (applied to the amount invested)?

    Because the weights add up to 100%, the loss is always pct% of the investment,
    whichever portfolio is chosen."""
    loss = round(sum(a.amount_usd * pct / 100.0 for a in portfolio.allocations), 2)
    return ScenarioResult(pct, loss, round(portfolio.amount - loss, 2))