"""Hub-to-city road distances for the CEAI322 transportation problem.

Reads cities.csv (same folder), asks a public routing server for the driving
distance and time from each port hub to each city, and writes:

    distances_km.csv   hubs x cities, km, 1 decimal
    durations_h.csv    hubs x cities, hours, 2 decimals
    snap_check.csv     how far each point was moved to reach the nearest road

Router order: OSRM demo server (table service), then the Valhalla demo server
(one /route call per pair). Only if both fail: great-circle distance x 1.3, and
then the hub name in distances_km.csv gets the suffix " [ESTIMATE]".

The distance is the length of the fastest car route from hub to city, not the
shortest possible road path. Times are car free-flow times, not truck times.

Standard library only. Run:  python fetch_distances.py
"""
import csv
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
USER_AGENT = "course-project-data-script/1.0 (python urllib)"
OSRM = "https://router.project-osrm.org/table/v1/driving/"
VALHALLA = "https://valhalla1.openstreetmap.de/route"
BATCH = 20          # destinations per request, keeps the URL short
PAUSE_S = 2.0       # pause between requests
TRIES = 3

# name, lat, lon (port gate coordinates)
HUBS = [
    ("Jeddah Islamic Port", 21.4670, 39.1740),
    ("King Abdulaziz Port Dammam", 26.4720, 50.1930),
    ("Riyadh Dry Port", 24.6480, 46.7540),
    ("King Abdullah Port (KAEC)", 22.5230, 39.0950),
    ("Yanbu Commercial Port", 24.0850, 38.0560),
    ("Jubail Commercial Port", 27.0170, 49.6700),
]


def read_cities():
    with open(os.path.join(HERE, "cities.csv"), newline="", encoding="utf-8") as f:
        return [(r["city"], float(r["lat"]), float(r["lon"])) for r in csv.DictReader(f)]


def get_json(url, data=None):
    headers = {"User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/json"
    last = None
    for attempt in range(1, TRIES + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.load(resp)
        except (urllib.error.URLError, TimeoutError, ValueError) as err:
            last = err
            print(f"  try {attempt} failed: {err}", file=sys.stderr)
            time.sleep(PAUSE_S * attempt * 2)
    raise RuntimeError(f"no answer after {TRIES} tries: {last}")


def osrm_batch(cities):
    """Return (km rows, hour rows, snap metres for hubs, snap metres for cities)."""
    points = [(lat, lon) for _, lat, lon in HUBS] + [(lat, lon) for _, lat, lon in cities]
    coords = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in points)  # OSRM wants lon,lat
    src = ";".join(str(i) for i in range(len(HUBS)))
    dst = ";".join(str(i) for i in range(len(HUBS), len(points)))
    url = f"{OSRM}{coords}?sources={src}&destinations={dst}&annotations=distance,duration"
    j = get_json(url)
    if j.get("code") != "Ok":
        raise RuntimeError(f"OSRM said {j.get('code')}: {j.get('message')}")
    km = [[None if v is None else v / 1000.0 for v in row] for row in j["distances"]]
    hours = [[None if v is None else v / 3600.0 for v in row] for row in j["durations"]]
    return km, hours, [s["distance"] for s in j["sources"]], [d["distance"] for d in j["destinations"]]


def valhalla_batch(cities):
    """One /route call per pair: the demo server's matrix service stops at 150 km."""
    km, hours = [], []
    for _, hlat, hlon in HUBS:
        km_row, hour_row = [], []
        for _, clat, clon in cities:
            body = {
                "locations": [{"lat": hlat, "lon": hlon}, {"lat": clat, "lon": clon}],
                "costing": "auto",
                "units": "kilometers",
            }
            s = get_json(VALHALLA, data=json.dumps(body).encode("utf-8"))["trip"]["summary"]
            km_row.append(s["length"])
            hour_row.append(s["time"] / 3600.0)
            time.sleep(1.0)
        km.append(km_row)
        hours.append(hour_row)
    return km, hours, [None] * len(HUBS), [None] * len(cities)


def great_circle_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


def fetch(cities, batch_fn):
    km = [[] for _ in HUBS]
    hours = [[] for _ in HUBS]
    hub_snap, city_snap = None, []
    for start in range(0, len(cities), BATCH):
        part = cities[start:start + BATCH]
        print(f"  cities {start + 1}-{start + len(part)}")
        k, h, hs, cs = batch_fn(part)
        for i in range(len(HUBS)):
            km[i] += k[i]
            hours[i] += h[i]
        hub_snap = hs
        city_snap += cs
        time.sleep(PAUSE_S)
    if any(v is None for row in km for v in row):
        raise RuntimeError("router returned no route for at least one pair")
    return km, hours, hub_snap, city_snap


def write_matrix(name, hub_names, cities, rows, digits):
    with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["hub"] + [c[0] for c in cities])
        for hub, row in zip(hub_names, rows):
            w.writerow([hub] + [f"{v:.{digits}f}" for v in row])


def main():
    cities = read_cities()
    hub_names = [h[0] for h in HUBS]
    method, hours, hub_snap, city_snap = None, None, None, None
    for label, fn in (("OSRM demo server (router.project-osrm.org)", osrm_batch),
                      ("Valhalla demo server (valhalla1.openstreetmap.de)", valhalla_batch)):
        try:
            print(f"Trying {label}")
            km, hours, hub_snap, city_snap = fetch(cities, fn)
            method = label
            break
        except RuntimeError as err:
            print(f"  gave up on {label}: {err}", file=sys.stderr)
    if method is None:
        method = "ESTIMATE: great-circle distance x 1.3 (no router reachable)"
        km = [[1.3 * great_circle_km(hlat, hlon, clat, clon) for _, clat, clon in cities] for _, hlat, hlon in HUBS]
        hub_names = [h + " [ESTIMATE]" for h in hub_names]

    write_matrix("distances_km.csv", hub_names, cities, km, 1)
    if hours is not None:
        write_matrix("durations_h.csv", hub_names, cities, hours, 2)
    if hub_snap is not None and hub_snap[0] is not None:
        with open(os.path.join(HERE, "snap_check.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["kind", "name", "lat", "lon", "moved_to_road_m"])
            for (n, lat, lon), d in zip(HUBS, hub_snap):
                w.writerow(["hub", n, lat, lon, f"{d:.0f}"])
            for (n, lat, lon), d in zip(cities, city_snap):
                w.writerow(["city", n, lat, lon, f"{d:.0f}"])

    print(f"\nMethod: {method}")
    print(f"Date:   {time.strftime('%Y-%m-%d')}")
    print(f"Wrote {len(HUBS)} hubs x {len(cities)} cities")


if __name__ == "__main__":
    main()
