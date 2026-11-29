"""Shared fixtures. All tests use the real data snapshot in data/."""
import pytest

from analysis import compute_stats
from data_loader import load_data


@pytest.fixture(scope="session")
def data():
    return load_data()


@pytest.fixture(scope="session")
def prices(data):
    return data[0]


@pytest.fixture(scope="session")
def meta(data):
    return data[1]


@pytest.fixture(scope="session")
def stats(prices, meta):
    return compute_stats(prices, meta)