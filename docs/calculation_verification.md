# Calculation verification

## Verification setup

- Input amount: **$10,000.00**
- Risk profile: **Balanced**
- Data file: `data/prices_snapshot.csv`
- Period: **2025-11-28 through 2026-11-27**
- Number of price rows: **251 trading days**
- Independent method: read the CSV directly, calculate first-to-last return, calculate sample standard deviation of daily returns, then apply the assignment's weighted-sum formulas.

## Stock calculations

| Stock | Sector | Initial close | Final close | Historical return | Annualized volatility |
|---|---|---:|---:|---:|---:|
| KO | Consumer Defensive | $71.2265 | $97.4000 | 36.7469% | 19.0553% |
| JNJ | Healthcare | $202.6340 | $275.5100 | 35.9643% | 21.5666% |
| CVX | Energy | $145.8136 | $212.4500 | 45.6997% | 24.9149% |
| BRK-B | Financial Services | $513.8100 | $580.7900 | 13.0359% | 15.1664% |

Example for KO:

```text
(97.4000 - 71.2265) / 71.2265 = 0.3674685686 = 36.7469%
```

## Balanced portfolio calculation

| Stock | Weight | Dollar allocation | Historical return | Weighted contribution |
|---|---:|---:|---:|---:|
| KO | 35% | $3,500.00 | 36.7469% | 12.8614 percentage points |
| JNJ | 25% | $2,500.00 | 35.9643% | 8.9911 percentage points |
| CVX | 20% | $2,000.00 | 45.6997% | 9.1399 percentage points |
| BRK-B | 20% | $2,000.00 | 13.0359% | 2.6072 percentage points |
| **Total** | **100%** | **$10,000.00** |  | **33.5996%** |

```text
portfolio return = (0.35 x 0.3674685686)
                + (0.25 x 0.3596434952)
                + (0.20 x 0.4569971525)
                + (0.20 x 0.1303594714)
                = 0.3359961976 = 33.5996%

estimated final value = 10000 x (1 + 0.3359961976)
                      = $13,359.96
```

## Comparison and decline scenario

| Quantity | Application value | Independent value | Match |
|---|---:|---:|:---:|
| Equal-weight return | 32.8617% | 32.8617% | Yes |
| Equal-weight final value | $13,286.17 | $13,286.17 | Yes |
| Suggested advantage | $73.79 | $73.79 | Yes |
| 10% decline loss | $1,000.00 | $1,000.00 | Yes |
| 10% decline remaining value | $9,000.00 | $9,000.00 | Yes |

The result matches because the suggested weights sum to 100%, so applying a 10% decline to every selected stock produces a loss of exactly 10% of the initial investment. These are historical calculations for the saved snapshot, not a forecast or financial recommendation.
