# Data information

- **Source:** Yahoo Finance, downloaded with the `yfinance` library (version 1.2.0).
- **Downloaded on:** 2026-11-28 17:41
- **Requested period:** 2025-11-28 to 2026-11-28 (end date exclusive)
- **Actual first and last trading day:** 2025-11-28 to 2026-11-27 (251 trading days)
- **Price column:** `Close` downloaded with `auto_adjust=True`, i.e. adjusted for splits and dividends (yfinance returns no separate `Adj Close` column in this mode).
- **Stocks:** 20 tickers in 5 sectors.
- **Sector and company name source:** Yahoo Finance via `Ticker.info` (`sector`, `shortName`). Name overrides applied: BRK-B -> Berkshire Hathaway Inc. (Class B).
- **Sector differences compared with the planned list:** none (all 20 sector labels match the planned list)

## Cleaning steps

1. Downloaded daily prices for all 20 tickers in one request.
2. Stopped with an error if any ticker had more than 5% missing days (none did).
3. Removed rows where all tickers were empty: 0 row(s).
4. Filled single missing prices with the previous day's price (forward fill): 0 value(s).
5. Removed leading rows that were still incomplete: 0 row(s).
6. Sorted by date and rounded prices to 4 decimals. Final table: 251 rows x 20 columns.

## Validation checks that passed

- exactly the 20 planned tickers, no missing values, all prices positive
- at least 200 trading days and at least 3 different sectors

## Files

- `prices_snapshot.csv`: index = Date, one column per ticker.
- `stocks_meta.csv`: columns `ticker`, `name`, `sector`.

To download the data again, run `python refresh_data.py` (the results may differ slightly if Yahoo corrects old prices).
