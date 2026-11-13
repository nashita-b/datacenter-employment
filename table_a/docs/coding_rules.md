# Coding rules for manual/equipment_entry.csv

Enter **one row per equipment line as printed** in the permit's Equipment List, in the order it appears.

| Column | Rule |
|---|---|
| reg_app_raw | File name of the PDF without `.pdf` |
| page | PDF page number where the line appears (the page count in your PDF viewer, not the number printed on the page) |
| heading_as_printed | The heading the line sits under, copied exactly (e.g. "Equipment permitted prior to the date of this permit") |
| ref_nos | Reference numbers as printed (e.g. "EG07 to EG15") |
| count | Number of units on the line. Use the number in brackets if given ("Thirty-two (32)"), else count the reference numbers. If the two disagree, enter the bracketed number and explain in notes |
| kw_each | kW per unit from the capacity column. If the capacity column gives only horsepower, use the kW in the description. **Never convert horsepower to kW yourself**; leave blank and note it |
| bhp_each | Horsepower per unit if printed |
| year_value | The date or year exactly as printed for that line (dates as YYYY-MM-DD) |
| year_type | `installation` (column labelled installation date), `original permit` (column labelled original permit date), `unlabelled` (a year with no label, e.g. in brackets), `model year` (labelled model year), `none` |
| equipment_type | `generator` (emergency/backup engine-generator), `boiler`, `temporary` (transitory, construction or commissioning engine), `other` (fire pumps, tanks, exempt units) |
| new_or_existing | `new` if the heading says included in the project / to be added / proposed / to be constructed; `existing` if it says previously permitted / permitted prior / other permitted equipment |
| enterer | Your name or initials |
| notes | Anything unusual |

## Special cases
- **Alternative models** ("Cummins … or Caterpillar …"): one row, counted once, with the shared kW. Note "alternatives".
- **The same equipment under two headings** (e.g. boilers in both the project and prior lists): enter it once, under the project heading.
- **Exempt equipment** tables: enter as `other`. Capacity totals use generators only.
- **Can't read a value**: leave it blank and write why in notes. Don't guess.
- **A rule doesn't fit**: stop, decide as a team, add the decision to `docs/decision_log.csv`, then update this file.
