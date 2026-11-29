# Stock Portfolio Suggestion Engine

Educational application (CMPE 165) that suggests a four-stock portfolio from historical data, an investment amount and a risk profile (Conservative, Balanced, Growth). It does not trade and does not guarantee returns.

> Work in progress: this README is extended as the project grows.

## Team
- [Member 1]
- [Member 2]
- [Member 3]
- [Member 4]

## Data (step 1)
Stock data comes from Yahoo Finance through `yfinance` and is downloaded once into `data/`:

```bash
pip install -r requirements.txt
python refresh_data.py
```

This creates `data/prices_snapshot.csv`, `data/stocks_meta.csv` and `data/DATA_INFO.md` (source, period, cleaning steps). The application only reads these files.

## Project structure
```
refresh_data.py   downloads and cleans the data (run once)
data_loader.py    reads and checks the CSV files
models.py         shared data structures
data/             CSV files and DATA_INFO.md
```
