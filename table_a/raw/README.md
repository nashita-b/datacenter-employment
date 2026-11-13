# Raw inputs

Never edited by the scripts. Replace a file only with a new download, and record it in `docs/decision_log.csv`.
Full column descriptions and how each source was obtained are in the Data Sources doc, section 5.

| Path | What | Rows |
|---|---|---|
| `census/counties.txt` | Census 2020 county/county-equivalent list, Virginia; pipe-delimited (`\|`) | 133 localities |
| `permits/permits.csv` | DEQ's data-center air permit list (saved Nov 12, 2026) plus permits from six Internet Archive captures (Sept 2025 – Sept 2026), cleaned by hand | 248 permits |
| `permits/site_lookup.csv` | Operator and facility category per site, from rules on the site name; `reviewed` is blank until a person checks it | 196 sites |
| `pdfs/<reg_app_raw>.pdf` | Permit PDFs downloaded Nov 12, 2026 (74331-1 has no PDF online) | 193 files, ~100 MB |

## Key columns

**permits.csv:** `reg_app_raw` (permit ID, e.g. `74080-8`), `site_id` (registration number = the site),
`permit_date` (YYYY-MM-DD), `permit_qtr`, `permit_type` (mNSR / SOP / Title V), `locality`, `fips`,
`pdf_url`, `row_source` (current page, or which archive captures). `pdf_file` is a suggested name only;
the real files are named `<reg_app_raw>.pdf`.

**site_lookup.csv:** `site_id`, `latest_name`, `all_names`, `locality`, `operator`, `operator_type`,
`facility_category` (commercial data center, own data center, telecom, unclear), `confidence`, `basis`, `reviewed`.

**counties.txt:** `STATEFP` + `COUNTYFP` = 5-digit FIPS; `COUNTYNAME`; `CLASSFP` (H1 county, C7 independent city).

## Checking you have the same PDFs

`output/pdf_manifest.csv` has a SHA-256 checksum for every PDF. A file with a different checksum is a
different document, even if the name matches.

## Adding new permits later

1. Add the new rows to `permits.csv` (same columns, `row_source` saying where they came from).
2. Add a `site_lookup.csv` row for any new site.
3. Run step 0 to fetch the new PDFs (existing ones are skipped), then steps 1–3b, review, and 8.
