"""
final_analysis.py - the full analysis for the paper, in one run.
Put it in the same folder as nifty_atm_straddle.csv and run:  python final_analysis.py
It prints the tables and saves them into  results_tables.xlsx  (one sheet per table).

Differences from your earlier scripts:
 * Regime is decided by the EXPIRY date (>= 1 Sep 2025 = Post), not the trading date.
 * Two specifications: ALL cycles, and STANDARD cycles only (expiry on a normal Thursday before / Tuesday after;
   weeks shifted by an exchange holiday are dropped). Report BOTH in the paper.
 * Weekend test is done properly: it compares the Friday->Monday move with a trading-time and a
   calendar-time benchmark, instead of comparing Mondays that sit at different days-to-expiry.
"""
import pandas as pd, numpy as np
from scipy import stats
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'processed' / 'nifty_atm_straddle.csv'
RESULTS = ROOT / 'results'
RESULTS.mkdir(exist_ok=True)

CUTOFF = pd.Timestamp("2025-09-01")
df = pd.read_csv(DATA, parse_dates=["Date", "Expiry"]).sort_values("Date").reset_index(drop=True)
df["Straddle"] = df.CE_Close + df.PE_Close
df["Pct_Spot"] = df.Straddle / df.Spot * 100
df["Regime"] = np.where(df.Expiry >= CUTOFF, "Post", "Pre")
df["Standard"] = ((df.Regime == "Pre") & (df.Expiry.dt.weekday == 3)) | ((df.Regime == "Post") & (df.Expiry.dt.weekday == 1))

ix = {d: i for i, d in enumerate(df.Date.drop_duplicates().reset_index(drop=True))}
df["TDTE"] = [ix.get(e, np.nan) - ix[d] for d, e in zip(df.Date, df.Expiry)]
df["CalDays"] = (df.Expiry - df.Date).dt.days
g = df.groupby("Expiry")
df["Chg"] = g.Straddle.pct_change(fill_method=None) * 100
df["CalPrev"] = g.CalDays.shift()
df["Bm_Trading"] = (np.sqrt(df.TDTE / (df.TDTE + 1)) - 1) * 100
df["Bm_Calendar"] = (np.sqrt(df.CalDays / df.CalPrev) - 1) * 100

def compare(d, label):
    rows = []
    for t in [3, 2, 1, 0]:
        a = d[(d.TDTE == t) & (d.Regime == "Pre")].Chg.dropna()
        b = d[(d.TDTE == t) & (d.Regime == "Post")].Chg.dropna()
        rows.append(dict(Spec=label, TDTE=t, Pre_mean=a.mean(), Post_mean=b.mean(), Diff=b.mean() - a.mean(),
                         Pre_median=a.median(), Post_median=b.median(), N_pre=len(a), N_post=len(b),
                         Welch_p=stats.ttest_ind(a, b, equal_var=False).pvalue,
                         MannWhitney_p=stats.mannwhitneyu(a, b).pvalue))
    return pd.DataFrame(rows)

tA = compare(df, "All cycles")
tB = compare(df[df.Standard], "Standard cycles")
tAB = pd.concat([tA, tB])
tAB["Significant_1pct(Bonferroni)"] = np.where(tAB.Welch_p < 0.0125, "YES", "no")  # 0.05 / 4 tests

# weekend test: moves that cross a weekend (previous observation 3+ calendar days earlier, same expiry)
prev = g.Date.shift()
wk = df[((df.Date - prev).dt.days >= 3) & df.TDTE.between(1, 3)].dropna(subset=["Chg"])
rows = []
for (reg, t), x in wk[wk.Standard].groupby(["Regime", "TDTE"]):
    rows.append(dict(Regime=reg, TDTE=t, N=len(x), Actual=x.Chg.mean(), Trading_time_benchmark=x.Bm_Trading.mean(),
                     Calendar_time_benchmark=x.Bm_Calendar.mean(),
                     p_vs_trading=stats.ttest_1samp(x.Chg - x.Bm_Trading, 0).pvalue,
                     p_vs_calendar=stats.ttest_1samp(x.Chg - x.Bm_Calendar, 0).pvalue))
tC = pd.DataFrame(rows)

tD = df[df.Standard].groupby(["TDTE", "Regime"]).Pct_Spot.mean().unstack().round(3)
tD["N_note"] = "levels not tested - control for India VIX before interpreting"

pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30)
print(f"\nRows: {len(df)} | pre cycles {df[df.Regime=='Pre'].Expiry.nunique()} | post cycles {df[df.Regime=='Post'].Expiry.nunique()}")
print(f"Share of rows in standard cycles: {df.Standard.mean():.0%}")
print("\n=== TABLE 1: decay by TDTE, before vs after (both specifications) ===\n", tAB.round(4).to_string(index=False))
print("\n=== TABLE 2: weekend-crossing moves vs benchmarks (standard cycles) ===\n", tC.round(4).to_string(index=False))
print("\n=== TABLE 3: straddle as % of spot (standard cycles) ===\n", tD)
with pd.ExcelWriter(RESULTS / 'results_tables.xlsx') as w:
    tAB.to_excel(w, sheet_name="Table1_decay_by_TDTE", index=False); tC.to_excel(w, sheet_name="Table2_weekend", index=False); tD.to_excel(w, sheet_name="Table3_levels")
print("\nSaved results_tables.xlsx")
try: input("\nPress Enter to close...")
except EOFError: pass
