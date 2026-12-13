
from engine.loader import load_data
from engine.cleaner import clean_data, display_cleaning_report
from engine.profiler import profile_data, display_profile
from engine.statistics import analyze_data, display_statistics
from engine.charts import generate_charts
from engine.report import generate_reports
from engine.interpreter import interpret_data, display_interpretations

# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():

    print("=" * 60)
    print("             DATA ANALYTICS ENGINE")
    print("=" * 60)

    fichier = "data/input/test_donnees.xlsx"

    try:

        # 1. CHARGEMENT
        data = load_data(fichier)

        # 2. APERÇU DES DONNÉES ORIGINALES
        print("\n" + "=" * 60)
        print("APERÇU DES DONNÉES ORIGINALES")
        print("=" * 60)

        print(data.head())

        # 3. NETTOYAGE ET NORMALISATION
        data_clean, cleaning_report = clean_data(data)

        # 4. RAPPORT DE NETTOYAGE
        display_cleaning_report(cleaning_report)

        # 5. TYPES APRÈS NORMALISATION
        print("\n" + "=" * 60)
        print("TYPES DES VARIABLES APRÈS NORMALISATION")
        print("=" * 60)

        print(data_clean.dtypes)

        # 6. PROFILAGE
        profile = profile_data(data_clean)

        # 7. AFFICHAGE DU DIAGNOSTIC
        display_profile(profile)

        # 8. ANALYSES STATISTIQUES
        statistics = analyze_data(data_clean, profile)

        # 9. AFFICHAGE DES STATISTIQUES
        display_statistics(statistics)

        # INTERPRÉTATION AUTOMATIQUE
        interpretations = interpret_data(
            data=data_clean,
            profile=profile,
            statistics=statistics
        )

        display_interpretations(interpretations)

        # 10. GÉNÉRATION AUTOMATIQUE DES GRAPHIQUES
        graph_files = generate_charts(
            data_clean,
            profile
        )
        # 11. GÉNÉRATION AUTOMATIQUE DES RAPPORTS

        reports = generate_reports(
            data=data_clean,
            profile=profile,
            statistics=statistics,
            cleaning_report=cleaning_report,
            graph_files=graph_files,
            interpretations=interpretations
        )

        # 11. BILAN FINAL
        print("\n" + "=" * 60)
        print("ANALYSE TERMINÉE AVEC SUCCÈS")
        print("=" * 60)

        print(f"\nFichier analysé : {fichier}")
        print(f"Nombre de lignes : {len(data_clean):,}")
        print(f"Nombre de colonnes : {len(data_clean.columns):,}")
        print(f"Nombre de graphiques : {len(graph_files)}")

        print("\nGraphiques enregistrés dans :")
        print("data/output/graphs/")
        print("\nRapports générés :")

        for format_name, report_path in reports.items():
            print(f"{format_name.upper()} : {report_path}")

    except FileNotFoundError as e:

        print("\nERREUR : FICHIER INTROUVABLE")
        print("-" * 60)
        print(str(e))

    except ValueError as e:

        print("\nERREUR : FORMAT OU DONNÉES NON VALIDES")
        print("-" * 60)
        print(str(e))

    except Exception as e:

        print("\nERREUR INATTENDUE")
        print("-" * 60)
        print(f"{type(e).__name__} : {e}")


# ============================================================
# POINT D'ENTRÉE
# ============================================================

if __name__ == "__main__":
    main()
