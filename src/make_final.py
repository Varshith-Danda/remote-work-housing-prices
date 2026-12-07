"""Run the analyses added for the final paper and save tables and figures.

    .venv/bin/python src/09_job_centers.py      # once, needs data/raw/lodes/ (see docs/SOURCES.md)
    .venv/bin/python src/make_final.py          # a few minutes

Tables go to outputs/tables/f_*.csv, figures to outputs/figures/f_*.png, report copies to report/figures/f_*.jpg.
"""
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import final as FN  # noqa: E402
import viz  # noqa: E402
import viz_final as VF  # noqa: E402

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
F, T, RF = ROOT / "outputs" / "figures", ROOT / "outputs" / "tables", ROOT / "report" / "figures"
CLEAN = ROOT / "data" / "clean"
viz.set_style()


def save(fig, name):
    fig.savefig(F / f"{name}.png")
    plt.close(fig)
    im = Image.open(F / f"{name}.png").convert("RGB")
    if im.width > 1800:
        im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
    im.save(RF / f"{name}.jpg", quality=90, optimize=True, subsampling=0)


gd, xd = FN.load_with_jobs()
FN.distance_fit(gd).to_csv(T / "f_distance_fit.csv", index=False)

js = FN.jobctr_event_study(gd)
pd.concat([v[0] for v in js.values()]).to_csv(T / "f_jobctr_event_study.csv", index=False)
pd.concat([v[1] for v in js.values()]).to_csv(T / "f_jobctr_event_summary.csv", index=False)

na = [FN.no_atlanta(gd, col=c) for c in ["dist_nearest_mi", "dist_jobctr_mi"]]
pd.concat([t for t, _ in na]).to_csv(T / "f_no_atlanta_event_study.csv", index=False)
pd.concat([s for _, s in na]).to_csv(T / "f_no_atlanta_event_summary.csv", index=False)

FN.exposure_jobctr(xd).to_csv(T / "f_exposure_jobctr.csv", index=False)

centers = pd.read_csv(CLEAN / "job_centers.csv")
ref = pd.read_csv(ROOT / "data" / "reference" / "city_centers.csv")
save(VF.centers_map(gd, centers, ref), "f_1_job_centers")
base_tab = pd.read_csv(T / "m_event_study.csv")
base_sum = pd.read_csv(T / "m_event_summary.csv")
save(VF.compare_figure(base_tab, js["dist_jobctr_mi"][0], base_sum, js["dist_jobctr_mi"][1]), "f_2_jobctr_gradient")
print("done")
