import pandas as pd

df = pd.read_csv("data/dpe_villeurbanne.csv", low_memory=False)

print("Taille :", df.shape)

print("\nTypes des colonnes :")
print(df.dtypes)

print("\nValeurs manquantes (%) :")
print((df.isna().mean() * 100).round(1).sort_values(ascending=False))

print("\nRépartition des étiquettes DPE :")
print(df["etiquette_dpe"].value_counts(dropna=False))

print("\nStatistiques des colonnes numériques :")
print(df.describe().round(1).T)

print("\nDoublons :", df.duplicated().sum())