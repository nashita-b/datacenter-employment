"""
Step 2: complete Table B: merge Table A (data-center permits) and Table C fields (region, RUCC, metro)
into the mixed-frequency QCEW panel.

Run from anywhere:   python scripts/02_merge_table_a_c.py
Options:             --table-a PATH  --sites PATH  --table-c PATH   (defaults point at the sibling folders)

Reads : output/tableB_mixed.csv                    (from step 1)
        ../table_a/output/table_a.csv              Table A, county x quarter
        ../table_a/output/site_first_dates.csv     Table A, one row per site
        ../table_c/output/annual_a_c.csv           region, metro_flag, rural_urban_code by locality-year
                                                   (rucc_edition is derived from the year if the file lacks it)
                                                   (a .xlsm/.xlsx workbook with a 'Merged Candidates' sheet also works)
Writes: output/tableB_v2.csv, output/host_suppression.csv, output/log_merge_v2.txt
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RUCC_FIXED_YEAR = None   # e.g. 2025 to use ONE RUCC classification for every period; None = edition by year
DEFUNCT_DROP = "51515"   # Bedford city (not in Table A or Table C; merged into Bedford County in 2013)
BREAK_FIPS, BREAK_LAST_YEAR = "51019", 2013   # Bedford County series changes after the merger

BASE = Path(__file__).resolve().parents[1]      # the table_b/ folder
OUT = BASE / "output"
ap = argparse.ArgumentParser()
ap.add_argument("--table-a", default=str(BASE.parent / "table_a" / "output" / "table_a.csv"))
ap.add_argument("--sites", default=str(BASE.parent / "table_a" / "output" / "site_first_dates.csv"))
ap.add_argument("--table-c", default=str(BASE.parent / "table_c" / "output" / "annual_a_c.csv"))
args = ap.parse_args()
os.makedirs(OUT, exist_ok=True)
lines = []


def log(msg=""):
    print(msg)
    lines.append(str(msg))


b = pd.read_csv(OUT / "tableB_mixed.csv", dtype={"fips": str})
ta = pd.read_csv(args.table_a, dtype={"fips": str})
sites = pd.read_csv(args.sites, dtype={"fips": str, "site_id": str}, parse_dates=["first_date"])
n_in = len(b)

# ------------------------------------------------------------------ 1. clean the base panel
log("STEP 1: base panel")
log(f"  rows in tableB_mixed.csv: {n_in}")
dropped = (b.fips == DEFUNCT_DROP).sum()
b = b[b.fips != DEFUNCT_DROP].copy()
log(f"  dropped Bedford city ({DEFUNCT_DROP}) rows: {dropped}")
b["bedford_break"] = ((b.fips == BREAK_FIPS) & (b.year <= BREAK_LAST_YEAR)).astype(int)
log(f"  flagged Bedford County rows through {BREAK_LAST_YEAR} (bedford_break=1): {b.bedford_break.sum()}")
only_b, only_a = set(b.fips) - set(ta.fips), set(ta.fips) - set(b.fips)
log(f"  localities only in panel: {sorted(only_b)}   only in Table A: {sorted(only_a)}  (both should be empty)")

# ------------------------------------------------------------------ 2. Table A permit columns
log("\nSTEP 2: merge Table A (permits and sites)")
MAP = {"permits_all": "dc_permits", "permits_deq_list": "dc_permits_deq",
       "new_sites": "dc_new_sites", "new_sites_core": "dc_new_sites_core",
       "cum_sites": "dc_cum_sites", "cum_sites_core": "dc_cum_sites_core"}
FLOW = ["dc_permits", "dc_permits_deq", "dc_new_sites", "dc_new_sites_core"]
CUM = ["dc_cum_sites", "dc_cum_sites_core"]
tq = ta.rename(columns=MAP)[["fips", "year", "qtr"] + list(MAP.values())]

ann_years = sorted(b.loc[b.freq == "A", "year"].unique())
t_ann = (tq[tq.year.isin(ann_years)].sort_values(["fips", "year", "qtr"])
         .groupby(["fips", "year"]).agg({**{c: "sum" for c in FLOW}, **{c: "last" for c in CUM}})
         .reset_index())
t_ann["qtr"] = 0     # annual rows: flows summed over 4 quarters, cumulative = end-of-year value
t_all = pd.concat([t_ann, tq[~tq.year.isin(ann_years)]], ignore_index=True)

b = b.merge(t_all, on=["fips", "year", "qtr"], how="left", indicator=True, validate="one_to_one")
b["dc_in_tableA"] = (b["_merge"] == "both").astype(int)
b = b.drop(columns="_merge")
log(f"  rows with Table A data: {b.dc_in_tableA.sum()}   without: {(b.dc_in_tableA == 0).sum()}")
log("  rows without Table A data (left blank, NOT zero):")
log(b[b.dc_in_tableA == 0].groupby("period_label").size().to_string())

for col in CUM:
    b[col.replace("cum_sites", "host_to_date")] = np.where(b[col].isna(), np.nan, (b[col] > 0).astype(float))

end25 = ta[ta.quarter == "2025Q4"].set_index("fips")
b["dc_host_ever_2025"] = b.fips.map((end25.cum_sites > 0).astype(int))
b["dc_host_ever_2025_core"] = b.fips.map((end25.cum_sites_core > 0).astype(int))

# ------------------------------------------------------------------ 3. first-permit dates and event time
log("\nSTEP 3: first permit dates and years since first permit")
inpanel = sites[sites.first_date <= "2025-12-31"]
first_all = inpanel.groupby("fips").first_date.min()
first_core = inpanel[inpanel.core == "yes"].groupby("fips").first_date.min()
b["dc_first_date"] = b.fips.map(first_all)
b["dc_first_date_core"] = b.fips.map(first_core)
pe = pd.to_datetime(dict(year=b.year, month=np.where(b.freq == "A", 12, b.qtr * 3), day=1)) + pd.offsets.MonthEnd(0)
b["dc_yrs_since_first"] = ((pe - b.dc_first_date).dt.days / 365.25).round(2)
b["dc_yrs_since_first_core"] = ((pe - b.dc_first_date_core).dt.days / 365.25).round(2)
log("  dc_yrs_since_first is measured from each period's END date; negative = before the first permit, blank = never a host")
log(f"  host localities by end of 2025 (any site): {b.loc[b.dc_host_ever_2025 == 1, 'fips'].nunique()}   (core only: {b.loc[b.dc_host_ever_2025_core == 1, 'fips'].nunique()})")
late = set(sites.fips) - set(first_all.index)
if late:
    log(f"  localities whose only sites start in 2026 (not hosts in this panel): {sorted(late)}")

# ------------------------------------------------------------------ 4. Table C fields
def rucc_edition_for(year):
    """USDA RUCC edition in force for a year (the rule Table C uses): 2003 for 2005-2012, 2013 for 2013-2022, 2023 from 2023."""
    return np.select([year >= 2023, year >= 2013, year >= 2003], [2023, 2013, 2003], 1993)


def read_table_c(path):
    p = Path(path)
    if p.suffix.lower() in (".xlsm", ".xlsx"):
        c = pd.read_excel(p, sheet_name="Merged Candidates", dtype={"fips": str})
        ycol = "candidate_ref_year"
    else:
        c = pd.read_csv(p, dtype={"fips": str})
        ycol = "year" if "year" in c.columns else "candidate_ref_year"
    alias = {"metro_flag": "metro", "rural_urban_code": "rucc"}          # names used in table_c/output/annual_a_c.csv
    c = c.rename(columns={k: v for k, v in alias.items() if k in c.columns and v not in c.columns})
    c = c.rename(columns={ycol: "ryear"})
    need = ["fips", "ryear", "region", "rucc", "metro"]
    lacking = [x for x in need if x not in c.columns]
    if lacking:
        sys.exit(f"Table C file {p} lacks columns {lacking}.\nColumns in the file: {list(c.columns)}\n"
                 "Edit read_table_c() to use the right names.")
    if "rucc_edition" not in c.columns:
        c["rucc_edition"] = rucc_edition_for(pd.to_numeric(c.ryear))
        log("  rucc_edition is not in the Table C file: derived from the year (2003 to 2012, 2013 to 2022, 2023 on)")
    return c[["fips", "ryear", "region", "rucc_edition", "rucc", "metro"]]


if Path(args.table_c).exists():
    log("\nSTEP 4: merge region, RUCC and metro from Table C")
    c = read_table_c(args.table_c)
    c["ryear"] = pd.to_numeric(c.ryear)
    for col in ["rucc_edition", "rucc", "metro"]:
        c[col] = pd.to_numeric(c[col])
    n0 = len(b)
    if RUCC_FIXED_YEAR:
        log(f"  using the RUCC classification for {RUCC_FIXED_YEAR} in every period")
        b = b.merge(c[c.ryear == RUCC_FIXED_YEAR].drop(columns="ryear"), on="fips", how="left", validate="many_to_one")
    else:
        b["ryear"] = b.year.clip(upper=c.ryear.max())      # 2026 uses the 2025 classification
        b = b.merge(c, on=["fips", "ryear"], how="left", validate="many_to_one").drop(columns="ryear")
    log(f"  rows before/after: {n0}/{len(b)}   missing region or metro: {b.metro.isna().sum()} (must be 0)")
    sw = b.groupby("fips").metro.nunique()
    sw = sw[sw > 1].index
    log(f"  localities whose metro flag changes across periods: {len(sw)}")
    if len(sw):
        log(b[b.fips.isin(sw)].groupby(["locality", "rucc_edition", "metro"]).size().rename("periods").to_string())
else:
    log(f"\nSTEP 4: skipped, Table C file not found at {args.table_c}")

# ------------------------------------------------------------------ 5. checks
log("\nSTEP 5: checks")
log(f"  rows after merges: {len(b)}   (expected {n_in - dropped})")
log(f"  duplicate keys (fips, year, qtr): {b.duplicated(['fips', 'year', 'qtr']).sum()}  (must be 0)")
ok = b[b.dc_in_tableA == 1]
for flow, src in [("dc_permits", "permits_all"), ("dc_new_sites", "new_sites"),
                  ("dc_permits_deq", "permits_deq_list"), ("dc_new_sites_core", "new_sites_core")]:
    log(f"  {flow}: panel total {int(ok[flow].sum())} vs Table A total {int(ta[src].sum())}  (must match)")
s = b.sort_values(["fips", "year", "qtr"])
for col in CUM:
    dec = (s.dropna(subset=[col]).groupby("fips")[col].diff().dropna() < 0).sum()
    log(f"  {col} ever decreases: {dec} times (must be 0)")
last = b[(b.year == 2025) & (b.qtr.isin([0, 4]))]
log(f"  cumulative sites at end of 2025: {int(last.dc_cum_sites.sum())} (Table A 2025Q4: {int(end25.cum_sites.sum())})")
chk = (last.set_index("fips").dc_cum_sites - inpanel.groupby("fips").site_id.count()).dropna()
chk = chk[chk != 0]
log(f"  localities where cumulative sites differ from the site_first_dates count: {len(chk)}")
if len(chk):
    log("  (site_first_dates counts sites by first date; a difference can mean a site shares history with another)")
    log(chk.rename("difference").to_string())

# ------------------------------------------------------------------ 6. host suppression check
log("\nSTEP 6: suppression in host localities (share of periods with the value withheld)")
h = b[b.dc_host_ever_2025 == 1]
g = h.groupby("fips")
out = pd.DataFrame({"locality": g.locality.first(), "first_date": g.dc_first_date.first(),
                    "supp_23_all": g.supp_23.mean(), "supp_238_all": g.supp_238.mean()})
post = h[h.dc_yrs_since_first >= 0].groupby("fips")
out["supp_23_after_first"] = post.supp_23.mean()
out["supp_238_after_first"] = post.supp_238.mean()
out["supp_23_2025_on"] = h[h.year >= 2025].groupby("fips").supp_23.mean()
out = out.sort_values("first_date")
num = out.select_dtypes("number").columns
out[num] = out[num].round(2)
log(out.to_string())
out.to_csv(OUT / "host_suppression.csv")
log(f"  hosts with construction withheld in more than half of all periods: {(out.supp_23_all > 0.5).sum()}")
log(f"  hosts with construction withheld in 2025 or later: {(out.supp_23_2025_on > 0).sum()}")

# ------------------------------------------------------------------ 7. save
front = ["fips", "locality", "year", "qtr", "freq", "period", "period_label", "covid_flag", "in_qcew", "bedford_break"]
cols = front + [c for c in b.columns if c not in front]
b[cols].to_csv(OUT / "tableB_v2.csv", index=False)
log(f"\nSaved output/tableB_v2.csv ({len(b)} rows, {len(cols)} columns), output/host_suppression.csv")
with open(OUT / "log_merge_v2.txt", "w") as f:
    f.write("\n".join(lines))
