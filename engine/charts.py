
from pathlib import Path
import re
import unicodedata

import pandas as pd
import matplotlib

# Génération des graphiques sans ouverture de fenêtre
matplotlib.use("Agg")

import matplotlib.pyplot as plt


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_OUTPUT_DIR = Path("data/output/graphs")

plt.rcParams["figure.figsize"] = (10, 6)
plt.rcParams["axes.titlesize"] = 13
plt.rcParams["axes.labelsize"] = 10
plt.rcParams["figure.autolayout"] = True


# ============================================================
# OUTILS GÉNÉRAUX
# ============================================================

def safe_filename(name):
    """Transforme un nom de variable en nom de fichier sûr."""

    name = str(name).strip()

    name = unicodedata.normalize(
        "NFKD",
        name
    )

    name = "".join(
        char
        for char in name
        if not unicodedata.combining(char)
    )

    name = re.sub(
        r"[^\w-]+",
        "_",
        name,
        flags=re.UNICODE
    )

    return (
        name.strip("_")
        or "graphique"
    )


def get_variable_types(profile):
    """Récupère les types logiques des variables."""

    return {
        variable["name"]: variable["type"]
        for variable in profile.get("variables", [])
    }


def get_semantic_type(column):
    """
    Détecte approximativement la signification d'une variable
    à partir de son nom.

    Cette détection reste indicative.
    """

    name = str(column).lower()

    name = unicodedata.normalize(
        "NFKD",
        name
    )

    name = "".join(
        char
        for char in name
        if not unicodedata.combining(char)
    )

    # Population / dénominateur
    if any(
        word in name
        for word in [
            "population",
            "denominateur",
            "denominator",
            "pop_cible",
            "population_cible"
        ]
    ):
        return "population"

    # Taux / proportions
    if any(
        word in name
        for word in [
            "taux",
            "rate",
            "proportion",
            "pourcentage",
            "pourcent",
            "percent",
            "percentage",
            "ratio",
            "incidence",
            "prevalence",
            "prevalence"
        ]
    ):
        return "proportion"

    # Comptes / cas
    if any(
        word in name
        for word in [
            "cas",
            "case",
            "cases",
            "effectif",
            "count",
            "nombre",
            "deces",
            "deces",
            "deaths",
            "consultation",
            "consultations"
        ]
    ):
        return "compte"

    # Montants
    if any(
        word in name
        for word in [
            "montant",
            "cout",
            "depense",
            "budget",
            "revenu",
            "recette",
            "prix",
            "amount",
            "cost"
        ]
    ):
        return "montant"

    return "inconnu"


def get_aggregation(column):
    """
    Détermine l'agrégation utilisée pour les graphiques.

    Les comptes et montants sont additionnés.

    Les populations, proportions et variables inconnues
    utilisent la moyenne.

    Cette règle reste heuristique.
    """

    semantic_type = get_semantic_type(
        column
    )

    if semantic_type in [
        "compte",
        "montant"
    ]:
        return "sum"

    return "mean"


def get_aggregation_label(aggregation):
    """Retourne un intitulé lisible pour l'agrégation."""

    labels = {
        "sum": "Somme",
        "mean": "Moyenne"
    }

    return labels.get(
        aggregation,
        "Valeur"
    )


def prepare_numeric_series(data, column):
    """Convertit une variable en série numérique exploitable."""

    if column not in data.columns:
        return pd.Series(
            dtype="float64"
        )

    return pd.to_numeric(
        data[column],
        errors="coerce"
    ).dropna()


def add_bar_labels(
    ax,
    horizontal=False,
    decimals=1
):
    """Ajoute les valeurs sur les barres."""

    for container in ax.containers:

        try:

            ax.bar_label(
                container,
                fmt=f"%.{decimals}f",
                padding=3
            )

        except Exception:

            # Sécurité pour les versions matplotlib
            # ne prenant pas en charge bar_label
            pass


def save_figure(
    fig,
    output_dir,
    filename
):
    """Enregistre une figure puis la ferme."""

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    path = (
        output_dir
        / filename
    )

    fig.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close(fig)

    print(
        f"Graphique créé : {path}"
    )

    return str(path)


def _format_value(value, decimals=1):
    """
    Formate une valeur numérique pour affichage.
    """

    try:

        return (
            f"{float(value):,.{decimals}f}"
            .replace(",", " ")
        )

    except Exception:

        return str(value)


# ============================================================
# 1. HISTOGRAMMES DES VARIABLES NUMÉRIQUES
# ============================================================

def create_histograms(
    data,
    numeric_columns,
    output_dir
):

    generated = []

    for column in numeric_columns:

        values = prepare_numeric_series(
            data,
            column
        )

        if values.empty:
            continue

        fig, ax = plt.subplots()

        ax.hist(
            values,
            bins="auto",
            edgecolor="black",
            alpha=0.8
        )

        ax.axvline(
            values.mean(),
            linestyle="--",
            linewidth=2,
            label=(
                f"Moyenne : "
                f"{values.mean():.2f}"
            )
        )

        ax.axvline(
            values.median(),
            linestyle=":",
            linewidth=2,
            label=(
                f"Médiane : "
                f"{values.median():.2f}"
            )
        )

        ax.set_title(
            f"Distribution de {column}"
        )

        ax.set_xlabel(
            column
        )

        ax.set_ylabel(
            "Effectif"
        )

        ax.legend()

        ax.grid(
            axis="y",
            alpha=0.25
        )

        filename = (
            f"histogramme_"
            f"{safe_filename(column)}.png"
        )

        generated.append(
            save_figure(
                fig,
                output_dir,
                filename
            )
        )

    return generated


# ============================================================
# 2. BOÎTES À MOUSTACHES
# ============================================================

def create_boxplots(
    data,
    numeric_columns,
    output_dir
):

    generated = []

    for column in numeric_columns:

        values = prepare_numeric_series(
            data,
            column
        )

        if values.empty:
            continue

        fig, ax = plt.subplots()

        ax.boxplot(
            values,
            patch_artist=True,
            tick_labels=[column],
            showmeans=True
        )

        ax.set_title(
            f"Dispersion de {column}"
        )

        ax.set_ylabel(
            column
        )

        ax.grid(
            axis="y",
            alpha=0.25
        )

        filename = (
            f"boxplot_"
            f"{safe_filename(column)}.png"
        )

        generated.append(
            save_figure(
                fig,
                output_dir,
                filename
            )
        )

    return generated


# ============================================================
# 3. DIAGRAMMES EN BARRES DES VARIABLES CATÉGORIELLES
# ============================================================

def create_categorical_charts(
    data,
    categorical_columns,
    output_dir,
    max_categories=20
):

    generated = []

    for column in categorical_columns:

        if column not in data.columns:
            continue

        values = (
            data[column]
            .dropna()
            .astype(str)
        )

        if values.empty:
            continue

        counts = (
            values
            .value_counts()
            .head(max_categories)
        )

        counts = (
            counts
            .sort_values()
        )

        fig, ax = plt.subplots()

        counts.plot(
            kind="bar",
            ax=ax,
            edgecolor="black"
        )

        ax.set_title(
            f"Répartition de {column}"
        )

        ax.set_xlabel(
            column
        )

        ax.set_ylabel(
            "Effectif"
        )

        ax.tick_params(
            axis="x",
            rotation=45
        )

        add_bar_labels(
            ax,
            decimals=0
        )

        ax.grid(
            axis="y",
            alpha=0.25
        )

        filename = (
            f"repartition_"
            f"{safe_filename(column)}.png"
        )

        generated.append(
            save_figure(
                fig,
                output_dir,
                filename
            )
        )

    return generated


# ============================================================
# ANALYSES GRAPHIQUES DES VARIABLES GÉOGRAPHIQUES
# ============================================================

def create_geographic_charts(
    data,
    geographic_columns,
    output_dir,
    max_categories=20
):
    """
    Génère des graphiques de répartition géographique :
        - effectifs par localité ;
        - pourcentages par localité ;
        - classement décroissant des localités.

    Les variables géographiques sont analysées séparément
    des variables catégorielles ordinaires.
    """

    generated = []

    for column in geographic_columns:

        if column not in data.columns:
            continue

        values = (
            data[column]
            .dropna()
            .astype(str)
            .str.strip()
        )

        values = values[values != ""]

        if values.empty:
            continue

        counts = (
            values
            .value_counts()
            .head(max_categories)
            .sort_values(ascending=True)
        )

        if counts.empty:
            continue

        percentages = (
            counts / values.count() * 100
        )

        fig, ax = plt.subplots(
            figsize=(11, max(5, len(counts) * 0.35))
        )

        bars = ax.barh(
            counts.index,
            counts.values,
            edgecolor="black",
            alpha=0.85
        )

        ax.set_title(
            f"Répartition géographique par {column}",
            fontsize=13,
            fontweight="bold"
        )

        ax.set_xlabel("Nombre d'observations")
        ax.set_ylabel(column)

        ax.grid(
            axis="x",
            alpha=0.25
        )

        # Affichage des effectifs et pourcentages
        for bar, count, percentage in zip(
            bars,
            counts.values,
            percentages.values
        ):

            ax.text(
                bar.get_width(),
                bar.get_y() + bar.get_height() / 2,
                f" {int(count)} ({percentage:.1f} %)",
                va="center",
                fontsize=9
            )

        ax.set_xlim(
            0,
            max(counts.values) * 1.25
        )

        fig.tight_layout()

        filename = (
            f"repartition_geographique_"
            f"{safe_filename(column)}.png"
        )

        generated.append(
            save_figure(
                fig,
                output_dir,
                filename
            )
        )

    return generated

# ============================================================
# 4. DIAGRAMMES CIRCULAIRES
# ============================================================

def create_pie_charts(
    data,
    categorical_columns,
    output_dir,
    max_categories=8
):
    """
    Génère des diagrammes circulaires pour les variables
    catégorielles ayant un nombre limité de modalités.

    Le graphique représente la répartition des observations,
    et non la somme d'une variable numérique.

    Les camemberts sont volontairement limités à quelques
    modalités afin d'éviter les graphiques illisibles.
    """

    generated = []

    for column in categorical_columns:

        if column not in data.columns:
            continue

        values = (
            data[column]
            .dropna()
            .astype(str)
        )

        if values.empty:
            continue

        counts = (
            values
            .value_counts()
        )

        if len(counts) < 2:
            continue

        if len(counts) > max_categories:
            continue

        fig, ax = plt.subplots(
            figsize=(8, 8)
        )

        labels = [
            str(label)
            for label in counts.index
        ]

        wedges, texts, autotexts = ax.pie(
            counts.values,
            labels=labels,
            autopct="%1.1f%%",
            startangle=90,
            counterclock=False
        )

        for text in texts:
            text.set_fontsize(10)

        for text in autotexts:
            text.set_fontsize(9)

        ax.set_title(
            f"Répartition de {column}"
        )

        ax.axis("equal")

        filename = (
            f"camembert_"
            f"{safe_filename(column)}.png"
        )

        generated.append(
            save_figure(
                fig,
                output_dir,
                filename
            )
        )

    return generated


# ============================================================
# 5. COURBES D'ÉVOLUTION TEMPORELLE
# ============================================================

def create_temporal_charts(
    data,
    temporal_columns,
    numeric_columns,
    output_dir
):

    generated = []

    for date_column in temporal_columns:

        if date_column not in data.columns:
            continue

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

            aggregation = get_aggregation(
                numeric
            )

            grouped = (
                temp
                .groupby("periode")["value"]
                .agg(aggregation)
                .sort_index()
            )

            if grouped.empty:
                continue

            x_dates = (
                grouped.index
                .to_timestamp()
            )

            aggregation_label = (
                get_aggregation_label(
                    aggregation
                )
            )

            fig, ax = plt.subplots()

            ax.plot(
                x_dates,
                grouped.values,
                marker="o",
                linewidth=2
            )

            for x, y in zip(
                x_dates,
                grouped.values
            ):

                ax.annotate(
                    _format_value(
                        y,
                        decimals=1
                    ),
                    (x, y),
                    textcoords="offset points",
                    xytext=(0, 8),
                    ha="center",
                    fontsize=8
                )

            ax.set_title(
                f"{aggregation_label} mensuelle "
                f"de {numeric}"
            )

            ax.set_xlabel(
                "Période"
            )

            ax.set_ylabel(
                f"{aggregation_label} de {numeric}"
            )

            ax.grid(
                True,
                alpha=0.3
            )

            fig.autofmt_xdate()

            filename = (
                f"evolution_"
                f"{safe_filename(numeric)}_"
                f"{safe_filename(date_column)}.png"
            )

            generated.append(
                save_figure(
                    fig,
                    output_dir,
                    filename
                )
            )

    return generated


# ============================================================
# 6. COURBES ÉPIDÉMIQUES
# ============================================================

def create_epidemic_curves(
    data,
    temporal_columns,
    numeric_columns,
    output_dir
):
    """
    Génère une courbe épidémique uniquement lorsque
    la granularité temporelle permet une représentation
    suffisamment détaillée.

    Une courbe épidémique est particulièrement adaptée
    aux données quotidiennes.

    Pour des données uniquement mensuelles, la fonction
    ne crée pas de doublon de la courbe temporelle.
    """

    generated = []

    for date_column in temporal_columns:

        if date_column not in data.columns:
            continue

        dates = pd.to_datetime(
            data[date_column],
            errors="coerce"
        )

        valid_dates = (
            dates
            .dropna()
        )

        if valid_dates.empty:
            continue

        # Nombre de jours distincts
        unique_days = (
            valid_dates
            .dt.normalize()
            .nunique()
        )

        # Une courbe épidémique devient surtout pertinente
        # lorsque plusieurs dates journalières existent.
        if unique_days < 5:
            continue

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

            # Agrégation quotidienne
            aggregation = get_aggregation(
                numeric
            )

            grouped = (
                temp
                .assign(
                    jour=temp["date"].dt.normalize()
                )
                .groupby("jour")["value"]
                .agg(aggregation)
                .sort_index()
            )

            if grouped.empty:
                continue

            # Pour une courbe épidémique,
            # un nombre de cas est idéalement représenté
            # par la somme quotidienne.
            semantic_type = (
                get_semantic_type(
                    numeric
                )
            )

            if semantic_type == "compte":
                aggregation = "sum"

                grouped = (
                    temp
                    .assign(
                        jour=temp["date"].dt.normalize()
                    )
                    .groupby("jour")["value"]
                    .sum()
                    .sort_index()
                )

            fig, ax = plt.subplots()

            ax.plot(
                grouped.index,
                grouped.values,
                marker="o",
                linewidth=2
            )

            ax.fill_between(
                grouped.index,
                grouped.values,
                alpha=0.15
            )

            ax.set_title(
                f"Courbe épidémique - {numeric}"
            )

            ax.set_xlabel(
                "Date"
            )

            ax.set_ylabel(
                (
                    "Nombre de cas"
                    if semantic_type == "compte"
                    else numeric
                )
            )

            ax.grid(
                True,
                alpha=0.3
            )

            fig.autofmt_xdate()

            filename = (
                f"courbe_epidemique_"
                f"{safe_filename(numeric)}_"
                f"{safe_filename(date_column)}.png"
            )

            generated.append(
                save_figure(
                    fig,
                    output_dir,
                    filename
                )
            )

    return generated


# ============================================================
# 7. COMPARAISON DES VARIABLES NUMÉRIQUES PAR CATÉGORIE
# ============================================================

def create_grouped_charts(
    data,
    categorical_columns,
    numeric_columns,
    output_dir,
    max_categories=20
):

    generated = []

    for category in categorical_columns:

        if category not in data.columns:
            continue

        if (
            data[category]
            .nunique(dropna=True)
            > max_categories
        ):
            continue

        for numeric in numeric_columns:

            if numeric not in data.columns:
                continue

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

            aggregation = get_aggregation(
                numeric
            )

            grouped = (
                temp
                .groupby(
                    category,
                    observed=True
                )[numeric]
                .agg(aggregation)
                .sort_values(
                    ascending=False
                )
            )

            if grouped.empty:
                continue

            aggregation_label = (
                get_aggregation_label(
                    aggregation
                )
            )

            fig, ax = plt.subplots()

            grouped.plot(
                kind="bar",
                ax=ax,
                edgecolor="black"
            )

            ax.set_title(
                f"{aggregation_label} de "
                f"{numeric} par {category}"
            )

            ax.set_xlabel(
                category
            )

            ax.set_ylabel(
                f"{aggregation_label} de {numeric}"
            )

            ax.tick_params(
                axis="x",
                rotation=45
            )

            add_bar_labels(
                ax,
                decimals=1
            )

            ax.grid(
                axis="y",
                alpha=0.25
            )

            filename = (
                f"comparaison_"
                f"{safe_filename(numeric)}_"
                f"par_{safe_filename(category)}.png"
            )

            generated.append(
                save_figure(
                    fig,
                    output_dir,
                    filename
                )
            )

    return generated


# ============================================================
# 8. BARRES EMPILÉES ENTRE VARIABLES CATÉGORIELLES
# ============================================================

def create_stacked_categorical_charts(
    data,
    categorical_columns,
    output_dir,
    max_categories=12
):
    """
    Produit des barres empilées pour les couples
    de variables catégorielles.

    Exemple santé publique :

        Région × Sexe
        Région × Statut
        District × Type de cas
    """

    generated = []

    if len(categorical_columns) < 2:
        return generated

    for i in range(
        len(categorical_columns)
    ):

        category_x = (
            categorical_columns[i]
        )

        if category_x not in data.columns:
            continue

        for j in range(
            i + 1,
            len(categorical_columns)
        ):

            category_stack = (
                categorical_columns[j]
            )

            if category_stack not in data.columns:
                continue

            x_values = (
                data[category_x]
                .dropna()
                .astype(str)
            )

            stack_values = (
                data[category_stack]
                .dropna()
                .astype(str)
            )

            if (
                x_values.empty
                or stack_values.empty
            ):
                continue

            temp = data[
                [
                    category_x,
                    category_stack
                ]
            ].dropna().copy()

            temp[category_x] = (
                temp[category_x]
                .astype(str)
            )

            temp[category_stack] = (
                temp[category_stack]
                .astype(str)
            )

            if (
                temp[category_x]
                .nunique()
                > max_categories
            ):
                continue

            if (
                temp[category_stack]
                .nunique()
                > max_categories
            ):
                continue

            table = pd.crosstab(
                temp[category_x],
                temp[category_stack]
            )

            if table.empty:
                continue

            fig, ax = plt.subplots()

            table.plot(
                kind="bar",
                stacked=True,
                ax=ax
            )

            ax.set_title(
                f"Répartition de "
                f"{category_stack} par "
                f"{category_x}"
            )

            ax.set_xlabel(
                category_x
            )

            ax.set_ylabel(
                "Effectif"
            )

            ax.tick_params(
                axis="x",
                rotation=45
            )

            ax.legend(
                title=category_stack,
                bbox_to_anchor=(
                    1.02,
                    1
                ),
                loc="upper left"
            )

            ax.grid(
                axis="y",
                alpha=0.25
            )

            filename = (
                f"barres_empilees_"
                f"{safe_filename(category_stack)}_"
                f"par_{safe_filename(category_x)}.png"
            )

            generated.append(
                save_figure(
                    fig,
                    output_dir,
                    filename
                )
            )

    return generated


# ============================================================
# 9. NUAGE DE POINTS ENTRE VARIABLES NUMÉRIQUES
# ============================================================

def create_scatter_charts(
    data,
    numeric_columns,
    output_dir,
    max_pairs=10
):
    """
    Génère des nuages de points pour les couples
    de variables numériques.

    Une droite de tendance n'est pas imposée automatiquement :
    le graphique montre d'abord l'association observée.
    """

    generated = []

    pair_count = 0

    for i in range(
        len(numeric_columns)
    ):

        x_column = (
            numeric_columns[i]
        )

        for j in range(
            i + 1,
            len(numeric_columns)
        ):

            if pair_count >= max_pairs:
                return generated

            y_column = (
                numeric_columns[j]
            )

            temp = data[
                [
                    x_column,
                    y_column
                ]
            ].copy()

            temp[x_column] = pd.to_numeric(
                temp[x_column],
                errors="coerce"
            )

            temp[y_column] = pd.to_numeric(
                temp[y_column],
                errors="coerce"
            )

            temp = temp.dropna()

            if len(temp) < 3:
                continue

            correlation = (
                temp[x_column]
                .corr(
                    temp[y_column],
                    method="pearson"
                )
            )

            fig, ax = plt.subplots()

            ax.scatter(
                temp[x_column],
                temp[y_column],
                alpha=0.75,
                edgecolors="black"
            )

            ax.set_title(
                f"{y_column} selon {x_column}"
            )

            ax.set_xlabel(
                x_column
            )

            ax.set_ylabel(
                y_column
            )

            if pd.notna(correlation):

                ax.text(
                    0.02,
                    0.95,
                    (
                        f"Corrélation de Pearson : "
                        f"r = {correlation:.3f}"
                    ),
                    transform=ax.transAxes,
                    verticalalignment="top",
                    fontsize=9
                )

            ax.grid(
                True,
                alpha=0.25
            )

            filename = (
                f"nuage_"
                f"{safe_filename(x_column)}_vs_"
                f"{safe_filename(y_column)}.png"
            )

            generated.append(
                save_figure(
                    fig,
                    output_dir,
                    filename
                )
            )

            pair_count += 1

    return generated


# ============================================================
# 10. HEATMAP CATÉGORIELLE × TEMPORELLE
# ============================================================

def create_temporal_category_heatmaps(
    data,
    temporal_columns,
    categorical_columns,
    output_dir,
    max_categories=20
):
    """
    Produit une heatmap des effectifs par période et catégorie.

    Exemple :

        Région × mois
        Sexe × mois
        District × semaine

    Cette visualisation est particulièrement utile
    pour repérer rapidement les variations temporelles
    entre groupes.
    """

    generated = []

    for date_column in temporal_columns:

        if date_column not in data.columns:
            continue

        dates = pd.to_datetime(
            data[date_column],
            errors="coerce"
        )

        for category in categorical_columns:

            if category not in data.columns:
                continue

            temp = pd.DataFrame({
                "date": dates,
                "category": data[
                    category
                ]
            }).dropna()

            if temp.empty:
                continue

            temp["category"] = (
                temp["category"]
                .astype(str)
            )

            if (
                temp["category"]
                .nunique()
                > max_categories
            ):
                continue

            temp["periode"] = (
                temp["date"]
                .dt.to_period("M")
            )

            table = pd.crosstab(
                temp["periode"],
                temp["category"]
            )

            if table.empty:
                continue

            fig, ax = plt.subplots(
                figsize=(
                    max(
                        8,
                        len(table.columns) * 0.8
                    ),
                    max(
                        5,
                        len(table.index) * 0.5
                    )
                )
            )

            image = ax.imshow(
                table.values,
                aspect="auto"
            )

            ax.set_xticks(
                range(
                    len(table.columns)
                )
            )

            ax.set_xticklabels(
                table.columns,
                rotation=45,
                ha="right"
            )

            ax.set_yticks(
                range(
                    len(table.index)
                )
            )

            ax.set_yticklabels(
                [
                    str(period)
                    for period
                    in table.index
                ]
            )

            # Affichage des effectifs
            for i in range(
                table.shape[0]
            ):

                for j in range(
                    table.shape[1]
                ):

                    value = (
                        table.iloc[i, j]
                    )

                    ax.text(
                        j,
                        i,
                        str(value),
                        ha="center",
                        va="center",
                        fontsize=9
                    )

            ax.set_title(
                f"Répartition mensuelle de "
                f"{category}"
            )

            ax.set_xlabel(
                category
            )

            ax.set_ylabel(
                "Période"
            )

            fig.colorbar(
                image,
                ax=ax,
                label="Effectif"
            )

            filename = (
                f"heatmap_"
                f"{safe_filename(category)}_"
                f"{safe_filename(date_column)}.png"
            )

            generated.append(
                save_figure(
                    fig,
                    output_dir,
                    filename
                )
            )

    return generated


# ============================================================
# 11. MATRICE DE CORRÉLATION
# ============================================================

def create_correlation_chart(
    data,
    numeric_columns,
    output_dir
):

    if len(
        numeric_columns
    ) < 2:

        return []

    numeric_data = (
        data[numeric_columns]
        .apply(
            pd.to_numeric,
            errors="coerce"
        )
    )

    correlation = (
        numeric_data
        .corr(
            method="pearson"
        )
    )

    if correlation.empty:
        return []

    fig, ax = plt.subplots(
        figsize=(
            max(
                8,
                len(
                    correlation.columns
                ) * 1.2
            ),
            max(
                6,
                len(
                    correlation.index
                ) * 1.0
            )
        )
    )

    image = ax.imshow(
        correlation,
        cmap="coolwarm",
        vmin=-1,
        vmax=1
    )

    ax.set_xticks(
        range(
            len(
                correlation.columns
            )
        )
    )

    ax.set_yticks(
        range(
            len(
                correlation.index
            )
        )
    )

    ax.set_xticklabels(
        correlation.columns,
        rotation=45,
        ha="right"
    )

    ax.set_yticklabels(
        correlation.index
    )

    for i in range(
        len(
            correlation.index
        )
    ):

        for j in range(
            len(
                correlation.columns
            )
        ):

            value = (
                correlation.iloc[
                    i,
                    j
                ]
            )

            if pd.notna(
                value
            ):

                ax.text(
                    j,
                    i,
                    f"{value:.2f}",
                    ha="center",
                    va="center",
                    fontsize=10
                )

            else:

                ax.text(
                    j,
                    i,
                    "N/A",
                    ha="center",
                    va="center",
                    fontsize=9
                )

    ax.set_title(
        "Matrice de corrélation de Pearson"
    )

    fig.colorbar(
        image,
        ax=ax,
        label="Coefficient de corrélation"
    )

    filename = (
        "matrice_correlation.png"
    )

    return [
        save_figure(
            fig,
            output_dir,
            filename
        )
    ]


# ============================================================
# 12. GRAPHIQUE DES TAUX / PROPORTIONS
# ============================================================

def create_proportion_charts(
    data,
    numeric_columns,
    categorical_columns,
    output_dir,
    max_categories=20
):
    """
    Produit des graphiques en barres pour les variables
    identifiées comme taux ou proportions.

    L'agrégation utilisée est la moyenne, et non la somme.
    """

    generated = []

    proportion_columns = [
        column
        for column in numeric_columns
        if get_semantic_type(column)
        == "proportion"
    ]

    if not proportion_columns:
        return generated

    for numeric in proportion_columns:

        values = prepare_numeric_series(
            data,
            numeric
        )

        if values.empty:
            continue

        # --------------------------------------------
        # Distribution générale
        # --------------------------------------------

        fig, ax = plt.subplots()

        ax.hist(
            values,
            bins="auto",
            edgecolor="black",
            alpha=0.8
        )

        ax.axvline(
            values.mean(),
            linestyle="--",
            linewidth=2,
            label=(
                f"Moyenne : "
                f"{values.mean():.2f}"
            )
        )

        ax.set_title(
            f"Distribution de {numeric}"
        )

        ax.set_xlabel(
            numeric
        )

        ax.set_ylabel(
            "Effectif"
        )

        ax.legend()

        ax.grid(
            axis="y",
            alpha=0.25
        )

        filename = (
            f"distribution_proportion_"
            f"{safe_filename(numeric)}.png"
        )

        generated.append(
            save_figure(
                fig,
                output_dir,
                filename
            )
        )

        # --------------------------------------------
        # Par catégorie
        # --------------------------------------------

        for category in categorical_columns:

            if category not in data.columns:
                continue

            if (
                data[category]
                .nunique(dropna=True)
                > max_categories
            ):
                continue

            temp = data[
                [
                    category,
                    numeric
                ]
            ].copy()

            temp[numeric] = pd.to_numeric(
                temp[numeric],
                errors="coerce"
            )

            temp = temp.dropna()

            if temp.empty:
                continue

            grouped = (
                temp
                .groupby(
                    category,
                    observed=True
                )[numeric]
                .mean()
                .sort_values(
                    ascending=False
                )
            )

            if grouped.empty:
                continue

            fig, ax = plt.subplots()

            grouped.plot(
                kind="bar",
                ax=ax,
                edgecolor="black"
            )

            ax.set_title(
                f"Moyenne de {numeric} "
                f"par {category}"
            )

            ax.set_xlabel(
                category
            )

            ax.set_ylabel(
                f"Moyenne de {numeric}"
            )

            ax.tick_params(
                axis="x",
                rotation=45
            )

            add_bar_labels(
                ax,
                decimals=2
            )

            ax.grid(
                axis="y",
                alpha=0.25
            )

            filename = (
                f"proportion_"
                f"{safe_filename(numeric)}_"
                f"par_{safe_filename(category)}.png"
            )

            generated.append(
                save_figure(
                    fig,
                    output_dir,
                    filename
                )
            )

    return generated


# ============================================================
# 13. MOTEUR PRINCIPAL DE GÉNÉRATION DES GRAPHIQUES
# ============================================================

def generate_charts(
    data,
    profile,
    output_dir=DEFAULT_OUTPUT_DIR
):
    """
    Génère automatiquement les graphiques adaptés
    aux variables détectées dans le profilage.

    Les graphiques sont générés selon la structure
    réelle des données.

    Retourne la liste des fichiers créés.
    """

    output_dir = Path(
        output_dir
    )

    variable_types = (
        get_variable_types(
            profile
        )
    )

    # --------------------------------------------------------
    # Vérification des colonnes disponibles
    # --------------------------------------------------------

    numeric_columns = [
        column
        for column, kind
        in variable_types.items()
        if (
            kind == "numérique"
            and column in data.columns
        )
    ]

    categorical_columns = [
        column
        for column, kind
        in variable_types.items()
        if (
            kind in [
                "catégorielle",
                "booléen"
            ]
            and column in data.columns
        )
    ]
    geographic_columns = [
        column
        for column, kind in variable_types.items()
        if (
            kind == "géographique"
            and column in data.columns
        )
    ]

    temporal_columns = [
        column
        for column, kind
        in variable_types.items()
        if (
            kind == "temporelle"
            and column in data.columns
        )
    ]

    print(
        "\n"
        + "=" * 60
    )

    print(
        "GÉNÉRATION AUTOMATIQUE DES GRAPHIQUES"
    )

    print(
        "=" * 60
    )

    generated = []

    # ========================================================
    # 1. HISTOGRAMMES
    # ========================================================

    generated += (
        create_histograms(
            data,
            numeric_columns,
            output_dir
        )
    )

    # ========================================================
    # 2. BOÎTES À MOUSTACHES
    # ========================================================

    generated += (
        create_boxplots(
            data,
            numeric_columns,
            output_dir
        )
    )

    # ========================================================
    # 3. BARRES CATÉGORIELLES
    # ========================================================

    generated += (
        create_categorical_charts(
            data,
            categorical_columns,
            output_dir
        )
    )

    # ========================================================
    # 4. GRAPHIQUES GÉOGRAPHIQUES
    # ========================================================

    generated += (
        create_geographic_charts(
            data,
            geographic_columns,
            output_dir
        )
    )

    # ========================================================
    # 4. CAMEMBERTS
    # ========================================================

    generated += (
        create_pie_charts(
            data,
            categorical_columns,
            output_dir
        )
    )

    # ========================================================
    # 5. ÉVOLUTIONS TEMPORELLES
    # ========================================================

    generated += (
        create_temporal_charts(
            data,
            temporal_columns,
            numeric_columns,
            output_dir
        )
    )

    # ========================================================
    # 6. COURBES ÉPIDÉMIQUES
    # ========================================================

    generated += (
        create_epidemic_curves(
            data,
            temporal_columns,
            numeric_columns,
            output_dir
        )
    )

    # ========================================================
    # 7. COMPARAISONS PAR CATÉGORIE
    # ========================================================

    generated += (
        create_grouped_charts(
            data,
            categorical_columns,
            numeric_columns,
            output_dir
        )
    )

    # ========================================================
    # 8. BARRES EMPILÉES
    # ========================================================

    generated += (
        create_stacked_categorical_charts(
            data,
            categorical_columns,
            output_dir
        )
    )

    # ========================================================
    # 9. NUAGES DE POINTS
    # ========================================================

    generated += (
        create_scatter_charts(
            data,
            numeric_columns,
            output_dir
        )
    )

    # ========================================================
    # 10. HEATMAPS TEMPORELLES
    # ========================================================

    generated += (
        create_temporal_category_heatmaps(
            data,
            temporal_columns,
            categorical_columns,
            output_dir
        )
    )

    # ========================================================
    # 11. TAUX / PROPORTIONS
    # ========================================================

    generated += (
        create_proportion_charts(
            data,
            numeric_columns,
            categorical_columns,
            output_dir
        )
    )

    # ========================================================
    # 12. MATRICE DE CORRÉLATION
    # ========================================================

    generated += (
        create_correlation_chart(
            data,
            numeric_columns,
            output_dir
        )
    )

    # ========================================================
    # BILAN
    # ========================================================

    print(
        "\n"
        + "-" * 60
    )

    print(
        f"Nombre de graphiques générés : "
        f"{len(generated)}"
    )

    print(
        f"Dossier de sortie : "
        f"{output_dir.resolve()}"
    )

    print(
        "=" * 60
    )

    return generated
