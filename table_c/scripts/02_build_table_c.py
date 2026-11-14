import argparse
from collections import defaultdict

from common import EDITION_FILES, INDUSTRIES, OUT, ROOT, read_csv, unique_index, write_csv

parser = argparse.ArgumentParser()
parser.add_argument("--table-a", type=__import__("pathlib").Path,
                    default=ROOT.parent / "table_a/output/table_a.csv")
args = parser.parse_args()

gazetteer = unique_index(read_csv(OUT / "gazetteer.csv"), "fips")
acs = unique_index(read_csv(OUT / "acs.csv"), "fips", "year")
rucc = unique_index(read_csv(OUT / "rucc.csv"), "fips", "edition")
employment = unique_index(read_csv(OUT / "employment.csv"), "fips", "year", "industry")
nova = {"51013", "51059", "51061", "51107", "51153", "51600", "51610", "51683", "51685"}
flows = ["permits_all", "permits_deq_list", "new_sites", "new_sites_core"]
stocks = ["cum_sites", "cum_sites_core"]
census_fields = ["median_income", "population_density", "bachelor_pct", "population", "median_home_value"]
features = ["acs_vintage", *census_fields, "metro_flag", "rural_urban_code", "private_jobs",
            "private_job_growth_pct", "construction_job_growth_pct", "specialty_job_growth_pct",
            "acs_status", "construction_growth_status", "specialty_growth_status"]


def growth(fips, year, industry):
    history = [employment.get((fips, str(y), industry)) for y in range(year - 4, year)]
    if any(row is None for row in history):
        return None, "Insufficient QCEW history"
    if any(row["status"] == "Suppressed" for row in history):
        return None, "Suppressed input"
    if any(row["jobs"] == "" for row in history):
        return None, "Missing input"
    values = [int(row["jobs"]) for row in history]
    if 0 in values[:-1]:
        return None, "Zero denominator"
    return sum((b / a - 1) * 100 for a, b in zip(values, values[1:])) / 3, "Calculated"


def characteristics(fips, year):
    if year is None:
        return [None] * len(features)
    census = acs.get((fips, str(year)))
    edition = max(e for e in EDITION_FILES if e <= year)
    rural = rucc[fips, str(edition)]
    jobs = employment[fips, str(year), "10"]
    labor = [growth(fips, year, code) for code in INDUSTRIES]
    return [
        year if census else None, *[census[k] if census else None for k in census_fields],
        rural["metro_flag"], rural["rural_urban_code"], jobs["jobs"],
        *[value for value, _ in labor], census["acs_status"] if census else "Vintage unavailable",
        labor[1][1], labor[2][1],
    ]


quarterly = unique_index(read_csv(args.table_a), "fips", "quarter")
expected_keys = {(f, f"{y}Q{q}") for f, in gazetteer for y in range(2005, 2026) for q in range(1, 5)}
if set(quarterly) != expected_keys:
    raise ValueError("Table A must supply all 133 locality-quarter keys for 2005–2025.")

profiles = []
annual = []
exceptions = []
eligible = 0
for (fips,), locality in sorted(gazetteer.items()):
    name = locality["locality"]
    region = "Northern Virginia" if fips in nova else "Rest of Virginia"
    prefix = [fips, name, region]
    years = {}
    flags = set()
    for year in range(2005, 2026):
        quarters = [quarterly[fips, f"{year}Q{q}"] for q in range(1, 5)]
        flags.update(r["county_has_permits"].lower().strip() for r in quarters)
        years[year] = [sum(int(r[k]) for r in quarters) for k in flows] + [
            int(quarters[-1][k]) for k in stocks
        ]
    if len(flags) != 1 or not flags <= {"yes", "no"}:
        raise ValueError(f"Inconsistent Table A host flag for {fips}: {flags}")
    source_host = flags == {"yes"}
    first = next((y for y, values in years.items() if values[0] > 0), None)
    host = first is not None
    if host != source_host:
        exceptions.append([fips, name, int(source_host), first])
    status = "Recorded host" if host else "Review source flag" if source_host else "No recorded permit"
    group = ("Before 2015" if first < 2015 else "2015–2019" if first < 2020 else "2020+") if host else (
        "Unresolved" if source_host else "No recorded permit"
    )
    ref = first - 1 if host else None
    eligible += int(ref is not None and bool(acs.get((fips, str(ref)), {}).get("median_income")))
    profiles.append([
        *prefix, status, first, group, ref, *years[2025][-2:],
        *[sum(v[i] for v in years.values()) for i in range(2)], int(source_host),
        *characteristics(fips, ref),
    ])
    annual.extend([fips, name, year, region, *values, first, *characteristics(fips, year)]
                  for year, values in years.items())

write_csv("table_c.csv", [
    "fips", "locality", "region", "permit_status", "first_permit_year", "entry_period",
    "reference_year", "sites_2025", "core_sites_2025", "permits_2005_2025", "deq_permits_2005_2025",
    "table_a_host_flag", *features,
], profiles)
write_csv("annual_a_c.csv", ["fips", "locality", "year", "region", *flows, *stocks,
                            "first_permit_year", *features], annual)
write_csv("flag_differences.csv", ["fips", "locality", "table_a_host_flag", "first_permit_year"], exceptions)

hosts = sum(row[4] is not None for row in profiles)
candidates = len(gazetteer) * 25
acs_matches = sum((fips,) in gazetteer for fips, _ in acs)
write_csv("merge_record.csv", ["step", "key", "input_rows", "matched", "unmatched", "output_rows", "notes"], [
    ("Gazetteer base", "fips", len(gazetteer), len(gazetteer), 0, len(gazetteer), "2025 Gazetteer."),
    ("Expand candidate years", "fips + 2001–2025", len(gazetteer), None, None, candidates, "Includes early profile years."),
    ("ACS and Gazetteer", "fips + ACS vintage", candidates, acs_matches, candidates - acs_matches, candidates,
     "Five Bedford city rows outside current geography. Bedford County ACS measures blank for 2009–2013."),
    ("USDA RUCC", "fips + latest edition <= year", candidates, candidates, 0, candidates,
     "Six historical city-edition keys outside current geography."),
    ("BLS QCEW", "fips + year", candidates, candidates, 0, candidates,
     "Employment lookup keys include explicitly blank industry values. Suppression is tracked in employment.csv."),
    ("Annualize Table A", "fips + year", len(quarterly), None, None, len(annual), "Sum flows and use Q4 cumulative counts."),
    ("Join annual Table A to annual profiles", "fips + year", len(annual), len(annual), 0, len(annual),
     "A matching year can have blank source values."),
    ("Attach permit and site totals", "fips", len(profiles), len(profiles), 0, len(profiles),
     f"{len(exceptions)} discrepancy or discrepancies in flag_differences.csv."),
    ("Select host profile year", "fips + (first_permit_year - 1)", hosts, hosts, 0, len(profiles),
     f"{eligible} hosts have usable ACS data. {len(profiles) - hosts} localities have no assigned baseline."),
])
print(f"{len(profiles)} profiles, {len(annual)} annual rows, {hosts} recorded hosts, {eligible} with usable ACS.")
