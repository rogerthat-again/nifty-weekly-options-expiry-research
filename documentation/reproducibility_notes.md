# Reproducibility Notes

## 1. Published version

The research paper is deposited on Zenodo:

https://doi.org/10.5281/zenodo.25163854

The repository documentation should be read alongside the deposited paper. The paper is the authoritative description of the research question, sample, model specifications and reported findings.

## 2. Data sources and sample

The study uses:
- NSE F&O UDiFF Bhavcopy files for end-of-day Nifty index-option prices.
- India VIX historical data downloaded from NSE India.

The sample contains 433 trading days from 2 December 2024 through 1 September 2026. It contains 39 Thursday-regime weekly cycles and 53 Tuesday-regime weekly cycles.

The raw exchange files are not included in this repository. They are public source data and must be obtained separately from NSE India. The analysis requires the relevant daily Bhavcopy files and the processed ATM panel used by the scripts.

## 3. Main ATM-straddle construction

For each trading day, the main analysis identifies the nearest expiry on or after that date and selects the strike closest to the Nifty index level reported in the source data. The daily ATM straddle is:

`ATM_Straddle = ATM_CE_Close + ATM_PE_Close`

The daily percentage change is calculated within each expiry cycle:

`ATM_Change (%) = (Current_ATM_Straddle / Previous_ATM_Straddle - 1) × 100`

The ATM strike is re-selected each day in the main specification. The first observation in a cycle has no prior within-cycle observation, so its daily percentage change is undefined.

TDTE is counted using the trading-date calendar in the sample, with TDTE equal to zero on expiry day.

## 4. Regime classification and standard cycles

The regime is assigned using the contract expiry date:
- Thursday regime: expiry before 1 September 2025.
- Tuesday regime: expiry on or after 1 September 2025.

The first Tuesday-expiry contract in the sample expired on 2 September 2025, and its cycle began on 29 August 2025.

The standard-cycle analysis includes Thursday expiries in the pre-change period and Tuesday expiries in the post-change period. Holiday-shifted expiries are not included in the standard-cycle comparison.

## 5. Statistical comparisons

For each TDTE from 3 through 0, the paper compares mean daily percentage changes between regimes using:
- Welch's unequal-variance t-test.
- Mann–Whitney U test.

Four TDTE comparisons are reported. The Bonferroni-adjusted significance threshold is 0.05 / 4 = 0.0125.

The volatility-controlled daily decay regression is:

`Change = a + b(Post) + c(dVIX) + d(AbsRet) + e(VIX_lag) + error`

where `Post` identifies the Tuesday regime, `dVIX` is the daily percentage change in India VIX, `AbsRet` is the absolute daily percentage change in the Nifty index, and `VIX_lag` is the previous day's India VIX level. The paper reports HC3 heteroskedasticity-robust standard errors.

The paper also reports a separate lagged-VIX-only regression robustness specification. That specification retains lagged India VIX and omits contemporaneous dVIX and AbsRet.

## 6. Fixed-strike robustness script

The script `fixed_strike_check.py` implements the fixed-strike robustness check. It expects:
- `nifty_atm_straddle.csv`, with columns `Date`, `Expiry`, and `ATM_Strike`.
- NSE UDiFF Bhavcopy `.zip` or `.csv` files in a folder named `bhavcopy` (or one of the alternative locations checked by the script).

The script selects the first available ATM observation for each expiry in the supplied ATM panel and uses that strike as the fixed strike for that expiry. It then retrieves the Nifty call and put closing prices at that strike from the Bhavcopy files and calculates the fixed-strike straddle.

**Important implementation detail:** the code uses the earliest available ATM-panel row for each expiry; it does not independently force that row to be TDTE 4. For cycles with fewer available preceding sessions, such as a sample-boundary or holiday-affected cycle, the first available row may therefore be at a TDTE below 4. This is the actual behavior of the supplied script and should not be described as an unconditional TDTE-4 selection in code documentation.

The script calculates fixed-strike daily percentage changes, TDTE values, standard-cycle flags, group means, Welch tests and Mann–Whitney tests. It writes an Excel workbook with `Summary`, `Daily_Data`, `Opening_Strikes`, `File_Audit`, `Run_Info` and `Methodology` sheets.

The script does **not** calculate the lagged-VIX-only regression in Table 6. That is a separate analysis specification reported in the paper.

## 7. Reported fixed-strike results

The supplied workbook's standard-cycle summary matches the fixed-strike means, differences and test p-values reported in Table 6 of the paper to the displayed precision:

| TDTE | Thursday mean | Tuesday mean | Difference | Welch p-value | Mann–Whitney p-value |
|---:|---:|---:|---:|---:|---:|
| 3 | +2.55% | -4.59% | -7.14 pp | 0.311 | 0.111 |
| 2 | -12.21% | +4.03% | +16.23 pp | 0.009 | <0.001 |
| 1 | -8.55% | -6.65% | +1.89 pp | 0.769 | 0.583 |
| 0 | -7.62% | -1.42% | +6.20 pp | 0.615 | 0.601 |

The run log records 436 Bhavcopy files discovered, 433 files with matched observations, and 433 fixed-strike observations. Three files dated 2, 3 and 4 September 2026 did not produce a matching expiry/strike call-and-put pair. These dates fall after the paper's stated sample end date of 1 September 2026.

This comparison verifies agreement between the supplied script output workbook and the published Table 6 values. It is not an independent reconstruction of every observation from the original raw NSE archives.

## 8. Reproduction cautions

- Ensure that the ATM panel and Bhavcopy files correspond to the same sample and contract definitions as the paper.
- Check the `File_Audit` and `Run_Info` sheets after running the fixed-strike script.
- Do not interpret fixed-strike percentage changes as pure theta. As the index moves, the initially ATM strike can become in-the-money or out-of-the-money, and the measured percentage change can reflect intrinsic value and delta effects.
- India VIX is derived from options and is not fully independent of option prices.
- The study is observational and does not establish that the expiry-day rule change caused the differences.

## 9. Research integrity note

The numerical results documented here refer to the paper and the supplied analysis outputs. Any future change to data, scripts, sample dates, filters or model specifications should be recorded transparently and should not be presented as part of the published analysis unless the paper and its version record are updated accordingly.
