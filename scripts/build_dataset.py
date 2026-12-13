"""
build_dataset.py  -  turns NSE daily F&O bhavcopy files into one clean table
of Nifty ATM weekly straddle prices (one row per trading day).

HOW TO USE (see the guide doc):
  1. Put all downloaded bhavcopy files (.zip or .csv) in a folder called  bhavcopy
  2. In a terminal:   python build_dataset.py bhavcopy
  3. It creates  nifty_atm_straddle.csv   -> paste into the Data sheet of the Excel file.

What it does for each trading day:
  - keeps only NIFTY index options (not Bank Nifty, not stocks)
  - takes the NEAREST expiry on/after that day (the current weekly contract)
  - finds the ATM strike (strike closest to the Nifty level that day)
  - records the closing price of that strike's Call (CE) and Put (PE)
"""
import sys, glob, os, zipfile, io
import pandas as pd

folder = sys.argv[1] if len(sys.argv) > 1 else "bhavcopy"
files = sorted(glob.glob(os.path.join(folder, "*")))
if not files:
    sys.exit(f"No files found in folder '{folder}'")

# Column names in the NSE UDiFF bhavcopy. If NSE renames any, edit ONLY this block.
C = dict(date="TradDt", sym="TckrSymb", inst="FinInstrmTp", exp="XpryDt",
         strike="StrkPric", opt="OptnTp", close="ClsPric", under="UndrlygPric")

rows, skipped = [], []
for f in files:
    try:
        if f.lower().endswith(".zip"):
            with zipfile.ZipFile(f) as z:
                name = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
                df = pd.read_csv(z.open(name))
        elif f.lower().endswith(".csv"):
            df = pd.read_csv(f)
        else:
            continue
        df.columns = [c.strip() for c in df.columns]
        df = df[(df[C["sym"]].astype(str).str.strip() == "NIFTY") &
                (df[C["inst"]].astype(str).str.strip() == "IDO")].copy()   # IDO = index option
        if df.empty:
            skipped.append((f, "no NIFTY index options found")); continue
        df[C["date"]] = pd.to_datetime(df[C["date"]])
        df[C["exp"]] = pd.to_datetime(df[C["exp"]])
        day = df[C["date"]].iloc[0]
        df = df[df[C["exp"]] >= day]
        exp = df[C["exp"]].min()                       # nearest expiry = current weekly
        d = df[df[C["exp"]] == exp]
        ce = d[d[C["opt"]] == "CE"].set_index(C["strike"])[C["close"]]
        pe = d[d[C["opt"]] == "PE"].set_index(C["strike"])[C["close"]]
        both = ce.index.intersection(pe.index)
        ce, pe = ce.loc[both], pe.loc[both]
        und = pd.to_numeric(d[C["under"]], errors="coerce").dropna()
        if len(und):
            spot = float(und.iloc[0])
            k = both[abs(both - spot).argmin()]
        else:                                          # fallback: put-call parity
            k = (ce - pe).abs().idxmin(); spot = k + ce[k] - pe[k]
        rows.append(dict(Date=day.date(), Expiry=exp.date(), Spot=round(spot, 2),
                         ATM_Strike=k, CE_Close=float(ce[k]), PE_Close=float(pe[k])))
    except Exception as e:
        skipped.append((f, str(e)))

out = pd.DataFrame(rows).sort_values("Date").drop_duplicates("Date")
# drop the unfinished last week: keep only expiries that are inside our data
last_day = pd.to_datetime(out["Date"]).max()
out = out[pd.to_datetime(out["Expiry"]) <= last_day]
out.to_csv("nifty_atm_straddle.csv", index=False)
print(f"Done: {len(out)} trading days saved to nifty_atm_straddle.csv")
if skipped:
    print(f"\n{len(skipped)} file(s) skipped:")
    for f, why in skipped[:15]: print("  ", os.path.basename(f), "->", why)
# quick sanity checks
if len(out):
    s = out.CE_Close + out.PE_Close
    print("\nSanity check: straddle price min/avg/max =", round(s.min(),1), round(s.mean(),1), round(s.max(),1))
    print("Rows with zero price (illiquid or bad data):", int((s <= 0).sum()))
