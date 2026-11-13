# Hand decisions

The only folder people type into. Scripts read these files but never overwrite what you typed
(`03b` and `07 --start-checking` back the file up first, then keep every typed value).

**A row counts only when it is signed:** `decided_by` in the review file, `checked_by` or `enterer` in
the equipment files. An unsigned row is ignored, so a half-finished edit can't change the results.

| File | Status | Rows |
|---|---|---|
| `review_decisions.csv` | **Complete**: 61 flags signed + 16 correction rows | 77 |
| `equipment_entry.csv` | **Not checked**: 189 draft rows from `07`, 21 worked examples (`Claude (example; verify)`), 1 hand-entered row (52173-1) | 211 |
| `equipment_entry_coder2.csv` | Empty template for the second-person agreement check | 0 |

## review_decisions.csv

| Column | Filled by | Meaning |
|---|---|---|
| `priority` | script | `1 affects table A`, `2 record only`, `3 quick`; blank (or `correction` after 03b reruns) for rows people added |
| `reg_app_raw` | script / you | Which permit |
| `field` | script / you | What is being decided, e.g. `whole_file`, `pdf_supersedes_date`, `pdf_equipment_permit_dates` |
| `found` | script | What the script read |
| `reason` | script | Why it was flagged |
| `what_to_check` | script | Instructions, with the dates read from that PDF |
| `decided_value` | you | The right value from the PDF; dates `YYYY-MM-DD`, several separated by `;`. `checked` on `whole_file` rows. Blank + signed = remove the value |
| `decided_by` | you | Your name. **Without it the row is ignored** |
| `date` | you | Date of the decision |
| `note` | you | Where in the PDF (page, section) |

A correction row replaces the script's **whole** value for that field, so list every correct date, not
only the missing one. How to review: [`../docs/review_guide.md`](../docs/review_guide.md).

## equipment_entry.csv

One row per generator line in a permit's equipment table. Columns and rules:
[`../docs/coding_rules.md`](../docs/coding_rules.md); checking steps:
[`../docs/equipment_check.md`](../docs/equipment_check.md). `checked_by` must hold a name before
`06_merge.py` uses a draft or example row.

## Editing in Excel

Save as **CSV UTF-8**, keep the column names unchanged, and don't sort only some columns. Look at the
`git diff` before committing: it should show only the rows you meant to change.
