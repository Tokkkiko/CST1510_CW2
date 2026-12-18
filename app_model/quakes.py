"""
quakes.py - the maths behind the earthquake globe. No Streamlit, no plotting: easy to test.

  load_quakes()   read the earthquakes (records table, or DATA/raw.csv as a fallback)
  heat_cells()    group quakes into lat/lon squares -> the heatmap
  quakes_near()   quakes within N km of a tapped spot (great-circle distance)
  circle_points() the ring drawn around a tapped spot
  tap_grid()      the invisible dots that let you tap ANYWHERE on the globe
"""

import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0
DATA_CSV = Path(__file__).resolve().parent.parent / "DATA" / "raw.csv"
NEEDED = ["latitude", "longitude", "mag"]


def _clean(df):
    df = df.copy()
    for col in ("latitude", "longitude", "mag", "depth_km"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=NEEDED)
    df = df[df["latitude"].between(-90, 90) & df["longitude"].between(-180, 180)]
    for col, default in (("place", "Unknown location"), ("time", ""), ("depth_km", np.nan)):
        if col not in df.columns:
            df[col] = default
    df["place"] = df["place"].fillna("Unknown location")
    return df.reset_index(drop=True)


def load_quakes(conn, csv_path=DATA_CSV):
    problem = ""
    try:
        df = pd.read_sql("SELECT * FROM records", conn)
        if all(col in df.columns for col in NEEDED):
            return _clean(df), ""
        problem = "The records table has no latitude/longitude columns yet."
    except (sqlite3.Error, pd.errors.DatabaseError):
        problem = "There is no records table yet."

    csv_path = Path(csv_path)
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        if all(col in df.columns for col in NEEDED):
            return _clean(df), problem + " Showing DATA/raw.csv instead - run load_data.py to refresh the table."
    return None, problem + " Add latitude/longitude to fetch_data.py, then run fetch_data.py and load_data.py again."


# ---------------------------------------------------------------- distances --

def distance_km(lat, lon, lats, lons):
    lat1, lon1 = math.radians(lat), math.radians(lon)
    lat2, lon2 = np.radians(np.asarray(lats, float)), np.radians(np.asarray(lons, float))
    a = np.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def quakes_near(df, lat, lon, radius_km):
    out = df.assign(distance_km=distance_km(lat, lon, df["latitude"], df["longitude"]).round(0))
    return out[out["distance_km"] <= radius_km].sort_values("distance_km").reset_index(drop=True)


def circle_points(lat, lon, radius_km, n=120):
    d = radius_km / EARTH_RADIUS_KM
    lat1, lon1 = math.radians(lat), math.radians(lon)
    lats, lons = [], []
    for bearing in np.linspace(0, 2 * math.pi, n):
        lat2 = math.asin(math.sin(lat1) * math.cos(d) + math.cos(lat1) * math.sin(d) * math.cos(bearing))
        lon2 = lon1 + math.atan2(math.sin(bearing) * math.sin(d) * math.cos(lat1),
                                 math.cos(d) - math.sin(lat1) * math.sin(lat2))
        lats.append(math.degrees(lat2))
        lons.append((math.degrees(lon2) + 540) % 360 - 180)
    return lats, lons


def tap_grid(step=5):
    lats = np.arange(-90 + step / 2, 90, step)
    lons = np.arange(-180 + step / 2, 180, step)
    lon_grid, lat_grid = np.meshgrid(lons, lats)
    return lat_grid.ravel(), lon_grid.ravel()


# ------------------------------------------------------------------ heatmap --

def heat_cells(df, cell_deg=5, metric="max"):
    if df.empty:
        return pd.DataFrame(columns=["id", "value", "count", "max", "mean"]), {"type": "FeatureCollection", "features": []}

    n_lat, n_lon = math.ceil(180 / cell_deg), math.ceil(360 / cell_deg)
    row = np.minimum(np.floor((df["latitude"] + 90) / cell_deg).astype(int), n_lat - 1)
    col = np.minimum(np.floor((df["longitude"] + 180) / cell_deg).astype(int), n_lon - 1)
    grouped = (df.assign(_row=row, _col=col)
                 .groupby(["_row", "_col"])["mag"].agg(["max", "mean", "count"]).reset_index())
    grouped["id"] = grouped["_row"].astype(str) + "_" + grouped["_col"].astype(str)
    grouped["value"] = grouped["max"] if metric == "max" else grouped["mean"]

    features = []
    for _, r in grouped.iterrows():
        lat0, lon0 = -90 + r["_row"] * cell_deg, -180 + r["_col"] * cell_deg
        lat1, lon1 = min(lat0 + cell_deg, 90), min(lon0 + cell_deg, 180)
        # Clockwise ring: the winding order a sphere-based map (d3-geo) expects for an outer ring.
        ring = [[lon0, lat0], [lon0, lat1], [lon1, lat1], [lon1, lat0], [lon0, lat0]]
        features.append({"type": "Feature", "id": r["id"], "properties": {},
                         "geometry": {"type": "Polygon", "coordinates": [ring]}})
    cells = grouped[["id", "value", "count", "max", "mean"]].reset_index(drop=True)
    return cells, {"type": "FeatureCollection", "features": features}
