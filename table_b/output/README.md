# Table B: output columns, checks and limitations (`tableB_v2.csv`)

Locality-period panel for Virginia's 133 counties and independent cities, 2005 to 2026 Q1: annual rows for 2005-2018, quarterly rows from 2019. QCEW employment outcomes, merged with Table A (data-center permits) and Table C fields (region, RUCC, metro).

## Source
- **QCEW:** BLS Quarterly Census of Employment and Wages, "annual by area" and "quarterly by area" zip files from [bls.gov/cew/downloadable-data-files.htm](https://www.bls.gov/cew/downloadable-data-files.htm)
  - Annual zips read: 2005-2025 (2005-2018 give the annual rows of the mixed panel; all years feed the annual-only panel)
  - Quarterly zips read: 2019-2025, plus 2026 (Q1 only)
  - Download dates: see `../docs/sources.md`
  - Each zip holds one CSV per area. Virginia files have `51xxx` in the filename (135 per zip, 136 for 2005-2013 because of Bedford city)
  - Raw files kept untouched in `raw/large/`
- **Table A:** `table_a.csv` (133 localities x 84 quarters, 2005Q1-2025Q4) and `site_first_dates.csv` (196 sites). Built from Virginia DEQ's issued air permits for data centers plus the permit PDFs, hand-reviewed. See `../table_a/`.
- **Table C:** `../table_c/output/annual_a_c.csv`: `region`, `metro_flag` and `rural_urban_code` (USDA RUCC and Northern Virginia assignment). `rucc_edition` is derived from the year

## Scripts
See the [table B README](../README.md): `01_build_qcew_panel.py`, `02_merge_table_a_c.py`, `03_check_panel.py`.

## QCEW source columns used
| Column | Meaning |
|---|---|
| `area_fips`, `area_title` | 5-digit locality FIPS (read as string) and name |
| `own_code` | Ownership (5 = private) |
| `industry_code` | NAICS code (10 = total, 23, 238, 44-45) |
| `agglvl_code` | Aggregation level |
| `size_code` | Establishment size (0 = all sizes) |
| `year`, `qtr` | Year and quarter (quarterly files only) |
| `disclosure_code` | "N" = value withheld (suppressed); blank = published |
| Annual files | `annual_avg_emplvl`, `annual_avg_wkly_wage`, `annual_avg_estabs_count` |
| Quarterly files | `month1_emplvl`, `month2_emplvl`, `month3_emplvl`, `avg_wkly_wage`, `qtrly_estabs_count` |

Aggregation levels kept (identical in every year): total private (10) = 71, construction (23) = 74, specialty trades (238) = 75, retail (44-45) = 74.

## Filters and rules (`scripts/01_build_qcew_panel.py`)
1. `own_code` == 5 (private), `size_code` == 0 (all sizes)
2. `industry_code` in 10, 23, 238, 44-45
3. Drop statewide (51000) and unknown-area (FIPS ending 999) rows
4. Rows with `disclosure_code` nonblank: values set to blank (never 0), `supp_` = 1
5. Annual rows for 2005-2018 come from annual files; quarterly rows for 2019 onward come from quarterly files. A quarter's employment is the average of its three monthly values.
6. Full grid: every locality x every period, so missing rows show up (`in_qcew` = 0). Bedford city keeps only its observed years (2005-2013).

## `scripts/02_merge_table_a_c.py` rules
- Bedford city (51515) rows dropped (9 rows): it is not in Table A or Table C.
- Bedford County rows through 2013 flagged `bedford_break` = 1 (see Known limitations).
- **Annual rows:** Table A flows summed over the four quarters of the year; cumulative values taken at year end. **Quarterly rows:** joined directly on fips, year, and quarter.
- **2026 Q1:** Table A does not cover 2026, so the `dc_` columns are blank (not zero) and `dc_in_tableA` = 0.
- `dc_yrs_since_first` is measured from each period's end date.
- Table C fields use the RUCC edition by year (2003 for 2005-2012, 2013 for 2013-2022, 2023 for 2023 onward; 2026 uses the 2025 row). Setting `RUCC_FIXED_YEAR` at the top of the script uses one classification for every period.

## Output: `output/tableB_v2.csv`
5,719 rows (133 localities x 43 periods), 45 columns, no duplicate keys. Periods: 14 annual (2005-2018), 28 quarterly (2019Q1-2025Q4), and 2026Q1.

### Keys and flags
| Column | Definition |
|---|---|
| `fips` | 5-character locality FIPS (string) |
| `locality` | Locality name from QCEW |
| `year` | Calendar year |
| `qtr` | 1-4 for quarterly rows, 0 for annual rows |
| `freq` | "A" annual row, "Q" quarterly row |
| `period` | Running period number in time order (1-43). One step is a year for annual rows and a quarter for quarterly rows |
| `period_label` | "2012" for annual rows, "2019Q3" for quarterly rows |
| `covid_flag` | 1 for 2020-2021 (annual rows) or 2020Q1-2021Q2 (quarterly rows) |
| `in_qcew` | 0 if the locality-period had no QCEW record at all (0 rows) |
| `bedford_break` | 1 for Bedford County (51019) rows through 2013 |

### QCEW outcomes (suffix: `tot` = total private, `23` = construction, `238` = specialty trade contractors, `4445` = retail trade)
| Column | Definition |
|---|---|
| `emp_tot`, `emp_23`, `emp_238`, `emp_4445` | Employment: annual average (annual rows) or average monthly employment in the quarter (quarterly rows). Blank if suppressed |
| `wage_tot`, `wage_23`, `wage_238`, `wage_4445` | Average weekly wage |
| `estab_tot`, `estab_23`, `estab_238`, `estab_4445` | Number of establishments |
| `supp_tot`, `supp_23`, `supp_238`, `supp_4445` | 1 if the value was withheld by BLS |

### Data-center columns (source: Table A)
Flows (`dc_permits`, `dc_new_sites`, ...) are per period: a year in annual rows, a quarter in quarterly rows, so do not compare their size across the 2018 to 2019 switch.

| Column | Definition |
|---|---|
| `dc_permits` | Distinct permit approvals in the period (DEQ list or permit PDFs) |
| `dc_permits_deq` | Of those, permits on DEQ's public list |
| `dc_new_sites` | Sites whose first known permit falls in the period |
| `dc_new_sites_core` | Same, counting only commercial and own data centers (excludes telecom and unclear) |
| `dc_cum_sites` | Sites with a first permit in or before the period (includes sites first permitted before 2005) |
| `dc_cum_sites_core` | Same, core sites only |
| `dc_in_tableA` | 1 if the row has Table A data (0 for 2026Q1) |
| `dc_host_to_date`, `dc_host_to_date_core` | 1 if cumulative sites > 0 at the end of the period; blank for 2026Q1 |
| `dc_host_ever_2025`, `dc_host_ever_2025_core` | 1 if the locality has any (core) site by the end of 2025 |
| `dc_first_date`, `dc_first_date_core` | Earliest known permit date of any (core) site, through 2025 |
| `dc_yrs_since_first`, `dc_yrs_since_first_core` | Years from first permit to the period's end; negative = before, blank = never a host |

### Locality fields (source: Table C)
| Column | Definition |
|---|---|
| `region` | Northern Virginia (9 localities) or Rest of Virginia (124). Alexandria is provisionally in Rest of Virginia |
| `rucc_edition` | USDA RUCC edition used (2003, 2013, or 2023) |
| `rucc` | USDA rural-urban continuum code (1-9) |
| `metro` | 1 = metro (RUCC 1-3), 0 = non-metro (RUCC 4-9) |

## Checks passed
- **QCEW panel:** no duplicate keys; one aggregation level per industry across all years; 133 localities per period (134 for 2005-2013 with Bedford city); no locality-period without a QCEW record
- **Quarterly vs. annual (2019-2025):** the mean of four quarters matches the BLS annual average. Total employment: 931 locality-years, median difference 0.003%, all within 1%, max 0.12%. Construction: 770 locality-years, 98.8% within 1%, max 4.17%. Specialty trades: 861, 97.2% within 1%, max 4.17%
- **Mixed panel vs. annual-only panel:** the annual rows of the mixed panel (2005-2018, 1,871 rows including Bedford city) equal the annual-only panel exactly, 0 mismatches
- **Annual-only panel (2020-2025) vs. the earlier annual-only build:** 798 rows, 0 mismatches
- **Cross-check with Table C QCEW values (2020-2025):** 798 of 798 matched; identical blanks
- **Loudoun (51107) 2025:** matches the single-county BLS file exactly (employment, wage, establishments, four industries)
- **2018 to 2019 boundary:** statewide total private employment is 3,065,489 (2018 annual) vs. 3,039,663 to 3,118,857 across the four 2019 quarters, so no break
- **Merge with Table A:** rows 5,719 before and after; 0 duplicate keys; panel totals match Table A exactly (448 permits, 197 on the DEQ list, 165 new sites, 151 new core sites); cumulative sites never decrease; 178 at the end of 2025 (core: 164); cumulative sites equal the `site_first_dates.csv` count for every locality
- **Merge with Table C:** 0 rows missing region or metro
- "City" in name = 40: 38 independent cities + Charles City and James City counties

## Known limitations

### Suppression (QCEW)
Total private employment is withheld in 2 of 5,719 rows (Poquoson City, 2010 and 2011). Share of locality-periods withheld, by year:

| Year | Construction (23) | Specialty trades (238) | Retail (44-45) |
|---|---|---|---|
| 2005-2018 (annual) | 10.4% to 15.7% | 1.5% to 6.0% | 0.7% to 3.0% |
| 2019-2024 (quarterly) | 10.3% to 14.5% | 3.0% to 6.8% | 1.3% to 2.3% |
| 2025 (quarterly) | **27.3%** | 7.1% | 3.0% |
| 2026 Q1 | **25.6%** | 8.3% | 3.0% |

Localities withheld, by quarter (of 133): construction was 17-20 in each 2024 quarter, then 39, 37, 33, 36 in 2025 Q1-Q4 and 34 in 2026 Q1. Specialty trades: 3-7 in 2024, 8-11 from 2025 Q1 to 2026 Q1.

### The 2025 suppression jump
- The jump appears in both the annual and quarterly data and continues into 2026 Q1.
- In the annual file, 46 localities were withheld for construction in 2025 (20 already in 2024, 26 new). The new ones are mid-sized, not tiny (median 70 construction establishments in 2024, similar to localities that stayed published): Norfolk (5,460 construction jobs in 2024), Newport News (3,946), Hampton (1,982), Roanoke County (1,627), Harrisonburg (1,172).
- **Cause: unconfirmed.** No explanation was found in BLS notes. Suppression this widespread among mid-sized localities is unusual for ordinary small-cell suppression, so a release-wide change is possible.
- **Treatment:** treat 2025 and later as unreliable for construction and specialty trades. Plan: use total employment through 2026 Q1, and construction and specialty trades through 2024 (final decision pending team meeting).

### Suppression in host localities (`output/host_suppression.csv`)
19 localities have a site by the end of 2025 (17 counting core sites only). Share of periods withheld:

| Locality | First permit | Construction, all periods | Construction, 2025 on | Specialty trades, all periods |
|---|---|---|---|---|
| Fairfax, Prince William, Loudoun, Fauquier, Russell, Chesterfield, Henrico, Virginia Beach, Wise, Frederick, Spotsylvania, Hanover, Stafford | 1995 to 2025 | 0% | 0% | 0% |
| Culpeper | 2008-03 | 9% | 80% | 0% |
| Harrisonburg | 2008-09 | 19% | 100% | 0% |
| Mecklenburg | 2012-02 | 5% | 40% | 0% |
| Accomack | 2013-01 | 5% | 0% | 0% |
| Louisa | 2025-05 | 2% | 20% | 0% |
| **Manassas City** | 2022-12 | **88%** | 60% | 0% |

- **Specialty trades are never withheld in any host locality.**
- Construction is withheld in 2025 or later for 5 hosts (Culpeper, Harrisonburg, Mecklenburg, Manassas City, Louisa).
- Manassas City (86% withheld after its first permit) cannot support a construction analysis.

### Table A's caveats
- Counts only, no generator capacity: a 3-generator site and a 150-generator campus each count as one site
- A permit is not construction: dates are approval dates, and construction may start months or years later
- First dates are lower bounds on a site's age (some sites existed before their first visible permit)
- Operator and category labels come from name rules and are not hand-checked; the 14 non-core sites (6 telecom, 8 unclear) are the uncertain ones, so report results with and without them (`_core` columns)
- 2026 permits are outside the panel; sites 74198 and 74201 in Fauquier share one early history (one early site is counted twice)
- Possible missing sites: only facilities that needed a DEQ air permit and appear on DEQ's list or in its PDFs
- Permits that give only a year cannot be placed in a quarter and are left out
- Caroline County (51033) is a host in Table A only through a site first permitted in 2026, so it has no sites inside the panel
- Only 4 hosts have sites before 2005 (Fairfax, Prince William, Loudoun, Fauquier), so cumulative counts start above zero there

### Mixed frequency
- Annual averages (2005-2018) and quarterly values (2019 on) are not directly comparable. Construction has seasonality, so compare the same quarter across years within the quarterly part.
- Use `output/tableB_annual.csv` for any series or plot that crosses 2018 to 2019.
- Per-period flows (`dc_permits`, `dc_new_sites`) are a year of counts in annual rows and a quarter in quarterly rows.
- Latest quarters may be revised by BLS.

### Geography
- **Bedford:** Bedford city (51515) was absorbed into Bedford County in 2013. Bedford County total private employment jumps from 12,563 (2013) to 15,603 (2014), and the city had 2,803 in 2013, so the jump is the merger and not growth. Bedford city rows are dropped and Bedford County rows through 2013 are flagged `bedford_break`. Exclude the 2013 to 2014 change from growth calculations.
- **RUCC:** 14 localities change metro status across editions (Augusta, Buckingham, Caroline, Culpeper, Cumberland, Danville, Floyd, King and Queen, Louisa, Pittsylvania, Rappahannock, Staunton, Surry, Waynesboro). A single edition for all periods is under discussion.

## Open decisions (team meeting)
1. Treatment of 2025 and later for construction and specialty trades (use through 2024 only, or flag)
2. One RUCC edition for all periods, or edition by year
3. Alexandria in Northern Virginia or not
4. Whether to exclude Manassas City from construction analyses
5. Who computes growth columns (Table C already has `emp_*_growth_pre3`)

## Not included
- Generator capacity and hyperscale/colocation capacity (Table A has counts only)
- Growth columns
- Industries 48-49, 53, 54; building permits; ACS columns; neighbor-locality features (deferred to future work; ACS is in Table C)
- 2026 Q2 and later