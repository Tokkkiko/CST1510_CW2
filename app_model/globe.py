"""
globe.py - the interactive earthquake globe for the Data page.

Use it from any page:
    from app_model.globe import show_earthquake_globe
    show_earthquake_globe(conn)

How "tap anywhere" works: plotly only reports clicks on DATA POINTS, not on empty globe. So the
figure also contains an invisible grid of points covering the whole Earth (quakes.tap_grid).
Clicking near any spot hits the nearest invisible point, and we search for quakes around it.
"""

import inspect
import math

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from app_model.quakes import circle_points, heat_cells, load_quakes, quakes_near, tap_grid

COLORSCALE = "YlOrRd"
HEAT, GRID, DOTS, NEAR, RING, PIN = range(6)


def _stretch(func):
    if "width" in inspect.signature(func).parameters:
        return {"width": "stretch"}
    return {"use_container_width": True}


def build_globe(shown, cells, geojson, tap, nearby, radius_km, show_heat, show_dots,
                heat_title, cmin, cmax, view, view_key):
    grid_lat, grid_lon = tap_grid(5)
    fig = go.Figure()

    fig.add_trace(go.Choropleth(
        geojson=geojson, locations=list(cells["id"]), z=list(cells["value"]), featureidkey="id",
        colorscale=COLORSCALE, zmin=cmin, zmax=cmax, marker_opacity=0.8,
        marker_line_width=0.3, marker_line_color="rgba(0,0,0,0.35)",
        text=[f"{int(c)} quake(s) - strongest M{mx:.1f}, average M{mn:.1f}"
              for c, mx, mn in zip(cells["count"], cells["max"], cells["mean"])],
        hovertemplate="%{text}<extra></extra>",
        colorbar=dict(title=heat_title, thickness=14, len=0.6),
        showscale=show_heat, visible=show_heat))

    fig.add_trace(go.Scattergeo(
        lat=grid_lat, lon=grid_lon, mode="markers", hoverinfo="none", showlegend=False,
        marker=dict(size=16, opacity=0, color="rgba(0,0,0,0)"),
        selected=dict(marker=dict(opacity=0)), unselected=dict(marker=dict(opacity=0))))

    sizes = np.clip((shown["mag"] - 1.5) * 3.2 + 4, 4, 28)
    fig.add_trace(go.Scattergeo(
        lat=shown["latitude"], lon=shown["longitude"], mode="markers", showlegend=False,
        marker=dict(size=sizes, color=shown["mag"], colorscale=COLORSCALE, cmin=cmin, cmax=cmax, opacity=0.9,
                    line=dict(width=0.6, color="rgba(255,255,255,0.7)"),
                    showscale=show_dots and not show_heat, colorbar=dict(title="Magnitude", thickness=14, len=0.6)),
        selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=0.9)),
        customdata=np.stack([shown["place"], shown["depth_km"].fillna(-1), shown["time"].astype(str)], axis=-1),
        hovertemplate="<b>M%{marker.color:.1f}</b> - %{customdata[0]}<br>"
                      "Depth: %{customdata[1]:.0f} km<br>%{customdata[2]}<extra></extra>",
        visible=show_dots))

    # 3, 4, 5 - what you tapped: quakes inside the ring, the ring itself, and a pin at the centre
    has_tap = tap is not None
    fig.add_trace(go.Scattergeo(
        lat=nearby["latitude"] if has_tap else [], lon=nearby["longitude"] if has_tap else [],
        mode="markers", hoverinfo="skip", showlegend=False,
        marker=dict(size=(np.clip((nearby["mag"] - 1.5) * 3.2 + 4, 4, 28) + 7) if has_tap else 10,
                    color="rgba(0,0,0,0)", line=dict(width=2, color="white"))))
    ring_lat, ring_lon = circle_points(*tap, radius_km) if has_tap else ([], [])
    fig.add_trace(go.Scattergeo(lat=ring_lat, lon=ring_lon, mode="lines", hoverinfo="skip", showlegend=False,
                                line=dict(width=2, color="white", dash="dot")))
    fig.add_trace(go.Scattergeo(lat=[tap[0]] if has_tap else [], lon=[tap[1]] if has_tap else [],
                                mode="markers", hoverinfo="skip", showlegend=False,
                                marker=dict(symbol="star", size=16, color="white", line=dict(width=1, color="black"))))

    fig.update_geos(
        projection_type="orthographic", projection_rotation=dict(lon=view[1], lat=view[0]),
        showocean=True, oceancolor="#0e2a47", showland=True, landcolor="#3b4a3c",
        showcoastlines=True, coastlinecolor="rgba(255,255,255,0.45)",
        showcountries=True, countrycolor="rgba(255,255,255,0.18)", showframe=False, bgcolor="rgba(0,0,0,0)",
        lataxis_showgrid=True, lonaxis_showgrid=True,
        lataxis_gridcolor="rgba(255,255,255,0.10)", lonaxis_gridcolor="rgba(255,255,255,0.10)")
    fig.update_layout(height=640, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      clickmode="event+select", showlegend=False,
                      uirevision=view_key)     # same value = keep the user's rotation; new value = re-centre
    return fig


def _tapped_spot(state):
    try:
        points = state["selection"]["points"]
    except (KeyError, TypeError):
        return None
    for point in reversed(points):               # choropleth taps have no lat/lon and are skipped
        if point.get("lat") is not None and point.get("lon") is not None:
            return float(point["lat"]), float(point["lon"])
    return None


def show_earthquake_globe(conn):
    st.subheader("Earthquake globe")
    df, note = load_quakes(conn)
    if df is None or df.empty:
        st.info(note or "No earthquake rows found. Run fetch_data.py and then load_data.py.")
        return
    if note:
        st.caption(note)

    # ---- controls ----
    lo, hi = math.floor(df["mag"].min() * 10) / 10, math.ceil(df["mag"].max() * 10) / 10
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        min_mag = st.slider("Minimum magnitude", lo, hi, lo, 0.1) if hi > lo else lo
    with c2:
        metric_label = st.radio("Heatmap shows", ["Strongest quake", "Average magnitude"])
    with c3:
        cell = st.select_slider("Heatmap cell size (degrees)", options=[2, 3, 5, 8, 10], value=5)
    with c4:
        radius_km = st.slider("Tap radius (km)", 100, 3000, 500, 50)
    t1, t2, _ = st.columns([1, 1, 3])
    show_heat = t1.checkbox("Heatmap", value=True)
    show_dots = t2.checkbox("Earthquake dots", value=True)

    shown = df[df["mag"] >= min_mag].reset_index(drop=True)
    if shown.empty:
        st.info("No earthquakes at or above that magnitude.")
        return
    metric = "max" if metric_label == "Strongest quake" else "mean"
    cells, geojson = heat_cells(shown, cell, metric)

    # ---- what was tapped? (read BEFORE drawing, so the globe can show it straight away) ----
    nonce = st.session_state.setdefault("globe_nonce", 0)
    chart_key = f"quake_globe_{nonce}_{min_mag}_{metric}_{cell}"   # a new key = a fresh selection
    spot = _tapped_spot(st.session_state.get(chart_key))
    if spot is not None:
        st.session_state["globe_tap"] = spot
    tap = st.session_state.get("globe_tap")

    nearby = quakes_near(shown, tap[0], tap[1], radius_km) if tap else shown.iloc[0:0]
    if tap:
        view, view_key = tap, f"tap-{tap[0]:.2f}-{tap[1]:.2f}"
    else:
        strongest = shown.loc[shown["mag"].idxmax()]
        view, view_key = (strongest["latitude"], strongest["longitude"]), "start"

    fig = build_globe(shown, cells, geojson, tap, nearby, radius_km, show_heat, show_dots,
                      "Magnitude", math.floor(df["mag"].min()), math.ceil(df["mag"].max()), view, view_key)
    st.plotly_chart(fig, key=chart_key, on_select="rerun", selection_mode="points", **_stretch(st.plotly_chart))
    st.caption("Drag to spin the globe. Tap anywhere on it (or on a dot) to list the earthquakes around that spot. "
               "Dots: colour and size show magnitude.")

    # ---- results for the tapped spot ----
    if not tap:
        st.info("Tap the globe to see where earthquakes happened around a place.")
        return
    left, mid, right = st.columns(3)
    left.metric("Tapped spot", f"{tap[0]:.1f}°, {tap[1]:.1f}°")
    mid.metric(f"Earthquakes within {radius_km} km", len(nearby))
    right.metric("Strongest nearby", f"M{nearby['mag'].max():.1f}" if len(nearby) else "-")
    if len(nearby):
        columns = [c for c in ("time", "place", "mag", "depth_km", "distance_km") if c in nearby.columns]
        st.dataframe(nearby[columns], hide_index=True, **_stretch(st.dataframe))
    else:
        st.write("No earthquakes in the data within that radius. Try a larger radius or tap somewhere else.")
    if st.button("Clear tapped spot"):
        st.session_state["globe_tap"] = None
        st.session_state["globe_nonce"] = nonce + 1
        st.rerun()