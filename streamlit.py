# app.py
import streamlit as st
import pandas as pd
from geopy.geocoders import Nominatim
import folium
from streamlit_folium import st_folium
from folium.plugins import MarkerCluster

st.set_page_config(layout="wide", page_title="Simple GIS Dashboard")

# --- Sidebar: Inputs ---
st.sidebar.header("Add a point")
input_type = st.sidebar.radio("Input type", ("Address", "Latitude/Longitude"))
if input_type == "Address":
    address = st.sidebar.text_input("Address", "1600 Amphitheatre Parkway, Mountain View, CA")
else:
    lat = st.sidebar.number_input("Latitude", value=37.4221, format="%.6f")
    lon = st.sidebar.number_input("Longitude", value=-122.0841, format="%.6f")

marker_color = st.sidebar.color_picker("Marker color", "#FF0000")
radius_m = st.sidebar.slider("Circle radius (meters)", 50, 5000, 500, step=50)
label = st.sidebar.text_input("Label", "User point")
add_btn = st.sidebar.button("Add to map")

# --- In-memory store for points (session state) ---
if "points" not in st.session_state:
    st.session_state.points = []  # each item: dict with lat, lon, label, color, radius

# Geocode function
geolocator = Nominatim(user_agent="streamlit-gis-dashboard")

def geocode_address(addr):
    try:
        loc = geolocator.geocode(addr, timeout=10)
        if loc:
            return loc.latitude, loc.longitude
    except Exception as e:
        st.sidebar.error(f"Geocoding error: {e}")
    return None, None

# Add new point when button clicked
if add_btn:
    if input_type == "Address":
        lat_lon = geocode_address(address)
        if lat_lon == (None, None):
            st.sidebar.error("Address not found.")
        else:
            lat, lon = lat_lon
            st.session_state.points.append({"lat": lat, "lon": lon, "label": label, "color": marker_color, "radius": radius_m})
    else:
        st.session_state.points.append({"lat": float(lat), "lon": float(lon), "label": label, "color": marker_color, "radius": radius_m})

# Clear points
if st.sidebar.button("Clear points"):
    st.session_state.points = []

# --- Main layout ---
st.title("Simple GIS Dashboard")

left_col, right_col = st.columns([2, 1])

# Map in left column
with left_col:
    # default center: average of points if any, else a sane default
    if st.session_state.points:
        avg_lat = sum(p["lat"] for p in st.session_state.points) / len(st.session_state.points)
        avg_lon = sum(p["lon"] for p in st.session_state.points) / len(st.session_state.points)
        m = folium.Map(location=[avg_lat, avg_lon], zoom_start=12)
    else:
        m = folium.Map(location=[37.4221, -122.0841], zoom_start=12)

    marker_cluster = MarkerCluster().add_to(m)

    # Add point markers and circles
    for idx, p in enumerate(st.session_state.points):
        folium.Circle(
            location=(p["lat"], p["lon"]),
            radius=p["radius"],
            color=p["color"],
            fill=True,
            fill_opacity=0.2,
            popup=f"{p['label']} (radius {p['radius']} m)"
        ).add_to(m)
        folium.Marker(
            location=(p["lat"], p["lon"]),
            popup=f"{p['label']}",
            icon=folium.Icon(color="blue", icon="info-sign")
        ).add_to(marker_cluster)

    # Add a simple basemap toggle (OpenStreetMap and Stamen Toner)
#    folium.TileLayer("Stamen Toner").add_to(m)
#    folium.TileLayer("OpenStreetMap").add_to(m)
    folium.TileLayer("OpenStreetMap").add_to(m)
    folium.LayerControl().add_to(m)

    # Render folium map in Streamlit
    st_data = st_folium(m, width="100%", height=600)

# Right column: table and summary
with right_col:
    st.subheader("Points")
    if st.session_state.points:
        df = pd.DataFrame(st.session_state.points)
        df.index = range(1, len(df) + 1)
        st.dataframe(df[["lat", "lon", "label", "color", "radius"]])
        st.markdown(f"**Total points:** {len(df)}")
        # simple nearest neighbor example: compute pairwise distances (Haversine)
        def haversine(lat1, lon1, lat2, lon2):
            import math
            R = 6371000.0
            phi1, phi2 = math.radians(lat1), math.radians(lat2)
            dphi = math.radians(lat2 - lat1)
            dlambda = math.radians(lon2 - lon1)
            a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
            return 2*R*math.asin(math.sqrt(a))
        if len(df) >= 2:
            # compute nearest neighbor distances
            distances = []
            for i, r in df.iterrows():
                min_d = min(haversine(r["lat"], r["lon"], o["lat"], o["lon"]) for j,o in df.iterrows() if j!=i)
                distances.append(min_d)
            df["nearest_m"] = distances
            st.markdown("**Nearest neighbor distances (m)**")
            st.dataframe(df[["label", "nearest_m"]].round(1))
    else:
        st.info("No points added yet. Use the sidebar to add an address or coordinates.")

# Footer: quick instructions
st.caption("Add addresses or coordinates in the sidebar. Uses Nominatim (OpenStreetMap) for geocoding.")
