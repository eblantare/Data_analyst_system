
from pathlib import Path
from uuid import uuid4
from datetime import date, datetime

import pandas as pd
from fastapi.responses import FileResponse
from engine.report import generate_reports

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from engine.loader import load_data, inspect_excel_sheets
from engine.profiler import profile_data
from engine.statistics import analyze_data
from engine.cleaner import clean_data

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = BASE_DIR / "data" / "input" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024

SUPPORTED_EXTENSIONS = {
    ".xlsx": "Excel",
    ".xls": "Excel",
    ".csv": "CSV",
}


# ============================================================
# APPLICATION FASTAPI
# ============================================================

app = FastAPI(
    title="Data Analytics Engine API",
    description="API de gestion et d'analyse des données.",
    version="1.1.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# DATASET ACTIF
# ============================================================

ACTIVE_DATASET = None
CLEANED_DATA = None
CLEANING_REPORT = None
GENERATED_REPORTS = {}

# ============================================================
# MODÈLE DE SÉLECTION DU FEUILLET
# ============================================================

class SheetSelection(BaseModel):
    sheet_name: str


# ============================================================
# CONVERSION DES VALEURS POUR JSON
# ============================================================

def convert_value(value):

    if pd.isna(value):
        return None

    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()

    if hasattr(value, "item"):
        return value.item()

    return value


# ============================================================
# APERÇU DES DONNÉES
# ============================================================

def generate_preview(data, limit=10):

    preview = []

    for _, row in data.head(limit).iterrows():

        preview.append({
            str(column): convert_value(value)
            for column, value in row.items()
        })

    return preview


# ============================================================
# CHARGEMENT DU DATASET ACTIF
# ============================================================

def get_active_data():

    if ACTIVE_DATASET is None:
        raise HTTPException(
            status_code=404,
            detail="Aucun dataset actif. Importez d'abord un fichier."
        )

    file_path = Path(ACTIVE_DATASET["path"])

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Le fichier du dataset actif est introuvable."
        )

    try:

        data = load_data(
            file_path,
            sheet_name=ACTIVE_DATASET["selected_sheet"]
        )

        return data

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Erreur pendant le chargement des données : {str(error)}"
        )

# ============================================================
# DONNÉES UTILISÉES POUR LES ANALYSES
# ============================================================

def get_analysis_data():

    global CLEANED_DATA

    if CLEANED_DATA is not None:
        return CLEANED_DATA

    return get_active_data()

# ============================================================
# INFORMATIONS DU DATASET
# ============================================================

def get_dataset_metadata(data=None):
    """
    Construit les métadonnées du dataset actif.

    La réponse conserve les informations nécessaires
    au frontend, notamment :
    - columns
    - preview
    - selected_sheet
    - sheets
    """

    if ACTIVE_DATASET is None:
        return None

    metadata = {
        "id": ACTIVE_DATASET["id"],
        "name": ACTIVE_DATASET["original_name"],
        "format": ACTIVE_DATASET["format"],
        "rows": ACTIVE_DATASET["rows"],
        "columns_count": ACTIVE_DATASET["columns_count"],
        "columns": ACTIVE_DATASET.get("columns", []),
        "selected_sheet": ACTIVE_DATASET["selected_sheet"],
        "sheets": ACTIVE_DATASET["sheets"],
        "imported_at": ACTIVE_DATASET["imported_at"],
    }

    if data is not None:
        metadata["rows"] = int(data.shape[0])
        metadata["columns_count"] = int(data.shape[1])
        metadata["columns"] = [
            str(column)
            for column in data.columns
        ]

        # IMPORTANT :
        # Le frontend actuel utilise result.dataset.preview
        metadata["preview"] = generate_preview(data)

    else:
        metadata["preview"] = []

    return metadata


# ============================================================
# ROUTE DE TEST
# ============================================================

@app.get("/api/health")
def health_check():

    return {
        "status": "success",
        "message": "Data Analytics Engine API opérationnelle.",
        "version": "1.1.0"
    }


# ============================================================
# DATASET ACTIF
# ============================================================

@app.get("/api/dataset/active")
def get_active_dataset():

    if ACTIVE_DATASET is None:

        return {
            "status": "success",
            "active": False,
            "message": "Aucun dataset actif."
        }

    return {
        "status": "success",
        "active": True,
        "dataset": ACTIVE_DATASET
    }


# ============================================================
# LISTE DES FEUILLETS DISPONIBLES
# ============================================================

@app.get("/api/dataset/sheets")
def get_dataset_sheets():

    if ACTIVE_DATASET is None:
        raise HTTPException(
            status_code=404,
            detail="Aucun dataset actif."
        )

    return {
        "status": "success",
        "selected_sheet": ACTIVE_DATASET["selected_sheet"],
        "sheets": ACTIVE_DATASET["sheets"]
    }


# ============================================================
# SÉLECTION D'UN FEUILLET
# ============================================================

@app.post("/api/dataset/sheet")
def select_dataset_sheet(selection: SheetSelection):

    global ACTIVE_DATASET, CLEANED_DATA, CLEANING_REPORT

    if ACTIVE_DATASET is None:
        raise HTTPException(
            status_code=404,
            detail="Aucun dataset actif."
        )

    if ACTIVE_DATASET["format"] != "Excel":
        raise HTTPException(
            status_code=400,
            detail="La sélection de feuillet est réservée aux fichiers Excel."
        )

    sheet_name = selection.sheet_name

    available_sheets = [
        sheet["name"]
        for sheet in ACTIVE_DATASET["sheets"]
    ]

    if sheet_name not in available_sheets:
        raise HTTPException(
            status_code=400,
            detail=f"Feuillet introuvable : {sheet_name}"
        )

    file_path = Path(ACTIVE_DATASET["path"])

    try:

        data = load_data(
            file_path,
            sheet_name=sheet_name
        )

        if data.empty:
            raise HTTPException(
                status_code=400,
                detail="Le feuillet sélectionné ne contient aucune donnée."
            )

        # Mise à jour du feuillet actif
        ACTIVE_DATASET["selected_sheet"] = sheet_name
        # Réinitialisation du nettoyage lors du changement de feuille
        CLEANED_DATA = None
        CLEANING_REPORT = None
        ACTIVE_DATASET["rows"] = int(data.shape[0])
        ACTIVE_DATASET["columns_count"] = int(data.shape[1])
        ACTIVE_DATASET["columns"] = [
            str(column) for column in data.columns
        ]

        return {
            "status": "success",
            "message": f"Feuillet '{sheet_name}' sélectionné avec succès.",
            "dataset": get_dataset_metadata(data),
            "preview": generate_preview(data)
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur pendant la sélection du feuillet : {str(error)}"
        )

# ============================================================
# NETTOYAGE DU DATASET ACTIF
# ============================================================

@app.post("/api/dataset/clean")
def clean_active_dataset():

    global CLEANED_DATA, CLEANING_REPORT

    # Récupération des données originales
    data = get_active_data()

    try:

        # Exécution du nettoyage
        cleaned_data, cleaning_report = clean_data(data)

        # Conservation du résultat en mémoire
        CLEANED_DATA = cleaned_data
        CLEANING_REPORT = cleaning_report

        return {
            "status": "success",
            "message": "Nettoyage effectué avec succès.",
            "dataset": get_dataset_metadata(cleaned_data),
            "cleaning_report": cleaning_report,
            "preview": generate_preview(cleaned_data)
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Erreur pendant le nettoyage : {str(error)}"
        )


# ============================================================
# PROFILAGE DU DATASET ACTIF
# ============================================================

@app.get("/api/dataset/profile")

def get_dataset_profile():

    data = get_analysis_data()

    try:

        profile = profile_data(data)

        return {
            "status": "success",
            "dataset": get_dataset_metadata(data),
            "profile": profile
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Erreur pendant le profilage : {str(error)}"
        )


# ============================================================
# STATISTIQUES DU DATASET ACTIF
# ============================================================

@app.get("/api/dataset/statistics")
def get_dataset_statistics():

    data = get_analysis_data()

    try:

        profile = profile_data(data)

        statistics = analyze_data(
            data,
            profile
        )

        return {
            "status": "success",
            "dataset": get_dataset_metadata(data),
            "statistics": statistics
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Erreur pendant l'analyse statistique : {str(error)}"
        )


# ============================================================
# IMPORTATION DES FICHIERS
# ============================================================

@app.post("/api/import")
async def import_file(file: UploadFile = File(...)):

    global ACTIVE_DATASET, CLEANED_DATA, CLEANING_REPORT

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Aucun nom de fichier fourni."
        )

    original_filename = Path(file.filename).name
    extension = Path(original_filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Format non supporté. "
                "Formats acceptés : Excel (.xlsx, .xls) et CSV (.csv)."
            )
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Le fichier est vide."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Le fichier dépasse la limite autorisée de 20 Mo."
        )

    stored_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    try:

        # Enregistrement du fichier
        file_path.write_bytes(content)

        # ----------------------------------------------------
        # DÉTECTION DES FEUILLETS EXCEL
        # ----------------------------------------------------

        if extension in [".xlsx", ".xls"]:

            sheets = inspect_excel_sheets(file_path)

            if not sheets:
                raise ValueError(
                    "Le classeur ne contient aucun feuillet."
                )

            # Premier feuillet sélectionné par défaut
            selected_sheet = sheets[0]["name"]

        else:

            sheets = []
            selected_sheet = None

        # ----------------------------------------------------
        # CHARGEMENT DU FEUILLET INITIAL
        # ----------------------------------------------------

        data = load_data(
            file_path,
            sheet_name=selected_sheet
        )

        if data.empty:
            raise ValueError(
                "Le fichier ne contient aucune ligne de données."
            )

        if len(data.columns) == 0:
            raise ValueError(
                "Le fichier ne contient aucune colonne."
            )

        dataset_id = uuid4().hex
        imported_at = datetime.now().isoformat()

        preview = generate_preview(data)

        # ----------------------------------------------------
        # ENREGISTREMENT DU DATASET ACTIF
        # ----------------------------------------------------

        ACTIVE_DATASET = {
            "id": dataset_id,
            "original_name": original_filename,
            "stored_name": stored_filename,
            "path": str(file_path),
            "format": SUPPORTED_EXTENSIONS[extension],
            "size_bytes": len(content),

            "rows": int(data.shape[0]),
            "columns_count": int(data.shape[1]),
            "columns": [
                str(column) for column in data.columns
            ],

            "selected_sheet": selected_sheet,
            "sheets": sheets,

            "imported_at": imported_at,
        }
        # Réinitialisation du nettoyage pour le nouveau dataset
        CLEANED_DATA = None
        CLEANING_REPORT = None

        # ----------------------------------------------------
        # RÉPONSE AU FRONTEND
        # ----------------------------------------------------

        return {
            "status": "success",
            "message": "Fichier importé avec succès.",

            "file": {
                "original_name": original_filename,
                "stored_name": stored_filename,
                "format": SUPPORTED_EXTENSIONS[extension],
                "size_bytes": len(content)
            },

            "dataset": get_dataset_metadata(data),

            "preview": preview
        }

    except HTTPException:
        raise

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur pendant l'importation : {str(error)}"
        )

    finally:
        await file.close()

# ============================================================
# GENERATION ET TELECHARGEMENT DES RAPPORTS
# ============================================================

@app.post("/api/reports/generate")
def generate_dataset_reports():

    global GENERATED_REPORTS

    try:
        data = get_analysis_data()

        # Profilage
        profile = profile_data(data)

        # Statistiques
        statistics = analyze_data(data, profile)

        # Interprétations disponibles
        interpretations = (
            statistics.get("interpretations")
            if isinstance(statistics, dict)
            else None
        )

        # Génération Word, PDF et Excel
        reports = generate_reports(
            data=data,
            profile=profile,
            statistics=statistics,
            cleaning_report=CLEANING_REPORT or {},
            graph_files=[],
            interpretations=interpretations
        )

        GENERATED_REPORTS = {
            name: str(path)
            for name, path in reports.items()
        }

        return {
            "status": "success",
            "message": "Les rapports ont été générés avec succès.",
            "reports": {
                name: f"/api/reports/{name}"
                for name in GENERATED_REPORTS
            }
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur pendant la génération des rapports : {str(error)}"
        )


@app.get("/api/reports/{report_type}")
def download_dataset_report(report_type: str):

    if report_type not in ("word", "pdf", "excel"):
        raise HTTPException(
            status_code=400,
            detail="Format de rapport non pris en charge."
        )

    report_path = GENERATED_REPORTS.get(report_type)

    if not report_path:
        raise HTTPException(
            status_code=404,
            detail="Aucun rapport disponible. Générez d'abord les rapports."
        )

    path = Path(report_path)

    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Le fichier du rapport est introuvable."
        )

    media_types = {
        "word": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pdf": "application/pdf",
        "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    }

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type=media_types[report_type]
    )
