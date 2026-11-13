"""Shared paths, date patterns and helpers for the DEQ permit pipeline."""
import re, csv, os
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parent.parent
RAW_PERMITS = ROOT / "raw" / "permits" / "permits.csv"
RAW_PDFS = ROOT / "raw" / "pdfs"
MANUAL = ROOT / "manual"
OUT = ROOT / "output"
TEXT = OUT / "text"

MONTHS = ["January","February","March","April","May","June","July","August",
          "September","October","November","December"]
# Month-name dates, tolerating ordinals ("26th"), stray spaces/commas and an OCR "0" for "O" ("0ctober")
MONTH_RE = r"(?:%s|0ctober)" % "|".join(MONTHS)
DATE = MONTH_RE + r"\s+\d{1,2}(?:st|nd|rd|th)?\s*[,.]?\s*\d\s?\d\s?\d\s?\d"
NUMDATE = r"\d{1,2}/\d{1,2}/\d{4}"

def to_iso(s):
    """'May 16,2008' / '5/16/2008' -> '2008-05-16'; returns '' if not a valid date."""
    if not s:
        return ""
    s = re.sub(r"(?<=\d)\s(?=\d)", "", s.strip().replace("0ctober", "October"))
    m = re.match(r"(%s)\s+(\d{1,2})(?:st|nd|rd|th)?\s*[,.]?\s*(\d{4})$" % "|".join(MONTHS), s)
    if m:
        mo, d, y = MONTHS.index(m.group(1)) + 1, int(m.group(2)), int(m.group(3))
    else:
        m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})$", s)
        if not m:
            return ""
        mo, d, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return ""

def plausible(iso):
    return bool(iso) and "1980-01-01" <= iso <= date.today().isoformat()

def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def read_csv(path):
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
