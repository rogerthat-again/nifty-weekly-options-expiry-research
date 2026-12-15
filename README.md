# Nifty Weekly Options Expiry Research

**Paper:** *Does the Expiry Day Matter? Time Decay in Nifty Weekly Options Around the 2025 Thursday-to-Tuesday Shift*  
**Author:** Shivam Sanjay Chintawar  
**Author affiliation stated in the paper:** BBA (Finance), BMCC, Pune, India  
**Research record:** https://doi.org/10.5281/zenodo.25163854  
**Code and supporting files:** https://github.com/rogerthat-again/nifty-weekly-options-expiry-research

## Overview

This repository contains the research paper, processed data, India VIX input files, analysis scripts, and result workbooks associated with the study. The paper compares observed daily changes in Nifty weekly at-the-money (ATM) straddle prices across the Thursday-expiry and Tuesday-expiry regimes.

The dependent variable is the observed percentage change in the straddle premium (call close plus put close). It is **not a direct measure of theoretical option theta**. Option premiums also respond to movements in the Nifty index, implied volatility, moneyness, liquidity, and contract selection.

The study is observational. The expiry-day change coincided with other market and regulatory developments, and the design does not establish that the expiry-day change alone caused the observed differences.

## Repository structure

```text
paper/
  research_paper.pdf

data/
  processed/
    nifty_atm_straddle.csv
  india_vix/
    hist_india_vix_*.csv

scripts/
  download_bhavcopy.py
  build_dataset.py
  final_analysis.py
  vix_regression.py
  exploratory/
    analyze_data.py
    stats_test.py
  robustness/
    fixed_strike_check.py

results/
  results_tables.xlsx
  vix_results.xlsx
  robustness/
    fixed_strike_results.xlsx
    fixed_strike_results.log.txt

documentation/
  data_dictionary.md
  reproducibility_notes.md

requirements.txt
```

The exact set of files present in a particular repository revision may differ. The raw daily NSE F&O Bhavcopy archives are not redistributed in this repository.

## Environment

The scripts are written for Python 3.10 or later. Install the dependencies from the repository root:

```bash
python -m pip install -r requirements.txt
```

The analysis uses Python packages including pandas, NumPy, SciPy, and openpyxl.

## Re-running the main analysis

Run these commands from the repository root:

```bash
python scripts/final_analysis.py
python scripts/vix_regression.py
```

The scripts read the processed ATM dataset from `data/processed/`, read India VIX inputs from `data/india_vix/`, and write result workbooks under `results/`.

The exploratory scripts are retained for research provenance. They are not the definitive analysis workflow.

## Rebuilding the processed ATM dataset

The processed dataset was constructed from daily NSE F&O Bhavcopy data.

1. Obtain the relevant historical daily F&O Bhavcopy files from the official [NSE website](https://www.nseindia.com/).
2. Extract or place the downloaded `.csv` or `.zip` archives in a local folder named `bhavcopy/` at the repository root.
3. Run:

```bash
python scripts/build_dataset.py bhavcopy
```

4. The dataset builder writes the constructed ATM panel. Compare the newly generated file with the committed `data/processed/nifty_atm_straddle.csv` before replacing the committed version.

NSE website paths, archive formats, and access controls can change. The supplied download helper is provided for convenience and should not be assumed to work without checking the downloaded files.

**Raw Bhavcopy archives are not included.** A complete independent rebuild therefore requires obtaining the relevant historical files from NSE. The processed dataset is included so readers can inspect and rerun the analysis without first downloading the full archive collection.

## Fixed-strike robustness check

The fixed-strike robustness script is:

```text
scripts/robustness/fixed_strike_check.py
```

It uses the opening ATM strike for each expiry cycle and holds that strike constant for the remaining observations in that cycle. For each trading date, it retrieves the corresponding NIFTY option closing prices for the call (CE) and put (PE) at that fixed strike, then calculates:

```text
Fixed_Straddle = Fixed_CE_Close + Fixed_PE_Close
```

The script uses the `nifty_atm_straddle.csv` date/expiry panel to define the study's trading-date calendar and expiry-cycle mapping. It reads local NSE Bhavcopy `.csv` or `.zip` files from a folder named `bhavcopy/` at the project root (or the supported locations documented in the script).

Run from the repository root:

```bash
python scripts/robustness/fixed_strike_check.py
```

The script writes:

```text
results/robustness/fixed_strike_results.xlsx
results/robustness/fixed_strike_results.log.txt
```

The workbook includes the fixed-strike summary, matched daily observations, opening strikes, file-level audit, run information, and methodology notes.

**Daily-change safeguard:** a fixed-strike percentage change is calculated only when the current observation is on the immediately following trading date in the ATM panel's trading calendar. If an intermediate trading date is missing, the script leaves that change missing rather than treating a multi-session move as a one-day move.

The script retains the `TckrSymb == NIFTY` and `FinInstrmTp == IDO` filters found in the supplied research workflow. Researchers should verify the instrument classification against the specific Bhavcopy format and dates they download. The script records file-level errors and unmatched files in the workbook audit and log; these should be reviewed rather than silently ignored.

The fixed-strike analysis is a robustness exercise, not a pure-theta estimate. Because the index can move away from the opening strike, the fixed-strike straddle can become in-the-money or out-of-the-money. Its premium changes therefore also reflect changes in intrinsic value, delta, and implied volatility.

The paper reports additional lagged-India-VIX controlled estimates. Those estimates should be interpreted using the regression specification described in the paper; the fixed-strike script's descriptive summary and two-sample tests alone do not independently reproduce every controlled estimate in the paper.

## Data dictionary

See [`documentation/data_dictionary.md`](documentation/data_dictionary.md).

## Important limitations

- The full original NSE Bhavcopy archive collection is not included.
- The analysis is observational and does not isolate the causal effect of the expiry-day rule from weekday effects or other contemporaneous changes.
- Observed straddle-premium changes are not identical to theoretical option theta.
- ATM re-selection and fixed-strike approaches answer different questions; fixed-strike premiums can become increasingly non-ATM as the underlying moves.
- India VIX is derived from option prices and is not a fully independent measure of market conditions.
- Missing or unmatched source observations can affect sample sizes. The fixed-strike file audit should be reviewed whenever the robustness script is rerun.

## Citation

Please cite the research paper using its Zenodo DOI:

Shivam Sanjay Chintawar, *Does the Expiry Day Matter? Time Decay in Nifty Weekly Options Around the 2025 Thursday-to-Tuesday Shift*, Zenodo. https://doi.org/10.5281/zenodo.25163854

If using the code or processed files, please also cite the GitHub repository:

Shivam Sanjay Chintawar, *Nifty Weekly Options Expiry Research*, GitHub repository. https://github.com/rogerthat-again/nifty-weekly-options-expiry-research

## Reproducibility statement

The repository provides the processed dataset, supporting inputs, analysis scripts, and selected result workbooks. It is intended to make the research workflow more transparent and easier to inspect. It is not a claim that every result has been independently verified against every original NSE Bhavcopy record. Reproduction from raw source data requires obtaining the relevant NSE Bhavcopy archives and checking the file audit and generated outputs.
