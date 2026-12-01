
import pandas as pd
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

FICHIER_PAR_DEFAUT = (
    BASE_DIR / "data" / "dpe_villeurbanne_nettoye.csv"
)


# ============================================================
# 1. CHARGEMENT DYNAMIQUE DU DATASET
# ============================================================

def charger_donnees(fichier=None):
    """Charge le dataset sélectionné."""

    fichier = Path(fichier) if fichier else FICHIER_PAR_DEFAUT

    if not fichier.is_absolute():
        fichier = BASE_DIR / fichier

    if not fichier.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {fichier}"
        )

    return pd.read_csv(fichier, low_memory=False)


# ============================================================
# 2. ANALYSES GENERIQUES
# ============================================================

def statistiques_generales(df):
    """Calcule les statistiques descriptives des variables numériques."""

    colonnes = df.select_dtypes(include="number").columns.tolist()

    if not colonnes:
        return pd.DataFrame({
            "message": ["Aucune variable numérique disponible."]
        })

    return df[colonnes].describe().round(2).reset_index()


def obtenir_statistiques(fichier=None):
    df = charger_donnees(fichier)
    return statistiques_generales(df)


def obtenir_diagnostic(fichier=None):
    """Analyse la qualité générale du dataset."""

    df = charger_donnees(fichier)

    numeriques = df.select_dtypes(include="number")

    return {
        "nombre_lignes": int(df.shape[0]),
        "nombre_colonnes": int(df.shape[1]),
        "colonnes": df.columns.tolist(),
        "types_variables": {
            colonne: str(type_colonne)
            for colonne, type_colonne in df.dtypes.items()
        },
        "doublons": int(df.duplicated().sum()),
        "valeurs_manquantes": {
            colonne: int(nombre)
            for colonne, nombre in df.isna().sum().items()
            if nombre > 0
        },
        "valeurs_negatives": {
            colonne: int(nombre)
            for colonne, nombre in
            (numeriques < 0).sum().items()
            if nombre > 0
        }
    }


def obtenir_distributions(fichier=None, colonne=None, limite=20):
    """Retourne la distribution d'une variable catégorielle."""

    df = charger_donnees(fichier)

    if colonne not in df.columns:
        raise ValueError(f"Colonne inconnue : {colonne}")

    return (
        df[colonne]
        .value_counts(dropna=False)
        .head(limite)
        .rename_axis("modalite")
        .reset_index(name="effectif")
    )


def obtenir_correlations(fichier=None):
    """Calcule les corrélations entre variables numériques."""

    df = charger_donnees(fichier)

    colonnes = df.select_dtypes(include="number").columns.tolist()

    if len(colonnes) < 2:
        return pd.DataFrame(
            columns=["variable_1", "variable_2", "correlation"]
        )

    matrice = df[colonnes].corr().round(3)

    resultat = matrice.stack().reset_index()
    resultat.columns = [
        "variable_1",
        "variable_2",
        "correlation"
    ]

    resultat = resultat[
        resultat["variable_1"] != resultat["variable_2"]
    ].copy()

    resultat["paire"] = resultat.apply(
        lambda ligne: tuple(sorted([
            ligne["variable_1"],
            ligne["variable_2"]
        ])),
        axis=1
    )

    resultat = resultat.drop_duplicates(subset=["paire"])
    resultat = resultat.drop(columns=["paire"])

    return resultat.sort_values(
        by="correlation",
        key=lambda colonne: colonne.abs(),
        ascending=False
    ).reset_index(drop=True)


# ============================================================
# 3. ANALYSES SPECIFIQUES AU DPE
# ============================================================

def repartition_dpe(df):
    return (
        df["etiquette_dpe"]
        .value_counts()
        .reindex(list("ABCDEFG"), fill_value=0)
        .rename_axis("classe_dpe")
        .reset_index(name="nombre_logements")
    )


def obtenir_repartition_dpe(fichier=None):
    df = charger_donnees(fichier)

    if "etiquette_dpe" not in df.columns:
        raise ValueError("Cette analyse nécessite la colonne etiquette_dpe.")

    return repartition_dpe(df)


def consommation_par_classe(df):
    return (
        df.groupby("etiquette_dpe")[
            "conso_5_usages_par_m2_ep"
        ]
        .agg(["count", "mean", "median", "min", "max"])
        .round(2)
        .reindex(list("ABCDEFG"))
        .fillna(0)
    )


def obtenir_consommation_par_classe(fichier=None):
    df = charger_donnees(fichier)

    colonnes_requises = [
        "etiquette_dpe",
        "conso_5_usages_par_m2_ep"
    ]

    if not all(c in df.columns for c in colonnes_requises):
        raise ValueError("Colonnes nécessaires à l'analyse DPE absentes.")

    resultat = consommation_par_classe(df)
    resultat.index.name = "etiquette_dpe"

    return resultat.reset_index()


def logements_par_periode(df):
    return (
        df["periode_construction"]
        .value_counts(dropna=False)
        .rename_axis("periode_construction")
        .reset_index(name="nombre_logements")
    )


def obtenir_logements_par_periode(fichier=None):
    df = charger_donnees(fichier)

    if "periode_construction" not in df.columns:
        raise ValueError("Colonne periode_construction absente.")

    return logements_par_periode(df)


def correlation_variables(df):
    colonnes = [
        "surface_habitable_logement",
        "annee_construction",
        "conso_5_usages_par_m2_ep",
        "emission_ges_5_usages",
        "cout_total_5_usages"
    ]

    colonnes_existantes = [
        colonne for colonne in colonnes
        if colonne in df.columns
    ]

    return df[colonnes_existantes].corr().round(2)


# ============================================================
# 4. TESTS
# ============================================================

def tester_analyses():
    print("\n===== TEST DATASET DPE =====")

    df = charger_donnees()

    print("\nStatistiques :")
    print(statistiques_generales(df))

    print("\nRépartition DPE :")
    print(obtenir_repartition_dpe())

    print("\nCorrélations :")
    print(obtenir_correlations())

    print("\n===== TEST DATASET IRIS =====")

    iris = charger_donnees("data/iris.csv")

    print("\nDimensions :")
    print(iris.shape)

    print("\nStatistiques :")
    print(statistiques_generales(iris))

    print("\nDiagnostic :")
    print(obtenir_diagnostic("data/iris.csv"))

    print("\nCorrélations :")
    print(obtenir_correlations("data/iris.csv"))

    print("\nTous les tests sont terminés.")


if __name__ == "__main__":
    tester_analyses()
