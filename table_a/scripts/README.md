# Scripts

Run every script from inside this folder (`cd table_a/scripts`). Paths are set in
`common.py` relative to the `table_a` folder, so nothing depends on where the repo sits on your computer.

| Script | Reads | Writes |
|---|---|---|
| `common.py` | — | Shared paths (`RAW_PERMITS`, `RAW_PDFS`, `MANUAL`, `OUT`, `TEXT`) and CSV helpers |
| `00_download.py` | `raw/permits/permits.csv` | `raw/pdfs/*.pdf`, `output/download_log.csv`. DEQ now answers HTTP 403, so use 00b |
| `00b_download_browser.py` | DEQ page (live) | Same as above, through a real Chrome window. Needs `pip install playwright` and `playwright install chromium` |
| `01_manifest.py` | `raw/pdfs/`, `permits.csv` | `output/pdf_manifest.csv`, `output/pdfs_missing.csv` |
| `02_text.py` | `raw/pdfs/` | `output/text/<reg_app_raw>.txt` (with `[[PAGE n]]` markers), `output/text_quality.csv` |
| `03_extract_fixed.py` | `output/text/`, `permits.csv` | `output/pdf_fields_auto.csv`, `output/review_queue.csv` |
| `03b_review_sheet.py` | review queue, PDF fields, old worksheet | `manual/review_decisions.csv` (backs up the old one first) |
| `04_equipment_template.py` | `output/text/` | Starter rows in `manual/equipment_entry.csv` |
| `05_agreement.py` | the two equipment entry files | `manual/agreement_sample.csv`, `output/agreement_report.csv` |
| `06_merge.py` | permits, PDF fields, decisions, equipment rows | `output/permits_v4.csv`, `output/generators.csv`, `output/equipment_errors.csv` |
| `07_equipment_draft.py` | `output/text/` | `output/equipment_draft.csv`, `output/equipment_permit_totals.csv` |
| `08_table_a.py` | permits, counties, PDF fields, text quality, decisions, site lookup | `output/permit_events.csv`, `output/site_first_dates.csv`, `output/table_a.csv` |

Each script's first lines say what it does, its inputs and outputs, and its rules.

## Changing a script

- Make the change, rerun from that step onward, and compare outputs with `git diff` before committing.
- If counts in table A change, say why in the commit message and add a row to `docs/decision_log.csv`.
- `02_text.py` must stay on pdfplumber: the extraction patterns in `03` were written against its layout,
  and a different converter (e.g. `pdftotext`) would change what is found.
