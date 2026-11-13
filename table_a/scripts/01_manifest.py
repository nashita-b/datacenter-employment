"""Step 1: list every PDF in raw/pdfs, fingerprint it, and match it to a permit row.
PDFs must be named <reg_app_raw>.pdf, e.g. 52432-6.pdf (the value in the permit table's reg_app_raw column).
Output: output/pdf_manifest.csv"""
import hashlib, sys
import pdfplumber
from common import *

permits = read_csv(RAW_PERMITS)
if not permits:
    sys.exit(f"Missing {RAW_PERMITS}")
by_reg = {r["reg_app_raw"]: r for r in permits if r.get("reg_app_raw")}
rows = []
for pdf in sorted(RAW_PDFS.glob("*.pdf")):
    reg_app = pdf.stem
    sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    try:
        with pdfplumber.open(pdf) as doc:
            pages, opened = len(doc.pages), "yes"
    except Exception as e:
        pages, opened = 0, f"no: {e.__class__.__name__}"
    p = by_reg.get(reg_app, {})
    rows.append(dict(reg_app_raw=reg_app, file=pdf.name, sha256=sha, pages=pages, opens=opened,
                     in_permit_table="yes" if p else "no", site_id=p.get("site_id", ""),
                     permit_date=p.get("permit_date", ""), pdf_url=p.get("pdf_url", "")))
have = {r["reg_app_raw"] for r in rows}
current = [r for r in permits if r.get("row_source", "").startswith("current") and r.get("reg_app_raw")]
missing = [r["reg_app_raw"] for r in current if r["reg_app_raw"] not in have]
write_csv(OUT / "pdf_manifest.csv", rows, list(rows[0]) if rows else ["reg_app_raw"])
print(f"{len(rows)} PDFs found; {sum(r['in_permit_table']=='no' for r in rows)} not matching a permit row; "
      f"{len(missing)} current permits without a PDF yet")
if missing:
    write_csv(OUT / "pdfs_missing.csv", [{"reg_app_raw": m} for m in missing], ["reg_app_raw"])
    print("  list written to output/pdfs_missing.csv")
