"""Step 0: download the permit PDF for every current DEQ row and name it <reg_app_raw>.pdf.
Run this on your own computer (DEQ's site may block cloud servers).
  python 00_download.py            -> downloads anything not already in raw/pdfs/
  python 00_download.py --redo     -> downloads everything again
Writes output/download_log.csv with the result for every row. Safe to rerun: existing files are skipped."""
import sys, time, urllib.request, urllib.error
from datetime import datetime
from common import *

DELAY_SECONDS = 2          # pause between downloads, to be polite to DEQ's server
RETRIES = 3
HEADERS = {"User-Agent": "Mozilla/5.0 (research download of public DEQ permit documents)"}

permits = read_csv(RAW_PERMITS)
if not permits:
    sys.exit(f"Missing {RAW_PERMITS}")
todo = [r for r in permits if r.get("row_source", "").startswith("current") and r.get("reg_app_raw")]
RAW_PDFS.mkdir(parents=True, exist_ok=True)
redo = "--redo" in sys.argv
log = []
for i, r in enumerate(todo, 1):
    reg, url = r["reg_app_raw"], r.get("pdf_url", "").strip()
    dest = RAW_PDFS / f"{reg}.pdf"
    entry = dict(reg_app_raw=reg, pdf_url=url, file=dest.name, status="", bytes="", downloaded_at="")
    if not url:
        entry["status"] = "no link in permit table"
    elif dest.exists() and not redo:
        entry["status"], entry["bytes"] = "already had it", dest.stat().st_size
    else:
        for attempt in range(1, RETRIES + 1):
            try:
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = resp.read()
                if not data.startswith(b"%PDF"):
                    entry["status"] = "not a PDF (link may be dead or point to a web page)"
                    break
                tmp = dest.with_suffix(".part")
                tmp.write_bytes(data)
                tmp.replace(dest)          # only a complete download gets the real name
                entry.update(status="downloaded", bytes=len(data),
                             downloaded_at=datetime.now().isoformat(timespec="seconds"))
                break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                entry["status"] = f"failed after {attempt} tries: {e}"
                time.sleep(DELAY_SECONDS * attempt)
        time.sleep(DELAY_SECONDS)
    log.append(entry)
    print(f"[{i}/{len(todo)}] {reg}: {entry['status']}")

write_csv(OUT / "download_log.csv", log, list(log[0]) if log else ["reg_app_raw"])
ok = sum(e["status"] in ("downloaded", "already had it") for e in log)
print(f"\n{ok} of {len(log)} current permits have a PDF. Problems are listed in output/download_log.csv")
