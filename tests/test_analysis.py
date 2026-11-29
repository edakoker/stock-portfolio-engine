"""AC3, AC5, AC6, AC7: calculations, checked against independent re-calculations."""
import math
import statistics

import pytest

from analysis import (
    TRADING_DAYS, allocate_dollars, compare, compute_stats, equal_weight,
    portfolio_return, simulate_decline,
)
from models import PROFILES
from strategies import get_strategy

AMOUNTS = [1.0, 250.50, 10000.0, 123456.78, 1_000_000_000.0]


def cents(value):
    return int(round(value * 100))


def test_trading_days_constant():
    assert TRADING_DAYS == 252


def test_return_and_volatility_match_an_independent_calculation(prices, stats):
    """AC5: plain-Python re-calculation for all 20 stocks (no pandas)."""
    assert len(stats) == 20
    for s in stats:
        series = [float(x) for x in prices[s.ticker]]
        expected_return = (series[-1] - series[0]) / series[0]
        daily = [series[i] / series[i - 1] - 1 for i in range(1, len(series))]
        expected_volatility = statistics.stdev(daily) * math.sqrt(252)
        assert s.historical_return == pytest.approx(expected_return, abs=1e-12)
        assert s.volatility == pytest.approx(expected_volatility, rel=1e-9)


def test_compute_stats_needs_enough_rows(prices, meta):
    with pytest.raises(ValueError):
        compute_stats(prices.iloc[:2], meta)


def test_allocate_dollars_hand_calculated_examples():
    assert allocate_dollars(10000, [0.35, 0.25, 0.20, 0.20]) == [3500.0, 2500.0, 2000.0, 2000.0]
    # 100.01 does not split evenly: the extra cent goes to the largest position.
    assert allocate_dollars(100.01, [0.35, 0.25, 0.20, 0.20]) == [35.01, 25.0, 20.0, 20.0]


@pytest.mark.parametrize("amount", AMOUNTS + [0.01, 99.99, 1234.57])
@pytest.mark.parametrize("weights", [
    (0.30, 0.30, 0.20, 0.20),
    (0.35, 0.25, 0.20, 0.20),
    (0.40, 0.30, 0.20, 0.10),
    (0.25, 0.25, 0.25, 0.25),
])
def test_allocated_dollars_add_up_to_the_amount_exactly(amount, weights):
    """AC3: dollar total = amount, to the cent."""
    dollars = allocate_dollars(amount, weights)
    assert sum(cents(d) for d in dollars) == cents(amount)


@pytest.mark.parametrize("profile", PROFILES)
def test_portfolio_return_is_the_weighted_sum_of_stock_returns(stats, profile):
    """AC5: portfolio return = sum(weight x stock return); final value = amount x (1 + return)."""
    by_ticker = {s.ticker: s for s in stats}
    p = get_strategy(profile).select(stats, 10000)
    manual = sum(a.weight * by_ticker[a.ticker].historical_return for a in p.allocations)
    assert p.portfolio_return == pytest.approx(manual, abs=1e-12)
    assert portfolio_return(p.allocations, stats) == pytest.approx(manual, abs=1e-12)
    assert p.final_value == pytest.approx(round(10000 * (1 + manual), 2), abs=0.005)


@pytest.mark.parametrize("profile", PROFILES)
def test_equal_weight_portfolio_uses_the_same_stocks_at_25_percent(stats, profile):
    """AC6: the comparison portfolio."""
    by_ticker = {s.ticker: s for s in stats}
    p = get_strategy(profile).select(stats, 10000)
    chosen = [by_ticker[a.ticker] for a in p.allocations]
    equal = equal_weight(chosen, 10000)
    assert [a.ticker for a in equal.allocations] == [a.ticker for a in p.allocations]
    assert all(a.weight == pytest.approx(0.25) for a in equal.allocations)
    assert all(a.amount_usd == 2500.0 for a in equal.allocations)
    mean_return = sum(s.historical_return for s in chosen) / 4
    assert equal.portfolio_return == pytest.approx(mean_return, abs=1e-12)


@pytest.mark.parametrize("profile", PROFILES)
def test_comparison_reports_return_and_final_value_of_both_portfolios(stats, profile):
    """AC6: the comparison is consistent with the two portfolios."""
    by_ticker = {s.ticker: s for s in stats}
    p = get_strategy(profile).select(stats, 10000)
    equal = equal_weight([by_ticker[a.ticker] for a in p.allocations], 10000)
    c = compare(p, equal)
    assert c.portfolio_return == p.portfolio_return
    assert c.equal_return == equal.portfolio_return
    assert c.portfolio_final_value == p.final_value
    assert c.equal_final_value == equal.final_value
    assert c.return_difference == pytest.approx(p.portfolio_return - equal.portfolio_return)
    assert c.value_difference == pytest.approx(p.final_value - equal.final_value, abs=0.005)
    expected = ("suggested" if c.value_difference > 0
                else "equal-weight" if c.value_difference < 0 else "tie")
    assert c.better == expected


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("amount", AMOUNTS)
def test_ten_percent_decline_is_always_ten_percent_of_the_amount(stats, profile, amount):
    """AC7: loss = 10% x amount, remaining = 90% x amount, for every profile."""
    p = get_strategy(profile).select(stats, amount)
    s = simulate_decline(p, 10.0)
    assert s.decline_pct == 10.0
    assert s.loss == pytest.approx(amount * 0.10, abs=0.01)
    assert s.remaining_value == pytest.approx(amount * 0.90, abs=0.01)
    assert s.loss + s.remaining_value == pytest.approx(amount, abs=0.01)