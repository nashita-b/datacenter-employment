# Sources for table B

## BLS Quarterly Census of Employment and Wages (QCEW)

- Page: <https://www.bls.gov/cew/downloadable-data-files.htm>
- Files used: `YYYY_annual_by_area.zip` and `YYYY_qtrly_by_area.zip` (see [`../raw/README.md`](../raw/README.md))
- Selection: private ownership (`own_code` 5), all establishment sizes (`size_code` 0), county-level aggregation for each industry (`agglvl_code` 71 for total private, 74 for construction and retail, 75 for specialty trades), industries 10, 23, 238 and 44-45
- Values withheld by BLS carry `disclosure_code` "N" and are left blank in table B
- Annual files give annual average employment, average weekly wage and establishments; quarterly files give three monthly employment values (averaged), average weekly wage and establishments
- The 2025 data show far more withheld construction values than earlier years. No explanation was found in BLS notes.

| File group | Download date |
|---|---|
| Annual 2020–2025 | 2026-11-11 |
| Annual 2005–2018 | ____ |
| Quarterly 2019–2026 | ____ |

## Other tables

- Table A: [`../table_a/`](../table_a/). Permits and sites per county and quarter, from Virginia DEQ's permit list and permit PDFs
- Table C: [`../table_c/`](../table_c/). `region`, `rucc_edition`, `rucc` and `metro` by locality and year (USDA rural-urban continuum codes, 2003, 2013 and 2023 editions)
