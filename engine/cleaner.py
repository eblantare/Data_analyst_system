
import pandas as pd

from engine.profiler import detect_variable_type


def clean_data(data: pd.DataFrame):
    """
    Effectue un premier nettoyage prudent des données.

    Opérations :
    - Copie du DataFrame original.
    - Nettoyage des espaces dans les noms de colonnes.
    - Nettoyage des espaces dans les cellules textuelles.
    - Conversion des chaînes vides en valeurs manquantes.
    - Conversion des variables temporelles en datetime.

    Aucune ligne n'est supprimée.
    Aucune valeur manquante n'est imputée.
    """

    cleaned = data.copy()

    report = {
        "columns_renamed": 0,
        "spaces_cleaned": 0,
        "empty_values_converted": 0,
        "dates_converted": [],
    }

    # ---------------------------------------------------------
    # 1. Nettoyage des noms de colonnes
    # ---------------------------------------------------------

    original_columns = list(cleaned.columns)

    cleaned.columns = [
        str(column).strip()
        for column in cleaned.columns
    ]

    report["columns_renamed"] = sum(
        old != new
        for old, new in zip(original_columns, cleaned.columns)
    )

    # Éviter les noms de colonnes devenus identiques
    if cleaned.columns.duplicated().any():
        raise ValueError(
            "Le nettoyage a créé des noms de colonnes identiques. "
            "Veuillez vérifier les noms des variables."
        )

    # ---------------------------------------------------------
    # 2. Nettoyage des variables textuelles
    # ---------------------------------------------------------

    for column in cleaned.columns:

        serie = cleaned[column]

        if (
            pd.api.types.is_object_dtype(serie)
            or pd.api.types.is_string_dtype(serie)
        ):

            # Nombre de valeurs avant nettoyage
            before = serie.copy()

            # Suppression des espaces au début et à la fin
            cleaned[column] = serie.map(
                lambda value: value.strip()
                if isinstance(value, str)
                else value
            )

            report["spaces_cleaned"] += sum(
                isinstance(old, str)
                and old != new
                for old, new in zip(before, cleaned[column])
            )

            # Conversion des chaînes vides en valeurs manquantes
            empty_mask = cleaned[column].map(
                lambda value: isinstance(value, str)
                and value == ""
            )

            report["empty_values_converted"] += int(
                empty_mask.sum()
            )

            cleaned.loc[empty_mask, column] = pd.NA

    # ---------------------------------------------------------
    # 3. Détection et conversion des dates
    # ---------------------------------------------------------

    for column in cleaned.columns:

        if detect_variable_type(cleaned[column]) == "temporelle":

            converted = pd.to_datetime(
                cleaned[column],
                errors="coerce",
                format="mixed"
            )

            cleaned[column] = converted

            report["dates_converted"].append(column)

    return cleaned, report


def display_cleaning_report(report: dict):
    """
    Affiche le rapport de nettoyage.
    """

    print("\n" + "=" * 60)
    print("RAPPORT DE NORMALISATION ET DE NETTOYAGE")
    print("=" * 60)

    print(
        f"Noms de colonnes corrigés : "
        f"{report['columns_renamed']}"
    )

    print(
        f"Espaces nettoyés : "
        f"{report['spaces_cleaned']}"
    )

    print(
        f"Cellules vides converties : "
        f"{report['empty_values_converted']}"
    )

    print("\nVariables temporelles converties :")

    if report["dates_converted"]:

        for column in report["dates_converted"]:
            print(f"  - {column}")

    else:
        print("  Aucune")
