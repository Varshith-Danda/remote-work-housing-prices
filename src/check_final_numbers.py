"""Check the numbers in report/Team10_Final_Report.tex.

    .venv/bin/python src/check_final_numbers.py

Most of the final paper repeats numbers from the earlier reports, which were already checked against the data. The new
numbers (job centers, job-center event study, Atlanta left out) come from outputs/tables/f_*.csv, data/clean/job_centers.csv
and the step 9 log. Every number in the text must appear in one of those, and a few derived numbers (total centers,
total jobs, percent shares) are recomputed here. Years and small counts are skipped. Exits with an error if anything is
missing.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R, T = ROOT / "report", ROOT / "outputs" / "tables"


def norm(s):
    s = s.replace("$-$", "-").replace("$+$", "+").replace("\\%", "%").replace("--", "~")
    return re.sub(r"\\[a-zA-Z]+\{", " ", s)


def fmt(v):
    """The ways a number from a table can be written in the text."""
    out = set()
    for d in (0, 1, 2):
        s = f"{v:.{d}f}"
        out |= {s, s.lstrip("-"), ("+" + s) if v >= 0 else s}
    return out


paper = (R / "Team10_Final_Report.tex").read_text()
body = paper.split("\\begin{document}")[1].split("\\begin{thebibliography}")[0]
body = norm(re.sub(r"(?m)^\\tab\{.*$|\\label\{[^}]*\}|\\ref\{[^}]*\}|\\cite\{[^}]*\}|\\fig\{[^}]*\}", " ", body))

sources = "".join(norm(p.read_text()) for p in [R / "Team10_EDA.tex", R / "Team10_Methodology.tex", R / "Team10_Results.tex",
                                                  R / "Team10_Rough_Draft.tex", ROOT / "outputs" / "logs" / "job_centers_report.md"])
sources += "".join(norm(p.read_text()) for p in (R / "tables").glob("*.tex"))
sources = sources.replace(",", "")
new = set()
for f in T.glob("f_*.csv"):
    for v in pd.read_csv(f).select_dtypes("number").to_numpy().ravel():
        if pd.notna(v):
            new |= fmt(v)

# derived numbers, recomputed
c = pd.read_csv(ROOT / "data" / "clean" / "job_centers.csv")
main = c[c["cutoff_jobs_per_acre"] == 10]
per = main.groupby("metro_short").agg(n=("rank", "size"), jobs=("jobs", "sum"), metro=("metro_jobs", "first"))
fit = pd.read_csv(T / "f_distance_fit.csv")
derived = {str(len(main)), f"{per['metro'].sum() / 1e6:.1f}"}
derived |= {f"{round(100 * v)}" for v in per["jobs"] / per["metro"]}
derived |= {f"{round(100 * v)}" for v in fit["r2"]}
derived |= {str(v) for v in per["n"]}
checks = {"74 centers": len(main) == 74, "14.4 million jobs": f"{per['metro'].sum() / 1e6:.1f}" == "14.4",
          "share 19% to 44%": (round(100 * (per['jobs'] / per['metro']).min()), round(100 * (per['jobs'] / per['metro']).max())) == (19, 44)}

ok, missing = 0, []
for tok in sorted(set(re.findall(r"[-+]?\$?\d[\d,]*(?:\.\d+)?", body))):
    t = tok.replace("$", "")
    plain = t.lstrip("+-").replace(",", "")
    if re.fullmatch(r"20[0-2]\d|19\d\d", plain) or (plain.isdigit() and int(plain) <= 12):
        continue
    if (t.replace(",", "") in sources or (t[0] not in "+-" and plain in sources) or t in new or plain in new
            or plain in derived):
        ok += 1
    else:
        missing.append(t)
print(f"numbers found in verified sources: {ok}")
for k, v in checks.items():
    print(f"{'ok ' if v else 'BAD'} {k}")
if missing:
    print("NOT FOUND (check by hand):", missing)
sys.exit(1 if missing or not all(checks.values()) else 0)
