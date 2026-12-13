
import os
import re
import unicodedata

import pandas as pd
import geopandas as gpd
import folium


# =====================================================
# 1. CHEMINS DES FICHIERS
# =====================================================

geo_path = "data/geography/togo/tgo_admin2.geojson"

excel_path = (
    "data/input/uploads/"
    "f63b626dacb7408a9c58a1ccbc1d0649.xlsx"
)

output_dir = "data/output/graphs/cartographie"
os.makedirs(output_dir, exist_ok=True)

output_file = os.path.join(
    output_dir,
    "carte_districts_sanitaires.html"
)


# =====================================================
# 2. NORMALISATION DES NOMS
# =====================================================

def normalize_name(value):
    value = str(value).strip().lower()

    value = unicodedata.normalize(
        "NFKD", value
    )

    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    return re.sub(r"\s+", " ", value)


# =====================================================
# 3. CHARGEMENT DES LIMITES GEOGRAPHIQUES
# =====================================================

print("\n=== CHARGEMENT DES PREFECTURES ===")

gdf = gpd.read_file(geo_path)

print("Nombre de préfectures :", len(gdf))


# =====================================================
# 4. CHARGEMENT DES DONNEES EXCEL
# =====================================================

print("\n=== CHARGEMENT DES CONSTATS ===")

data = pd.read_excel(
    excel_path,
    sheet_name="Constats",
    engine="openpyxl"
)

data["district_key"] = (
    data["District sanitaire"]
    .apply(normalize_name)
)

gdf["district_key"] = (
    gdf["adm2_name"]
    .apply(normalize_name)
)


# =====================================================
# 5. AGREGATION DES DONNEES
# =====================================================

summary = (
    data.groupby("district_key")
    .agg(
        nombre_constats=("Constat", "count"),
        formations_sanitaires=(
            "Formation Sanitaire",
            lambda x: ", ".join(
                sorted(x.dropna().astype(str).unique())
            )
        )
    )
    .reset_index()
)

gdf = gdf.merge(
    summary,
    on="district_key",
    how="left"
)
# Conversion des dates et valeurs non natives en texte
for column in gdf.columns:
    if column != "geometry":
        gdf[column] = gdf[column].apply(
            lambda value: (
                value.isoformat()
                if hasattr(value, "isoformat")
                else value
            )
)

gdf["nombre_constats"] = (
    gdf["nombre_constats"]
    .fillna(0)
    .astype(int)
)

gdf["formations_sanitaires"] = (
    gdf["formations_sanitaires"]
    .fillna("Aucune donnée")
)


# =====================================================
# 6. CREATION DE LA CARTE
# =====================================================

print("\n=== CREATION DE LA CARTE ===")

carte = folium.Map(
    location=[8.5, 1.1],
    zoom_start=7,
    tiles=None
)


# =====================================================
# 7. STYLE DES PREFECTURES
# =====================================================

def style_prefecture(feature):

    nombre = feature["properties"]["nombre_constats"]

    if nombre > 0:
        return {
            "fillColor": "#1976D2",
            "color": "#0D47A1",
            "weight": 2,
            "fillOpacity": 0.65
        }

    return {
        "fillColor": "#D9DEE7",
        "color": "#667085",
        "weight": 0.8,
        "fillOpacity": 0.35
    }


# =====================================================
# 8. AJOUT DES PREFECTURES
# =====================================================

folium.GeoJson(
    gdf,
    name="Préfectures du Togo",
    style_function=style_prefecture,
    tooltip=folium.GeoJsonTooltip(
        fields=[
            "adm2_name",
            "adm1_name",
            "nombre_constats"
        ],
        aliases=[
            "Préfecture :",
            "Région :",
            "Nombre de constats :"
        ],
        localize=True
    ),
    popup=folium.GeoJsonPopup(
        fields=[
            "adm2_name",
            "adm1_name",
            "nombre_constats",
            "formations_sanitaires"
        ],
        aliases=[
            "Préfecture :",
            "Région :",
            "Nombre de constats :",
            "Formations sanitaires :"
        ],
        localize=True
    )
).add_to(carte)


# =====================================================
# 9. AJUSTEMENT AUTOMATIQUE DE LA CARTE
# =====================================================

minx, miny, maxx, maxy = gdf.total_bounds

carte.fit_bounds([
    [miny, minx],
    [maxy, maxx]
])

folium.LayerControl().add_to(carte)


# =====================================================
# 10. ENREGISTREMENT
# =====================================================

carte.save(output_file)

print("\n=== RESULTAT ===")
print("Préfectures cartographiées :", len(gdf))
print(
    "Préfectures avec des constats :",
    int((gdf["nombre_constats"] > 0).sum())
)
print("Carte enregistrée :", output_file)

print("\n=== DISTRICTS RAPPROCHES ===")
print(
    gdf[gdf["nombre_constats"] > 0][
        ["adm2_name", "adm1_name", "nombre_constats"]
    ].to_string(index=False)
)

print("\nSUCCES : carte interactive générée.")
