# Virginia data centers and trade-labor employment: table construction

Code, inputs and notes for building the project's analysis tables. **Each table has its own folder**
holding everything needed to rebuild it, so anyone can check, rerun or extend it without touching other tables.

| Folder | Builds | One row per | Status |
|---|---|---|---|
| [`table_a/`](table_a/) | Data-center air permits and sites, from Virginia DEQ's permit list and permit PDFs | county/city × quarter, 2005Q1–2025Q4 | Done (counts); generator MW not yet checked |
| [`table_b/`](table_b/) | Virginia QCEW private employment (total, construction, specialty trades, retail) merged with table A's permit counts and table C's region and rural-urban fields | county/city × period, 2005–2026Q1 (annual rows to 2018, quarterly rows from 2019) | Done; team decisions open on 2025 construction values, the RUCC rule and Alexandria |
| `table_c/` … | *add yours* | | |

## Using a finished table

Each table's final files are in its `output/` folder, with column meanings in `output/README.md`.
For table A:

- [`table_a/output/table_a.csv`](table_a/output/table_a.csv): 133 localities × 84 quarters = 11,172 rows
- [`table_a/output/site_first_dates.csv`](table_a/output/site_first_dates.csv): one row per data-center site (196)

For table B:

- [`table_b/output/tableB_v2.csv`](table_b/output/tableB_v2.csv): 133 localities × 43 periods = 5,719 rows, 45 columns
- [`table_b/output/tableB_annual.csv`](table_b/output/tableB_annual.csv): annual-only QCEW panel, 2005–2025. Use it for any series or plot that crosses 2018 to 2019
- [`table_b/output/host_suppression.csv`](table_b/output/host_suppression.csv): how often BLS withholds construction and specialty-trade values in each host locality

**Shared join key for every table:** `fips` (5-digit county/city code **stored as text**, e.g. `"51107"`)
+ `quarter` (`"2015Q3"`), or `fips` + `year` for annual tables.

Table B mixes annual and quarterly rows. Quarterly rows (2019Q1 on) have `qtr` 1–4 and a `period_label` such as
`"2019Q3"`, which matches table A's `quarter`. Annual rows (2005–2018) have `qtr` = 0 and a `period_label` such as `"2012"`,
so join them on `fips` + `year`. Values from the two kinds of row are not directly comparable (see
[`table_b/output/README.md`](table_b/output/README.md)).

```python
import pandas as pd
a = pd.read_csv("table_a/output/table_a.csv", dtype={"fips": str})
b = pd.read_csv("table_b/output/tableB_v2.csv", dtype={"fips": str})
```

## Adding a table

1. **Pull first** (GitHub Desktop: *Fetch origin → Pull*) so you have everyone's latest work.
2. Make a folder next to `table_a/`, named after the table (`table_b/`), with the same layout:

   ```
   table_b/
     README.md      what the table is, status, how to rebuild it (template below)
     requirements.txt
     raw/           source files exactly as downloaded; never edited
     manual/        hand decisions, if any, one signed row each
     scripts/       numbered steps: 01_..., 02_...
     output/        everything the scripts make, plus output/README.md with the columns
     docs/          sources, decisions (decision_log.csv), caveats
   ```

3. Build it so that deleting `output/` and rerunning the scripts gives the same files.
4. Commit small and often, with messages that say what changed and why.

### README template for a table folder

```markdown
# Table B: <what it measures>

- **Builds:** output/<file>.csv, one row per <unit>, <years>
- **Sources:** publisher, URL, download date, how obtained (details in docs/)
- **Status:** what's done, what's unchecked
- **Rebuild:** commands in order, with the expected row counts
- **Columns:** see output/README.md
- **Known issues:** anything a user of the table must know
```

## Rules for every table

- **Raw files are never edited.** Clean with a script. Opening a CSV in Excel and saving can rewrite dates
  and drop leading characters from FIPS codes.
- **Hand decisions are rows in `manual/`**, signed with a name. Judgment calls are logged in `docs/decision_log.csv`.
- **Every added value says where it came from.**
- **Don't edit another table's folder** without asking its owner.
- **Paths are relative** to the table folder, never `C:\Users\...` or `/Users/...`.
- **Dates `YYYY-MM-DD`, quarters `YYYYQn`, FIPS as 5-character text.**
- **Size:** GitHub refuses files over 100 MB. Put big downloads in a `large/` subfolder (ignored by git)
  and say in the README how to get them.
- **No passwords, API keys or personal information.**