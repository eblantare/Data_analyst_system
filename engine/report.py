
from pathlib import Path
from datetime import datetime
import json

import pandas as pd
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from docx import Document
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as PDFImage,
    PageBreak
)
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.drawing.image import Image as ExcelImage


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_OUTPUT_DIR = Path("data/output/reports")

REPORT_TITLE = "RAPPORT AUTOMATIQUE D'ANALYSE DES DONNÉES"


# ============================================================
# OUTILS GÉNÉRAUX
# ============================================================

def make_output_directory(output_dir):
    """Crée le dossier de sortie si nécessaire."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    return output_dir


def safe_value(value):
    """Convertit les valeurs en objets compatibles avec les rapports."""

    if value is None:
        return ""

    if isinstance(value, dict):
        return json.dumps(
            value,
            ensure_ascii=False,
            default=str
        )

    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(item) for item in value)

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    if isinstance(value, (pd.Timestamp, datetime)):
        return value.strftime("%Y-%m-%d %H:%M:%S")

    return str(value)


def flatten_data(obj, prefix=""):
    """
    Transforme les dictionnaires et listes imbriqués
    en lignes simples : variable / résultat.
    """

    rows = []

    if isinstance(obj, dict):

        for key, value in obj.items():

            new_prefix = (
                f"{prefix}.{key}" if prefix else str(key)
            )

            rows.extend(
                flatten_data(value, new_prefix)
            )

    elif isinstance(obj, (list, tuple)):

        for index, value in enumerate(obj):

            new_prefix = f"{prefix}[{index}]"

            rows.extend(
                flatten_data(value, new_prefix)
            )

    else:

        rows.append({
            "Élément": prefix,
            "Valeur": safe_value(obj)
        })

    return rows



def profile_to_rows(profile):
    """
    Organise les informations du profilage en sections lisibles.
    """

    variables = profile.get("variables", [])

    rows = {
        "general": [
            ["Nombre de lignes", profile.get("rows", 0)],
            ["Nombre de variables", profile.get("columns", 0)],
            ["Valeurs manquantes", profile.get("missing_values", 0)],
            ["Lignes dupliquées", profile.get("duplicates", 0)]
        ],
        "variables": [],
        "numeric": [],
        "categorical": [],
        "temporal": []
    }

    for variable in variables:

        name = variable.get("name", "Variable")
        var_type = variable.get("type", "Non déterminé")

        rows["variables"].append([
            name,
            var_type,
            variable.get("unique", 0),
            variable.get("missing", 0)
        ])

        if var_type == "numérique":

            rows["numeric"].append([
                name,
                variable.get("min", ""),
                variable.get("max", ""),
                variable.get("mean", ""),
                variable.get("median", ""),
                variable.get("std", "")
            ])

        elif var_type == "catégorielle":

            modalities = variable.get("modalities", {})

            if isinstance(modalities, dict):

                for modality, count in modalities.items():

                    rows["categorical"].append([
                        name,
                        str(modality),
                        count
                    ])

        elif var_type == "temporelle":

            rows["temporal"].append([
                name,
                variable.get("min_date", ""),
                variable.get("max_date", ""),
                variable.get(
                    "unique_dates",
                    variable.get("unique", 0)
                )
            ])

    return rows


def create_profile_sheet(workbook, profile):
    """
    Crée une feuille Excel de profilage structurée et professionnelle.

    Sections :
    1. Informations générales
    2. Profil général des variables
    3. Statistiques des variables numériques
    4. Répartition des variables catégorielles
    5. Informations temporelles

    Les résultats proviennent directement de profiler.py.
    Aucune statistique n'est recalculée ici.
    """

    # ========================================================
    # 1. INITIALISATION
    # ========================================================

    if "Profilage" in workbook.sheetnames:
        del workbook["Profilage"]

    ws = workbook.create_sheet("Profilage")

    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 90
    ws.sheet_properties.tabColor = "4472C4"

    profile = profile or {}

    sections = profile_to_rows(profile)

    # ========================================================
    # 2. COULEURS ET STYLES
    # ========================================================

    dark_blue = "24476B"
    medium_blue = "4472C4"
    light_blue = "D9EAF7"
    light_grey = "F2F5F8"
    white = "FFFFFF"
    dark_grey = "333333"

    title_fill = PatternFill(
        fill_type="solid",
        fgColor=dark_blue
    )

    section_fill = PatternFill(
        fill_type="solid",
        fgColor=light_blue
    )

    header_fill = PatternFill(
        fill_type="solid",
        fgColor=medium_blue
    )

    alternating_fill = PatternFill(
        fill_type="solid",
        fgColor=light_grey
    )

    title_font = Font(
        name="Arial",
        size=16,
        bold=True,
        color=white
    )

    section_font = Font(
        name="Arial",
        size=11,
        bold=True,
        color=dark_blue
    )

    header_font = Font(
        name="Arial",
        size=10,
        bold=True,
        color=white
    )

    normal_font = Font(
        name="Arial",
        size=10,
        color=dark_grey
    )

    center_alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True
    )

    left_alignment = Alignment(
        horizontal="left",
        vertical="center",
        wrap_text=True
    )

    top_alignment = Alignment(
        horizontal="left",
        vertical="top",
        wrap_text=True
    )

    # ========================================================
    # 3. FONCTION DE NORMALISATION DES VALEURS
    # ========================================================

    def normalize_value(value):
        """
        Prépare les valeurs pour leur insertion dans Excel.
        Préserve les types numériques et les dates.
        """

        if value is None:
            return None

        if isinstance(value, (dict, list, tuple, set)):
            return safe_value(value)

        try:
            if pd.isna(value):
                return None
        except (TypeError, ValueError):
            pass

        if hasattr(value, "item") and not isinstance(
            value,
            (str, bytes)
        ):
            try:
                value = value.item()
            except (ValueError, TypeError):
                pass

        return value

    # ========================================================
    # 4. TITRE PRINCIPAL
    # ========================================================

    ws.merge_cells("A1:F1")

    ws["A1"] = "PROFILAGE ET DIAGNOSTIC DES DONNÉES"

    ws["A1"].font = title_font
    ws["A1"].fill = title_fill
    ws["A1"].alignment = center_alignment

    ws.row_dimensions[1].height = 34

    # ========================================================
    # 5. SOUS-TITRE
    # ========================================================

    ws.merge_cells("A2:F2")

    ws["A2"] = (
        f"Observations : {profile.get('rows', 0)} | "
        f"Variables : {profile.get('columns', 0)} | "
        f"Valeurs manquantes : "
        f"{profile.get('missing_values', 0)}"
    )

    ws["A2"].font = Font(
        name="Arial",
        size=10,
        italic=True,
        color="666666"
    )

    ws["A2"].alignment = center_alignment

    ws.row_dimensions[2].height = 25

    current_row = 4

    # ========================================================
    # 6. FONCTION INTERNE D'AJOUT DE SECTION
    # ========================================================

    def add_section(
        title,
        headers,
        data,
        number_formats=None
    ):
        """
        Ajoute une section avec titre, en-têtes et données.

        Les cellules utilisent le retour automatique à la ligne.
        """

        nonlocal current_row

        number_formats = number_formats or {}

        column_count = len(headers)

        # ----------------------------------------------------
        # TITRE DE SECTION
        # ----------------------------------------------------

        ws.merge_cells(
            start_row=current_row,
            start_column=1,
            end_row=current_row,
            end_column=column_count
        )

        section_cell = ws.cell(
            current_row,
            1,
            title
        )

        section_cell.font = section_font
        section_cell.fill = section_fill
        section_cell.alignment = left_alignment

        ws.row_dimensions[current_row].height = 25

        current_row += 1

        # ----------------------------------------------------
        # EN-TÊTES
        # ----------------------------------------------------

        for col, header in enumerate(headers, start=1):

            cell = ws.cell(
                current_row,
                col,
                header
            )

            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_alignment

        ws.row_dimensions[current_row].height = 30

        current_row += 1

        # ----------------------------------------------------
        # ABSENCE DE DONNÉES
        # ----------------------------------------------------

        if not data:

            ws.merge_cells(
                start_row=current_row,
                start_column=1,
                end_row=current_row,
                end_column=column_count
            )

            cell = ws.cell(
                current_row,
                1,
                "Aucune information disponible."
            )

            cell.font = normal_font
            cell.alignment = left_alignment

            ws.row_dimensions[current_row].height = 25

            current_row += 1

        # ----------------------------------------------------
        # DONNÉES
        # ----------------------------------------------------

        else:

            for row in data:

                longest_text = 0

                for col in range(1, column_count + 1):

                    value = (
                        row[col - 1]
                        if col <= len(row)
                        else ""
                    )

                    value = normalize_value(value)

                    cell = ws.cell(
                        current_row,
                        col,
                        value
                    )

                    cell.font = normal_font

                    if isinstance(value, (int, float)) and not isinstance(
                        value,
                        bool
                    ):

                        cell.alignment = center_alignment

                    else:

                        cell.alignment = left_alignment

                    # ----------------------------------------
                    # FORMATS NUMÉRIQUES
                    # ----------------------------------------

                    if col - 1 in number_formats:

                        cell.number_format = number_formats[
                            col - 1
                        ]

                    # ----------------------------------------
                    # ALTERNANCE DES COULEURS
                    # ----------------------------------------

                    if current_row % 2 == 0:

                        cell.fill = alternating_fill

                    # ----------------------------------------
                    # MESURE DU CONTENU
                    # ----------------------------------------

                    longest_text = max(
                        longest_text,
                        len(str(value)) if value is not None else 0
                    )

                # --------------------------------------------
                # HAUTEUR DES LIGNES
                # --------------------------------------------

                estimated_lines = max(
                    1,
                    (longest_text // 55) + 1
                )

                ws.row_dimensions[current_row].height = min(
                    max(22, estimated_lines * 17),
                    75
                )

                current_row += 1

        # Espacement entre sections
        current_row += 2

    # ========================================================
    # 7. INFORMATIONS GÉNÉRALES
    # ========================================================

    add_section(
        "1. INFORMATIONS GÉNÉRALES",
        [
            "Indicateur",
            "Résultat"
        ],
        sections.get("general", [])
    )

    # ========================================================
    # 8. PROFIL GÉNÉRAL DES VARIABLES
    # ========================================================

    add_section(
        "2. PROFIL GÉNÉRAL DES VARIABLES",
        [
            "Variable",
            "Type",
            "Valeurs distinctes",
            "Valeurs manquantes"
        ],
        sections.get("variables", []),
        number_formats={
            2: "#,##0",
            3: "#,##0"
        }
    )

    # ========================================================
    # 9. STATISTIQUES NUMÉRIQUES
    # ========================================================

    add_section(
        "3. STATISTIQUES DES VARIABLES NUMÉRIQUES",
        [
            "Variable",
            "Minimum",
            "Maximum",
            "Moyenne",
            "Médiane",
            "Écart-type"
        ],
        sections.get("numeric", []),
        number_formats={
            1: "#,##0.00",
            2: "#,##0.00",
            3: "#,##0.00",
            4: "#,##0.00",
            5: "#,##0.00"
        }
    )

    # ========================================================
    # 10. VARIABLES CATÉGORIELLES
    # ========================================================

    add_section(
        "4. RÉPARTITION DES VARIABLES CATÉGORIELLES",
        [
            "Variable",
            "Modalité",
            "Effectif"
        ],
        sections.get("categorical", []),
        number_formats={
            2: "#,##0"
        }
    )

    # ========================================================
    # 11. VARIABLES TEMPORELLES
    # ========================================================

    add_section(
        "5. INFORMATIONS TEMPORELLES",
        [
            "Variable",
            "Première date",
            "Dernière date",
            "Nombre de dates"
        ],
        sections.get("temporal", []),
        number_formats={
            3: "#,##0"
        }
    )

    # ========================================================
    # 12. NOTE MÉTHODOLOGIQUE
    # ========================================================

    current_row += 1

    ws.merge_cells(
        start_row=current_row,
        start_column=1,
        end_row=current_row,
        end_column=6
    )

    note_title = ws.cell(
        current_row,
        1,
        "NOTE MÉTHODOLOGIQUE"
    )

    note_title.font = Font(
        name="Arial",
        size=10,
        bold=True,
        color=white
    )

    note_title.fill = title_fill
    note_title.alignment = left_alignment

    current_row += 1

    note_text = (
        "Le profilage décrit la structure du jeu de données, "
        "les types de variables, les valeurs distinctes, "
        "les valeurs manquantes et les caractéristiques "
        "des variables numériques, catégorielles et temporelles. "
        "Ces résultats constituent un diagnostic descriptif "
        "et ne remplacent pas la validation métier des données."
    )

    ws.merge_cells(
        start_row=current_row,
        start_column=1,
        end_row=current_row,
        end_column=6
    )

    note_cell = ws.cell(
        current_row,
        1,
        note_text
    )

    note_cell.font = normal_font
    note_cell.fill = PatternFill(
        fill_type="solid",
        fgColor=light_blue
    )

    note_cell.alignment = top_alignment

    ws.row_dimensions[current_row].height = 55

    current_row += 1

    # ========================================================
    # 13. LARGEURS DES COLONNES
    # ========================================================

    widths = {
        "A": 36,
        "B": 25,
        "C": 22,
        "D": 22,
        "E": 18,
        "F": 20
    }

    for column, width in widths.items():

        ws.column_dimensions[column].width = width

    # ========================================================
    # 14. PARAMÈTRES D'AFFICHAGE
    # ========================================================

    ws.freeze_panes = "A4"

    ws.sheet_view.showGridLines = False

    # ========================================================
    # 15. PARAMÈTRES D'IMPRESSION
    # ========================================================

    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0

    ws.page_setup.orientation = "landscape"

    ws.page_setup.paperSize = ws.PAPERSIZE_A4

    ws.print_title_rows = "1:2"

    ws.print_area = f"A1:F{current_row}"

    return ws

def interpretations_to_rows(interpretations):
    """
    Organise les interprétations automatiques par grandes sections.

    Cette structure est commune aux rapports Word, PDF et Excel.
    Le contenu produit par interpreter.py est conservé tel quel.
    """

    sections = {
    "quality": "Qualité des données",
    "numeric": "Variables numériques",
    "categorical": "Variables catégorielles",
    "geographic": "Variables géographiques",
    "temporal": "Évolutions temporelles",
    "correlations": "Corrélations",
    "text": "Analyse textuelle"
    }

    result = {}

    if not interpretations:
        return result

    for key, title in sections.items():

        observations = interpretations.get(key, [])

        if observations is None:
            observations = []

        if not isinstance(observations, (list, tuple)):
            observations = [observations]

        cleaned_observations = []

        for observation in observations:

            if observation is None:
                continue

            text = str(observation).strip()

            if text:
                cleaned_observations.append(text)

        if cleaned_observations:
            result[title] = cleaned_observations

    return result



def statistics_to_report_sections(statistics):
    """
    Prépare les statistiques pour les rapports Word et PDF.

    Ne recalcule aucune statistique : utilise uniquement
    les résultats déjà produits par statistics.py.
    """

    statistics = statistics or {}

    numeric = statistics.get("numeric", {}) or {}
    categorical = statistics.get("categorical", {}) or {}
    crossed = statistics.get("crossed", {}) or {}
    temporal = statistics.get("temporal", {}) or {}
    correlations = statistics.get("correlations", {}) or {}

    sections = {
        "numeric": {
            "title": "4.1 Statistiques descriptives des variables numériques",
            "headers": [
                "Variable", "N", "Somme", "Moyenne",
                "Médiane", "Minimum", "Maximum",
                "Écart-type", "Type sémantique"
            ],
            "rows": []
        },
        "categorical": {
            "title": "4.2 Répartition des variables catégorielles",
            "headers": [
                "Variable", "N total", "Modalité",
                "Effectif", "Pourcentage"
            ],
            "rows": []
        },
        "crossed": {
            "title": "4.3 Analyses croisées",
            "headers": [
                "Analyse", "Modalité", "N", "Somme",
                "Moyenne", "Médiane", "Minimum",
                "Maximum", "Type sémantique"
            ],
            "rows": []
        },
        "temporal": {
            "title": "4.4 Analyses temporelles",
            "headers": [
                "Variable", "Période", "N", "Somme",
                "Moyenne", "Médiane", "Minimum",
                "Maximum", "Type sémantique"
            ],
            "rows": []
        },
        "correlations": {
            "title": "4.5 Corrélations entre variables numériques",
            "headers": [
                "Variable 1", "Variable 2",
                "Coefficient de corrélation", "N"
            ],
            "rows": []
        },
        "methodological": {
            "title": "4.6 Notes méthodologiques",
            "headers": [
                "Élément analysé",
                "Type sémantique",
                "Valeurs répétées",
                "Précaution d'interprétation"
            ],
            "rows": []
        }
    }

    def value_or_blank(value):
        if value is None:
            return ""

        try:
            if pd.isna(value):
                return ""
        except (TypeError, ValueError):
            pass

        return safe_value(value)

    def get_stat(values, key):
        if not isinstance(values, dict):
            return ""
        return value_or_blank(values.get(key))

    # --------------------------------------------------------
    # 4.1 STATISTIQUES NUMÉRIQUES
    # --------------------------------------------------------

    for variable, values in numeric.items():

        if not isinstance(values, dict):
            continue

        sections["numeric"]["rows"].append([
            str(variable),
            get_stat(values, "count"),
            get_stat(values, "sum"),
            get_stat(values, "mean"),
            get_stat(values, "median"),
            get_stat(values, "min"),
            get_stat(values, "max"),
            get_stat(values, "std"),
            get_stat(values, "semantic_type")
        ])

        interpretation = get_stat(
            values,
            "sum_interpretation"
        )

        if interpretation or values.get("repeated_values"):
            sections["methodological"]["rows"].append([
                str(variable),
                get_stat(values, "semantic_type"),
                "Oui" if values.get("repeated_values") else "Non",
                interpretation
            ])

    # --------------------------------------------------------
    # 4.2 VARIABLES CATÉGORIELLES
    # --------------------------------------------------------

    for variable, values in categorical.items():

        if not isinstance(values, dict):
            continue

        total_count = values.get(
            "count",
            values.get("n", "")
        )

        modalities = values.get("modalities", {}) or {}

        if not isinstance(modalities, dict):
            continue

        for modality, modality_data in modalities.items():

            if isinstance(modality_data, dict):

                count = modality_data.get(
                    "count",
                    modality_data.get("effectif", "")
                )

                percentage = modality_data.get(
                    "percentage",
                    modality_data.get("pourcentage", "")
                )

            else:
                count = modality_data
                percentage = ""

            if isinstance(percentage, (int, float)):
                percentage = f"{percentage:.1f} %"
            else:
                percentage = value_or_blank(percentage)

            sections["categorical"]["rows"].append([
                str(variable),
                value_or_blank(total_count),
                str(modality),
                value_or_blank(count),
                percentage
            ])

    # --------------------------------------------------------
    # 4.3 ANALYSES CROISÉES
    # --------------------------------------------------------

    for analysis_name, modalities in crossed.items():

        if not isinstance(modalities, dict):
            continue

        for modality, values in modalities.items():

            if not isinstance(values, dict):
                continue

            sections["crossed"]["rows"].append([
                str(analysis_name),
                str(modality),
                get_stat(values, "count"),
                get_stat(values, "sum"),
                get_stat(values, "mean"),
                get_stat(values, "median"),
                get_stat(values, "min"),
                get_stat(values, "max"),
                get_stat(values, "semantic_type")
            ])

            interpretation = get_stat(
                values,
                "sum_interpretation"
            )

            if interpretation:
                sections["methodological"]["rows"].append([
                    f"{analysis_name} / {modality}",
                    get_stat(values, "semantic_type"),
                    "",
                    interpretation
                ])

    # --------------------------------------------------------
    # 4.4 ANALYSES TEMPORELLES
    # --------------------------------------------------------

    for variable, periods in temporal.items():

        if not isinstance(periods, dict):
            continue

        for period, values in periods.items():

            if not isinstance(values, dict):
                continue

            sections["temporal"]["rows"].append([
                str(variable),
                str(period),
                get_stat(values, "count"),
                get_stat(values, "sum"),
                get_stat(values, "mean"),
                get_stat(values, "median"),
                get_stat(values, "min"),
                get_stat(values, "max"),
                get_stat(values, "semantic_type")
            ])

            interpretation = get_stat(
                values,
                "sum_interpretation"
            )

            if interpretation:
                sections["methodological"]["rows"].append([
                    f"{variable} / {period}",
                    get_stat(values, "semantic_type"),
                    "",
                    interpretation
                ])

    # --------------------------------------------------------
    # 4.5 CORRÉLATIONS
    # --------------------------------------------------------

    added_pairs = set()

    for variable_1, related_variables in correlations.items():

        if not isinstance(related_variables, dict):
            continue

        for variable_2, values in related_variables.items():

            if str(variable_1) == str(variable_2):
                continue

            pair = tuple(sorted([
                str(variable_1),
                str(variable_2)
            ]))

            if pair in added_pairs:
                continue

            added_pairs.add(pair)

            if isinstance(values, dict):
                coefficient = values.get(
                    "value",
                    values.get("correlation", "")
                )
                count = values.get("count", "")
            else:
                coefficient = values
                count = ""

            if isinstance(coefficient, (int, float)):
                coefficient = f"{coefficient:.3f}"
            else:
                coefficient = value_or_blank(coefficient)

            sections["correlations"]["rows"].append([
                str(variable_1),
                str(variable_2),
                coefficient,
                value_or_blank(count)
            ])

    # --------------------------------------------------------
    # SUPPRESSION DES SECTIONS VIDES
    # --------------------------------------------------------

    return {
        key: section
        for key, section in sections.items()
        if section["rows"]
    }


def dataframe_to_rows(dataframe):
    """
    Convertit un DataFrame en lignes Excel
    en préservant les types numériques et temporels.
    """

    yield [str(column) for column in dataframe.columns]

    for row in dataframe.itertuples(index=False, name=None):

        excel_row = []

        for value in row:

            # Valeurs manquantes
            if value is None:
                excel_row.append(None)
                continue

            try:
                if pd.isna(value):
                    excel_row.append(None)
                    continue
            except (TypeError, ValueError):
                pass

            # Dictionnaires et collections
            if isinstance(value, dict):
                excel_row.append(
                    json.dumps(value, ensure_ascii=False, default=str)
                )

            elif isinstance(value, (list, tuple, set)):
                excel_row.append(
                    ", ".join(str(item) for item in value)
                )

            # Dates pandas
            elif isinstance(value, pd.Timestamp):
                excel_row.append(
                    value.to_pydatetime()
                )

            # Types numériques NumPy
            elif hasattr(value, "item") and not isinstance(value, (str, bytes)):
                try:
                    excel_row.append(value.item())
                except (ValueError, TypeError):
                    excel_row.append(value)

            # Autres valeurs
            else:
                excel_row.append(value)

        yield excel_row




def format_excel_sheet(ws):
    """Applique une mise en forme professionnelle aux feuilles Excel."""

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    if ws.max_row > 0 and ws.max_column > 0:
        ws.auto_filter.ref = ws.dimensions

    # En-têtes
    for cell in ws[1]:

        cell.font = Font(
            name="Arial",
            size=10,
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="24476B"
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    ws.row_dimensions[1].height = 30

    # Corps du tableau
    for row in ws.iter_rows(min_row=2):

        for cell in row:

            cell.font = Font(
                name="Arial",
                size=10,
                color="333333"
            )

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

            if cell.row % 2 == 0:

                cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor="EAF0F6"
                )

    # Largeur automatique des colonnes
    for column_cells in ws.columns:

        max_length = 0
        column_letter = column_cells[0].column_letter

        for cell in column_cells:

            value = safe_value(cell.value)

            max_length = max(
                max_length,
                len(value)
            )

        ws.column_dimensions[column_letter].width = min(
            max(max_length + 3, 12),
            45
        )

    # Paramètres d'impression
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4



def add_dataframe_to_excel(workbook, sheet_name, dataframe):
    """
    Ajoute un DataFrame dans une feuille Excel
    avec conservation des types et mise en forme.
    """

    ws = workbook.create_sheet(
        title=sheet_name[:31]
    )

    for row in dataframe_to_rows(dataframe):
        ws.append(row)

    format_excel_sheet(ws)

    return ws


def set_word_section_landscape(section):
    """
    Passe une section Word en orientation paysage
    tout en conservant les marges.
    """

    section.orientation = WD_ORIENT.LANDSCAPE

    section.page_width, section.page_height = (
        section.page_height,
        section.page_width
    )


def format_word_table(table, font_size=8):
    """
    Améliore la présentation d'un tableau Word :
    - centrage
    - alignement vertical
    - taille de police
    - en-têtes en gras
    """

    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    for row_index, row in enumerate(table.rows):

        for cell in row.cells:

            cell.vertical_alignment = (
                WD_CELL_VERTICAL_ALIGNMENT.CENTER
            )

            for paragraph in cell.paragraphs:

                for run in paragraph.runs:
                    run.font.size = Pt(font_size)

                    if row_index == 0:
                        run.bold = True

        # Hauteur minimale implicite et lisibilité
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.space_before = Pt(0)


def shade_word_header(cell, fill="24476B"):
    """
    Applique une couleur de fond à une cellule d'en-tête.
    """

    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)

    cell._tc.get_or_add_tcPr().append(shading)

    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = True
            run.font.color.rgb = RGBColor(
                255,
                255,
                255
            )



def build_executive_summary(profile, statistics, interpretations):
    """
    Construit une synthèse exécutive à partir des résultats
    déjà produits par le moteur d'analyse.
    """

    profile = profile or {}
    statistics = statistics or {}
    interpretations = interpretations or {}

    rows = profile.get("rows", 0)
    columns = profile.get("columns", 0)
    missing = profile.get("missing_values", 0)
    duplicates = profile.get("duplicates", 0)

    # --------------------------------------------------------
    # RÉCUPÉRATION DES VARIABLES
    # Accepte une liste ou un dictionnaire.
    # --------------------------------------------------------

    variables = profile.get("variables", []) or []

    if isinstance(variables, dict):
        variables_iter = variables.values()
    elif isinstance(variables, list):
        variables_iter = variables
    else:
        variables_iter = []

    numeric_count = 0
    categorical_count = 0
    temporal_count = 0

    for variable in variables_iter:

        if not isinstance(variable, dict):
            continue

        variable_type = variable.get("type", "")

        if variable_type == "numérique":
            numeric_count += 1

        elif variable_type == "catégorielle":
            categorical_count += 1

        elif variable_type == "temporelle":
            temporal_count += 1

    summary = []

    summary.append(
        f"Le jeu de données analysé comporte {rows} ligne(s) "
        f"et {columns} variable(s)."
    )

    summary.append(
        f"Le profil automatique identifie {numeric_count} "
        f"variable(s) numérique(s), {categorical_count} "
        f"variable(s) catégorielle(s) et {temporal_count} "
        f"variable(s) temporelle(s)."
    )

    if missing == 0:
        summary.append(
            "Aucune valeur manquante n'a été détectée."
        )
    else:
        summary.append(
            f"{missing} valeur(s) manquante(s) ont été détectée(s)."
        )

    if duplicates == 0:
        summary.append(
            "Aucune ligne entièrement dupliquée n'a été détectée."
        )
    else:
        summary.append(
            f"{duplicates} ligne(s) dupliquée(s) ont été détectée(s)."
        )

    # --------------------------------------------------------
    # VARIABLES NUMÉRIQUES
    # --------------------------------------------------------

    numeric = statistics.get("numeric", {}) or {}

    for variable, values in numeric.items():

        if not isinstance(values, dict):
            continue

        semantic_type = values.get("semantic_type")
        mean = values.get("mean")
        minimum = values.get("min")
        maximum = values.get("max")

        if mean is None:
            continue

        sentence = (
            f"Pour « {variable} », la moyenne est de "
            f"{safe_value(mean)}, avec un minimum de "
            f"{safe_value(minimum)} et un maximum de "
            f"{safe_value(maximum)}."
        )

        if semantic_type:
            sentence += (
                f" Cette variable est identifiée comme "
                f"« {semantic_type} »."
            )

        summary.append(sentence)

    # --------------------------------------------------------
    # ANALYSES TEMPORELLES
    # --------------------------------------------------------

    temporal = statistics.get("temporal", {}) or {}

    for variable, periods in temporal.items():

        if not isinstance(periods, dict) or len(periods) < 2:
            continue

        period_names = list(periods.keys())

        first_period = period_names[0]
        last_period = period_names[-1]

        first_values = periods.get(first_period, {})
        last_values = periods.get(last_period, {})

        first_mean = (
            first_values.get("mean")
            if isinstance(first_values, dict)
            else None
        )

        last_mean = (
            last_values.get("mean")
            if isinstance(last_values, dict)
            else None
        )

        if (
            isinstance(first_mean, (int, float))
            and isinstance(last_mean, (int, float))
            and first_mean != 0
        ):

            variation = (
                (last_mean - first_mean)
                / abs(first_mean)
                * 100
            )

            if variation > 0:
                direction = "une augmentation"
            elif variation < 0:
                direction = "une diminution"
            else:
                direction = "une stabilité"

            summary.append(
                f"Pour « {variable} », la moyenne évolue "
                f"de {safe_value(first_mean)} en "
                f"{first_period} à {safe_value(last_mean)} "
                f"en {last_period}, soit {direction} de "
                f"{abs(variation):.1f} %."
            )

    # --------------------------------------------------------
    # CORRÉLATIONS
    # --------------------------------------------------------

    correlations = statistics.get("correlations", {}) or {}
    added_pairs = set()

    for variable_1, related_variables in correlations.items():

        if not isinstance(related_variables, dict):
            continue

        for variable_2, values in related_variables.items():

            if variable_1 == variable_2:
                continue

            pair = tuple(sorted([
                str(variable_1),
                str(variable_2)
            ]))

            if pair in added_pairs:
                continue

            added_pairs.add(pair)

            if isinstance(values, dict):
                coefficient = values.get("value")
            else:
                coefficient = values

            if not isinstance(coefficient, (int, float)):
                continue

            if abs(coefficient) >= 0.7:

                direction = (
                    "positive"
                    if coefficient > 0
                    else "négative"
                )

                summary.append(
                    f"Une corrélation {direction} forte "
                    f"est observée entre « {variable_1} » "
                    f"et « {variable_2} » "
                    f"(r = {coefficient:.3f}). "
                    f"Cette association ne constitue pas "
                    f"une preuve de causalité."
                )

    # --------------------------------------------------------
    # ALERTES MÉTHODOLOGIQUES
    # --------------------------------------------------------

    methodological_alerts = []

    for variable, values in numeric.items():

        if not isinstance(values, dict):
            continue

        if values.get("repeated_values"):
            methodological_alerts.append(
                f"« {variable} » contient des valeurs répétées. "
                f"Il convient de vérifier son niveau de mesure "
                f"avant d'interpréter une somme comme un total."
            )

    return {
        "summary": summary,
        "alerts": methodological_alerts
    }



# ============================================================
# 1. GÉNÉRATION DU RAPPORT WORD
# ============================================================

def generate_word_report(
    data,
    profile,
    statistics,
    cleaning_report,
    graph_files,
    output_dir,
    interpretations=None
):
    """
    Génère le rapport Word complet.
    """

    output_dir = make_output_directory(output_dir)

    document = Document()

    # ========================================================
    # CONFIGURATION GÉNÉRALE
    # ========================================================

    section = document.sections[0]

    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    styles = document.styles

    styles["Normal"].font.name = "Arial"
    styles["Normal"].font.size = Pt(10)

    styles["Title"].font.name = "Arial"
    styles["Title"].font.size = Pt(22)
    styles["Title"].font.bold = True
    styles["Title"].font.color.rgb = RGBColor(
        36,
        71,
        107
    )

    # ========================================================
    # PAGE DE TITRE
    # ========================================================

    document.add_heading(
        REPORT_TITLE,
        0
    )

    document.add_paragraph(
        "Rapport généré automatiquement par DATA ANALYTICS ENGINE"
    )

    document.add_paragraph(
        f"Date de génération : "
        f"{datetime.now():%d/%m/%Y à %H:%M}"
    )

    document.add_paragraph(
        f"Nombre d'observations : {len(data)}"
    )

    document.add_paragraph(
        f"Nombre de variables : {len(data.columns)}"
    )

    document.add_page_break()

    # ========================================================
    # SYNTHÈSE EXÉCUTIVE
    # ========================================================

    executive_summary = build_executive_summary(
        profile,
        statistics,
        interpretations
    )

    document.add_heading(
        "SYNTHÈSE EXÉCUTIVE",
        level=1
    )

    for paragraph in executive_summary["summary"]:
        document.add_paragraph(
            paragraph,
            style="List Bullet"
        )

    if executive_summary["alerts"]:

        document.add_heading(
            "Points de vigilance",
            level=2
        )

        for alert in executive_summary["alerts"]:
            document.add_paragraph(
                alert,
                style="List Bullet"
            )

    # ========================================================
    # 1. PRÉSENTATION GÉNÉRALE
    # ========================================================

    document.add_heading(
        "1. PRÉSENTATION GÉNÉRALE",
        level=1
    )

    document.add_paragraph(
        "Ce rapport présente les résultats du traitement "
        "automatique des données. Il comprend le nettoyage, "
        "le profilage, les analyses statistiques et les "
        "visualisations générées."
    )

    document.add_paragraph(
        f"La base analysée contient {len(data)} lignes "
        f"et {len(data.columns)} colonnes."
    )

    # ========================================================
    # 2. QUALITÉ ET PROFILAGE
    # ========================================================

    document.add_heading(
        "2. QUALITÉ ET PROFILAGE DES DONNÉES",
        level=1
    )

    profile_sections = profile_to_rows(profile)

    # --------------------------------------------------------
    # Informations générales
    # --------------------------------------------------------

    document.add_heading(
        "2.1 Informations générales",
        level=2
    )

    table = document.add_table(
        rows=1,
        cols=2
    )

    table.style = "Table Grid"

    table.rows[0].cells[0].text = "Indicateur"
    table.rows[0].cells[1].text = "Résultat"

    for row in profile_sections["general"]:

        cells = table.add_row().cells

        cells[0].text = str(row[0])
        cells[1].text = str(row[1])

    # --------------------------------------------------------
    # Profil général des variables
    # --------------------------------------------------------

    document.add_heading(
        "2.2 Profil général des variables",
        level=2
    )

    table = document.add_table(
        rows=1,
        cols=4
    )

    table.style = "Table Grid"

    headers = [
        "Variable",
        "Type",
        "Valeurs distinctes",
        "Valeurs manquantes"
    ]

    for index, header in enumerate(headers):

        table.rows[0].cells[index].text = header

    for row in profile_sections["variables"]:

        cells = table.add_row().cells

        for index, value in enumerate(row):

            cells[index].text = str(value)

    # --------------------------------------------------------
    # Statistiques numériques
    # --------------------------------------------------------

    if profile_sections["numeric"]:

        document.add_heading(
            "2.3 Statistiques des variables numériques",
            level=2
        )

        table = document.add_table(
            rows=1,
            cols=6
        )

        table.style = "Table Grid"

        headers = [
            "Variable",
            "Minimum",
            "Maximum",
            "Moyenne",
            "Médiane",
            "Écart-type"
        ]

        for index, header in enumerate(headers):

            table.rows[0].cells[index].text = header

        for row in profile_sections["numeric"]:

            cells = table.add_row().cells

            for index, value in enumerate(row):

                cells[index].text = str(value)

    # --------------------------------------------------------
    # Variables catégorielles
    # --------------------------------------------------------

    if profile_sections["categorical"]:

        document.add_heading(
            "2.4 Répartition des variables catégorielles",
            level=2
        )

        table = document.add_table(
            rows=1,
            cols=3
        )

        table.style = "Table Grid"

        headers = [
            "Variable",
            "Modalité",
            "Effectif"
        ]

        for index, header in enumerate(headers):

            table.rows[0].cells[index].text = header

        for row in profile_sections["categorical"]:

            cells = table.add_row().cells

            for index, value in enumerate(row):

                cells[index].text = str(value)

    # --------------------------------------------------------
    # Variables temporelles
    # --------------------------------------------------------

    if profile_sections["temporal"]:

        document.add_heading(
            "2.5 Informations temporelles",
            level=2
        )

        table = document.add_table(
            rows=1,
            cols=4
        )

        table.style = "Table Grid"

        headers = [
            "Variable",
            "Première date",
            "Dernière date",
            "Nombre de dates"
        ]

        for index, header in enumerate(headers):

            table.rows[0].cells[index].text = header

        for row in profile_sections["temporal"]:

            cells = table.add_row().cells

            for index, value in enumerate(row):

                cells[index].text = str(value)

    # ========================================================
    # 3. NETTOYAGE
    # ========================================================

    document.add_heading(
        "3. NORMALISATION ET NETTOYAGE",
        level=1
    )

    cleaning_rows = flatten_data(
        cleaning_report
    )

    if cleaning_rows:

        table = document.add_table(
            rows=1,
            cols=2
        )

        table.style = "Table Grid"

        table.rows[0].cells[0].text = "Opération"
        table.rows[0].cells[1].text = "Résultat"

        for row in cleaning_rows:

            cells = table.add_row().cells

            cells[0].text = row["Élément"]
            cells[1].text = row["Valeur"]

    else:

        document.add_paragraph(
            "Aucune information de nettoyage disponible."
        )

    # ========================================================
    # PRÉPARATION DE LA SECTION STATISTIQUE
    # ========================================================

    statistics_section = document.add_section()

    set_word_section_landscape(
        statistics_section
    )

    # ========================================================
    # 4. RÉSULTATS DES ANALYSES STATISTIQUES
    # ========================================================

    document.add_heading(
        "4. RÉSULTATS DES ANALYSES STATISTIQUES",
        level=1
    )

    statistics_sections = statistics_to_report_sections(
        statistics
    )

    if statistics_sections:

        for section in statistics_sections.values():

            document.add_heading(
                section["title"],
                level=2
            )

            table = document.add_table(
                rows=1,
                cols=len(section["headers"])
            )

            format_word_table(
                table,
                font_size=8
            )

            # ------------------------------------------------
            # EN-TÊTES
            # ------------------------------------------------

            for index, header in enumerate(
                section["headers"]
            ):

                cell = table.rows[0].cells[index]

                cell.text = str(header)

                shade_word_header(
                    cell
                )

            # ------------------------------------------------
            # DONNÉES
            # ------------------------------------------------

            for row in section["rows"]:

                cells = table.add_row().cells

                for index, value in enumerate(row):

                    cells[index].text = str(
                        value
                    )

            document.add_paragraph()

    else:

        document.add_paragraph(
            "Aucun résultat statistique disponible."
        )


    # ========================================================
    # 5. INTERPRÉTATION AUTOMATIQUE
    # ========================================================

    document.add_heading(
        "5. INTERPRÉTATION AUTOMATIQUE DES RÉSULTATS",
        level=1
    )

    interpretation_sections = interpretations_to_rows(
        interpretations
    )

    if interpretation_sections:

        for section_title, observations in interpretation_sections.items():

            document.add_heading(
                section_title,
                level=2
            )

            for observation in observations:

                paragraph = document.add_paragraph(
                    style="Normal"
                )

                paragraph.paragraph_format.space_after = Pt(6)

                paragraph.add_run(
                    "• "
                ).bold = True

                paragraph.add_run(
                    str(observation)
                )

    else:

        document.add_paragraph(
            "Aucune interprétation automatique disponible."
        )

    # ========================================================
    # 6. VISUALISATIONS GRAPHIQUES
    # ========================================================

    document.add_heading(
        "6. VISUALISATIONS GRAPHIQUES",
        level=1
    )

    valid_graphs = [
        Path(path)
        for path in (graph_files or [])
        if Path(path).exists()
    ]

    if valid_graphs:

        for graph_path in valid_graphs:

            document.add_heading(
                graph_path.stem.replace("_", " "),
                level=2
            )

            document.add_picture(
                str(graph_path),
                width=Inches(5.8)
            )

    else:

        document.add_paragraph(
            "Aucun graphique disponible."
        )

    # ========================================================
    # 7. LIMITES ET PRÉCAUTIONS
    # ========================================================

    document.add_heading(
        "7. LIMITES ET PRÉCAUTIONS D'INTERPRÉTATION",
        level=1
    )

    document.add_paragraph(
        "Les résultats statistiques décrivent les données "
        "observées. Une association ou une corrélation "
        "ne démontre pas une relation de causalité."
    )

    document.add_paragraph(
        "Les sommes, moyennes et dénominateurs doivent être "
        "interprétés en tenant compte de la structure de la "
        "base et de l'unité d'observation."
    )

    document.add_paragraph(
        "Les conclusions doivent être validées par un "
        "expert du domaine concerné."
    )

    # ========================================================
    # PIED DE PAGE
    # ========================================================

    for section in document.sections:

        footer = section.footer.paragraphs[0]

        footer.text = (
            "DATA ANALYTICS ENGINE | "
            "Rapport généré automatiquement"
        )

    # ========================================================
    # ENREGISTREMENT
    # ========================================================

    output_path = (
        output_dir / "rapport_analyse.docx"
    )

    document.save(output_path)

    print(
        f"Rapport Word créé : {output_path}"
    )

    return str(output_path)


# ============================================================
# 2. GÉNÉRATION DU RAPPORT PDF
# ============================================================


def generate_pdf_report(
    data,
    profile,
    statistics,
    cleaning_report,
    graph_files,
    output_dir,
    interpretations=None
):
    """
    Génère le rapport PDF complet.

    Améliorations :
    - Retour automatique à la ligne dans les cellules.
    - Largeurs adaptées à chaque type de tableau.
    - Prévention du débordement horizontal.
    - Répétition des en-têtes sur les pages suivantes.
    - Adaptation de la hauteur des lignes au contenu.
    """

    output_dir = make_output_directory(output_dir)

    output_path = output_dir / "rapport_analyse.pdf"

    # ========================================================
    # CONFIGURATION DU DOCUMENT PDF
    # ========================================================

    pdf = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm
    )

    available_width = (
        A4[0] - pdf.leftMargin - pdf.rightMargin
    )

    styles = getSampleStyleSheet()

    # ========================================================
    # STYLES PDF
    # ========================================================

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontSize=19,
            leading=24,
            textColor=colors.HexColor("#24476B"),
            spaceAfter=15
        )
    )

    styles.add(
        ParagraphStyle(
            name="TableCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9,
            spaceAfter=0,
            spaceBefore=0,
            wordWrap="CJK",
            splitLongWords=1
        )
    )

    styles.add(
        ParagraphStyle(
            name="TableHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9,
            textColor=colors.white,
            spaceAfter=0,
            spaceBefore=0,
            wordWrap="CJK",
            splitLongWords=1
        )
    )

    story = []

    # ========================================================
    # FONCTIONS LOCALES
    # ========================================================

    def add_paragraph(text, style="Normal"):
        """
        Ajoute un paragraphe au document PDF.
        """

        story.append(
            Paragraph(
                escape(str(text)),
                styles[style]
            )
        )

        story.append(
            Spacer(1, 6)
        )

    # ========================================================
    # FONCTION DE GÉNÉRATION DES TABLEAUX
    # ========================================================

    def add_table(headers, rows):
        """
        Ajoute un tableau PDF professionnel.

        Les contenus des cellules sont convertis en Paragraph
        pour permettre le retour automatique à la ligne.
        """

        if not headers or not rows:
            return

        column_count = len(headers)

        # ----------------------------------------------------
        # IDENTIFICATION DES COLONNES
        # ----------------------------------------------------

        normalized_headers = [
            str(header).strip().casefold()
            for header in headers
        ]

        # ----------------------------------------------------
        # 1. NOTES MÉTHODOLOGIQUES
        # ----------------------------------------------------

        if normalized_headers[0] == "élément analysé":

            col_widths = [
                3.2 * cm,   # Élément analysé
                2.5 * cm,   # Type sémantique
                2.3 * cm,   # Valeurs répétées
                10.0 * cm   # Précaution d'interprétation
            ]

        # ----------------------------------------------------
        # 2. CORRÉLATIONS
        # ----------------------------------------------------

        elif (
            column_count == 4
            and normalized_headers[0] == "variable 1"
        ):

            col_widths = [
                4.0 * cm,
                4.0 * cm,
                5.0 * cm,
                2.0 * cm
            ]

        # ----------------------------------------------------
        # 3. TABLEAUX STATISTIQUES À 9 COLONNES
        # ----------------------------------------------------

        elif column_count == 9:

            col_widths = [
                3.0 * cm,
                2.2 * cm,
                1.3 * cm,
                1.8 * cm,
                1.8 * cm,
                1.8 * cm,
                1.8 * cm,
                1.8 * cm,
                2.5 * cm
            ]

        # ----------------------------------------------------
        # 4. TABLEAUX À 5 COLONNES
        # ----------------------------------------------------

        elif column_count == 5:

            col_widths = [
                3.0 * cm,
                1.8 * cm,
                3.0 * cm,
                1.8 * cm,
                2.2 * cm
            ]

        # ----------------------------------------------------
        # 5. AUTRES TABLEAUX
        # ----------------------------------------------------

        else:

            col_widths = [
                available_width / column_count
                for _ in range(column_count)
            ]

        # ----------------------------------------------------
        # AJUSTEMENT DES LARGEURS
        # ----------------------------------------------------

        total_width = sum(col_widths)

        if total_width > 0:

            ratio = available_width / total_width

            col_widths = [
                width * ratio
                for width in col_widths
            ]

        # ----------------------------------------------------
        # CONVERSION DES EN-TÊTES EN PARAGRAPHES
        # ----------------------------------------------------

        data_rows = []

        header_row = []

        for header in headers:

            header_text = escape(str(header))

            header_row.append(
                Paragraph(
                    header_text,
                    styles["TableHeader"]
                )
            )

        data_rows.append(header_row)

        # ----------------------------------------------------
        # CONVERSION DES DONNÉES EN PARAGRAPHES
        # ----------------------------------------------------

        for row in rows:

            formatted_row = []

            for index in range(column_count):

                if index < len(row):
                    value = row[index]
                else:
                    value = ""

                if value is None:
                    value = ""

                # Conversion sécurisée du contenu
                value_text = escape(
                    str(safe_value(value))
                )

                # Respect des retours à la ligne existants
                value_text = (
                    value_text
                    .replace("\r\n", "<br/>")
                    .replace("\n", "<br/>")
                )

                formatted_row.append(
                    Paragraph(
                        value_text,
                        styles["TableCell"]
                    )
                )

            data_rows.append(formatted_row)

        # ----------------------------------------------------
        # CRÉATION DU TABLEAU
        # ----------------------------------------------------

        table = Table(
            data_rows,
            colWidths=col_widths,
            repeatRows=1,
            hAlign="LEFT",
            splitByRow=1
        )

        # ----------------------------------------------------
        # MISE EN FORME DU TABLEAU
        # ----------------------------------------------------

        table_style = TableStyle([

            # En-tête
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#24476B")
            ),

            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),

            (
                "ALIGN",
                (0, 0),
                (-1, 0),
                "CENTER"
            ),

            # Alignement vertical
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),

            # Bordures
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),

            # Alternance des couleurs
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#F4F7FA")
                ]
            ),

            # Espacement horizontal
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                4
            ),

            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                4
            ),

            # Espacement vertical
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                5
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                5
            )
        ])

        table.setStyle(table_style)

        story.append(table)

        story.append(
            Spacer(1, 0.35 * cm)
        )

    # ========================================================
    # PAGE DE TITRE
    # ========================================================

    add_paragraph(
        REPORT_TITLE,
        "ReportTitle"
    )

    add_paragraph(
        "DATA ANALYTICS ENGINE"
    )

    add_paragraph(
        f"Date de génération : "
        f"{datetime.now():%d/%m/%Y à %H:%M}"
    )

    add_paragraph(
        f"Observations : {len(data)} | "
        f"Variables : {len(data.columns)}"
    )

    story.append(
        PageBreak()
    )

    # ========================================================
    # SYNTHÈSE EXÉCUTIVE
    # ========================================================

    executive_summary = build_executive_summary(
        profile,
        statistics,
        interpretations
    )

    add_paragraph(
        "SYNTHÈSE EXÉCUTIVE",
        "Heading1"
    )

    # Résumé des principaux résultats
    for paragraph in executive_summary.get("summary", []):

        add_paragraph(
            f"• {paragraph}"
        )

    # Points de vigilance méthodologiques
    alerts = executive_summary.get("alerts", [])

    if alerts:

        add_paragraph(
            "Points de vigilance",
            "Heading2"
        )

        for alert in alerts:

            add_paragraph(
                f"• {alert}"
            )

    story.append(
        Spacer(1, 12)
    )

    # ========================================================
    # 1. PRÉSENTATION GÉNÉRALE
    # ========================================================

    add_paragraph(
        "1. PRÉSENTATION GÉNÉRALE",
        "Heading1"
    )

    add_paragraph(
        "Ce document présente les résultats du traitement "
        "automatique, du profilage et des analyses statistiques."
    )

    # ========================================================
    # 2. QUALITÉ ET PROFILAGE DES DONNÉES
    # ========================================================

    add_paragraph(
        "2. QUALITÉ ET PROFILAGE DES DONNÉES",
        "Heading1"
    )

    profile_sections = profile_to_rows(profile)

    # --------------------------------------------------------
    # 2.1 INFORMATIONS GÉNÉRALES
    # --------------------------------------------------------

    add_paragraph(
        "2.1 Informations générales",
        "Heading2"
    )

    add_table(
        [
            "Indicateur",
            "Résultat"
        ],
        profile_sections["general"]
    )

    # --------------------------------------------------------
    # 2.2 PROFIL GÉNÉRAL DES VARIABLES
    # --------------------------------------------------------

    add_paragraph(
        "2.2 Profil général des variables",
        "Heading2"
    )

    add_table(
        [
            "Variable",
            "Type",
            "Valeurs distinctes",
            "Valeurs manquantes"
        ],
        profile_sections["variables"]
    )

    # --------------------------------------------------------
    # 2.3 STATISTIQUES NUMÉRIQUES
    # --------------------------------------------------------

    if profile_sections["numeric"]:

        add_paragraph(
            "2.3 Statistiques des variables numériques",
            "Heading2"
        )

        add_table(
            [
                "Variable",
                "Minimum",
                "Maximum",
                "Moyenne",
                "Médiane",
                "Écart-type"
            ],
            profile_sections["numeric"]
        )

    # --------------------------------------------------------
    # 2.4 VARIABLES CATÉGORIELLES
    # --------------------------------------------------------

    if profile_sections["categorical"]:

        add_paragraph(
            "2.4 Répartition des variables catégorielles",
            "Heading2"
        )

        add_table(
            [
                "Variable",
                "Modalité",
                "Effectif"
            ],
            profile_sections["categorical"]
        )

    # --------------------------------------------------------
    # 2.5 VARIABLES TEMPORELLES
    # --------------------------------------------------------

    if profile_sections["temporal"]:

        add_paragraph(
            "2.5 Informations temporelles",
            "Heading2"
        )

        add_table(
            [
                "Variable",
                "Première date",
                "Dernière date",
                "Nombre de dates"
            ],
            profile_sections["temporal"]
        )

    # ========================================================
    # 3. NORMALISATION ET NETTOYAGE
    # ========================================================

    add_paragraph(
        "3. NORMALISATION ET NETTOYAGE",
        "Heading1"
    )

    cleaning_rows = flatten_data(
        cleaning_report
    )

    add_table(
        [
            "Opération",
            "Résultat"
        ],
        [
            [
                row["Élément"],
                row["Valeur"]
            ]
            for row in cleaning_rows
        ]
        or [
            [
                "Information",
                "Aucune donnée disponible"
            ]
        ]
    )

    # ========================================================
    # 4. RÉSULTATS DES ANALYSES STATISTIQUES
    # ========================================================

    add_paragraph(
        "4. RÉSULTATS DES ANALYSES STATISTIQUES",
        "Heading1"
    )

    statistics_sections = statistics_to_report_sections(
        statistics
    )

    if statistics_sections:

        for section in statistics_sections.values():

            add_paragraph(
                section["title"],
                "Heading2"
            )

            add_table(
                section["headers"],
                section["rows"]
            )

    else:

        add_paragraph(
            "Aucun résultat statistique disponible."
        )

    # ========================================================
    # 5. INTERPRÉTATION AUTOMATIQUE
    # ========================================================

    add_paragraph(
        "5. INTERPRÉTATION AUTOMATIQUE DES RÉSULTATS",
        "Heading1"
    )

    interpretation_sections = interpretations_to_rows(
        interpretations
    )

    if interpretation_sections:

        for section_title, observations in interpretation_sections.items():

            add_paragraph(
                section_title,
                "Heading2"
            )

            for observation in observations:

                add_paragraph(
                    f"• {observation}"
                )

    else:

        add_paragraph(
            "Aucune interprétation automatique disponible."
        )

    # ========================================================
    # 6. VISUALISATIONS GRAPHIQUES
    # ========================================================

    add_paragraph(
        "6. VISUALISATIONS GRAPHIQUES",
        "Heading1"
    )

    valid_graphs = [
        Path(path)
        for path in (graph_files or [])
        if Path(path).exists()
    ]

    if valid_graphs:

        for graph_path in valid_graphs:

            add_paragraph(
                graph_path.stem.replace("_", " "),
                "Heading2"
            )

            story.append(
                PDFImage(
                    str(graph_path),
                    width=16 * cm,
                    height=9 * cm,
                    kind="proportional"
                )
            )

            story.append(
                Spacer(1, 12)
            )

    else:

        add_paragraph(
            "Aucun graphique disponible."
        )

    # ========================================================
    # 7. LIMITES ET PRÉCAUTIONS
    # ========================================================

    add_paragraph(
        "7. LIMITES ET PRÉCAUTIONS D'INTERPRÉTATION",
        "Heading1"
    )

    add_paragraph(
        "Une corrélation ne démontre pas une causalité. "
        "Les résultats doivent être interprétés en fonction "
        "de la structure des données, de l'unité d'observation "
        "et des dénominateurs utilisés."
    )

    add_paragraph(
        "Une validation par un spécialiste du domaine "
        "reste nécessaire avant toute décision."
    )

    # ========================================================
    # GÉNÉRATION DU PDF
    # ========================================================

    pdf.build(story)

    print(
        f"Rapport PDF créé : {output_path}"
    )

    return str(output_path)




def create_excel_dashboard(
    workbook,
    data,
    graph_files,
    profile,
    statistics,
    interpretations=None
):
    """
    Crée un tableau de bord Excel enrichi.

    Contenu :
    1. Indicateurs clés
    2. Qualité des données
    3. Synthèse exécutive
    4. Alertes méthodologiques
    5. Aperçu automatique des graphiques
    6. Navigation entre les feuilles
    """

    # ========================================================
    # CRÉATION DE LA FEUILLE
    # ========================================================

    if "Accueil" in workbook.sheetnames:
        del workbook["Accueil"]

    ws = workbook.create_sheet("Accueil", 0)

    ws.sheet_view.showGridLines = False

    # ========================================================
    # COULEURS ET STYLES
    # ========================================================

    dark_blue = "24476B"
    medium_blue = "4472C4"
    light_blue = "D9EAF7"
    light_grey = "F2F5F8"
    dark_grey = "333333"
    white = "FFFFFF"
    warning_color = "FFF2CC"

    title_font = Font(
        name="Arial",
        size=20,
        bold=True,
        color=white
    )

    section_font = Font(
        name="Arial",
        size=11,
        bold=True,
        color=white
    )

    body_font = Font(
        name="Arial",
        size=10,
        color=dark_grey
    )

    center = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True
    )

    left = Alignment(
        horizontal="left",
        vertical="center",
        wrap_text=True
    )

    # ========================================================
    # TITRE PRINCIPAL
    # ========================================================

    ws.merge_cells("A1:H2")

    ws["A1"] = "DATA ANALYTICS ENGINE"

    ws["A1"].font = title_font

    ws["A1"].fill = PatternFill(
        fill_type="solid",
        fgColor=dark_blue
    )

    ws["A1"].alignment = center

    ws.row_dimensions[1].height = 30
    ws.row_dimensions[2].height = 22

    # --------------------------------------------------------
    # SOUS-TITRE
    # --------------------------------------------------------

    ws.merge_cells("A3:H3")

    ws["A3"] = "TABLEAU DE BORD DU RAPPORT D'ANALYSE"

    ws["A3"].font = Font(
        name="Arial",
        size=13,
        bold=True,
        color=dark_blue
    )

    ws["A3"].alignment = center

    # --------------------------------------------------------
    # DATE DE GÉNÉRATION
    # --------------------------------------------------------

    ws.merge_cells("A4:H4")

    ws["A4"] = (
        f"Date de génération : "
        f"{datetime.now():%d/%m/%Y à %H:%M}"
    )

    ws["A4"].alignment = center

    ws["A4"].font = Font(
        name="Arial",
        size=9,
        italic=True,
        color="666666"
    )

    # ========================================================
    # INDICATEURS CLÉS
    # ========================================================

    valid_graphs = [
        Path(path)
        for path in (graph_files or [])
        if Path(path).exists()
    ]

    indicators = [
        (
            "OBSERVATIONS",
            len(data),
            "A5:B5",
            "A6:B7"
        ),
        (
            "VARIABLES",
            len(data.columns),
            "C5:D5",
            "C6:D7"
        ),
        (
            "VALEURS MANQUANTES",
            int(data.isna().sum().sum()),
            "E5:F5",
            "E6:F7"
        ),
        (
            "GRAPHIQUES",
            len(valid_graphs),
            "G5:H5",
            "G6:H7"
        )
    ]

    for label, value, label_range, value_range in indicators:

        ws.merge_cells(label_range)
        ws.merge_cells(value_range)

        label_cell = ws[label_range.split(":")[0]]
        value_cell = ws[value_range.split(":")[0]]

        label_cell.value = label

        label_cell.font = Font(
            name="Arial",
            size=9,
            bold=True,
            color=white
        )

        label_cell.fill = PatternFill(
            fill_type="solid",
            fgColor=medium_blue
        )

        label_cell.alignment = center

        value_cell.value = value

        value_cell.font = Font(
            name="Arial",
            size=20,
            bold=True,
            color=dark_blue
        )

        value_cell.fill = PatternFill(
            fill_type="solid",
            fgColor=light_blue
        )

        value_cell.alignment = center

    ws.row_dimensions[5].height = 23
    ws.row_dimensions[6].height = 25
    ws.row_dimensions[7].height = 25

    # ========================================================
    # QUALITÉ DES DONNÉES
    # ========================================================

    ws.merge_cells("A9:H9")

    ws["A9"] = "QUALITÉ ET FIABILITÉ DES DONNÉES"

    ws["A9"].font = section_font

    ws["A9"].fill = PatternFill(
        fill_type="solid",
        fgColor=dark_blue
    )

    ws["A9"].alignment = left

    quality_rows = [
        (
            "Lignes entièrement dupliquées",
            int(data.duplicated().sum())
        ),
        (
            "Valeurs manquantes",
            int(data.isna().sum().sum())
        ),
        (
            "Variables analysées",
            len(data.columns)
        )
    ]

    current_row = 10

    for label, value in quality_rows:

        ws.cell(current_row, 1, label)
        ws.cell(current_row, 4, value)

        ws.cell(current_row, 1).font = body_font

        ws.cell(current_row, 4).font = Font(
            name="Arial",
            size=10,
            bold=True
        )

        ws.cell(current_row, 1).alignment = left
        ws.cell(current_row, 4).alignment = center

        if current_row % 2 == 0:

            for col in range(1, 5):

                ws.cell(
                    current_row,
                    col
                ).fill = PatternFill(
                    fill_type="solid",
                    fgColor=light_grey
                )

        current_row += 1

    # ========================================================
    # SYNTHÈSE EXÉCUTIVE
    # ========================================================

    current_row += 1

    ws.merge_cells(
        start_row=current_row,
        start_column=1,
        end_row=current_row,
        end_column=8
    )

    title_cell = ws.cell(
        current_row,
        1,
        "SYNTHÈSE EXÉCUTIVE"
    )

    title_cell.font = section_font

    title_cell.fill = PatternFill(
        fill_type="solid",
        fgColor=dark_blue
    )

    title_cell.alignment = left

    current_row += 1

    executive_summary = build_executive_summary(
        profile,
        statistics,
        interpretations
    )

    summary_items = executive_summary.get(
        "summary",
        []
    )

    if summary_items:

        for item in summary_items:

            text = f"• {item}"

            ws.merge_cells(
                start_row=current_row,
                start_column=1,
                end_row=current_row,
                end_column=8
            )

            cell = ws.cell(
                current_row,
                1,
                text
            )

            cell.font = body_font

            cell.alignment = Alignment(
                horizontal="left",
                vertical="top",
                wrap_text=True
            )

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor=light_grey
            )

            # Hauteur adaptée à la longueur du texte
            estimated_lines = max(
                1,
                (len(text) // 125) + 1
            )

            ws.row_dimensions[current_row].height = min(
                max(30, estimated_lines * 16),
                75
            )

            current_row += 1

    else:

        ws.merge_cells(
            start_row=current_row,
            start_column=1,
            end_row=current_row,
            end_column=8
        )

        ws.cell(
            current_row,
            1,
            "Aucune synthèse disponible."
        )

        current_row += 1

    # ========================================================
    # ALERTES MÉTHODOLOGIQUES
    # ========================================================

    alerts = executive_summary.get(
        "alerts",
        []
    )

    if alerts:

        current_row += 1

        ws.merge_cells(
            start_row=current_row,
            start_column=1,
            end_row=current_row,
            end_column=8
        )

        alert_title = ws.cell(
            current_row,
            1,
            "POINTS DE VIGILANCE MÉTHODOLOGIQUES"
        )

        alert_title.font = section_font

        alert_title.fill = PatternFill(
            fill_type="solid",
            fgColor=medium_blue
        )

        alert_title.alignment = left

        current_row += 1

        for alert in alerts:

            text = f"⚠ {alert}"

            ws.merge_cells(
                start_row=current_row,
                start_column=1,
                end_row=current_row,
                end_column=8
            )

            cell = ws.cell(
                current_row,
                1,
                text
            )

            cell.font = body_font

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor=warning_color
            )

            cell.alignment = Alignment(
                horizontal="left",
                vertical="top",
                wrap_text=True
            )

            estimated_lines = max(
                1,
                (len(text) // 125) + 1
            )

            ws.row_dimensions[current_row].height = min(
                max(35, estimated_lines * 16),
                75
            )

            current_row += 1

    # ========================================================
    # APERÇU DES GRAPHIQUES PRINCIPAUX
    # ========================================================

    current_row += 2

    ws.merge_cells(
        start_row=current_row,
        start_column=1,
        end_row=current_row,
        end_column=8
    )

    gallery_title = ws.cell(
        current_row,
        1,
        "VISUALISATIONS PRINCIPALES"
    )

    gallery_title.font = section_font

    gallery_title.fill = PatternFill(
        fill_type="solid",
        fgColor=dark_blue
    )

    gallery_title.alignment = left

    current_row += 1

    # --------------------------------------------------------
    # SÉLECTION AUTOMATIQUE DES GRAPHIQUES
    # --------------------------------------------------------

    graph_categories = [
        (
            "ÉVOLUTION TEMPORELLE",
            (
                "evolution_",
                "courbe_",
                "temporal",
                "epidemic"
            )
        ),
        (
            "RÉPARTITION CATÉGORIELLE",
            (
                "repartition_",
                "camembert_",
                "barres_empilees_"
            )
        ),
        (
            "COMPARAISON DES GROUPES",
            (
                "comparaison_",
                "comparison_",
                "nuage_"
            )
        ),
        (
            "RELATIONS ENTRE VARIABLES",
            (
                "matrice_correlation",
                "correlation",
                "heatmap_"
            )
        )
    ]

    selected_graphs = []
    selected_paths = set()

    for category_name, keywords in graph_categories:

        for graph_path in valid_graphs:

            graph_name = graph_path.stem.lower()

            if graph_path in selected_paths:
                continue

            if any(
                keyword in graph_name
                for keyword in keywords
            ):

                selected_graphs.append(
                    (category_name, graph_path)
                )

                selected_paths.add(graph_path)

                break

    # --------------------------------------------------------
    # COMPLÉTER SI MOINS DE QUATRE GRAPHIQUES TROUVÉS
    # --------------------------------------------------------

    for graph_path in valid_graphs:

        if len(selected_graphs) >= 4:
            break

        if graph_path not in selected_paths:

            selected_graphs.append(
                (
                    "VISUALISATION COMPLÉMENTAIRE",
                    graph_path
                )
            )

            selected_paths.add(graph_path)

    # --------------------------------------------------------
    # AFFICHAGE DES GRAPHIQUES
    # --------------------------------------------------------

    if selected_graphs:

        for index in range(0, len(selected_graphs), 2):

            group = selected_graphs[index:index + 2]

            image_row = current_row + 1

            max_image_height = 0

            for position, (category_name, graph_path) in enumerate(group):

                # Position A pour la première image,
                # E pour la deuxième.
                start_column = 1 + (position * 4)
                end_column = start_column + 3

                start_letter = (
                    "A" if start_column == 1 else "E"
                )

                end_letter = (
                    "D" if end_column == 4 else "H"
                )

                # ------------------------------------------------
                # LÉGENDE DU GRAPHIQUE
                # ------------------------------------------------

                ws.merge_cells(
                    start_row=current_row,
                    start_column=start_column,
                    end_row=current_row,
                    end_column=end_column
                )

                caption = ws.cell(
                    current_row,
                    start_column,
                    (
                        f"{category_name} | "
                        f"{graph_path.stem.replace('_', ' ')}"
                    )
                )

                caption.font = Font(
                    name="Arial",
                    size=9,
                    bold=True,
                    color=medium_blue
                )

                caption.alignment = center

                # ------------------------------------------------
                # INSERTION DE L'IMAGE
                # ------------------------------------------------

                image = ExcelImage(
                    str(graph_path)
                )

                max_width = 350
                max_height = 210

                # Préserver les proportions du graphique
                scale = min(
                    max_width / image.width,
                    max_height / image.height,
                    1
                )

                image.width = int(
                    image.width * scale
                )

                image.height = int(
                    image.height * scale
                )

                max_image_height = max(
                    max_image_height,
                    image.height
                )

                ws.add_image(
                    image,
                    f"{start_letter}{image_row}"
                )

            # ------------------------------------------------
            # RÉSERVER L'ESPACE OCCUPÉ PAR LES IMAGES
            # ------------------------------------------------

            reserved_rows = max(
                1,
                int((max_image_height * 0.75) / 18) + 1
            )

            for row_number in range(
                image_row,
                image_row + reserved_rows
            ):

                ws.row_dimensions[
                    row_number
                ].height = 18

            current_row = (
                image_row + reserved_rows + 2
            )

    else:

        ws.merge_cells(
            start_row=current_row,
            start_column=1,
            end_row=current_row,
            end_column=8
        )

        ws.cell(
            current_row,
            1,
            "Aucun graphique disponible pour l'aperçu."
        )

        current_row += 1

    # ========================================================
    # NAVIGATION ENTRE LES FEUILLES
    # ========================================================

    current_row += 1

    ws.merge_cells(
        start_row=current_row,
        start_column=1,
        end_row=current_row,
        end_column=8
    )

    navigation_title = ws.cell(
        current_row,
        1,
        "NAVIGATION DANS LE CLASSEUR"
    )

    navigation_title.font = section_font

    navigation_title.fill = PatternFill(
        fill_type="solid",
        fgColor=dark_blue
    )

    navigation_title.alignment = left

    current_row += 1

    sheets = [
        ("Données nettoyées", "Donnees_nettoyees"),
        ("Profilage", "Profilage"),
        ("Statistiques", "Statistiques"),
        ("Interprétations", "Interpretations"),
        ("Nettoyage", "Nettoyage"),
        ("Graphiques", "Graphiques")
    ]

    for label, sheet_name in sheets:

        cell = ws.cell(
            current_row,
            1,
            label
        )

        cell.hyperlink = f"#'{sheet_name}'!A1"

        cell.font = Font(
            name="Arial",
            size=10,
            bold=True,
            color="0563C1",
            underline="single"
        )

        cell.alignment = left

        current_row += 1

    # ========================================================
    # MISE EN PAGE GÉNÉRALE
    # ========================================================

    for column in "ABCDEFGH":

        ws.column_dimensions[column].width = 18

    ws.freeze_panes = "A5"

    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.page_setup.orientation = "landscape"

    ws.page_setup.paperSize = ws.PAPERSIZE_A4

    ws.page_setup.fitToWidth = 1

    ws.page_setup.fitToHeight = 0

    ws.sheet_properties.pageSetUpPr.autoPageBreaks = False

    ws.print_area = f"A1:H{current_row}"

    return ws



def create_statistics_sheet(workbook, statistics):
    """
    Crée une feuille Statistiques structurée et professionnelle.

    Sections :
    1. Statistiques descriptives
    2. Variables catégorielles
    3. Analyses croisées
    4. Analyses temporelles
    5. Corrélations
    6. Notes méthodologiques

    Les résultats utilisent directement les données produites
    par statistics.py, sans recalcul statistique.
    """

    # ========================================================
    # 1. INITIALISATION
    # ========================================================

    if "Statistiques" in workbook.sheetnames:
        del workbook["Statistiques"]

    ws = workbook.create_sheet("Statistiques")

    ws.sheet_view.showGridLines = False

    statistics = statistics or {}

    numeric = statistics.get("numeric", {}) or {}
    categorical = statistics.get("categorical", {}) or {}
    crossed = statistics.get("crossed", {}) or {}
    temporal = statistics.get("temporal", {}) or {}
    correlations = statistics.get("correlations", {}) or {}

    # ========================================================
    # 2. STYLES
    # ========================================================

    title_fill = PatternFill(
        fill_type="solid",
        fgColor="24476B"
    )

    section_fill = PatternFill(
        fill_type="solid",
        fgColor="4472C4"
    )

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="24476B"
    )

    alternating_fill = PatternFill(
        fill_type="solid",
        fgColor="EAF0F6"
    )

    white_font = Font(
        name="Arial",
        size=10,
        bold=True,
        color="FFFFFF"
    )

    title_font = Font(
        name="Arial",
        size=15,
        bold=True,
        color="FFFFFF"
    )

    section_font = Font(
        name="Arial",
        size=11,
        bold=True,
        color="FFFFFF"
    )

    body_font = Font(
        name="Arial",
        size=10,
        color="333333"
    )

    center = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True
    )

    left = Alignment(
        horizontal="left",
        vertical="center",
        wrap_text=True
    )

    # ========================================================
    # 3. TITRE PRINCIPAL
    # ========================================================

    ws.merge_cells("A1:M1")

    ws["A1"] = REPORT_TITLE

    ws["A1"].font = title_font

    ws["A1"].fill = title_fill

    ws["A1"].alignment = center

    ws.row_dimensions[1].height = 32

    # ========================================================
    # 4. FONCTIONS INTERNES
    # ========================================================

    def normalize_value(value):
        """
        Prépare les valeurs pour leur insertion dans Excel.
        Préserve les valeurs numériques lorsque possible.
        """

        if value is None:
            return ""

        if isinstance(value, (dict, list, tuple, set)):
            return safe_value(value)

        try:
            if pd.isna(value):
                return ""
        except (TypeError, ValueError):
            pass

        if hasattr(value, "item") and not isinstance(
            value, (str, bytes)
        ):
            try:
                value = value.item()
            except (TypeError, ValueError):
                pass

        return value

    def add_section(
        title,
        headers,
        rows,
        number_formats=None
    ):
        """
        Ajoute une section complète :
        titre, en-têtes, données et mise en forme.
        """

        nonlocal current_row

        number_formats = number_formats or {}

        column_count = len(headers)

        # ----------------------------------------------------
        # TITRE DE SECTION
        # ----------------------------------------------------

        ws.merge_cells(
            start_row=current_row,
            start_column=1,
            end_row=current_row,
            end_column=column_count
        )

        section_cell = ws.cell(
            current_row,
            1,
            title
        )

        section_cell.font = section_font

        section_cell.fill = section_fill

        section_cell.alignment = left

        ws.row_dimensions[current_row].height = 24

        current_row += 1

        # ----------------------------------------------------
        # EN-TÊTES
        # ----------------------------------------------------

        for col, header in enumerate(headers, start=1):

            cell = ws.cell(
                current_row,
                col,
                header
            )

            cell.font = white_font

            cell.fill = header_fill

            cell.alignment = center

        ws.row_dimensions[current_row].height = 32

        current_row += 1

        # ----------------------------------------------------
        # ABSENCE DE DONNÉES
        # ----------------------------------------------------

        if not rows:

            ws.merge_cells(
                start_row=current_row,
                start_column=1,
                end_row=current_row,
                end_column=column_count
            )

            cell = ws.cell(
                current_row,
                1,
                "Aucune donnée disponible pour cette section."
            )

            cell.font = body_font

            cell.alignment = left

            current_row += 1

        # ----------------------------------------------------
        # DONNÉES
        # ----------------------------------------------------

        else:

            for row in rows:

                longest_text = 0

                for col in range(1, column_count + 1):

                    value = (
                        row[col - 1]
                        if col <= len(row)
                        else ""
                    )

                    value = normalize_value(value)

                    cell = ws.cell(
                        current_row,
                        col,
                        value
                    )

                    cell.font = body_font

                    if isinstance(value, (int, float)) and not isinstance(
                        value, bool
                    ):

                        cell.alignment = center

                    else:

                        cell.alignment = left

                    # Formats numériques adaptés
                    if col - 1 in number_formats:

                        cell.number_format = number_formats[col - 1]

                    # Alternance des couleurs
                    if current_row % 2 == 0:

                        cell.fill = alternating_fill

                    longest_text = max(
                        longest_text,
                        len(str(value))
                    )

                # Hauteur adaptée au contenu
                estimated_lines = max(
                    1,
                    (longest_text // 90) + 1
                )

                ws.row_dimensions[current_row].height = min(
                    max(22, estimated_lines * 17),
                    85
                )

                current_row += 1

        # Espace entre sections
        current_row += 2

    # ========================================================
    # 5. PRÉPARATION DES STATISTIQUES
    # ========================================================

    numeric_rows = []

    for variable, values in numeric.items():

        if not isinstance(values, dict):
            continue

        numeric_rows.append([
            variable,
            values.get("count", ""),
            values.get("sum", ""),
            values.get("mean", ""),
            values.get("median", ""),
            values.get("min", ""),
            values.get("max", ""),
            values.get("std", ""),
            values.get("variance", ""),
            values.get("q1", ""),
            values.get("q3", ""),
            values.get("iqr", ""),
            values.get("semantic_type", "")
        ])

    # ========================================================
    # 6. VARIABLES CATÉGORIELLES
    # ========================================================

    categorical_rows = []

    for variable, values in categorical.items():

        if not isinstance(values, dict):
            continue

        total_count = values.get(
            "count",
            values.get("n", "")
        )

        modalities = values.get("modalities", {}) or {}

        if not isinstance(modalities, dict):
            continue

        for modality, modality_data in modalities.items():

            if isinstance(modality_data, dict):

                count = modality_data.get(
                    "count",
                    modality_data.get("effectif", "")
                )

                percentage = modality_data.get(
                    "percentage",
                    modality_data.get("pourcentage", "")
                )

            else:

                count = modality_data
                percentage = ""

            categorical_rows.append([
                variable,
                total_count,
                modality,
                count,
                percentage
            ])

    # ========================================================
    # 7. ANALYSES CROISÉES
    # ========================================================

    crossed_rows = []

    for analysis_name, modalities in crossed.items():

        if not isinstance(modalities, dict):
            continue

        for modality, values in modalities.items():

            if not isinstance(values, dict):
                continue

            crossed_rows.append([
                analysis_name,
                modality,
                values.get("count", ""),
                values.get("sum", ""),
                values.get("mean", ""),
                values.get("median", ""),
                values.get("min", ""),
                values.get("max", ""),
                values.get("semantic_type", ""),
                values.get("sum_interpretation", "")
            ])

    # ========================================================
    # 8. ANALYSES TEMPORELLES
    # ========================================================

    temporal_rows = []

    for variable, periods in temporal.items():

        if not isinstance(periods, dict):
            continue

        for period, values in periods.items():

            if not isinstance(values, dict):
                continue

            temporal_rows.append([
                variable,
                period,
                values.get("count", ""),
                values.get("sum", ""),
                values.get("mean", ""),
                values.get("median", ""),
                values.get("min", ""),
                values.get("max", ""),
                values.get("semantic_type", ""),
                values.get("sum_interpretation", "")
            ])

    # ========================================================
    # 9. CORRÉLATIONS
    # ========================================================

    correlation_rows = []

    added_pairs = set()

    for variable_1, related_variables in correlations.items():

        if not isinstance(related_variables, dict):
            continue

        for variable_2, values in related_variables.items():

            # Ignorer la diagonale
            if str(variable_1) == str(variable_2):
                continue

            pair = tuple(
                sorted([
                    str(variable_1),
                    str(variable_2)
                ])
            )

            if pair in added_pairs:
                continue

            added_pairs.add(pair)

            if isinstance(values, dict):

                coefficient = values.get(
                    "value",
                    values.get("correlation", "")
                )

                count = values.get("count", "")

            else:

                coefficient = values
                count = ""

            correlation_rows.append([
                variable_1,
                variable_2,
                coefficient,
                count
            ])

    # ========================================================
    # 10. NOTES MÉTHODOLOGIQUES
    # ========================================================

    # Utilisation de la même fonction de préparation
    # que les rapports PDF et Word pour harmoniser les résultats.

    report_sections = statistics_to_report_sections(
        statistics
    )

    methodological_section = report_sections.get(
        "methodological",
        {}
    )

    methodological_headers = methodological_section.get(
        "headers",
        [
            "Élément analysé",
            "Type sémantique",
            "Valeurs répétées",
            "Précaution d'interprétation"
        ]
    )

    methodological_rows = methodological_section.get(
        "rows",
        []
    )

    # ========================================================
    # 11. CONSTRUCTION DES SECTIONS EXCEL
    # ========================================================

    current_row = 3

    # --------------------------------------------------------
    # SECTION 1 : STATISTIQUES NUMÉRIQUES
    # --------------------------------------------------------

    add_section(
        "1. STATISTIQUES DESCRIPTIVES DES VARIABLES NUMÉRIQUES",
        [
            "Variable",
            "N",
            "Somme",
            "Moyenne",
            "Médiane",
            "Minimum",
            "Maximum",
            "Écart-type",
            "Variance",
            "Q1",
            "Q3",
            "IQR",
            "Type sémantique"
        ],
        numeric_rows,
        number_formats={
            1: "#,##0",
            2: "#,##0.00",
            3: "#,##0.00",
            4: "#,##0.00",
            5: "#,##0.00",
            6: "#,##0.00",
            7: "#,##0.00",
            8: "#,##0.00",
            9: "#,##0.00",
            10: "#,##0.00",
            11: "#,##0.00"
        }
    )

    # --------------------------------------------------------
    # SECTION 2 : VARIABLES CATÉGORIELLES
    # --------------------------------------------------------

    add_section(
        "2. RÉPARTITION DES VARIABLES CATÉGORIELLES",
        [
            "Variable",
            "N total",
            "Modalité",
            "Effectif",
            "Pourcentage"
        ],
        categorical_rows,
        number_formats={
            1: "#,##0",
            3: "#,##0",
            4: '0.0"%"'
        }
    )

    # --------------------------------------------------------
    # SECTION 3 : ANALYSES CROISÉES
    # --------------------------------------------------------

    add_section(
        "3. ANALYSES CROISÉES",
        [
            "Analyse",
            "Modalité",
            "N",
            "Somme",
            "Moyenne",
            "Médiane",
            "Minimum",
            "Maximum",
            "Type sémantique",
            "Précaution d'interprétation"
        ],
        crossed_rows,
        number_formats={
            2: "#,##0",
            3: "#,##0.00",
            4: "#,##0.00",
            5: "#,##0.00",
            6: "#,##0.00",
            7: "#,##0.00"
        }
    )

    # --------------------------------------------------------
    # SECTION 4 : ANALYSES TEMPORELLES
    # --------------------------------------------------------

    add_section(
        "4. ANALYSES TEMPORELLES",
        [
            "Variable",
            "Période",
            "N",
            "Somme",
            "Moyenne",
            "Médiane",
            "Minimum",
            "Maximum",
            "Type sémantique",
            "Précaution d'interprétation"
        ],
        temporal_rows,
        number_formats={
            2: "#,##0",
            3: "#,##0.00",
            4: "#,##0.00",
            5: "#,##0.00",
            6: "#,##0.00",
            7: "#,##0.00"
        }
    )

    # --------------------------------------------------------
    # SECTION 5 : CORRÉLATIONS
    # --------------------------------------------------------

    add_section(
        "5. CORRÉLATIONS ENTRE VARIABLES NUMÉRIQUES",
        [
            "Variable 1",
            "Variable 2",
            "Coefficient de corrélation",
            "Effectif"
        ],
        correlation_rows,
        number_formats={
            2: "0.000",
            3: "#,##0"
        }
    )

    # --------------------------------------------------------
    # SECTION 6 : NOTES MÉTHODOLOGIQUES
    # --------------------------------------------------------

    add_section(
        "6. NOTES MÉTHODOLOGIQUES ET PRÉCAUTIONS",
        methodological_headers,
        methodological_rows
    )

    # ========================================================
    # 12. LARGEURS DES COLONNES
    # ========================================================

    widths = {
        "A": 32,
        "B": 19,
        "C": 18,
        "D": 17,
        "E": 17,
        "F": 17,
        "G": 17,
        "H": 17,
        "I": 20,
        "J": 60,
        "K": 16,
        "L": 16,
        "M": 23
    }

    for column, width in widths.items():

        ws.column_dimensions[column].width = width

    # ========================================================
    # 13. PARAMÈTRES D'AFFICHAGE
    # ========================================================

    ws.freeze_panes = "A4"

    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.page_setup.orientation = "landscape"

    ws.page_setup.paperSize = ws.PAPERSIZE_A4

    ws.page_setup.fitToWidth = 1

    ws.page_setup.fitToHeight = 0

    ws.print_title_rows = "1:1"

    return ws



def create_interpretations_sheet(workbook, interpretations):
    """
    Crée une feuille Excel professionnelle pour les interprétations.

    Sections :
    1. Qualité des données
    2. Variables numériques
    3. Variables catégorielles
    4. Évolutions temporelles
    5. Corrélations

    Améliorations :
    - Présentation par catégorie
    - Numérotation des observations
    - Retour automatique à la ligne
    - Hauteur des lignes adaptée au texte
    - Mise en évidence des sections
    - Préparation pour l'impression
    """

    # ========================================================
    # 1. INITIALISATION
    # ========================================================

    if "Interpretations" in workbook.sheetnames:
        del workbook["Interpretations"]

    ws = workbook.create_sheet("Interpretations")

    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 90
    ws.sheet_properties.tabColor = "4472C4"

    # ========================================================
    # 2. COULEURS ET STYLES
    # ========================================================

    dark_blue = "24476B"
    medium_blue = "4472C4"
    light_blue = "D9EAF7"
    light_grey = "F2F5F8"
    white = "FFFFFF"
    dark_grey = "333333"
    warning_fill = "FFF2CC"

    title_font = Font(
        name="Arial",
        size=15,
        bold=True,
        color=white
    )

    subtitle_font = Font(
        name="Arial",
        size=10,
        italic=True,
        color="666666"
    )

    section_font = Font(
        name="Arial",
        size=11,
        bold=True,
        color=white
    )

    header_font = Font(
        name="Arial",
        size=10,
        bold=True,
        color=white
    )

    normal_font = Font(
        name="Arial",
        size=10,
        color=dark_grey
    )

    number_font = Font(
        name="Arial",
        size=10,
        bold=True,
        color=dark_blue
    )

    title_alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True
    )

    left_alignment = Alignment(
        horizontal="left",
        vertical="top",
        wrap_text=True
    )

    center_alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True
    )

    # ========================================================
    # 3. TITRE PRINCIPAL
    # ========================================================

    ws.merge_cells("A1:F1")

    ws["A1"] = "INTERPRÉTATION AUTOMATIQUE DES RÉSULTATS"

    ws["A1"].font = title_font

    ws["A1"].fill = PatternFill(
        fill_type="solid",
        fgColor=dark_blue
    )

    ws["A1"].alignment = title_alignment

    ws.row_dimensions[1].height = 34

    # ========================================================
    # 4. SOUS-TITRE
    # ========================================================

    sections = interpretations_to_rows(
        interpretations
    )

    total_observations = sum(
        len(observations)
        for observations in sections.values()
    )

    ws.merge_cells("A2:F2")

    ws["A2"] = (
        f"{len(sections)} catégorie(s) d'analyse | "
        f"{total_observations} observation(s) générée(s)"
    )

    ws["A2"].font = subtitle_font

    ws["A2"].alignment = title_alignment

    ws.row_dimensions[2].height = 25

    # ========================================================
    # 5. POSITION DE DÉPART
    # ========================================================

    current_row = 4

    # ========================================================
    # 6. FONCTION INTERNE D'AJOUT DE SECTION
    # ========================================================

    def add_section(title, observations):

        nonlocal current_row

        # --------------------------------------------
        # TITRE DE SECTION
        # --------------------------------------------

        ws.merge_cells(
            start_row=current_row,
            start_column=1,
            end_row=current_row,
            end_column=6
        )

        section_cell = ws.cell(
            current_row,
            1,
            title.upper()
        )

        section_cell.font = section_font

        section_cell.fill = PatternFill(
            fill_type="solid",
            fgColor=medium_blue
        )

        section_cell.alignment = Alignment(
            horizontal="left",
            vertical="center"
        )

        ws.row_dimensions[current_row].height = 26

        current_row += 1

        # --------------------------------------------
        # EN-TÊTES DU TABLEAU
        # --------------------------------------------

        number_header = ws.cell(
            current_row,
            1,
            "N°"
        )

        number_header.font = header_font

        number_header.fill = PatternFill(
            fill_type="solid",
            fgColor=dark_blue
        )

        number_header.alignment = center_alignment

        # Préparer les cellules avant la fusion
        for col in range(2, 7):

            cell = ws.cell(
                current_row,
                col
            )

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor=dark_blue
            )

        ws.merge_cells(
            start_row=current_row,
            start_column=2,
            end_row=current_row,
            end_column=6
        )

        observation_header = ws.cell(
            current_row,
            2,
            "OBSERVATION"
        )

        observation_header.font = header_font

        observation_header.fill = PatternFill(
            fill_type="solid",
            fgColor=dark_blue
        )

        observation_header.alignment = center_alignment

        ws.row_dimensions[current_row].height = 25

        current_row += 1

        # --------------------------------------------
        # OBSERVATIONS
        # --------------------------------------------

        if not observations:

            observations = [
                "Aucune observation disponible."
            ]

        for index, observation in enumerate(
            observations,
            start=1
        ):

            observation = str(observation).strip()

            # ----------------------------------------
            # NUMÉRO
            # ----------------------------------------

            number_cell = ws.cell(
                current_row,
                1,
                index
            )

            number_cell.font = number_font

            number_cell.alignment = center_alignment

            # ----------------------------------------
            # PRÉPARATION DES CELLULES
            # ----------------------------------------

            for col in range(2, 7):

                cell = ws.cell(
                    current_row,
                    col
                )

                if index % 2 == 0:

                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor=light_grey
                    )

                else:

                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor=white
                    )

            # ----------------------------------------
            # OBSERVATION
            # ----------------------------------------

            ws.merge_cells(
                start_row=current_row,
                start_column=2,
                end_row=current_row,
                end_column=6
            )

            observation_cell = ws.cell(
                current_row,
                2,
                observation
            )

            observation_cell.font = normal_font

            observation_cell.alignment = left_alignment

            # ----------------------------------------
            # MISE EN ÉVIDENCE DES AVERTISSEMENTS
            # ----------------------------------------

            observation_lower = observation.lower()

            if any(
                keyword in observation_lower
                for keyword in [
                    "attention",
                    "avertissement",
                    "précaution",
                    "risque",
                    "double comptage",
                    "ne démontre pas"
                ]
            ):

                observation_cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor=warning_fill
                )

                number_cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor=warning_fill
                )

            elif index % 2 == 0:

                number_cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor=light_grey
                )

            else:

                number_cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor=white
                )

            # ----------------------------------------
            # HAUTEUR ADAPTÉE AU TEXTE
            # ----------------------------------------

            estimated_lines = max(
                1,
                (len(observation) // 105) + 1,
                observation.count("\n") + 1
            )

            row_height = max(
                30,
                estimated_lines * 16
            )

            ws.row_dimensions[current_row].height = min(
                row_height,
                100
            )

            current_row += 1

        # --------------------------------------------
        # ESPACEMENT ENTRE LES SECTIONS
        # --------------------------------------------

        current_row += 2

    # ========================================================
    # 7. AJOUT DES SECTIONS
    # ========================================================

    if sections:

        for section_title, observations in sections.items():

            add_section(
                section_title,
                observations
            )

    else:

        add_section(
            "Informations générales",
            [
                "Aucune interprétation automatique disponible."
            ]
        )

    # ========================================================
    # 8. NOTE MÉTHODOLOGIQUE GÉNÉRALE
    # ========================================================

    current_row += 1

    ws.merge_cells(
        start_row=current_row,
        start_column=1,
        end_row=current_row,
        end_column=6
    )

    note_title = ws.cell(
        current_row,
        1,
        "NOTE MÉTHODOLOGIQUE"
    )

    note_title.font = section_font

    note_title.fill = PatternFill(
        fill_type="solid",
        fgColor=dark_blue
    )

    note_title.alignment = left_alignment

    current_row += 1

    methodological_note = (
        "Les interprétations sont générées automatiquement "
        "à partir des caractéristiques et des résultats "
        "statistiques du jeu de données. Elles doivent être "
        "examinées en tenant compte du contexte, de la qualité "
        "des données et de l'unité d'observation. Une corrélation "
        "ne constitue pas une preuve de causalité."
    )

    ws.merge_cells(
        start_row=current_row,
        start_column=1,
        end_row=current_row,
        end_column=6
    )

    note_cell = ws.cell(
        current_row,
        1,
        methodological_note
    )

    note_cell.font = normal_font

    note_cell.alignment = left_alignment

    note_cell.fill = PatternFill(
        fill_type="solid",
        fgColor=light_blue
    )

    ws.row_dimensions[current_row].height = 55

    current_row += 1

    # ========================================================
    # 9. LARGEURS DES COLONNES
    # ========================================================

    ws.column_dimensions["A"].width = 9

    for column in ["B", "C", "D", "E", "F"]:

        ws.column_dimensions[column].width = 22

    # ========================================================
    # 10. PARAMÈTRES D'AFFICHAGE
    # ========================================================

    ws.freeze_panes = "A4"

    ws.sheet_view.showGridLines = False

    # ========================================================
    # 11. PARAMÈTRES D'IMPRESSION
    # ========================================================

    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.page_setup.orientation = "landscape"

    ws.page_setup.paperSize = ws.PAPERSIZE_A4

    ws.page_setup.fitToWidth = 1

    ws.page_setup.fitToHeight = 0

    ws.print_title_rows = "1:2"

    ws.print_area = f"A1:F{current_row}"

    return ws

# ============================================================
# 3. GÉNÉRATION DU RAPPORT EXCEL
# ============================================================



def generate_excel_report(
    data,
    profile,
    statistics,
    cleaning_report,
    graph_files,
    output_dir,
    interpretations=None
):
    """Génère un classeur Excel structuré et mis en forme."""

    output_dir = make_output_directory(output_dir)

    output_path = output_dir / "rapport_analyse.xlsx"

    workbook = Workbook()

    workbook.remove(workbook.active)

    workbook.properties.title = REPORT_TITLE
    workbook.properties.subject = "Analyse automatique des données"
    workbook.properties.creator = "DATA ANALYTICS ENGINE"

    # --------------------------------------------------------
    # 1. DONNÉES NETTOYÉES
    # --------------------------------------------------------

    ws_data = add_dataframe_to_excel(
        workbook,
        "Donnees_nettoyees",
        data
    )

    # Formats adaptés aux données
    for column_index, column_name in enumerate(data.columns, start=1):

        if pd.api.types.is_datetime64_any_dtype(data[column_name]):

            for row_index in range(2, len(data) + 2):
                ws_data.cell(
                    row=row_index,
                    column=column_index
                ).number_format = "dd/mm/yyyy"

        elif pd.api.types.is_integer_dtype(data[column_name]):

            for row_index in range(2, len(data) + 2):
                ws_data.cell(
                    row=row_index,
                    column=column_index
                ).number_format = "#,##0"

        elif pd.api.types.is_float_dtype(data[column_name]):

            for row_index in range(2, len(data) + 2):
                ws_data.cell(
                    row=row_index,
                    column=column_index
                ).number_format = "#,##0.00"

    # --------------------------------------------------------
    # 2. PROFILAGE
    # --------------------------------------------------------

    create_profile_sheet(
        workbook,
        profile
    )

    # --------------------------------------------------------
    # 3. STATISTIQUES
    # --------------------------------------------------------

    create_statistics_sheet(
        workbook,
        statistics
    )

    # --------------------------------------------------------
    # 4. INTERPRÉTATIONS
    # --------------------------------------------------------

    create_interpretations_sheet(
        workbook,
        interpretations
    )

    # --------------------------------------------------------
    # 5. NETTOYAGE
    # --------------------------------------------------------

    cleaning_report = cleaning_report or {}

    dates_converted = cleaning_report.get(
        "dates_converted", []
    )

    if isinstance(dates_converted, (list, tuple)):
        dates_result = (
            ", ".join(str(date) for date in dates_converted)
            if dates_converted
            else "Aucune"
        )
    else:
        dates_result = str(dates_converted)

    cleaning_rows = [
        [
            "Noms de colonnes corrigés",
            cleaning_report.get("columns_renamed", 0)
        ],
        [
            "Espaces nettoyés",
            cleaning_report.get("spaces_cleaned", 0)
        ],
        [
            "Cellules vides converties en valeurs manquantes",
            cleaning_report.get("empty_values_converted", 0)
        ],
        [
            "Variables temporelles converties",
            dates_result
        ]
    ]

    cleaning_df = pd.DataFrame(
        cleaning_rows,
        columns=["Opération", "Résultat"]
    )

    add_dataframe_to_excel(
        workbook,
        "Nettoyage",
        cleaning_df
    )

    # --------------------------------------------------------
    # 6. GRAPHIQUES
    # --------------------------------------------------------

    ws = workbook.create_sheet("Graphiques")

    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:F1")
    ws["A1"] = "GRAPHIQUES DE L'ANALYSE"
    ws["A1"].font = Font(
        bold=True,
        size=16,
        color="FFFFFF"
    )
    ws["A1"].fill = PatternFill(
        fill_type="solid",
        fgColor="24476B"
    )
    ws["A1"].alignment = Alignment(
        horizontal="center"
    )

    ws.row_dimensions[1].height = 30

    current_row = 3

    valid_graphs = [
        Path(path)
        for path in (graph_files or [])
        if Path(path).exists()
    ]

    if valid_graphs:

        for graph_path in valid_graphs:

            ws.cell(
                row=current_row,
                column=1,
                value=graph_path.stem.replace("_", " ")
            )

            ws.cell(
                row=current_row,
                column=1
            ).font = Font(
                bold=True,
                size=11,
                color="24476B"
            )

            image = ExcelImage(str(graph_path))

            image.width = 520
            image.height = 310

            ws.add_image(
                image,
                f"A{current_row + 1}"
            )

            current_row += 22

    else:

        ws["A3"] = "Aucun graphique disponible."

    ws.column_dimensions["A"].width = 70

    # --------------------------------------------------------
    # 7. ACCUEIL
    # --------------------------------------------------------

    create_excel_dashboard(
        workbook,
        data,
        graph_files,
        profile,
        statistics,
        interpretations
    )

    # --------------------------------------------------------
    # ENREGISTREMENT
    # --------------------------------------------------------

    workbook.active = 0

    workbook.save(output_path)

    print(f"Rapport Excel créé : {output_path}")

    return str(output_path)


# ============================================================
# 4. MOTEUR PRINCIPAL DE GÉNÉRATION DES RAPPORTS
# ============================================================

def generate_reports(
    data,
    profile,
    statistics,
    cleaning_report,
    graph_files,
    output_dir=DEFAULT_OUTPUT_DIR,
    interpretations=None
):
    """
    Génère automatiquement les rapports Word, PDF et Excel.

    Retourne les chemins des fichiers créés.
    """

    output_dir = make_output_directory(output_dir)

    print("\n" + "=" * 60)
    print("GÉNÉRATION AUTOMATIQUE DES RAPPORTS")
    print("=" * 60)

    reports = {}

    # --------------------------------------------------------
    # Rapport Word
    # --------------------------------------------------------

    reports["word"] = generate_word_report(
        data,
        profile,
        statistics,
        cleaning_report,
        graph_files,
        output_dir,
        interpretations
    )

    # --------------------------------------------------------
    # Rapport PDF
    # --------------------------------------------------------

    reports["pdf"] = generate_pdf_report(
        data,
        profile,
        statistics,
        cleaning_report,
        graph_files,
        output_dir,
        interpretations
    )

    # --------------------------------------------------------
    # Rapport Excel
    # --------------------------------------------------------

    reports["excel"] = generate_excel_report(
        data,
        profile,
        statistics,
        cleaning_report,
        graph_files,
        output_dir,
        interpretations
    )

    # --------------------------------------------------------
    # Résumé
    # --------------------------------------------------------

    print("\n" + "-" * 60)
    print("TOUS LES RAPPORTS ONT ÉTÉ GÉNÉRÉS")
    print("-" * 60)

    for report_type, path in reports.items():

        print(
            f"{report_type.upper()} : {path}"
        )

    return reports
