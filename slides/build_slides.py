"""
CEAI 322 course project - builds the 9-slide presentation.

Run from the project folder:  python slides/build_slides.py
Needs python-pptx, Pillow, Matplotlib and the Poppins font.

Design: white slides, University of Jeddah logo and blues, large type,
thin divider lines, and photos cut into slanted panels that echo the
three sails of the logo.
"""

import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PHOTOS = os.path.join(HERE, "photos")
ASSETS = os.path.join(HERE, "assets")
DATA = os.path.join(ROOT, "data")
RES = os.path.join(ROOT, "results")
OUT = os.path.join(ROOT, "CEAI322_Project_Slides.pptx")
os.makedirs(ASSETS, exist_ok=True)

# University of Jeddah logo colours, plus two helpers
DARK_HEX, SKY_HEX, BLUE_HEX, GREY_HEX = "#074D67", "#84CEEB", "#1B93C7", "#5F7280"
DARK = RGBColor(0x07, 0x4D, 0x67)      # logo dark blue: titles
SKY = RGBColor(0x84, 0xCE, 0xEB)       # logo light blue: shapes
BLUE = RGBColor(0x1B, 0x93, 0xC7)      # readable mid blue: key phrases
GREY = RGBColor(0x5F, 0x72, 0x80)      # body text
PALE = RGBColor(0xEC, 0xF7, 0xFC)      # soft panels
LINE = RGBColor(0xD3, 0xE4, 0xEC)      # divider lines
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

# Only the regular and bold styles of Poppins are used, so that the fonts
# embedded in the file are enough on a computer without Poppins.
BODY, BOLD = "Poppins", "Poppins Bold"
HEAD = BOLD
plt.rcParams.update({
    "font.family": "Poppins", "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#9FB4BF", "axes.labelcolor": GREY_HEX,
    "xtick.color": GREY_HEX, "ytick.color": GREY_HEX,
    "savefig.dpi": 260, "savefig.bbox": "tight",
})

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
LEFT, RIGHT = 0.9, 12.45            # content margins in inches


# --------------------------------------------------------------------------
# Pictures
# --------------------------------------------------------------------------

def make_logo():
    """Crop the white border off the University of Jeddah logo."""
    out = os.path.join(ASSETS, "uj_logo.png")
    im = Image.open(os.path.join(HERE, "uj_logo.jpg")).convert("RGB")
    diff = ImageChops.difference(im, Image.new("RGB", im.size, "white"))
    box_ = diff.convert("L").point(lambda v: 255 if v > 18 else 0).getbbox()
    im.crop(box_).save(out)
    return out


def cover(photo, w, h, focus=(0.5, 0.5)):
    """Resize and crop a photo so it fills w x h pixels."""
    im = Image.open(os.path.join(PHOTOS, photo)).convert("RGB")
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale) + 1, round(im.height * scale) + 1))
    x = round((im.width - w) * focus[0])
    y = round((im.height - h) * focus[1])
    return im.crop((x, y, x + w, y + h))


def sail_mask(w, h, shift, radius=26):
    """A slanted panel with soft corners, leaning like the logo's sails.
    `shift` is how far the top edge sits to the right of the bottom edge."""
    pad = radius * 2
    mask = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(mask).polygon(
        [(pad + shift, pad), (pad + w, pad), (pad + w - shift, pad + h),
         (pad, pad + h)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius))
    mask = mask.point(lambda v: 255 if v > 127 else 0)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    return mask.crop((pad, pad, pad + w, pad + h))


def sail(photo, name, w, h, focus=(0.5, 0.5), lean=0.2):
    """One photo cut into a slanted panel. Returns the PNG path."""
    out = os.path.join(ASSETS, name)
    im = cover(photo, w, h, focus).convert("RGBA")
    im.putalpha(sail_mask(w, h, round(lean * h)))
    im.save(out)
    return out


def three_sails(photos, name, w=1500, h=1380, lean=0.2):
    """Three rising panels, like the three sails of the logo."""
    out = os.path.join(ASSETS, name)
    canvas = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    heights = [0.56, 0.78, 1.0]
    step = round(w * 0.25)
    base_w = round(w * 0.23)                 # width of each panel's base
    for k, ((photo, focus), frac) in enumerate(zip(photos, heights)):
        ph = round(h * frac)
        shift = round(lean * ph)             # same angle for all three
        pw = base_w + shift
        im = cover(photo, pw, ph, focus).convert("RGBA")
        im.putalpha(sail_mask(pw, ph, shift))
        canvas.alpha_composite(im, (k * step, h - ph))
    canvas.save(out)
    return out


# --------------------------------------------------------------------------
# Charts (small, in the logo colours)
# --------------------------------------------------------------------------

def read(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def chart_map():
    """Ports, cities and the optimal weekly flows (no axes)."""
    out = os.path.join(ASSETS, "chart_map.png")
    colors = {"Dammam": DARK_HEX, "Jeddah": BLUE_HEX, "Jubail": SKY_HEX,
              "KAEC": "#9AAEB9"}
    ports = {p["hub"]: p for p in read(DATA, "ports_raw.csv")}
    port_key = {"Dammam": "King Abdulaziz Port",
                "Jeddah": "Jeddah Islamic Port",
                "Jubail": "Jubail Commercial Port",
                "KAEC": "King Abdullah Port"}
    cities = {c["city"].split(" (")[0]: c for c in read(DATA, "cities.csv")}
    shift = {"Jeddah": (-0.3, -1.05, "right"), "Makkah": (0.25, -1.0, "left"),
             "Taif": (0.45, -0.1, "left"), "Dammam": (0.5, -0.45, "left"),
             "Hofuf": (0.4, -0.75, "left"), "Riyadh": (-0.4, -1.0, "right"),
             "Khamis Mushait": (0.5, -0.2, "left"),
             "Buraydah": (-0.3, 0.4, "right"), "Madinah": (-0.45, 0.1, "right"),
             "Tabuk": (0.1, 0.45, "left")}
    plan = read(RES, "plan_base.csv")

    fig, ax = plt.subplots(figsize=(6.0, 4.6))
    for row in plan:
        if row["hub"] == "demand":
            continue
        p = ports[port_key[row["hub"]]]
        hx, hy = float(p["lon"]), float(p["lat"])
        for city, c in cities.items():
            flow = float(row.get(city, 0) or 0)
            if flow > 0:
                ax.plot([hx, float(c["lon"])], [hy, float(c["lat"])],
                        color=colors[row["hub"]], alpha=0.9,
                        solid_capstyle="round", zorder=1,
                        linewidth=1.0 + 9 * flow / 23528)
        ax.scatter(hx, hy, marker="s", s=120, color=colors[row["hub"]],
                   edgecolor="white", linewidth=1.4, zorder=3,
                   label=f"{row['hub']} port")
    for city in plan[0]:
        if city in cities:
            x, y = float(cities[city]["lon"]), float(cities[city]["lat"])
            ax.scatter(x, y, s=34, color="white", edgecolor=DARK_HEX,
                       linewidth=1.5, zorder=4)
            dx, dy, ha = shift.get(city, (0.35, 0.3, "left"))
            ax.text(x + dx, y + dy, city, fontsize=10.5, color=DARK_HEX,
                    ha=ha)
    ax.set_aspect(1.1)
    ax.set_xlim(35.0, 54.2)
    ax.set_ylim(15.6, 29.6)
    ax.axis("off")
    ax.legend(fontsize=9.5, frameon=False, loc="lower center", ncol=4,
              labelcolor=GREY_HEX, columnspacing=1.2, handletextpad=0.3)
    fig.savefig(out, transparent=True)
    plt.close(fig)
    return out


def chart_gap():
    """Cost above the best plan, case with 20 cities."""
    out = os.path.join(ASSETS, "chart_gap.png")
    gaps = {r["method"]: float(r["gap_pct"])
            for r in read(RES, "results.csv")
            if r["scenario"].startswith("Large")}
    order = [("North-West Corner", "#B9CBD4"), ("VAM", SKY_HEX),
             ("Least Cost", BLUE_HEX), ("Simulated annealing", DARK_HEX)]
    fig, ax = plt.subplots(figsize=(5.2, 2.9))
    for y, (method, color) in zip(range(3, -1, -1), order):
        gap = gaps[method]
        ax.barh(y, gap, color=color, height=0.58, left=0.001)
        label = f"{gap:.0f}%" if gap >= 10 else f"{gap:.1f}%" if gap >= 1 \
            else f"{gap:.2f}%" if gap >= 0.01 else f"{gap:.3f}%"
        ax.text(gap * 1.35, y, label, va="center", fontsize=11.5,
                color=DARK_HEX, fontweight="semibold")
    ax.set_yticks(range(3, -1, -1))
    ax.set_yticklabels([m for m, _ in order], fontsize=11, color=DARK_HEX)
    ax.set_xscale("log")
    ax.set_xlim(0.001, 4000)
    ax.set_xticks([0.001, 0.01, 0.1, 1, 10, 100])
    ax.set_xticklabels(["0.001", "0.01", "0.1", "1", "10", "100"],
                       fontsize=9)
    ax.minorticks_off()
    ax.set_xlabel("Cost above the best plan (%, log scale)", fontsize=9.5)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.savefig(out, transparent=True)
    plt.close(fig)
    return out


def chart_sa():
    """Simulated annealing: gap against the number of iterations."""
    out = os.path.join(ASSETS, "chart_sa.png")
    budget = read(RES, "sa_budget.csv")
    iters = [int(r["iters"]) for r in budget]
    worst = [float(r["gap_worst"]) for r in budget]
    mean = [float(r["gap_mean"]) for r in budget]
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    ax.fill_between(iters, mean, worst, color=SKY_HEX, alpha=0.28,
                    linewidth=0)
    ax.plot(iters, worst, "o-", color=SKY_HEX, markersize=6, linewidth=2,
            label="Worst of 30 runs")
    ax.plot(iters, mean, "o-", color=DARK_HEX, markersize=6, linewidth=2.4,
            label="Mean of 30 runs")
    ax.set_xscale("log")
    ax.set_xticks(iters)
    ax.set_xticklabels(["1,000", "3,000", "10,000", "30,000", "100,000"],
                       fontsize=9)
    ax.minorticks_off()
    ax.set_xlabel("Steps (iterations)", fontsize=9.5)
    ax.set_ylabel("Cost above the best plan (%)", fontsize=9.5)
    ax.legend(fontsize=9.5, frameon=False, labelcolor=GREY_HEX)
    fig.savefig(out, transparent=True)
    plt.close(fig)
    return out


def formula_image():
    """The model, rendered with Matplotlib's math text."""
    out = os.path.join(ASSETS, "formula.png")
    fig = plt.figure(figsize=(6.2, 3.8))
    lines = [
        (0.86, r"$\min \; Z \;=\; \sum_{i=1}^{m}\;\sum_{j=1}^{n}\; c_{ij}\,x_{ij}$"),
        (0.60, r"$\sum_{j=1}^{n}\; x_{ij} \;\leq\; s_i \qquad \mathrm{each\ port}\ i$"),
        (0.34, r"$\sum_{i=1}^{m}\; x_{ij} \;\geq\; d_j \qquad \mathrm{each\ city}\ j$"),
        (0.10, r"$x_{ij} \;\geq\; 0 \qquad \mathrm{every}\ i,\ j$"),
    ]
    for y, tex in lines:
        fig.text(0.02, y, tex, fontsize=21, color=DARK_HEX, va="center",
                 math_fontfamily="cm")
    fig.savefig(out, transparent=True, pad_inches=0.15)
    plt.close(fig)
    return out


# --------------------------------------------------------------------------
# Slide helpers
# --------------------------------------------------------------------------

def text(slide, x, y, w, h, content, size=16, color=GREY, font=BODY,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0, after=0):
    """Add a text box. `content` is a string or a list of paragraphs;
    a paragraph is a string or a list of (text, options) runs."""
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w),
                                     Inches(h))
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    paragraphs = content if isinstance(content, list) else [content]
    for k, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(after)
        runs = para if isinstance(para, list) else [(para, {})]
        for run_text, opt in runs:
            r = p.add_run()
            r.text = run_text
            name = opt.get("font", font)
            r.font.name = "Poppins" if name == BOLD else name
            r.font.bold = (name == BOLD)
            r.font.size = Pt(opt.get("size", size))
            r.font.color.rgb = opt.get("color", color)
    return shape


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w),
                               Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def divider(slide, y, x=LEFT, w=RIGHT - LEFT, color=LINE, weight=0.014):
    return rect(slide, x, y, w, weight, color)


def picture(slide, path, x, y, w=None, h=None):
    return slide.shapes.add_picture(
        path, Inches(x), Inches(y),
        width=None if w is None else Inches(w),
        height=None if h is None else Inches(h))


def new_slide(notes, logo_h=0.95, label=False):
    slide = prs.slides.add_slide(BLANK)
    picture(slide, LOGO, 0.62, 0.36, h=logo_h)
    if label:
        text(slide, 7.4, 0.58, RIGHT - 7.4, 0.3,
             "CEAI 322  ·  Course Project  ·  Fall 2026", size=11,
             align=PP_ALIGN.RIGHT)
    text(slide, LEFT, 6.86, 1.0, 0.3, f"{len(prs.slides):02d}", size=11)
    slide.notes_slide.notes_text_frame.text = notes
    return slide


def title(slide, parts, y=1.62, size=30):
    """Slide title; `parts` is a list of (text, colour) on one line."""
    text(slide, LEFT, y, RIGHT - LEFT, 0.7,
         [[(t, {"color": c}) for t, c in parts]], size=size, font=HEAD)


def rows(slide, items, y, x=LEFT, w=RIGHT - LEFT, label_w=2.6, row_h=0.95,
         label_size=20, body_size=15):
    """Label on the left, text on the right, thin lines between rows."""
    for k, (label, body, small) in enumerate(items):
        top = y + k * row_h
        if k:
            divider(slide, top, x, w)
        text(slide, x, top, label_w, row_h,
             label if isinstance(label, str) else [label], size=label_size,
             color=BLUE, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
        body_paras = [[(body, {"color": DARK})]]
        if small:
            body_paras.append([(small, {"size": 11.5})])
        text(slide, x + label_w, top, w - label_w, row_h, body_paras,
             size=body_size, anchor=MSO_ANCHOR.MIDDLE, after=2)


LOGO = make_logo()

# --------------------------------------------------------------------------
# 1  Title and team
# --------------------------------------------------------------------------

s = new_slide(
    "Introduce the team and who presents which part. Khalid: problem and "
    "data. Ali: model and exact method. Muhannad: approximate methods and "
    "experiments. Osama: results and conclusion.", logo_h=1.2, label=True)
picture(s, three_sails([("container_yard.jpg", (0.75, 0.5)),
                        ("truck_a.jpg", (0.62, 0.5)),
                        ("blue_ship.jpg", (0.22, 0.6))], "title_sails.png"),
        8.2, 1.05, h=4.05)
text(s, LEFT, 2.05, 7.2, 0.4, "Operations Research and Optimization",
     size=16, color=BLUE, font=HEAD)
text(s, LEFT, 2.5, 7.4, 1.7, [
    [("Trucking containers from", {"color": DARK})],
    [("Saudi ports to cities", {"color": BLUE})],
], size=35, font=BOLD, spacing=1.08)
text(s, LEFT, 4.2, 6.8, 0.8,
     "One transportation problem, solved exactly and approximately",
     size=16, spacing=1.15)
divider(s, 5.45)
team = [("Khalid AlAmoudi", "2445931", "Problem and data"),
        ("Ali Karzon", "2445963", "Model and exact method"),
        ("Muhannad AlGhazali", "2445944",
         "Approximate methods and experiments"),
        ("Osama AlSaadi", "2445965", "Results and conclusion")]
for k, (name, sid, part) in enumerate(team):
    x = LEFT + k * 2.92
    text(s, x, 5.65, 2.75, 1.1, [
        [(name, {"color": DARK, "font": HEAD, "size": 15})],
        [(sid, {"size": 11.5})],
        [(part, {"color": BLUE, "size": 11.5})],
    ], after=2)

# --------------------------------------------------------------------------
# 2  The problem
# --------------------------------------------------------------------------

s = new_slide(
    "Saudi Arabia imported 3.33 million containers by sea in 2025. Dammam "
    "received 58% and Jeddah 37%. Riyadh, the largest city, has no sea "
    "port: 431 km from Dammam port, 947 km from Jeddah port. A wrong "
    "assignment sends trucks across the country. We look for the plan "
    "with the lowest weekly trucking cost. Source: GASTAT Maritime "
    "Transport Statistics 2025; road distances from OpenStreetMap.")
picture(s, sail("truck_a.jpg", "sail_truck.png", 900, 1000, (0.6, 0.5)),
        9.15, 1.25, h=3.75)
title(s, [("The problem", DARK)])
text(s, LEFT, 2.45, 8.2, 1.5, [
    [("Containers arrive at the coast.", {"color": DARK})],
    [("People live across the country.", {"color": BLUE})],
], size=29, font=BOLD, spacing=1.12)
text(s, LEFT, 4.05, 7.6, 0.8,
     "Which port should serve which city, so that one week of trucking "
     "costs the least?", size=16, spacing=1.15)
divider(s, 5.3)
stats = [("3.33 M", "import containers arrived by sea in 2025"),
         ("95%", "came through two ports: Dammam and Jeddah"),
         ("431 km", "from the nearest port to Riyadh, the largest city")]
for k, (big, small) in enumerate(stats):
    x = LEFT + k * 3.9
    text(s, x, 5.5, 3.6, 0.6, big, size=27, color=DARK, font=BOLD)
    text(s, x, 6.1, 3.5, 0.6, small, size=12)

# --------------------------------------------------------------------------
# 3  Data
# --------------------------------------------------------------------------

s = new_slide(
    "Supply: import containers per port from GASTAT 2025, divided by 52 "
    "weeks. Demand: 2022 census population; each city gets its population "
    "share of the weekly supply (our assumption). Distance: real driving "
    "km from the OSRM router. Price: no official tariff exists, so we used "
    "a forwarder's example of 3,000 to 5,000 SAR for Jeddah to Riyadh, "
    "950 km, which gives 4.2 SAR per container-km. The price multiplies "
    "every route equally, so it changes the total cost but not the plan.")
picture(s, sail("container_yard.jpg", "sail_yard.png", 800, 1150,
                (0.78, 0.5)), 9.5, 1.55, h=4.75)
title(s, [("Real data ", DARK), ("behind the model", BLUE)])
rows(s, [
    ("Supply", "4 ports, 63,927 containers a week",
     "GASTAT Maritime Transport Statistics 2025"),
    ("Demand", "10 largest cities, by share of population",
     "Census 2022  ·  the share rule is our assumption"),
    ("Distance", "Real driving km from each port to each city",
     "OpenStreetMap road router"),
    ("Price", "4.2 SAR per container per km",
     "Freight forwarder example, Jeddah to Riyadh  ·  our assumption"),
], y=2.55, w=8.25, label_w=2.3, row_h=0.98)

# --------------------------------------------------------------------------
# 4  Model
# --------------------------------------------------------------------------

s = new_slide(
    "x_ij is the number of containers trucked from port i to city j in the "
    "week. We minimize total cost. Each port ships no more than it has, "
    "each city gets at least its need. Supply equals demand (63,927), so "
    "the constraints are equalities: standard form, no dummy needed. Base "
    "case: 4 ports x 10 cities = 40 variables, 14 constraints, at most 13 "
    "routes used (m + n - 1).")
title(s, [("The model", DARK)])
rect(s, LEFT, 2.5, 5.9, 3.95, PALE, MSO_SHAPE.ROUNDED_RECTANGLE
     ).adjustments[0] = 0.06
picture(s, formula_image(), LEFT + 0.35, 2.68, h=3.6)
rows(s, [
    ([("x", {}), (" ij", {"size": 12})],
     "containers from port i to city j", None),
    ([("c", {}), (" ij", {"size": 12})],
     "cost per container: 4.2 SAR × km", None),
    ([("s", {}), (" i", {"size": 12})], "weekly supply of port i", None),
    ([("d", {}), (" j", {"size": 12})], "weekly need of city j", None),
], y=2.5, x=7.4, w=RIGHT - 7.4, label_w=0.85, row_h=0.7, label_size=22)
text(s, 7.4, 5.5, RIGHT - 7.4, 0.95, [
    [("Balanced: ", {"color": BLUE, "font": HEAD}),
     ("supply = demand = 63,927", {"color": DARK})],
    [("40 variables  ·  14 constraints", {})],
], size=15, after=4)

# --------------------------------------------------------------------------
# 5  Methods
# --------------------------------------------------------------------------

s = new_slide(
    "Exact: linear programming with the HiGHS dual simplex solver in "
    "SciPy; it returns the proven optimum. Approximate: the three starting "
    "rules from the course build a plan in one pass. Simulated annealing "
    "starts from North-West Corner and repeats a random move: pick two "
    "ports and two cities, move q containers around the square. Row and "
    "column totals stay the same, so the plan is always feasible. Worse "
    "moves are accepted with probability exp(-increase / T) and T cools "
    "down. 50,000 iterations, 30 runs with different seeds.")
title(s, [("One exact method, ", DARK), ("four approximate", BLUE)])
columns = [
    (DARK, "Exact", "Linear programming",
     ["Simplex method (HiGHS in SciPy)", "Walks from corner to corner",
      "Returns the proven best plan", "About 1.5 ms"]),
    (BLUE, "Starting rules", "From our course",
     ["North-West Corner", "Least Cost", "Vogel (VAM)",
      "One pass each, under 1 ms"]),
    (SKY, "Random search", "Simulated annealing",
     ["Starts from North-West Corner", "Swaps q containers on a square",
      "50,000 steps, 30 runs"]),
]
for k, (color, head, sub, lines) in enumerate(columns):
    x = LEFT + k * 3.95
    rect(s, x, 2.55, 3.55, 0.03, color)
    text(s, x, 2.75, 3.55, 0.5, head, size=22, font=BOLD,
         color=DARK if color == SKY else color)
    text(s, x, 3.3, 3.55, 0.4, sub, size=15, color=DARK, font=HEAD)
    text(s, x, 3.85, 3.55, 1.9, lines, size=14, after=7)
# the 2 x 2 move of simulated annealing
gx, gy, cw, ch = LEFT + 2 * 3.95 + 0.75, 5.55, 0.85, 0.42
for c, label in enumerate(["city j", "city l"]):
    text(s, gx + c * cw, gy - 0.27, cw, 0.25, label, size=9.5,
         align=PP_ALIGN.CENTER)
for r, label in enumerate(["port i", "port k"]):
    text(s, gx - 0.75, gy + r * ch, 0.65, ch, label, size=9.5,
         align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
for r, row in enumerate([["+ q", "− q"], ["− q", "+ q"]]):
    for c, value in enumerate(row):
        plus = value.startswith("+")
        cell = rect(s, gx + c * cw + 0.03, gy + r * ch + 0.03, cw - 0.06,
                    ch - 0.06, DARK if plus else PALE,
                    MSO_SHAPE.ROUNDED_RECTANGLE)
        cell.adjustments[0] = 0.25
        text(s, gx + c * cw, gy + r * ch, cw, ch, value, size=13, font=HEAD,
             color=WHITE if plus else DARK, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)

# --------------------------------------------------------------------------
# 6  Optimal plan
# --------------------------------------------------------------------------

s = new_slide(
    "The optimal plan costs 95.83 million SAR per week and uses 13 routes. "
    "Dammam to Riyadh alone is 44% of the cost. The western cities need "
    "27,432 containers but the two western ports hold only 24,949, so "
    "Dammam sends 2,483 to Madinah over 1,243 km. In a Hajj week Makkah's "
    "need rises from 8,106 to 12,664 and the optimal cost rises by 7.2%. "
    "On the map, line width follows the number of containers.")
picture(s, chart_map(), 6.95, 1.8, h=4.35)
title(s, [("The best weekly plan", DARK)])
text(s, LEFT, 2.4, 6.3, 1.2, [
    [("95.83 million SAR", {"color": BLUE, "font": BOLD,
                            "size": 33})],
    [("for 63,927 containers, about 1,499 SAR each", {"size": 14})],
], after=2)
rows(s, [
    ("44%", "of the cost is one route: Dammam to Riyadh", None),
    ("2,483", "containers go from Dammam to Madinah, 1,243 km",
     "The western ports hold less than the west needs"),
    ("+7.2%", "cost in a Hajj week", "Makkah needs 56% more containers"),
], y=3.85, w=6.1, label_w=1.75, row_h=0.88, label_size=22, body_size=14)

# --------------------------------------------------------------------------
# 7  Comparison
# --------------------------------------------------------------------------

s = new_slide(
    "North-West Corner ignores costs: 66% to 149% above the best plan. "
    "VAM: up to 6.1% above. Least Cost matched the best plan with 5 and 10 "
    "cities and was 0.63% above with 20 cities, so it beat VAM on this "
    "data. Simulated annealing reached the best plan in all 30 runs with 5 "
    "and 10 cities; with 20 cities its mean gap was 0.004%. Time on the "
    "20-city case: rules under 1 ms, exact solver 1.5 ms, simulated "
    "annealing about 150 ms. The chart uses a log scale.")
title(s, [("How far from ", DARK), ("the best plan?", BLUE)])
rows(s, [
    ("66 – 149%", "North-West Corner",
     "It never looks at the costs"),
    ("0 – 6.1%", "Vogel (VAM)", "Across our four cases"),
    ("0 – 0.63%", "Least Cost", "Best quick rule in 3 of our 4 cases"),
    ("0 – 0.004%", "Simulated annealing", "Mean of 30 runs, 100× slower "
     "than exact"),
], y=2.5, w=6.3, label_w=2.75, row_h=0.9, label_size=22, body_size=15)
text(s, 7.75, 2.5, 4.7, 0.35, "Case with 20 cities", size=13, color=DARK,
     font=HEAD)
picture(s, chart_gap(), 7.6, 2.95, w=4.85)

# --------------------------------------------------------------------------
# 8  Stability of simulated annealing
# --------------------------------------------------------------------------

s = new_slide(
    "Simulated annealing is random, so we ran it 30 times at each point. "
    "With 1,000 iterations the mean gap is 3.2% and the worst run is 18.6% "
    "above the best plan. With 3,000 iterations the mean is 0.2%. From "
    "30,000 iterations every run reaches the best plan. With 20 cities and "
    "50,000 iterations only 7 of 30 runs hit the exact optimum, but the "
    "worst run is only 0.042% above it. The exact solver needs 1.4 ms on "
    "the same case and is always optimal.")
title(s, [("Simulated annealing needs ", DARK), ("enough steps", BLUE)])
picture(s, chart_sa(), LEFT - 0.1, 2.75, w=5.3)
rows(s, [
    ("18.6%", "worst run above the best plan", "With only 1,000 steps"),
    ("30 of 30", "runs reach the best plan", "From 30,000 steps, 10 cities"),
    ("7 of 30", "runs reach it with 20 cities",
     "The worst run is only 0.042% above"),
], y=2.55, x=6.9, w=RIGHT - 6.9, label_w=2.2, row_h=1.05, label_size=24,
     body_size=15)

# --------------------------------------------------------------------------
# 9  Conclusion
# --------------------------------------------------------------------------

s = new_slide(
    "For a linear transportation problem the exact method is the right "
    "choice: proven optimum in under 2 ms. Least Cost is the best quick "
    "rule on our data, within 0.63%. Simulated annealing gets within 0.05% "
    "but is slower and needs tuning; it becomes useful when the cost is "
    "not linear, for example a fixed charge per route. Limits: demand by "
    "population share, one price per km, no rail link, no port capacity. "
    "Future work: fixed charge, the rail link through Riyadh Dry Port, and "
    "demand from trade data.")
picture(s, sail("port_ship.jpg", "sail_ship.png", 800, 1150, (0.72, 0.6)),
        9.5, 1.55, h=4.75)
title(s, [("Conclusion", DARK)])
rows(s, [
    ("Exact wins", "Proven best plan in under 2 ms, no tuning",
     "On this linear model"),
    ("Least Cost", "The best quick rule on our data",
     "Within 0.63% of the best plan; VAM was up to 6.1% above"),
    ("Annealing", "Within 0.05%, but 100× slower",
     "Its move still works when costs are not linear"),
    ("Next", "A fixed fee per route, the Riyadh rail link",
     "And demand from real trade data"),
], y=2.5, w=8.25, label_w=2.5, row_h=0.98)

prs.save(OUT)
print("Saved", OUT, "with", len(prs.slides), "slides")
