"""Fixed-strike robustness check for the Nifty weekly-options expiry study.

Inputs:
  - data/processed/nifty_atm_straddle.csv
  - NSE F&O Bhavcopy .csv/.zip files in ./bhavcopy/

Output:
  - results/robustness/fixed_strike_results.xlsx
  - results/robustness/fixed_strike_results.log.txt

The opening ATM strike for each expiry cycle is held constant through that cycle.
Daily percentage changes are calculated only across consecutive trading dates in
the processed ATM panel calendar. Missing sessions are never bridged.
"""
from __future__ import annotations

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
    """Locate project root, processed ATM panel, and local Bhavcopy folder."""
    script_dir = Path(__file__).resolve().parent
    cwd = Path.cwd().resolve()
    search_dirs: list[Path] = []
    for base in (script_dir, cwd):
        for parent in (base, *base.parents):
            if parent not in search_dirs:
                search_dirs.append(parent)

    atm_candidates: list[Path] = []
    for root in search_dirs:
        atm_candidates.extend([
            root / "data" / "processed" / ATM_FILENAME,
            root / ATM_FILENAME,
        ])

    atm_path = next((p for p in atm_candidates if p.is_file()), None)
    if atm_path is None:
        checked = "\n".join(str(p) for p in atm_candidates[:15])
        raise FileNotFoundError(
            f"Could not find {ATM_FILENAME}. Expected it in data/processed/ "
            f"or the project root. Checked:\n{checked}"
        )

    # The normal repository location is <root>/data/processed/file.csv.
    if atm_path.parent.name == "processed" and atm_path.parent.parent.name == "data":
        project_root = atm_path.parent.parent.parent
    else:
        project_root = atm_path.parent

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
            "Could not find a folder named 'bhavcopy'. Put the NSE .csv/.zip "
            f"files there. Checked:\n{checked}"
        )
    return project_root, atm_path, bhav_dir


def read_bhavcopy(path: Path) -> pd.DataFrame:
    """Read a CSV or the first CSV member of a Bhavcopy ZIP archive."""
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            csv_names = [name for name in archive.namelist()
                         if name.lower().endswith(".csv")]
            if not csv_names:
                raise ValueError("ZIP archive contains no CSV file")
            with archive.open(csv_names[0]) as stream:
                return pd.read_csv(stream, low_memory=False)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, low_memory=False)
    raise ValueError(f"Unsupported input file type: {path.suffix}")


def safe_mean(values: pd.Series) -> float:
    return float(values.mean()) if len(values) else float("nan")


def load_atm_panel(path: Path) -> pd.DataFrame:
    atm = pd.read_csv(path, encoding="utf-8-sig")
    atm.columns = [str(c).replace("\ufeff", "").strip() for c in atm.columns]
    required = {"Date", "Expiry", "ATM_Strike"}
    missing = required - set(atm.columns)
    if missing:
        raise ValueError(f"ATM panel missing required columns: {sorted(missing)}")

    atm["Date"] = pd.to_datetime(atm["Date"], errors="coerce").dt.normalize()
    atm["Expiry"] = pd.to_datetime(atm["Expiry"], errors="coerce").dt.normalize()
    atm["ATM_Strike"] = pd.to_numeric(atm["ATM_Strike"], errors="coerce")
    atm = atm.dropna(subset=["Date", "Expiry", "ATM_Strike"]).copy()
    atm = atm.sort_values(["Expiry", "Date"]).reset_index(drop=True)

    if atm.empty:
        raise ValueError("ATM panel contains no usable rows.")
    if atm.duplicated(["Date"]).any():
        duplicates = atm.loc[atm.duplicated(["Date"], keep=False), "Date"].dt.strftime("%Y-%m-%d").unique()
        raise ValueError(
            "Expected one ATM panel row per trading date. Duplicate date(s): "
            + ", ".join(duplicates[:10])
        )
    return atm


def main() -> Path:
    project_root, atm_path, bhav_dir = locate_project()
    output_path = project_root / "results" / "robustness" / "fixed_strike_results.xlsx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    log_path = output_path.with_suffix(".log.txt")

    print(f"Project root   : {project_root}")
    print(f"ATM panel      : {atm_path}")
    print(f"Bhavcopy folder: {bhav_dir}")

    atm = load_atm_panel(atm_path)

    # The first trading-date ATM strike in each expiry cycle is the opening strike.
    opening = (
        atm.sort_values(["Expiry", "Date"])
        .groupby("Expiry", as_index=False)
        .first()[["Expiry", "Date", "ATM_Strike"]]
        .rename(columns={"Date": "Opening_Date", "ATM_Strike": "Fixed_Strike"})
    )
    opening["Fixed_Strike"] = opening["Fixed_Strike"].round(2)
    strike_map = dict(zip(opening["Expiry"], opening["Fixed_Strike"]))

    trading_dates = sorted(pd.Timestamp(x) for x in atm["Date"].unique())
    date_index = {date: index for index, date in enumerate(trading_dates)}

    paths = sorted(p for p in bhav_dir.iterdir()
                   if p.is_file() and p.suffix.lower() in {".csv", ".zip"})
    if not paths:
        raise FileNotFoundError(f"No .csv or .zip Bhavcopy files found in {bhav_dir}")

    matched_rows: list[dict] = []
    audit: list[dict] = []
    print(f"Found {len(paths):,} Bhavcopy files. Processing...")

    for file_no, path in enumerate(paths, start=1):
        audit_row = {
            "File": path.name,
            "Status": "Skipped",
            "Rows_Read": 0,
            "NIFTY_IDO_Rows": 0,
            "Fixed_Straddle_Found": 0,
            "Message": "",
        }
        try:
            frame = read_bhavcopy(path)
            audit_row["Rows_Read"] = len(frame)
            frame.columns = [str(c).replace("\ufeff", "").strip() for c in frame.columns]
            missing = set(COL.values()) - set(frame.columns)
            if missing:
                raise ValueError(f"Missing UDiFF column(s): {sorted(missing)}")

            # Retain the instrument filter used in the supplied research workflow.
            mask = (
                frame[COL["symbol"]].astype(str).str.strip().str.upper().eq("NIFTY")
                & frame[COL["instrument"]].astype(str).str.strip().str.upper().eq("IDO")
            )
            frame = frame.loc[mask].copy()
            audit_row["NIFTY_IDO_Rows"] = len(frame)

            if frame.empty:
                audit_row["Message"] = "No NIFTY rows with FinInstrmTp=IDO"
                audit.append(audit_row)
                continue

            frame[COL["date"]] = pd.to_datetime(frame[COL["date"]], errors="coerce").dt.normalize()
            frame[COL["expiry"]] = pd.to_datetime(frame[COL["expiry"]], errors="coerce").dt.normalize()
            frame[COL["strike"]] = pd.to_numeric(frame[COL["strike"]], errors="coerce").round(2)
            frame[COL["close"]] = pd.to_numeric(frame[COL["close"]], errors="coerce")
            frame[COL["option"]] = frame[COL["option"]].astype(str).str.strip().str.upper()
            frame = frame.dropna(subset=[
                COL["date"], COL["expiry"], COL["strike"], COL["close"]
            ])

            for day, day_frame in frame.groupby(COL["date"], sort=True):
                day = pd.Timestamp(day)
                if day not in date_index:
                    continue

                eligible = day_frame.loc[day_frame[COL["expiry"]] >= day]
                if eligible.empty:
                    continue

                expiry = eligible[COL["expiry"]].min()
                if expiry not in strike_map:
                    continue

                fixed_strike = strike_map[expiry]
                pair = eligible.loc[
                    (eligible[COL["expiry"]] == expiry)
                    & (eligible[COL["strike"]] == fixed_strike)
                ]
                ce = pair.loc[pair[COL["option"]] == "CE", COL["close"]]
                pe = pair.loc[pair[COL["option"]] == "PE", COL["close"]]

                if ce.empty or pe.empty:
                    continue

                # If duplicate rows exist for the same contract, do not silently
                # choose one: flag the ambiguity for audit and skip that pair.
                if len(ce) != 1 or len(pe) != 1:
                    audit_row["Message"] = (
                        f"Ambiguous duplicate CE/PE records on {day.date()} "
                        f"for expiry {expiry.date()} strike {fixed_strike}"
                    )
                    continue

                matched_rows.append({
                    "Date": day,
                    "Expiry": expiry,
                    "Fixed_Strike": fixed_strike,
                    "Fixed_CE_Close": float(ce.iloc[0]),
                    "Fixed_PE_Close": float(pe.iloc[0]),
                    "Fixed_Straddle": float(ce.iloc[0] + pe.iloc[0]),
                    "Source_File": path.name,
                })
                audit_row["Fixed_Straddle_Found"] += 1

            if audit_row["Fixed_Straddle_Found"]:
                audit_row["Status"] = "Matched"
                if not audit_row["Message"]:
                    audit_row["Message"] = "Fixed-strike CE and PE prices found"
            elif not audit_row["Message"]:
                audit_row["Message"] = "No matching expiry/strike CE+PE pair found"

        except Exception as exc:
            audit_row["Status"] = "Error"
            audit_row["Message"] = f"{type(exc).__name__}: {exc}"

        audit.append(audit_row)
        if file_no % 25 == 0 or file_no == len(paths):
            print(
                f"Processed {file_no:,}/{len(paths):,}; "
                f"matched observations so far: {len(matched_rows):,}"
            )

    fixed = pd.DataFrame(matched_rows)
    if fixed.empty:
        raise RuntimeError(
            "No fixed-strike observations were matched. Review the File_Audit "
            "sheet/log and confirm the Bhavcopy folder and column schema."
        )

    fixed["Date"] = pd.to_datetime(fixed["Date"]).dt.normalize()
    fixed["Expiry"] = pd.to_datetime(fixed["Expiry"]).dt.normalize()

    # Do not silently retain one of multiple observations for a date/expiry.
    duplicate_keys = fixed.duplicated(["Date", "Expiry"], keep=False)
    if duplicate_keys.any():
        bad = fixed.loc[duplicate_keys, ["Date", "Expiry", "Source_File"]]
        raise ValueError(
            "Duplicate fixed-strike observations found for Date/Expiry. "
            "Inspect the source archives for duplicate files/records:\n"
            + bad.head(15).to_string(index=False)
        )

    # Merge against the complete ATM panel calendar, preserving dates without matches.
    panel = atm[["Date", "Expiry"]].merge(
        fixed, on=["Date", "Expiry"], how="left", validate="one_to_one"
    )
    panel["Post"] = (panel["Expiry"] >= POST_CHANGE_DATE).astype(int)
    panel["Standard"] = (
        ((panel["Post"] == 0) & (panel["Expiry"].dt.weekday == 3))
        | ((panel["Post"] == 1) & (panel["Expiry"].dt.weekday == 1))
    )
    panel["TDTE"] = [
        date_index[pd.Timestamp(expiry)] - date_index[pd.Timestamp(day)]
        if pd.Timestamp(expiry) in date_index and pd.Timestamp(day) in date_index
        else np.nan
        for day, expiry in zip(panel["Date"], panel["Expiry"])
    ]

    panel = panel.sort_values(["Expiry", "Date"]).copy()
    panel["Trading_Date_Index"] = panel["Date"].map(date_index)
    panel["Previous_Trading_Date_Index"] = (
        panel.groupby("Expiry")["Trading_Date_Index"].shift(1)
    )
    panel["Trading_Day_Gap"] = (
        panel["Trading_Date_Index"] - panel["Previous_Trading_Date_Index"]
    )
    panel["Fixed_Chg"] = (
        panel.groupby("Expiry")["Fixed_Straddle"]
        .pct_change(fill_method=None) * 100
    )
    # pct_change above is only retained when the previous observed fixed-strike
    # price is exactly one trading session earlier. Missing sessions are not bridged.
    panel.loc[panel["Trading_Day_Gap"] != 1, "Fixed_Chg"] = np.nan

    standard = panel.loc[panel["Standard"]].copy()
    summary_rows = []
    for tdte in (3, 2, 1, 0):
        thu = standard.loc[
            (standard["TDTE"] == tdte) & (standard["Post"] == 0), "Fixed_Chg"
        ].dropna()
        tue = standard.loc[
            (standard["TDTE"] == tdte) & (standard["Post"] == 1), "Fixed_Chg"
        ].dropna()

        if len(thu) > 0 and len(tue) > 0:
            welch_p = float(stats.ttest_ind(
                tue, thu, equal_var=False, nan_policy="omit"
            ).pvalue)
            mw_p = float(stats.mannwhitneyu(
                tue, thu, alternative="two-sided"
            ).pvalue)
        else:
            welch_p = float("nan")
            mw_p = float("nan")

        mean_thu = safe_mean(thu)
        mean_tue = safe_mean(tue)
        summary_rows.append({
            "TDTE": tdte,
            "N_Thu": len(thu),
            "N_Tue": len(tue),
            "Mean_Thu_pct": mean_thu,
            "Mean_Tue_pct": mean_tue,
            "Diff_Tue_minus_Thu_pp": (
                mean_tue - mean_thu if len(thu) and len(tue) else np.nan
            ),
            "Welch_p": welch_p,
            "Mann_Whitney_p": mw_p,
        })
    summary = pd.DataFrame(summary_rows)

    audit_df = pd.DataFrame(audit)
    run_info = pd.DataFrame([
        {"Item": "ATM panel", "Value": str(atm_path)},
        {"Item": "Bhavcopy folder", "Value": str(bhav_dir)},
        {"Item": "Bhavcopy files discovered", "Value": len(paths)},
        {"Item": "Bhavcopy files with matched observations",
         "Value": int((audit_df["Status"] == "Matched").sum())},
        {"Item": "Bhavcopy files with errors",
         "Value": int((audit_df["Status"] == "Error").sum())},
        {"Item": "Fixed-strike observations", "Value": len(fixed)},
        {"Item": "ATM panel trading dates", "Value": len(trading_dates)},
        {"Item": "Post-change threshold", "Value": str(POST_CHANGE_DATE.date())},
        {"Item": "Instrument filter", "Value": "TckrSymb=NIFTY and FinInstrmTp=IDO"},
        {"Item": "TDTE calendar", "Value": "Trading dates in the processed ATM panel"},
        {"Item": "Missing-session rule",
         "Value": "Fixed_Chg is missing unless prior matched observation is previous trading date"},
        {"Item": "Note",
         "Value": "Review File_Audit and Daily_Data before interpreting results."},
    ])

    methodology = pd.DataFrame({"Methodology": [
        "The first available ATM_Strike for each expiry cycle is treated as the opening strike.",
        "The opening strike is held constant throughout that expiry cycle.",
        "For each trading date, the script selects the nearest eligible unexpired NIFTY IDO expiry represented in the ATM panel.",
        "CE and PE closing prices are selected at that expiry and the cycle's fixed opening strike.",
        "Fixed_Straddle = Fixed_CE_Close + Fixed_PE_Close.",
        "Fixed_Chg is the percentage change from the previous matched observation for the same expiry, retained only if the observations are on consecutive ATM-panel trading dates.",
        "TDTE is calculated using the complete trading-date calendar in the processed ATM panel.",
        "Standard cycles are Thursday expiries before 2025-09-01 and Tuesday expiries from 2025-09-01 onward.",
        "The instrument filter TckrSymb=NIFTY and FinInstrmTp=IDO is retained from the supplied workflow and should be checked against the source Bhavcopy schema.",
        "Welch and Mann-Whitney tests compare fixed-strike percentage changes between pre-change Thursday and post-change Tuesday standard cycles.",
        "The fixed-strike premium can become ITM or OTM as Nifty moves; the measure is not pure theta and also reflects moneyness, intrinsic value, delta, and implied volatility.",
        "This script does not independently reproduce the paper's separate lagged-India-VIX controlled regression estimates.",
    ]})

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Summary", index=False)
        panel.to_excel(writer, sheet_name="Daily_Data", index=False)
        opening.to_excel(writer, sheet_name="Opening_Strikes", index=False)
        audit_df.to_excel(writer, sheet_name="File_Audit", index=False)
        run_info.to_excel(writer, sheet_name="Run_Info", index=False)
        methodology.to_excel(writer, sheet_name="Methodology", index=False)

    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"Workbook: {output_path}\n")
        log.write(f"ATM panel: {atm_path}\nBhavcopy folder: {bhav_dir}\n")
        log.write(
            f"Files discovered: {len(paths)}; "
            f"matched files: {(audit_df['Status'] == 'Matched').sum()}; "
            f"files with errors: {(audit_df['Status'] == 'Error').sum()}; "
            f"matched observations: {len(fixed)}\n\n"
        )
        for item in audit:
            if item["Status"] != "Matched" or item["Message"] != "Fixed-strike CE and PE prices found":
                log.write(
                    f"{item['Status']} | {item['File']} | "
                    f"{item['Message']} | matches={item['Fixed_Straddle_Found']}\n"
                )

    print("\nCompleted successfully.")
    print(f"Matched fixed-strike observations: {len(fixed):,}")
    print(f"Workbook: {output_path}")
    print(f"Log:      {log_path}")
    print("\nIMPORTANT: Compare the new Summary sheet with the paper's fixed-strike table.")
    print("If sample sizes or estimates change, investigate the missing-session rule and audit.")
    return output_path


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("\nERROR: The fixed-strike analysis did not complete.")
        traceback.print_exc()
        input("\nPress Enter to close this window...")
        raise
