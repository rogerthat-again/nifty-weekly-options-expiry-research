# Data Dictionary

This document describes the principal variables used in the Nifty weekly-options expiry study and its fixed-strike robustness workbook.

## Main ATM analysis

| Variable | Description |
|---|---|
| `Date` | Trading date of the observation. |
| `Expiry` | Expiry date of the selected Nifty index-option contract. |
| `ATM_Strike` | Strike closest to the Nifty index level for that trading date in the ATM panel. |
| `ATM_CE_Close` | End-of-day closing price of the selected ATM call. |
| `ATM_PE_Close` | End-of-day closing price of the selected ATM put. |
| `ATM_Straddle` | Sum of the ATM call and put closing prices. |
| `ATM_Change` | Within-expiry-cycle daily percentage change in the ATM straddle. |
| `TDTE` | Trading days to expiry, counted using the trading dates in the sample; zero on expiry day. |
| `Post` | Regime indicator based on expiry date: 0 for pre-change Thursday expiries and 1 for expiries on or after 1 September 2025. |
| `dVIX` | Daily percentage change in India VIX. |
| `VIX_lag` | Previous trading day's India VIX closing level. |
| `AbsRet` | Absolute daily percentage change in the Nifty index level. |
| `Straddle_pct_spot` | ATM straddle price divided by the Nifty index level, expressed as a percentage. |

## Fixed-strike robustness workbook

| Workbook field | Description |
|---|---|
| `Date` | Trading date represented by the Bhavcopy observation. |
| `Expiry` | Expiry date of the selected nearest unexpired Nifty option contract. |
| `Fixed_Strike` | First available ATM strike recorded for that expiry in the supplied ATM panel; held constant through the expiry cycle. |
| `Fixed_CE_Close` | Closing price of the call at `Fixed_Strike`. |
| `Fixed_PE_Close` | Closing price of the put at `Fixed_Strike`. |
| `Fixed_Straddle` | Sum of `Fixed_CE_Close` and `Fixed_PE_Close`. |
| `Source_File` | Bhavcopy filename from which the matched option prices were read. |
| `Post` | 1 when expiry is on or after 1 September 2025; otherwise 0. |
| `Standard` | True for Thursday expiries before the change and Tuesday expiries from the change onward. |
| `TDTE` | Trading days to expiry, calculated from the trading-date calendar in the ATM panel. |
| `Fixed_Chg` | Within-expiry-cycle percentage change in `Fixed_Straddle` from the previous available observation. |

## Workbook sheets

| Sheet | Contents |
|---|---|
| `Summary` | Fixed-strike group means, Tuesday-minus-Thursday differences, Welch p-values and Mann–Whitney p-values by TDTE. |
| `Daily_Data` | Matched daily fixed-strike observations and derived fields. |
| `Opening_Strikes` | Strike selected for each expiry from the first available ATM-panel observation. |
| `File_Audit` | Per-file processing status and match information. |
| `Run_Info` | Input locations, file counts, observation count and run metadata. |
| `Methodology` | Brief description of the implemented fixed-strike calculation and tests. |

## Interpretation

`Fixed_Chg` is an observed percentage change in a fixed-strike straddle, not a direct measurement of theoretical theta. Changes in the underlying index can alter the moneyness and intrinsic-value component of the fixed-strike options. The fixed-strike analysis is therefore a robustness check on daily ATM strike switching, not a pure isolation of time decay.
