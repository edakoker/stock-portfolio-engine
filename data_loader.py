"""Data layer: reads the CSV snapshot created by refresh_data.py.

The application never calls Yahoo Finance while it is running. It only reads
data/prices_snapshot.csv and data/stocks_meta.csv.
"""
import os
from pathlib import Path
from typing import List, Optional, Tuple

import pandas as pd

from models import StockMeta

DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"
PRICES_FILE = "prices_snapshot.csv"
META_FILE = "stocks_meta.csv"
MIN_ROWS = 30     # at least this many trading days
MIN_STOCKS = 4    # we must be able to pick 4 stocks
MIN_SECTORS = 3   # we must be able to cover 3 sectors


class DataError(Exception):
    """Raised when the data files are missing or invalid."""


def _resolve_dir(data_dir: Optional[os.PathLike] = None) -> Path:
    if data_dir is not None:
        return Path(data_dir)
    env = os.environ.get("PORTFOLIO_DATA_DIR")
    return Path(env) if env else DEFAULT_DATA_DIR


def load_data(data_dir: Optional[os.PathLike] = None) -> Tuple[pd.DataFrame, List[StockMeta]]:
    """Return (prices, meta).

    prices: DataFrame, index = trading dates, one column per ticker, adjusted close.
    meta:   list of StockMeta in the order of stocks_meta.csv.
    Raises DataError with a clear message if anything is wrong.
    """
    folder = _resolve_dir(data_dir)
    prices_path = folder / PRICES_FILE
    meta_path = folder / META_FILE
    for path in (prices_path, meta_path):
        if not path.exists():
            raise DataError(
                "Data file not found: %s. Run `python refresh_data.py` once to download the data." % path
            )

    try:
        prices = pd.read_csv(prices_path, index_col=0, parse_dates=True)
        meta_df = pd.read_csv(meta_path)
    except Exception as exc:  # unreadable or malformed CSV
        raise DataError("Could not read the data files: %s" % exc)

    for column in ("ticker", "name", "sector"):
        if column not in meta_df.columns:
            raise DataError("stocks_meta.csv must contain the columns ticker, name, sector.")

    meta = [StockMeta(str(r.ticker), str(r.name), str(r.sector)) for r in meta_df.itertuples(index=False)]

    if set(prices.columns) != {m.ticker for m in meta}:
        raise DataError("The tickers in prices_snapshot.csv and stocks_meta.csv do not match.")
    if prices.isna().any().any():
        raise DataError("prices_snapshot.csv contains missing values.")
    if (prices <= 0).any().any():
        raise DataError("prices_snapshot.csv contains non-positive prices.")
    if len(prices) < MIN_ROWS:
        raise DataError("prices_snapshot.csv has only %d rows; at least %d are needed." % (len(prices), MIN_ROWS))
    if len(meta) < MIN_STOCKS:
        raise DataError("At least %d stocks are needed." % MIN_STOCKS)
    if len({m.sector for m in meta}) < MIN_SECTORS:
        raise DataError("At least %d different sectors are needed." % MIN_SECTORS)

    prices = prices.sort_index()[[m.ticker for m in meta]]
    return prices, meta
