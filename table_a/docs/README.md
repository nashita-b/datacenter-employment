# Documentation

## Full write-ups

These are kept as shared docs and exported here as Markdown so the repo stands on its own.
When a doc changes, export it again (*Export → Markdown*) and replace the file.

| File | Read it for |
|---|---|
| `data_sources.md` | What was downloaded, how, how each source makes its data, limits, raw file columns, re-downloading |
| `data_processing.md` | Cleaning, PDF extraction, hand review, building and joining table A, checks, files and columns, reproducing |
| `table_a_data_guide.md` | Using table A: columns, joining to QCEW, caveats, suggested first analyses |

## Working guides

| File | Use when |
|---|---|
| [`review_guide.md`](review_guide.md) | Reviewing flagged PDF values in `manual/review_decisions.csv` |
| [`table_a.md`](table_a.md) | The rules `08_table_a.py` follows, including the planned MW rules |
| [`equipment_check.md`](equipment_check.md) | Checking generator rows for MW |
| [`coding_rules.md`](coding_rules.md) | Column-by-column rules for `manual/equipment_entry.csv` |
| [`decision_log.csv`](decision_log.csv) | Recording any judgment call: `date, table, issue, decision, reason, impact, who` |

Log a decision whenever you change a rule, replace a raw file, or settle a case the rules don't cover.
One row per decision; never delete old rows.
