"""
vix_regression.py - checks whether the before/after difference survives after controlling for volatility.
Needs in the same folder: nifty_atm_straddle.csv and the India VIX csv files (names starting hist_india_vix).
No extra installs beyond pandas, scipy, openpyxl.
Run:           python vix_regression.py        -> prints tables and saves vix_results.xlsx
"""
import sys, traceback, glob, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'processed' / 'nifty_atm_straddle.csv'
VIX_DIR = ROOT / 'data' / 'india_vix'
RESULTS = ROOT / 'results'
RESULTS.mkdir(exist_ok=True)
def _stay_open(kind, val, tb):                     # if anything goes wrong, show the error and wait
    traceback.print_exception(kind, val, tb)
    print("\n*** The script stopped because of the error above. Copy it and send it to Claude. ***")
    try: input("Press Enter to close...")
    except EOFError: pass
sys.excepthook = _stay_open
print("Working folder:", os.getcwd())
print("CSV found:", DATA.exists(), "| VIX files found:", glob.glob(str(VIX_DIR / 'hist_india_vix*.csv')))
if not DATA.exists() or not glob.glob(str(VIX_DIR / 'hist_india_vix*.csv')):
    print("\nMISSING FILES: put nifty_atm_straddle.csv and the hist_india_vix...csv files in the SAME folder as this script.")
    input("Press Enter to close..."); sys.exit()
import numpy as np, pandas as pd
from scipy import stats

CUTOFF = pd.Timestamp("2025-09-01")
# ---- VIX ----
v = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in glob.glob(str(VIX_DIR / 'hist_india_vix*.csv'))])
v.columns = [c.strip() for c in v.columns]
v["Date"] = pd.to_datetime(v["Date"], format="%d-%b-%Y")
v = v.drop_duplicates("Date").sort_values("Date")[["Date", "Close"]].rename(columns={"Close": "VIX"})
v["dVIX"] = v.VIX.pct_change() * 100          # % change in VIX that day
v["VIX_lag"] = v.VIX.shift()                  # VIX level the day before

# ---- straddle data (same definitions as final_analysis.py) ----
df = pd.read_csv(DATA, parse_dates=["Date", "Expiry"]).sort_values("Date").reset_index(drop=True)
df["Straddle"] = df.CE_Close + df.PE_Close
df["Pct_Spot"] = df.Straddle / df.Spot * 100
df["Post"] = (df.Expiry >= CUTOFF).astype(int)
df["Standard"] = ((df.Post == 0) & (df.Expiry.dt.day_of_week == 3)) | ((df.Post == 1) & (df.Expiry.dt.day_of_week == 1))
ix = {d: i for i, d in enumerate(df.Date.drop_duplicates().reset_index(drop=True))}
df["TDTE"] = [ix.get(e, np.nan) - ix[d] for d, e in zip(df.Date, df.Expiry)]
g = df.groupby("Expiry")
df["Chg"] = g.Straddle.pct_change(fill_method=None) * 100
df["AbsRet"] = (g.Spot.pct_change(fill_method=None) * 100).abs()   # size of the Nifty move that day
df = df.merge(v, on="Date", how="left")
print("Rows without VIX match:", int(df.VIX.isna().sum()))


class Fit:
    pass
def ols(y, X, names):
    """OLS with HC3 robust standard errors (so unequal variance does not fool us)."""
    X = np.column_stack([np.ones(len(y))] + [X[c].to_numpy(float) for c in names]); y = y.to_numpy(float)
    XtXi = np.linalg.inv(X.T @ X); b = XtXi @ X.T @ y; e = y - X @ b
    h = np.einsum("ij,jk,ik->i", X, XtXi, X)
    meat = (X * (e / (1 - h))[:, None]).T @ (X * (e / (1 - h))[:, None])
    se = np.sqrt(np.diag(XtXi @ meat @ XtXi)); p = 2 * stats.t.sf(abs(b / se), len(y) - X.shape[1])
    f = Fit(); f.params = dict(zip(["const"] + names, b)); f.bse = dict(zip(["const"] + names, se))
    f.pvalues = dict(zip(["const"] + names, p)); f.nobs = len(y); f.rsquared = 1 - e @ e / ((y - y.mean()) @ (y - y.mean()))
    return f

def run(d, label):
    rows = []
    for t in [3, 2, 1, 0]:
        x = d[(d.TDTE == t)].dropna(subset=["Chg", "dVIX", "AbsRet", "VIX_lag"])
        m0 = ols(x.Chg, x, ["Post"])
        m1 = ols(x.Chg, x, ["Post", "dVIX", "AbsRet", "VIX_lag"])
        rows.append(dict(Spec=label, TDTE=t, N=m1.nobs,
                         Post_effect_no_controls=m0.params["Post"], p_no_controls=m0.pvalues["Post"],
                         Post_effect_with_VIX=m1.params["Post"], SE=m1.bse["Post"], p_with_VIX=m1.pvalues["Post"],
                         dVIX_coef=m1.params["dVIX"], AbsRet_coef=m1.params["AbsRet"], R2=m1.rsquared))
    return pd.DataFrame(rows)

def levels(d, label):
    rows = []
    for t in [4, 3, 2, 1]:
        x = d[d.TDTE == t].dropna(subset=["VIX_lag", "VIX"])
        m0 = ols(x.Pct_Spot, x, ["Post"])
        m1 = ols(x.Pct_Spot, x, ["Post", "VIX"])
        rows.append(dict(Spec=label, TDTE=t, N=m1.nobs, Post_diff_raw=m0.params["Post"], p_raw=m0.pvalues["Post"],
                         Post_diff_VIX_adj=m1.params["Post"], p_VIX_adj=m1.pvalues["Post"], VIX_coef=m1.params["VIX"]))
    return pd.DataFrame(rows)

T1 = pd.concat([run(df, "All cycles"), run(df[df.Standard], "Standard cycles")])
T2 = pd.concat([levels(df, "All cycles"), levels(df[df.Standard], "Standard cycles")])
V = df.groupby("Post").VIX.agg(["mean", "median", "std"]).rename(index={0: "Pre", 1: "Post"})
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
print("\nAverage India VIX before vs after:\n", V.round(2))
print("\n=== TABLE A: Post effect on daily decay (percentage points), with and without VIX controls ===\n", T1.round(4).to_string(index=False))
print("\n=== TABLE B: Post effect on straddle level (% of spot), raw vs VIX-adjusted ===\n", T2.round(4).to_string(index=False))
with pd.ExcelWriter(RESULTS / 'vix_results.xlsx') as w:
    T1.to_excel(w, sheet_name="A_decay_with_VIX", index=False); T2.to_excel(w, sheet_name="B_levels_with_VIX", index=False); V.to_excel(w, sheet_name="VIX_summary")
print("\nSaved vix_results.xlsx")
try: input("\nPress Enter to close...")
except EOFError: pass
