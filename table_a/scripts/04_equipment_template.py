"""Step 4: prepare the manual equipment-entry sheet.
Adds one starter row per PDF that is not yet in manual/equipment_entry.csv, with the page(s) where the
equipment list appears. Existing entries are never changed.
People then fill in one row per equipment line as printed (see docs/coding_rules.md)."""
import re
from common import *

FIELDS = ["reg_app_raw", "page", "heading_as_printed", "ref_nos", "count", "kw_each", "bhp_each",
          "year_value", "year_type", "equipment_type", "new_or_existing", "enterer", "notes"]
path = MANUAL / "equipment_entry.csv"
rows = read_csv(path)
done = {r["reg_app_raw"] for r in rows}
added = 0
for txt in sorted(TEXT.glob("*.txt")):
    if txt.stem in done:
        continue
    t = txt.read_text(encoding="utf-8")
    pages = sorted({t.count("[[PAGE", 0, m.start()) for m in re.finditer(r"Equipment List|Equipment Description", t, re.I)})
    rows.append(dict(reg_app_raw=txt.stem, page=" ".join(map(str, pages)),
                     notes="STARTER ROW: replace with one row per equipment line"))
    added += 1
write_csv(path, rows, FIELDS)
print(f"{added} starter rows added to manual/equipment_entry.csv ({len(rows)} rows total)")
