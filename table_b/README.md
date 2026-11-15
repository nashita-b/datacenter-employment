# Table B: Virginia QCEW employment merged with data-center permits

Turns BLS QCEW employment for Virginia's 133 counties and independent cities into **table B**, a locality-period panel
for 2005 to 2026 Q1 (annual rows through 2018, quarterly rows from 2019), and merges in Table A's data-center
permit and site counts and Table C's region and rural-urban fields.

The folders follow the same layout as the other tables:

| Folder | Holds | Who changes it |
|---|---|---|
| [`raw/`](raw/) | The BLS zip files as downloaded (in `raw/large/`, not committed) and instructions for getting them | Nobody: replace only with a new download, and log it |
| [`output/`](output/) | Everything the scripts make | Scripts only; delete it and rerun to get the same files |
| [`scripts/`](scripts/) | Numbered steps | People, through commits |
| [`docs/`](docs/) | Sources and the decision log | People |

There is no `manual/` folder: table B has no hand-entered values.

## Builds

- [`output/tableB_v2.csv`](output/tableB_v2.csv): the finished table, **5,719 rows** (133 localities × 43 periods: 14 annual 2005–2018, 28 quarterly 2019Q1–2025Q4, and 2026Q1), **45 columns**
- [`output/tableB_annual.csv`](output/tableB_annual.csv): annual-only QCEW panel from every annual zip, for any plot or growth rate that crosses 2018 to 2019
- [`output/host_suppression.csv`](output/host_suppression.csv): how often BLS withholds construction and specialty-trade values in each host locality

Column meanings, checks and limitations: [`output/README.md`](output/README.md).

## Sources

- **BLS QCEW** annual and quarterly "by area" files, private ownership, county level: <https://www.bls.gov/cew/downloadable-data-files.htm> (download dates in [`docs/sources.md`](docs/sources.md))
- **Table A** ([`../table_a/`](../table_a/)): permits and sites per county and quarter, 2005Q1–2025Q4
- **Table C** ([`../table_c/`](../table_c/)): `region`, `metro_flag` and `rural_urban_code` by locality and year (table B's `rucc_edition` is derived from the year)

## Status

| Part | State |
|---|---|
| QCEW panel: total private, construction (23), specialty trades (238), retail (44-45): employment, weekly wage, establishments, suppression flags | Done |
| Table A permit and site columns | Done: panel totals match Table A exactly |
| Region, RUCC and metro from Table C | Done |
| Quarterly vs. annual QCEW cross-check, and cross-check with Table C's QCEW values | Done: no mismatches in total employment |
| Why BLS withholds far more construction values from 2025 | **Not explained** |
| Open team decisions (see below) | **Open** |
| Generator capacity, building permits, ACS, neighbor columns, growth columns | Not in table B |

## Rebuild table B

Build Table A and Table C first, so that `../table_a/output/table_a.csv`, `../table_a/output/site_first_dates.csv`
and `../table_c/output/annual_a_c.csv` exist. Download the BLS zips into `raw/large/` as described in
[`raw/README.md`](raw/README.md). From `table_b/`, with Python 3:

```
python -m pip install -r requirements.txt
python scripts/01_build_qcew_panel.py
python scripts/02_merge_table_a_c.py
python scripts/03_check_panel.py
```

| Step | Script | Takes | Produces |
|---|---|---|---|
| 1 | `01_build_qcew_panel.py` | BLS zips in `raw/large/` | `tableB_mixed.csv`, `tableB_annual.csv`, `suppression_by_year_mixed.csv`, `raw_manifest.csv`, log |
| 2 | `02_merge_table_a_c.py` | Step 1's panel, Table A, Table C | `tableB_v2.csv`, `host_suppression.csv`, log |
| 3 | `03_check_panel.py` | Step 1's panels | Printed sanity checks (optional) |

Expected numbers with the files used in the first build (21 annual zips: 2005–2025; 8 quarterly
zips: 2019–2026, where 2026 has only Q1):

- Step 1: 136 Virginia files per zip for 2005–2013 and 135 from 2014 (Bedford city); one aggregation level per industry (71, 74, 75, 74); mixed panel **5,728 rows** over **43 periods**, 2 rows with missing total employment (Poquoson City, 2010 and 2011); annual-only panel 2,802 rows over 21 periods
- Step 2: drops 9 Bedford city rows, so **5,719 rows and 45 columns**; panel totals **448 permits, 197 on the DEQ list, 165 new sites, 151 new core sites**; cumulative sites 178 at the end of 2025 (core 164); **19 host localities** (17 core); 0 rows missing region or metro; 14 localities change metro status between RUCC editions

If you get different numbers, something in `raw/large/`, in Table A or Table C, or in a script changed. Check `git log` and `git diff`.
Step 2 reads Table C's `region`, `metro_flag` and `rural_urban_code` (renamed `metro` and `rucc`) and derives `rucc_edition` from the year. If the file's columns change, step 2 stops and prints the columns it found.

## Rules this table follows

1. Raw BLS files are never edited. Everything is done by script.
2. Suppressed QCEW values are left blank, never zero, and each has a `supp_` flag.
3. FIPS codes are 5-character text.
4. `dc_` columns are blank, not zero, where Table A has no data (2026 Q1).
5. Judgment calls are in [`docs/decision_log.csv`](docs/decision_log.csv).

## Open decisions

| Question | Where it matters |
|---|---|
| Use construction and specialty-trade values from 2025 on, or stop at 2024? | BLS withholds about 27% of locality-periods for construction in 2025–2026 Q1, against 10–15% before |
| One RUCC edition for all periods, or the edition for each year? | 14 localities change metro status between editions. `RUCC_FIXED_YEAR` at the top of step 2 switches the rule |
| Alexandria in Northern Virginia? | `region` (currently "Rest of Virginia") |
| Exclude Manassas City from construction analyses? | Its construction value is withheld in 88% of periods |
| Who computes growth columns? | Not in table B; Table C has `emp_*_growth_pre3` |

## Known issues

- **2025 suppression jump.** Construction is withheld for 46 localities in 2025 (13–20 a year before), and the new cases are mid-sized places such as Norfolk, Newport News and Hampton. The jump appears in both annual and quarterly files and continues into 2026 Q1. The cause is **unconfirmed**.
- **Hosts.** 19 localities have a Table A site by 2025. Specialty-trade values are never withheld in any host. Construction is withheld in 2025 or later for five hosts (Culpeper, Harrisonburg, Mecklenburg, Manassas City, Louisa).
- **Mixed frequency.** Annual averages (to 2018) and quarterly values (from 2019) are not directly comparable, and construction is seasonal. Per-period permit counts are a year of counts in annual rows and a quarter in quarterly rows.
- **Bedford.** Bedford city was absorbed into Bedford County in 2013, and the county's employment jumps from 12,563 to 15,603 in 2014. Bedford city rows are dropped, and county rows through 2013 carry `bedford_break = 1`.
- **Four hosts have no pre-permit period.** Fairfax, Prince William, Loudoun and Fauquier have first permits before 2005.
- **Caroline County** is a host in Table A only through a 2026 site, so it has no sites inside the panel.
- **Table A's caveats apply**: counts only (no generator capacity), a permit is not construction, labels are unreviewed, and 2026 permits are outside the panel.
- Poquoson City's total private employment is withheld in 2010 and 2011.
