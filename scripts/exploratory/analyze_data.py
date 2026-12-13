import pandas as pd
import numpy as np

# 1. Load the data
df = pd.read_csv("nifty_atm_straddle.csv")
df["Date"] = pd.to_datetime(df["Date"])
df["Expiry"] = pd.to_datetime(df["Expiry"])
df = df.sort_values("Date").reset_index(drop=True)

# 2. Calculate basic metrics
df["Straddle"] = df["CE_Close"] + df["PE_Close"]
df["Straddle_Pct"] = (df["Straddle"] / df["Spot"]) * 100
df["Regime"] = np.where(df["Date"] >= "2025-09-01", "Post (Tuesday)", "Pre (Thursday)")

# 3. Calculate TDTE (Trading Days To Expiry)
unique_dates = df["Date"].drop_duplicates().reset_index(drop=True)
date_index = {date: i for i, date in enumerate(unique_dates)}

def get_tdte(row):
    if row["Expiry"] not in date_index:
        return np.nan
    return date_index[row["Expiry"]] - date_index[row["Date"]]

df["TDTE"] = df.apply(get_tdte, axis=1)

# 4. Calculate Daily Decay
df["Daily_Decay"] = df.groupby("Expiry")["Straddle"].pct_change(fill_method=None) * 100
df["Benchmark_Decay"] = (np.sqrt(df["TDTE"] / (df["TDTE"] + 1)) - 1) * 100

# --- BUILD THE TABLES ---
t1 = df.groupby(["TDTE", "Regime"]).agg(
    Days=("Daily_Decay", "count"),
    Avg_Decay=("Daily_Decay", "mean"),
    Benchmark=("Benchmark_Decay", "mean")
).unstack()

df["Weekday"] = df["Date"].dt.day_name()
weekday_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
t2 = df.groupby(["Weekday", "Regime"])["Daily_Decay"].mean().unstack().reindex(weekday_order)

# Print to screen
print("\n=== TABLE 1: DECAY BY TDTE ===")
print(t1.round(2))

print("\n=== TABLE 2: DECAY BY WEEKDAY ===")
print(t2.round(2))

# --- THIS IS THE MAGIC LINE THAT KEEPS THE WINDOW OPEN ---
input("\nCopy the tables above, then press Enter to close this window...")