# Checking the generator rows

The rows are a draft, read automatically from the permit text. Every row needs a person's name in
`checked_by` before `06_merge.py` will use it.

## Steps

1. Run `python scripts/07_equipment_draft.py`. It writes:
   - `output/equipment_draft.csv`: the rows
   - `output/equipment_permit_totals.csv`: one line per permit with generator count and MW (new / existing),
     `needs_review` and the reasons
2. Run `python scripts/07_equipment_draft.py --start-checking` **once**. It copies the draft rows into
   `manual/equipment_entry.csv` for every permit that still has only its starter row. Rows already
   entered by a person are kept, and the old file is backed up first.
3. Split the permits between checkers by `reg_app_raw`. For each permit:
   - Open the PDF at the equipment table (`page` column).
   - **`needs_review = no` (about half):** compare the permit's total generator count and MW in
     `equipment_permit_totals.csv` with the table. If both match, put your name in `checked_by` on that
     permit's rows. This takes about 2 minutes.
   - **`needs_review = yes`:** check each row. Fix `count`, `kw_each`, `year_value`, `year_type` and
     `new_or_existing` where they're wrong, then add your name. The reasons say where to look:

     | Reason | What to check |
     |---|---|
     | `says 'each' but no count found` | The count is missing, so it defaults to 1 |
     | `count taken from reference numbers` | The count came from "1 through 68"-style unit numbers; check it |
     | `reference numbers add to N, count read as M` | The two disagree; one is wrong |
     | `heading doesn't say new or existing` | Decide new or existing from the dates |
     | `scanned PDF` | Check the digits |
     | `no generator rows found: enter by hand` | 12 permits; the starter row is still there. Replace it with real rows. |

   - Delete a row that isn't a real unit, for example a second model offered with "or". Add a row for
     anything the draft missed, with `enterer` = your name.
   - `notes` shows the line of text each row came from, which helps you find it in the PDF.
4. Agreement check: `python scripts/05_agreement.py draw 20`. A second person enters those 20 permits in
   `manual/equipment_entry_coder2.csv` without looking. Then run `python scripts/05_agreement.py compare`.
5. Run `python scripts/06_merge.py`, then `python scripts/08_table_a.py`. The MW columns appear in
   `table_a.csv`.

## How good is the draft

| Check | Result |
|---|---|
| Permits checked by hand | 52432-6 (157 gens, 474.5 MW), 52221-9 (16 gens, 33.05 MW), 73294-16 (18 gens, 39.95 MW), 51232-16 (544 gens) and 11541-3 match exactly. |
| Random clean permits read | 4, all correct |
| Permits not flagged | 99 of 193 |

Known weak spots are tables whose columns are interleaved line by line, and scanned PDFs.
