"""
CEAI 322 course project - figures.

Reads the tables written by experiments.py and draws the figures used in
the report and the slides.  Run:  python figures.py
"""

import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.patheffects import withStroke
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")

NAVY, TEAL, ORANGE = "#1f4e79", "#2a9d8f", "#e07a3f"
SEA = "#e6eff5"
HUB_COLORS = {"Dammam": NAVY, "Jeddah": TEAL, "Jubail": ORANGE,
              "KAEC": "#8e5ea2"}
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
    """Plain version of the map, used on slide 6."""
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


# label position of each city on the report map: dx, dy (degrees), alignment
CITY_LABELS = {"Jeddah": (-0.4, -0.15, "right"), "Makkah": (0.0, -0.75, "center"),
               "Taif": (0.35, 0.1, "left"), "Dammam": (0.45, -0.15, "left"),
               "Hofuf": (0.05, -0.65, "left"), "Riyadh": (-0.35, -0.5, "right"),
               "Madinah": (-0.35, 0.35, "right"), "Tabuk": (0.0, 0.6, "center"),
               "Buraydah": (-0.35, 0.05, "right"),
               "Khamis Mushait": (0.4, -0.25, "left")}
MAP_BOX = (30.9, 60.0, 14.6, 32.5)              # west, east, south, north


def draw_basemap(ax):
    """Sea, countries and light relief (Natural Earth, public domain)."""
    base = os.path.join(DATA, "basemap")
    shade = Image.open(os.path.join(base, "relief.png"))
    shade = shade.resize((shade.width * 3, shade.height * 3), Image.BICUBIC)
    shade = np.asarray(shade, float) / 255
    with open(os.path.join(base, "borders.json"), encoding="utf-8") as f:
        countries = json.load(f)
    ax.set_facecolor(SEA)
    for name, rings in countries.items():
        saudi = name == "Saudi Arabia"
        path = Path.make_compound_path(*[Path(r, closed=True) for r in rings])
        ax.add_patch(PathPatch(path, fc="white" if saudi else "#f7f8f9",
                               ec="#d5dbe0", lw=0.4, zorder=0.1))
        if saudi:
            light = 1 + 0.35 * (shade - np.median(shade))
            img = ax.imshow(np.clip(light, 0, 1), extent=MAP_BOX, cmap="gray",
                            vmin=0, vmax=1, zorder=0.2, aspect="auto",
                            interpolation="bilinear")
            img.set_clip_path(path, ax.transData)
            ax.add_patch(PathPatch(path, fc="none", ec="#8fa3b3", lw=0.6,
                                   zorder=0.4))
    for name, x, y, size in [("Red Sea", 38.7, 19.3, 5),
                             ("Arabian Gulf", 53.85, 25.1, 4.4)]:
        ax.text(x, y, name, fontsize=size, color="#8aa9bf", style="italic",
                ha="center", va="center", zorder=0.6)
    # scale bar, 500 km at latitude 15.5
    half = 250 / (111.32 * np.cos(np.radians(15.5)))
    x0, y0 = MAP_BOX[0] + 0.9, 15.4
    for i, (fill, text) in enumerate([("#777777", "0"), ("white", "250"),
                                      (None, "500 km")]):
        if fill:
            ax.add_patch(Rectangle((x0 + i * half, y0), half, 0.16, fc=fill,
                                   ec="#777777", lw=0.35, zorder=6))
        ax.text(x0 + i * half, y0 + 0.4, text, fontsize=4.2, ha="center",
                va="bottom", color="#777777", zorder=6)


def fig_report_map(plan_file, out_name):
    """Figure 1 of the report: the optimal weekly flows on a real map."""
    hubs = {h["short"]: h for h in read(DATA, "hubs.csv")}
    ports = {p["hub"]: p for p in read(DATA, "ports_raw.csv")}
    cities = {c["city"].split(" (")[0]: c for c in read(DATA, "cities.csv")}
    plan = read(RES, plan_file)

    fig, ax = plt.subplots(figsize=(3.42, 2.3))     # one report column wide
    fig.subplots_adjust(0.075, 0.07, 0.995, 0.99)
    draw_basemap(ax)

    flows = []
    for row in plan:
        if row["hub"] == "demand":
            continue
        key = "King Abdulaziz Port" if row["hub"] == "Dammam" else \
              "King Abdullah Port" if row["hub"] == "KAEC" else \
              hubs[row["hub"]]["hub"]
        hx, hy = float(ports[key]["lon"]), float(ports[key]["lat"])
        color = HUB_COLORS[row["hub"]]
        for city, c in cities.items():
            flow = float(row.get(city, 0) or 0)
            if flow > 0:
                flows.append((flow, [hx, float(c["lon"])],
                              [hy, float(c["lat"])], color))
        ax.scatter(hx, hy, marker="s", s=24, color=color, zorder=5,
                   edgecolor="white", linewidth=0.6,
                   label=f"{row['hub']} port ({int(row['supply']):,})")
    flows.sort(key=lambda f: -f[0])                 # small flows on top
    for k, (flow, xs, ys, color) in enumerate(flows):
        ax.plot(xs, ys, color=color, alpha=0.9, solid_capstyle="round",
                linewidth=0.6 + 4.2 * flow / 23528, zorder=2 + k * 0.01)
    for city, (dx, dy, align) in CITY_LABELS.items():
        x, y = float(cities[city]["lon"]), float(cities[city]["lat"])
        ax.scatter(x, y, s=8, color="#222222", zorder=6, edgecolor="white",
                   linewidth=0.3)
        glow = SEA if city in ("Jeddah", "Dammam") else "white"
        ax.text(x + dx, y + dy, city, fontsize=6, color="#111111", ha=align,
                va="center", zorder=7,
                path_effects=[withStroke(linewidth=1.2, foreground=glow)])

    ax.set_xlim(MAP_BOX[:2])
    ax.set_ylim(MAP_BOX[2:])
    ax.set_xticks([35, 40, 45, 50, 55], [f"{v}°E" for v in range(35, 56, 5)])
    ax.set_yticks([20, 25, 30], ["20°N", "25°N", "30°N"])
    ax.tick_params(labelsize=4.8, length=1.6, width=0.4, pad=1.2,
                   color="#b5b5b5", labelcolor="#777777")
    ax.spines[:].set(visible=True, linewidth=0.5, color="#b5b5b5")
    legend = ax.legend(title="TEU per week", fontsize=4.4, title_fontsize=4.6,
                       loc="lower right", frameon=False, borderpad=0.2,
                       borderaxespad=0.5, labelspacing=0.25, handletextpad=0.1,
                       markerscale=0.62, alignment="left",
                       labelcolor="#333333")
    legend.get_title().set_color("#333333")
    fig.savefig(os.path.join(FIG, out_name), dpi=400)
    plt.close(fig)


def fig_gap():
    """Gap to the optimum for each approximate method and case."""
    rows = read(RES, "results.csv")
    cases = list(dict.fromkeys(r["case"] for r in rows))
    methods = [("VAM", ORANGE), ("Least Cost", TEAL),
               ("Simulated annealing", NAVY)]
    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    width = 0.25
    for k, (method, color) in enumerate(methods):
        gaps = [float(r["gap_pct"]) for r in rows if r["method"] == method]
        xs = [i + (k - 1) * width for i in range(len(cases))]
        ax.bar(xs, gaps, width * 0.9, color=color, label=method)
        for x, g in zip(xs, gaps):
            label = "0" if g < 0.0005 else f"{g:.2f}" if g >= 0.01 \
                else f"{g:.3f}"
            ax.text(x, g + 0.12, label, ha="center", fontsize=7)
    ax.set_ylim(0, 7.2)
    ax.set_ylabel("Cost above optimum (%)")
    ax.set_xticks(range(len(cases)))
    ax.set_xticklabels([c.replace(" (", "\n(") for c in cases])
    ax.legend(fontsize=7.5, frameon=False, ncol=3, loc="upper center",
              bbox_to_anchor=(0.5, 1.2), columnspacing=1.2,
              handlelength=1.2)
    fig.savefig(os.path.join(FIG, "fig_gap.png"))
    plt.close(fig)


def fig_sa_budget():
    """How the SA result depends on the number of iterations."""
    rows = read(RES, "sa_budget.csv")
    iters = [int(r["iters"]) for r in rows]
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    ax.plot(iters, [float(r["gap_worst"]) for r in rows], "o--",
            color=ORANGE, label="Worst of 30 runs", markersize=4)
    ax.plot(iters, [float(r["gap_mean"]) for r in rows], "o-",
            color=NAVY, label="Mean of 30 runs", markersize=4)
    for r in rows:
        ax.annotate(f"{float(r['gap_mean']):.2f}",
                    (int(r["iters"]), float(r["gap_mean"])),
                    textcoords="offset points", fontsize=7,
                    xytext=(9, 9) if r["iters"] == "3000" else (0, 8),
                    ha="left" if r["iters"] == "3000" else "center",
                    color=NAVY)
    ax.set_xscale("log")
    ax.set_xlabel("Simulated annealing iterations")
    ax.set_ylabel("Cost above optimum (%)")
    ax.legend(fontsize=7.5, frameon=False)
    fig.savefig(os.path.join(FIG, "fig_sa_budget.png"))
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    fig_report_map("plan_base.csv", "fig_map_base.png")
    fig_gap()
    fig_sa_budget()
    print("Saved figures to", FIG)
