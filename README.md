# Remote Work and Urban Housing Prices

ASU DAT 490 capstone, Team 10: Sai Krishna Varshith Danda, Gayathri Kota, Eshitha Chowdary Kaka, Zain Khan.

When the pandemic made remote work common, homes farther from downtown started gaining value faster than homes close in.
We asked whether that shift lasted through 2025 in eight Sun Belt metros (Phoenix, Austin, Atlanta, Dallas, Tampa, Charlotte,
Nashville and Las Vegas), using ZIP-level Zillow home values and rents joined to Census data.

## What we found

**Short answer:** in these Sun Belt metros, the shift was much weaker than the "donut effect" found in big, dense cities, and
it was mostly one metro (Atlanta).

- Measured from city hall, farther ZIP codes gained 1.15% more per 10 miles from 2019 to 2025, and the shift kept growing
  after 2022. But Atlanta carries that average. Without Atlanta it is about zero.
- City hall is a poor center for metros with several job hubs, so we found 74 employment centers from 2019 Census job data
  (LODES). Distance to the nearest center explains 2019 prices about twice as well as distance to city hall. Measured this
  way, the 2025 shift is smaller (+0.76%) and no longer clearly above zero.
- Farther ZIP codes were already gaining a little more in 2019, before the pandemic, so not all of the later shift can be
  tied to remote work.
- On ZIP codes that also have rent data, rents moved outward first (2020), prices passed them by 2022, and that did not
  reverse after mortgage rates rose.
- Areas with more work from home before 2020 did not grow in a consistent way afterward: the sign flips once income and home
  value are controlled for.
- ZIP codes group by the shape of their price paths only weakly, and the groups follow the metro much more than distance.

These are descriptive patterns, not causal estimates. The reports explain why.

## Methods used

- **Data pipeline:** about 1,100 ZIP codes joined across Zillow, the American Community Survey (Census API) and LODES job data,
  with data-quality flags instead of silently dropping rows. Every number in the reports is rechecked by a script.
- **Event study** with ZIP and metro-by-year fixed effects to track the price gradient year by year.
- **Spatial block bootstrap** for honest intervals, since neighboring ZIP codes move together (Moran's I of about 0.4).
  Ordinary intervals were up to 3 times too narrow.
- **Regression and mixed models** (county random effects) for work-from-home exposure, with BCa, percentile, basic and
  symmetric bootstrap intervals compared.
- **Machine learning** (ridge, lasso, random forest, gradient boosting) scored by leaving out one whole metro at a time.
  A random split made the models look about twice as accurate as they really are.
- **Clustering** (k-means, Ward, Gaussian mixture) of price paths, plus a multinomial logit to explain the groups.
- **Employment-center detection** from 14.4 million jobs across the eight metros, using a job-density rule (Giuliano and
  Small, 1991).

## Reports

| Stage | Report | Notebook |
|---|---|---|
| Project plan and literature review | `docs/Team10_Project_Plan.pdf`, `docs/Team10_Lit_Review.pdf` | |
| Exploratory data analysis | `report/Team10_EDA.pdf` | `notebooks/01_eda.ipynb` |
| Methodology and first results | `report/Team10_Methodology.pdf` | `notebooks/02_methods.ipynb` |
| Results, implications and challenges | `report/Team10_Results.pdf` | `notebooks/03_results.ipynb` |
| Full paper (rough draft) | `report/Team10_Rough_Draft.pdf` | |
| Final paper | `report/Team10_Final_Report.pdf` | |
| Final presentation (slides) | `presentation/Team10_Final_Presentation.pdf` | |

## Repository layout

| Folder | Contents |
|---|---|
| `src/` | Data pipeline (steps `01` to `09`, run by `run_pipeline.py`), analysis code (`methods.py`, `results.py`, `final.py`) and figure code (`viz*.py`) |
| `notebooks/` | The three analysis notebooks |
| `data/reference/` | City-hall coordinates used as metro centers, with a source for each |
| `data/clean/` | Cleaned panels and ZIP-level tables produced by the pipeline |
| `data/raw/` | Raw downloads (not in the repository; see `docs/SOURCES.md`) |
| `outputs/` | Figures, result tables and the pipeline's data-quality logs |
| `report/` | LaTeX sources, tables and figures for the reports and the paper |
| `docs/` | Project plan, literature review and `SOURCES.md` (where every file came from) |

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m ipykernel install --prefix .venv --name capstone --display-name "Python 3 (capstone venv)"
```

Download the raw Zillow, Census and LODES files into `data/raw/` using the links in `docs/SOURCES.md`. The ACS step pulls tables from
the Census API and needs a free key (https://api.census.gov/data/key_signup.html) set as an environment variable:

```bash
export CENSUS_API_KEY="your key"
```

## Reproducing the results

```bash
.venv/bin/python src/run_pipeline.py          # clean data, about 20 seconds
.venv/bin/python src/make_figures.py          # EDA figures and tables
.venv/bin/python src/make_method_results.py   # methodology results, about 10 minutes
.venv/bin/python src/make_results.py          # final results, about 1 minute
.venv/bin/python src/make_final.py            # job centers and checks added for the final paper, about 1 minute
```

To rebuild a report, regenerate its tables (`report/make_tables.py` for the EDA, `report/make_method_tables.py` for the
methodology, `report/make_final_tables.py` for the final paper) and run `xelatex` twice on the `.tex` file inside `report/`. Each report has a script that recomputes every number
it quotes and confirms it matches the text: `src/check_report_numbers.py`, `src/check_method_numbers.py` and
`src/check_results_numbers.py`. `src/check_draft_numbers.py` and `src/check_final_numbers.py` confirm that every number in the rough draft and the final paper
appears in one of those reports or in the new result tables.

## Data

Zillow Home Value Index and Zillow Observed Rent Index (Zillow Research), American Community Survey 5-year estimates
(U.S. Census Bureau), LEHD Origin-Destination Employment Statistics (LODES) 2019 job counts, Census Gazetteer files, the 2023
CBSA delineation and 2020 cartographic ZCTA boundaries. Full sources,
versions and download dates are in `docs/SOURCES.md`.
