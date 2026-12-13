
import pandas as pd
from pathlib import Path

from engine.cleaner import clean_data
from engine.profiler import profile_data
from engine.statistics import analyze_data
from engine.charts import generate_charts
from engine.interpreter import interpret_data
from engine.report import generate_reports


# ============================================================
# 1. CHARGEMENT DE LA FEUILLE CONSTATS
# ============================================================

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

print("Dimensions :", data.shape)


# ============================================================
# 2. NETTOYAGE
# ============================================================

print("\n=== NETTOYAGE ===")

data_clean, cleaning_report = clean_data(data)

print("Dimensions après nettoyage :", data_clean.shape)


# ============================================================
# 3. PROFILAGE
# ============================================================

print("\n=== PROFILAGE ===")

profile = profile_data(data_clean)


# ============================================================
# 4. STATISTIQUES
# ============================================================

print("\n=== ANALYSE STATISTIQUE ===")

statistics = analyze_data(data_clean, profile)


# ============================================================
# 5. INTERPRETATIONS
# ============================================================

print("\n=== INTERPRETATIONS ===")

interpretations = interpret_data(
    data_clean,
    profile,
    statistics
)


# ============================================================
# 6. GENERATION DES GRAPHIQUES
# ============================================================

print("\n=== GENERATION DES GRAPHIQUES ===")

graph_dir = "data/output/graphs/test_geographique"

graph_files = generate_charts(
    data_clean,
    profile,
    output_dir=graph_dir
)

print("Nombre de graphiques :", len(graph_files))


# ============================================================
# 7. GENERATION DES RAPPORTS
# ============================================================

print("\n=== GENERATION DES RAPPORTS ===")

report_dir = "data/output/reports/test_geographique"

reports = generate_reports(
    data=data_clean,
    profile=profile,
    statistics=statistics,
    cleaning_report=cleaning_report,
    graph_files=graph_files,
    output_dir=report_dir,
    interpretations=interpretations
)


# ============================================================
# 8. VERIFICATION FINALE
# ============================================================

print("\n=== VERIFICATION DES RAPPORTS ===")

for name, path in reports.items():
    print(f"{name} : {path}")

print("\n=== FIN DU TEST ===")
