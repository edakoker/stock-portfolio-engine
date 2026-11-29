"""Data layer: the real CSV snapshot is complete and consistent."""
from collections import Counter

import pytest

from data_loader import DataError, load_data


def test_twenty_stocks_in_five_sectors_four_each(meta):
    assert len(meta) == 20
    counts = Counter(m.sector for m in meta)
    assert len(counts) == 5
    assert set(counts.values()) == {4}


def test_prices_cover_about_one_year_without_gaps(prices, meta):
    assert len(prices) >= 240
    assert list(prices.columns) == [m.ticker for m in meta]
    assert not prices.isna().any().any()
    assert (prices > 0).all().all()
    assert prices.index.is_monotonic_increasing


def test_missing_data_folder_gives_clear_error(tmp_path):
    with pytest.raises(DataError) as exc:
        load_data(tmp_path)
    assert "refresh_data.py" in str(exc.value)