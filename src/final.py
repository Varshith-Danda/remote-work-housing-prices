"""Analyses added for the final paper (report/Team10_Final_Report.tex).

The draft measured distance to city hall (or the nearer of two city halls in Dallas and Tampa). Feedback on the draft
pointed out that this is a weak measure for metros with several job centers, so step 9 (src/09_job_centers.py) finds the
employment centers from LODES 2019 jobs. This module:

  distance_fit        - how well each distance measure explains December 2019 home values within each metro
  jobctr_event_study  - the event study of equation (1) with distance to the nearest job center
  no_atlanta          - the event study with Atlanta left out (Atlanta drives much of the pooled result)
  exposure_jobctr     - the work-from-home coefficient with job-center distance as the distance control
"""
import numpy as np
import pandas as pd

import methods as M
import results as R

MEASURES = {"dist_nearest_mi": "City hall", "dist_jobctr_mi": "Nearest job center",
            "dist_jobctr_loose_mi": "Nearest job center (5 jobs/acre)"}


def load_with_jobs():
    gd, xd = M.load()
    jd = pd.read_csv(M.CLEAN / "zip_job_distance.csv", dtype={"zip": str})
    cols = ["zip", "dist_jobctr_mi", "dist_jobctr_loose_mi", "dist_main_jobctr_mi", "jobctr_id"]
    return gd.merge(jd[cols], on="zip", how="left"), xd.merge(jd[cols], on="zip", how="left")


def _swap(df, col):
    """The event study and exposure code read dist_nearest_mi, so put the other measure in that column."""
    d = df.copy()
    d["dist_nearest_mi"] = d[col]
    return d


def distance_fit(gd):
    """Within-metro R^2 and slope (% per 10 miles) of log Dec 2019 home value on each distance measure."""
    L = M.annual_log_values(gd)
    d = gd.set_index("zip").loc[L.index]
    y = L[2019]
    rows = []
    for col, lab in MEASURES.items():
        for m in ["All eight (within-metro)"] + M.METROS:
            g = d if m.startswith("All") else d[d["metro_short"] == m]
            yd = y.loc[g.index] - y.loc[g.index].groupby(g["metro_short"]).transform("mean")
            xd_ = g[col] - g[col].groupby(g["metro_short"]).transform("mean")
            slope = (xd_ * yd).sum() / (xd_ ** 2).sum() * 10
            rows.append({"measure": lab, "scope": m, "n": len(g), "r2": np.corrcoef(xd_, yd)[0, 1] ** 2,
                         "slope_per_10mi": slope, "median_mi": g[col].median()})
    return pd.DataFrame(rows)


def jobctr_event_study(gd, B=1000):
    L = M.annual_log_values(gd)
    out = {}
    for col in ["dist_jobctr_mi", "dist_jobctr_loose_mi"]:
        tab, summ = M.event_study(_swap(gd, col), B=B, L=L)
        out[col] = (tab.assign(measure=MEASURES[col]), summ.assign(measure=MEASURES[col]))
    return out


def no_atlanta(gd, B=1000, col="dist_nearest_mi"):
    """Event study without Atlanta, for city-hall distance or (col=...) job-center distance. event_study loops over
    M.METROS, so Atlanta is dropped there for the call."""
    gd = _swap(gd, col)
    L = M.annual_log_values(gd)
    keep = gd.loc[gd["metro_short"] != "Atlanta", "zip"]
    saved = M.METROS
    try:
        M.METROS = [m for m in saved if m != "Atlanta"]
        tab, summ = M.event_study(gd, B=B, L=L.loc[L.index.intersection(keep)])
    finally:
        M.METROS = saved
    keep_all = lambda df: df[df["scope"].str.startswith("All")].assign(measure=MEASURES[col])
    return keep_all(tab), keep_all(summ)


def exposure_jobctr(xd, B=1000):
    """The full-control work-from-home coefficient with job-center distance in place of city-hall distance."""
    x = M._exposure_frame(_swap(xd, "dist_jobctr_mi"))
    rows = []
    for out, lab in M.EXPOSURE_OUTCOMES:
        rows.append({"outcome": lab, "spec": "+ housing type, job-center distance", "term": "wfh5",
                     **R.block_bootstrap_coef(x, out, M.EXPOSURE_BASE, "wfh5", B)})
        rows.append({"outcome": lab, "spec": "+ housing type, job-center distance", "term": "dist10",
                     **R.block_bootstrap_coef(x, out, M.EXPOSURE_BASE, "dist10", B)})
    return pd.DataFrame(rows).assign(n=len(x))
