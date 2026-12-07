"""Step 9: employment centers from LODES and each ZIP's distance to the nearest one.

City hall is a weak center for metros that have several job hubs (Dallas-Fort Worth, Atlanta, Phoenix), so this step
finds the hubs from where people actually work. It follows the idea in Giuliano and Small (1991): a center is a
contiguous area where job density is above a cutoff and total jobs are above a minimum. They used census tracts
(10 jobs per acre, 10,000 jobs). We use a 1 x 1 mile grid instead of tracts so the areas are the same size everywhere:

  1. LODES 2019 workplace file (WAC, all jobs, C000) joined to the block crosswalk for block lat/lon and CBSA
  2. keep blocks in our eight CBSAs, add jobs up by 1-mile grid cell
  3. a cell is dense if it has >= 10 jobs per acre (6,400 jobs per square mile)
  4. dense cells that touch (including corners) form one area; an area with >= 10,000 jobs is a center
  5. the center's location is the job-weighted mean of its blocks
  6. each ZIP's distance (ZCTA centroid, same as step 3) to the nearest center, and to the largest center

The 5 jobs per acre version is also saved as a sensitivity check (more, larger centers).

Inputs   data/raw/lodes/{st}_wac_S000_JT00_2019.csv.gz, data/raw/lodes/{st}_xwalk.csv.gz  (see docs/SOURCES.md)
Outputs  data/clean/job_centers.csv, data/clean/zip_job_distance.csv, outputs/logs/job_centers_report.md
"""
import numpy as np
import pandas as pd
from scipy import ndimage

from config import CLEAN, LOGS, RAW

LODES = RAW / "lodes"
STATES = ["az", "tx", "ga", "fl", "nc", "sc", "tn", "nv"]
CBSA = {"38060": "Phoenix", "12420": "Austin", "12060": "Atlanta", "19100": "Dallas", "45300": "Tampa",
        "16740": "Charlotte", "34980": "Nashville", "29820": "Las Vegas"}
CELL_MI = 1.0
MIN_JOBS = 10_000
CUTOFFS = {"main": 10, "loose": 5}   # jobs per acre


def haversine_mi(lat1, lon1, lat2, lon2):
    r = 3958.7613
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = (np.sin((p2 - p1) / 2) ** 2
         + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2)
    return 2 * r * np.arcsin(np.sqrt(a))


def load_blocks() -> pd.DataFrame:
    frames = []
    for st in STATES:
        w = pd.read_csv(LODES / f"{st}_wac_S000_JT00_2019.csv.gz", usecols=["w_geocode", "C000"],
                        dtype={"w_geocode": str})
        x = pd.read_csv(LODES / f"{st}_xwalk.csv.gz", usecols=["tabblk2020", "cbsa", "blklatdd", "blklondd"],
                        dtype={"tabblk2020": str, "cbsa": str})
        m = w.merge(x, left_on="w_geocode", right_on="tabblk2020", how="left")
        if m["cbsa"].isna().any():
            raise ValueError(f"{st}: {m['cbsa'].isna().sum()} WAC blocks not in the crosswalk")
        frames.append(m[m["cbsa"].isin(CBSA)])
    b = pd.concat(frames, ignore_index=True)
    b["metro_short"] = b["cbsa"].map(CBSA)
    return b[["metro_short", "w_geocode", "blklatdd", "blklondd", "C000"]]


def find_centers(g: pd.DataFrame, per_acre: float) -> pd.DataFrame:
    """Centers for one metro. g: its blocks with jobs."""
    lat0 = g["blklatdd"].mean()
    xm = g["blklondd"] * 69.17 * np.cos(np.radians(lat0))
    ym = g["blklatdd"] * 69.0
    ix = np.floor((xm - xm.min()) / CELL_MI).astype(int).to_numpy()
    iy = np.floor((ym - ym.min()) / CELL_MI).astype(int).to_numpy()
    grid = np.zeros((iy.max() + 1, ix.max() + 1))
    np.add.at(grid, (iy, ix), g["C000"].to_numpy())
    lab, n = ndimage.label(grid >= per_acre * 640 * CELL_MI ** 2, structure=np.ones((3, 3)))
    blk_lab = lab[iy, ix]
    rows = []
    for k in range(1, n + 1):
        inside = blk_lab == k
        jobs = g.loc[inside, "C000"]
        if jobs.sum() < MIN_JOBS:
            continue
        rows.append({"metro_short": g["metro_short"].iloc[0], "jobs": int(jobs.sum()),
                     "area_sqmi": int((lab == k).sum() * CELL_MI ** 2),
                     "lat": np.average(g.loc[inside, "blklatdd"], weights=jobs),
                     "lon": np.average(g.loc[inside, "blklondd"], weights=jobs)})
    c = pd.DataFrame(rows).sort_values("jobs", ascending=False).reset_index(drop=True)
    c["rank"] = np.arange(1, len(c) + 1)
    c["metro_jobs"] = int(g["C000"].sum())
    return c


def main() -> None:
    blocks = load_blocks()
    dist = pd.read_csv(CLEAN / "zip_distance.csv", dtype={"zip": str})
    ref = pd.read_csv(CLEAN.parent / "reference" / "city_centers.csv")
    ref = ref[ref["role"] == "primary"].rename(columns={"metro": "metro_short"})

    centers, out = [], dist[["zip", "metro_short", "zcta_lat", "zcta_lon", "dist_cityhall_mi", "dist_nearest_mi"]].copy()
    for tag, per_acre in CUTOFFS.items():
        c = pd.concat([find_centers(g, per_acre) for _, g in blocks.groupby("metro_short")], ignore_index=True)
        c["cutoff_jobs_per_acre"] = per_acre
        c["center_id"] = c["metro_short"].str.replace(" ", "") + f"_{tag}_" + c["rank"].astype(str)
        centers.append(c)
        near, near_id, main_d = [], [], []
        for _, r in out.iterrows():
            cm = c[c["metro_short"] == r["metro_short"]]
            d = haversine_mi(r["zcta_lat"], r["zcta_lon"], cm["lat"].to_numpy(), cm["lon"].to_numpy())
            near.append(d.min())
            near_id.append(cm["center_id"].iloc[int(d.argmin())])
            main_d.append(d[0])   # rank 1 = largest
        suffix = "" if tag == "main" else f"_{tag}"
        out[f"dist_jobctr{suffix}_mi"] = near
        out[f"jobctr{suffix}_id"] = near_id
        out[f"dist_main_jobctr{suffix}_mi"] = main_d
    centers = pd.concat(centers, ignore_index=True)

    # where is the largest center compared with city hall?
    big = centers[(centers["cutoff_jobs_per_acre"] == CUTOFFS["main"]) & (centers["rank"] == 1)].merge(
        ref[["metro_short", "lat", "lon"]].rename(columns={"lat": "ch_lat", "lon": "ch_lon"}), on="metro_short")
    big["miles_from_city_hall"] = haversine_mi(big["lat"], big["lon"], big["ch_lat"], big["ch_lon"])

    centers.to_csv(CLEAN / "job_centers.csv", index=False)
    out.drop(columns=["zcta_lat", "zcta_lon"]).to_csv(CLEAN / "zip_job_distance.csv", index=False)

    LOGS.mkdir(parents=True, exist_ok=True)
    main_c = centers[centers["cutoff_jobs_per_acre"] == CUTOFFS["main"]]
    summ = main_c.groupby("metro_short").agg(centers=("rank", "size"), jobs_in_centers=("jobs", "sum"),
                                             metro_jobs=("metro_jobs", "first"))
    summ["share_in_centers"] = (summ["jobs_in_centers"] / summ["metro_jobs"]).round(2)
    summ["loose_centers"] = centers[centers["cutoff_jobs_per_acre"] == CUTOFFS["loose"]].groupby("metro_short").size()
    summ = summ.join(big.set_index("metro_short")["miles_from_city_hall"].round(1).rename("largest_ctr_to_city_hall_mi"))
    dd = out.groupby("metro_short")[["dist_nearest_mi", "dist_jobctr_mi"]].median().round(1)
    dd.columns = ["median ZIP miles to city hall/2nd center", "median ZIP miles to nearest job center"]
    lines = ["# Step 9: employment centers (LODES 2019)", "",
             f"Blocks with jobs in the eight CBSAs: {len(blocks):,}; jobs: {int(blocks['C000'].sum()):,}", "",
             f"Rule: 1-mile grid cells with >= {CUTOFFS['main']} jobs/acre, touching cells merged, >= {MIN_JOBS:,} jobs.",
             f"Loose version: >= {CUTOFFS['loose']} jobs/acre.", "",
             summ.to_markdown(), "", dd.to_markdown(), "",
             f"Correlation of the two ZIP distances (all ZIPs): "
             f"{out['dist_nearest_mi'].corr(out['dist_jobctr_mi']):.2f}", ""]
    (LOGS / "job_centers_report.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
