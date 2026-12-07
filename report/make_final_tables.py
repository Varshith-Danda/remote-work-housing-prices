"""LaTeX table for the final paper: the pooled gradient under each distance measure, and without Atlanta.

    .venv/bin/python report/make_final_tables.py      (after src/make_final.py)

Writes report/tables/t_f_jobctr.tex.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import final as FN  # noqa: E402

T = ROOT / "outputs" / "tables"
ALL = "All eight (within-metro)"


def sg(v, d=2):
    s = f"{v:+.{d}f}"
    if float(s) == 0:
        return f"{0:.{d}f}"
    return ("$-$" + s[1:]) if s.startswith("-") else s


def ci(lo, hi):
    return f"[{sg(lo)}, {sg(hi)}]"


gd, _ = FN.load_with_jobs()
fit = pd.read_csv(T / "f_distance_fit.csv")
r2 = fit[fit["scope"] == ALL].set_index("measure")["r2"]
fit_na = FN.distance_fit(gd[gd["metro_short"] != "Atlanta"]).query("scope == @ALL").set_index("measure")["r2"]

rows = []
base_t, base_s = pd.read_csv(T / "m_event_study.csv"), pd.read_csv(T / "m_event_summary.csv")
job_t, job_s = pd.read_csv(T / "f_jobctr_event_study.csv"), pd.read_csv(T / "f_jobctr_event_summary.csv")
na_t, na_s = pd.read_csv(T / "f_no_atlanta_event_study.csv"), pd.read_csv(T / "f_no_atlanta_event_summary.csv")
for label, t, s, r in [("City hall (draft)", base_t, base_s, r2["City hall"]),
                       ("Nearest job center", job_t[job_t["measure"] == "Nearest job center"],
                        job_s[job_s["measure"] == "Nearest job center"], r2["Nearest job center"]),
                       ("Job center, 5 jobs/acre", job_t[job_t["measure"] == "Nearest job center (5 jobs/acre)"],
                        job_s[job_s["measure"] == "Nearest job center (5 jobs/acre)"], r2["Nearest job center (5 jobs/acre)"]),
                       ("City hall, no Atlanta", na_t[na_t["measure"] == "City hall"], na_s[na_s["measure"] == "City hall"],
                        fit_na["City hall"]),
                       ("Job center, no Atlanta", na_t[na_t["measure"] == "Nearest job center"],
                        na_s[na_s["measure"] == "Nearest job center"], fit_na["Nearest job center"])]:
    t = t[t["scope"] == ALL].set_index("year")
    s = s[s["scope"] == ALL].iloc[0]
    rows.append(f"{label} & {int(s['n'])} & {r:.2f} & {sg(t.loc[2018, 'beta'])} {ci(t.loc[2018, 'boot_lo'], t.loc[2018, 'boot_hi'])} & "
                f"{sg(s['2022'])} & {sg(s['2025'])} {ci(s['2025 lo'], s['2025 hi'])} & "
                f"{sg(s['2025 minus 2022'])} {ci(s['diff lo'], s['diff hi'])} \\\\")

tex = r"""\footnotesize\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{lrrlrll}
\toprule
Distance measure & ZIPs & \shortstack[r]{$R^2$,\\2019} & \shortstack[l]{2018\\(pre-trend)} & 2022 & 2025 & \shortstack[l]{Change,\\2022 to 2025} \\
\midrule
""" + "\n".join(rows) + "\n" + r"""\bottomrule
\end{tabular}
"""
(ROOT / "report" / "tables" / "t_f_jobctr.tex").write_text(tex)
print(tex)
