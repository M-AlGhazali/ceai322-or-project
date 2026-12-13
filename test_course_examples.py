"""
Check our code against the three worked examples in the course slides
(Chapter 3, Transportation Model). Run:  python test_course_examples.py
"""

import numpy as np

from transport import (is_feasible, least_cost, northwest_corner,
                       simulated_annealing, solve_exact, total_cost, vogel)

EXAMPLES = {
    # name: (cost, supply, demand, answers printed in the slides)
    "EX1 cement": (
        [[12, 7, 8, 9], [8, 15, 7, 8], [7, 6, 9, 5]],
        [150, 120, 80], [60, 130, 110, 50],
        {"NWC": 3030, "LCM": 2580, "VAM": 2430},
    ),
    "EX2 SunRay": (
        [[10, 2, 20, 11], [12, 7, 9, 20], [4, 14, 16, 18]],
        [15, 25, 10], [5, 15, 15, 15],
        {"NWC": 520, "LCM": 475, "VAM": 475, "Optimal": 435},
    ),
    "EX3": (
        [[6, 8, 10], [7, 11, 11], [4, 5, 12]],
        [150, 175, 275], [200, 100, 300],
        {"NWC": 5925, "LCM": 4550, "VAM": 5125, "Optimal": 4525},
    ),
}

for name, (cost, supply, demand, slides) in EXAMPLES.items():
    cost = np.array(cost, dtype=float)
    plans = {
        "NWC": northwest_corner(cost, supply, demand),
        "LCM": least_cost(cost, supply, demand),
        "VAM": vogel(cost, supply, demand),
        "SA": simulated_annealing(cost, supply, demand, iters=20_000),
        "Optimal": solve_exact(cost, supply, demand),
    }
    print(name)
    for method, X in plans.items():
        assert is_feasible(X, supply, demand), method
        ours = total_cost(cost, X)
        expected = slides.get(method)
        note = "" if expected is None else (
            "  matches slides" if abs(ours - expected) < 1e-6
            else f"  slides say {expected}")
        print(f"  {method:8s} {ours:8.0f}{note}")
