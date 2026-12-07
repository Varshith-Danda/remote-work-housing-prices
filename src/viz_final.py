"""Figures for the final paper: the job centers, and the gradient measured from them. Same style as the other figures."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import viz
from viz import BLUE_700, C1, C2, FIG_W, INK, METRO_ORDER, fs

SCOPES = ["All eight (within-metro)"] + METRO_ORDER


def centers_map(gd: pd.DataFrame, centers: pd.DataFrame, ref: pd.DataFrame):
    """One small map per metro: ZIP codes (grey dots), job centers (blue circles, area ~ jobs), city hall (orange star)."""
    fig, axes = plt.subplots(2, 4, figsize=(FIG_W, 5.0))
    c = centers[centers["cutoff_jobs_per_acre"] == 10]
    smax = c["jobs"].max()
    for ax, m in zip(axes.ravel(), METRO_ORDER):
        z = gd[(gd["metro_short"] == m) & gd["balanced"]]
        cm, r = c[c["metro_short"] == m], ref[ref["metro"] == m]
        ax.scatter(z["zcta_lon"], z["zcta_lat"], s=5, color=INK["muted"], alpha=0.55, linewidths=0, zorder=1)
        ax.scatter(cm["lon"], cm["lat"], s=20 + 380 * cm["jobs"] / smax, facecolors=C1, alpha=0.55,
                   edgecolors=BLUE_700, linewidths=0.8, zorder=3)
        ax.scatter(r["lon"], r["lat"], marker="*", s=110, color=C2, edgecolors=INK["surface"], linewidths=0.6, zorder=4)
        ax.set_aspect(1 / np.cos(np.radians(z["zcta_lat"].mean())), adjustable="datalim")
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(INK["grid"])
        ax.set_title(f"{m}: {len(cm)} centers", loc="left", fontsize=fs(10), fontweight="bold", pad=3)
    fig.text(0.012, 0.985, "Employment centers found from LODES 2019 jobs", ha="left", va="top",
             fontsize=viz.FS["sup"], fontweight="bold")
    fig.text(0.012, 0.925, "Blue circles: job centers, sized by jobs. Orange stars: city halls (Fort Worth and St. Petersburg "
             "included).\nGrey dots: our ZIP codes.", fontsize=fs(9.5), color=INK["secondary"], va="top", linespacing=1.3)
    fig.subplots_adjust(top=0.80, bottom=0.01, left=0.01, right=0.99, hspace=0.16, wspace=0.06)
    return fig


def compare_figure(base_tab: pd.DataFrame, job_tab: pd.DataFrame, base_sum: pd.DataFrame, job_sum: pd.DataFrame):
    """Left: pooled coefficient by year for the two measures, with bootstrap bands. Right: the 2025 coefficient by metro."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 4.4), gridspec_kw={"width_ratios": [1, 1.15]})
    items = [("City hall", base_tab, base_sum, C2, -0.17), ("Nearest job center", job_tab, job_sum, C1, 0.17)]
    a1.axhline(0, color=INK["axis"], lw=1.0)
    a1.axvline(2019, color=INK["axis"], lw=1.0, ls=(0, (3, 3)))
    a1.axvspan(2019.5, 2022.5, color="#f1efe6", zorder=0)
    for lab, t, _, col, off in items:
        t = t[t["scope"].str.startswith("All")].sort_values("year")
        a1.fill_between(t["year"], t["boot_lo"], t["boot_hi"], color=col, alpha=0.15, linewidth=0, zorder=2)
        a1.plot(t["year"], t["beta"], color=col, lw=2.0, marker="o", markersize=4.5, markeredgecolor=INK["surface"],
                markeredgewidth=0.8, label=lab, zorder=4)
    a1.set_xticks([2017, 2019, 2021, 2023, 2025])
    a1.set_ylabel("% per 10 miles out, since Dec 2019")
    a1.legend(loc="upper left", frameon=False, fontsize=fs(9.5))
    viz._heading(a1, "All eight, pooled", "Bands: spatial block-bootstrap 95% intervals")

    a2.axvline(0, color=INK["axis"], lw=1.1)
    for i, s in enumerate(SCOPES):
        y = len(SCOPES) - 1 - i
        if i == 0:
            a2.axhspan(y - 0.45, y + 0.45, color="#f1efe6", zorder=0)
        for lab, _, sm, col, off in items:
            r = sm.set_index("scope").loc[s]
            a2.hlines(y + off, r["2025 lo"], r["2025 hi"], color=col, lw=1.6, zorder=2)
            a2.scatter([r["2025"]], [y + off], s=34, color=col, edgecolors=INK["surface"], linewidths=0.8, zorder=3)
    a2.set_yticks(range(len(SCOPES)))
    a2.set_yticklabels(["All eight" if s.startswith("All") else s for s in SCOPES[::-1]])
    a2.grid(axis="y", visible=False)
    a2.grid(axis="x", visible=True)
    a2.set_xlabel("2025 coefficient, % per 10 miles out")
    viz._heading(a2, "By metro, December 2025", "Right of zero: farther ZIP codes gained more")
    fig.text(0.012, 0.99, "The gradient measured from city hall and from the nearest job center", ha="left", va="top",
             fontsize=viz.FS["sup"], fontweight="bold")
    fig.subplots_adjust(top=0.80, bottom=0.12, left=0.085, right=0.99, wspace=0.36)
    return fig
