"""
CEAI 322 course project - experiments.

Builds the Saudi port-to-city shipping problem from the data in data/,
solves three cases with four methods, and saves the tables in results/.

Run:  python experiments.py
"""

import csv
import os
import statistics
import time

import numpy as np

from transport import (is_feasible, least_cost, northwest_corner,
                       simulated_annealing, solve_exact, total_cost, vogel)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "results")

# ---- settings ------------------------------------------------------------
RATE = 4.2                  # estimated trucking price, SAR per TEU per km
WEEKS = 52                  # yearly port imports are averaged to one week
HAJJ_PILGRIMS = 1_673_230   # Hajj 2025 (GASTAT), used in the what-if case

# simulated annealing (see transport.simulated_annealing for the rest:
# start = North-West Corner plan, start temperature = 0.1 x average cost
# per route, end temperature = start x 0.0001, geometric cooling)
SA_ITERS = 50_000           # iterations per run
SA_SEEDS = range(30)        # 30 runs, random seeds 0 to 29

CASES = {
    "Base (4 x 10)":       dict(n_cities=10),
    "Large (4 x 20)":      dict(n_cities=20),
    "Hajj week (4 x 10)":  dict(n_cities=10, hajj=True),
}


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
    """Return port names, city names, cost matrix, supply and demand.

    supply_i  = yearly import TEU of port i / 52
    demand_j  = total supply x population_j / total population
    cost_ij   = RATE x road distance from port i to city j
    """
    ports = read_csv("hubs.csv")
    cities = read_csv("cities.csv")[:n_cities]
    dist = {row["hub"]: row for row in read_csv("distances_km.csv")}

    port_names = [p["short"] for p in ports]
    city_names = [c["city"].split(" (")[0] for c in cities]
    km = np.array([[float(dist[p["hub"]][c["city"]]) for c in cities]
                   for p in ports])
    cost = RATE * km                                   # SAR per TEU

    supply = [round(float(p["import_teu_2025"]) / WEEKS) for p in ports]
    people = [int(c["population_2022"]) for c in cities]
    if hajj:                           # what-if: pilgrims counted in Makkah
        people[city_names.index("Makkah")] += HAJJ_PILGRIMS
    demand = share_out(sum(supply), people)
    return port_names, city_names, cost, supply, demand


# --------------------------------------------------------------------------
# Running the methods
# --------------------------------------------------------------------------

def timed(fn, *args, repeat=20):
    """Run fn several times; return its result and the median time in ms."""
    fn(*args)                                    # warm-up run, not timed
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        result = fn(*args)
        times.append((time.perf_counter() - t0) * 1000)
    return result, statistics.median(times)


def run_case(name, cost, supply, demand):
    """Solve one case with every method. Returns result rows and the plan."""
    X_opt, t_opt = timed(solve_exact, cost, supply, demand)
    z_opt = total_cost(cost, X_opt)

    def gap(z):                                  # % above the optimal cost
        return 100 * (z - z_opt) / z_opt

    rows = []
    for method, fn, ms in [("Exact (LP)", None, t_opt),
                           ("Least Cost", least_cost, None),
                           ("VAM", vogel, None)]:
        X = X_opt
        if fn is not None:
            X, ms = timed(fn, cost, supply, demand)
        assert is_feasible(X, supply, demand), (name, method)
        z = total_cost(cost, X)
        rows.append(dict(case=name, method=method, cost=z, gap_pct=gap(z),
                         time_ms=ms))

    # simulated annealing: 30 runs, each starts from the North-West plan
    z_start = total_cost(cost, northwest_corner(cost, supply, demand))
    sa_costs, sa_times = [], []
    for seed in SA_SEEDS:
        t0 = time.perf_counter()
        X = simulated_annealing(cost, supply, demand, iters=SA_ITERS,
                                seed=seed)
        sa_times.append((time.perf_counter() - t0) * 1000)
        assert is_feasible(X, supply, demand), (name, "SA", seed)
        sa_costs.append(total_cost(cost, X))
    gaps = [gap(z) for z in sa_costs]
    rows.append(dict(case=name, method="Simulated annealing",
                     cost=statistics.mean(sa_costs),
                     gap_pct=statistics.mean(gaps),
                     time_ms=statistics.median(sa_times),
                     gap_std=statistics.stdev(gaps), gap_worst=max(gaps),
                     runs_at_optimum=sum(z - z_opt < 0.5 for z in sa_costs),
                     start_gap_pct=gap(z_start)))
    return rows, X_opt, gaps


def save(name, rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(OUT, name), "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    results, sa_runs = [], []

    for name, options in CASES.items():
        ports, cities, cost, supply, demand = build(**options)
        assert sum(supply) == sum(demand)             # balanced problem
        rows, X_opt, gaps = run_case(name, cost, supply, demand)
        results += rows
        sa_runs += [dict(case=name, seed=s, gap_pct=g)
                    for s, g in zip(SA_SEEDS, gaps)]

        print(f"\n{name}: supply = demand = {sum(supply):,} TEU")
        for r in rows:
            print(f"  {r['method']:20s} cost {r['cost']:14,.0f} SAR"
                  f"   gap {r['gap_pct']:7.3f} %   time {r['time_ms']:9.3f} ms")

        # the optimal plan: one row per port, one column per city
        tag = name.split(" (")[0].lower().replace(" ", "_")
        with open(os.path.join(OUT, f"plan_{tag}.csv"), "w", newline="",
                  encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["hub"] + cities + ["supply"])
            for port, x_row, s in zip(ports, X_opt, supply):
                w.writerow([port] + [int(round(v)) for v in x_row] + [s])
            w.writerow(["demand"] + list(demand) + [sum(supply)])

    # how many iterations does simulated annealing need? (base case)
    _, _, cost, supply, demand = build()
    z_opt = total_cost(cost, solve_exact(cost, supply, demand))
    budget = []
    print("\nSimulated annealing: iterations vs gap (base case)")
    for iters in [1_000, 3_000, 10_000, 30_000, 100_000]:
        gaps, times = [], []
        for seed in SA_SEEDS:
            t0 = time.perf_counter()
            X = simulated_annealing(cost, supply, demand, iters=iters,
                                    seed=seed)
            times.append((time.perf_counter() - t0) * 1000)
            gaps.append(100 * (total_cost(cost, X) - z_opt) / z_opt)
        budget.append(dict(iters=iters, gap_mean=statistics.mean(gaps),
                           gap_std=statistics.stdev(gaps),
                           gap_worst=max(gaps),
                           time_ms=statistics.median(times)))
        print(f"  {iters:8,d} iterations   mean gap {budget[-1]['gap_mean']:7.3f} %"
              f"   worst {max(gaps):7.3f} %   {budget[-1]['time_ms']:7.1f} ms")

    save("results.csv", results)
    save("sa_runs.csv", sa_runs)
    save("sa_budget.csv", budget)
    print("\nSaved tables to", OUT)


if __name__ == "__main__":
    main()
