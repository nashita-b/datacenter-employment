"""Step 0 (browser version): use when 00_download.py gets HTTP 403.
Opens a real Chrome window, visits DEQ's data-center permit page, then downloads each current permit's PDF
from inside that page (so the requests come from the browser, like your own clicks), naming each <reg_app_raw>.pdf.

One-time setup:   pip install playwright
                  playwright install chromium
Run:              python 00b_download_browser.py
Safe to rerun: PDFs already in raw/pdfs/ are skipped. Results go to output/download_log.csv."""
import base64, os, sys, time
from datetime import datetime
from playwright.sync_api import sync_playwright
from common import *

LIST_PAGE = os.environ.get("DEQ_LIST_PAGE",
                           "https://www.deq.virginia.gov/permits/air/issued-air-permits-for-data-centers")
DELAY_SECONDS = 2

FETCH_JS = """async (url) => {
  const r = await fetch(url, {credentials: 'include'});
  const buf = new Uint8Array(await r.arrayBuffer());
  let bin = ''; for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
  return {status: r.status, b64: btoa(bin)};
}"""

permits = read_csv(RAW_PERMITS)
todo = [r for r in permits if r.get("row_source", "").startswith("current") and r.get("reg_app_raw")]
RAW_PDFS.mkdir(parents=True, exist_ok=True)
log = []
with sync_playwright() as pw:
    try:
        browser = pw.chromium.launch(channel="chrome", headless=False)   # your installed Chrome
    except Exception:
        browser = pw.chromium.launch(headless=False)                     # Playwright's own Chromium
    page = browser.new_page()
    page.goto(LIST_PAGE, wait_until="domcontentloaded", timeout=90000)
    if "--no-pause" not in sys.argv:
        input("\nA browser window opened on DEQ's permit page. If it shows a check or captcha, complete it there.\n"
              "When the permit table is visible, press Enter here to start downloading... ")
    for i, r in enumerate(todo, 1):
        reg, url = r["reg_app_raw"], r.get("pdf_url", "").strip()
        dest = RAW_PDFS / f"{reg}.pdf"
        entry = dict(reg_app_raw=reg, pdf_url=url, file=dest.name, status="", bytes="", downloaded_at="")
        if not url:
            entry["status"] = "no link in permit table"
        elif dest.exists() and "--redo" not in sys.argv:
            entry["status"], entry["bytes"] = "already had it", dest.stat().st_size
        else:
            try:
                res = page.evaluate(FETCH_JS, url)
                data = base64.b64decode(res["b64"])
                if res["status"] != 200:
                    entry["status"] = f"HTTP {res['status']}"
                elif not data.startswith(b"%PDF"):
                    entry["status"] = "not a PDF (link may be dead or point to a web page)"
                else:
                    tmp = dest.with_suffix(".part"); tmp.write_bytes(data); tmp.replace(dest)
                    entry.update(status="downloaded", bytes=len(data),
                                 downloaded_at=datetime.now().isoformat(timespec="seconds"))
            except Exception as e:
                entry["status"] = f"error: {str(e)[:120]}"
            time.sleep(DELAY_SECONDS)
        log.append(entry)
        print(f"[{i}/{len(todo)}] {reg}: {entry['status']}")
    browser.close()

write_csv(OUT / "download_log.csv", log, list(log[0]) if log else ["reg_app_raw"])
ok = sum(e["status"] in ("downloaded", "already had it") for e in log)
print(f"\n{ok} of {len(log)} current permits have a PDF. Problems are listed in output/download_log.csv")
