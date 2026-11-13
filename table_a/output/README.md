# Script outputs

Everything here is made by the scripts. **Don't edit these files.** To change a result, change a raw file,
a manual decision or a script, then rerun. They are committed so teammates can use them without running anything.

## For analysis

### table_a.csv: one row per county/city × quarter, 2005Q1–2025Q4 (11,172 rows)

| Column | Meaning |
|---|---|
| `fips` | 5-digit county/city code, **read as text** |
| `county` | Name, e.g. Loudoun County, Manassas city |
| `quarter`, `year`, `qtr` | `2015Q3`, 2015, 3 |
| `permits_all` | Distinct permit approvals in the quarter, from DEQ's list or the PDFs |
| `permits_deq_list` | Of those, how many are on DEQ's list |
| `new_sites` | Sites whose first known permit falls in the quarter |
| `new_sites_core` | Same, only sites labelled commercial or own data center |
| `cum_sites`, `cum_sites_core` | Sites with a first permit in or before the quarter (pre-2005 sites included from 2005Q1) |
| `county_has_permits` | yes if the locality ever has a site |
| `permits_unreviewed`, `new_sites_first_date_unreviewed` | Counts resting on unchecked values; all 0 now that review is done |

Totals: 448 permits (197 on DEQ's list), 165 new sites (151 core). The copy shared with the team drops
the two `_unreviewed` columns.

### site_first_dates.csv: one row per site (196)

`site_id`, `site_name`, `operator`, `facility_category`, `label_basis`, `label_reviewed`, `fips`,
`locality`, `first_date`, `first_qtr`, `first_date_source` (DEQ list, or which PDF and which part),
`first_date_status`, `first_date_on_deq_list`, `deq_list_first_date`, `n_known_permit_dates`, `core`,
`earliest_equipment_year` and `older_equipment_than_first_date` (from unchecked drafts: hints only).

### permit_events.csv: one row per site × permit date (515)

`site_id`, `permit_date`, `permit_qtr`, `on_deq_list`, `n_sources`, `sources` (every place the date
appears, with file and page), `best_status`. Use it to trace any count in table A back to a PDF page.

## Pipeline working files

| File | From | One row per |
|---|---|---|
| `download_log.csv` | 00/00b | PDF: URL, status, bytes, time |
| `pdf_manifest.csv` | 01 | PDF: SHA-256, pages, matching permit row |
| `pdfs_missing.csv` | 01 | Permit with no PDF (74331-1) |
| `text/*.txt` | 02 | PDF as text, `[[PAGE n]]` markers |
| `text_quality.csv` | 02 | PDF: pages, characters, OCR-error hits, `scanned_suspect` |
| `pdf_fields_auto.csv` | 03 | PDF: every value read (dates, title, permittee, address) |
| `review_queue.csv` | 03 | Flag needing a person |
| `equipment_draft.csv` | 07 | Draft generator line (unchecked) |
| `equipment_permit_totals.csv` | 07 | Permit: draft generator count and MW, `needs_review` |

`permits_v4.csv`, `generators.csv` and `equipment_errors.csv` appear only after `06_merge.py` runs on
checked equipment rows.

Column-by-column descriptions of the working files are in the Data Processing doc, section 7.
