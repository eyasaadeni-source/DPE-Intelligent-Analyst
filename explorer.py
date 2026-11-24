import pandas as pd

df = pd.read_csv("data/dpe_villeurbanne.csv", low_memory=False)

print("Nombre de lignes :", len(df))
print("Nombre de colonnes :", df.shape[1])

print("\n=== Colonne par colonne ===")
for col in df.columns:
    exemples = df[col].dropna().unique()[:3]
    print(f"{col} | type : {df[col].dtype} | valeurs différentes : {df[col].nunique()} | exemples : {list(exemples)}")

print("\n=== Catégories des colonnes de texte courtes ===")
for col in ["etiquette_dpe", "etiquette_ges", "type_batiment", "periode_construction",
            "zone_climatique", "type_energie_principale_chauffage",
            "type_energie_principale_ecs", "type_ventilation", "qualite_isolation_enveloppe"]:
    print(f"\n{col} :")
    print(df[col].value_counts(dropna=False))

print("\n=== Une ligne complète, pour voir un exemple ===")
print(df.iloc[0].to_string())