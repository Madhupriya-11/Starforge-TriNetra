"""
pipeline.py  -  Satellite + weather data -> village anomaly scores   (Person 1)

Run from the project folder:
    python pipeline.py --quick      # fast test: 2 baseline years, 3 windows
    python pipeline.py              # full run: 7 baseline years, 6 windows

Outputs (folder data/):
    village_raw.csv        raw window values, all years
    village_anomalies.csv  current-year values + z-scores per window
    village_latest.csv     newest window per village  (this is what the app reads)
"""
import argparse
import os

import ee
import numpy as np
import pandas as pd

# ------------------------------------------------------------------ settings
EE_PROJECT = os.environ.get("EE_PROJECT", "our-hackathon-project-1")   # your Google Cloud project ID

# Approximate taluk-town coordinates. Move each point into farmland before the final run.
VILLAGES = {
    "Mandya":        (12.539272, 76.913129),
    "Maddur":        (12.581051, 77.057933),
    "Malavalli":     (12.377264, 77.051023),
    "Srirangapatna": (12.404272, 76.700419),
    "Pandavapura":   (12.494589, 76.668959),
    "K R Pete":      (12.6600, 76.4900),
    "Nagamangala":   (12.823406, 76.761098),
}
BUFFER_M = 500                  # average over a 500 m circle around each point
CURRENT_YEAR = 2026
FULL_BASELINE = list(range(2019, 2026))
START_MONTH, START_DAY = 10, 1  # season start; change to match the chosen crop
WINDOW_DAYS = 12                # equals the Sentinel-1 repeat cycle
FULL_WINDOWS = 6
METRICS = ["NDVI", "NDMI", "VV", "rain_mm", "temp_c", "rh_pct"]
DATA_DIR = "data"


# ------------------------------------------------------------ Earth Engine
def init_ee():
    try:
        ee.Initialize(project=EE_PROJECT)
    except Exception:
        ee.Authenticate()       # opens a browser window once
        ee.Initialize(project=EE_PROJECT)


def build_villages():
    return ee.FeatureCollection([
        ee.Feature(ee.Geometry.Point([lon, lat]).buffer(BUFFER_M),
                   {"name": name, "lat": lat, "lon": lon})
        for name, (lat, lon) in VILLAGES.items()
    ])


def s2_indices(img):
    """Mask clouds with the scene-classification band, then compute NDVI and NDMI."""
    scl = img.select("SCL")
    clear = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
    ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")    # crop greenness
    ndmi = img.normalizedDifference(["B8", "B11"]).rename("NDMI")   # leaf water content
    return ndvi.addBands(ndmi).updateMask(clear)


def era5_weather(img):
    """Convert ERA5-Land daily air & dewpoint temperature (K) to temp_c (C) and rh_pct (%)."""
    t_c = img.select("temperature_2m").subtract(273.15).rename("temp_c")
    td_c = img.select("dewpoint_temperature_2m").subtract(273.15)
    # Magnus-Tetens saturation vapor pressure formula for relative humidity (%)
    es = t_c.expression("6.112 * exp((17.67 * T) / (T + 243.5))", {"T": t_c})
    e = td_c.expression("6.112 * exp((17.67 * Td) / (Td + 243.5))", {"Td": td_c})
    rh = e.divide(es).multiply(100.0).clamp(0, 100).rename("rh_pct")
    return t_c.addBands(rh)


def safe_reduce(collection, names, reducer):
    """Reduce a collection to one image; return a masked placeholder if it is empty."""
    placeholder = (ee.Image.constant([0] * len(names)).rename(names)
                   .updateMask(ee.Image.constant(0)))
    return ee.Image(ee.Algorithms.If(collection.size().gt(0),
                                     collection.reduce(reducer).rename(names),
                                     placeholder))


def window_features(villages_fc, year, k):
    region = villages_fc.geometry()
    start = ee.Date.fromYMD(year, START_MONTH, START_DAY).advance(k * WINDOW_DAYS, "day")
    end = start.advance(WINDOW_DAYS, "day")

    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
          .filterDate(start, end).filterBounds(region).map(s2_indices))
    s1 = (ee.ImageCollection("COPERNICUS/S1_GRD")
          .filterDate(start, end).filterBounds(region)
          .filter(ee.Filter.eq("instrumentMode", "IW"))
          .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
          .select("VV"))
    rain = (ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
            .filterDate(start, end).select("precipitation"))
    era5 = (ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
            .filterDate(start, end).map(era5_weather))

    img = (safe_reduce(s2, ["NDVI", "NDMI"], ee.Reducer.median())
           .addBands(safe_reduce(s1, ["VV"], ee.Reducer.mean()))
           .addBands(safe_reduce(rain, ["rain_mm"], ee.Reducer.sum()))
           .addBands(safe_reduce(era5, ["temp_c", "rh_pct"], ee.Reducer.mean())))

    fc = img.reduceRegions(collection=villages_fc, reducer=ee.Reducer.mean(), scale=20)
    return fc.map(lambda f: f.set({"year": year, "k": k,
                                   "window_start": start.format("YYYY-MM-dd")}))


def download(baseline_years, n_windows):
    villages_fc = build_villages()
    rows = []
    for year in baseline_years + [CURRENT_YEAR]:
        print(f"  fetching {year} ...", flush=True)
        fcs = ee.FeatureCollection(
            [window_features(villages_fc, year, k) for k in range(n_windows)]).flatten()
        rows += [f["properties"] for f in fcs.getInfo()["features"]]
    df = pd.DataFrame(rows)
    for m in METRICS:
        if m not in df.columns:
            df[m] = np.nan
    return df


# ----------------------------------------------------------------- statistics
def compute_anomalies(df, baseline_years, current_year):
    """z = (this year's value - normal value for the same window) / normal variation.
    Negative NDVI_z = crop weaker than normal for this time of year."""
    base = df[df["year"].isin(baseline_years)]
    stats = base.groupby(["name", "k"])[METRICS].agg(["mean", "std"])
    stats.columns = [f"{m}_{s}" for m, s in stats.columns]
    stats = stats.reset_index()

    cur = df[df["year"] == current_year].merge(stats, on=["name", "k"], how="left")
    for m in METRICS:
        cur[f"{m}_z"] = (cur[m] - cur[f"{m}_mean"]) / cur[f"{m}_std"].replace(0, np.nan)

    cols = (["name", "lat", "lon", "year", "k", "window_start"] + METRICS
            + [f"{m}_mean" for m in METRICS] + [f"{m}_z" for m in METRICS])
    return cur[cols].sort_values(["name", "k"]).reset_index(drop=True)


def latest_per_village(anoms):
    df = anoms.sort_values(["name", "k"]).copy()
    for col in ["rain_mm", "rain_mm_z", "temp_c", "temp_c_z", "rh_pct", "rh_pct_z"]:
        if col in df.columns:
            df[col] = df.groupby("name")[col].ffill()
    valid = df.dropna(subset=["NDVI"])
    return valid.sort_values("k").groupby("name").tail(1)


# ----------------------------------------------------------------------- main
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="small fast test run")
    args = parser.parse_args()

    baseline = FULL_BASELINE[-2:] if args.quick else FULL_BASELINE
    n_windows = 3 if args.quick else FULL_WINDOWS

    init_ee()
    print("Earth Engine ready. Downloading ...")
    raw = download(baseline, n_windows)

    anoms = compute_anomalies(raw, baseline, CURRENT_YEAR)
    latest = latest_per_village(anoms)

    os.makedirs(DATA_DIR, exist_ok=True)
    raw.to_csv(f"{DATA_DIR}/village_raw.csv", index=False)
    anoms.to_csv(f"{DATA_DIR}/village_anomalies.csv", index=False)
    latest.to_csv(f"{DATA_DIR}/village_latest.csv", index=False)

    print(latest[["name", "window_start", "NDVI", "NDVI_z", "temp_c", "rh_pct"]].round(2))
    print(f"\nSaved 3 files in ./{DATA_DIR}/")


if __name__ == "__main__":
    main()