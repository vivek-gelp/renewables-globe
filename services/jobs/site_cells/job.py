"""Job (v1.1 site selection, one state at a time): build the 1 km screening cells from open rasters, in Actions.

For every ~1 km cell (1/120 degree, aligned to the Copernicus DEM tiles) inside the state (--state tn | ap):
  elevation mean, slope mean and 90th percentile (Copernicus DEM GLO-30),
  relative elevation = cell mean minus the lowest cell mean within ~5 km (a first waterlogging proxy),
  land-cover shares (ESA WorldCover 2021 v200: tree, grass/shrub, cropland, built-up, bare, water, wetland),
  distance to the nearest OSM substation at 220 kV and above, and to the nearest CTUIL-linked one with its
  latest solar-hour margin (our own grid and readiness files).
Writes cells.csv.gz, report.json and sources.json (every URL, licence and fetch time); a reviewed PR copies
them into layers/site_cells/cleaned, and services/jobs/build_site serves them.

    python -m services.jobs.site_cells --grid out/site/grid_substations.geojson \
        --readiness out/site/readiness.json --out spike_site_tn
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import math
import time
import urllib.request
from pathlib import Path

import numpy as np

UA = {"User-Agent": "re-products-site-spike/0.1"}
STEP = 1 / 120                      # ~0.93 km at the equator
# lon_min, lat_min, lon_max, lat_max with margin; the same boxes are in layers/site_cells STATES
STATES = {"tn": ("Tamil Nadu", (76.2, 8.0, 80.4, 13.6)), "ap": ("Andhra Pradesh", (76.6, 12.5, 84.9, 20.0))}
BBOX = STATES["tn"][1]
TILES: dict[str, list] = {"dem": [], "worldcover": []}   # every raster tile read, with when (raw-data rule)
GEOB = "https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/"
DEM = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM/"
       "Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM.tif")
WC = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N{lat:02d}E{lon:03d}_Map.tif"
WC_CLASSES = {"tree": [10], "shrub_grass": [20, 30], "crop": [40], "built": [50], "bare": [60], "water": [80], "wetland": [90, 95]}
SOURCES = {
    "geoboundaries": {"url": GEOB, "licence": "geoBoundaries gbOpen, CC BY 4.0 (state outline only, used to clip)"},
    "copernicus_dem": {"url": "https://registry.opendata.aws/copernicus-dem/", "licence": "Copernicus DEM GLO-30: free, any use, attribution 'produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA'"},
    "worldcover": {"url": "https://esa-worldcover.org/", "licence": "ESA WorldCover 2021 v200, CC BY 4.0"},
    "osm": {"url": "https://www.openstreetmap.org/copyright", "licence": "ODbL 1.0 (substations, via data/sources/osm_power)"},
    "ctuil": {"url": "https://ctuil.in/renewable-energy", "licence": "Terms not stated (to confirm); figures linked to PDFs"},
}


def get_json(url: str, timeout: int = 60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.loads(r.read())


def now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def state_polygon(state_name: str):
    from shapely.geometry import shape
    meta = get_json(GEOB)
    gj = get_json(meta["simplifiedGeometryGeoJSON"], timeout=180)
    for f in gj["features"]:
        name = (f["properties"].get("shapeName") or "").lower().replace(" ", "")
        if name == state_name.lower().replace(" ", ""):
            SOURCES["geoboundaries"]["fetched"] = meta["simplifiedGeometryGeoJSON"]
            return shape(f["geometry"])
    raise RuntimeError(f"{state_name} not found in geoBoundaries IND ADM1")


def cell_grid(poly):
    """Cell centres (lon, lat) on the 1/120 degree grid inside the polygon."""
    from shapely import contains_xy
    lons = np.arange(BBOX[0] + STEP / 2, BBOX[2], STEP)
    lats = np.arange(BBOX[1] + STEP / 2, BBOX[3], STEP)
    lo, la = np.meshgrid(lons, lats)
    inside = contains_xy(poly, lo, la)
    return lo[inside], la[inside]


def dem_stats(lon, lat):
    """Per cell: elevation mean, slope mean and p90 (degrees) from 30 m Copernicus DEM tiles."""
    import rasterio
    elev = np.full(lon.size, np.nan)
    smean = np.full(lon.size, np.nan)
    sp90 = np.full(lon.size, np.nan)
    tiles = {(math.floor(y), math.floor(x)) for x, y in zip(lon, lat, strict=True)}
    for ty, tx in sorted(tiles):
        url = DEM.format(lat=ty, lon=tx)
        try:
            with rasterio.open("/vsicurl/" + url) as src:
                z = src.read(1).astype("float32")           # 3600 x 3600 at these latitudes
        except Exception as e:  # sea-only tiles do not exist
            print("dem missing", url, repr(e)[:120])
            TILES["dem"].append({"url": url, "read_at": now(), "missing": True})
            continue
        TILES["dem"].append({"url": url, "read_at": now(), "shape": list(z.shape)})
        n = z.shape[0]
        px = 1 / n                                          # degrees per pixel
        dy = px * 111_320.0
        dx = px * 111_320.0 * math.cos(math.radians(ty + 0.5))
        gy, gx = np.gradient(z, dy, dx)
        slope = np.degrees(np.arctan(np.hypot(gx, gy)))
        b = n // 120                                        # pixels per cell (30)
        zb = z[: b * 120, : b * 120].reshape(120, b, 120, b)
        sb = slope[: b * 120, : b * 120].reshape(120, b, 120, b).transpose(0, 2, 1, 3).reshape(120, 120, b * b)
        zmean = zb.mean(axis=(1, 3))
        s_mean = sb.mean(axis=2)
        s_p90 = np.percentile(sb, 90, axis=2)
        sel = np.where((np.floor(lat) == ty) & (np.floor(lon) == tx))[0]
        # row 0 of the tile is its north edge
        r = np.clip(((ty + 1 - lat[sel]) / STEP).astype(int), 0, 119)
        c = np.clip(((lon[sel] - tx) / STEP).astype(int), 0, 119)
        elev[sel], smean[sel], sp90[sel] = zmean[r, c], s_mean[r, c], s_p90[r, c]
        print("dem", ty, tx, len(sel))
    return elev, smean, sp90


def relative_elevation(lon, lat, elev, radius_cells: int = 5):
    """Cell elevation minus the lowest cell elevation within ~5 km: low values = low-lying ground."""
    from scipy.ndimage import minimum_filter
    ix = np.round((lon - BBOX[0]) / STEP - 0.5).astype(int)
    iy = np.round((lat - BBOX[1]) / STEP - 0.5).astype(int)
    grid = np.full((iy.max() + 1, ix.max() + 1), np.inf)
    ok = np.isfinite(elev)
    grid[iy[ok], ix[ok]] = elev[ok]
    low = minimum_filter(grid, size=2 * radius_cells + 1, mode="constant", cval=np.inf)
    out = elev - low[iy, ix]
    out[~ok] = np.nan
    return out


def worldcover_shares(lon, lat):
    """Per cell: share of each WorldCover class, read in 1-degree windows from the 3-degree COG tiles."""
    import rasterio
    from rasterio.windows import from_bounds
    shares = {k: np.full(lon.size, np.nan) for k in WC_CLASSES}
    for ty, tx in sorted({(math.floor(y), math.floor(x)) for x, y in zip(lon, lat, strict=True)}):
        t3y, t3x = 3 * (ty // 3), 3 * (tx // 3)
        url = WC.format(lat=t3y, lon=t3x)
        try:
            with rasterio.open("/vsicurl/" + url) as src:
                a = src.read(1, window=from_bounds(tx, ty, tx + 1, ty + 1, src.transform))
        except Exception as e:
            print("worldcover missing", url, repr(e)[:120])
            TILES["worldcover"].append({"url": url, "window": [tx, ty, tx + 1, ty + 1], "read_at": now(), "missing": True})
            continue
        TILES["worldcover"].append({"url": url, "window": [tx, ty, tx + 1, ty + 1], "read_at": now()})
        b = a.shape[0] // 120                               # 100 px per cell
        blocks = a[: b * 120, : b * 120].reshape(120, b, 120, b)
        sel = np.where((np.floor(lat) == ty) & (np.floor(lon) == tx))[0]
        r = np.clip(((ty + 1 - lat[sel]) / STEP).astype(int), 0, 119)
        c = np.clip(((lon[sel] - tx) / STEP).astype(int), 0, 119)
        for k, codes in WC_CLASSES.items():
            frac = np.isin(blocks, codes).mean(axis=(1, 3))
            shares[k][sel] = frac[r, c]
        print("worldcover", ty, tx, len(sel))
    return shares


def nearest(lon, lat, pts):
    """Distance (km) and index of the nearest point, on a local equirectangular projection."""
    from scipy.spatial import cKDTree
    k = math.cos(math.radians(float(np.mean(lat))))
    tree = cKDTree(np.c_[pts[:, 0] * k, pts[:, 1]])
    d, i = tree.query(np.c_[lon * k, lat])
    return d * 111.32, i


def fmt(v, nd: int) -> str:
    """Number with nd decimals; empty for missing (never a text replace, names can contain 'nan')."""
    return "" if v is None or not np.isfinite(v) else f"{v:.{nd}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", required=True, help="grid_substations.geojson from services/jobs/build_grid")
    ap.add_argument("--readiness", required=True)
    ap.add_argument("--state", default="tn", choices=sorted(STATES))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    global BBOX
    state_name, BBOX = STATES[a.state]
    a.out = a.out or f"spike_site_{a.state}"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    poly = state_polygon(state_name)
    lon, lat = cell_grid(poly)
    print("cells", lon.size)
    elev, smean, sp90 = dem_stats(lon, lat)
    rel = relative_elevation(lon, lat, elev)
    wc = worldcover_shares(lon, lat)

    subs = json.loads(Path(a.grid).read_text())["features"]
    hv = np.array([f["geometry"]["coordinates"] for f in subs if (f["properties"].get("max_kv") or 0) >= 220])
    d_sub, _ = nearest(lon, lat, hv)
    doc = json.loads(Path(a.readiness).read_text())
    margin = {s["name"]: (s["solar"] or {}).get("margin_mw") for s in doc["substations"] if s.get("in_latest")}
    linked = [f for f in subs if f["properties"].get("ctuil_name") in margin]
    lp = np.array([f["geometry"]["coordinates"] for f in linked])
    d_ct, i_ct = nearest(lon, lat, lp)
    names = [linked[i]["properties"]["ctuil_name"] for i in i_ct]

    cols = ["lon", "lat", "elev_m", "slope_mean_deg", "slope_p90_deg", "rel_elev_5km_m", *[f"lc_{k}" for k in WC_CLASSES],
            "dist_sub220_km", "nearest_ctuil", "ctuil_solar_margin_mw", "dist_ctuil_km"]
    with gzip.open(out / "cells.csv.gz", "wt") as f:
        f.write(",".join(cols) + "\n")
        for j in range(lon.size):
            row = [fmt(lon[j], 5), fmt(lat[j], 5), fmt(elev[j], 1), fmt(smean[j], 2), fmt(sp90[j], 2), fmt(rel[j], 1),
                   *[fmt(wc[k][j], 3) for k in WC_CLASSES], fmt(d_sub[j], 2), '"' + names[j].replace('"', "'") + '"',
                   fmt(margin[names[j]], 0), fmt(d_ct[j], 2)]
            f.write(",".join(row) + "\n")

    def q(v):
        v = v[np.isfinite(v)]
        return {p: round(float(np.percentile(v, p)), 2) for p in (5, 50, 95)} if v.size else None
    rep = {"state": state_name, "bbox": list(BBOX), "cells": int(lon.size), "seconds": round(time.time() - t0), "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
           "dem_missing_cells": int(np.isnan(elev).sum()), "worldcover_missing_cells": int(np.isnan(wc["crop"]).sum()),
           "elev_m": q(elev), "slope_mean_deg": q(smean), "rel_elev_5km_m": q(rel), "dist_sub220_km": q(d_sub), "dist_ctuil_km": q(d_ct),
           "hv_substations": int(len(hv)), "ctuil_linked": int(len(lp)), "lc_mean": {k: round(float(np.nanmean(v)), 3) for k, v in wc.items()}}
    (out / "report.json").write_text(json.dumps(rep, indent=2))
    (out / "sources.json").write_text(json.dumps({**SOURCES, "tiles": TILES}, indent=2))
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
