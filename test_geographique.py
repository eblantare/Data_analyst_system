
import pandas as pd

from engine.cleaner import clean_data
from engine.profiler import profile_data
from engine.charts import generate_charts


# 1. Charger la feuille Constats
fichier = (
    "data/input/uploads/"
    "f63b626dacb7408a9c58a1ccbc1d0649.xlsx"
)

print("\n=== CHARGEMENT DES DONNEES ===")

data = pd.read_excel(
    fichier,
    sheet_name="Constats",
    engine="openpyxl"
)

print("Dimensions initiales :", data.shape)


# 2. Nettoyer les données
print("\n=== NETTOYAGE ===")

data_clean, cleaning_report = clean_data(data)

print("Dimensions après nettoyage :", data_clean.shape)


# 3. Effectuer le profilage
print("\n=== PROFILAGE ===")

profile = profile_data(data_clean)


# 4. Identifier les variables géographiques
geographic_columns = [
    variable["name"]
    for variable in profile.get("variables", [])
    if variable["type"] == "géographique"
]

print("\n=== VARIABLES GEOGRAPHIQUES DETECTEES ===")

for column in geographic_columns:
    print("-", column)


# 5. Générer les graphiques
print("\n=== GENERATION DES GRAPHIQUES ===")

graph_files = generate_charts(
    data_clean,
    profile,
    output_dir="data/output/graphs/test_geographique"
)


# 6. Afficher le bilan
print("\n=== BILAN FINAL ===")

print("Variables géographiques :", len(geographic_columns))
print("Graphiques générés :", len(graph_files))

print(
    "Dossier de sortie : "
    "data/output/graphs/test_geographique"
)
