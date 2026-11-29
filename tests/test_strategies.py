"""AC1, AC2, AC3, AC8 and the end-to-end flow (integration test with the real data)."""
import subprocess
import sys
from pathlib import Path

import pytest

from analysis import compare, equal_weight, simulate_decline
from models import PROFILES
from strategies import (
    BalancedStrategy, ConservativeStrategy, GrowthStrategy, Strategy, get_strategy,
)
from validator import validate_input

AMOUNTS = [1.0, 250.50, 10000.0, 123456.78, 1_000_000_000.0]
ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("amount", AMOUNTS)
class TestEverySuggestionKeepsTheInvariants:
    def test_exactly_four_different_stocks(self, stats, profile, amount):  # AC1
        p = get_strategy(profile).select(stats, amount)
        tickers = [a.ticker for a in p.allocations]
        assert len(tickers) == 4
        assert len(set(tickers)) == 4

    def test_at_least_three_sectors(self, stats, profile, amount):  # AC2
        p = get_strategy(profile).select(stats, amount)
        assert len({a.sector for a in p.allocations}) >= 3

    def test_weights_are_100_percent_and_dollars_equal_the_amount(self, stats, profile, amount):  # AC3
        p = get_strategy(profile).select(stats, amount)
        assert sum(a.weight for a in p.allocations) == pytest.approx(1.0, abs=1e-12)
        assert sum(int(round(a.amount_usd * 100)) for a in p.allocations) == int(round(amount * 100))

    def test_every_stock_has_an_explanation_and_there_is_a_summary(self, stats, profile, amount):  # AC8
        p = get_strategy(profile).select(stats, amount)
        assert p.profile == profile
        assert p.amount == amount
        assert p.summary.strip()
        assert all(a.reason.strip() for a in p.allocations)


@pytest.mark.parametrize("profile", PROFILES)
def test_weights_follow_the_profile_and_go_from_best_to_lowest_score(stats, profile):
    strategy = get_strategy(profile)
    p = strategy.select(stats, 10000)
    assert tuple(a.weight for a in p.allocations) == strategy.position_weights
    weights = [a.weight for a in p.allocations]
    assert weights == sorted(weights, reverse=True)


def test_selection_is_deterministic(stats):
    for profile in PROFILES:
        first = get_strategy(profile).select(stats, 10000)
        second = get_strategy(profile).select(stats, 10000)
        assert first == second


def test_conservative_has_lower_average_volatility_than_growth(stats):
    """AC8 (hypothesis from the plan, confirmed on the real data)."""
    by_ticker = {s.ticker: s for s in stats}

    def average_volatility(profile):
        p = get_strategy(profile).select(stats, 10000)
        return sum(by_ticker[a.ticker].volatility for a in p.allocations) / 4

    assert average_volatility("Conservative") < average_volatility("Growth")


def test_the_three_profiles_suggest_different_portfolios(stats):
    mixes = {
        profile: tuple(a.ticker for a in get_strategy(profile).select(stats, 10000).allocations)
        for profile in PROFILES
    }
    assert len(set(mixes.values())) == 3


def test_strategy_pattern_one_class_per_profile():
    classes = {
        "Conservative": ConservativeStrategy,
        "Balanced": BalancedStrategy,
        "Growth": GrowthStrategy,
    }
    for profile, cls in classes.items():
        strategy = get_strategy(profile)
        assert isinstance(strategy, cls)
        assert isinstance(strategy, Strategy)
        assert strategy.name == profile
    with pytest.raises(TypeError):
        Strategy()  # the interface itself cannot be used


def test_unknown_profile_is_rejected():
    with pytest.raises(ValueError):
        get_strategy("Aggressive")


def test_selection_needs_four_stocks_and_three_sectors(stats):
    strategy = get_strategy("Balanced")
    with pytest.raises(ValueError):
        strategy.select(stats[:3], 1000)
    two_sectors = sorted({s.sector for s in stats})[:2]
    with pytest.raises(ValueError):
        strategy.select([s for s in stats if s.sector in two_sectors], 1000)


def test_full_flow_from_typed_input_to_scenario(stats):
    """Integration: validator -> strategy -> equal-weight -> comparison -> scenario."""
    amount, profile = validate_input("$10,000", "balanced")
    portfolio = get_strategy(profile).select(stats, amount)
    by_ticker = {s.ticker: s for s in stats}
    equal = equal_weight([by_ticker[a.ticker] for a in portfolio.allocations], amount)
    comparison = compare(portfolio, equal)
    scenario = simulate_decline(portfolio, 10.0)
    assert (amount, profile) == (10000.0, "Balanced")
    assert len(portfolio.allocations) == 4
    assert comparison.better in {"suggested", "equal-weight", "tie"}
    assert scenario.loss == pytest.approx(1000.0, abs=0.01)
    assert scenario.remaining_value == pytest.approx(9000.0, abs=0.01)


def test_the_logic_works_offline_without_yfinance():
    """AC8: the running app never needs the network. yfinance is only used by refresh_data.py."""
    code = (
        "import sys\n"
        "import data_loader, analysis, strategies, validator, models\n"
        "sys.exit(1 if 'yfinance' in sys.modules else 0)\n"
    )
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT)
    assert result.returncode == 0