"""Fixed-strike robustness check for the Nifty weekly-options expiry study.

Place this script anywhere inside the research project. It looks for the ATM panel
and Bhavcopy folder in the project root, then writes an Excel workbook to
results/robustness/fixed_strike_results.xlsx.

Expected ATM panel columns: Date, Expiry, ATM_Strike
Expected UDiFF Bhavcopy columns: TradDt, TckrSymb, FinInstrmTp, XpryDt,
                                 StrkPric, OptnTp, ClsPric
"""
from __future__ import annotations

import sys
import traceback
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


ATM_FILENAME = "nifty_atm_straddle.csv"
POST_CHANGE_DATE = pd.Timestamp("2025-09-01")
COL = {
    "date": "TradDt",
    "symbol": "TckrSymb",
    "instrument": "FinInstrmTp",
    "expiry": "XpryDt",
    "strike": "StrkPric",
    "option": "OptnTp",
    "close": "ClsPric",
}


def locate_project() -> tuple[Path, Path, Path]:
    """Find the project root, ATM panel, and Bhavcopy folder without relying on cwd."""
    script_dir = Path(__file__).resolve().parent
    cwd = Path.cwd().resolve()
    search_dirs = []
    for base in (script_dir, cwd):
        for p in (base, *base.parents):
            if p not in search_dirs:
                search_dirs.append(p)

    atm_candidates = []
    for root in search_dirs:
        atm_candidates.extend([
            root / ATM_FILENAME,
            root / "data" / "processed" / ATM_FILENAME,
        ])
    atm_path = next((p for p in atm_candidates if p.is_file()), None)
    if atm_path is None:
        checked = "\n".join(str(p) for p in atm_candidates[:12])
        raise FileNotFoundError(
            f"Could not find {ATM_FILENAME}. Put it in the project root or in "
            f"data/processed/. Locations checked include:\n{checked}"
        )

    # If ATM file is in data/processed, its project root is two levels up.
    project_root = atm_path.parent.parent.parent if atm_path.parent.name == "processed" else atm_path.parent

    bhav_candidates = [
        project_root / "bhavcopy",
        project_root / "data" / "raw" / "bhavcopy",
        project_root / "data" / "bhavcopy",
        script_dir / "bhavcopy",
        cwd / "bhavcopy",
    ]
    bhav_dir = next((p for p in bhav_candidates if p.is_dir()), None)
    if bhav_dir is None:
        checked = "\n".join(str(p) for p in bhav_candidates)
        raise FileNotFoundError(
            "Could not find the Bhavcopy folder. Put all your NSE .zip/.csv files "
            f"inside a folder named 'bhavcopy'. Locations checked:\n{checked}"
        )
    return project_root, atm_path, bhav_dir


def read_bhavcopy(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if not csv_names:
                raise ValueError("ZIP file contains no CSV")
            # NSE Bhavcopy ZIPs normally contain one data CSV.
            with zf.open(csv_names[0]) as stream:
                return pd.read_csv(stream, low_memory=False)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, low_memory=False)
    raise ValueError("Unsupported file type")


def safe_mean(values: pd.Series) -> float:
    return float(values.mean()) if len(values) else float("nan")


def run() -> Path:
    project_root, atm_path, bhav_dir = locate_project()
    output_path = project_root / "results" / "robustness" / "fixed_strike_results.xlsx"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Project folder : {project_root}")
    print(f"ATM data       : {atm_path}")
    print(f"Bhavcopy folder: {bhav_dir}")
    print("Loading ATM panel...")

    atm = pd.read_csv(atm_path)
    atm.columns = [str(c).replace("\ufeff", "").strip() for c in atm.columns]
    required_atm = {"Date", "Expiry", "ATM_Strike"}
    missing_atm = required_atm - set(atm.columns)
    if missing_atm:
        raise ValueError(f"ATM panel is missing column(s): {', '.join(sorted(missing_atm))}")

    atm["Date"] = pd.to_datetime(atm["Date"], errors="coerce").dt.normalize()
    atm["Expiry"] = pd.to_datetime(atm["Expiry"], errors="coerce").dt.normalize()
    atm["ATM_Strike"] = pd.to_numeric(atm["ATM_Strike"], errors="coerce")
    atm = atm.dropna(subset=["Date", "Expiry", "ATM_Strike"]).sort_values("Date").copy()
    if atm.empty:
        raise ValueError("ATM panel has no usable rows after parsing Date, Expiry, and ATM_Strike.")

    opening = (
        atm.groupby("Expiry", as_index=False, sort=True)
        .first()[["Expiry", "ATM_Strike"]]
        .rename(columns={"ATM_Strike": "Fixed_Strike"})
    )
    opening["Fixed_Strike"] = pd.to_numeric(opening["Fixed_Strike"], errors="coerce").round(2)
    k_map = dict(zip(opening["Expiry"], opening["Fixed_Strike"]))

    paths = sorted([p for p in bhav_dir.iterdir() if p.suffix.lower() in {".zip", ".csv"}])
    if not paths:
        raise FileNotFoundError(f"No .zip or .csv Bhavcopy files found in {bhav_dir}")

    rows: list[dict] = []
    audit: list[dict] = []
    print(f"Found {len(paths):,} Bhavcopy files. Processing...")

    for i, path in enumerate(paths, start=1):
        entry = {"File": path.name, "Status": "Skipped", "Rows_Read": 0,
                 "NIFTY_IDO_Rows": 0, "Fixed_Straddle_Found": 0, "Message": ""}
        try:
            df = read_bhavcopy(path)
            entry["Rows_Read"] = len(df)
            df.columns = [str(c).replace("\ufeff", "").strip() for c in df.columns]
            missing = set(COL.values()) - set(df.columns)
            if missing:
                raise ValueError(f"Missing UDiFF column(s): {', '.join(sorted(missing))}")

            # Retain the instrument filter used in the original analysis script.
            mask = (
                df[COL["symbol"]].astype(str).str.strip().str.upper().eq("NIFTY")
                & df[COL["instrument"]].astype(str).str.strip().str.upper().eq("IDO")
            )
            df = df.loc[mask].copy()
            entry["NIFTY_IDO_Rows"] = len(df)
            if df.empty:
                entry["Message"] = "No NIFTY rows with FinInstrmTp=IDO"
                audit.append(entry)
                continue

            df[COL["date"]] = pd.to_datetime(df[COL["date"]], errors="coerce").dt.normalize()
            df[COL["expiry"]] = pd.to_datetime(df[COL["expiry"]], errors="coerce").dt.normalize()
            df[COL["strike"]] = pd.to_numeric(df[COL["strike"]], errors="coerce").round(2)
            df[COL["close"]] = pd.to_numeric(df[COL["close"]], errors="coerce")
            df[COL["option"]] = df[COL["option"]].astype(str).str.strip().str.upper()
            df = df.dropna(subset=[COL["date"], COL["expiry"], COL["strike"], COL["close"]])
            if df.empty:
                entry["Message"] = "NIFTY IDO rows had no usable dates, strikes, or closing prices"
                audit.append(entry)
                continue

            # One Bhavcopy file should represent one trading date. Use each date
            # present in the file so this also handles a file containing multiple dates.
            for day, day_df in df.groupby(COL["date"]):
                eligible = day_df[day_df[COL["expiry"]] >= day]
                if eligible.empty:
                    continue
                expiry = eligible[COL["expiry"]].min()
                if expiry not in k_map:
                    continue
                strike = k_map[expiry]
                same_contract = eligible[
                    (eligible[COL["expiry"]] == expiry)
                    & (eligible[COL["strike"]].round(2) == strike)
                ]
                ce = same_contract.loc[same_contract[COL["option"]] == "CE", COL["close"]]
                pe = same_contract.loc[same_contract[COL["option"]] == "PE", COL["close"]]
                if not ce.empty and not pe.empty:
                    rows.append({
                        "Date": day,
                        "Expiry": expiry,
                        "Fixed_Strike": strike,
                        "Fixed_CE_Close": float(ce.iloc[0]),
                        "Fixed_PE_Close": float(pe.iloc[0]),
                        "Fixed_Straddle": float(ce.iloc[0]) + float(pe.iloc[0]),
                        "Source_File": path.name,
                    })
                    entry["Fixed_Straddle_Found"] += 1

            if entry["Fixed_Straddle_Found"]:
                entry["Status"] = "Matched"
                entry["Message"] = "Fixed-strike CE and PE prices found"
            else:
                entry["Message"] = "No matching expiry/strike CE+PE pair found"
        except Exception as exc:
            entry["Status"] = "Error"
            entry["Message"] = f"{type(exc).__name__}: {exc}"
        audit.append(entry)
        if i % 25 == 0 or i == len(paths):
            print(f"  Processed {i:,}/{len(paths):,} files; matched observations so far: {len(rows):,}")

    fix_df = pd.DataFrame(rows)
    if not fix_df.empty:
        fix_df["Date"] = pd.to_datetime(fix_df["Date"]).dt.normalize()
        fix_df["Expiry"] = pd.to_datetime(fix_df["Expiry"]).dt.normalize()
        fix_df = fix_df.sort_values(["Date", "Expiry"]).drop_duplicates(["Date", "Expiry"], keep="first")

    # Use the complete trading-date calendar from the ATM panel, not only dates
    # on which the fixed-strike contract was successfully found.
    trading_dates = sorted(atm["Date"].dropna().unique())
    date_index = {pd.Timestamp(d): i for i, d in enumerate(trading_dates)}

    if fix_df.empty:
        m = pd.DataFrame(columns=["Date", "Expiry", "Fixed_Strike", "Fixed_CE_Close",
                                  "Fixed_PE_Close", "Fixed_Straddle", "Source_File",
                                  "Post", "Standard", "TDTE", "Fixed_Chg"])
        summary = pd.DataFrame(columns=["TDTE", "N_Thu", "N_Tue", "Mean_Thu_pct", "Mean_Tue_pct",
                                        "Diff_Tue_minus_Thu_pp", "Welch_p", "Mann_Whitney_p"])
    else:
        m = atm[["Date", "Expiry"]].drop_duplicates().merge(fix_df, on=["Date", "Expiry"], how="inner")
        m["Post"] = (m["Expiry"] >= POST_CHANGE_DATE).astype(int)
        m["Standard"] = (
            ((m["Post"] == 0) & (m["Expiry"].dt.weekday == 3))
            | ((m["Post"] == 1) & (m["Expiry"].dt.weekday == 1))
        )
        m["TDTE"] = [
            date_index.get(pd.Timestamp(e), np.nan) - date_index.get(pd.Timestamp(d), np.nan)
            if pd.Timestamp(e) in date_index and pd.Timestamp(d) in date_index else np.nan
            for d, e in zip(m["Date"], m["Expiry"])
        ]
        m = m.sort_values(["Expiry", "Date"]).copy()
        m["Fixed_Chg"] = m.groupby("Expiry")["Fixed_Straddle"].pct_change(fill_method=None) * 100

        standard = m[m["Standard"]].copy()
        summary_rows = []
        for t in (3, 2, 1, 0):
            thu = standard.loc[(standard["TDTE"] == t) & (standard["Post"] == 0), "Fixed_Chg"].dropna()
            tue = standard.loc[(standard["TDTE"] == t) & (standard["Post"] == 1), "Fixed_Chg"].dropna()
            if len(thu) > 0 and len(tue) > 0:
                welch_p = float(stats.ttest_ind(tue, thu, equal_var=False, nan_policy="omit").pvalue)
                mw_p = float(stats.mannwhitneyu(tue, thu, alternative="two-sided").pvalue)
            else:
                welch_p = float("nan")
                mw_p = float("nan")
            mean_thu = safe_mean(thu)
            mean_tue = safe_mean(tue)
            summary_rows.append({
                "TDTE": t,
                "N_Thu": len(thu),
                "N_Tue": len(tue),
                "Mean_Thu_pct": mean_thu,
                "Mean_Tue_pct": mean_tue,
                "Diff_Tue_minus_Thu_pp": mean_tue - mean_thu if len(thu) and len(tue) else np.nan,
                "Welch_p": welch_p,
                "Mann_Whitney_p": mw_p,
            })
        summary = pd.DataFrame(summary_rows)

    run_info = pd.DataFrame([
        {"Item": "ATM panel", "Value": str(atm_path)},
        {"Item": "Bhavcopy folder", "Value": str(bhav_dir)},
        {"Item": "Bhavcopy files discovered", "Value": len(paths)},
        {"Item": "Bhavcopy files with matched observations", "Value": sum(a["Status"] == "Matched" for a in audit)},
        {"Item": "Bhavcopy files with errors", "Value": sum(a["Status"] == "Error" for a in audit)},
        {"Item": "Fixed-strike observations", "Value": len(fix_df)},
        {"Item": "Post-change threshold", "Value": str(POST_CHANGE_DATE.date())},
        {"Item": "Instrument filter", "Value": "FinInstrmTp == IDO (same as supplied script)"},
        {"Item": "TDTE calendar", "Value": "All trading dates in the ATM panel"},
        {"Item": "Note", "Value": "This workbook is a robustness check; inspect File_Audit and Methodology before using results."},
    ])
    methodology = pd.DataFrame({"Methodology": [
        "The opening ATM_Strike for each expiry cycle is held fixed throughout that cycle.",
        "For each trading date, the script selects the nearest unexpired NIFTY IDO expiry and retrieves CE and PE closing prices at that cycle's fixed strike.",
        "Fixed_Straddle = Fixed_CE_Close + Fixed_PE_Close.",
        "Fixed_Chg is the percentage change in that fixed-strike straddle from the previous observed trading date for the same expiry.",
        "TDTE is calculated using the complete trading-date calendar in the ATM panel.",
        "Standard cycles are Thursday expiries before 2025-09-01 and Tuesday expiries from 2025-09-01 onward, matching the supplied script's rule.",
        "The instrument filter FinInstrmTp == IDO is retained from the supplied script and should be verified against the Bhavcopy files.",
        "The Welch and Mann-Whitney tests compare the fixed-strike percentage changes between pre-change Thursday and post-change Tuesday standard cycles.",
        "This is not a causal estimate. Daily option prices also reflect underlying-price moves, implied volatility, and changing moneyness.",
    ]})

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Summary", index=False)
        m.to_excel(writer, sheet_name="Daily_Data", index=False)
        opening.to_excel(writer, sheet_name="Opening_Strikes", index=False)
        pd.DataFrame(audit).to_excel(writer, sheet_name="File_Audit", index=False)
        run_info.to_excel(writer, sheet_name="Run_Info", index=False)
        methodology.to_excel(writer, sheet_name="Methodology", index=False)

    log_path = output_path.with_suffix(".log.txt")
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"Workbook: {output_path}\n")
        log.write(f"ATM panel: {atm_path}\nBhavcopy folder: {bhav_dir}\n")
        log.write(f"Files: {len(paths)}; matched files: {sum(a['Status'] == 'Matched' for a in audit)}; observations: {len(fix_df)}\n\n")
        for entry in audit:
            if entry["Status"] != "Matched":
                log.write(f"{entry['Status']} | {entry['File']} | {entry['Message']}\n")

    print("\nFinished.")
    print(f"Fixed-strike observations: {len(fix_df):,}")
    print(f"Excel workbook saved to: {output_path}")
    print(f"Run log saved to       : {log_path}")
    if fix_df.empty:
        print("WARNING: No fixed-strike observations were matched. Open the File_Audit sheet and the .log.txt file.")
    return output_path


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        print("\nTHE SCRIPT STOPPED WITH AN ERROR")
        print(f"{type(exc).__name__}: {exc}")
        print("\nFull traceback:")
        traceback.print_exc()
        print("\nFix the error shown above and run the script again.")
        if sys.stdin.isatty():
            input("\nPress Enter to close this window...")
        sys.exit(1)
    else:
        if sys.stdin.isatty():
            input("\nPress Enter to close this window...")
