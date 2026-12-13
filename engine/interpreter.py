import re
import unicodedata
import pandas as pd
import numpy as np


# ============================================================
# OUTILS INTERNES
# ============================================================

def _is_temporal_column(data, column, profile):
    """
    Détermine si une colonne est temporelle à partir
    de son type pandas ou des informations du profiler.
    """

    if pd.api.types.is_datetime64_any_dtype(data[column]):
        return True

    variables = profile.get("variables", [])

    if isinstance(variables, dict):
        variable_info = variables.get(column, {})
        return variable_info.get("type") == "temporelle"

    for variable in variables:
        if variable.get("name") == column:
            return variable.get("type") == "temporelle"

    return False


def _format_number(value):
    """
    Formate les nombres pour une lecture en français.
    """

    if pd.isna(value):
        return "non disponible"

    return f"{value:,.2f}".replace(",", " ").replace(".", ",")


def _column_semantic_type(column):
    """
    Essaie d'identifier prudemment la nature sémantique
    d'une variable numérique à partir de son nom.

    Cette fonction ne prétend pas connaître la signification
    réelle de la variable. Elle sert uniquement à adapter
    les formulations de l'interprétation.
    """

    name = str(column).strip().lower()

    indicator_terms = {
        "cas": (
            "cas",
            "case",
            "cases",
            "cas_paludisme",
            "cas_confirmes",
            "cas_confirmés",
            "cas_suspects",
            "cas suspects",
        ),
        "population": (
            "population",
            "pop",
            "effectif",
            "denominateur",
            "dénominateur",
            "denominator",
            "population_cible",
            "population cible",
        ),
        "taux": (
            "taux",
            "rate",
            "incidence",
            "prevalence",
            "prévalence",
            "incidence_rate",
            "prevalence_rate",
        ),
        "proportion": (
            "proportion",
            "pourcentage",
            "pourcent",
            "percentage",
            "percent",
            "%",
            "ratio",
        ),
        "montant": (
            "montant",
            "cout",
            "coût",
            "budget",
            "depense",
            "dépense",
            "revenu",
            "recette",
            "prix",
            "amount",
            "cost",
        ),
        "duree": (
            "duree",
            "durée",
            "delai",
            "délai",
            "duration",
        ),
    }

    for semantic_type, terms in indicator_terms.items():

        for term in terms:

            if (
                name == term
                or name.startswith(term + "_")
                or name.endswith("_" + term)
                or f"_{term}_" in name
                or term in name
            ):
                return semantic_type

    return "inconnue"


def _interpret_numeric(data, numeric_columns):
    """
    Interprète les variables numériques.

    L'interprétation reste descriptive : elle ne suppose pas
    qu'une variable numérique représente nécessairement un
    indicateur cumulable.
    """

    observations = []

    for column in numeric_columns:

        series = pd.to_numeric(
            data[column],
            errors="coerce"
        ).dropna()

        if series.empty:
            continue

        mean_value = series.mean()
        median_value = series.median()
        min_value = series.min()
        max_value = series.max()
        std_value = series.std()
        count = len(series)

        semantic_type = _column_semantic_type(column)

        if semantic_type == "cas":
            variable_label = (
                f"La variable « {column} », identifiée comme "
                f"un indicateur de cas à partir de son nom, "
            )

        elif semantic_type == "population":
            variable_label = (
                f"La variable « {column} », susceptible de représenter "
                f"une population ou un dénominateur, "
            )

        elif semantic_type == "taux":
            variable_label = (
                f"La variable « {column} », susceptible de représenter "
                f"un taux ou une mesure apparentée, "
            )

        elif semantic_type == "proportion":
            variable_label = (
                f"La variable « {column} », susceptible de représenter "
                f"une proportion ou un pourcentage, "
            )

        else:
            variable_label = (
                f"La variable « {column} » "
            )

        observations.append(
            f"{variable_label}comporte {count} valeur(s) "
            f"exploitable(s). Sa moyenne est de "
            f"{_format_number(mean_value)}, sa médiane de "
            f"{_format_number(median_value)}, son minimum de "
            f"{_format_number(min_value)} et son maximum de "
            f"{_format_number(max_value)}."
        )

        if count >= 2 and std_value == 0:

            observations.append(
                f"Les valeurs de « {column} » sont constantes "
                f"dans les observations disponibles. Cette absence "
                f"de variabilité limite l'intérêt de certaines "
                f"analyses statistiques."
            )

        elif count >= 2:

            cv = (
                (std_value / abs(mean_value)) * 100
                if mean_value != 0
                else None
            )

            if cv is not None:

                if cv < 10:

                    observations.append(
                        f"La dispersion de « {column} » est relativement "
                        f"faible (coefficient de variation : "
                        f"{cv:.1f} %)."
                    )

                elif cv > 50:

                    observations.append(
                        f"La variable « {column} » présente une forte "
                        f"dispersion (coefficient de variation : "
                        f"{cv:.1f} %)."
                    )

    return observations


def _interpret_categorical(data, categorical_columns):
    """
    Interprète les variables catégorielles.

    Gère explicitement les situations où plusieurs modalités
    ont exactement la même fréquence maximale.
    """

    observations = []

    for column in categorical_columns:

        series = data[column].dropna()

        if series.empty:
            continue

        counts = series.value_counts()
        total = len(series)

        max_frequency = counts.max()

        top_categories = counts[
            counts == max_frequency
        ]

        top_percentage = (
            max_frequency / total * 100
        )

        # Une seule modalité maximale
        if len(top_categories) == 1:

            category = top_categories.index[0]

            observations.append(
                f"Pour « {column} », la modalité la plus représentée "
                f"est « {category} » avec {max_frequency} "
                f"observation(s), soit {top_percentage:.1f} % "
                f"des valeurs renseignées."
            )

        # Plusieurs modalités ex aequo
        else:

            categories = [
                str(category)
                for category in top_categories.index
            ]

            categories_text = " et ".join(
                f"« {category} »"
                for category in categories
            )

            observations.append(
                f"Pour « {column} », plusieurs modalités sont "
                f"également les plus représentées : "
                f"{categories_text}, avec chacune "
                f"{max_frequency} observation(s), soit "
                f"{top_percentage:.1f} % des valeurs renseignées."
            )

        if len(counts) == 1:

            observations.append(
                f"Attention : « {column} » ne présente qu'une seule "
                f"modalité dans les données disponibles. "
                f"La variable n'apporte donc aucune diversité "
                f"observée sur cet échantillon."
            )

    return observations


def _interpret_geographic(data, geographic_columns):
    """
    Produit des interprétations descriptives des variables
    géographiques : régions, districts, préfectures,
    communes, villes et formations sanitaires.
    """

    observations = []

    for column in geographic_columns:

        series = (
            data[column]
            .dropna()
            .astype(str)
            .str.strip()
        )

        series = series[series != ""]

        if series.empty:
            continue

        counts = series.value_counts()
        total = len(series)
        unique_count = len(counts)

        max_frequency = counts.max()

        top_modalities = counts[
            counts == max_frequency
        ]

        top_percentage = (
            max_frequency / total * 100
        )

        # Nombre de localités distinctes
        observations.append(
            f"La variable géographique « {column} » "
            f"recense {unique_count} localité(s) distincte(s) "
            f"sur {total} observation(s) renseignée(s)."
        )

        # Une seule localité dominante
        if len(top_modalities) == 1:

            modality = str(
                top_modalities.index[0]
            )

            observations.append(
                f"Pour « {column} », la localité la plus "
                f"représentée est « {modality} » avec "
                f"{max_frequency} observation(s), soit "
                f"{top_percentage:.1f} % des valeurs renseignées."
            )

        # Plusieurs localités ex aequo
        else:

            modalities = [
                str(value)
                for value in top_modalities.index
            ]

            modalities_text = ", ".join(
                f"« {value} »"
                for value in modalities
            )

            observations.append(
                f"Pour « {column} », plusieurs localités "
                f"sont également les plus représentées : "
                f"{modalities_text}, avec chacune "
                f"{max_frequency} observation(s), soit "
                f"{top_percentage:.1f} % des valeurs renseignées."
            )

        # Répartition uniforme
        if unique_count > 1 and counts.nunique() == 1:

            observations.append(
                f"La répartition de « {column} » est uniforme : "
                f"toutes les localités présentent le même effectif."
            )

        # Une seule modalité
        if unique_count == 1:

            observations.append(
                f"Attention : une seule localité apparaît "
                f"pour « {column} ». La diversité géographique "
                f"ne peut donc pas être évaluée dans cet échantillon."
            )

    return observations



def _calculate_percentage_change(first_value, last_value):
    """
    Calcule une variation relative en pourcentage.

    Retourne None lorsque le calcul n'est pas pertinent
    (notamment lorsque la valeur initiale est nulle).
    """

    if pd.isna(first_value) or pd.isna(last_value):
        return None

    if first_value == 0:
        return None

    return (
        (last_value - first_value)
        / abs(first_value)
    ) * 100


def _interpret_temporal(data, temporal_columns, numeric_columns):
    """
    Analyse les évolutions temporelles.

    La moyenne est utilisée comme résumé descriptif des
    observations par période.

    Les sommes sont également calculées mais présentées
    avec prudence : une somme de lignes ne constitue pas
    automatiquement un total d'indicateur.
    """

    observations = []

    if not temporal_columns or not numeric_columns:
        return observations

    for date_column in temporal_columns:

        dates = pd.to_datetime(
            data[date_column],
            errors="coerce"
        )

        if dates.notna().sum() < 2:
            continue

        working_data = data.copy()

        working_data["_date_analyse"] = dates

        working_data = working_data.dropna(
            subset=["_date_analyse"]
        )

        working_data["_periode_analyse"] = (
            working_data["_date_analyse"].dt.to_period("M")
        )

        periods = sorted(
            working_data["_periode_analyse"].unique()
        )

        if len(periods) < 2:
            continue

        observations.append(
            f"Analyse temporelle basée sur « {date_column} » : "
            f"{len(periods)} période(s) mensuelle(s) distincte(s) "
            f"détectée(s)."
        )

        for column in numeric_columns:

            numeric_values = pd.to_numeric(
                working_data[column],
                errors="coerce"
            )

            working_data["_valeur_numerique"] = numeric_values

            grouped = working_data.groupby(
                "_periode_analyse",
                observed=True
            )["_valeur_numerique"].agg(
                ["mean", "sum", "count"]
            )

            grouped = grouped.dropna(
                subset=["mean"]
            )

            if len(grouped) < 2:
                continue

            first_period = grouped.index[0]
            last_period = grouped.index[-1]

            first_mean = grouped.iloc[0]["mean"]
            last_mean = grouped.iloc[-1]["mean"]

            first_sum = grouped.iloc[0]["sum"]
            last_sum = grouped.iloc[-1]["sum"]

            first_count = grouped.iloc[0]["count"]
            last_count = grouped.iloc[-1]["count"]

            semantic_type = _column_semantic_type(column)

            variation = _calculate_percentage_change(
                first_mean,
                last_mean
            )

            if variation is not None:

                if variation > 0:
                    direction = "une augmentation"

                elif variation < 0:
                    direction = "une diminution"

                else:
                    direction = "une stabilité"

                observations.append(
                    f"Pour « {column} », la moyenne des observations "
                    f"est passée de {_format_number(first_mean)} "
                    f"en {first_period} à "
                    f"{_format_number(last_mean)} en {last_period}, "
                    f"soit {direction} de "
                    f"{abs(variation):.1f} % entre ces deux périodes."
                )

            else:

                observations.append(
                    f"Pour « {column} », la moyenne passe de "
                    f"{_format_number(first_mean)} en {first_period} "
                    f"à {_format_number(last_mean)} en "
                    f"{last_period}. Le pourcentage d'évolution "
                    f"n'est pas calculé car la valeur initiale "
                    f"est nulle."
                )

            # ----------------------------------------------------
            # INTERPRÉTATION DE LA SOMME
            # ----------------------------------------------------

            if semantic_type == "taux":

                observations.append(
                    f"Pour « {column} », les valeurs sont identifiées "
                    f"comme pouvant représenter un taux. Une somme "
                    f"des taux observés n'est généralement pas "
                    f"interprétable comme un taux global ; une "
                    f"agrégation appropriée dépend des données "
                    f"sous-jacentes et des dénominateurs disponibles."
                )

            elif semantic_type == "proportion":

                observations.append(
                    f"Pour « {column} », les valeurs sont identifiées "
                    f"comme pouvant représenter des proportions ou "
                    f"pourcentages. Leur somme ne doit pas être "
                    f"interprétée automatiquement comme une proportion "
                    f"globale."
                )

            elif semantic_type == "population":

                observations.append(
                    f"Pour « {column} », les sommes mensuelles "
                    f"correspondent aux lignes disponibles "
                    f"({_format_number(first_sum)} en {first_period} "
                    f"et {_format_number(last_sum)} en {last_period}). "
                    f"Si cette variable représente une population "
                    f"ou un dénominateur répété entre plusieurs "
                    f"lignes, ces sommes peuvent entraîner un "
                    f"double comptage."
                )

            elif semantic_type == "cas":

                observations.append(
                    f"Pour « {column} », les sommes observées sont "
                    f"de {_format_number(first_sum)} en {first_period} "
                    f"et {_format_number(last_sum)} en {last_period}. "
                    f"Ces valeurs peuvent représenter des totaux "
                    f"des lignes observées si chaque ligne correspond "
                    f"à une unité distincte ; leur interprétation "
                    f"dépend toutefois du niveau de mesure des données."
                )

            else:

                observations.append(
                    f"Pour « {column} », les sommes des valeurs "
                    f"observées sont de {_format_number(first_sum)} "
                    f"en {first_period} et "
                    f"{_format_number(last_sum)} en {last_period}. "
                    f"Il s'agit de sommes des lignes disponibles ; "
                    f"elles ne doivent pas être considérées "
                    f"automatiquement comme des totaux d'indicateurs."
                )

            # ----------------------------------------------------
            # VÉRIFICATION DU NOMBRE D'OBSERVATIONS PAR PÉRIODE
            # ----------------------------------------------------

            if first_count != last_count:

                observations.append(
                    f"Le nombre d'observations disponibles pour "
                    f"« {column} » varie entre les deux périodes "
                    f"comparées ({first_count} en {first_period} "
                    f"contre {last_count} en {last_period}). "
                    f"Cette différence doit être prise en compte "
                    f"dans l'interprétation de l'évolution."
                )

    return observations



def _interpret_correlations(data, numeric_columns):
    """
    Détecte et interprète les corrélations entre variables numériques.

    Les seuils de force sont des repères descriptifs.
    Une corrélation ne démontre jamais une causalité.
    """

    observations = []

    if len(numeric_columns) < 2:
        return observations

    # Exclure les identifiants techniques
    columns = [
        col for col in numeric_columns
        if col.lower() not in ["_id", "id", "row_id"]
    ]

    # Exclure les variables constantes
    columns = [
        col for col in columns
        if data[col].nunique(dropna=True) > 1
    ]

    if len(columns) < 2:
        return observations

    correlation_data = data[columns]
    correlation_matrix = correlation_data.corr(method="pearson")

    for i, column1 in enumerate(columns):

        for column2 in columns[i + 1:]:

            pair = correlation_data[
                [column1, column2]
            ].dropna()

            count = len(pair)

            if count < 2:
                continue

            correlation = correlation_matrix.loc[
                column1,
                column2
            ]

            if pd.isna(correlation):
                continue

            absolute_correlation = abs(correlation)

            # Déterminer la force
            if absolute_correlation < 0.30:
                strength = "très faible"
            elif absolute_correlation < 0.50:
                strength = "faible"
            elif absolute_correlation < 0.70:
                strength = "modérée"
            elif absolute_correlation < 0.90:
                strength = "forte"
            else:
                strength = "très forte"

            # Déterminer la direction
            if correlation > 0:
                direction = "positive"
            elif correlation < 0:
                direction = "négative"
            else:
                direction = "nulle"

            observations.append(
                f"Une corrélation {strength} {direction} "
                f"a été observée entre « {column1} » et "
                f"« {column2} » (r = {correlation:.3f}, "
                f"n = {count}). "
                f"Cette association linéaire ne démontre pas "
                f"une relation de causalité."
            )

            # Avertissement sur les petits échantillons
            if count < 10:
                observations.append(
                    f"Prudence : cette corrélation repose sur "
                    f"seulement {count} observations. "
                    f"Elle doit être considérée comme exploratoire."
                )

            # Avertissement sur les corrélations très fortes
            if absolute_correlation >= 0.90:
                observations.append(
                    f"Attention : vérifier si les variables "
                    f"« {column1} » et « {column2} » sont "
                    f"mathématiquement liées, dérivées l'une "
                    f"de l'autre ou influencées par un même facteur."
                )

    return observations



def _interpret_data_quality(data, profile):
    """
    Produit des observations sur la qualité des données.
    """

    observations = []

    missing_total = int(
        data.isna().sum().sum()
    )

    duplicate_total = int(
        data.duplicated().sum()
    )

    # --------------------------------------------------------
    # VALEURS MANQUANTES
    # --------------------------------------------------------

    if missing_total > 0:

        observations.append(
            f"Les données contiennent {missing_total} "
            f"valeur(s) manquante(s). Ces absences peuvent "
            f"affecter certaines analyses."
        )

    else:

        observations.append(
            "Aucune valeur manquante n'a été détectée "
            "dans le jeu de données."
        )

    # --------------------------------------------------------
    # DOUBLONS
    # --------------------------------------------------------

    if duplicate_total > 0:

        observations.append(
            f"{duplicate_total} ligne(s) dupliquée(s) ont été "
            f"détectée(s). Il convient de vérifier leur pertinence "
            f"avant l'analyse."
        )

    else:

        observations.append(
            "Aucune ligne entièrement dupliquée n'a été détectée."
        )

    # --------------------------------------------------------
    # VARIABLES POUVANT ÊTRE DES DÉNOMINATEURS
    # --------------------------------------------------------

    denominator_terms = (
        "population",
        "effectif",
        "denominateur",
        "denominator",
        "population_cible",
        "population cible",
        "pop_cible",
        "pop cible"
    )

    for column in data.columns:

        name = str(column).lower()

        if any(
            term in name
            for term in denominator_terms
        ):

            non_null = data[column].dropna()

            if non_null.empty:
                continue

            unique_count = non_null.nunique()

            if unique_count < len(non_null):

                repeated_count = (
                    len(non_null) - unique_count
                )

                observations.append(
                    f"Attention : « {column} » contient des "
                    f"valeurs répétées ({repeated_count} répétition(s) "
                    f"au sens du nombre de valeurs non uniques). "
                    f"Si cette variable représente une population "
                    f"ou un dénominateur, sa somme pourrait entraîner "
                    f"un double comptage. Il faut vérifier son niveau "
                    f"de mesure avant de calculer un total ou un taux."
                )

    return observations


# ============================================================
# ANALYSE TEXTUELLE DES CONSTATS ET ACTIONS
# ============================================================

TEXT_THEMES = {
    "constat": {
        "Qualité des données et rapportage": [
            "discordance", "erreur", "donnee manquante",
            "non saisie", "dhis2", "rma", "completude",
            "promptitude", "rapportage", "incoherence",
            "registre mal rempli", "donnees incorrectes"
        ],
        "Disponibilité des intrants et produits": [
            "rupture", "indisponibilite", "intrant",
            "medicament", "consommable", "stock",
            "artesunate", "cta", "produit de sante"
        ],
        "Prise en charge et respect des protocoles": [
            "protocole", "prise en charge", "diagnostic",
            "traitement", "consultation", "examen",
            "densite parasitaire", "test rapide"
        ],
        "Ressources humaines et compétences": [
            "personnel", "qualifie", "qualification",
            "formation", "competence", "agent de sante",
            "responsable"
        ],
        "Outils de gestion et de suivi": [
            "outil", "registre", "fiche de stock",
            "cahier", "fiche", "support de collecte",
            "outil de rapportage"
        ],
        "Organisation et supervision": [
            "supervision", "monitorage", "reunion",
            "accreditation", "organisation",
            "suivi", "validation interne"
        ]
    },

    "action": {
        "Formation et renforcement des compétences": [
            "formation", "former", "briefing",
            "sensibilisation", "renforcement des capacites",
            "recyclage"
        ],
        "Correction et validation des données": [
            "correction", "corriger", "validation",
            "verifier", "verification", "mise a jour",
            "regularisation", "saisie"
        ],
        "Approvisionnement et disponibilité des produits": [
            "approvisionnement", "reapprovisionnement",
            "commande", "dotation", "stock",
            "ravitaillement", "medicament", "intrant"
        ],
        "Amélioration des outils et du rapportage": [
            "registre", "outil", "fiche",
            "rapportage", "support", "cahier",
            "mise a disposition"
        ],
        "Supervision et suivi": [
            "supervision", "suivi", "monitorage",
            "accompagnement", "controle",
            "visite"
        ],
        "Amélioration de la prise en charge": [
            "protocole", "prise en charge",
            "traitement", "diagnostic",
            "consultation", "soin"
        ],
        "Organisation et responsabilisation": [
            "responsable", "designation",
            "organisation", "reunion",
            "planification", "engagement"
        ]
    }
}


def _normalize_text(value):
    """Normalise un texte pour faciliter la recherche de mots-clés."""

    text = str(value).lower().strip()

    text = unicodedata.normalize(
        "NFKD",
        text
    )

    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    text = re.sub(r"[^a-z0-9]+", " ", text)

    return re.sub(r"\s+", " ", text).strip()


def _find_text_column(data, expected_name):
    """Retrouve une colonne malgré les différences de casse ou d'accents."""

    expected = _normalize_text(expected_name)

    for column in data.columns:

        if _normalize_text(column) == expected:
            return column

    return None


def _interpret_text_column(data, column, themes, label):
    """Classe les observations textuelles par thème."""

    observations = []

    if column is None:
        return observations

    values = data[column].dropna().astype(str)

    values = [
        value.strip()
        for value in values
        if value.strip()
    ]

    total = len(values)

    if total == 0:
        observations.append(
            f"Aucun texte exploitable dans la rubrique {label}."
        )
        return observations

    observations.append(
        f"{total} observation(s) textuelle(s) exploitable(s) "
        f"dans la rubrique {label}."
    )

    # Indices des observations classées dans au moins un thème.
    # Une même observation peut appartenir à plusieurs thèmes.
    classified_indices = set()

    for theme, keywords in themes.items():

        matching = []

        for index, value in enumerate(values):

            normalized = _normalize_text(value)

            if any(
                _normalize_text(keyword) in normalized
                for keyword in keywords
            ):
                matching.append(value)
                classified_indices.add(index)

        if not matching:
            continue

        percentage = (
            len(matching) / total
        ) * 100

        observations.append(
            f"{label} — {theme} : "
            f"{len(matching)} observation(s) sur {total} "
            f"({percentage:.1f} %)."
        )

        for example in matching[:2]:

            example = re.sub(
                r"\s+",
                " ",
                example
            )

            if len(example) > 180:
                example = example[:177] + "..."

            observations.append(
                f"Exemple : {example}"
            )

    # Une observation n'est comptée qu'une seule fois ici,
    # même si elle appartient à plusieurs thèmes.
    unclassified = total - len(classified_indices)

    observations.append(
        f"Nombre d'observations non classées : "
        f"{unclassified} sur {total}. "
        f"Les thèmes peuvent se chevaucher : "
        f"une observation peut relever de plusieurs thèmes."
    )

    if total < 20:
        observations.append(
            "Précaution : le nombre d'observations est faible. "
            "Les fréquences sont descriptives et ne permettent "
            "pas de généraliser les résultats."
        )

    return observations


def _interpret_textual_data(data):
    """Analyse les colonnes Constat et Action prise."""

    results = []

    constat_column = _find_text_column(
        data,
        "Constat"
    )

    action_column = _find_text_column(
        data,
        "Action prise"
    )

    if constat_column is not None:

        results.extend(
            _interpret_text_column(
                data,
                constat_column,
                TEXT_THEMES["constat"],
                "Constats"
            )
        )

    if action_column is not None:

        results.extend(
            _interpret_text_column(
                data,
                action_column,
                TEXT_THEMES["action"],
                "Actions prises"
            )
        )

    if not results:

        results.append(
            "Aucune colonne Constat ou Action prise détectée."
        )

    return results


# ============================================================
# FONCTION PRINCIPALE
# ============================================================

def interpret_data(data, profile, statistics=None):
    """
    Génère les interprétations automatiques du jeu de données.

    La classification des variables repose prioritairement sur le profilage,
    afin d'éviter d'interpréter les identifiants et colonnes techniques
    comme de vraies variables analytiques.
    """

    profile_types = {}

    if profile and isinstance(profile, dict):
        for variable in profile.get("variables", []):
            name = variable.get("name")
            variable_type = variable.get("type")

            if name is not None and variable_type is not None:
                profile_types[name] = variable_type

    # ------------------------------------------------------------
    # VARIABLES NUMÉRIQUES
    # ------------------------------------------------------------

    if profile_types:
        numeric_columns = [
            column
            for column in data.columns
            if profile_types.get(column) == "numérique"
        ]
    else:
        numeric_columns = list(
            data.select_dtypes(include=["number"]).columns
        )

    numeric_results = []

    for column in numeric_columns:
        numeric_results.extend(
            _interpret_numeric(data, column)
        )

    # ------------------------------------------------------------
    # VARIABLES TEMPORELLES
    # ------------------------------------------------------------

    temporal_columns = [
        column
        for column in data.columns
        if profile_types.get(column) == "temporelle"
    ]

    temporal_results = []

    for column in temporal_columns:
        temporal_results.extend(
            _interpret_temporal(
                data,
                column,
                numeric_columns
            )
        )

    # ------------------------------------------------------------
    # VARIABLES CATÉGORIELLES
    # ------------------------------------------------------------

    categorical_columns = [
        column
        for column in data.columns
        if profile_types.get(column) in (
            "catégorielle",
            "booléen",
        )
    ]

    categorical_results = _interpret_categorical(
            data,
            categorical_columns
    )

    # ------------------------------------------------------------
    # VARIABLES GÉOGRAPHIQUES
    # ------------------------------------------------------------

    geographic_columns = [
        column
        for column in data.columns
        if profile_types.get(column) == "géographique"
    ]

    geographic_results = _interpret_geographic(
        data,
        geographic_columns
    )

    # ------------------------------------------------------------
    # CORRÉLATIONS
    # ------------------------------------------------------------

    correlation_results = _interpret_correlations(
        data,
        numeric_columns
    )

    # ------------------------------------------------------------
    # QUALITÉ DES DONNÉES
    # ------------------------------------------------------------

    quality_results = _interpret_data_quality(
        data,
        profile
    )

    # ------------------------------------------------------------
    # ANALYSE TEXTUELLE
    # ------------------------------------------------------------

    text_results = _interpret_textual_data(data)

    # ------------------------------------------------------------
    # RÉSULTAT FINAL
    # ------------------------------------------------------------

    return {
        "numeric": numeric_results,
        "categorical": categorical_results,
        "temporal": temporal_results,
        "correlations": correlation_results,
        "quality": quality_results,
        "text": text_results,
        "geographic": geographic_results,
    }


# ============================================================
# AFFICHAGE CONSOLE
# ============================================================

def display_interpretations(results):
    """
    Affiche les interprétations dans la console.
    """

    sections = [
        ("QUALITÉ DES DONNÉES", "quality"),
        ("INTERPRÉTATION DES VARIABLES NUMÉRIQUES", "numeric"),
        ("INTERPRÉTATION DES VARIABLES CATÉGORIELLES", "categorical"),
        ("INTERPRÉTATION DES VARIABLES GÉOGRAPHIQUES", "geographic"),
        ("ÉVOLUTIONS TEMPORELLES", "temporal"),
        ("CORRÉLATIONS ENTRE VARIABLES", "correlations"),
        ("ANALYSE TEXTUELLE DES CONSTATS ET ACTIONS", "text"),
    ]

    print("\n" + "=" * 70)
    print(
        "INTERPRÉTATION AUTOMATIQUE DES RÉSULTATS"
    )
    print("=" * 70)

    for title, key in sections:

        print("\n" + "-" * 70)
        print(title)
        print("-" * 70)

        observations = results.get(
            key,
            []
        )

        if not observations:

            print(
                "Aucune observation particulière."
            )

            continue

        for observation in observations:

            print(
                f"- {observation}"
            )

    print("\n" + "=" * 70)
    print(
        "FIN DES INTERPRÉTATIONS"
    )
    print("=" * 70)