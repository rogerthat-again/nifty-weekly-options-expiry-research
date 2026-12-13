# Data dictionary

## `nifty_atm_straddle.csv`

One row per trading date in the constructed dataset.

| Column | Meaning |
|---|---|
| `Date` | Trading date |
| `Expiry` | Expiry date of the nearest eligible Nifty option contract |
| `Spot` | Underlying Nifty spot level recorded in the source data |
| `ATM_Strike` | Strike selected as closest to the underlying spot level |
| `CE_Close` | Closing price of the selected call option |
| `PE_Close` | Closing price of the selected put option |

The observed straddle price is calculated as `CE_Close + PE_Close`.

## India VIX files

The two CSV files contain historical India VIX observations used by `vix_regression.py`. The script expects columns named `Date` and `Close`, with dates formatted as day-month-year abbreviations (for example, `02-Dec-2024`).

## Provenance and caveat

The processed dataset was constructed from NSE F&O Bhavcopy data using the supplied `build_dataset.py` script. The original complete Bhavcopy archive set is not included in this repository, so users cannot independently rebuild the dataset from the repository alone.
