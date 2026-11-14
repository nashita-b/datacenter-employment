# Table C — Virginia data-center host locality profiles

**Builds** [locality profiles](output/table_c.csv) (133 rows, one per current county or independent city), [annual Part A + C panel](output/annual_a_c.csv) (2,793 rows, one per locality per year, 2005–2025), and [merge record](output/merge_record.csv).

**Sources** Virginia DEQ permit counts through the sibling Table A build, Census ACS five-year estimates and Gazetteer land area, BLS QCEW annual private employment, and USDA rural–urban codes. See [sources](docs/sources.md) and the [decision log](docs/decision_log.csv).

**Columns** See [the output dictionary](output/README.md). Keep FIPS as five-character text.

## Rebuild

Build Table A first so that its published CSV is present at ../table_a/output/table_a.csv. From table_c/, run these commands with Python 3.

```sh
python -m pip install -r requirements.txt
python scripts/01_prepare_sources.py
python scripts/02_build_table_c.py
```

| Step | Script | Takes | Produces | Hand work |
|---|---|---|---|---|
| 1 | 01_prepare_sources.py | Files in raw/ | Gazetteer, ACS, RUCC and employment lookups in output/ | None |
| 2 | 02_build_table_c.py | Source lookups and Table A's quarterly CSV | Table C, annual A + C panel, merge record and flag differences | None |

Expected source lookup sizes are 133 Gazetteer localities, 2,133 ACS locality-vintages, 538 RUCC locality-editions and 9,975 employment locality-year-industries. With the Table A snapshot used in the first build, expect 19 recorded hosts, 11 with usable ACS data, and one flag discrepancy. The commands recreate the generated CSVs when those files are absent. The column dictionary is maintained alongside them.

## Years and missingness

Table C keeps all 133 localities and the full 2005–2025 permit history. Use 2010–2025 first-permit cohorts for ACS-based host comparisons because the earliest available ACS five-year vintage ends in 2009 and a host's reference year is the year before its first recorded permit. An ACS estimate summarizes a five-year survey window ending in the stated vintage. The profile leaves reference-year measures blank for localities without an observed first permit, and the annual panel supplies their same-year comparison values.

Blank numeric cells mean unavailable, suppressed, or inapplicable. Sources and status fields distinguish these cases. Bedford city (51515) stays outside the current geography. Bedford County (51019) ACS measures for 2009–2013 are blank because the historic boundaries differ. Caroline County (51033) has a positive Table A host flag and zero recorded approvals in the snapshot. Its profile and source flag remain visible and it is excluded from host cohorts. A permit approval can precede operation and first recorded year is limited to the study window.
