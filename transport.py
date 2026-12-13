"""
CEAI 322 course project - the transportation problem.

Methods in this file
--------------------
Exact
    solve_exact            linear programming (HiGHS dual simplex through SciPy)

Approximate
    northwest_corner       starting method 1 from the course
    least_cost             starting method 2 from the course
    vogel                  starting method 3 from the course (VAM)
    simulated_annealing    random search that keeps the plan feasible

Every method takes a BALANCED problem (total supply = total demand) and
returns the shipping plan X, an (m x n) array where X[i, j] is the amount
sent from source i to destination j. Use balance() first if needed.
"""

import math
import random

import numpy as np
from scipy.optimize import linprog


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def balance(cost, supply, demand):
    """Add a dummy row or column with zero cost so supply equals demand."""
    cost = np.array(cost, dtype=float)
    supply = list(supply)
    demand = list(demand)
    gap = sum(supply) - sum(demand)
    if gap > 0:      # more supply than demand: dummy destination
        cost = np.hstack([cost, np.zeros((cost.shape[0], 1))])
        demand.append(gap)
    elif gap < 0:    # more demand than supply: dummy source
        cost = np.vstack([cost, np.zeros((1, cost.shape[1]))])
        supply.append(-gap)
    return cost, np.array(supply), np.array(demand)


def total_cost(cost, X):
    """Objective value: sum of cost[i, j] * X[i, j]."""
    return float(np.sum(np.asarray(cost) * np.asarray(X)))


def is_feasible(X, supply, demand, tol=1e-6):
    """Check that X ships exactly the supply and exactly the demand."""
    X = np.asarray(X, dtype=float)
    return (X.min() >= -tol
            and np.allclose(X.sum(axis=1), supply, atol=tol)
            and np.allclose(X.sum(axis=0), demand, atol=tol))


# --------------------------------------------------------------------------
# Exact method: linear programming
# --------------------------------------------------------------------------

def solve_exact(cost, supply, demand):
    """
    Solve  min sum c_ij x_ij
           s.t. sum_j x_ij = s_i,  sum_i x_ij = d_j,  x_ij >= 0
    with the HiGHS dual simplex solver. The answer is the proven optimum.
    """
    cost = np.asarray(cost, dtype=float)
    m, n = cost.shape
    A_eq = np.zeros((m + n, m * n))
    for i in range(m):                       # supply rows
        A_eq[i, i * n:(i + 1) * n] = 1
    for j in range(n):                       # demand rows
        A_eq[m + j, j::n] = 1
    b_eq = np.concatenate([supply, demand])
    res = linprog(cost.ravel(), A_eq=A_eq, b_eq=b_eq,
                  bounds=(0, None), method="highs-ds")
    if not res.success:
        raise RuntimeError(res.message)
    return res.x.reshape(m, n)


# --------------------------------------------------------------------------
# Approximate methods 1-3: the starting methods from the course
# --------------------------------------------------------------------------

def northwest_corner(cost, supply, demand):
    """Start at the top-left cell and fill row by row. Ignores the costs."""
    s, d = list(supply), list(demand)
    X = np.zeros((len(s), len(d)))
    i = j = 0
    while i < len(s) and j < len(d):
        q = min(s[i], d[j])
        X[i, j] = q
        s[i] -= q
        d[j] -= q
        if s[i] == 0 and i < len(s) - 1:
            i += 1
        else:
            j += 1
    return X


def least_cost(cost, supply, demand):
    """Always fill the cheapest cell that still has supply and demand left."""
    cost = np.asarray(cost, dtype=float)
    s, d = list(supply), list(demand)
    m, n = cost.shape
    X = np.zeros((m, n))
    cells = sorted((cost[i, j], i, j) for i in range(m) for j in range(n))
    for _, i, j in cells:
        q = min(s[i], d[j])
        if q > 0:
            X[i, j] = q
            s[i] -= q
            d[j] -= q
    return X


def vogel(cost, supply, demand):
    """
    Vogel's Approximation Method. In every step, find the row or column
    with the biggest penalty (second-cheapest cost minus cheapest cost)
    and fill its cheapest cell.
    """
    cost = np.asarray(cost, dtype=float)
    s, d = list(supply), list(demand)
    m, n = cost.shape
    X = np.zeros((m, n))
    rows, cols = set(range(m)), set(range(n))

    def penalty(costs):
        costs = sorted(costs)
        return costs[1] - costs[0] if len(costs) > 1 else costs[0]

    while rows and cols:
        best = None                          # (penalty, -cheapest cost, i, j)
        for i in rows:
            j = min(cols, key=lambda c: cost[i, c])
            key = (penalty([cost[i, c] for c in cols]), -cost[i, j], i, j)
            if best is None or key[:2] > best[:2]:
                best = key
        for j in cols:
            i = min(rows, key=lambda r: cost[r, j])
            key = (penalty([cost[r, j] for r in rows]), -cost[i, j], i, j)
            if best is None or key[:2] > best[:2]:
                best = key
        _, _, i, j = best
        q = min(s[i], d[j])
        X[i, j] = q
        s[i] -= q
        d[j] -= q
        if s[i] == 0 and len(rows) > 1:
            rows.remove(i)
        elif d[j] == 0:
            cols.remove(j)
        else:
            rows.remove(i)
    return X


# --------------------------------------------------------------------------
# Approximate method 4: simulated annealing
# --------------------------------------------------------------------------

def simulated_annealing(cost, supply, demand, start=None, iters=50_000,
                        t_start=None, t_end_ratio=1e-4, seed=0):
    """
    Simulated annealing for the transportation problem.

    State      a feasible plan X (whole units).
    Move       pick two sources i, k and two destinations j, l, then move
               q units around the square:
                   X[i, j] += q   X[k, l] += q
                   X[i, l] -= q   X[k, j] -= q
               Row and column totals do not change, so the plan stays
               feasible after every move.
    Accept     always if the cost goes down, otherwise with probability
               exp(-increase / T).
    Cooling    T is multiplied by a constant each step, from t_start down
               to t_start * t_end_ratio.

    Returns the best plan found.
    """
    rng = random.Random(seed)
    c = [list(map(float, row)) for row in np.asarray(cost)]
    m, n = len(c), len(c[0])
    X0 = northwest_corner(cost, supply, demand) if start is None else start
    x = [[int(round(v)) for v in row] for row in np.asarray(X0)]

    cur = sum(c[i][j] * x[i][j] for i in range(m) for j in range(n))
    best, best_x = cur, [row[:] for row in x]

    if t_start is None:
        # starting temperature = average cost of one unit on one route,
        # times the average shipment size: big enough to accept most moves
        t_start = 0.1 * cur / (m + n - 1)
    alpha = t_end_ratio ** (1.0 / iters)
    T = t_start

    for _ in range(iters):
        i, k = rng.sample(range(m), 2)
        j, l = rng.sample(range(n), 2)
        q_max = min(x[i][l], x[k][j])
        if q_max > 0:
            # half of the time move everything, else a random amount
            q = q_max if rng.random() < 0.5 else rng.randint(1, q_max)
            delta = q * (c[i][j] + c[k][l] - c[i][l] - c[k][j])
            if delta <= 0 or rng.random() < math.exp(-delta / T):
                x[i][j] += q
                x[k][l] += q
                x[i][l] -= q
                x[k][j] -= q
                cur += delta
                if cur < best:
                    best, best_x = cur, [row[:] for row in x]
        T *= alpha

    return np.array(best_x, dtype=float)
