
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER = BASE_DIR / "data" / "dpe_villeurbanne_nettoye.csv"


def valider_dataset():
    df = pd.read_csv(FICHIER, low_memory=False)

    print("===== VALIDATION DU DATASET =====")

    # Vérifier les dimensions
    print("\n1. Dimensions :")
    print("Lignes :", df.shape[0])
    print("Colonnes :", df.shape[1])

    # Vérifier les doublons
    print("\n2. Doublons :")
    print("Nombre :", df.duplicated().sum())

    # Vérifier les valeurs manquantes
    print("\n3. Valeurs manquantes :")
    print(df.isna().sum()[df.isna().sum() > 0])

    # Vérifier les valeurs négatives
    print("\n4. Valeurs négatives :")
    colonnes_numeriques = df.select_dtypes(include="number")

    for colonne in colonnes_numeriques.columns:
        nombre = (colonnes_numeriques[colonne] < 0).sum()
        if nombre > 0:
            print(colonne, ":", nombre)

    # Vérifier les classes DPE
    print("\n5. Répartition des classes DPE :")
    print(df["etiquette_dpe"].value_counts())

    print("\nValidation terminée.")


if __name__ == "__main__":
    valider_dataset()
