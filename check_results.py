"""
CEAI 322 course project - independent check of the saved results.

Reads the optimal plans in results/ and recomputes everything from the
original data files, without using the solver code:

  * every port ships exactly its supply (yearly imports / 52)
  * every city receives exactly its demand, and total demand = total supply
  * the cost of the plan (4.2 SAR x km x TEU) equals the cost in results.csv

Run after experiments.py:  python check_results.py
"""

import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RATE, WEEKS = 4.2, 52


def read(folder, name):
    with open(os.path.join(HERE, folder, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


ports = {p["short"]: p for p in read("data", "hubs.csv")}
km = {row["hub"]: row for row in read("data", "distances_km.csv")}
full_name = {c["city"].split(" (")[0]: c["city"]
             for c in read("data", "cities.csv")}
saved = {(r["case"], r["method"]): float(r["cost"])
         for r in read("results", "results.csv")}

for case in dict.fromkeys(case for case, _ in saved):
    tag = case.split(" (")[0].lower().replace(" ", "_")
    plan = read("results", f"plan_{tag}.csv")
    cities = [c for c in plan[0] if c not in ("hub", "supply")]
    demand = {c: int(plan[-1][c]) for c in cities}

    cost = 0.0
    received = dict.fromkeys(cities, 0)
    for row in plan[:-1]:
        port = ports[row["hub"]]
        shipped = sum(int(row[c]) for c in cities)
        supply = round(float(port["import_teu_2025"]) / WEEKS)
        assert shipped == supply == int(row["supply"]), (case, row["hub"])
        for c in cities:
            received[c] += int(row[c])
            cost += RATE * float(km[port["hub"]][full_name[c]]) * int(row[c])

    assert received == demand, case
    assert sum(demand.values()) == sum(int(r["supply"]) for r in plan[:-1])
    assert abs(cost - saved[(case, "Exact (LP)")]) < 1, case
    print(f"{case:20s} supply and demand met, cost {cost:14,.2f} SAR "
          f"matches results.csv")
