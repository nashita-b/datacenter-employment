"""Step 3: extract fixed fields from each permit's text and flag anything that fails a check.
Outputs: output/pdf_fields_auto.csv (one row per PDF)
         output/review_queue.csv   (one row per flagged field; a person resolves each in manual/review_decisions.csv)
Every extracted value records how it was found (the *_source columns), so a reviewer can check it."""
import re
from common import *

permits = {r["reg_app_raw"]: r for r in read_csv(RAW_PERMITS) if r.get("reg_app_raw")}
quality = {r["reg_app_raw"]: r for r in read_csv(OUT / "text_quality.csv")}
ANYDATE = "(" + DATE + "|" + NUMDATE + ")"

def page_of(text, pos):
    return text.count("[[PAGE", 0, pos) or 1

fields, queue = [], []
def flag(reg, field, found, reason, page=""):
    queue.append(dict(reg_app_raw=reg, field=field, found=found, reason=reason, page=page))

TITLES = {"STATIONARYSOURCEPERMITTOCONSTRUCTANDOPERATE": "STATIONARY SOURCE PERMIT TO CONSTRUCT AND OPERATE",
          "STATIONARYSOURCEPERMITTOMODIFYANDOPERATE": "STATIONARY SOURCE PERMIT TO MODIFY AND OPERATE",
          "STATIONARYSOURCEPERMITTOOPERATE": "STATIONARY SOURCE PERMIT TO OPERATE",
          "STATIONARYSOURCEPERMITTOCONSTRUCT": "STATIONARY SOURCE PERMIT TO CONSTRUCT"}

for txt in sorted(TEXT.glob("*.txt")):
    reg = txt.stem
    t = txt.read_text(encoding="utf-8")
    one = re.sub(r"\s+", " ", t)
    p = permits.get(reg, {})
    site = p.get("site_id", "")
    r = dict(reg_app_raw=reg, site_id=site)
    scanned = quality.get(reg, {}).get("scanned_suspect") == "yes"
    if len(one.strip()) < 100:
        r["scanned_suspect"] = "yes"
        flag(reg, "whole_file", "", "no readable text (image-only scan): enter values by hand from the PDF")
        fields.append(r); continue

    # Registration number. OCR can garble one mention; accept site_id if it appears, and note the rest.
    regs = sorted(set(re.findall(r"Registration (?:No\.?|Number)\s*:?\s*(\d{5})", one, re.I)))
    if site in regs:
        r["pdf_registration_no"] = site
        r["pdf_registration_note"] = ("other readings: " + ";".join(x for x in regs if x != site)) if len(regs) > 1 else ""
    else:
        r["pdf_registration_no"] = ";".join(regs)
        flag(reg, "pdf_registration_no", r["pdf_registration_no"],
             "not found" if not regs else f"does not match site_id {site}")

    # Title: compare on letters only, so OCR spacing ("STATIONARYS OURCE") doesn't matter
    letters = re.sub(r"[^A-Z]", "", one[:20000].upper())
    found = [v for k, v in TITLES.items() if k in letters]
    found = [v for v in found if not any(v != w and w.startswith(v) for w in found)]   # keep the longest
    if not found and re.search(r"Title V permit", one, re.I):
        found = ["TITLE V OPERATING PERMIT"]
    r["pdf_title"] = ";".join(found)
    if not found:   # several titles = several permits combined in one document; recorded, not flagged
        flag(reg, "pdf_title", "", "not found")

    # Approval date, in order of preference
    appr, src, page = "", "", ""
    m = re.search(r"Approved (?:as amended )?on\s*:?\s*[~_]?\s*" + ANYDATE, one, re.I)
    if m:
        appr, src, page = to_iso(m.group(1)), "approved on", page_of(one, m.start())
        am = re.search(r"(?:Last )?Amended(?: on)?\s*:?\s*" + ANYDATE, one[m.end():m.end() + 200], re.I)
        if am and to_iso(am.group(1)):
            r["pdf_original_approval_date"] = appr
            appr, src = to_iso(am.group(1)), "amended on (original approval kept separately)"
    if not appr:
        m = re.search(ANYDATE + r"\s+" + ANYDATE + r"\s+Effective Date\s+Expiration Date", one)
        if m:
            appr, src, page = to_iso(m.group(1)), "Title V effective date", page_of(one, m.start())
    if not appr:
        m = re.search(ANYDATE, one[:2500])
        if m and to_iso(m.group(1)):
            appr, src, page = to_iso(m.group(1)), "cover letter date (no approval line found)", page_of(one, m.start())
    r["pdf_approved_date"], r["pdf_approved_source"] = appr, src
    if not appr or not plausible(appr):
        flag(reg, "pdf_approved_date", appr, "not found" if not appr else "implausible date", page)
    elif p.get("permit_date") and appr != p["permit_date"]:
        flag(reg, "pdf_approved_date", appr,
             f"differs from permit_date {p['permit_date']} in the DEQ list (found via {src})", page)
    elif src.startswith("cover letter") and scanned:
        flag(reg, "pdf_approved_date", appr, "taken from the cover letter of a scanned file; confirm", page)

    # Superseded permit
    sup = re.findall(r"supersedes (?:your|the) permit(?: document)?\s*:?\s*dated\s+" + ANYDATE, one, re.I)
    vals = sorted({to_iso(v) for v in sup} - {""})
    r["pdf_supersedes_date"] = ";".join(vals)
    m = re.search(r"supersedes (?:your|the) permit", one, re.I)
    r["pdf_supersedes_page"] = page_of(one, m.start()) if m else ""
    # combined permits can supersede several documents, so several dates are fine; implausible ones are not
    if any(not plausible(v) for v in vals):
        flag(reg, "pdf_supersedes_date", r["pdf_supersedes_date"], "implausible date", r["pdf_supersedes_page"])

    # Introduction: past permit approvals and application dates
    intro_m = re.search(r"INTRODUCTION(.*?)Any changes in the permit application", one, re.I | re.S)
    intro = intro_m.group(1) if intro_m else ""
    r["pdf_intro_page"] = page_of(one, intro_m.start()) if intro_m else ""
    past = [to_iso(v) for v in re.findall(r"(?:permit approval|amendment|permit) dated\s+" + ANYDATE, intro, re.I)]
    r["pdf_intro_permit_dates"] = ";".join(dict.fromkeys(d for d in past if d))
    apps = re.findall(r"applications? dated\s+((?:" + DATE + r"(?:\s*,?\s*(?:and\s+)?)?)+)", intro, re.I)
    app_dates = [to_iso(d) for a in apps for d in re.findall(DATE, a)]
    r["pdf_application_dates"] = ";".join(dict.fromkeys(d for d in app_dates if d))
    r["pdf_intro_years_only"] = ";".join(re.findall(r"(\d{4}) (?:permit|application)", intro))
    if r["pdf_intro_years_only"] and not r["pdf_intro_permit_dates"]:
        flag(reg, "pdf_intro_permit_dates", r["pdf_intro_years_only"],
             "introduction gives only years; no row can be added without a full date", r["pdf_intro_page"])
    bad = [d for d in past + app_dates if d and not plausible(d)]
    if bad:
        flag(reg, "pdf_intro_permit_dates", ";".join(bad), "implausible date", r["pdf_intro_page"])

    # Original permit dates printed in equipment tables
    # (dates in square brackets are condition effective dates, not equipment dates, so they're skipped)
    # Only the equipment tables are searched: each starts at an "Equipment List / to be Constructed /
    # Previously Permitted / permitted prior / included in the project" heading and ends at the next
    # numbered condition heading (e.g. "5. Operating Limitations"). Dates followed by a clock time
    # ("1/1/2008 0:00") are operating-log entries, not permit dates, and are skipped.
    eq = []
    for m in re.finditer(r"Equipment\s+(?:List|to\s+be\s+[Cc]onstructed|[Pp]reviously\s+[Pp]ermitted|"
                         r"permitted\s+prior|included\s+in\s+the\s+project|to\s+be\s+added)", t):
        block = t[m.start(): m.start() + 15000]
        end = re.search(r"\n\s*\d{1,2}\.\s+(?!Equipment)[A-Z][A-Za-z]+(?:\s+[A-Za-z]+){0,4}\s*[-\u2013(]", block[200:])
        block = block[: 200 + end.start()] if end else block[:6000]
        # month-name dates anywhere in the table ("None  January 30, 2025"), except [bracketed] condition dates
        eq += re.findall(r"(?<!\[)(" + DATE + r")(?!\s*\])", re.sub(r"\s+", " ", block))
        eq += re.findall(r"(?<!\[)\b(" + NUMDATE + r")\b(?!\])(?!\s+\d{1,2}:\d\d)", block)
    r["pdf_equipment_permit_dates"] = ";".join(dict.fromkeys(d for d in (to_iso(x) for x in eq) if d and plausible(d)))

    # Permit-history table in combined permits ("Minor NSR: 4/4/2007  7/28/2006 ..."). Only the first date
    # on each row is taken: it sits in the "Approval/Amendment Date" column; later dates are application dates.
    # Exemptions are recorded but are not permits, so 06_merge does not turn them into rows.
    hist = re.findall(r"(?m)^\s*((?:Superseded SOP|Minor NSR(?: [Aa]mendment| exemption)?|Amendment))\s*:\s*(" + NUMDATE + ")", t)
    r["pdf_history_table"] = ";".join(f"{lab.strip()}={to_iso(d)}" for lab, d in hist if to_iso(d))
    r["pdf_history_page"] = page_of(t, re.search(r"(?m)^\s*(?:Superseded SOP|Minor NSR)", t).start()) if hist else ""

    # Permittee: block after the opening sentence, up to the registration number or "is authorized"
    pm = re.search(r"Abatement of A ?ir Pollution\s*[,.]\s*(.{3,200}?)\s+(?:Registration N|Facility ID|is authorized)",
                   one, re.I | re.S)
    r["pdf_permittee"] = pm.group(1).strip(" ,.") if pm else ""
    if not pm:
        flag(reg, "pdf_permittee", "", "not found")

    # Site address
    loc = re.search(r"located\s*\.?\s*(?:at|on)\s*:?\s*(.{5,300}?)\s+(?:in accordance with|This (?:permit|amendment) is issued)",
                    one, re.I | re.S)
    r["pdf_site_address"] = re.sub(r"\.\s*$", "", loc.group(1).strip()) if loc else ""
    if not loc:
        flag(reg, "pdf_site_address", "", "not found")

    r["scanned_suspect"] = "yes" if scanned else "no"
    if scanned:
        flag(reg, "whole_file", "", "scanned or OCR text: check every extracted value against the PDF")
    fields.append(r)

cols = ["reg_app_raw", "site_id", "pdf_registration_no", "pdf_registration_note", "pdf_title",
        "pdf_approved_date", "pdf_approved_source", "pdf_original_approval_date", "pdf_supersedes_date",
        "pdf_supersedes_page", "pdf_intro_permit_dates", "pdf_application_dates", "pdf_intro_years_only",
        "pdf_intro_page", "pdf_equipment_permit_dates", "pdf_history_table", "pdf_history_page", "pdf_permittee", "pdf_site_address", "scanned_suspect"]
write_csv(OUT / "pdf_fields_auto.csv", fields, cols)
write_csv(OUT / "review_queue.csv", queue, ["reg_app_raw", "field", "found", "reason", "page"])
print(f"{len(fields)} PDFs read; {len(queue)} items flagged for review "
      f"({len({q['reg_app_raw'] for q in queue})} PDFs)")