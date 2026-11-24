import pandas as pd
from urllib.parse import urlencode

colonnes = [
    "numero_dpe", "date_etablissement_dpe", "etiquette_dpe", "etiquette_ges",
    "type_batiment", "annee_construction", "periode_construction",
    "surface_habitable_logement", "zone_climatique",
    "nom_commune_ban", "code_postal_ban", "code_departement_ban",
    "conso_5_usages_ep", "conso_5_usages_par_m2_ep", "emission_ges_5_usages",
    "cout_total_5_usages", "type_energie_principale_chauffage",
    "type_energie_principale_ecs", "type_ventilation",
    "qualite_isolation_enveloppe",
]

params = {
    "q": "Villeurbanne",
    "size": 10000,
    "format": "csv",
    "select": ",".join(colonnes),
}
url = "https://data.ademe.fr/data-fair/api/v1/datasets/dpe03existant/lines?" + urlencode(params)

df = pd.read_csv(url, low_memory=False)
df = df[df["nom_commune_ban"].str.contains("Villeurbanne", case=False, na=False)]
df.to_csv("data/dpe_villeurbanne.csv", index=False)
print("Lignes téléchargées :", df.shape)