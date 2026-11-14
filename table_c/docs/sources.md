# Source files

| Input | Publisher | Files and acquisition |
|---|---|---|
| Permits | Virginia DEQ via Nashita's Table A | Use ../table_a/output/table_a.csv. Table A documents DEQ collection and PDF review. |
| ACS five-year estimates | U.S. Census Bureau | ACS5-2009.json through ACS5-2024.json are saved Census Data API responses for Virginia county equivalents, from https://api.census.gov/data/{year}/acs/acs5. File headers preserve the exact variable list. |
| Land area and geography | U.S. Census Bureau | counties_2025.zip, the national county file from https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html. |
| Employment | Bureau of Labor Statistics | QCEW_source_01.zip through QCEW_source_13.zip package the original industry CSVs selected from the annual by-industry archives available at https://www.bls.gov/cew/downloadable-data-files.htm. Together they contain three untouched source CSVs per year, stored in nested ZIPs. |
| Rural–urban classifications | USDA Economic Research Service | code93.xls, ruralurbancodes2003.xls, ruralurbancodes2013.xls, Ruralurbancontinuumcodes2023.xlsx from https://www.ers.usda.gov/data-products/rural-urban-continuum-codes. |

These are snapshots from the November 2026 project workspace. Exact acquisition dates for every source could not be established. Use the bundled files to reproduce the snapshot. The live publisher files may be revised.

