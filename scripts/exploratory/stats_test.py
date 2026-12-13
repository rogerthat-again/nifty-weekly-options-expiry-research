import pandas as pd
import numpy as np
from scipy import stats

# Load data
df = pd.read_csv("nifty_atm_straddle.csv")
df["Date"] = pd.to_datetime(df["Date"])
df["Expiry"] = pd.to_datetime(df["Expiry"])
df = df.sort_values("Date").reset_index(drop=True)
df["Straddle"] = df["CE_Close"] + df["PE_Close"]
df["Regime"] = np.where(df["Date"] >= "2025-09-01", "Post", "Pre")

# Calculate TDTE
unique_dates = df["Date"].drop_duplicates().reset_index(drop=True)
date_index = {date: i for i, date in enumerate(unique_dates)}
df["TDTE"] = df.apply(lambda r: date_index.get(r["Expiry"], np.nan) - date_index.get(r["Date"], np.nan), axis=1)
df["Daily_Decay"] = df.groupby("Expiry")["Straddle"].pct_change(fill_method=None) * 100

print("=== STATISTICAL SIGNIFICANCE TESTS (H1 & H2) ===\n")

# H1: Compare decay at TDTE 1, 2, and 3
for tdte in [3, 2, 1, 0]:
    pre_vals = df[(df["TDTE"] == tdte) & (df["Regime"] == "Pre")]["Daily_Decay"].dropna()
    post_vals = df[(df["TDTE"] == tdte) & (df["Regime"] == "Post")]["Daily_Decay"].dropna()
    
    if len(pre_vals) > 1 and len(post_vals) > 1:
        t_stat, p_val = stats.ttest_ind(pre_vals, post_vals, equal_var=False)
        sig = "YES (Significant)" if p_val < 0.05 else "NO (Not Significant)"
        print(f"TDTE {tdte}: Pre mean = {pre_vals.mean():.2f}%, Post mean = {post_vals.mean():.2f}%")
        print(f"   -> p-value = {p_val:.4f} | Significant? {sig}\n")

# H2: Compare Monday decay (Weekend decay shift)
df["Weekday"] = df["Date"].dt.day_name()
mon_pre = df[(df["Weekday"] == "Monday") & (df["Regime"] == "Pre")]["Daily_Decay"].dropna()
mon_post = df[(df["Weekday"] == "Monday") & (df["Regime"] == "Post")]["Daily_Decay"].dropna()

t_stat, p_val = stats.ttest_ind(mon_pre, mon_post, equal_var=False)
print(f"Monday Weekend Decay: Pre mean = {mon_pre.mean():.2f}%, Post mean = {mon_post.mean():.2f}%")
print(f"   -> p-value = {p_val:.4f}")
print(f"   -> Significant? {'YES' if p_val < 0.05 else 'NO'}")

input("\nPress Enter to close...")