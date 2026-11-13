# Reviewing flagged PDF values

Needed only when the PDFs or the extraction change. The current review (61 flags, 16 corrections) is
complete and signed.

## Steps

1. From `scripts/`, run `python 03_extract_fixed.py`, then `python 03b_review_sheet.py`.
   The worksheet `manual/review_decisions.csv` now has one row per flag, sorted by priority, and keeps
   everything typed before.
2. Work through the rows with a blank `decided_by`. For each one, open `raw/pdfs/<reg_app_raw>.pdf`
   and follow `what_to_check`:

   | Row | What to write in `decided_value` |
   |---|---|
   | `whole_file`, dates listed | Compare each listed date with the PDF. All correct → `checked`. One wrong or missing → `checked`, **and** add a correction row (below) |
   | `whole_file`, image-only | Add correction rows for any permit dates in the PDF, then `checked` |
   | `whole_file`, no dates read | Look for a "supersedes … dated" sentence, an INTRODUCTION permit list or an equipment-table date column. Add rows for what you find, else `checked` |
   | `pdf_approved_date` | The signature or "Approved on" date, `YYYY-MM-DD`. Record only: table A keeps DEQ's date |
   | `pdf_intro_permit_dates`, years only | Leave blank; no permit is added without a full date |
   | title / permittee / address | Leave blank; note `not needed for table A` |

3. Put your name in `decided_by`, the date in `date`, and where you looked in `note` (e.g. "p.1 supersedes sentence").
4. Save as CSV UTF-8 and run `python 08_table_a.py`.

## Correction rows

Add a new row at the bottom with only `reg_app_raw`, `field`, `decided_value`, `decided_by`, `date`, `note`:

```
73370-12,pdf_supersedes_date,2010-11-18,Nashita,2026-11-13,p.1 "vour permit dated" (OCR)
```

| `field` | Holds |
|---|---|
| `pdf_supersedes_date` | Date(s) in "This permit supersedes/replaces your permit dated …" |
| `pdf_intro_permit_dates` | Earlier permit approval dates listed in the INTRODUCTION |
| `pdf_equipment_permit_dates` | Dates in the equipment tables' original-permit-date column |
| `pdf_history_table` | Approval dates in a combined permit's history table |

- A correction **replaces the whole field**, so list every correct date, separated by `;`.
- A signed row with a blank `decided_value` removes the field (use it for dates that belong to another
  registration, or exemption dates).

## What never counts as a permit date

Application or supplemental-information dates, exemption dates, dates in square brackets (condition
dates), dates with a clock time (log templates), bare years, model numbers that look like years
(e.g. "Kohler 2000REOZMD"), and permits tagged "(Reg. No. …)" with a different registration number.
