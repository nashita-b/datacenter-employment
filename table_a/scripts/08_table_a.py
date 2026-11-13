"""Step 8: table A (county x quarter) plus two helper tables. Can run before or after the review:
review decisions in manual/review_decisions.csv are applied when present; otherwise the automatic
values are used and every date says whether a person has checked it.

Inputs : raw/permits/permits.csv, raw/census/counties.txt (Census national county file, Virginia rows),
         output/pdf_fields_auto.csv, output/text_quality.csv, manual/review_decisions.csv (optional)
Outputs: output/permit_events.csv   one row per site and distinct permit date, with every source that gives it
         output/site_first_dates.csv one row per site: first known permit date and where it comes from
         output/table_a.csv         one row per county/city and quarter, 2005Q1-2025Q4

Rules (docs/table_a.md has the long version):
  - A permit date counts only if it's a full date: on DEQ's list, or printed in a permit PDF as a
    "supersedes" date, an introduction permit date, a permit-history-table approval date (not exemptions),
    or an equipment table's original permit date. Application dates and bare years never count.
  - A site's first date is the earliest of those dates. Sites first seen before 2005 are in the 2005Q1 stock.
  - Rows from scanned PDFs and unreviewed flags are kept but marked, so they can be dropped in a check.
  - "core" columns leave out sites labelled telecom or unclear in the site lookup.
"""
import re
from collections import defaultdict
from common import *

START, END = (2005, 1), (2025, 4)
CORE = {"commercial data center", "own data center"}


def qtr(iso):
    return f"{iso[:4]}Q{(int(iso[5:7]) - 1) // 3 + 1}"


permits = read_csv(RAW_PERMITS)
auto = {r["reg_app_raw"]: r for r in read_csv(OUT / "pdf_fields_auto.csv")}
quality = {r["reg_app_raw"]: r for r in read_csv(OUT / "text_quality.csv")}
dec_path = MANUAL / "review_decisions.csv"
decisions = {(d["reg_app_raw"], d["field"]): d for d in read_csv(dec_path)
             if d.get("decided_by", "").strip()} if dec_path.exists() else {}   # signed rows only
queue_path = OUT / "review_queue.csv"
flagged = {(q["reg_app_raw"], q["field"]) for q in read_csv(queue_path)} if queue_path.exists() else set()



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
    """(value, status): a person's decision wins; otherwise the automatic value, marked if it was flagged."""
    d = decisions.get((reg, field))
    if d:
        v = norm_decided(d.get("decided_value", "").strip())
        return ("" if v.upper() in ("UNREADABLE", "CHECKED") else v), "reviewed"
    whole = decisions.get((reg, "whole_file"), {}).get("decided_value", "").strip().upper() == "CHECKED"
    if whole:
        return auto.get(reg, {}).get(field, ""), "reviewed"
    status = "flagged, not reviewed" if (reg, field) in flagged or (reg, "whole_file") in flagged else "automatic"
    return auto.get(reg, {}).get(field, ""), status


# 1. every known permit date per site
events = defaultdict(lambda: {"sources": [], "statuses": set()})
for p in permits:
    if p["permit_date"]:
        e = events[(p["site_id"], p["permit_date"])]
        e["sources"].append("DEQ list" + (f" ({p['reg_app_raw']})" if p.get("reg_app_raw") else ""))
        e["statuses"].add("DEQ list")
        e["on_deq_list"] = True

for reg, a in auto.items():
    site = a["site_id"]
    hist, hs = value(reg, "pdf_history_table")
    hist_dates = ";".join(x.split("=")[1] for x in hist.split(";") if "=" in x and "exemption" not in x.lower())
    for label, field, vals, page in [
        ("supersedes sentence", "pdf_supersedes_date", None, a.get("pdf_supersedes_page", "")),
        ("introduction permit list", "pdf_intro_permit_dates", None, a.get("pdf_intro_page", "")),
        ("equipment original permit date", "pdf_equipment_permit_dates", None, ""),
        ("permit history table", "pdf_history_table", hist_dates, a.get("pdf_history_page", ""))]:
        if vals is None:
            vals, st = value(reg, field)
        else:
            st = hs
        if quality.get(reg, {}).get("scanned_suspect") == "yes" and st != "reviewed":
            st = "scanned PDF, not reviewed"
        for d in filter(None, (v.strip() for v in vals.split(";"))):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) or not plausible(d):
                continue
            e = events[(site, d)]
            e["sources"].append(f"PDF {label} in {reg}" + (f" p.{page}" if page else ""))
            e["statuses"].add(st)

ev_rows = []
for (site, d), e in sorted(events.items()):
    sts = e["statuses"]
    best = ("DEQ list" if "DEQ list" in sts else "reviewed" if "reviewed" in sts else
            "automatic" if "automatic" in sts else sorted(sts)[0])
    ev_rows.append(dict(site_id=site, permit_date=d, permit_qtr=qtr(d), on_deq_list="yes" if e.get("on_deq_list") else "no",
                        n_sources=len(e["sources"]), sources="; ".join(dict.fromkeys(e["sources"])),
                        best_status=best))
write_csv(OUT / "permit_events.csv", ev_rows, list(ev_rows[0]))

# 2. first known date per site
info = {}
for p in sorted(permits, key=lambda r: r["permit_date"], reverse=True):   # latest row's labels win
    info.setdefault(p["site_id"], p)
by_site = defaultdict(list)
for r in ev_rows:
    by_site[r["site_id"]].append(r)
# operator / facility category: from the permit table if it has them, else from raw/permits/site_lookup.csv
# (name-rule labels with their basis; 'reviewed' is blank until a person checks a label)
lpath = ROOT / "raw" / "permits" / "site_lookup.csv"
labels = {r["site_id"]: r for r in read_csv(lpath)} if lpath.exists() else {}
if not labels:
    print("NOTE: raw/permits/site_lookup.csv not found: operator/category blank and *_core columns will be 0")

# earliest equipment year printed in the site's PDFs (from step 7's draft, if it has been run):
# equipment older than the first permit date means the site existed before the dates we can see
eq_year = {}
eq_path = OUT / "equipment_draft.csv"
if eq_path.exists():
    for r in read_csv(eq_path):
        y = r["year_value"][:4]
        if y.isdigit() and r["equipment_type"] == "generator":
            k = r["reg_app_raw"].split("-")[0]
            eq_year[k] = min(eq_year.get(k, y), y)
sites = []
for site, rs in by_site.items():
    if site not in info:
        continue
    first = min(rs, key=lambda r: r["permit_date"])
    deq = [r["permit_date"] for r in rs if r["on_deq_list"] == "yes"]
    p = info[site]
    lab = labels.get(site, {})
    sites.append(dict(site_id=site, site_name=p["site_name"],
                      operator=p.get("operator") or lab.get("operator", ""),
                      facility_category=p.get("facility_category") or lab.get("facility_category", ""),
                      label_basis=lab.get("basis", ""), label_reviewed=lab.get("reviewed", ""),
                      fips=p["fips"], locality=p["locality"],
                      first_date=first["permit_date"], first_qtr=first["permit_qtr"],
                      first_date_source=first["sources"], first_date_status=first["best_status"],
                      first_date_on_deq_list=first["on_deq_list"],
                      deq_list_first_date=min(deq) if deq else "", n_known_permit_dates=len(rs),
                      core="yes" if (p.get("facility_category") or lab.get("facility_category", "")) in CORE else "no",
                      earliest_equipment_year=eq_year.get(site, ""),
                      older_equipment_than_first_date="yes" if eq_year.get(site, "9999") < first["permit_date"][:4] else ""))
sites.sort(key=lambda r: (r["fips"], r["first_date"]))
write_csv(OUT / "site_first_dates.csv", sites, list(sites[0]))

# 3. table A
counties = []
cfile = ROOT / "raw" / "census" / "counties.txt"
for line in cfile.read_text(encoding="utf-8").splitlines()[1:]:
    f = line.split("|")
    if len(f) > 4 and f[0] == "VA":
        counties.append((f[1] + f[2], f[4]))
quarters = [f"{y}Q{q}" for y in range(START[0], END[0] + 1) for q in range(1, 5)
            if (y, q) >= START and (y, q) <= END]
site_of = {s["site_id"]: s for s in sites}
ev_by = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))   # fips -> qtr -> [all, deq list, unreviewed]
for r in ev_rows:
    s = site_of.get(r["site_id"])
    if not s:
        continue
    c = ev_by[s["fips"]][r["permit_qtr"]]
    c[0] += 1
    c[1] += r["on_deq_list"] == "yes"
    c[2] += r["best_status"] not in ("DEQ list", "reviewed", "automatic")
missing = sorted({s["fips"] for s in sites} - {f for f, _ in counties})
if missing:
    raise SystemExit(f"STOP: site FIPS not in counties.txt: {missing}")

# 3b. generator MW (only once output/generators.csv exists, i.e. after the equipment rows were checked
#     and 06_merge.py ran). Each permit restates all equipment at the site, so only the site's latest
#     permit with equipment rows is used, and each generator is placed in time once:
#       new                         -> that permit's approval date
#       existing with a full date   -> that date
#       existing with a year only   -> the site's earliest known permit date in that year, else 1 July
#       existing with no year       -> the site's first known date (counted in mw_placed_by_rule)
#     Temporary/commissioning engines and non-generators are left out.
mw = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0]))   # fips -> qtr -> [mw, mw core, by rule]
gpath = OUT / "generators.csv"
has_mw = gpath.exists() and bool(read_csv(gpath))
if has_mw:
    covered = {g["reg_app_raw"] for g in read_csv(gpath)}
    with_text = {f.stem for f in (OUT / "text").glob("*.txt")}
    if len(covered & with_text) < 0.9 * len(with_text):
        print(f"MW columns left out: generators.csv covers {len(covered & with_text)} of {len(with_text)} permits "
              f"(needs 90%; finish checking the equipment rows and rerun 06_merge.py)")
        has_mw = False
if has_mw:
    pdate = {p["reg_app_raw"]: (auto.get(p["reg_app_raw"], {}).get("pdf_approved_date") or p["permit_date"])
             for p in permits if p.get("reg_app_raw")}
    gens = [g for g in read_csv(gpath) if g["equipment_type"] == "generator"]
    latest = {}
    for g in gens:
        s, reg = g["site_id"], g["reg_app_raw"]
        if s not in latest or pdate.get(reg, "") > pdate.get(latest[s], ""):
            latest[s] = reg
    site_dates = defaultdict(list)
    for r in ev_rows:
        site_dates[r["site_id"]].append(r["permit_date"])
    for g in gens:
        s = g["site_id"]
        if g["reg_app_raw"] != latest[s] or s not in site_of:
            continue
        y, rule = g["year_value"], False
        if g["new_or_existing"] == "new":
            d = pdate.get(g["reg_app_raw"], "")
        elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", y):
            d = y
        elif re.fullmatch(r"\d{4}", y):
            same = sorted(x for x in site_dates[s] if x[:4] == y)
            d, rule = (same[0] if same else f"{y}-07-01"), not same
        else:
            d, rule = site_of[s]["first_date"], True
        if not d:
            continue
        q = qtr(d) if d[:4] >= str(START[0]) else f"{START[0]}Q1"   # pre-2005 capacity is in the 2005Q1 stock
        c = mw[site_of[s]["fips"]][q]
        kw = float(g["kw"]) / 1000
        c[0] += kw
        c[1] += kw if site_of[s]["core"] == "yes" else 0
        c[2] += kw if rule else 0

rows = []
for fips, name in counties:
    ss = [s for s in sites if s["fips"] == fips]
    ever = "yes" if ss else "no"
    for q in quarters:
        new = [s for s in ss if s["first_qtr"] == q]
        new_core = [s for s in new if s["core"] == "yes"]
        cum = sum(1 for s in ss if s["first_qtr"] <= q)
        cum_core = sum(1 for s in ss if s["first_qtr"] <= q and s["core"] == "yes")
        a, dl, un = ev_by[fips][q]
        rows.append(dict(fips=fips, county=name, quarter=q, year=q[:4], qtr=q[-1],
                         permits_all=a, permits_deq_list=dl, permits_unreviewed=un,
                         new_sites=len(new), new_sites_core=len(new_core),
                         cum_sites=cum, cum_sites_core=cum_core,
                         new_sites_first_date_unreviewed=sum(1 for s in new if s["first_date_status"]
                                                             not in ("DEQ list", "reviewed", "automatic")),
                         county_has_permits=ever))
        if has_mw:
            m = mw[fips][q]
            rows[-1].update(new_mw=round(m[0], 3), new_mw_core=round(m[1], 3),
                            cum_mw=round(sum(v[0] for k, v in mw[fips].items() if k <= q), 3),
                            cum_mw_core=round(sum(v[1] for k, v in mw[fips].items() if k <= q), 3),
                            new_mw_placed_by_rule=round(m[2], 3))
write_csv(OUT / "table_a.csv", rows, list(rows[0]))
print(f"permit_events.csv: {len(ev_rows)} site-dates ({sum(r['on_deq_list'] == 'yes' for r in ev_rows)} on DEQ list)")
print(f"site_first_dates.csv: {len(sites)} sites ({sum(s['first_date_on_deq_list'] == 'no' for s in sites)} "
      f"with a first date found only in a PDF)")
print(f"table_a.csv: {len(rows)} rows = {len(counties)} localities x {len(quarters)} quarters")
