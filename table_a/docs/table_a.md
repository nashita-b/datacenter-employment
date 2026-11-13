# Table A and its helper tables

Built by `python scripts/08_table_a.py`. It can be rerun at any time. Review decisions in
`manual/review_decisions.csv` are applied when present. The MW columns (not built yet) appear only once
`output/generators.csv` covers at least 90% of the permits, i.e. after the equipment rows are checked
and `06_merge.py` has run.

## Files

| File | One row per | Use |
|---|---|---|
| `output/permit_events.csv` | site × distinct permit date | Every known permit date and every source that gives it |
| `output/site_first_dates.csv` | site (196) | When each site first appears, with the source |
| `output/table_a.csv` | locality × quarter (133 × 84 = 11,172) | Analysis table, 2005Q1–2025Q4 |

## Rules

1. **Permit dates.** Only full dates count. They come from DEQ's list or from the permit PDFs:
   - the "supersedes your permit dated …" sentence
   - the introduction's permit list
   - the approval column of a permit-history table (exemptions skipped)
   - an equipment table's original permit date

   Application dates and bare years never count. If two sources give the same site and date, that's one
   permit.
2. **A site's first date** is its earliest permit date. Sites first seen before 2005 are in the 2005Q1 stock
   (`cum_sites` starts above 0).
3. **Locality** is the FIPS on the site's DEQ row. All 133 Virginia counties and independent cities come
   from `raw/census/counties.txt`, so places with no permits get rows of zeros.
4. **Core sites** are those labelled commercial data center or own data center. Sites labelled telecom (6)
   or unclear (8) are left out of the `_core` columns. Use these columns for robustness checks.
5. **Generator MW.** Each permit restates all equipment at the site, so only the site's latest permit with
   equipment rows is used, and each generator is counted once:

   | Generator | Placed at |
   |---|---|
   | New | That permit's approval date |
   | Existing, with a full date | That date |
   | Existing, with a year only | The site's earliest known permit date in that year; if there is none, 1 July of that year |
   | Existing, with no year | The site's first known date |

   The last two cases are counted in `new_mw_placed_by_rule`. Temporary or commissioning engines, fire
   pumps and boilers are left out.

## Columns of table_a.csv

| Column | Meaning |
|---|---|
| fips, county, quarter, year, qtr | Locality and period |
| permits_all | Distinct permit dates in the quarter, from all sources |
| permits_deq_list | Of those, how many are on DEQ's list |
| permits_unreviewed | Of those, how many come only from a scanned PDF or flagged value that nobody has checked yet |
| new_sites / new_sites_core | Sites whose first date falls in the quarter |
| cum_sites / cum_sites_core | Sites with a first date on or before the quarter |
| new_sites_first_date_unreviewed | New sites whose first date is still unreviewed |
| county_has_permits | yes if the locality ever has a site |
| new_mw, cum_mw (and `_core`) | Generator MW added in the quarter, and the running total (after the equipment check) |
| new_mw_placed_by_rule | MW placed by the year-only or no-year rule in rule 5 |

## Known limits (put these in the write-up)

- **Missing early history.** DEQ's list holds only the latest permit per application. Earlier permits come
  from the PDFs, so a site whose PDFs mention no earlier permit may really be older than its first date.
- **Old equipment.** `site_first_dates.csv → older_equipment_than_first_date = yes` marks sites whose
  equipment years are earlier than any permit date we can see. Those sites existed before their first date.
- **Unreviewed dates.** While the review is unfinished, some dates come from unchecked PDF text; see the
  `*_unreviewed` columns.
- **2026 permits.** Permits from 2026 fall after the panel, so they aren't counted. They're still in the
  helper tables.
