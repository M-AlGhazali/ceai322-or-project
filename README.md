# CEAI 322 Course Project (Fall 2026)

Trucking imported containers from Saudi ports to cities: a transportation
problem solved with one exact method and three approximate methods.

University of Jeddah, College of Computer Science and Engineering.

| Team member | ID | Part |
|---|---|---|
| Khalid AlAmoudi | 2445931 | Problem and data |
| Muhannad AlGhazali | 2445944 | Model and exact method |
| Osama AlSaadi | 2445965 | Approximate methods and experiments |
| Ali Karzon | 2445963 | Results and conclusion |

## Methods and cases

| Method | Type |
|---|---|
| Linear programming (HiGHS dual simplex through SciPy) | Exact |
| Least Cost | Approximate |
| Vogel's Approximation Method (VAM) | Approximate |
| Simulated annealing | Approximate |

North-West Corner is only used as the starting plan of simulated annealing.

| Case | Size | What it is |
|---|---|---|
| Base | 4 ports x 10 cities | The ten largest cities |
| Large | 4 ports x 20 cities | The twenty largest cities |
| Hajj week | 4 ports x 10 cities | What-if: Hajj 2025 pilgrims added to Makkah |

Simulated annealing settings: start = North-West Corner plan, 50,000
iterations, start temperature = 0.1 x average cost per route, end
temperature = start x 0.0001 (geometric cooling), 30 runs with seeds 0 to 29.

## Files

| File | What it is |
|---|---|
| `OR_CEAI322_Project_Report.pdf` | The report |
| `OR_CEAI322_Project_Slides.pptx` | The presentation (9 slides, with speaker notes) |
| `transport.py` | The methods |
| `test_course_examples.py` | Checks the methods on the three worked examples from the course slides |
| `experiments.py` | Builds the three cases from `data/` and writes the tables in `results/` |
| `check_results.py` | Recomputes the optimal costs and the supply and demand totals from the data |
| `figures.py` | Draws the report figures in `figures/` |
| `data/` | Ports (`hubs.csv`), cities, road distances, and the script that downloaded the distances |
| `data/basemap/` | Borders and relief behind the report map, cut from [Natural Earth](https://www.naturalearthdata.com) (public domain) |
| `results/` | Result tables, the optimal plan of each case, and the run log |
| `report/report.html` | Source of the PDF report |
| `slides/build_slides.py` | Builds the presentation (photos in `slides/photos/`, generated pictures in `slides/assets/`) |
| `slides/embed_fonts.ps1` | Embeds the Poppins font in the presentation (needs PowerPoint) |

## How to run

```
pip install -r requirements.txt
python test_course_examples.py
python experiments.py
python check_results.py
python figures.py
python slides/build_slides.py
```

The running times in `results/` change a little from run to run. All costs
and gaps are the same every time.

The report PDF is printed from `report/report.html` with a Chromium browser
(Edge or Chrome, "Save as PDF", Letter size, no headers or footers).

## Data: real and assumed

| Input | Source | Status |
|---|---|---|
| Port imports in 2025 (TEU) | GASTAT, Maritime Transport Statistics 2025, Table 4-3 | Published |
| City population in 2022 | 2022 census (General Authority for Statistics, via citypopulation.de) | Published |
| Road distance (km) | OSRM demo server on OpenStreetMap roads, 13 December 2026 | Real roads |
| Hajj pilgrims in 2025 | GASTAT, Hajj Statistics Publication 2025 | Published |
| Demand by population share | This study | Assumed |
| Price of 4.2 SAR per TEU per km | A freight forwarder's example for Jeddah to Riyadh | Estimated, not an official price |

## Design credits

- Logo: University of Jeddah.
- Photos: Unsplash (free licence), cut into slanted panels by `build_slides.py`.
- Font: Poppins (Open Font License).
