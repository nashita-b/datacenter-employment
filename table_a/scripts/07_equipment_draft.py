"""Step 7 (optional helper): draft generator rows from the permit text for people to CHECK, not trust.
Inputs : output/text/*.txt, output/text_quality.csv
Outputs: output/equipment_draft.csv          rows in the same columns as manual/equipment_entry.csv,
                                              plus draft_flags (why a row needs a closer look)
         output/equipment_permit_totals.csv  one row per permit: generator count and MW, new vs existing,
                                              with needs_review = yes/no and the reasons
Method (each step can be repeated by hand):
  1. Only the equipment tables are read: from an equipment heading ("Equipment to be Constructed",
     "Previously Permitted Equipment", "Equipment permitted prior...", "Equipment included in the project",
     "Equipment List") to the next equipment heading or the next numbered condition ("5. Operating ...").
  2. Every kW rating (kW, ekW, kWe) between 50 and 10,000 is one table row of generators.
  3. The row's count is taken from the lines around that rating, in this order:
       "Ten (10)"-style counts -> "68 - Caterpillar"-style counts -> 1 (and flagged if the row says "each").
     Reference ranges ("1 through 68") are summed separately and used as a cross-check.
  4. The row's year: a full date (m/d/yyyy or "May 1, 2008"), else "(1987)", else a lone 4-digit year.
     year_type comes from the column heading above the table.
  5. new_or_existing comes from the heading; a plain "Equipment List" with no sub-heading is flagged.
Nothing is written into manual/ unless you ask:
  python 07_equipment_draft.py --start-checking
copies the draft rows into manual/equipment_entry.csv for every permit that still has only its starter row
(rows people already entered are never touched; the old file is backed up first). People then check each
permit against the PDF, fix rows in manual/equipment_entry.csv and put their name in checked_by.
06_merge.py refuses Claude-entered rows with an empty checked_by."""
import re
import sys
from common import *

TEXT = OUT / "text"
YEAR_MAX = date.today().year

HEAD = re.compile(
    r"(?:Equipment\s+(?:List|to\s+be\s+(?:[Cc]onstructed|[Aa]dded|[Ii]nstalled)|[Pp]reviously\s+[Pp]ermitted|"
    r"[Pp]ermitted\s+[Pp]rior[^\n]*|[Ii]ncluded\s+in\s+the\s+[Pp]roject)|"
    r"(?:Previously\s+Permitted|Other\s+Permitted|New|Proposed|Existing)\s+Equipment)")
END = re.compile(r"\n\s*\d{1,2}\.\s+(?!Equipment)[A-Z][A-Za-z]+(?:\s+[A-Za-z]+){0,4}\s*[-–(]")
KW = re.compile(r"(?<![\d.,])(\d{1,2},\d{3}|\d{2,5}(?:\.\d+)?)\s*(?:e?kW(?:e)?|KW|kW\s*e|ekw)\b", re.I)
BHP = re.compile(r"(?<![\d.,])(\d{1,2},\d{3}|\d{2,5})\s*(?:bhp|BHp|brake)", re.I)
WORDCNT = re.compile(r"\b[A-Za-z-]+\s*\((\d{1,3})\)")
DASHCNT = re.compile(r"^\s*(\d{1,3})\s*[-–]\s+[A-Za-z]")
RANGE = re.compile(r"\b([A-Za-z][\w-]*?-?|)(\d{1,3})\s+(?:through|thru|to)\s+([A-Za-z][\w-]*?-?|)(\d{1,3})\b")
NUMD = re.compile(r"(?<!\[)\b(\d{1,2}/\d{1,2}/\d{4})\b(?!\])")
WORDD = re.compile(DATE)
PARENY = re.compile(r"\((19[89]\d|20[0-3]\d)\)")
LONEY = re.compile(r"(?<![\d/,.\-])\b(19[89]\d|20[0-3]\d)\b(?![\d/,]|\s*(?:e?kW|KW|kVA|bhp|BHP|hp|HP|gal|gpm|GPM|rpm|ft|MMBtu|[A-Z]))")
TEMP = re.compile(r"temporary|transitory|commissioning|construction engine|rental", re.I)
NOTGEN = re.compile(r"fire\s*pump|boiler|cooling tower|tank|MMBtu", re.I)


def ratings(line, prev=""):
    """kW ratings (50-10,000) on a line, skipping the original rating in "de-rated from 1,250 ekW"."""
    out = []
    for m in KW.finditer(line):
        before = re.sub(r"\s+", " ", prev + " " + line[:m.start()]).strip()[-25:].lower()
        if "from" in before and "rated" in (prev + line).lower():
            continue
        v = float(m.group(1).replace(",", ""))
        if 50 <= v <= 10000:
            out.append(v)
    return out


def section(h):
    h = h.lower()
    if re.search(r"constructed|added|installed|included|new|proposed", h):
        return "new"
    if re.search(r"previously|prior|existing|other permitted", h):
        return "existing"
    return "unspecified"


def year_type(header_text):
    h = re.sub(r"\s+", " ", header_text).lower()
    if "install" in h:
        return "installation"
    if "permit date" in h:
        return "original permit"
    if "model year" in h:
        return "model year"
    return None


def page_at(text, pos):
    p = re.findall(r"\[\[PAGE (\d+)\]\]", text[:pos])
    return p[-1] if p else "1"


def parse(reg, t):
    rows = []
    heads = list(HEAD.finditer(t))
    for i, m in enumerate(heads):
        sec = section(m.group(0))
        nxt = heads[i + 1].start() if i + 1 < len(heads) else len(t)
        # a plain "Equipment List" heading immediately followed by a real sub-heading adds nothing
        if sec == "unspecified" and i + 1 < len(heads) and nxt - m.end() < 600:
            continue
        blk = t[m.end():nxt]
        e = END.search(blk)
        blk = blk[:e.start()] if e else blk[:12000]
        base = m.end()
        lines = blk.split("\n")
        ytype_tbl = year_type(blk[:800])
        kw_lines = [j for j, l in enumerate(lines) if ratings(l, lines[j - 1] if j else "")]
        if not kw_lines:
            continue

        def owner(L, tie_up):
            """Index of the kW line that line L belongs to: the nearest one; ties go up (tie_up) or down."""
            best = min(kw_lines, key=lambda j: (abs(j - L), -j if tie_up else j))
            return best if abs(best - L) <= 6 else None

        year_of, count_of = {}, {}
        for L, l in enumerate(lines):
            if NUMD.search(l) or WORDD.search(l) or PARENY.search(l) or LONEY.search(l):
                o = owner(L, tie_up=True)
                if o is not None:
                    year_of.setdefault(o, []).append(L)
            if (WORDCNT.search(l) and not PARENY.search(WORDCNT.search(l).group(0))) or DASHCNT.search(l):
                # a count opens a description, so it belongs to the first rating at or below it
                # (if no rating follows in the table, it belongs to the rating just above)
                below = [j for j in kw_lines if L <= j <= L + 8]
                above = [j for j in kw_lines if L - 2 <= j < L]
                if above and not below:
                    count_of.setdefault(above[-1], []).append(L)
                elif below:
                    count_of.setdefault(below[0], []).append(L)
        prev_row = None
        for n_, j in enumerate(kw_lines):
            lo = kw_lines[n_ - 1] + 1 if n_ else max(0, j - 6)
            between = " ".join(lines[lo:j])
            flags = []
            kw = ratings(lines[j], lines[j - 1] if j else "")[0]
            ctx = "\n".join(lines[max(lo, j - 6): j + 4])
            if NOTGEN.search(ctx) and not re.search(r"generat|gen-?set|genset|engine", ctx, re.I):
                continue
            # a second model offered as an alternative ("... or ...") for the same units is not extra units
            own_cnt = count_of.get(j, [])
            cnt, how = None, "default"
            for L in sorted(own_cnt, key=lambda L: abs(L - j)):
                c = WORDCNT.search(lines[L])
                if c and not PARENY.search(c.group(0)):
                    cnt, how = int(c.group(1)), "word"; break
                c = DASHCNT.search(lines[L])
                if c:
                    cnt, how = int(c.group(1)), "dash"; break
            win = "\n".join(lines[max(lo, j - 6): j + 4])
            flat = re.sub(r"\s+", " ", win)
            rng = 0
            for p1, a, p2, b in RANGE.findall(flat):
                if p1 == p2 and 0 < int(b) - int(a) < 400:
                    rng += int(b) - int(a) + 1
            # a second model offered as an alternative ("... or ...") for the same units is not extra units:
            # an 'or' since the previous rating, and either no count of its own or the same count as that row
            if prev_row is not None and n_ and re.search(r"(^|\s)or(\s|$)", between) and \
                    (cnt is None or cnt == prev_row["count"]):
                prev_row["notes"] += f" | alternative model ({kw:g} kW) listed with 'or'; counted once"
                continue
            if cnt is None and rng > 1:
                cnt, how = rng, "reference range"
                flags.append(f"count taken from reference numbers ({rng})")
            if cnt is None:
                cnt = 1
                if re.search(r"\beach\b", lines[j], re.I):
                    flags.append("says 'each' but no count found")
            if rng > cnt:
                flags.append(f"reference numbers add to {rng}, count read as {cnt}")
            yv, yt = "", "none"
            ylines = sorted(year_of.get(j, []), key=lambda L: (abs(L - j), L < j))
            for L in ylines:
                l = lines[L]
                d = NUMD.search(l)
                w = WORDD.search(l)
                if d or w:
                    yv = to_iso(d.group(1) if d else w.group(0)) or ""
                    yt = ytype_tbl or "original permit"
                elif PARENY.search(l):
                    yv, yt = PARENY.search(l).group(1), "unlabelled"
                else:
                    ys = [y for y in LONEY.findall(l) if int(y) <= YEAR_MAX]
                    if len(set(ys)) == 1:
                        yv, yt = ys[0], ytype_tbl or "unlabelled"
                    elif len(set(ys)) > 1:
                        flags.append("several years on one line: " + "/".join(sorted(set(ys))))
                if yv:
                    break
            if not yv and sec != "new":
                flags.append("no year found")
            if sec == "unspecified":
                flags.append("heading doesn't say new or existing")
            near = "\n".join(lines[max(lo, j - 6): j + 2])
            etype = "temporary" if TEMP.search(near) else \
                "other" if re.search(r"fire\s*pump|boiler|cooling tower", near, re.I) else "generator"
            bhp = BHP.search(win)
            ref = "; ".join(f"{p1}{a}-{p2}{b}" for p1, a, p2, b in RANGE.findall(flat) if p1 == p2)
            prev_row = dict(reg_app_raw=reg, page=page_at(t, base + len("\n".join(lines[:j]))),
                            heading_as_printed=re.sub(r"\s+", " ", m.group(0)).strip(), ref_nos=ref,
                            count=cnt, kw_each=int(kw) if kw == int(kw) else kw,
                            bhp_each=bhp.group(1).replace(",", "") if bhp else "",
                            year_value=yv, year_type=yt,
                            equipment_type=etype,
                            new_or_existing=sec if sec != "unspecified" else "",
                            enterer="Claude (draft; verify)",
                            notes=f"count from {how}; text: " + re.sub(r"\s+", " ", lines[j]).strip()[:120],
                            draft_flags="; ".join(flags), _block=m.start())
            rows.append(prev_row)
    return rows


quality = {r["reg_app_raw"]: r for r in read_csv(OUT / "text_quality.csv")}
auto = {r["reg_app_raw"]: r for r in read_csv(OUT / "pdf_fields_auto.csv")}
permit_date = {r["reg_app_raw"]: r["permit_date"] for r in read_csv(RAW_PERMITS) if r.get("reg_app_raw")}
all_rows, totals = [], []
for f in sorted(TEXT.glob("*.txt")):
    reg = f.stem
    t = f.read_text(encoding="utf-8", errors="replace")
    rows = parse(reg, t)
    # the same table printed twice (e.g. a Title V permit repeating its list) would double count:
    # drop a whole block whose rows are identical to an earlier block's
    blocks = {}
    for r in rows:
        blocks.setdefault(r["_block"], []).append(r)
    seen, dedup = [], []
    for b, rs in blocks.items():
        sig = [(r["count"], r["kw_each"], r["year_value"], r["new_or_existing"]) for r in rs]
        if sig in seen:
            continue
        seen.append(sig); dedup += rs
    rows = dedup
    # A plain "Equipment List" doesn't say new or existing. Decide from the row's own date:
    # same date as this permit's approval -> new; an earlier date or year -> existing; otherwise leave blank.
    approved = auto.get(reg, {}).get("pdf_approved_date") or permit_date.get(reg, "")
    for r in rows:
        if r["new_or_existing"]:
            continue
        y = r["year_value"]
        if approved and y == approved:
            r["new_or_existing"] = "new"
        elif approved and y and y[:4] < approved[:4] or (len(y) == 10 and approved and y < approved):
            r["new_or_existing"] = "existing"
        if r["new_or_existing"]:
            r["draft_flags"] = "; ".join(x for x in r["draft_flags"].split("; ")
                                         if x and not x.startswith("heading doesn't say"))
            r["notes"] += f" | new/existing set from its date vs approval {approved}"
    all_rows += rows
    gens = [r for r in rows if r["equipment_type"] == "generator"]
    reasons = []
    q = quality.get(reg, {})
    if not rows:
        reasons.append("no generator rows found: enter by hand")
    if q.get("scanned_suspect") == "yes":
        reasons.append("scanned PDF: digits may be misread")
    # "no year found" is recorded but doesn't by itself need review: many tables have no date column.
    # Those units are counted in undated_gens and are placed in time by the rule in docs/table_a.md.
    nflag = sum(1 for r in rows if [x for x in r["draft_flags"].split("; ") if x and x != "no year found"])
    if nflag:
        reasons.append(f"{nflag} row(s) with draft_flags")
    if len(TEXT.joinpath(f.name).read_text(errors="replace")) and BHP.search(t) and not rows:
        reasons.append("bhp ratings present but no kW: generators may be listed in bhp only")
    tot = lambda s: (sum(int(r["count"]) for r in gens if r["new_or_existing"] == s),
                     round(sum(int(r["count"]) * float(r["kw_each"]) for r in gens if r["new_or_existing"] == s) / 1000, 2))
    n_new, mw_new = tot("new")
    n_ex, mw_ex = tot("existing")
    n_un, mw_un = tot("")
    totals.append(dict(reg_app_raw=reg, site_id=reg.split("-")[0], rows_found=len(rows),
                       gens_new=n_new, mw_new=mw_new, gens_existing=n_ex, mw_existing=mw_ex,
                       gens_unspecified=n_un, mw_unspecified=mw_un,
                       gens_total=n_new + n_ex + n_un, mw_total=round(mw_new + mw_ex + mw_un, 2),
                       undated_gens=sum(int(r["count"]) for r in gens if not r["year_value"] and r["new_or_existing"] != "new"),
                       temporary_rows=sum(1 for r in rows if r["equipment_type"] == "temporary"),
                       needs_review="yes" if reasons else "no", reasons="; ".join(reasons),
                       checked_by="", checked_gens_total="", checked_mw_total="", check_note=""))

cols = ["reg_app_raw", "page", "heading_as_printed", "ref_nos", "count", "kw_each", "bhp_each", "year_value",
        "year_type", "equipment_type", "new_or_existing", "enterer", "notes", "draft_flags"]
write_csv(OUT / "equipment_draft.csv", all_rows, cols)
write_csv(OUT / "equipment_permit_totals.csv", totals, list(totals[0]))
nr = sum(1 for t in totals if t["needs_review"] == "yes")
print(f"{len(all_rows)} draft rows from {sum(1 for t in totals if t['rows_found'])} of {len(totals)} permits; "
      f"{nr} permits need a closer look (output/equipment_permit_totals.csv)")


if "--start-checking" in sys.argv:
    man = MANUAL / "equipment_entry.csv"
    old = read_csv(man) if man.exists() else []
    stamp = date.today().isoformat()
    if old:
        backup = MANUAL / f"equipment_entry_backup_{stamp}.csv"
        write_csv(backup, old, list(old[0]))
    entered = {r["reg_app_raw"] for r in old if "STARTER ROW" not in r.get("notes", "")}
    draft_regs = {r["reg_app_raw"] for r in all_rows}
    keep = [r for r in old if r["reg_app_raw"] in entered or r["reg_app_raw"] not in draft_regs]
    add = [dict(r, checked_by="") for r in all_rows if r["reg_app_raw"] not in entered]
    for r in keep:
        r.setdefault("checked_by", "")
    write_csv(man, keep + add, cols + ["checked_by"])
    print(f"manual/equipment_entry.csv: kept {len(keep)} rows, added {len(add)} draft rows for "
          f"{len({r['reg_app_raw'] for r in add})} permits (backup: equipment_entry_backup_{stamp}.csv)")
