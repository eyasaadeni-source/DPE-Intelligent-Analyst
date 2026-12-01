
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

FICHIER_SOURCE = BASE_DIR / "data" / "dpe_villeurbanne.csv"
FICHIER_NETTOYE = BASE_DIR / "data" / "dpe_villeurbanne_nettoye.csv"


def charger_donnees():
    return pd.read_csv(FICHIER_SOURCE, low_memory=False)


def diagnostiquer_donnees(df, titre):
    print(f"\n===== {titre} =====")
    print("Nombre de lignes :", len(df))
    print("Nombre de colonnes :", len(df.columns))
    print("Nombre de doublons :", df.duplicated().sum())

    print("\nValeurs manquantes :")
    manquantes = df.isna().sum()
    print(manquantes[manquantes > 0])


def nettoyer_donnees(df):
    df = df.copy()

    # Supprimer les lignes entièrement vides et les doublons
    df = df.dropna(how="all")
    df = df.drop_duplicates()

    # Nettoyer les espaces dans les colonnes textuelles
    colonnes_texte = df.select_dtypes(include=["str", "object"]).columns

    for colonne in colonnes_texte:
        df[colonne] = df[colonne].apply(
            lambda valeur: valeur.strip() if isinstance(valeur, str) else valeur
        )

    # Remplacer les valeurs infinies
    df = df.replace([float("inf"), float("-inf")], pd.NA)

    # Remplacer les surfaces manquantes par la médiane
    if "surface_habitable_logement" in df.columns:
        mediane = df["surface_habitable_logement"].median()
        df["surface_habitable_logement"] = (
            df["surface_habitable_logement"].fillna(mediane)
        )

    # Signaler les informations catégorielles inconnues
    for colonne in ["zone_climatique", "type_ventilation"]:
        if colonne in df.columns:
            df[colonne] = df[colonne].fillna("Non renseigné")

    # Conserver les années et codes départementaux inconnus
    return df


def sauvegarder_donnees(df):
    df.to_csv(FICHIER_NETTOYE, index=False, encoding="utf-8-sig")
    print("\nFichier nettoyé enregistré :", FICHIER_NETTOYE)


def executer_nettoyage():
    df = charger_donnees()

    diagnostiquer_donnees(df, "DIAGNOSTIC AVANT NETTOYAGE")

    df_nettoye = nettoyer_donnees(df)

    diagnostiquer_donnees(df_nettoye, "DIAGNOSTIC APRES NETTOYAGE")

    sauvegarder_donnees(df_nettoye)

    print("\nNettoyage terminé avec succès.")


if __name__ == "__main__":
    executer_nettoyage()
