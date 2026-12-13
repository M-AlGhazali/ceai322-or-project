"""
CEAI 322 course project - experiments.

Builds the Saudi port-to-city shipping problem from the real data in data/,
solves every scenario with all methods, and saves tables to results/.

Run:  python experiments.py
"""

import csv
import os
import statistics
import time

import numpy as np

from transport import (balance, is_feasible, least_cost, northwest_corner,
                       simulated_annealing, solve_exact, total_cost, vogel)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "results")

RATE = 4.2             # SAR per container (TEU) per km, see the report
WEEKS = 52             # yearly port numbers are turned into one week
HAJJ_PILGRIMS = 1_673_230   # Hajj 1446 AH (2025), GASTAT
SA_ITERS = 50_000
SA_SEEDS = range(30)


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------

def read_csv(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def share_out(total, weights):
    """Split a whole number in proportion to weights (largest remainder)."""
    raw = [total * w / sum(weights) for w in weights]
    parts = [int(r) for r in raw]
    by_remainder = sorted(range(len(raw)), key=lambda k: raw[k] - parts[k],
                          reverse=True)
    for k in by_remainder[:total - sum(parts)]:
        parts[k] += 1
    return parts


def build(n_cities=10, hajj=False):
    """Return hub names, city names, cost matrix, supply, demand."""
    hubs = read_csv("hubs.csv")
    cities = read_csv("cities.csv")[:n_cities]
    dist = {row["hub"]: row for row in read_csv("distances_km.csv")}

    hub_names = [h["short"] for h in hubs]
    city_names = [c["city"].split(" (")[0] for c in cities]
    km = np.array([[float(dist[h["hub"]][c["city"]]) for c in cities]
                   for h in hubs])
    cost = RATE * km                                   # SAR per TEU

    supply = [round(float(h["import_teu_2025"]) / WEEKS) for h in hubs]
    people = [int(c["population_2022"]) for c in cities]
    if hajj:                                           # pilgrims stay in Makkah
        people[city_names.index("Makkah")] += HAJJ_PILGRIMS
    demand = share_out(sum(supply), people)
    return hub_names, city_names, cost, supply, demand


SCENARIOS = {
    "Base (4 x 10)":       dict(n_cities=10),
    "Small (4 x 5)":       dict(n_cities=5),
    "Large (4 x 20)":      dict(n_cities=20),
    "Hajj week (4 x 10)":  dict(n_cities=10, hajj=True),
}


# --------------------------------------------------------------------------
# Running the methods
# --------------------------------------------------------------------------

def timed(fn, *args, repeat=20):
    """Run fn several times; return its result and the median time in ms."""
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        result = fn(*args)
        times.append((time.perf_counter() - t0) * 1000)
    return result, statistics.median(times)


def run_scenario(name, cost, supply, demand):
    """Solve one balanced problem with every method. Returns result rows."""
    X_opt, t_opt = timed(solve_exact, cost, supply, demand)
    z_opt = total_cost(cost, X_opt)
    rows = []

    def add(method, X, ms, extra=None):
        assert is_feasible(X, supply, demand), (name, method)
        z = total_cost(cost, X)
        row = dict(scenario=name, method=method, cost=z,
                   gap_pct=100 * (z - z_opt) / z_opt, time_ms=ms)
        row.update(extra or {})
        rows.append(row)

    add("Exact (LP)", X_opt, t_opt)
    for method, fn in [("North-West Corner", northwest_corner),
                       ("Least Cost", least_cost), ("VAM", vogel)]:
        X, ms = timed(fn, cost, supply, demand)
        add(method, X, ms)

    # simulated annealing: 30 independent runs, each starts from North-West
    sa_costs, sa_times = [], []
    for seed in SA_SEEDS:
        t0 = time.perf_counter()
        X = simulated_annealing(cost, supply, demand,
                                iters=SA_ITERS, seed=seed)
        sa_times.append((time.perf_counter() - t0) * 1000)
        assert is_feasible(X, supply, demand)
        sa_costs.append(total_cost(cost, X))
    gaps = [100 * (z - z_opt) / z_opt for z in sa_costs]
    rows.append(dict(scenario=name, method="Simulated annealing",
                     cost=statistics.mean(sa_costs),
                     gap_pct=statistics.mean(gaps),
                     time_ms=statistics.median(sa_times),
                     gap_std=statistics.stdev(gaps), gap_best=min(gaps),
                     gap_worst=max(gaps),
                     hit_optimum=sum(z - z_opt < 0.5 for z in sa_costs)))
    return rows, X_opt, gaps


def main():
    os.makedirs(OUT, exist_ok=True)
    all_rows, sa_rows = [], []

    for name, options in SCENARIOS.items():
        hubs, cities, cost, supply, demand = build(**options)
        cost_b, supply_b, demand_b = balance(cost, supply, demand)
        rows, X_opt, gaps = run_scenario(name, cost_b, supply_b, demand_b)
        all_rows += rows
        sa_rows += [dict(scenario=name, seed=s, gap_pct=g)
                    for s, g in zip(SA_SEEDS, gaps)]

        print(f"\n{name}: supply {sum(supply):,}  demand {sum(demand):,} TEU")
        for r in rows:
            print(f"  {r['method']:20s} cost {r['cost']:14,.0f} SAR"
                  f"   gap {r['gap_pct']:7.3f} %   time {r['time_ms']:9.3f} ms")

        if name.startswith(("Base", "Hajj")):   # save optimal plans
            tag = name.split(" (")[0].lower().replace(" ", "_")
            cols = cities + ["(dummy)"] * (X_opt.shape[1] - len(cities))
            with open(os.path.join(OUT, f"plan_{tag}.csv"), "w", newline="",
                      encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["hub"] + cols + ["supply"])
                for h, x_row, s in zip(hubs, X_opt, supply_b):
                    w.writerow([h] + [int(round(v)) for v in x_row] + [s])
                w.writerow(["demand"] + list(demand_b) + [sum(supply_b)])

    # how many iterations does simulated annealing need? (base scenario)
    _, _, cost, supply, demand = build()
    z_opt = total_cost(cost, solve_exact(cost, supply, demand))
    budget_rows = []
    print("\nSA iterations vs gap (base scenario)")
    for iters in [1_000, 3_000, 10_000, 30_000, 100_000]:
        gaps, times = [], []
        for seed in SA_SEEDS:
            t0 = time.perf_counter()
            X = simulated_annealing(cost, supply, demand,
                                    iters=iters, seed=seed)
            times.append((time.perf_counter() - t0) * 1000)
            gaps.append(100 * (total_cost(cost, X) - z_opt) / z_opt)
        budget_rows.append(dict(iters=iters, gap_mean=statistics.mean(gaps),
                                gap_std=statistics.stdev(gaps),
                                gap_worst=max(gaps),
                                time_ms=statistics.median(times)))
        print(f"  {iters:8,d} iters   gap {budget_rows[-1]['gap_mean']:8.3f} %"
              f"  (worst {max(gaps):8.3f} %)   {budget_rows[-1]['time_ms']:8.1f} ms")

    for fname, rows in [("results.csv", all_rows), ("sa_runs.csv", sa_rows),
                        ("sa_budget.csv", budget_rows)]:
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with open(os.path.join(OUT, fname), "w", newline="",
                  encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    print("\nSaved tables to", OUT)


if __name__ == "__main__":
    main()
