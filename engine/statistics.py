import pandas as pd
import numpy as np


# ============================================================
# OUTILS
# ============================================================

def _safe_float(value):
    """
    Convertit une valeur en nombre Python exploitable.
    Retourne None si la valeur est manquante.
    """

    if pd.isna(value):
        return None

    return float(value)


def _get_variable_types(profile):
    """
    Récupère les types logiques depuis le profilage.
    """

    return {
        variable["name"]: variable["type"]
        for variable in profile.get("variables", [])
    }


def _detect_semantic_type(column):
    """
    Détecte prudemment la nature probable d'une variable
    à partir de son nom.
    """

    import re
    import unicodedata

    name = str(column).strip().lower()

    # Normalisation des accents
    name = unicodedata.normalize("NFKD", name)
    name = "".join(
        char for char in name
        if not unicodedata.combining(char)
    )

    # Normalisation des séparateurs
    normalized = re.sub(
        r"[^a-z0-9]+",
        "_",
        name
    ).strip("_")

    parts = normalized.split("_")

    # 1. Proportions et pourcentages
    percentage_terms = {
        "pct", "pourcentage", "pourcent",
        "percentage", "percent", "performance",
        "perf", "proportion", "ratio",
        "taux", "rate", "incidence",
        "prevalence"
    }

    if any(term in parts for term in percentage_terms):
        return "proportion"

    # 2. Indicateurs de cohérence
    if (
        any(part.startswith("coh") for part in parts)
        or "coherence" in parts
        or "concordance" in parts
    ):
        return "coherence"

    # 3. Scores
    if (
        "score" in parts
        or "moyenne" in parts
    ):
        return "score"

    # 4. Cas de maladie
    if any(term in parts for term in (
        "cas", "case", "cases"
    )):
        return "cas"

    # 5. Population et dénominateurs
    if any(term in parts for term in (
        "population",
        "pop",
        "effectif",
        "denominateur",
        "denominator"
    )):
        return "population"

    # 6. Montants
    if any(term in parts for term in (
        "montant", "cout", "budget",
        "depense", "revenu", "recette",
        "prix", "amount", "cost"
    )):
        return "montant"

    # 7. Durées et délais
    if any(term in parts for term in (
        "duree", "delai", "duration"
    )):
        return "duree"

    # 8. Effectifs et dénombrements
    if any(term in parts for term in (
        "nombre",
        "total",
        "nb",
        "effectue",
        "effectues",
        "effectuee",
        "positif",
        "positifs",
        "positive",
        "positives",
        "disponible",
        "dispo",
        "rempli",
        "remplis",
        "distribue",
        "distribuees",
        "vues",
        "vu",
        "recu",
        "recus",
        "vaccines",
        "traite",
        "traites",
        "dose",
        "doses"
    )):
        return "effectif"

    return "inconnue"




def _sum_interpretation(column, data):
    """
    Détermine comment interpréter prudemment la somme
    d'une variable.

    La fonction ne décide pas qu'une somme est correcte
    ou incorrecte. Elle fournit une indication méthodologique.
    """

    semantic_type = _detect_semantic_type(column)

    series = pd.to_numeric(
        data[column],
        errors="coerce"
    ).dropna()

    if series.empty:
        return {
            "semantic_type": semantic_type,
            "sum_interpretation": (
                "Aucune valeur numérique exploitable."
            ),
            "repeated_values": False,
        }

    repeated_values = (
        series.nunique() < len(series)
    )

    if semantic_type == "population":

        if repeated_values:
            interpretation = (
                "Attention : la variable semble représenter "
                "une population ou un dénominateur et contient "
                "des valeurs répétées. La somme peut entraîner "
                "un double comptage selon le niveau de mesure."
            )
        else:
            interpretation = (
                "La variable semble représenter une population "
                "ou un dénominateur. La somme peut être pertinente "
                "si chaque ligne représente une unité distincte "
                "et non une répétition du même dénominateur."
            )

    elif semantic_type == "taux":

        interpretation = (
            "La variable semble représenter un taux. "
            "La somme des taux n'est généralement pas "
            "interprétable comme un taux global."
        )

    elif semantic_type == "proportion":

        interpretation = (
            "La variable semble représenter une proportion "
            "ou un pourcentage. La somme des proportions "
            "ne doit pas être interprétée automatiquement "
            "comme une proportion globale. Une moyenne simple "
            "ou pondérée peut être plus pertinente selon "
            "les dénominateurs et le niveau d'observation."
        )

    elif semantic_type == "score":

        interpretation = (
            "La variable semble représenter un score. "
            "La somme des scores individuels n'est généralement "
            "pas un indicateur de performance interprétable. "
            "La moyenne, la médiane et la distribution des scores "
            "sont généralement plus pertinentes. Vérifier "
            "que les scores utilisent la même échelle."
        )

    elif semantic_type == "coherence":

        interpretation = (
            "La variable semble représenter un indicateur "
            "de cohérence. La somme des valeurs n'est pas "
            "nécessairement interprétable comme un niveau global "
            "de cohérence. Examiner plutôt la moyenne, la médiane "
            "et la distribution, en tenant compte du nombre "
            "de critères applicables."
        )

    elif semantic_type == "cas":

        interpretation = (
            "La variable semble représenter un nombre de cas. "
            "La somme peut correspondre à un total des lignes "
            "si chaque ligne représente une unité distincte "
            "de mesure et une période comparable."
        )

    elif semantic_type == "effectif":

        interpretation = (
            "La variable semble représenter un effectif. "
            "La somme peut correspondre à un total si chaque "
            "ligne représente une unité distincte et si les "
            "effectifs ne se chevauchent pas."
        )

    elif semantic_type == "montant":

        interpretation = (
            "La variable semble représenter un montant. "
            "La somme peut être pertinente si les lignes "
            "représentent des montants distincts."
        )

    else:

        interpretation = (
            "La signification de la somme dépend de l'unité "
            "de mesure de la variable et du niveau d'observation."
        )

    return {
        "semantic_type": semantic_type,
        "sum_interpretation": interpretation,
        "repeated_values": bool(repeated_values),
    }


# ============================================================
# 1. STATISTIQUES DES VARIABLES NUMÉRIQUES
# ============================================================

def analyze_numeric(data, columns):
    """
    Calcule les statistiques descriptives des variables numériques.

    Les statistiques classiques sont conservées :
        - effectif
        - somme
        - moyenne
        - médiane
        - minimum
        - maximum
        - écart-type
        - variance
        - quartiles
        - écart interquartile

    Des informations sémantiques sont également ajoutées
    afin d'éviter une interprétation automatique abusive
    des sommes.
    """

    results = {}

    for column in columns:

        series = pd.to_numeric(
            data[column],
            errors="coerce"
        ).dropna()

        if series.empty:
            continue

        semantic_info = _sum_interpretation(
            column,
            data
        )

        results[column] = {

            "count": int(series.count()),

            "sum": _safe_float(
                series.sum()
            ),

            "mean": _safe_float(
                series.mean()
            ),

            "median": _safe_float(
                series.median()
            ),

            "min": _safe_float(
                series.min()
            ),

            "max": _safe_float(
                series.max()
            ),

            "std": _safe_float(
                series.std()
            ),

            "variance": _safe_float(
                series.var()
            ),

            "q1": _safe_float(
                series.quantile(0.25)
            ),

            "q2": _safe_float(
                series.quantile(0.50)
            ),

            "q3": _safe_float(
                series.quantile(0.75)
            ),

            "iqr": _safe_float(
                series.quantile(0.75)
                - series.quantile(0.25)
            ),

            # Informations complémentaires
            "unique": int(
                series.nunique()
            ),

            "semantic_type": semantic_info[
                "semantic_type"
            ],

            "repeated_values": semantic_info[
                "repeated_values"
            ],

            "sum_interpretation": semantic_info[
                "sum_interpretation"
            ],
        }

    return results


# ============================================================
# 2. STATISTIQUES DES VARIABLES CATÉGORIELLES
# ============================================================

def analyze_categorical(data, columns):
    """
    Analyse les variables catégorielles :

        - effectif total
        - nombre de modalités
        - fréquence de chaque modalité
        - pourcentage de chaque modalité
    """

    results = {}

    for column in columns:

        series = data[column].dropna()

        if series.empty:
            continue

        series_as_string = series.astype(str)

        counts = (
            series_as_string
            .value_counts()
        )

        percentages = (
            series_as_string
            .value_counts(normalize=True)
            .mul(100)
        )

        max_count = counts.max()

        top_modalities = [
            str(modality)
            for modality in counts[
                counts == max_count
            ].index
        ]

        results[column] = {

            "count": int(
                series.count()
            ),

            "unique": int(
                series.nunique()
            ),

            "modalities": {
                str(modality): {
                    "count": int(count),
                    "percentage": float(
                        percentages[modality]
                    ),
                }

                for modality, count
                in counts.items()
            },

            "top_modalities": top_modalities,

            "has_tie_for_top": (
                len(top_modalities) > 1
            ),
        }

    return results


# ============================================================
# 3. ANALYSES CROISÉES
# ============================================================

def analyze_crossed(
    data,
    categorical_columns,
    numeric_columns
):
    """
    Compare les variables numériques selon les catégories.

    Exemple :
        Nombre de cas par région
        Population moyenne par sexe

    Les statistiques existantes sont conservées.

    Une information méthodologique supplémentaire est ajoutée
    pour signaler les sommes potentiellement problématiques.
    """

    results = {}

    for category in categorical_columns:

        # Évite les tableaux trop volumineux
        if (
            data[category].nunique(
                dropna=True
            ) > 30
        ):
            continue

        for numeric in numeric_columns:

            temp = data[
                [category, numeric]
            ].copy()

            temp[numeric] = pd.to_numeric(
                temp[numeric],
                errors="coerce"
            )

            temp = temp.dropna()

            if temp.empty:
                continue

            grouped = temp.groupby(
                category,
                observed=True
            )[numeric].agg(
                [
                    "count",
                    "sum",
                    "mean",
                    "median",
                    "min",
                    "max"
                ]
            )

            semantic_info = _sum_interpretation(
                numeric,
                data
            )

            results[
                f"{numeric}_par_{category}"
            ] = {

                str(index): {

                    "count": int(
                        row["count"]
                    ),

                    "sum": _safe_float(
                        row["sum"]
                    ),

                    "mean": _safe_float(
                        row["mean"]
                    ),

                    "median": _safe_float(
                        row["median"]
                    ),

                    "min": _safe_float(
                        row["min"]
                    ),

                    "max": _safe_float(
                        row["max"]
                    ),

                    "semantic_type":
                        semantic_info[
                            "semantic_type"
                        ],

                    "sum_interpretation":
                        semantic_info[
                            "sum_interpretation"
                        ],
                }

                for index, row
                in grouped.iterrows()
            }

    return results



# ============================================================
# 3 BIS. STATISTIQUES DES VARIABLES GÉOGRAPHIQUES
# ============================================================

def analyze_geographic(data, geographic_columns):
    """
    Analyse les variables géographiques :

        - nombre d'observations ;
        - nombre de localités distinctes ;
        - effectifs par localité ;
        - pourcentages par localité ;
        - localité(s) la/les plus représentée(s).
    """

    results = {}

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

        percentages = (
            counts / counts.sum() * 100
        )

        max_count = counts.max()

        top_modalities = [
            str(modality)
            for modality in counts[
                counts == max_count
            ].index
        ]

        results[column] = {
            "count": int(series.count()),

            "unique": int(series.nunique()),

            "modalities": {
                str(modality): {
                    "count": int(count),
                    "percentage": float(
                        percentages[modality]
                    ),
                }
                for modality, count in counts.items()
            },

            "top_modalities": top_modalities,

            "has_tie_for_top": (
                len(top_modalities) > 1
            ),
        }

    return results

# ============================================================
# 4. ANALYSES TEMPORELLES
# ============================================================

def analyze_temporal(
    data,
    temporal_columns,
    numeric_columns
):
    """
    Analyse les variables numériques selon les périodes.

    Produit notamment :

        - somme par période ;
        - moyenne par période ;
        - nombre d'observations ;
        - nombre de valeurs uniques.

    Les dates sont regroupées par mois lorsque la variable
    temporelle contient une composante de date.
    """

    results = {}

    for date_column in temporal_columns:

        dates = pd.to_datetime(
            data[date_column],
            errors="coerce"
        )

        for numeric in numeric_columns:

            values = pd.to_numeric(
                data[numeric],
                errors="coerce"
            )

            temp = pd.DataFrame({
                "date": dates,
                "value": values
            }).dropna()

            if temp.empty:
                continue

            # ------------------------------------------------
            # Regroupement mensuel
            # ------------------------------------------------

            temp["periode"] = (
                temp["date"]
                .dt.to_period("M")
            )

            grouped = (
                temp.groupby(
                    "periode",
                    observed=True
                )["value"]
                .agg(
                    [
                        "count",
                        "sum",
                        "mean",
                        "median",
                        "min",
                        "max"
                    ]
                )
                .sort_index()
            )

            semantic_info = _sum_interpretation(
                numeric,
                data
            )

            results[
                f"{numeric}_selon_{date_column}"
            ] = {

                str(period): {

                    "count": int(
                        row["count"]
                    ),

                    "sum": _safe_float(
                        row["sum"]
                    ),

                    "mean": _safe_float(
                        row["mean"]
                    ),

                    "median": _safe_float(
                        row["median"]
                    ),

                    "min": _safe_float(
                        row["min"]
                    ),

                    "max": _safe_float(
                        row["max"]
                    ),

                    "semantic_type":
                        semantic_info[
                            "semantic_type"
                        ],

                    "sum_interpretation":
                        semantic_info[
                            "sum_interpretation"
                        ],
                }

                for period, row
                in grouped.iterrows()
            }

    return results


# ============================================================
# 5. CORRÉLATIONS ENTRE VARIABLES NUMÉRIQUES
# ============================================================

def analyze_correlations(
    data,
    numeric_columns
):
    """
    Calcule les corrélations de Pearson.

    Une corrélation mesure une association linéaire.
    Elle ne démontre pas une relation causale.

    Le nombre d'observations disponibles pour chaque paire
    est également retourné.
    """

    if len(numeric_columns) < 2:
        return {}

    numeric_data = data[
        numeric_columns
    ].apply(
        pd.to_numeric,
        errors="coerce"
    )

    # Exclure les identifiants techniques
    correlation_data = numeric_data.drop(
        columns=[
            col for col in numeric_data.columns
            if col.lower() in ["_id", "id", "row_id"]
        ],
        errors="ignore"
    )

    # Exclure les variables constantes (écart-type nul)
    correlation_data = correlation_data.loc[
        :, correlation_data.nunique(dropna=True) > 1
    ]


    # Calculer les corrélations de Pearson
    correlation = correlation_data.corr(method="pearson")

    results = {}

    for column in correlation.columns:

        results[column] = {}

        for other in correlation.columns:

            # Nombre de paires de valeurs non manquantes
            pair = correlation_data[
                [column, other]
            ].dropna()

            correlation_value = correlation.loc[
                column,
                other
            ]

            results[column][other] = {
                "value": _safe_float(correlation_value),
                "count": int(len(pair)),
            }

    return results




# ============================================================
# 6. MOTEUR PRINCIPAL
# ============================================================

def analyze_data(data, profile):
    """
    Lance automatiquement les analyses adaptées
    aux variables présentes dans la base.
    """

    variable_types = _get_variable_types(profile)

    numeric_columns = [
        column
        for column, variable_type in variable_types.items()
        if variable_type == "numérique"
    ]

    categorical_columns = [
        column
        for column, variable_type in variable_types.items()
        if variable_type in ["catégorielle", "booléen"]
    ]

    geographic_columns = [
        column
        for column, variable_type in variable_types.items()
        if variable_type == "géographique"
    ]

    temporal_columns = [
        column
        for column, variable_type in variable_types.items()
        if variable_type == "temporelle"
    ]

    textual_columns = [
        column
        for column, variable_type in variable_types.items()
        if variable_type == "textuelle"
    ]

    # Les variables géographiques deviennent également
    # des dimensions possibles pour les analyses croisées.
    crossed_columns = (
        categorical_columns
        + geographic_columns
    )

    results = {
        "numeric": analyze_numeric(
            data,
            numeric_columns
        ),

        "categorical": analyze_categorical(
            data,
            categorical_columns
        ),

        "geographic": analyze_geographic(
            data,
            geographic_columns
        ),

        "textual": {
            column: {
                "count": int(data[column].notna().sum()),
                "unique": int(data[column].dropna().nunique()),
            }
            for column in textual_columns
        },

        "crossed": analyze_crossed(
            data,
            crossed_columns,
            numeric_columns
        ),

        "temporal": analyze_temporal(
            data,
            temporal_columns,
            numeric_columns
        ),

        "correlations": analyze_correlations(
            data,
            numeric_columns
        ),
    }

    return results



# ============================================================
# 7. AFFICHAGE DES RÉSULTATS
# ============================================================

def display_statistics(results):

    print("\n" + "=" * 60)
    print(
        "ANALYSES STATISTIQUES AUTOMATIQUES"
    )
    print("=" * 60)

    # ========================================================
    # VARIABLES NUMÉRIQUES
    # ========================================================

    print("\n" + "-" * 60)
    print(
        "1. STATISTIQUES DES VARIABLES NUMÉRIQUES"
    )
    print("-" * 60)

    if not results["numeric"]:
        print(
            "Aucune variable numérique exploitable."
        )

    for column, stats in results[
        "numeric"
    ].items():

        print(f"\nVariable : {column}")

        print(
            f"Effectif       : "
            f"{stats['count']}"
        )

        print(
            f"Valeurs uniques : "
            f"{stats['unique']}"
        )

        print(
            f"Somme          : "
            f"{stats['sum']:.2f}"
        )

        print(
            f"Moyenne        : "
            f"{stats['mean']:.2f}"
        )

        print(
            f"Médiane        : "
            f"{stats['median']:.2f}"
        )

        print(
            f"Minimum        : "
            f"{stats['min']:.2f}"
        )

        print(
            f"Maximum        : "
            f"{stats['max']:.2f}"
        )

        print(
            f"Écart-type     : "
            f"{stats['std']}"
        )

        print(
            f"Variance       : "
            f"{stats['variance']}"
        )

        print(
            f"Premier quartile : "
            f"{stats['q1']:.2f}"
        )

        print(
            f"Troisième quartile : "
            f"{stats['q3']:.2f}"
        )

        print(
            f"Écart interquartile : "
            f"{stats['iqr']:.2f}"
        )

        print(
            f"Type sémantique probable : "
            f"{stats['semantic_type']}"
        )

        if stats["repeated_values"]:

            print(
                "Valeurs répétées : oui"
            )

        else:

            print(
                "Valeurs répétées : non"
            )

        print(
            f"Interprétation de la somme : "
            f"{stats['sum_interpretation']}"
        )

    # ========================================================
    # VARIABLES CATÉGORIELLES
    # ========================================================

    print("\n" + "-" * 60)
    print(
        "2. STATISTIQUES DES VARIABLES CATÉGORIELLES"
    )
    print("-" * 60)

    if not results["categorical"]:

        print(
            "Aucune variable catégorielle exploitable."
        )

    for column, stats in results[
        "categorical"
    ].items():

        print(
            f"\nVariable : {column}"
        )

        print(
            f"Effectif : "
            f"{stats['count']}"
        )

        print(
            f"Modalités : "
            f"{stats['unique']}"
        )

        for modality, values in stats[
            "modalities"
        ].items():

            print(
                f"  - {modality} : "
                f"{values['count']} "
                f"({values['percentage']:.2f} %)"
            )

        if stats["has_tie_for_top"]:

            print(
                "  Attention : plusieurs modalités "
                "ont la fréquence maximale."
            )


    # ========================================================
    # VARIABLES GÉOGRAPHIQUES
    # ========================================================

    print("\n" + "-" * 60)
    print(
        "3. STATISTIQUES DES VARIABLES GÉOGRAPHIQUES"
    )
    print("-" * 60)

    if not results.get("geographic"):

        print(
            "Aucune variable géographique exploitable."
        )

    for column, stats in results.get(
        "geographic", {}
    ).items():

        print(
            f"\nVariable géographique : {column}"
        )

        print(
            f"Nombre d'observations : "
            f"{stats['count']}"
        )

        print(
            f"Nombre de localités : "
            f"{stats['unique']}"
        )

        print("\nRépartition par localité :")

        for modality, values in stats[
            "modalities"
        ].items():

            print(
                f"  - {modality} : "
                f"{values['count']} "
                f"({values['percentage']:.2f} %)"
            )

        if stats["top_modalities"]:

            print(
                "\nLocalité(s) la/les plus représentée(s) : "
                + ", ".join(stats["top_modalities"])
            )

        if stats["has_tie_for_top"]:

            print(
                "Attention : plusieurs localités "
                "ont le même effectif maximal."
            )


    # ========================================================
    # ANALYSES CROISÉES
    # ========================================================

    print("\n" + "-" * 60)
    print(
        "3. ANALYSES CROISÉES"
    )
    print("-" * 60)

    if not results["crossed"]:

        print(
            "Aucune analyse croisée disponible."
        )

    for analysis, groups in results[
        "crossed"
    ].items():

        print(
            f"\n{analysis}"
        )

        for group, values in groups.items():

            print(
                f"  - {group} : "
                f"somme={values['sum']:.2f}, "
                f"moyenne={values['mean']:.2f}, "
                f"effectif={values['count']}"
            )

        # Affichage de l'avertissement une seule fois
        first_group = next(
            iter(groups.values()),
            None
        )

        if first_group:

            print(
                f"  Interprétation de la somme : "
                f"{first_group['sum_interpretation']}"
            )

    # ========================================================
    # ANALYSES TEMPORELLES
    # ========================================================

    print("\n" + "-" * 60)
    print(
        "4. ANALYSES TEMPORELLES"
    )
    print("-" * 60)

    if not results["temporal"]:

        print(
            "Aucune analyse temporelle disponible."
        )

    for analysis, periods in results[
        "temporal"
    ].items():

        print(
            f"\n{analysis}"
        )

        for period, values in periods.items():

            print(
                f"  - {period} : "
                f"somme={values['sum']:.2f}, "
                f"moyenne={values['mean']:.2f}, "
                f"effectif={values['count']}"
            )

        first_period = next(
            iter(periods.values()),
            None
        )

        if first_period:

            print(
                f"  Interprétation de la somme : "
                f"{first_period['sum_interpretation']}"
            )

    # ========================================================
    # CORRÉLATIONS
    # ========================================================

    print("\n" + "-" * 60)
    print(
        "5. CORRÉLATIONS ENTRE VARIABLES NUMÉRIQUES"
    )
    print("-" * 60)

    if not results["correlations"]:

        print(
            "Pas assez de variables numériques."
        )

    for column, correlations in results[
        "correlations"
    ].items():

        print(
            f"\n{column}"
        )

        for other, values in correlations.items():

            correlation_value = (
                values["value"]
            )

            if correlation_value is not None:

                print(
                    f"  - {other} : "
                    f"{correlation_value:.3f} "
                    f"(n={values['count']})"
                )

    print("\n" + "=" * 60)
    print(
        "FIN DES ANALYSES STATISTIQUES"
    )
    print("=" * 60)