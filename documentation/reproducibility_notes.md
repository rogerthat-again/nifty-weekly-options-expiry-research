# Reproducibility notes

## Purpose and scope

This repository accompanies the paper *Does the Expiry Day Matter? Time Decay in Nifty Weekly Options Around the 2025 Thursday-to-Tuesday Shift*. The repository contains the processed ATM panel, India VIX inputs, analysis scripts, selected output workbooks, and a copy of the paper.

The complete historical NSE F&O Bhavcopy archive collection is not redistributed. A reader who wants to rebuild the processed panel from raw records must obtain the relevant historical files from NSE and place them in the local input folder described below.

## Analysis scripts

| Script | Role | Expected output |
|---|---|---|
| `scripts/build_dataset.py` | Constructs the daily ATM straddle panel from local NSE Bhavcopy files | `nifty_atm_straddle.csv` |
| `scripts/final_analysis.py` | Descriptive statistics, TDTE comparisons, and weekend benchmark analysis | `results/results_tables.xlsx` |
| `scripts/vix_regression.py` | Volatility-controlled analysis using India VIX and index-move variables | `results/vix_results.xlsx` |
| `scripts/robustness/fixed_strike_check.py` | Holds the opening ATM strike constant within each expiry cycle and compares daily fixed-strike straddle changes | `results/robustness/fixed_strike_results.xlsx` |
| `scripts/exploratory/analyze_data.py` | Earlier exploratory analysis retained for provenance | Depends on script configuration |
| `scripts/exploratory/stats_test.py` | Earlier exploratory statistical tests retained for provenance | Depends on script configuration |

The exploratory scripts are not the definitive workflow for reproducing the final paper tables.

## Recommended execution order

From the repository root:

```bash
python -m pip install -r requirements.txt
python scripts/final_analysis.py
python scripts/vix_regression.py
python scripts/robustness/fixed_strike_check.py
```

The first two scripts use the committed processed ATM panel and India VIX input files. The fixed-strike script additionally requires local daily NSE F&O Bhavcopy `.csv` or `.zip` files in a folder named `bhavcopy/` at the repository root.

## Processed ATM panel

The file `data/processed/nifty_atm_straddle.csv` is the constructed daily panel used by the analysis scripts. Its key fields include trading date, expiry date, spot level, selected ATM strike, and selected call and put closing prices. The observed straddle is the sum of the call and put closing prices.

The daily ATM strike is selected from the available contracts according to the dataset-construction procedure. Since the ATM strike can be reselected on different dates, adjacent daily observations may refer to different strikes.

## Fixed-strike robustness methodology

For each expiry cycle, the script identifies the first available trading-date row in the processed ATM panel and uses that row's `ATM_Strike` as the cycle's opening strike. That strike is held constant for the rest of the expiry cycle.

For each Bhavcopy trading date, the script:

1. Filters rows to `TckrSymb == NIFTY` and `FinInstrmTp == IDO`.
2. Identifies the nearest eligible unexpired expiry represented in the processed ATM panel.
3. Selects CE and PE records for that expiry and the cycle's opening strike.
4. Adds the two closing prices to form the fixed-strike straddle.
5. Merges the result with the processed panel's trading-date calendar and calculates a percentage change only across consecutive trading dates.

A percentage change is not calculated across a missing trading date. This avoids accidentally treating a multi-session change as a one-session change.

The pre-change standard cycles are Thursday expiries before 1 September 2025. The post-change standard cycles are Tuesday expiries from 1 September 2025 onward. Holiday-shifted/non-standard expiry cycles are excluded from the standard-cycle comparison.

The workbook's `File_Audit` and `Run_Info` sheets should be inspected after every run. A file can be readable but contain no matching NIFTY IDO CE/PE pair at the relevant expiry and strike. Such unmatched files are recorded and should not be interpreted as proof that the source file is corrupt.

## Instrument classification

The fixed-strike script preserves the `FinInstrmTp == IDO` filter used in the supplied dataset workflow. This is a methodological choice inherited from that workflow, not an independent assertion that the label has identical meaning across every historical NSE file format. Users should inspect the headers and instrument-type values in the exact Bhavcopy files they use.

## India VIX inputs

The India VIX CSV files in `data/india_vix/` are the historical inputs used by the VIX regression script. The script expects `Date` and `Close` columns. The date format in the supplied input is day-month-year text such as `02-Dec-2024`.

India VIX is calculated from option prices. It is therefore useful as a market-volatility control but is not fully independent of the options market being studied.

## Outputs and validation

The committed workbooks are provided as reference outputs. A rerun should be checked against them, allowing for differences caused by changed source files, package versions, revised data, or script updates.

For the fixed-strike check, compare:
- The number of discovered and matched Bhavcopy files.
- The number of matched fixed-strike daily observations.
- The `Opening_Strikes` sheet against the first ATM strike for each expiry in the processed panel.
- The `Daily_Data` sheet for duplicate dates, missing dates, and unexpected expiry mappings.
- The `Summary` sheet against the reported fixed-strike results in the paper.

A matching summary table alone is not proof that every raw source record was correctly classified. The source archive and file audit remain important.

## Limitations

The research is observational and cannot isolate the causal effect of the expiry-day change from weekday effects and other contemporaneous market changes. Observed straddle-premium changes are not pure theoretical theta. A fixed opening strike can move away from ATM as the underlying index changes, so its premium changes also reflect moneyness, intrinsic value, delta, and implied volatility.

The fixed-strike script generates the fixed-strike daily series and unadjusted group-comparison tests. The lagged-India-VIX controlled estimates reported in the paper are a separate regression result and are not claimed to be regenerated by the fixed-strike script alone.
