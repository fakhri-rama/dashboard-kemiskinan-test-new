import json
from pathlib import Path
import pandas as pd


def peta_kemiskinan(df_tahun: pd.DataFrame, geojson_path: str | Path):
    """Return PyDeck map for the selected year. GeoJSON needs a PROVINSI property."""
    import pydeck as pdk

    with open(geojson_path, encoding='utf-8') as f:
        geojson = json.load(f)

    alias = {
        'DAERAH ISTIMEWA YOGYAKARTA': 'DI YOGYAKARTA',
        'KEPULAUAN BANGKA BELITUNG': 'KEP. BANGKA BELITUNG',
        'BANGKA BELITUNG': 'KEP. BANGKA BELITUNG',
        'KEPULAUAN RIAU': 'KEPULAUAN RIAU',
    }
    values = {}
    for _, row in df_tahun.iterrows():
        key = str(row['provinsi']).strip().upper()
        values[alias.get(key, key)] = row['kemiskinan_maret']

    valid = [float(v) for v in values.values() if pd.notna(v)]
    if not valid:
        return None
    low, high = min(valid), max(valid)

    def color(value):
        if pd.isna(value):
            return [165, 174, 184, 170]
        t = 0 if high == low else (float(value) - low) / (high - low)
        return [int(220 - 150*t), int(240 - 150*t), int(255 - 30*t), 210]

    layers = []
    for feature in geojson.get('features', []):
        properties = feature.get('properties', {})
        name = str(properties.get('PROVINSI', '')).strip().upper()
        name = alias.get(name, name)
        value = values.get(name)
        # Tambahkan nilai ke properti agar tooltip menampilkan angka kemiskinan.
        feature['properties']['KEMISKINAN_MARET'] = (
            None if pd.isna(value) else round(float(value), 2)
        )
        feature_collection = {'type': 'FeatureCollection', 'features': [feature]}
        layers.append(pdk.Layer(
            'GeoJsonLayer', data=feature_collection, pickable=True,
            filled=True, stroked=True, get_fill_color=color(value),
            get_line_color=[55, 65, 81, 220], line_width_min_pixels=1,
        ))

    view = pdk.ViewState(latitude=-2.5, longitude=118, zoom=3.4, pitch=0, bearing=0)
    return pdk.Deck(
        layers=layers,
        initial_view_state=view,
        map_style=None,
        tooltip={
            'html': '<b>{PROVINSI}</b><br/>Kemiskinan: {KEMISKINAN_MARET}% ',
            'style': {'backgroundColor': '#1f2937', 'color': 'white'},
        },
    )
