import csv
import io
import json
import re
from zipfile import ZipFile

import openpyxl
import xlrd

from common import EDITION_FILES, INDUSTRIES, RAW, write_csv

with ZipFile(RAW / "counties_2025.zip") as archive:
    name, = [name for name in archive.namelist() if name.endswith(".txt")]
    lines = archive.read(name).decode("utf-8-sig").splitlines()
    gazetteer = {
        row["GEOID"]: (row["NAME"], float(row["ALAND_SQMI"]))
        for row in csv.DictReader(lines, delimiter="|") if row["USPS"] == "VA"
    }
assert len(gazetteer) == 133 and all(re.fullmatch(r"51\d{3}", f) for f in gazetteer)
write_csv("gazetteer.csv", ["fips", "locality", "land_sqmi"], (
    (fips, *values) for fips, values in sorted(gazetteer.items())
))

acs = []
for year in range(2009, 2025):
    with (RAW / f"ACS5-{year}.json").open(encoding="utf-8-sig") as stream:
        header, *rows = json.load(stream)
    assert len(rows) == len({(r[header.index("state")], r[header.index("county")]) for r in rows})
    old_education = "B15002_001E" in header
    table = "B15002" if old_education else "B15003"
    degree_fields = (15, 16, 17, 18, 32, 33, 34, 35) if old_education else (22, 23, 24, 25)
    for row in rows:
        fields = dict(zip(header, row))
        fips = fields["state"] + fields["county"]
        status = "Matched"
        if fips not in gazetteer:
            status = "Outside current geography"
        elif fips == "51019" and year <= 2013:
            status = "Boundary mismatch"
        values = [None] * 5
        if status == "Matched":
            pop = int(fields["B01003_001E"])
            degree = sum(int(fields[f"{table}_{i:03}E"]) for i in degree_fields)
            adults = int(fields[f"{table}_001E"])
            assert pop >= 0 and 0 <= degree <= adults and adults > 0
            values = [
                int(fields["B19013_001E"]), pop / gazetteer[fips][1],
                100 * degree / adults, pop, int(fields["B25077_001E"]),
            ]
        acs.append((fips, year, *values, status))
assert len(acs) == 2133
write_csv("acs.csv", ["fips", "year", "median_income", "population_density",
                      "bachelor_pct", "population", "median_home_value", "acs_status"], sorted(acs))

rucc = []
for edition, (filename, code_column) in EDITION_FILES.items():
    if filename.endswith(".xlsx"):
        book = openpyxl.load_workbook(RAW / filename, read_only=True, data_only=True)
        rows = list(book.worksheets[0].values)[1:]
        book.close()
    else:
        sheet = xlrd.open_workbook(str(RAW / filename)).sheet_by_index(0)
        rows = (sheet.row_values(i) for i in range(1, sheet.nrows))
    for row in rows:
        fips = str(row[0]).strip()
        if not re.fullmatch(r"51\d{3}", fips):
            continue
        code = int(row[code_column])
        assert int(edition != 1993) <= code <= 9
        rucc.append((fips, edition, code, int(code <= 3)))
assert len(rucc) == 538
write_csv("rucc.csv", ["fips", "edition", "rural_urban_code", "metro_flag"], sorted(rucc))

employment = {}
for part in sorted(RAW.glob("QCEW_source_*.zip")):
    with ZipFile(part) as bundle:
        for member in sorted(bundle.namelist()):
            if not member.endswith(".zip"):
                continue
            with ZipFile(io.BytesIO(bundle.read(member))) as archive:
                csv_name, = archive.namelist()
                with io.TextIOWrapper(archive.open(csv_name), encoding="utf-8-sig",
                                      errors="replace", newline="") as stream:
                    for row in csv.DictReader(stream):
                        fips = row["area_fips"]
                        if fips not in gazetteer or row["own_code"] != "5":
                            continue
                        industry = row["industry_code"]
                        key = (fips, int(row["year"]), industry)
                        assert row["qtr"] == "A" and industry in INDUSTRIES and key not in employment
                        disclosure = row["disclosure_code"].strip()
                        assert disclosure in ("", "N")
                        raw_value = row["annual_avg_emplvl"].strip()
                        if disclosure == "N":
                            employment[key] = (None, "Suppressed")
                        elif raw_value:
                            employment[key] = (int(raw_value), "Reported")
                        else:
                            employment[key] = (None, "Missing")
write_csv("employment.csv", ["fips", "year", "industry", "jobs", "status"], (
    (fips, year, industry, *employment.get((fips, year, industry), (None, "Absent")))
    for fips in sorted(gazetteer) for year in range(2001, 2026) for industry in INDUSTRIES
))

