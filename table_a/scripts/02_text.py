"""Step 2: convert each PDF to text and flag scanned/low-text pages.
Output: output/text/<reg_app>.txt and output/text_quality.csv"""
import re
import pdfplumber
from common import *

TEXT.mkdir(parents=True, exist_ok=True)
OCR_ERRORS = re.compile(r"\bvour\b|Subpart (?:Mil|llll)|\bofthe\b|\btothe\b|[\^~]{1}[a-z]")
rows = []
for pdf in sorted(RAW_PDFS.glob("*.pdf")):
    with pdfplumber.open(pdf) as doc:
        pages = [(p.extract_text(layout=True) or "") for p in doc.pages]
    text = "\n\f\n".join(f"[[PAGE {i+1}]]\n{t}" for i, t in enumerate(pages))
    (TEXT / f"{pdf.stem}.txt").write_text(text, encoding="utf-8")
    low = [i + 1 for i, t in enumerate(pages) if len(t.strip()) < 200]
    words = re.findall(r"[A-Za-z]{3,}", text)
    ocr_hits = len(OCR_ERRORS.findall(text))
    rows.append(dict(reg_app_raw=pdf.stem, pages=len(pages), chars=len(text),
                     low_text_pages=" ".join(map(str, low)),
                     ocr_error_hits=ocr_hits,
                     scanned_suspect="yes" if ocr_hits >= 2 or len(low) > len(pages) / 2 else "no"))
write_csv(OUT / "text_quality.csv", rows, list(rows[0]))
print(f"{len(rows)} PDFs converted; {sum(r['scanned_suspect']=='yes' for r in rows)} look scanned or OCR'd")
