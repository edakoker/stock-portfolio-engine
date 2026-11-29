"""Logic layer: portfolio-suggestion strategies (Strategy design pattern).

Every risk profile is a separate class with the same interface. They differ in
(1) how a stock is scored from its return and volatility, and
(2) how the money is split between the four selected stocks.

Common selection rule (in the base class): take the best-scoring stock of each
of the three best sectors, plus the best-scoring remaining stock. This always
gives four stocks from at least three sectors.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Sequence, Tuple

import numpy as np

from analysis import build_portfolio
from models import PROFILES, Portfolio, StockStats

PORTFOLIO_SIZE = 4
MIN_SECTORS = 3


def _zscores(values: Sequence[float]) -> List[float]:
    """Standardize values (mean 0, std 1). All zeros if every value is equal."""
    arr = np.asarray(values, dtype=float)
    std = arr.std()
    if std == 0:
        return [0.0] * len(arr)
    return list((arr - arr.mean()) / std)


class Strategy(ABC):
    """Interface of all risk-profile strategies."""

    name = ""
    focus = ""            # one sentence: what this profile cares about
    score_formula = ""    # human-readable score, used in the explanation
    position_weights = () # money split from the best to the 4th stock

    @abstractmethod
    def score(self, z_return: float, z_volatility: float) -> float:
        """Score of one stock from its standardized return and volatility."""

    def select(self, stats: Sequence[StockStats], amount: float) -> Portfolio:
        """Select four stocks and build the portfolio with explanations."""
        stats = list(stats)
        if len(stats) < PORTFOLIO_SIZE:
            raise ValueError("At least %d stocks are needed." % PORTFOLIO_SIZE)
        if len({s.sector for s in stats}) < MIN_SECTORS:
            raise ValueError("At least %d sectors are needed." % MIN_SECTORS)

        z_ret = _zscores([s.historical_return for s in stats])
        z_vol = _zscores([s.volatility for s in stats])
        scored = [(self.score(zr, zv), s) for zr, zv, s in zip(z_ret, z_vol, stats)]
        scored.sort(key=lambda item: (-item[0], item[1].ticker))

        # Best stock of every sector (scored is sorted, so the first one seen is the best).
        best_by_sector: Dict[str, Tuple[float, StockStats]] = {}
        for score, stock in scored:
            best_by_sector.setdefault(stock.sector, (score, stock))
        sector_picks = sorted(best_by_sector.values(), key=lambda item: (-item[0], item[1].ticker))
        sector_picks = sector_picks[:MIN_SECTORS]

        picked_tickers = {stock.ticker for _, stock in sector_picks}
        fourth = next(item for item in scored if item[1].ticker not in picked_tickers)
        chosen = sector_picks + [fourth]
        chosen.sort(key=lambda item: (-item[0], item[1].ticker))

        n = len(stats)
        return_rank = {s.ticker: i + 1 for i, s in enumerate(sorted(stats, key=lambda x: (-x.historical_return, x.ticker)))}
        vol_rank = {s.ticker: i + 1 for i, s in enumerate(sorted(stats, key=lambda x: (x.volatility, x.ticker)))}

        reasons = []
        for _, stock in chosen:
            role = ("highest-scoring remaining stock"
                    if stock.ticker == fourth[1].ticker
                    else "highest-scoring stock in the %s sector" % stock.sector)
            reasons.append(
                "%s (%s), %s: %s. 1-year return %+.1f%% (rank %d of %d), "
                "annualized volatility %.1f%% (rank %d of %d, 1 = calmest)."
                % (stock.name, stock.ticker, stock.sector, role,
                   stock.historical_return * 100, return_rank[stock.ticker], n,
                   stock.volatility * 100, vol_rank[stock.ticker], n)
            )

        selected = [stock for _, stock in chosen]
        weights = list(self.position_weights)
        avg_vol_sel = float(np.mean([s.volatility for s in selected]))
        avg_vol_all = float(np.mean([s.volatility for s in stats]))
        avg_ret_sel = float(np.mean([s.historical_return for s in selected]))
        avg_ret_all = float(np.mean([s.historical_return for s in stats]))
        split = "/".join("%d" % round(w * 100) for w in weights)
        summary = (
            "The %s profile %s Score = %s (both measured against all %d stocks). "
            "The four stocks get %s%% of the money, from the highest to the lowest score, "
            "and cover %d sectors. Their average volatility is %.1f%% (all %d stocks: %.1f%%) "
            "and their average 1-year return is %+.1f%% (all stocks: %+.1f%%)."
            % (self.name, self.focus, self.score_formula, n, split,
               len({s.sector for s in selected}), avg_vol_sel * 100, n, avg_vol_all * 100,
               avg_ret_sel * 100, avg_ret_all * 100)
        )
        return build_portfolio(self.name, amount, selected, weights, reasons, summary)


class ConservativeStrategy(Strategy):
    name = "Conservative"
    focus = "puts stability first: it prefers stocks whose prices moved the least."
    score_formula = "0.7 x low volatility + 0.3 x return"
    position_weights = (0.30, 0.30, 0.20, 0.20)

    def score(self, z_return: float, z_volatility: float) -> float:
        return 0.7 * (-z_volatility) + 0.3 * z_return


class BalancedStrategy(Strategy):
    name = "Balanced"
    focus = "balances stability and return, with a slight preference for stability."
    score_formula = "0.6 x low volatility + 0.4 x return"
    position_weights = (0.35, 0.25, 0.20, 0.20)

    def score(self, z_return: float, z_volatility: float) -> float:
        return 0.6 * (-z_volatility) + 0.4 * z_return


class GrowthStrategy(Strategy):
    name = "Growth"
    focus = "goes for high past returns and accepts larger price swings."
    score_formula = "0.3 x low volatility + 0.7 x return"
    position_weights = (0.40, 0.30, 0.20, 0.10)

    def score(self, z_return: float, z_volatility: float) -> float:
        return 0.3 * (-z_volatility) + 0.7 * z_return


_REGISTRY: Dict[str, Strategy] = {
    s.name: s for s in (ConservativeStrategy(), BalancedStrategy(), GrowthStrategy())
}
assert tuple(_REGISTRY) == PROFILES


def get_strategy(profile: str) -> Strategy:
    """Return the strategy object for a risk profile name."""
    try:
        return _REGISTRY[profile]
    except KeyError:
        raise ValueError("Unknown risk profile: %r. Choose one of: %s." % (profile, ", ".join(PROFILES)))