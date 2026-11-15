"""
Q0, Q1, Q2 and Q4 from Table B, plus a reusable event-study function (event_gap) for Q3 and Q7.

Run from the project folder (needs output/tableB_v2.csv and output/tableB_annual.csv):
    python analysis_q0_q1_q2_q4.py            # host = any permitted site
    python analysis_q0_q1_q2_q4.py --core     # host = core data-center sites only (robustness)

Optional: pip install matplotlib   (for the PNG figures)

Outputs (output/):
    q0_suppression.csv, q0_yoy_change_size.csv, q0_suppression_by_year.png
    q1_q2_pre_trends.csv, q1_q2_host_level.csv, q1_q2_pre_trends.png
    q4_wage_event.csv, q4_wage_event.png
    analysis_log.txt
"""
import os
import sys

import numpy as np
import pandas as pd

CORE = "--core" in sys.argv
TAG = "_core" if CORE else ""
COMP_STAT = "median"          # comparison-group growth: "median" (robust to tiny localities) or "mean"
MIN_COMP = 5                  # need at least this many comparison localities in a year / metro group
B = 2000                      # bootstrap draws (resampling HOSTS, not locality-years)
SEED = 42
PRE_T = [-3, -2, -1]          # years before the first-permit year
POST_T = list(range(-3, 4))   # Q4 window: 3 years before to 3 years after
COVID_YEARS = (2020, 2021)

OUTPUT_DIR = "output/analysis_q0_q1_q2_q4"
os.makedirs(OUTPUT_DIR, exist_ok=True)
log_lines = []


def log(msg=""):
    print(msg)
    log_lines.append(str(msg))


# ====================================================================== load and prepare
v2 = pd.read_csv("output/tableB_v2.csv", dtype={"fips": str},
                 parse_dates=["dc_first_date", "dc_first_date_core"])
an = pd.read_csv("output/tableB_annual.csv", dtype={"fips": str})
an = an[an.fips != "51515"].copy()              # Bedford city: not in Tables A or C
SUF = ["tot", "23", "238", "4445"]
base_cols = ["fips", "locality", "year"] + [f"{p}_{s}" for p in ["emp", "wage", "supp"] for s in SUF]
an = an[base_cols].assign(filled_from_quarters=0)

# annual series for years with no annual zip (e.g. 2019): average the four quarterly rows
missing = sorted(set(range(2005, 2026)) - set(an.year.unique()))
q = v2[(v2.freq == "Q") & v2.year.between(2005, 2025)]
for y in missing:
    d = q[q.year == y]
    if d.groupby("fips").qtr.nunique().min() < 4:
        log(f"  year {y}: no annual file and fewer than 4 quarters, left out")
        continue
    out = d.groupby("fips").locality.first().reset_index()
    for s in SUF:
        e = d.pivot(index="fips", columns="qtr", values=f"emp_{s}")
        w = d.pivot(index="fips", columns="qtr", values=f"wage_{s}")
        ok = e.notna().all(axis=1)
        out[f"emp_{s}"] = out.fips.map(e.mean(axis=1).where(ok))
        out[f"wage_{s}"] = out.fips.map(((w * e).sum(axis=1) / e.sum(axis=1)).where(ok & w.notna().all(axis=1)))
        out[f"supp_{s}"] = out.fips.map(d.groupby("fips")[f"supp_{s}"].max())
    out["year"], out["filled_from_quarters"] = y, 1
    an = pd.concat([an, out[an.columns]], ignore_index=True)
    log(f"  annual values for {y} built from the four quarterly rows (employment mean; wage weighted by employment)")
P = an.sort_values(["fips", "year"]).reset_index(drop=True)

# growth: compare with the PREVIOUS CALENDAR YEAR (not the previous row), so gaps cannot shift years
GROW = ["emp_tot", "emp_23", "emp_238", "wage_238"]
prev = P[["fips", "year"] + GROW].copy()
prev["year"] += 1
P = P.merge(prev, on=["fips", "year"], how="left", suffixes=("", "_prev"))
for c in GROW:
    ok = P[f"{c}_prev"] > 0
    P[f"g_{c}"] = np.where(ok, (P[c] / P[f"{c}_prev"] - 1) * 100, np.nan)
P.loc[(P.fips == "51019") & (P.year == 2014), [f"g_{c}" for c in GROW]] = np.nan   # Bedford merger

# host information from Table A (through Table B v2)
fd = "dc_first_date_core" if CORE else "dc_first_date"
hostcol = "dc_host_ever_2025_core" if CORE else "dc_host_ever_2025"
info = v2.groupby("fips").agg(first_date=(fd, "first"), region=("region", "first")).reset_index()
metro_y = v2.groupby(["fips", "year"]).metro.first().reset_index()
P = P.merge(info, on="fips", how="left").merge(metro_y, on=["fips", "year"], how="left")
P["host"] = P.first_date.notna()
P["fy"] = P.first_date.dt.year
hosts = info.dropna(subset=["first_date"]).assign(fy=lambda d: d.first_date.dt.year)
log(f"Host localities (first permitted site by end of 2025{', core sites only' if CORE else ''}): {len(hosts)}")
log(f"Never-host localities (comparison group): {P.loc[~P.host, 'fips'].nunique()}")
log(f"Hosts with a first-permit year before 2005 (no usable pre-period in this panel): "
    f"{(hosts.fy < 2005).sum()}  ({', '.join(P[P.fips.isin(hosts[hosts.fy < 2005].fips)].drop_duplicates('fips').locality.str.replace(', Virginia', ''))})")


# ====================================================================== reusable event-study function
def boot_ci(x, B=B, seed=SEED):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 3:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    m = rng.choice(x, size=(B, len(x)), replace=True).mean(axis=1)
    return tuple(np.percentile(m, [2.5, 97.5]))


def comparison_tables(panel, outcome):
    g = f"g_{outcome}"
    never = panel[~panel.host]
    a = never.groupby("year")[g].agg([COMP_STAT, "count"])
    m = never.groupby(["year", "metro"])[g].agg([COMP_STAT, "count"])
    by_year = a[COMP_STAT].where(a["count"] >= MIN_COMP).to_dict()
    by_ym = m[COMP_STAT].where(m["count"] >= MIN_COMP).to_dict()
    return by_year, by_ym


def event_gap(panel, outcome, ts, comp="metro", exclude_covid=False, exclude_fips=()):
    """
    Host growth minus comparison growth, by event time t (years from the first-permit year).
      outcome  : 'emp_tot', 'emp_23', 'emp_238', 'wage_238' (needs a g_<outcome> column in `panel`)
      ts       : event years, e.g. [-3, -2, -1] or range(-3, 4)
      comp     : 'all'   = all never-host localities in the same calendar year
                 'metro' = never-host localities with the same metro flag in that year
      exclude_fips : hosts to drop (e.g. Loudoun '51107' for a sensitivity run)
    Returns (long, summary): one row per host and t, and a summary by t with bootstrap CIs over hosts.
    """
    g = f"g_{outcome}"
    by_year, by_ym = comparison_tables(panel, outcome)
    hg = panel[panel.host].set_index(["fips", "year"])
    gd, md = hg[g].to_dict(), hg["metro"].to_dict()
    rows = []
    for fips, fy in zip(hosts.fips, hosts.fy):
        if fips in exclude_fips:
            continue
        for t in ts:
            y = fy + t
            val = gd.get((fips, y), np.nan)
            if np.isnan(val) or (exclude_covid and y in COVID_YEARS):
                continue
            c = by_year.get(y, np.nan) if comp == "all" else by_ym.get((y, md.get((fips, y))), np.nan)
            if np.isnan(c):
                continue
            rows.append(dict(fips=fips, t=t, year=y, host_g=val, comp_g=c, gap=val - c))
    long = pd.DataFrame(rows, columns=["fips", "t", "year", "host_g", "comp_g", "gap"])
    out = []
    for t, d in long.groupby("t"):
        lo, hi = boot_ci(d.gap.values)
        out.append(dict(t=str(t), t_num=t, n_hosts=d.fips.nunique(), host_g=d.host_g.mean(),
                        comp_g=d.comp_g.mean(), gap=d.gap.mean(), gap_median=d.gap.median(), ci_lo=lo, ci_hi=hi))
    pre = long[long.t < 0].groupby("fips")[["host_g", "comp_g", "gap"]].mean()     # each host counts once
    if len(pre):
        lo, hi = boot_ci(pre.gap.values)
        out.append(dict(t="pooled pre", t_num=-0.5, n_hosts=len(pre), host_g=pre.host_g.mean(),
                        comp_g=pre.comp_g.mean(), gap=pre.gap.mean(), gap_median=pre.gap.median(),
                        ci_lo=lo, ci_hi=hi))
    return long, pd.DataFrame(out)


def variants(outcome, ts):
    res = []
    for comp in ["metro", "all"]:
        for cov in [False, True]:
            long, s = event_gap(P, outcome, ts, comp=comp, exclude_covid=cov)
            s.insert(0, "outcome", outcome)
            s.insert(1, "comparison", "metro-matched never-hosts" if comp == "metro" else "all never-hosts")
            s.insert(2, "covid_years", "excluded" if cov else "included")
            res.append((comp, cov, long, s))
    return res


def show(s, title):
    log(f"\n{title}")
    t = s[["t", "n_hosts", "host_g", "comp_g", "gap", "ci_lo", "ci_hi"]].copy()
    log(t.round(2).to_string(index=False))


# ====================================================================== Q0
log("\n" + "=" * 70 + "\nQ0. Which series have enough usable data to be a target?\n" + "=" * 70)
v = v2.copy()
v["grp_host"] = v[hostcol] == 1
blocks = {"2005-2018 (annual rows)": v.year.between(2005, 2018),
          "2019-2024 (quarterly rows)": v.year.between(2019, 2024),
          "2025-2026Q1 (quarterly rows)": v.year >= 2025}
rows = []
for ind in ["tot", "23", "238"]:
    for bname, bm in blocks.items():
        for gname, gm in [("statewide", v.grp_host | ~v.grp_host), ("host localities", v.grp_host),
                          ("never-host localities", ~v.grp_host)]:
            d = v[bm & gm]
            rows.append(dict(industry=ind, period_block=bname, group=gname, rows=len(d),
                             localities=d.fips.nunique(), share_suppressed=d[f"supp_{ind}"].mean()))
q0s = pd.DataFrame(rows)
q0s.to_csv(f"{OUTPUT_DIR}/q0_suppression{TAG}.csv", index=False)
log("Share of locality-periods withheld (blank) by BLS:")
log(q0s.pivot_table(index=["industry", "group"], columns="period_block", values="share_suppressed")
    [list(blocks)].round(3).to_string())

rows = []
for ind in ["tot", "23", "238"]:
    g = f"g_emp_{ind}"
    sets = {"statewide": P, "host localities": P[P.host], "never-host localities": P[~P.host],
            "statewide, localities with 5,000+ total jobs": P[P.emp_tot_prev >= 5000]}
    for name, d in sets.items():
        x = d[g].dropna().abs()
        rows.append(dict(industry=ind, group=name, locality_years=len(x), median_abs_yoy_pct=x.median(),
                         p90_abs_yoy_pct=x.quantile(.9), share_over_20pct=(x > 20).mean(),
                         share_over_50pct=(x > 50).mean()))
q0g = pd.DataFrame(rows)
q0g.to_csv(f"{OUTPUT_DIR}/q0_yoy_change_size{TAG}.csv", index=False)
log("\nTypical size of year-over-year employment changes (absolute %), 2006-2025:")
log(q0g.round(2).to_string(index=False))
log("\nRead Q0 together: a good target has a low suppression share in hosts AND small typical changes,")
log("so that a real response is not buried in noise.")

# ====================================================================== Q1 and Q2
log("\n" + "=" * 70 + "\nQ1 and Q2. Were hosts already growing faster before their first permit?\n" + "=" * 70)
log("Gap = host YoY growth minus never-host YoY growth in the same calendar year (percentage points).")
log("t = years from the first-permit year (t=-1 is the year before). CI = 95% bootstrap over hosts.")
all_q12, main_long = [], {}
for outcome, label in [("emp_tot", "Q1 total private employment"), ("emp_23", "Q2 construction"),
                       ("emp_238", "Q2 specialty trades")]:
    res = variants(outcome, PRE_T)
    for comp, cov, long, s in res:
        all_q12.append(s)
        if comp == "metro" and not cov:
            main_long[outcome] = long
            show(s, f"{label}: metro-matched never-hosts, COVID years included (main)")
        if comp == "all" and not cov:
            show(s, f"{label}: all never-hosts (sensitivity)")
q12 = pd.concat(all_q12, ignore_index=True)
q12.drop(columns="t_num").to_csv(f"{OUTPUT_DIR}/q1_q2_pre_trends{TAG}.csv", index=False)

hl = []
for outcome, long in main_long.items():
    d = long[long.t < 0].groupby("fips").agg(years_used=("t", "count"), host_pre_growth=("host_g", "mean"),
                                              comp_pre_growth=("comp_g", "mean"), gap=("gap", "mean")).reset_index()
    d.insert(0, "outcome", outcome)
    hl.append(d)
hl = pd.concat(hl).merge(hosts[["fips", "first_date"]], on="fips").merge(
    P.drop_duplicates("fips")[["fips", "locality", "region"]], on="fips")
hl.to_csv(f"{OUTPUT_DIR}/q1_q2_host_level{TAG}.csv", index=False)
log("\nHosts with no usable pre-period for each outcome (first permit too early, or values withheld):")
for outcome in ["emp_tot", "emp_23", "emp_238"]:
    used = set(main_long[outcome][main_long[outcome].t < 0].fips)
    miss = [l.replace(", Virginia", "") for f, l in zip(hosts.fips, hosts.fips.map(
        P.drop_duplicates("fips").set_index("fips").locality)) if f not in used]
    log(f"  {outcome}: {len(hosts) - len(used)} of {len(hosts)}: {', '.join(miss)}")

# ====================================================================== Q4
log("\n" + "=" * 70 + "\nQ4. Specialty-trade weekly wage growth around the first permit\n" + "=" * 70)
q4 = []
for outcome, label in [("wage_238", "Q4 specialty-trade weekly wage"), ("emp_238", "Reference: specialty-trade employment")]:
    res = variants(outcome, POST_T)
    for comp, cov, long, s in res:
        q4.append(s)
        if comp == "metro" and not cov:
            show(s, f"{label}: metro-matched never-hosts, COVID years included (main)")
q4 = pd.concat(q4, ignore_index=True)
q4.drop(columns="t_num").to_csv(f"{OUTPUT_DIR}/q4_wage_event{TAG}.csv", index=False)

# ====================================================================== figures (optional)
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def panel(ax, df, title):
        for k, (comp, col, off) in enumerate([("metro-matched never-hosts", "C0", -0.08),
                                              ("all never-hosts", "C1", 0.08)]):
            d = df[(df.comparison == comp) & (df.covid_years == "included") & (df.t != "pooled pre")].sort_values("t_num")
            if d.empty:
                continue
            ax.errorbar(d.t_num + off, d.gap, yerr=[d.gap - d.ci_lo, d.ci_hi - d.gap], fmt="o-", color=col,
                        capsize=3, label=comp)
            if k == 0:
                for x, y, n in zip(d.t_num, d.ci_hi.fillna(d.gap), d.n_hosts):
                    ax.annotate(f"n={n}", (x, y), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7)
        ax.axhline(0, color="grey", lw=.8)
        ax.axvline(-0.5 if df.t_num.max() < 0 else 0, color="grey", lw=.8, ls=":")
        ax.set_xticks(sorted(df.loc[df.t != "pooled pre", "t_num"].unique()))
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("years from first-permit year")
        ax.set_ylabel("host minus never-host growth (pp)")

    fig, axs = plt.subplots(1, 3, figsize=(14, 4), sharex=True)
    for ax, (o, t) in zip(axs, [("emp_tot", "Total private employment"), ("emp_23", "Construction"),
                                ("emp_238", "Specialty trades")]):
        panel(ax, q12[q12.outcome == o], t)
    axs[0].legend(fontsize=8)
    fig.suptitle("Q1/Q2: growth gap before the first permit (95% CI over hosts)")
    fig.tight_layout()
    fig.savefig(f"{OUTPUT_DIR}/q1_q2_pre_trends{TAG}.png", dpi=150)

    fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharex=True)
    for ax, (o, t) in zip(axs, [("wage_238", "Specialty-trade weekly wage"), ("emp_238", "Specialty-trade employment")]):
        panel(ax, q4[q4.outcome == o], t)
    axs[0].legend(fontsize=8)
    fig.suptitle("Q4: growth gap around the first permit (95% CI over hosts)")
    fig.tight_layout()
    fig.savefig(f"{OUTPUT_DIR}/q4_wage_event{TAG}.png", dpi=150)

    fig, ax = plt.subplots(figsize=(8, 4))
    for ind, lab in [("23", "construction"), ("238", "specialty trades")]:
        ax.plot(v.groupby("year")[f"supp_{ind}"].mean(), label=f"{lab}, statewide")
        ax.plot(v[v.grp_host].groupby("year")[f"supp_{ind}"].mean(), ls="--", label=f"{lab}, host localities")
    ax.set_ylabel("share of locality-periods withheld")
    ax.legend(fontsize=8)
    ax.set_title("Q0: BLS suppression by year (annual rows to 2018, quarterly after)")
    fig.tight_layout()
    fig.savefig(f"{OUTPUT_DIR}/q0_suppression_by_year{TAG}.png", dpi=150)
    log(f"\nSaved figures to {OUTPUT_DIR}/ (q0_*.png, q1_q2_pre_trends.png, q4_wage_event.png)")
except ImportError:
    log("\nmatplotlib not installed: figures skipped (pip install matplotlib)")

with open(f"{OUTPUT_DIR}/analysis_log{TAG}.txt", "w") as f:
    f.write("\n".join(log_lines))
log(f"\nSaved tables to {OUTPUT_DIR}/ and the log to {OUTPUT_DIR}/analysis_log{TAG}.txt")