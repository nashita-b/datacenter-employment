"""Step 5: double-entry reliability check.
  python 05_agreement.py draw 20     -> picks 20 PDFs at random (seed 2026) into manual/agreement_sample.csv
  python 05_agreement.py compare     -> compares manual/equipment_entry.csv with manual/equipment_entry_coder2.csv
                                        on the sampled PDFs; writes output/agreement_report.csv"""
import sys, random
from common import *

if len(sys.argv) > 1 and sys.argv[1] == "draw":
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    pdfs = sorted(p.stem for p in TEXT.glob("*.txt"))
    random.seed(2026)
    pick = sorted(random.sample(pdfs, min(n, len(pdfs))))
    write_csv(MANUAL / "agreement_sample.csv", [{"reg_app_raw": p} for p in pick], ["reg_app_raw"])
    print(f"{len(pick)} PDFs drawn with seed 2026 -> manual/agreement_sample.csv")
    sys.exit()

sample = [r["reg_app_raw"] for r in read_csv(MANUAL / "agreement_sample.csv")]
def totals(rows):
    out = {}
    for r in rows:
        if r.get("equipment_type") != "generator":
            continue
        c = out.setdefault(r["reg_app_raw"], [0, 0.0])
        n = int(r.get("count") or 0)
        c[0] += n
        c[1] += n * float(r.get("kw_each") or 0)
    return out
a, b = totals(read_csv(MANUAL / "equipment_entry.csv")), totals(read_csv(MANUAL / "equipment_entry_coder2.csv"))
rep = []
for s in sample:
    x, y = a.get(s, [0, 0]), b.get(s, [0, 0])
    rep.append(dict(reg_app_raw=s, coder1_n=x[0], coder2_n=y[0], coder1_kw=x[1], coder2_kw=y[1],
                    n_agree="yes" if x[0] == y[0] else "no", kw_agree="yes" if abs(x[1] - y[1]) < 1 else "no"))
write_csv(OUT / "agreement_report.csv", rep, list(rep[0]) if rep else ["reg_app_raw"])
if rep:
    print(f"generator count agreement: {sum(r['n_agree']=='yes' for r in rep)}/{len(rep)}; "
          f"total kW agreement: {sum(r['kw_agree']=='yes' for r in rep)}/{len(rep)}")
