
import re
import unicodedata
import pandas as pd


# ============================================================
# NORMALISATION DES NOMS DE VARIABLES
# ============================================================

def normalize_name(name):
    """Normalise un nom pour faciliter sa classification."""

    value = str(name).strip().lower()

    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    return value


# ============================================================
# DÉTECTION DES IDENTIFIANTS
# ============================================================

def is_identifier_column(column):
    """
    Détecte les identifiants métier et les identifiants
    ou métadonnées techniques générés par les outils de collecte.
    """
    name = normalize_name(column)

    patterns = [
        # Identifiants métier
        r"\bid\b",
        r"\bidentifiant\b",
        r"\bmatricule\b",
        r"\btelephone\b",
        r"\btel\b",
        r"\bnumero\b",
        r"\bn°\b",
        r"\bcode\b",
        r"\bimmatriculation\b",
        r"\bserial\b",
        r"\bref\b",
        r"\breference\b",

        # Identifiants techniques
        r"(^|_)index($|_)",
        r"uuid",
        r"guid",
        r"submission.*id",
        r"submission.*uuid",
        r"rootuuid",
        r"version",

        # Métadonnées techniques de collecte
        r"parent.*table.*name",
        r"submission.*status",
    ]

    # Détection des coordonnées de contact d'un responsable
    contact_patterns = [
        r"\bcontact\b.*\bresponsable\b",
        r"\bresponsable\b.*\bcontact\b",
        r"\bcontact\b.*\btelephone\b",
        r"\btelephone\b.*\bcontact\b",
    ]

    if any(re.search(pattern, name) for pattern in patterns):
        return True

    if any(re.search(pattern, name) for pattern in contact_patterns):
        return True

    return False


# ============================================================
# DÉTECTION DES VARIABLES GÉOGRAPHIQUES
# ============================================================


def is_geographic_column(column):
    """
    Identifie uniquement les véritables variables géographiques.
    """

    name = normalize_name(column)

    geographic_columns = {
        "region sanitaire",
        "district sanitaire",
        "formation sanitaire",
    }

    return name in geographic_columns



# ============================================================
# DÉTECTION DES INDICATEURS BINAIRES
# ============================================================

def is_binary_indicator(series, column):
    """
    Détecte prudemment les indicateurs binaires numériques.

    Une variable numérique 0/1 n'est classée booléenne
    que si son nom indique vraisemblablement un indicateur.
    """

    name = normalize_name(column)

    indicator_terms = [
        "disponible",
        "disponibilite",
        "effectue",
        "effectuee",
        "realise",
        "realisee",
        "accredite",
        "accreditee",
        "existe",
        "fonctionnel",
        "fonctionnelle",
        "presence",
        "absence",
        "respecte",
        "conforme",
        "oui_non",
        "actif",
        "active",
        "eligible",
        "vaccination",
    ]

    has_indicator_name = any(
        term in name
        for term in indicator_terms
    )

    if not has_indicator_name:
        return False

    values = pd.to_numeric(
        series.dropna(),
        errors="coerce"
    ).dropna()

    if values.empty:
        return False

    return set(values.unique()).issubset({0, 1})


# ============================================================
# DÉTECTION DES VARIABLES BOOLÉENNES TEXTUELLES
# ============================================================

def is_text_boolean(series):
    """
    Détecte les variables textuelles Oui/Non,
    Yes/No, Vrai/Faux, etc.
    """

    values = (
        series.dropna()
        .astype(str)
        .str.strip()
        .str.lower()
    )

    if values.empty:
        return False

    accepted_values = {
        "oui",
        "non",
        "yes",
        "no",
        "true",
        "false",
        "vrai",
        "faux",
    }

    unique_values = set(values.unique())

    return (
        len(unique_values) <= 2
        and unique_values.issubset(accepted_values)
    )


# ============================================================
# DÉTECTION DU TYPE LOGIQUE D'UNE VARIABLE
# ============================================================

def detect_variable_type(series, column=None):
    """
    Détermine automatiquement le type logique d'une variable.

    Types retournés :
        - numérique
        - booléen
        - temporelle
        - catégorielle
        - textuelle
        - identifiant
    """

    if series.dropna().empty:
        return "catégorielle"

    # --------------------------------------------------------
    # 1. Identifiants et contacts
    # --------------------------------------------------------

    if column is not None and is_identifier_column(column):
        return "identifiant"

    # --------------------------------------------------------
    # 1.2 Variables géographiques
    # --------------------------------------------------------

    if column is not None and is_geographic_column(column):
        return "géographique"

    # --------------------------------------------------------
    # 2. Booléen natif
    # --------------------------------------------------------

    if pd.api.types.is_bool_dtype(series):
        return "booléen"

    # --------------------------------------------------------
    # 3. Dates déjà reconnues par pandas
    # --------------------------------------------------------

    if pd.api.types.is_datetime64_any_dtype(series):
        return "temporelle"

    # --------------------------------------------------------
    # 4. Variables numériques
    # --------------------------------------------------------

    if pd.api.types.is_numeric_dtype(series):

        if column is not None and is_binary_indicator(
            series,
            column
        ):
            return "booléen"

        return "numérique"

    # --------------------------------------------------------
    # 5. Chaînes de caractères
    # --------------------------------------------------------

    if (
        pd.api.types.is_object_dtype(series)
        or pd.api.types.is_string_dtype(series)
    ):

        non_null = (
            series.dropna()
            .astype(str)
            .str.strip()
        )

        if non_null.empty:
            return "catégorielle"

        # ----------------------------------------------------
        # 5.1 Variables Oui/Non
        # ----------------------------------------------------

        if is_text_boolean(non_null):
            return "booléen"

        # ----------------------------------------------------
        # 5.2 Formats de dates explicites
        # ----------------------------------------------------

        date_patterns = [
            r"^\d{4}-\d{2}$",
            r"^\d{4}-\d{2}-\d{2}$",
            r"^\d{4}/\d{2}/\d{2}$",
            r"^\d{2}/\d{2}/\d{4}$",
            r"^\d{2}-\d{2}-\d{4}$",
        ]

        for pattern in date_patterns:

            if non_null.str.match(
                pattern
            ).all():
                return "temporelle"

        # ----------------------------------------------------
        # 5.3 Conversion automatique en dates
        # ----------------------------------------------------

        converted = pd.to_datetime(
            non_null,
            errors="coerce",
            format="mixed"
        )

        success_rate = converted.notna().mean()

        if success_rate >= 0.80:
            return "temporelle"

        # ----------------------------------------------------
        # 5.4 Détection des variables textuelles longues
        # ----------------------------------------------------
        #
        # Une variable est considérée comme "textuelle"
        # lorsqu'elle contient principalement du texte libre
        # plutôt que de courtes modalités répétées.
        #
        # Critères combinés :
        #   - longueur moyenne >= 40 caractères
        #   - longueur médiane >= 25 caractères
        #   - au moins 3 valeurs distinctes
        #   - diversité suffisante des valeurs
        #
        # Cela permet notamment de distinguer :
        #
        #   District sanitaire
        #       -> catégorielle
        #
        #   Constat
        #       -> textuelle
        #
        #   Action prise
        #       -> textuelle
        #

        lengths = non_null.str.len()

        mean_length = lengths.mean()
        median_length = lengths.median()
        unique_count = non_null.nunique()
        total_count = len(non_null)

        uniqueness_rate = (
            unique_count / total_count
            if total_count > 0
            else 0
        )

        if (
            mean_length >= 40
            and median_length >= 25
            and unique_count >= 3
            and uniqueness_rate >= 0.50
        ):
            return "textuelle"

    return "catégorielle"


# ============================================================
# NORMALISATION DES DATES
# ============================================================

def normalize_date_series(series):
    """Convertit une série temporelle en datetime."""

    return pd.to_datetime(
        series,
        errors="coerce",
        format="mixed"
    )


# ============================================================
# PROFILAGE AUTOMATIQUE
# ============================================================

def profile_data(data):
    """
    Analyse automatiquement la structure d'un DataFrame.

    Identifie les variables quantitatives, catégorielles,
    temporelles, booléennes et les identifiants.

    Les statistiques numériques ne sont pas calculées
    sur les variables identifiées comme des identifiants.
    """

    rows = len(data)

    profile = {
        "rows": rows,
        "columns": len(data.columns),
        "missing_values": int(
            data.isna().sum().sum()
        ),
        "duplicates": int(
            data.duplicated().sum()
        ),
        "variables": [],
        "sample_size_warning": None,
        "sample_size_level": "normal",
    }

    # --------------------------------------------------------
    # AVERTISSEMENT SUR LA TAILLE DE L'ÉCHANTILLON
    # --------------------------------------------------------

    if rows < 10:

        profile["sample_size_level"] = "critique"

        profile["sample_size_warning"] = (
            f"Le jeu de données contient seulement {rows} "
            "observations. Les statistiques descriptives "
            "et les corrélations doivent être interprétées "
            "avec une grande prudence."
        )

    elif rows < 30:

        profile["sample_size_level"] = "faible"

        profile["sample_size_warning"] = (
            f"Le jeu de données contient {rows} observations. "
            "La taille de l'échantillon est limitée. "
            "Les résultats statistiques doivent être "
            "interprétés avec prudence."
        )

    # --------------------------------------------------------
    # ANALYSE DE CHAQUE VARIABLE
    # --------------------------------------------------------

    for column in data.columns:

        serie = data[column]

        variable_type = detect_variable_type(
            serie,
            column
        )

        variable = {
            "name": str(column),
            "dtype": str(serie.dtype),
            "type": variable_type,
            "missing": int(serie.isna().sum()),
            "unique": int(
                serie.nunique(dropna=True)
            ),
        }

        # ----------------------------------------------------
        # IDENTIFIANT
        # ----------------------------------------------------

        if variable_type == "identifiant":

            variable["role"] = "identifiant"

            variable["description"] = (
                "Variable probablement destinée à identifier "
                "une personne, une structure, un contact "
                "ou un enregistrement."
            )

        # ----------------------------------------------------
        # NUMÉRIQUE
        # ----------------------------------------------------

        elif variable_type == "numérique":

            clean = pd.to_numeric(
                serie,
                errors="coerce"
            ).dropna()

            if not clean.empty:

                variable["role"] = "quantitative"

                variable["min"] = float(clean.min())
                variable["max"] = float(clean.max())
                variable["mean"] = float(clean.mean())
                variable["median"] = float(clean.median())

                std = clean.std()

                variable["std"] = (
                    float(std)
                    if pd.notna(std)
                    else None
                )

        # ----------------------------------------------------
        # BOOLÉEN
        # ----------------------------------------------------

        elif variable_type == "booléen":

            variable["role"] = "indicateur_binaire"

            values = serie.dropna()

            if not values.empty:

                normalized = (
                    values.astype(str)
                    .str.strip()
                    .str.lower()
                )

                variable["modalities"] = (
                    normalized.value_counts()
                    .to_dict()
                )

        # ----------------------------------------------------
        # TEMPORELLE
        # ----------------------------------------------------

        elif variable_type == "temporelle":

            dates = normalize_date_series(
                serie
            ).dropna()

            if not dates.empty:

                variable["role"] = "temporelle"

                variable["min_date"] = str(
                    dates.min()
                )

                variable["max_date"] = str(
                    dates.max()
                )

                variable["unique_dates"] = int(
                    dates.nunique()
                )

        # ----------------------------------------------------
        # VARIABLES GÉOGRAPHIQUES
        # ----------------------------------------------------

        elif variable_type == "géographique":

            variable["role"] = "qualitative_géographique"

            variable["modalities"] = (
                serie.dropna()
                .astype(str)
                .str.strip()
                .value_counts()
                .to_dict()
            )

            variable["geographic_level"] = (
                normalize_name(column)
            )


        # ----------------------------------------------------
        # CATÉGORIELLE
        # ----------------------------------------------------

        elif variable_type == "catégorielle":

            variable["role"] = "qualitative"

            variable["modalities"] = (
                serie.dropna()
                .astype(str)
                .value_counts()
                .to_dict()
            )

        profile["variables"].append(variable)

    return profile


# ============================================================
# AFFICHAGE DU PROFIL
# ============================================================

def display_profile(profile):
    """Affiche le profil de manière lisible."""

    print("\n" + "=" * 60)
    print("DIAGNOSTIC AUTOMATIQUE DE LA BASE")
    print("=" * 60)

    print(f"\nNombre de lignes       : {profile['rows']:,}")
    print(f"Nombre de colonnes     : {profile['columns']:,}")
    print(f"Valeurs manquantes     : {profile['missing_values']:,}")
    print(f"Doublons               : {profile['duplicates']:,}")

    if profile.get("sample_size_warning"):
        print("\nATTENTION :")
        print(profile["sample_size_warning"])

    print("\n" + "-" * 60)
    print("VARIABLES")
    print("-" * 60)

    for variable in profile["variables"]:

        print(f"\nVariable : {variable['name']}")
        print(f"Type     : {variable['type']}")
        print(f"Rôle     : {variable.get('role', 'non défini')}")
        print(f"Type pandas : {variable['dtype']}")
        print(f"Valeurs uniques : {variable['unique']}")
        print(f"Valeurs manquantes : {variable['missing']}")

        if variable["type"] == "numérique":

            print(f"Minimum    : {variable['min']:.2f}")
            print(f"Maximum    : {variable['max']:.2f}")
            print(f"Moyenne    : {variable['mean']:.2f}")
            print(f"Médiane    : {variable['median']:.2f}")

            if variable["std"] is not None:
                print(f"Écart-type : {variable['std']:.2f}")

        elif variable["type"] == "temporelle":

            print(f"Première date : {variable['min_date']}")
            print(f"Dernière date : {variable['max_date']}")
            print(f"Dates uniques : {variable['unique_dates']}")

        elif variable["type"] in [
            "catégorielle",
            "booléen",
            "géographique"
        ]:

            print("Modalités :")

            for modality, count in variable.get(
                "modalities", {}
            ).items():

                print(f"  - {modality} : {count}")

        elif variable["type"] == "identifiant":

            print("Variable exclue des statistiques quantitatives.")
