"""
download_bhavcopy.py - downloads the NSE daily F&O bhavcopy zip files for you, automatically.

USAGE (in a terminal, from the folder where this file is):
    python download_bhavcopy.py 2024-12-02 2026-12-04
(start date, then end date, as YYYY-MM-DD)

- Saves the zips into a folder called  bhavcopy
- Skips weekends, and skips files you already have (safe to stop and re-run any time)
- A "404 not found" just means that day was a market holiday - it is normal.
- If many days fail with other errors, wait 10 minutes and re-run; or download those
  few days by hand from nseindia.com > All Reports > Derivatives.
No extra installs needed (uses only Python's built-in tools).
"""
import sys, os, time, datetime as dt, urllib.request, urllib.error

if len(sys.argv) != 3:
    sys.exit("Usage: python download_bhavcopy.py START END   e.g.  python download_bhavcopy.py 2024-12-02 2026-12-04")
start = dt.date.fromisoformat(sys.argv[1]); end = dt.date.fromisoformat(sys.argv[2])
os.makedirs("bhavcopy", exist_ok=True)
URL = "https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{d}_F_0000.csv.zip"
HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:98.0) Gecko/20100101 Firefox/98.0"}

ok = hol = fail = have = 0; failed = []
d = start
while d <= end:
    if d.weekday() < 5:
        path = os.path.join("bhavcopy", f"BhavCopy_FO_{d:%Y%m%d}.zip")
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            have += 1
        else:
            for attempt in range(3):
                try:
                    req = urllib.request.Request(URL.format(d=f"{d:%Y%m%d}"), headers=HEAD)
                    data = urllib.request.urlopen(req, timeout=30).read()
                    open(path, "wb").write(data); ok += 1; break
                except urllib.error.HTTPError as e:
                    if e.code == 404: hol += 1; break          # holiday / no trading
                    time.sleep(3)
                except Exception:
                    time.sleep(3)
            else:
                fail += 1; failed.append(str(d))
            time.sleep(0.7)                                       # be polite to NSE's server
        if (ok + hol + fail + have) % 25 == 0:
            print(f"...at {d}: downloaded {ok}, already had {have}, holidays {hol}, failed {fail}")
    d += dt.timedelta(days=1)
print(f"\nFINISHED. Downloaded {ok}, already had {have}, holidays/no-file {hol}, failed {fail}.")
if failed: print("Failed dates (re-run the script, or download by hand):", ", ".join(failed))
