# map_view.py
"""
Map generator for destinations using folium.
If PyQtWebEngine is installed, the HTML can be embedded in the app;
otherwise, it will open in the default browser.
"""

import folium
import webbrowser
import os
import db as dbmod

# approximate coordinates for destinations
DEST_COORDS = {
    "Paris": (48.8566, 2.3522),
    "Tokyo": (35.6895, 139.6917),
    "Jaipur": (26.9124, 75.7873),
    "Bangkok": (13.7563, 100.5018),
    "Dubai": (25.2048, 55.2708),
    "Banff": (51.1784, -115.5708),
    "Bali": (-8.3405, 115.0920),
}

def generate_destination_map(destination_name):
    """
    Generates an HTML map file for a destination.
    Returns path to HTML file.
    """
    coords = DEST_COORDS.get(destination_name)
    if not coords:
        raise ValueError(f"No coordinates found for {destination_name}")

    lat, lon = coords
    fmap = folium.Map(location=[lat, lon], zoom_start=10)
    folium.Marker([lat, lon],
                  tooltip=destination_name,
                  popup=f"<b>{destination_name}</b>").add_to(fmap)

    fname = f"maps/{destination_name.lower()}_map.html"
    os.makedirs("maps", exist_ok=True)
    fmap.save(fname)
    return os.path.abspath(fname)

def open_map_in_browser(html_path):
    """Open a generated HTML map in the default browser."""
    webbrowser.open(f"file://{html_path}")

# test directly
if __name__ == "__main__":
    dname = "Paris"
    path = generate_destination_map(dname)
    print("Map generated at:", path)
    open_map_in_browser(path)
