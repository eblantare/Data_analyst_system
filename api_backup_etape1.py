
from pathlib import Path
from uuid import uuid4
from datetime import date, datetime

import pandas as pd

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from engine.loader import load_data


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = BASE_DIR / "data" / "input" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 Mo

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
    version="1.0.0"
)


# ============================================================
# CORS : AUTORISER NEXT.JS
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
# FONCTION DE CONVERSION JSON
# ============================================================

def convert_value(value):
    """
    Convertit les valeurs Pandas et NumPy en valeurs JSON.
    """

    if pd.isna(value):
        return None

    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()

    if hasattr(value, "item"):
        return value.item()

    return value


# ============================================================
# ROUTE DE TEST
# ============================================================

@app.get("/api/health")
def health_check():

    return {
        "status": "success",
        "message": "Data Analytics Engine API opérationnelle.",
        "version": "1.0.0"
    }


# ============================================================
# IMPORTATION DES FICHIERS
# ============================================================

@app.post("/api/import")
async def import_file(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Aucun nom de fichier fourni."
        )

    original_filename = Path(file.filename).name
    extension = Path(original_filename).suffix.lower()

    # Vérification du format
    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Format non supporté. "
                "Formats acceptés : Excel (.xlsx, .xls) et CSV (.csv)."
            )
        )

    # Lecture du fichier avec limite de taille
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

    # Nom unique pour éviter les collisions
    stored_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    try:

        # Enregistrement du fichier
        file_path.write_bytes(content)

        # Chargement avec le moteur existant
        data = load_data(file_path)

        # Vérification des données
        if data.empty:
            raise ValueError(
                "Le fichier ne contient aucune ligne de données."
            )

        if len(data.columns) == 0:
            raise ValueError(
                "Le fichier ne contient aucune colonne."
            )

        # Aperçu des 10 premières lignes
        preview = []

        for _, row in data.head(10).iterrows():

            preview.append({
                str(column): convert_value(value)
                for column, value in row.items()
            })

        return {
            "status": "success",
            "message": "Fichier importé avec succès.",

            "file": {
                "original_name": original_filename,
                "stored_name": stored_filename,
                "format": SUPPORTED_EXTENSIONS[extension],
                "size_bytes": len(content)
            },

            "dataset": {
                "rows": int(data.shape[0]),
                "columns_count": int(data.shape[1]),
                "columns": [str(col) for col in data.columns],
                "preview": preview
            }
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
