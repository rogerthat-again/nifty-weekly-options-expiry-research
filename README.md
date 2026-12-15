# Does the Expiry Day Matter? Time Decay in Nifty Weekly Options

**Research paper:** *Does the Expiry Day Matter? Time Decay in Nifty Weekly Options Around the 2025 Thursday-to-Tuesday Shift*  
**Author:** Shivam Sanjay Chintawar  
**Affiliation:** BBA (Finance), BMCC, Pune, India  
**Published research record:** [https://doi.org/10.5281/zenodo.25163854](https://doi.org/10.5281/zenodo.25163854)

## Research question

This study examines whether the daily percentage change in Nifty weekly at-the-money (ATM) straddle premiums differed between the Thursday-expiry regime and the Tuesday-expiry regime introduced in September 2025. It also tests whether weekend-related premium changes are more consistent with trading time or calendar time, and whether the observed differences remain after volatility controls.

## Sample and data

- **Sample period:** 2 December 2024 to 1 September 2026
- **Trading-day observations:** 433
- **Weekly cycles:** 39 Thursday-regime cycles and 53 Tuesday-regime cycles
- **Primary source:** NSE F&O UDiFF Bhavcopy files
- **Volatility series:** India VIX historical data from NSE India
- **Price construction:** Daily ATM straddle premium = closing price of the ATM call + closing price of the ATM put, in rupees per unit.

Contracts with expiry dates before 1 September 2025 are classified in the Thursday regime. Contracts expiring on or after 1 September 2025 are classified in the Tuesday regime. The first Tuesday-expiry contract in the sample expired on 2 September 2025.

The main comparison uses standard cycles: Thursday expiries before the change and Tuesday expiries after the change. Holiday-shifted expiry cycles are excluded from the standard-cycle results and are considered separately in the paper.

## Main findings

The main results compare daily percentage changes in the ATM straddle at each trading-day-to-expiry (TDTE) value.

| TDTE | Thursday mean | Tuesday mean | Tuesday − Thursday | Welch p-value |
|---:|---:|---:|---:|---:|
| 3 | -13.16% | -14.35% | -1.19 percentage points | 0.709 |
| 2 | -24.09% | -13.49% | +10.59 percentage points | <0.001 |
| 1 | -26.40% | -29.53% | -3.13 percentage points | 0.214 |
| 0 | -90.96% | -85.94% | +5.02 percentage points | 0.0007 |

With dVIX, absolute Nifty return and lagged India VIX controls, the estimated Tuesday-regime differences are:

| TDTE | Controlled difference | HC3 robust standard error | p-value |
|---:|---:|---:|---:|
| 3 | +5.07 pp | 3.27 | 0.126 |
| 2 | +6.91 pp | 1.59 | <0.001 |
| 1 | -8.95 pp | 2.08 | <0.001 |
| 0 | +5.45 pp | 1.21 | <0.001 |

The TDTE 1 result is specification-sensitive and is not relied upon as a central finding. The paper's interpretation focuses on the differences at TDTE 2 and TDTE 0, while acknowledging the observational design and weekday confounding.

## Robustness checks

The paper reports two additional checks for standard cycles:

1. **Fixed-strike straddle:** the first available ATM strike recorded for each expiry cycle is held fixed while the call and put closing prices at that strike are followed through the cycle. The fixed-strike results are reported in Table 6.
2. **Lagged-VIX-only regression:** the daily decay regression is re-estimated using predetermined lagged India VIX only, omitting contemporaneous dVIX and absolute Nifty return. This is a separate regression specification; it is not calculated by `fixed_strike_check.py`.

Fixed-strike results:

| TDTE | Fixed-strike Thursday mean | Fixed-strike Tuesday mean | Difference | Welch p-value |
|---:|---:|---:|---:|---:|
| 3 | +2.55% | -4.59% | -7.14 pp | 0.311 |
| 2 | -12.21% | +4.03% | +16.23 pp | 0.009 |
| 1 | -8.55% | -6.65% | +1.89 pp | 0.769 |
| 0 | -7.62% | -1.42% | +6.20 pp | 0.615 |

The fixed-strike TDTE 2 difference is statistically significant at the paper's Bonferroni threshold of 0.0125. The fixed-strike TDTE 0 difference is not statistically significant.

## Repository contents

The repository is intended to document the research and provide the analysis scripts and reproducibility information. NSE Bhavcopy source files and India VIX historical data are public exchange data and are not bundled here. Users seeking to reproduce the analysis must obtain the relevant source files and place them in the input locations described in the script documentation.

See:
- [`documentation/reproducibility_notes.md`](documentation/reproducibility_notes.md)
- [`documentation/data_dictionary.md`](documentation/data_dictionary.md)

## Important interpretation and limitations

This is an observational before-and-after comparison, not a causal estimate of the effect of the expiry-day change. The expiry weekday and the weekday corresponding to each TDTE changed together, so the study cannot separate a regime effect from a weekday effect. Other regulatory and market changes also occurred during the sample.

End-of-day option prices reflect more than theoretical theta. They can also move with the underlying index, implied volatility, liquidity and changing moneyness. India VIX is itself derived from option prices and is therefore not fully independent of the straddle prices.

The results describe the sample and methodology in the paper. They are not trading advice.

## Citation

Chintawar, S. S. (2026). *Does the Expiry Day Matter? Time Decay in Nifty Weekly Options Around the 2025 Thursday-to-Tuesday Shift*. Zenodo. https://doi.org/10.5281/zenodo.25163854
