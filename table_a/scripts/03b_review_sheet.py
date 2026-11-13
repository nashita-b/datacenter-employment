"""Step 3b: build or refresh the review worksheet, manual/review_decisions.csv.
Run it after 03_extract_fixed.py (and again whenever 03 is rerun). It:
  - adds a row for every flag in output/review_queue.csv, sorted by priority, with what_to_check
    listing the exact dates the script read from that PDF (from output/pdf_fields_auto.csv);
  - KEEPS everything people already typed (decided_value, decided_by, date, note) for each flag;
  - KEEPS extra correction rows people added (fields that aren't flags), at the bottom;
  - backs up the old sheet first (manual/review_decisions_backup_<date>.csv).
Only rows with a name in decided_by are used by 06 and 08."""
from common import *

FIELDS = ["priority", "reg_app_raw", "field", "found", "reason", "what_to_check",
          "decided_value", "decided_by", "date", "note"]
DATES = [("supersedes_date", "pdf_supersedes_date", "the 'supersedes your permit dated ...' sentence near the start"),
         ("intro_permit_dates", "pdf_intro_permit_dates", "the INTRODUCTION's list of earlier permits"),
         ("equipment_permit_dates", "pdf_equipment_permit_dates", "the date column of the equipment tables"),
         ("history_table", "pdf_history_table", "the permit-history table (approval column)")]

queue = read_csv(OUT / "review_queue.csv")
auto = {r["reg_app_raw"]: r for r in read_csv(OUT / "pdf_fields_auto.csv")}
sheet = MANUAL / "review_decisions.csv"
old = read_csv(sheet) if sheet.exists() else []
if old:
    write_csv(MANUAL / f"review_decisions_backup_{date.today().isoformat()}.csv", old,
              list(dict.fromkeys(list(old[0]) + FIELDS)))
typed = {(r["reg_app_raw"], r["field"]): r for r in old}

rows, flagged = [], set()
for q in queue:
    reg, f = q["reg_app_raw"], q["field"]
    flagged.add((reg, f))
    a = auto.get(reg, {})
    if f == "whole_file" and "image-only" in q["reason"]:
        pri = "1 affects table A"
        what = ("No text could be read. From the PDF, add one row each for any of pdf_supersedes_date, "
                "pdf_intro_permit_dates, pdf_equipment_permit_dates (YYYY-MM-DD; several separated by ;). "
                "Then write checked here.")
    elif f == "whole_file":
        found = [(lab, a.get(col, ""), where) for lab, col, where in DATES if a.get(col)]
        if found:
            pri = "1 affects table A"
            what = ("Dates the script read: " + " | ".join(f"{lab}={v} (in {where})" for lab, v, where in found) +
                    ". If they match the PDF write checked. If one is wrong or missing, write checked AND add a "
                    "row with that field (e.g. pdf_equipment_permit_dates) and ALL the right dates, separated by ;")
        else:
            pri = "3 quick"
            what = ("No permit dates were read from this file. Glance for a 'supersedes ... dated' sentence, "
                    "an INTRODUCTION list or an equipment-table date column; add rows for any you find, "
                    "otherwise write checked.")
    elif f == "pdf_intro_permit_dates":
        pri, what = "1 affects table A", "Introduction gives years only; leave decided_value blank (no rows added)."
    elif f == "pdf_approved_date":
        pri = "2 record only"
        what = (f"Find the 'Approved on' / signature date (page {q.get('page') or 1}) and write it as YYYY-MM-DD. "
                "Table A uses DEQ's date, so this only documents the difference.")
    else:
        pri = "3 quick"
        what = "Not used in table A. Leave decided_value blank and write 'not needed for table A' in note."
    t = typed.get((reg, f), {})
    rows.append(dict(priority=pri, reg_app_raw=reg, field=f, found=q.get("found", ""), reason=q["reason"],
                     what_to_check=what, decided_value=t.get("decided_value", ""),
                     decided_by=t.get("decided_by", ""), date=t.get("date", ""), note=t.get("note", "")))
rows.sort(key=lambda r: (r["priority"], r["reg_app_raw"], r["field"]))
extra = [dict({k: r.get(k, "") for k in FIELDS}, priority=r.get("priority") or "correction")
         for r in old if (r["reg_app_raw"], r["field"]) not in flagged]
write_csv(sheet, rows + extra, FIELDS)
done = sum(1 for r in rows if r["decided_by"].strip())
print(f"manual/review_decisions.csv: {len(rows)} flags ({done} signed, {len(rows) - done} to do) "
      f"+ {len(extra)} correction rows kept")