# Table A: data-center permits by county × quarter

Turns Virginia DEQ's list of data-center air permits and the 193 permit PDFs into **table A**: permits and
data-center sites per Virginia county/city per quarter, 2005Q1–2025Q4.

The pipeline has three kinds of folder:

| Folder | Holds | Who changes it |
|---|---|---|
| [`raw/`](raw/) | Source files as downloaded or hand-cleaned | Nobody: replace only with a new download, and log it |
| [`manual/`](manual/) | Hand decisions: PDF review, generator checks | People, one signed row per decision |
| [`output/`](output/) | Everything the scripts make | Scripts only; delete it and rerun to get the same files |

Plus [`scripts/`](scripts/) (numbered steps) and [`docs/`](docs/) (rules, decision log, full write-ups).

## Status

| Part | State |
|---|---|
| DEQ list cleaned, 248 permits, 196 sites, all with FIPS | Done |
| Permit dates read from PDFs (supersedes sentence, introduction, history tables, equipment tables) | Done |
| Hand review of flagged values: 61 flags, 16 corrections | Done, all signed |
| Table A (counts) | Done: 448 permits, 165 new sites in 2005–2025 |
| Site labels (operator, category) | Made by name rules; **not yet reviewed** |
| Generator MW (steps 4–7) | Draft rows exist; **not checked**, so not in table A |

## Rebuild table A

From inside `scripts/`, with the files as committed:

```
python 03_extract_fixed.py
python 08_table_a.py
```

Expected: `515 site-dates`, `196 sites (107 with a first date found only in a PDF)`, `11172 rows`.
If you get different numbers, something in `raw/`, `manual/` or a script changed. Check `git log` / `git diff`.

## Full run order

| Step | Script | Does | Hand work afterwards |
|---|---|---|---|
| 0 | `00b_download_browser.py` | Downloads every linked PDF into `raw/pdfs/` (`00_download.py` is the plain version; DEQ blocks it) | Press Enter once the page loads |
| 1 | `01_manifest.py` | Checksums and page counts; lists missing PDFs | Check `output/pdfs_missing.csv` |
| 2 | `02_text.py` | PDF → text with pdfplumber; flags scanned files | None |
| 3 | `03_extract_fixed.py` | Reads permit dates and other fields; flags what needs a person | None |
| 3b | `03b_review_sheet.py` | Builds/refreshes the review worksheet, keeping everything already typed | Review each row ([`docs/review_guide.md`](docs/review_guide.md)) |
| 8 | `08_table_a.py` | Builds permit events, site first dates and table A | None |

Generator MW, later:

| Step | Script | Does |
|---|---|---|
| 7 | `07_equipment_draft.py` | Drafts one row per generator line; `--start-checking` copies drafts into `manual/equipment_entry.csv` (done once already) |
| 4 | `04_equipment_template.py` | Adds starter rows for PDFs with no equipment rows (older manual route) |
| 5 | `05_agreement.py draw 20` / `compare` | Second-person check on 20 permits |
| 6 | `06_merge.py` | Builds `output/generators.csv` and `permits_v4.csv` from checked rows; stops while flags are unsigned |
| 8 | `08_table_a.py` | Adds MW columns once checked rows cover at least 90% of permits |

How to check the generator rows: [`docs/equipment_check.md`](docs/equipment_check.md).

## Rules

1. Never edit `raw/` or `output/` by hand. People type only into `manual/`.
2. Scripts never overwrite a DEQ-list column; values read from PDFs go in `pdf_` columns.
3. A hand decision counts only when `decided_by` (or `checked_by`) has a name.
4. Every added value says where it came from (file, page, source sentence).
5. Judgment calls go in [`docs/decision_log.csv`](docs/decision_log.csv).
6. Save CSVs as **CSV UTF-8**. If Excel turns `2018-08-10` into `8/10/18`, the scripts convert it back,
   but FIPS codes losing their leading characters will not be fixed. Check before committing.

## Known issues

- Sites 74198 and 74201 (Fauquier) both come from registration 40902, so one early site is counted twice from 2002.
- 52221-9's earlier permits are given as years only, so they are left out.
- 2026 permits are kept in the site files but fall outside the panel.
- `earliest_equipment_year` in `site_first_dates.csv` comes from unchecked draft rows: a hint only.
