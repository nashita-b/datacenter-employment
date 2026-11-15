"""
Step 3 (optional): sanity checks on the mixed-frequency Table B.

Run from anywhere after step 1:   python scripts/03_check_panel.py
Needs: output/tableB_mixed.csv and output/tableB_annual.csv
"""
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "output"

m = pd.read_csv(OUT / "tableB_mixed.csv", dtype={"fips": str})
a = pd.read_csv(OUT / "tableB_annual.csv", dtype={"fips": str})

print("1. ROWS WITH MISSING TOTAL EMPLOYMENT")
miss = m[m.emp_tot.isna()][["fips", "locality", "period_label", "in_qcew", "supp_tot"]]
print(miss.to_string(index=False) if len(miss) else "  none")

print("\n2. SUPPRESSION BY PERIOD, 2024 ONWARD (localities suppressed)")
r = m[m.year >= 2024].groupby("period_label")[["supp_23", "supp_238", "supp_4445"]].sum()
print(r.to_string())

print("\n3. QUARTERLY vs ANNUAL: mean of 4 quarters vs the BLS annual average (2019 onward)")
q = m[(m.freq == "Q") & (m.year.between(2019, 2025))]
for col in ["emp_tot", "emp_23", "emp_238"]:
    g = q.groupby(["fips", "year"])[col].agg(["mean", "count"]).reset_index()
    g = g[g["count"] == 4]
    an = a[["fips", "year", col]].rename(columns={col: "annual"})
    j = g.merge(an, on=["fips", "year"]).dropna(subset=["annual"])
    if j.empty:
        print(f"  {col}: no overlapping locality-years (needs annual zips for the same years)")
        continue
    pct = ((j["mean"] - j["annual"]).abs() / j["annual"].clip(lower=1) * 100)
    print(f"  {col}: {len(j)} locality-years compared, median diff {pct.median():.3f}%, "
          f"share within 1%: {(pct <= 1).mean():.3f}, max diff {pct.max():.2f}%")

print("\n4. BOUNDARY CHECK (2018 annual vs 2019 quarterly): statewide total private employment")
s18 = m[(m.year == 2018)].emp_tot.sum()
s19 = m[(m.year == 2019)].groupby("qtr").emp_tot.sum()
print(f"  2018 annual sum across localities: {s18:,.0f}")
print("  2019 by quarter: " + ", ".join(f"Q{k}: {v:,.0f}" for k, v in s19.items()))

print("\n5. BEDFORD: city (51515) and county (51019) total employment around the 2013 change")
b = m[m.fips.isin(["51515", "51019"]) & m.year.between(2011, 2015)][["fips", "locality", "year", "emp_tot"]]
print(b.to_string(index=False) if len(b) else "  not found")
