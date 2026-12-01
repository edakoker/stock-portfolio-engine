# Stock Portfolio Suggestion Engine

Educational web app (CMPE 165, Project 2) that suggests a four-stock portfolio from about one year of historical data, an investment amount and a risk profile (Conservative, Balanced or Growth). It does not trade, it does not use live prices, and it does not guarantee returns.

> **Educational tool only.** This is not financial advice. Past performance does not predict the future.

## Team

| Name | Role |
|---|---|
| Gonul Eda Koker | Code, GitHub repository, system architecture |
| Rachel Tran | Data and calculations, calculation verification, slides |
| Cindy Tat | Testing, risks and ethics, screenshots, AI-use disclosure, video  |
| Ayana Ahuja | Problem and requirements, strategy, report editor|

## Features

- Enter an investment amount (for example `10000`, `10,000` or `$10,000`) and choose a risk profile.
- A suggestion of **exactly 4 stocks from at least 3 sectors**, with percentage and dollar allocations that add up to 100% and to the exact amount.
- A plain-language explanation for the profile and for every selected stock.
- A comparison with an **equal-weight portfolio** (the same 4 stocks, 25% each): historical return and hypothetical final value.
- A **"all four stocks fall 10%" scenario**: loss and remaining value.
- A **Stock analysis** tab with the one-year return and volatility of all 20 stocks.
- Clear error messages for blank, negative, zero, non-numeric, too-precise or out-of-range input.
- Works **offline**: the app only reads a saved CSV snapshot, never the internet.

![Suggested portfolio](docs/screenshots/03_suggestion.png)

## Quick start

You need Python 3.10 or newer (developed with 3.11).

```bash
git clone https://github.com/edakoker/stock-portfolio-engine.git
cd stock-portfolio-engine

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt

python -m streamlit run app.py
```

The app opens at http://localhost:8501. Press `Ctrl+C` in the terminal to stop it.

The data snapshot is already included in `data/`, so you do not need to download anything.

## Run the tests

```bash
python -m pytest -v
```

173 automated tests check the validator, the calculations (against independent re-calculations), the strategies, the data files and the whole flow. The latest result is saved in `docs/test_results.txt`.

## Dependencies

| Package | Used for |
|---|---|
| streamlit | Web interface |
| pandas, numpy | Data handling and calculations |
| yfinance | Downloading the data once (only `refresh_data.py`, not needed to run the app) |
| pytest | Automated tests |

## Data source

- **Source:** Yahoo Finance, downloaded with the `yfinance` library. yfinance is not affiliated with or endorsed by Yahoo and is intended for research, educational and personal use, which fits this educational project.
- **Period:** 2025-11-28 to 2026-11-27 (251 trading days), downloaded on 2026-11-28.
- **Prices:** daily `Close`, already adjusted for splits and dividends.
- **Stocks (20, in 5 sectors):**
  - Technology: NVDA, MSFT, AAPL, AVGO
  - Healthcare: LLY, JNJ, ABBV, UNH
  - Financial Services: JPM, V, MA, BRK-B
  - Consumer Defensive: WMT, COST, PG, KO
  - Energy: XOM, CVX, COP, SLB
- **Files:** `data/prices_snapshot.csv` (prices), `data/stocks_meta.csv` (ticker, name, sector), `data/DATA_INFO.md` (cleaning steps and checks).

To download the data again (needs internet access), run `python refresh_data.py`. The snapshot is then replaced and the results of the app will change.

## How the suggestion is made

1. **Statistics for every stock.** Historical return = (last price - first price) / first price. Volatility = sample standard deviation of daily returns x square root of 252.
2. **Score.** Return and volatility are standardized across the 20 stocks. Each profile combines them differently:

   | Profile | Score | Weights of the 4 stocks (best score first) |
   |---|---|---|
   | Conservative | 0.7 x low volatility + 0.3 x return | 30 / 30 / 20 / 20 |
   | Balanced | 0.6 x low volatility + 0.4 x return | 35 / 25 / 20 / 20 |
   | Growth | 0.3 x low volatility + 0.7 x return | 40 / 30 / 20 / 10 |

3. **Selection.** The best-scoring stock of each of the three best sectors, plus the best remaining stock. This always gives 4 stocks from at least 3 sectors.
4. **Dollars.** Weight x amount, in whole cents. The rounding difference goes to the largest position, so the dollars always add up to the amount.

The Balanced profile was first set to 0.5 / 0.5, but on this data it then selected the same stocks as Growth, so we changed it to 0.6 / 0.4.

The scores and weights are our own simple design choices and are not an investment theory.

## Architecture

A layered modular monolith (one application, three layers):

![Architecture diagram](docs/architecture_diagram.png)

```
Presentation   app.py                                   Streamlit screens, no business rules
Logic          validator.py  analysis.py  strategies.py Rules and calculations
Data           data_loader.py  models.py  data/*.csv    Reads and checks the snapshot
```

- **Strategy design pattern:** every risk profile is its own small class (`ConservativeStrategy`, `BalancedStrategy`, `GrowthStrategy`) behind one interface. A new profile is a new class and needs no change in the app.
- **Data preparation** (`refresh_data.py`) works as a pipeline: fetch, clean, validate, store.
- The app never calls Yahoo Finance while running.
-The architecture decision is recorded in `docs/ADR-001-architecture.md`.

## Project structure

```
app.py             Streamlit app (presentation layer)
validator.py       Input validation
analysis.py        Returns, volatility, dollar allocation, comparison, 10% scenario
strategies.py      Strategy interface and the three risk profiles
models.py          Shared data structures
data_loader.py     Reads and checks the CSV snapshot
refresh_data.py    Downloads and cleans the data (run only to refresh)
data/              CSV snapshot and DATA_INFO.md
tests/             Automated tests (pytest)
docs/              Report, slides, test cases and results, calculation verification, screenshots, AI use
requirements.txt   Dependencies
```

## Limitations

- The suggestion is based on **one year of the past**; a different year would give different stocks.
- Only 20 stocks and only price data are used (no news, valuation or fundamentals).
- Volatility is a simple measure of price swings, not a complete measure of risk.
- Hypothetical values ignore fees, taxes and trading costs.
- yfinance is an unofficial library; this is why the app uses a saved snapshot.

## AI use
The code was developed with the assistance of Claude (Anthropic). The full AI-use disclosure is in Section 12 of the report (`docs/report.pdf`).

## Project deliverables

| Item | Link |
|---|---|
| Report |(https://docs.google.com/document/d/1RkKHJtdSJ9fqz7auHu2fbI6xToBVeERRHYVNS2CELVQ/edit?usp=sharing) |
| Slides  |(https://docs.google.com/presentation/d/18QYSCudvKkAenDWDka4wBSdN-VTmshcr/edit?usp=sharing&ouid=115611372908950405295&rtpof=true&sd=true)|
| Loom video | (https://www.loom.com/share/eb54ee71094f421c865eba3c248edd24) |
| Test cases and results | `docs/test_results.txt` |
| Calculation verification | `docs/calculation_verification.md` |
| Screenshots | `docs/screenshots/` |
