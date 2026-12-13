# Reproducibility notes

- `final_analysis.py` is the primary analysis script associated with the descriptive and group-comparison tables.
- `vix_regression.py` generates the volatility-controlled regression tables.
- `analyze_data.py` and `stats_test.py` are earlier exploratory scripts and are retained for provenance only; they should not be treated as the definitive analysis.
- The original scripts are preserved rather than silently refactored. Their hard-coded file paths assume a flat working directory. In this repository layout, copy the relevant CSV inputs to the repository root before running, or update paths transparently and rerun all outputs.
- A fixed-strike robustness analysis has not been added to this package.
