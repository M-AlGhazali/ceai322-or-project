# CEAI 322 Course Project (Fall 2026)

Trucking imported containers from Saudi ports to cities: a transportation
problem solved with one exact method (linear programming) and four
approximate methods (North-West Corner, Least Cost, VAM, simulated annealing).

University of Jeddah, College of Computer Science and Engineering.

| Team member | ID | Part |
|---|---|---|
| Khalid AlAmoudi | 2445931 | Problem and data |
| Ali Karzon | 2445963 | Model and exact method |
| Muhannad AlGhazali | 2445944 | Approximate methods and experiments |
| Osama AlSaadi | 2445965 | Results and conclusion |

## Files

| File | What it is |
|---|---|
| `CEAI322_Project_Report.pdf` | The report (4 pages) |
| `CEAI322_Project_Slides.pptx` | The presentation (10 slides, with speaker notes) |
| `transport.py` | The five methods |
| `test_course_examples.py` | Checks the methods on the three worked examples from the course slides |
| `experiments.py` | Builds the four cases from `data/` and writes the tables in `results/` |
| `figures.py` | Draws the report figures in `figures/` |
| `data/` | Ports, cities and road distances, with the script that downloaded the distances |
| `report/report.html` | Source of the PDF report |
| `slides/build_slides.py` | Builds the presentation (photos in `slides/photos/`, generated pictures in `slides/assets/`) |
| `slides/embed_fonts.ps1` | Embeds the Poppins font in the presentation (needs PowerPoint) |

## How to run

```
pip install -r requirements.txt
python test_course_examples.py
python experiments.py
python figures.py
python slides/build_slides.py
```

The running times in `results/` change a little from run to run. All costs
and gaps are the same every time (simulated annealing uses seeds 0 to 29).

The report PDF is printed from `report/report.html` with a Chromium browser
(Edge or Chrome, "Save as PDF", Letter size, no headers or footers).

## Data sources

- Ports: GASTAT, Maritime Transport Statistics 2025, Table 4-3 (import containers).
- Cities: 2022 census city populations (General Authority for Statistics, via citypopulation.de).
- Distances: OSRM demo server on OpenStreetMap roads, 13 December 2026.
- Price: 4.2 SAR per container per km, from a freight forwarder's example for Jeddah to Riyadh.
- Hajj 2025 pilgrims: GASTAT, Hajj Statistics Publication 2025.

## Design credits

- Logo: University of Jeddah.
- Photos: Unsplash (free licence), cut into slanted panels by `build_slides.py`.
- Font: Poppins (Open Font License).
