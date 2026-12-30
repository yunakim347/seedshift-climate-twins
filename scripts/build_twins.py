"""SeedShift climate-twin builder.
For every Australian locality, find towns whose CURRENT climate best matches the
locality's projected 2041-2060 climate (SSP2-4.5, 5-model mean).
Data: WorldClim v2.1 (10 arc-min) baseline 1970-2000 + CMIP6 downscaled futures.
"""
import sys, json, csv, math
import numpy as np, rasterio
from rasterio.windows import from_bounds

RAW, OUT = sys.argv[1], sys.argv[2]
VARS = {1: "annual mean temp (C)", 5: "max temp warmest month (C)", 6: "min temp coldest month (C)",
        12: "annual rainfall (mm)", 15: "rainfall seasonality (CV)"}
V = list(VARS)
MODELS = ["ACCESS-CM2", "MPI-ESM1-2-HR", "EC-Earth3-Veg", "MIROC6", "GISS-E2-1-G"]
BOUNDS = (112, -44, 154, -10)
NEARBY_KM = 500
MIN_KM = 75   # a twin must be somewhere else, not the place itself
TOPN = 5

def clean(a, nodata):
    a = a.astype(np.float64)
    if nodata is not None: a[a == nodata] = np.nan
    a[np.abs(a) > 1e20] = np.nan
    return a

cur = []
for v in V:
    with rasterio.open(f"{RAW}/cur/wc2.1_10m_bio_{v}.tif") as ds:
        w = from_bounds(*BOUNDS, ds.transform); T = ds.window_transform(w)
        cur.append(clean(ds.read(1, window=w), ds.nodata))
cur = np.stack(cur)
futs = []
for g in MODELS:
    with rasterio.open(f"{RAW}/fut_{g}.tif") as ds:
        w = from_bounds(*BOUNDS, ds.transform)
        futs.append(np.stack([clean(ds.read(v, window=w), ds.nodata) for v in V]))
futs = np.stack(futs)                         # model, var, row, col
H, W = cur.shape[1:]

def to_feat(a):  # rainfall on log scale so differences are relative
    b = a.copy(); i = V.index(12); b[i] = np.log1p(b[i]); return b
land = np.all(np.isfinite(cur), axis=0) & np.all(np.isfinite(futs), axis=(0, 1))
cf = to_feat(cur)
sd = np.array([np.std(cf[i][land]) for i in range(len(V))])

def rc(lon, lat):
    c, r = ~T * (lon, lat); return int(math.floor(r)), int(math.floor(c))
def nearest_land(r, c):
    if 0 <= r < H and 0 <= c < W and land[r, c]: return r, c
    best = None
    for rad in range(1, 4):
        for rr in range(r - rad, r + rad + 1):
            for cc in range(c - rad, c + rad + 1):
                if 0 <= rr < H and 0 <= cc < W and land[rr, cc]:
                    d = (rr - r) ** 2 + (cc - c) ** 2
                    if best is None or d < best[0]: best = (d, rr, cc)
        if best: return best[1], best[2]
    return None
def hav(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = math.sin((lat2 - lat1) * p / 2) ** 2 + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))

# ---- candidate twin towns (Natural Earth populated places, public domain)
ne = json.load(open(f"{RAW}/ne_places.geojson"))
towns = []
for f in ne["features"]:
    p = f["properties"]
    if p.get("adm0name") != "Australia": continue
    lon, lat = f["geometry"]["coordinates"]
    cell = nearest_land(*rc(lon, lat))
    if not cell: continue
    towns.append({"name": p["name"], "state": p.get("adm1name", ""), "lat": round(lat, 4), "lon": round(lon, 4), "cell": cell})
town_cur = np.array([cf[:, r, c] for r, c in (t["cell"] for t in towns)])   # town, var

# ---- localities (input lookup)
locs, seen = [], set()
for row in csv.DictReader(open(f"{RAW}/au_postcodes.csv")):
    try: lat, lon = float(row["lat"]), float(row["long"])
    except ValueError: continue
    if lat == 0: continue
    key = (row["locality"].title(), row["state"])
    if key in seen: continue
    seen.add(key)
    cell = nearest_land(*rc(lon, lat))
    if cell: locs.append({"name": key[0], "state": key[1], "postcode": row["postcode"], "lat": lat, "lon": lon, "cell": cell})

# ---- per-cell twin computation (only cells that localities use)
cells = sorted({tuple(l["cell"]) for l in locs})
def match(fvec):
    return np.sqrt((((town_cur - fvec) / sd) ** 2).sum(axis=1))
results = {}
for (r, c) in cells:
    fmean = to_feat(futs[:, :, r, c].mean(axis=0))
    d = match(fmean)
    lat0, lon0 = T * (c + .5, r + .5); lat0, lon0 = lon0, lat0
    far = np.array([hav(lat0, lon0, t["lat"], t["lon"]) >= MIN_KM for t in towns])
    d = np.where(far, d, np.inf)
    order = np.argsort(d)
    top = [int(i) for i in order[:TOPN]]
    near = [int(i) for i in order if hav(lat0, lon0, towns[i]["lat"], towns[i]["lon"]) <= NEARBY_KM][:1]
    # robustness: how many of the 5 models put each top twin in their own top-5
    per_model_top = [set(np.argsort(np.where(far, match(to_feat(futs[m, :, r, c])), np.inf))[:TOPN].tolist()) for m in range(len(MODELS))]
    agree = [sum(i in s for s in per_model_top) for i in top]
    now = cur[:, r, c]; fut = futs[:, :, r, c].mean(axis=0)
    results[(r, c)] = {
        "twins": [{"t": i, "score": round(float(d[i]), 2), "km": round(hav(lat0, lon0, towns[i]["lat"], towns[i]["lon"])), "models": a} for i, a in zip(top, agree)],
        "nearby": ({"t": near[0], "score": round(float(d[near[0]]), 2), "km": round(hav(lat0, lon0, towns[near[0]]["lat"], towns[near[0]]["lon"]))} if near else None),
        "now": {"temp": round(float(now[0]), 1), "rain": round(float(now[3]))},
        "y2050": {"temp": round(float(fut[0]), 1), "rain": round(float(fut[3]))},
        "spread_temp": [round(float(futs[:, 0, r, c].min()), 1), round(float(futs[:, 0, r, c].max()), 1)],
    }

def quality(s):  # thresholds in standardised units
    return "close" if s <= 0.5 else ("fair" if s <= 1.0 else "no-close-twin")

# ---- write outputs
cell_ids = {cell: i for i, cell in enumerate(cells)}
app = {"meta": {"source": "WorldClim v2.1 10 arc-min; CMIP6 SSP2-4.5 2041-2060; models: " + ", ".join(MODELS),
                "variables": list(VARS.values()), "nearby_km": NEARBY_KM},
       "towns": [[t["name"], t["state"], t["lat"], t["lon"]] for t in towns],
       "cells": [], "localities": []}
for cell in cells:
    x = results[cell]
    app["cells"].append({"twins": [[w["t"], w["score"], w["km"], w["models"]] for w in x["twins"]],
                         "nearby": ([x["nearby"]["t"], x["nearby"]["score"], x["nearby"]["km"]] if x["nearby"] else None),
                         "now": [x["now"]["temp"], x["now"]["rain"]], "y2050": [x["y2050"]["temp"], x["y2050"]["rain"]],
                         "spread": x["spread_temp"], "q": quality(x["twins"][0]["score"])})
for l in locs:
    app["localities"].append([l["name"], l["state"], l["postcode"], cell_ids[tuple(l["cell"])]])
json.dump(app, open(f"{OUT}/twins_au.json", "w"), separators=(",", ":"))

with open(f"{OUT}/twins_au.csv", "w", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["locality", "state", "postcode", "temp_now_C", "temp_2050_C", "temp_2050_model_range", "rain_now_mm", "rain_2050_mm",
                 "twin1", "twin1_score", "twin1_km", "twin1_models_agree", "twin2", "twin3", "twin4", "twin5", "nearby_twin", "nearby_km", "match_quality"])
    for l in locs:
        x = results[tuple(l["cell"])]; tw = x["twins"]; nb = x["nearby"]
        nm = lambda i: f'{towns[i]["name"]} ({towns[i]["state"]})'
        wr.writerow([l["name"], l["state"], l["postcode"], x["now"]["temp"], x["y2050"]["temp"], f'{x["spread_temp"][0]}-{x["spread_temp"][1]}',
                     x["now"]["rain"], x["y2050"]["rain"], nm(tw[0]["t"]), tw[0]["score"], tw[0]["km"], f'{tw[0]["models"]}/5',
                     *[nm(w["t"]) for w in tw[1:]], nm(nb["t"]) if nb else "", nb["km"] if nb else "", quality(tw[0]["score"])])

print("towns", len(towns), "localities", len(locs), "cells", len(cells))
qs = [quality(results[tuple(l["cell"])]["twins"][0]["score"]) for l in locs]
for q in ["close", "fair", "no-close-twin"]: print(q, qs.count(q))
