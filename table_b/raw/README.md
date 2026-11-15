# Raw files for table B

The BLS zip files are large, so they live in **`raw/large/`**, which git ignores. Nothing in `raw/` is edited by hand
or by a script.

## Get the files

1. Open <https://www.bls.gov/cew/downloadable-data-files.htm>.
2. Download into `raw/large/`, keeping the BLS file names:

| What | File names | Years |
|---|---|---|
| Annual, by area | `YYYY_annual_by_area.zip` | 2005–2018 (used for the annual rows). 2019–2025 are optional and only feed the annual-only panel |
| Quarterly, by area | `YYYY_qtrly_by_area.zip` | 2019–2025, plus 2026 for whichever quarters BLS has released |

3. Record the download date for each file in [`../docs/sources.md`](../docs/sources.md). The most recent quarters can be revised by BLS.

Do not unzip anything. Step 1 reads the Virginia files (file names containing ` 51xxx `) straight from the zips.

## What the files should look like

Each zip holds one CSV per area for the whole country. Virginia has 135 files per zip (133 localities, the statewide file 51000 and an unknown-area file 51999), or 136 for 2005–2013 because of Bedford city (51515).

After step 1, `output/raw_manifest.csv` lists every zip that was read, with its size, modification date and number of Virginia files.
