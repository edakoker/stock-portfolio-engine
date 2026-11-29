"""Shared data structures (the "contract" between all modules).

All percentages and returns are stored as fractions: 0.12 means 12%.
"""
from dataclasses import dataclass
from typing import List

# The three risk profiles the user can choose from.
PROFILES = ("Conservative", "Balanced", "Growth")


@dataclass(frozen=True)
class StockMeta:
    """Static information about a stock (from data/stocks_meta.csv)."""
    ticker: str
    name: str
    sector: str


@dataclass(frozen=True)
class StockStats:
    """Analysis result for one stock over the whole historical period."""
    ticker: str
    name: str
    sector: str
    historical_return: float  # (final - initial) / initial
    volatility: float         # annualized std of daily returns


@dataclass(frozen=True)
class Allocation:
    """One position of a suggested portfolio."""
    ticker: str
    name: str
    sector: str
    weight: float      # fraction of the investment, e.g. 0.30
    amount_usd: float  # dollars invested in this stock
    reason: str        # why this stock was selected


@dataclass(frozen=True)
class Portfolio:
    """A portfolio (suggested or equal-weight)."""
    profile: str
    amount: float
    allocations: List[Allocation]
    portfolio_return: float  # weighted sum of the stock returns
    final_value: float       # amount * (1 + portfolio_return)
    summary: str             # how the risk profile shaped the suggestion


@dataclass(frozen=True)
class Comparison:
    """Suggested portfolio versus equal-weight portfolio (same 4 stocks)."""
    portfolio_return: float
    equal_return: float
    portfolio_final_value: float
    equal_final_value: float
    return_difference: float  # suggested - equal
    value_difference: float   # suggested - equal
    better: str               # "suggested", "equal-weight" or "tie"


@dataclass(frozen=True)
class ScenarioResult:
    """Hypothetical scenario: every selected stock falls by decline_pct percent."""
    decline_pct: float
    loss: float
    remaining_value: float
