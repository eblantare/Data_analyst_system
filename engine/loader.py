
from pathlib import Path
import pandas as pd


# ============================================================
# FORMATS PRIS EN CHARGE
# ============================================================

SUPPORTED_EXTENSIONS = {
    ".xlsx": "Excel",
    ".xls": "Excel",
    ".csv": "CSV",
}


# ============================================================
# VALIDATION DU FICHIER
# ============================================================

def validate_file(file_path):
    """
    Vérifie l'existence et le format du fichier.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Le fichier n'existe pas : {file_path}"
        )

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Format non supporté : {extension}. "
            f"Formats acceptés : "
            f"{', '.join(SUPPORTED_EXTENSIONS.keys())}"
        )

    return file_path, extension


# ============================================================
# INSPECTION DES FEUILLETS EXCEL
# ============================================================

def inspect_excel_sheets(file_path):
    """
    Détecte tous les feuillets d'un classeur Excel.

    Retourne une liste contenant :
    - le nom du feuillet ;
    - le nombre de lignes ;
    - le nombre de colonnes.
    """

    file_path, extension = validate_file(file_path)

    if extension not in [".xlsx", ".xls"]:
        raise ValueError(
            "L'inspection des feuillets est réservée aux fichiers Excel."
        )

    sheets_info = []

    try:
        with pd.ExcelFile(file_path) as excel:

            for sheet_name in excel.sheet_names:

                data = pd.read_excel(
                    excel,
                    sheet_name=sheet_name
                )

                sheets_info.append({
                    "name": sheet_name,
                    "rows": int(data.shape[0]),
                    "columns": int(data.shape[1]),
                })

    except Exception as error:
        raise ValueError(
            f"Impossible d'inspecter le classeur Excel : {error}"
        ) from error

    return sheets_info


# ============================================================
# CHARGEMENT DES DONNÉES
# ============================================================

def load_data(file_path, sheet_name=None):
    """
    Charge un fichier Excel ou CSV.

    Parameters
    ----------
    file_path : str ou Path
        Chemin du fichier à analyser.

    sheet_name : str, optional
        Nom du feuillet Excel à charger.
        Si None, le premier feuillet est chargé.

    Returns
    -------
    pandas.DataFrame
        Données chargées.
    """

    file_path, extension = validate_file(file_path)

    print("\n" + "=" * 60)
    print("CHARGEMENT DES DONNÉES")
    print("=" * 60)

    print(f"Fichier : {file_path.name}")
    print(f"Format  : {SUPPORTED_EXTENSIONS[extension]}")

    try:

        if extension in [".xlsx", ".xls"]:

            with pd.ExcelFile(file_path) as excel:

                available_sheets = excel.sheet_names

                if not available_sheets:
                    raise ValueError(
                        "Le classeur Excel ne contient aucun feuillet."
                    )

                if sheet_name is None:
                    selected_sheet = available_sheets[0]

                else:
                    if sheet_name not in available_sheets:
                        raise ValueError(
                            f"Le feuillet '{sheet_name}' est introuvable. "
                            f"Feuillets disponibles : "
                            f"{', '.join(available_sheets)}"
                        )

                    selected_sheet = sheet_name

                data = pd.read_excel(
                    excel,
                    sheet_name=selected_sheet
                )

                print(f"Feuillet : {selected_sheet}")

        elif extension == ".csv":

            if sheet_name is not None:
                raise ValueError(
                    "Le paramètre sheet_name ne s'applique pas aux fichiers CSV."
                )

            data = pd.read_csv(file_path)

        else:
            raise ValueError(
                "Format de fichier non pris en charge."
            )

    except Exception as error:

        if isinstance(error, ValueError):
            raise

        raise ValueError(
            f"Erreur pendant le chargement des données : {error}"
        ) from error

    if data.empty:
        raise ValueError(
            "Le feuillet sélectionné ne contient aucune donnée exploitable."
        )

    print("\nChargement terminé.")
    print(f"Nombre de lignes    : {data.shape[0]:,}")
    print(f"Nombre de colonnes  : {data.shape[1]:,}")

    return data
