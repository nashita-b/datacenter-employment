"""Step 6: build the final tables. Stops if any flagged item has no decision.
Inputs : raw/permits/permits.csv, output/pdf_fields_auto.csv, output/review_queue.csv,
         manual/review_decisions.csv, manual/equipment_entry.csv
Outputs: output/permits_v4.csv   (original rows + pdf_ columns + new dated rows found in PDFs)
         output/generators.csv   (one row per generator)
Rules  : original columns are never changed; PDF values go in pdf_ columns; a flagged field is used
         only if a person recorded a decision; new rows come only from full dates in the PDF."""
import re
import sys
from common import *

permits = read_csv(RAW_PERMITS)
auto = {r["reg_app_raw"]: r for r in read_csv(OUT / "pdf_fields_auto.csv")}
queue = read_csv(OUT / "review_queue.csv")
decisions = {(d["reg_app_raw"], d["field"]): d for d in read_csv(MANUAL / "review_decisions.csv")
             if d.get("decided_by", "").strip()}   # a row counts only once someone signs it

# 1. every flag needs a decision
open_items = [q for q in queue if (q["reg_app_raw"], q["field"]) not in decisions]
if open_items:
    write_csv(OUT / "review_open.csv", open_items, list(open_items[0]))
    sys.exit(f"STOP: {len(open_items)} flagged items have no decision in manual/review_decisions.csv "
             f"(listed in output/review_open.csv)")


def norm_decided(v):
    """Spreadsheet programs rewrite 2018-08-10 as 8/10/18 or 8/10/2018 when the file is saved.
    Turn any such date (one or several separated by ;) back into YYYY-MM-DD; leave other text alone."""
    out = []
    for tok in v.split(";"):
        t = tok.strip()
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})", t)
        if m:
            mo, d, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            y = y + 2000 if y < 100 and y <= int(str(date.today().year)[2:]) else (y + 1900 if y < 100 else y)
            t = f"{y:04d}-{mo:02d}-{d:02d}"
        out.append(t)
    return ";".join(out)

def value(reg, field):
    """Auto value unless a person decided otherwise. 'UNREADABLE' -> ''."""
    d = decisions.get((reg, field))
    if d:
        v = norm_decided(d.get("decided_value", "").strip())
        return "" if v.upper() == "UNREADABLE" else v
    return auto.get(reg, {}).get(field, "")

PDF_COLS = ["pdf_title", "pdf_approved_date", "pdf_supersedes_date", "pdf_intro_permit_dates",
            "pdf_application_dates", "pdf_equipment_permit_dates", "pdf_history_table", "pdf_site_address", "pdf_permittee",
            "scanned_suspect"]
orig_cols = list(permits[0])
out = []
for r in permits:
    r = dict(r)
    for c in PDF_COLS:
        r[c] = value(r.get("reg_app_raw", ""), c) if r.get("reg_app_raw") in auto else ""
    r["pdf_reviewed"] = "yes" if any(k[0] == r.get("reg_app_raw") for k in decisions) else ""
    out.append(r)

# 2. new dated rows from the PDFs (supersedes, introduction, equipment original-permit dates)
known = {(r["site_id"], r["permit_date"]) for r in permits}
template = {r["site_id"]: r for r in permits}
new, skipped = [], []
for reg, a in auto.items():
    site = a["site_id"]
    if not site:
        continue
    sources = [("supersedes sentence", value(reg, "pdf_supersedes_date"), a.get("pdf_supersedes_page", "")),
               ("introduction permit list", value(reg, "pdf_intro_permit_dates"), a.get("pdf_intro_page", "")),
               ("equipment original permit date", value(reg, "pdf_equipment_permit_dates"), ""),
               ("permit history table", ";".join(x.split("=")[1] for x in value(reg, "pdf_history_table").split(";")
                                                if "=" in x and "exemption" not in x.lower()), a.get("pdf_history_page", ""))]
    for label, vals, page in sources:
        for d in filter(None, (v.strip() for v in vals.split(";"))):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
                skipped.append((reg, label, d))   # e.g. a year typed into a decision; never becomes a row
                continue
            if not plausible(d) or (site, d) in known:
                continue
            known.add((site, d))
            base = template[site]
            row = {c: "" for c in orig_cols}
            for c in ["site_name", "site_id", "locality", "fips", "operator", "operator_type",
                      "facility_category", "regional_office", "locality_raw"]:
                if c in row:
                    row[c] = base.get(c, "")
            row["permit_date"] = d
            y, m = int(d[:4]), int(d[5:7])
            row["permit_qtr"] = f"{y}Q{(m - 1)//3 + 1}"
            row["row_source"] = f"PDF: {label} in {reg}" + (f", page {page}" if page else "")
            row["flags"] = "added from PDF; permit type and application number not stated"
            for c in PDF_COLS + ["pdf_reviewed"]:
                row[c] = ""
            new.append(row)
final = out + new
for reg, label, d in skipped:
    print(f"not a full date, no row added: {reg} {label} {d!r}")
final.sort(key=lambda r: (r.get("site_id", ""), r.get("permit_date", "")))

# 3. checks
keys = [(r["site_id"], r.get("app_no", ""), r["permit_date"]) for r in final]
assert len(keys) == len(set(keys)), "duplicate site/application/date rows"
assert len(out) == len(permits), "original rows lost"
write_csv(OUT / "permits_v4.csv", final, orig_cols + PDF_COLS + ["pdf_reviewed"])

# 4. generator table from the manual sheet
ALLOWED = {"year_type": {"installation", "original permit", "unlabelled", "model year", "none"},
           "equipment_type": {"generator", "boiler", "temporary", "other"},
           "new_or_existing": {"new", "existing"}}
gens, errors = [], []
regs = {r["reg_app_raw"] for r in permits if r.get("reg_app_raw")}
for i, e in enumerate(read_csv(MANUAL / "equipment_entry.csv"), start=2):
    if "STARTER ROW" in e.get("notes", ""):
        errors.append(f"line {i}: {e['reg_app_raw']} still has only a starter row")
        continue
    if e.get("enterer", "").startswith("Claude") and not e.get("checked_by", "").strip():
        errors.append(f"line {i}: {e['reg_app_raw']} row entered by Claude and not checked yet (checked_by empty)")
        continue
    if e["reg_app_raw"] not in regs:
        errors.append(f"line {i}: {e['reg_app_raw']} not in permit table")
    for k, ok in ALLOWED.items():
        if e.get(k, "") not in ok:
            errors.append(f"line {i}: {k}='{e.get(k, '')}' not allowed")
    try:
        n, kw = int(e["count"]), float(e["kw_each"] or 0)
    except ValueError:
        errors.append(f"line {i}: count/kw_each not a number"); continue
    if e["equipment_type"] == "generator" and not (50 <= kw <= 10000):
        errors.append(f"line {i}: kW {kw} outside 50-10,000")
    for k in range(n):
        gens.append(dict(site_id=e["reg_app_raw"].split("-")[0], reg_app_raw=e["reg_app_raw"], page=e["page"],
                         heading_as_printed=e["heading_as_printed"], ref_nos=e["ref_nos"], unit=k + 1,
                         kw=kw, bhp=e["bhp_each"], year_value=e["year_value"], year_type=e["year_type"],
                         equipment_type=e["equipment_type"], new_or_existing=e["new_or_existing"],
                         enterer=e["enterer"]))
if errors:
    write_csv(OUT / "equipment_errors.csv", [{"error": x} for x in errors], ["error"])
    print(f"WARNING: {len(errors)} equipment-entry problems (output/equipment_errors.csv); "
          f"generators.csv not written")
else:
    write_csv(OUT / "generators.csv", gens, list(gens[0]) if gens else ["site_id"])
print(f"permits_v4.csv: {len(out)} original rows + {len(new)} rows added from PDFs")
