"""Download the stock data ONCE and save it as CSV files (the "snapshot").

Run:   python refresh_data.py
Makes: data/prices_snapshot.csv   adjusted closing prices, one column per ticker
       data/stocks_meta.csv       ticker, company name, sector (from Yahoo Finance)
       data/DATA_INFO.md          source, period, cleaning steps (for the report)

The application itself never calls Yahoo Finance; it only reads these files.
Pipeline: fetch -> clean -> validate -> store.
"""
import datetime as dt
import sys
import time
from pathlib import Path

import pandas as pd
import yfinance as yf

# ---------------------------------------------------------------- settings
START = "2025-11-28"
END = "2026-11-28"          # yfinance treats the end date as exclusive -> last day 2026-11-27
PRICE_COLUMN = "Close"      # with auto_adjust=True this is already adjusted for splits and dividends
MAX_MISSING_FRACTION = 0.05  # a ticker with more missing days than this makes the script stop
MIN_ROWS = 200               # about one year of trading days
MIN_SECTORS = 3

# The planned 20 stocks (5 sectors x 4). Sector names are the labels Yahoo uses.
PLANNED = {
    "Technology": ["NVDA", "MSFT", "AAPL", "AVGO"],
    "Healthcare": ["LLY", "JNJ", "ABBV", "UNH"],
    "Financial Services": ["JPM", "V", "MA", "BRK-B"],
    "Consumer Defensive": ["WMT", "COST", "PG", "KO"],
    "Energy": ["XOM", "CVX", "COP", "SLB"],
}
TICKERS = [t for group in PLANNED.values() for t in group]
PLANNED_SECTOR = {t: s for s, group in PLANNED.items() for t in group}

# Yahoo's short names are sometimes odd; fix only the names we know are wrong.
NAME_OVERRIDES = {"BRK-B": "Berkshire Hathaway Inc. (Class B)"}

DATA_DIR = Path(__file__).resolve().parent / "data"


def fail(message):
    sys.exit("\nERROR: " + message)


# ---------------------------------------------------------------- 1. fetch
def fetch_prices():
    print("1/4 Downloading prices for %d tickers (%s to %s)..." % (len(TICKERS), START, END))
    raw = yf.download(TICKERS, start=START, end=END, auto_adjust=True, progress=False)
    if raw is None or raw.empty:
        fail("Yahoo Finance returned no price data. Check your internet connection "
             "and try again in a few minutes.")
    close = raw[PRICE_COLUMN].reindex(columns=TICKERS)
    index = pd.to_datetime(close.index)
    if index.tz is not None:
        index = index.tz_localize(None)
    close.index = index.normalize()
    return close


def fetch_meta():
    print("   Downloading company names and sectors (this can take a minute)...")
    rows = []
    for ticker in TICKERS:
        info = {}
        for attempt in range(3):
            try:
                info = yf.Ticker(ticker).info or {}
                if info.get("sector"):
                    break
            except Exception as exc:  # Yahoo sometimes answers with errors; retry
                print("   %s: attempt %d failed (%s)" % (ticker, attempt + 1, exc))
            time.sleep(2 * (attempt + 1))
        sector = info.get("sector")
        if not sector:
            fail("Yahoo did not return a sector for %s. Wait a few minutes and run the script again." % ticker)
        name = NAME_OVERRIDES.get(ticker) or info.get("shortName") or info.get("longName") or ticker
        rows.append({"ticker": ticker, "name": name, "sector": sector})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 2. clean
def clean_prices(close):
    print("2/4 Cleaning prices...")
    report = {"rows_downloaded": len(close)}

    missing = close.isna().mean()
    bad = [t for t in TICKERS if missing[t] > MAX_MISSING_FRACTION]
    if bad:
        fail("Too many missing prices for: %s. Run the script again later." % ", ".join(bad))

    close = close.dropna(how="all")
    report["empty_rows_removed"] = report["rows_downloaded"] - len(close)

    report["gaps_filled"] = int(close.isna().sum().sum())
    close = close.ffill()

    before = len(close)
    close = close.dropna()
    report["leading_rows_removed"] = before - len(close)

    close = close.sort_index().round(4)
    report["rows_final"] = len(close)
    return close, report


# ---------------------------------------------------------------- 3. validate
def validate(prices, meta):
    print("3/4 Validating...")
    problems = []
    if list(prices.columns) != TICKERS:
        problems.append("The price table does not contain exactly the 20 planned tickers.")
    if prices.isna().any().any():
        problems.append("There are still missing prices.")
    if (prices <= 0).any().any():
        problems.append("There are non-positive prices.")
    if len(prices) < MIN_ROWS:
        problems.append("Only %d trading days found; expected at least %d." % (len(prices), MIN_ROWS))
    if meta["sector"].nunique() < MIN_SECTORS:
        problems.append("Fewer than %d different sectors." % MIN_SECTORS)
    if problems:
        fail("Validation failed:\n - " + "\n - ".join(problems))

    differences = []
    for row in meta.itertuples(index=False):
        if row.sector != PLANNED_SECTOR[row.ticker]:
            differences.append("%s: planned %s, Yahoo says %s" % (row.ticker, PLANNED_SECTOR[row.ticker], row.sector))
    return differences


# ---------------------------------------------------------------- 4. store
def store(prices, meta, report, differences):
    print("4/4 Writing files to %s ..." % DATA_DIR)
    DATA_DIR.mkdir(exist_ok=True)
    prices.to_csv(DATA_DIR / "prices_snapshot.csv", index_label="Date")
    meta.to_csv(DATA_DIR / "stocks_meta.csv", index=False)

    sector_diff_text = "none (all 20 sector labels match the planned list)" if not differences else "; ".join(differences)
    lines = [
        "# Data information",
        "",
        "- **Source:** Yahoo Finance, downloaded with the `yfinance` library (version %s)." % yf.__version__,
        "- **Downloaded on:** %s" % dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "- **Requested period:** %s to %s (end date exclusive)" % (START, END),
        "- **Actual first and last trading day:** %s to %s (%d trading days)"
        % (prices.index[0].date(), prices.index[-1].date(), len(prices)),
        "- **Price column:** `%s` downloaded with `auto_adjust=True`, i.e. adjusted for splits and dividends "
        "(yfinance returns no separate `Adj Close` column in this mode)." % PRICE_COLUMN,
        "- **Stocks:** %d tickers in %d sectors." % (len(TICKERS), meta["sector"].nunique()),
        "- **Sector and company name source:** Yahoo Finance via `Ticker.info` (`sector`, `shortName`). "
        "Name overrides applied: %s." % (", ".join("%s -> %s" % kv for kv in NAME_OVERRIDES.items()) or "none"),
        "- **Sector differences compared with the planned list:** %s" % sector_diff_text,
        "",
        "## Cleaning steps",
        "",
        "1. Downloaded daily prices for all %d tickers in one request." % len(TICKERS),
        "2. Stopped with an error if any ticker had more than %d%% missing days (none did)." % int(MAX_MISSING_FRACTION * 100),
        "3. Removed rows where all tickers were empty: %d row(s)." % report["empty_rows_removed"],
        "4. Filled single missing prices with the previous day's price (forward fill): %d value(s)." % report["gaps_filled"],
        "5. Removed leading rows that were still incomplete: %d row(s)." % report["leading_rows_removed"],
        "6. Sorted by date and rounded prices to 4 decimals. Final table: %d rows x %d columns."
        % (report["rows_final"], prices.shape[1]),
        "",
        "## Validation checks that passed",
        "",
        "- exactly the 20 planned tickers, no missing values, all prices positive",
        "- at least %d trading days and at least %d different sectors" % (MIN_ROWS, MIN_SECTORS),
        "",
        "## Files",
        "",
        "- `prices_snapshot.csv`: index = Date, one column per ticker.",
        "- `stocks_meta.csv`: columns `ticker`, `name`, `sector`.",
        "",
        "To download the data again, run `python refresh_data.py` (the results may differ slightly "
        "if Yahoo corrects old prices).",
        "",
    ]
    (DATA_DIR / "DATA_INFO.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    close = fetch_prices()
    meta = fetch_meta()
    prices, report = clean_prices(close)
    differences = validate(prices, meta)
    store(prices, meta, report, differences)

    print("\nDone.")
    print("Period: %s to %s, %d trading days" % (prices.index[0].date(), prices.index[-1].date(), len(prices)))
    print("Sector differences vs planned list: %s" % (differences or "none"))
    print("\nStocks:")
    print(meta.to_string(index=False))


if __name__ == "__main__":
    main()
