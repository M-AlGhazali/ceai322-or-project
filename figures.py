"""
CEAI 322 course project - figures.

Reads the tables written by experiments.py and draws the figures used in
the report and the slides.  Run:  python figures.py
"""

import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")

# University of Jeddah logo blues (dark, light) and two helpers
DARK, SKY, BLUE, PALE_GREY = "#074D67", "#84CEEB", "#1B93C7", "#B9CBD4"
HUB_COLORS = {"Dammam": DARK, "Jeddah": BLUE, "Jubail": SKY,
              "KAEC": "#9AAEB9"}
LABEL_SHIFT = {"Jeddah": (-2.3, -0.9), "Makkah": (-0.2, -1.0),
               "Taif": (0.35, -0.1), "Dammam": (0.45, -0.35),
               "Hofuf": (0.35, -0.6), "Riyadh": (-2.3, -0.95)}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#555555", "axes.labelcolor": "#222222",
    "xtick.color": "#444444", "ytick.color": "#444444",
    "savefig.dpi": 300, "savefig.bbox": "tight",
})


def read(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fig_map(plan_file, out_name):
    """Ports, cities and the optimal weekly flows."""
    hubs = {h["short"]: h for h in read(DATA, "hubs.csv")}
    ports = {p["hub"]: p for p in read(DATA, "ports_raw.csv")}
    cities = {c["city"].split(" (")[0]: c for c in read(DATA, "cities.csv")}
    plan = read(RES, plan_file)

    fig, ax = plt.subplots(figsize=(5.2, 4.0))
    for row in plan:
        if row["hub"] == "demand":
            continue
        hub = hubs[row["hub"]]
        key = "King Abdulaziz Port" if row["hub"] == "Dammam" else \
              "King Abdullah Port" if row["hub"] == "KAEC" else hub["hub"]
        hx, hy = float(ports[key]["lon"]), float(ports[key]["lat"])
        color = HUB_COLORS[row["hub"]]
        for city, c in cities.items():
            flow = float(row.get(city, 0) or 0)
            if flow > 0:
                ax.plot([hx, float(c["lon"])], [hy, float(c["lat"])],
                        color=color, alpha=0.75, solid_capstyle="round",
                        linewidth=0.6 + 5.5 * flow / 23528, zorder=1)
        ax.scatter(hx, hy, marker="s", s=55, color=color, zorder=3,
                   edgecolor="white", linewidth=0.8,
                   label=f"{row['hub']} port ({int(row['supply']):,})")
    for city in plan[0]:
        if city in cities:
            c = cities[city]
            x, y = float(c["lon"]), float(c["lat"])
            ax.scatter(x, y, s=16, color="#222222", zorder=4)
            dx, dy = LABEL_SHIFT.get(city, (0.25, 0.25))
            ax.text(x + dx, y + dy, city, fontsize=7.5, color="#222222")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_aspect(1.1)
    ax.margins(0.12)
    ax.set_xlim(35, 53.5)
    ax.legend(title="TEU per week", fontsize=7, title_fontsize=7,
              frameon=False, loc="center right",
              bbox_to_anchor=(1.0, 0.3))
    fig.savefig(os.path.join(FIG, out_name))
    plt.close(fig)


def fig_gap():
    """Gap to the optimum for each approximate method and scenario."""
    rows = read(RES, "results.csv")
    scenarios = list(dict.fromkeys(r["scenario"] for r in rows))
    methods = [("North-West Corner", PALE_GREY), ("VAM", SKY),
               ("Least Cost", BLUE), ("Simulated annealing", DARK)]
    fig, ax = plt.subplots(figsize=(5.2, 2.7))
    width = 0.2
    for k, (method, color) in enumerate(methods):
        gaps = [float(r["gap_pct"]) for r in rows if r["method"] == method]
        xs = [i + (k - 1.5) * width for i in range(len(scenarios))]
        shown = [max(g, 0.001) for g in gaps]          # log axis needs > 0
        ax.bar(xs, shown, width * 0.92, color=color, label=method)
        for x, g, s in zip(xs, gaps, shown):
            label = "0" if g < 0.0005 else f"{g:.0f}" if g >= 10 \
                else f"{g:.1f}" if g >= 1 else f"{g:.2f}" if g >= 0.01 \
                else f"{g:.3f}"
            ax.text(x, s * 1.25, label, ha="center", fontsize=6.3)
    ax.set_yscale("log")
    ax.set_ylim(0.001, 900)
    ax.set_ylabel("Cost above optimum (%)")
    ax.set_xticks(range(len(scenarios)))
    ax.set_xticklabels([s.replace(" (", "\n(") for s in scenarios])
    ax.legend(fontsize=6.8, frameon=False, ncol=4, loc="upper center",
              bbox_to_anchor=(0.5, 1.17), columnspacing=1.0,
              handlelength=1.2)
    fig.savefig(os.path.join(FIG, "fig_gap.png"))
    plt.close(fig)


def fig_sa_budget():
    """How the SA result depends on the number of iterations."""
    rows = read(RES, "sa_budget.csv")
    iters = [int(r["iters"]) for r in rows]
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    ax.plot(iters, [float(r["gap_worst"]) for r in rows], "o--",
            color=SKY, label="Worst of 30 runs", markersize=4)
    ax.plot(iters, [float(r["gap_mean"]) for r in rows], "o-",
            color=DARK, label="Mean of 30 runs", markersize=4)
    for r in rows:
        ax.annotate(f"{float(r['gap_mean']):.2f}",
                    (int(r["iters"]), float(r["gap_mean"])),
                    textcoords="offset points", fontsize=7,
                    xytext=(9, 9) if r["iters"] == "3000" else (0, 8),
                    ha="left" if r["iters"] == "3000" else "center",
                    color=DARK)
    ax.set_xscale("log")
    ax.set_xlabel("Simulated annealing iterations")
    ax.set_ylabel("Cost above optimum (%)")
    ax.legend(fontsize=7.5, frameon=False)
    fig.savefig(os.path.join(FIG, "fig_sa_budget.png"))
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    fig_map("plan_base.csv", "fig_map_base.png")
    fig_gap()
    fig_sa_budget()
    print("Saved figures to", FIG)
