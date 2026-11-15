"""
Step 1: build the QCEW part of Table B from the BLS zips.

    2005-2018  -> ANNUAL rows   (from *_annual_by_area.zip)
    2019 on    -> QUARTERLY rows (from *_qtrly_by_area.zip), including any 2026 quarters released
Also writes an annual-only panel from every annual zip found.

Run from anywhere:   python scripts/01_build_qcew_panel.py     (paths are relative to table_b/)

Reads : raw/large/*_annual_by_area.zip and raw/large/*_qtrly_by_area.zip   (see raw/README.md)
Writes: output/tableB_mixed.csv, output/tableB_annual.csv, output/suppression_by_year_mixed.csv,
        output/raw_manifest.csv, output/log_build_mixed.txt
"""
import glob
import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]      # the table_b/ folder
RAW_DIR = str(BASE / "raw" / "large")
OUT_DIR = str(BASE / "output")
MANIFEST = []
FIRST_YEAR = 2005
ANNUAL_END = 2018          # last year taken from annual files in the mixed table
INDUSTRIES = {"10": "tot", "23": "23", "238": "238", "44-45": "4445"}
SUFFIXES = list(INDUSTRIES.values())
DEFUNCT = {"51515"}        # Bedford city: absorbed into Bedford County in 2013, only keep its observed years

os.makedirs(OUT_DIR, exist_ok=True)
log_lines = []


def log(msg=""):
    print(msg)
    log_lines.append(str(msg))


COMMON = ["area_fips", "own_code", "industry_code", "agglvl_code", "size_code",
          "year", "disclosure_code", "area_title"]
ANNUAL_COLS = ["annual_avg_estabs_count", "annual_avg_emplvl", "annual_avg_wkly_wage"]
QTR_COLS = ["qtr", "qtrly_estabs", "qtrly_estabs_count", "month1_emplvl", "month2_emplvl",
            "month3_emplvl", "avg_wkly_wage"]
QTR_NEED = ["qtr", "qtrly_estabs", "month1_emplvl", "month2_emplvl", "month3_emplvl", "avg_wkly_wage"]
KEEP = ["fips", "area_title", "year", "qtr", "freq", "industry_code", "agglvl_code",
        "emp", "wage", "estab", "supp"]


def find_zips(pattern):
    found = {}
    for p in glob.glob(os.path.join(RAW_DIR, f"*{pattern}*.zip")):
        m = re.match(r"(\d{4})", os.path.basename(p))
        if m:
            found[int(m.group(1))] = p
    return dict(sorted(found.items()))


def read_zip(zpath, kind):
    """Read the Virginia files in one zip; keep private, all-size, chosen industries."""
    want = set(COMMON + (ANNUAL_COLS if kind == "annual" else QTR_COLS))
    frames, n_files = [], 0
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist()
                 if n.lower().endswith(".csv") and re.search(r" 51\d{3} ", n)]
        if not names:
            log(f"  !! no Virginia files in {zpath}. First names: {z.namelist()[:5]}")
            return pd.DataFrame(columns=KEEP)
        for n in names:
            with z.open(n) as f:
                d = pd.read_csv(io.TextIOWrapper(f, encoding="utf-8"),
                                dtype={"area_fips": str, "industry_code": str},
                                usecols=lambda c: c in want)
            n_files += 1
            if kind == "quarterly" and "qtrly_estabs_count" in d.columns:
                d = d.rename(columns={"qtrly_estabs_count": "qtrly_estabs"})
            lacking = [c for c in (ANNUAL_COLS if kind == "annual" else QTR_NEED) if c not in d.columns]
            if lacking:
                with z.open(n) as f2:
                    full = list(pd.read_csv(io.TextIOWrapper(f2, encoding="utf-8"), nrows=0).columns)
                sys.exit(f"Missing columns {lacking} in {n}.\nColumns actually in the file: {full}\n"
                         "Send this list to Claude, or edit ANNUAL_COLS / QTR_COLS at the top of the script.")
            if "disclosure_code" not in d.columns:
                d["disclosure_code"] = pd.NA
            d = d[(d.own_code == 5) & (d.size_code == 0) & d.industry_code.isin(INDUSTRIES)]
            d = d[(d.area_fips != "51000") & ~d.area_fips.str.endswith("999")]
            frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d["supp"] = d.disclosure_code.notna().astype(int)
    mask = d.supp == 1                      # suppressed: blank the values, never 0
    if kind == "annual":
        for c in ANNUAL_COLS:
            d[c] = pd.to_numeric(d[c], errors="coerce")
            d.loc[mask, c] = np.nan
        d = d.rename(columns={"annual_avg_emplvl": "emp", "annual_avg_wkly_wage": "wage",
                              "annual_avg_estabs_count": "estab"})
        d["qtr"], d["freq"] = 0, "A"
    else:
        months = ["month1_emplvl", "month2_emplvl", "month3_emplvl"]
        for c in months + ["avg_wkly_wage", "qtrly_estabs"]:
            d[c] = pd.to_numeric(d[c], errors="coerce")
            d.loc[mask, c] = np.nan
        d["emp"] = d[months].mean(axis=1, skipna=False)   # average monthly employment
        d = d.rename(columns={"avg_wkly_wage": "wage", "qtrly_estabs": "estab"})
        d["freq"] = "Q"
    d["fips"] = d.area_fips
    d["qtr"] = d.qtr.astype(int)
    log(f"  {os.path.basename(zpath)}: {n_files} Virginia files, {len(d)} rows kept")
    MANIFEST.append(dict(file=os.path.basename(zpath), kind=kind,
                         size_mb=round(os.path.getsize(zpath) / 1e6, 1),
                         file_modified=pd.Timestamp(os.path.getmtime(zpath), unit="s").strftime("%Y-%m-%d"),
                         virginia_files=n_files, rows_kept=len(d)))
    return d[KEEP]


def make_panel(long, label):
    log(f"\n=== {label} ===")
    dups = long.duplicated(["fips", "year", "qtr", "industry_code"], keep=False)
    log(f"  duplicate rows before pivot: {dups.sum()}")
    if dups.sum():
        log(long[dups].sort_values(["fips", "industry_code", "year", "qtr"])
            [["fips", "industry_code", "year", "qtr", "freq", "agglvl_code"]].head(20).to_string())
        sys.exit("Duplicates found: keep only the county-level agglvl_code per industry, then rerun.")

    names = (long.sort_values(["year", "qtr"]).drop_duplicates("fips", keep="last")
             .set_index("fips").area_title)
    wide = long.pivot(index=["fips", "year", "qtr", "freq"], columns="industry_code",
                      values=["emp", "wage", "estab", "supp"])
    wide.columns = [f"{v}_{INDUSTRIES[i]}" for v, i in wide.columns]
    wide = wide.reset_index()

    # full grid: every locality x every period, so missing rows show up
    periods = (long[["year", "qtr", "freq"]].drop_duplicates()
               .sort_values(["year", "qtr"]).reset_index(drop=True))
    periods["period"] = periods.index + 1
    periods["period_label"] = np.where(periods.freq == "A", periods.year.astype(str),
                                       periods.year.astype(str) + "Q" + periods.qtr.astype(str))
    grid = pd.DataFrame({"fips": sorted(long.fips.unique())}).merge(periods, how="cross")
    for f in DEFUNCT & set(long.fips):      # defunct localities: only their observed periods
        seen = set(map(tuple, long.loc[long.fips == f, ["year", "qtr"]].drop_duplicates().values))
        drop = (grid.fips == f) & ~pd.Series([(y, q) in seen for y, q in zip(grid.year, grid.qtr)],
                                             index=grid.index)
        grid = grid[~drop]
    out = grid.merge(wide, on=["fips", "year", "qtr", "freq"], how="left", indicator=True)
    out["in_qcew"] = (out["_merge"] == "both").astype(int)
    out = out.drop(columns="_merge")
    out["locality"] = out.fips.map(names)
    out["covid_flag"] = np.where(out.freq == "A", out.year.isin([2020, 2021]),
                                 (out.year == 2020) | ((out.year == 2021) & (out.qtr <= 2))).astype(int)

    cols = (["fips", "locality", "year", "qtr", "freq", "period", "period_label", "covid_flag", "in_qcew"]
            + [f"{p}_{s}" for p in ["emp", "wage", "estab", "supp"] for s in SUFFIXES])
    out = out[cols].sort_values(["fips", "year", "qtr"]).reset_index(drop=True)

    cnt = long.groupby(["year", "qtr"]).fips.nunique()
    log("  localities per period (value: number of periods with that many localities):")
    log(cnt.value_counts().sort_index().to_string())
    log(f"  rows: {len(out)}   periods: {out.period.nunique()}   localities: {out.fips.nunique()}")
    log(f"  duplicate keys (fips, year, qtr): {out.duplicated(['fips', 'year', 'qtr']).sum()}")
    log(f"  rows with no QCEW record at all: {(out.in_qcew == 0).sum()}")
    log(f"  rows with missing total employment: {out.emp_tot.isna().sum()}")
    return out


# ------------------------------------------------------------------ find and read files
log("STEP 1: find zips")
ann_zips = find_zips("annual_by_area")
qtr_zips = find_zips("qtrly_by_area")
log(f"  annual zips found:    {list(ann_zips)}")
log(f"  quarterly zips found: {list(qtr_zips)}")
miss_a = [y for y in range(FIRST_YEAR, ANNUAL_END + 1) if y not in ann_zips]
miss_q = [y for y in range(ANNUAL_END + 1, 2026) if y not in qtr_zips]
if miss_a:
    log(f"  !! missing annual zips needed for the mixed table: {miss_a}")
if miss_q:
    log(f"  !! missing quarterly zips needed for the mixed table: {miss_q}")
ignored = [y for y in qtr_zips if y <= ANNUAL_END]
if ignored:
    log(f"  note: quarterly zips for {ignored} are ignored (annual rows are used up to {ANNUAL_END})")
if not ann_zips and not qtr_zips:
    sys.exit(f"No zip files found in {RAW_DIR}/")

log("\nSTEP 2: read Virginia files (this can take a few minutes)")
ann_long = [read_zip(p, "annual") for y, p in ann_zips.items() if y >= FIRST_YEAR]
qtr_long = [read_zip(p, "quarterly") for y, p in qtr_zips.items() if y > ANNUAL_END]
ann_long = pd.concat(ann_long, ignore_index=True) if ann_long else pd.DataFrame(columns=KEEP)
qtr_long = pd.concat(qtr_long, ignore_index=True) if qtr_long else pd.DataFrame(columns=KEEP)
if qtr_long.empty:
    log("  !! no quarterly rows: the mixed table will only contain annual rows")

log("\nSTEP 3: aggregation levels used (should be one per industry)")
allrows = pd.concat([ann_long, qtr_long], ignore_index=True)
agg = allrows.groupby("industry_code").agglvl_code.unique()
for ind, codes in agg.items():
    flag = "" if len(codes) == 1 else "   !! more than one level, check the BLS agglvl list"
    log(f"  {ind}: {sorted(int(c) for c in codes)}{flag}")

# ------------------------------------------------------------------ build panels
mixed_long = pd.concat([ann_long[ann_long.year <= ANNUAL_END], qtr_long], ignore_index=True)
mixed = make_panel(mixed_long, "MIXED PANEL (annual to %d, quarterly after)" % ANNUAL_END)
mixed.to_csv(os.path.join(OUT_DIR, "tableB_mixed.csv"), index=False)

if not ann_long.empty:
    annual = make_panel(ann_long, "ANNUAL-ONLY PANEL (every annual zip found)")
    annual.to_csv(os.path.join(OUT_DIR, "tableB_annual.csv"), index=False)

# ------------------------------------------------------------------ suppression summary
log("\nSTEP 4: suppression by year (share of locality-periods suppressed; mixed panel)")
g = mixed.groupby("year")
summ = g[["supp_23", "supp_238", "supp_4445"]].mean().round(3)
summ.insert(0, "n_rows", g.size())
summ.insert(1, "freq", g.freq.first())
log(summ.to_string())
summ.to_csv(os.path.join(OUT_DIR, "suppression_by_year_mixed.csv"))

pd.DataFrame(MANIFEST).to_csv(os.path.join(OUT_DIR, "raw_manifest.csv"), index=False)
log("\nSaved output/tableB_mixed.csv" + (", output/tableB_annual.csv" if not ann_long.empty else "")
    + ", output/suppression_by_year_mixed.csv")
with open(os.path.join(OUT_DIR, "log_build_mixed.txt"), "w") as f:
    f.write("\n".join(log_lines))
