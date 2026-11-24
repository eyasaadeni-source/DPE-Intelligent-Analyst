import os
import pandas as pd
import plotly.express as px

df = pd.read_csv("data/dpe_villeurbanne.csv", low_memory=False)
ordre = ["A", "B", "C", "D", "E", "F", "G"]
couleurs = {"A": "#319834", "B": "#33cc31", "C": "#cbfc34", "D": "#fbfe06",
            "E": "#fccc05", "F": "#fc9935", "G": "#fc0205"}

os.makedirs("graphiques", exist_ok=True)


def montrer(fig, nom):
    """Sauvegarde le graphique dans graphiques/ puis l'affiche."""
    fig.write_html(f"graphiques/{nom}.html")
    fig.show()


def barres_etiquettes(colonne, titre, nom_fichier):
    """Barres colorées avec nombre et pourcentage pour une étiquette A à G."""
    comptage = df[colonne].value_counts().reindex(ordre).reset_index()
    comptage.columns = ["etiquette", "nombre"]
    comptage["pourcentage"] = (comptage["nombre"] / comptage["nombre"].sum() * 100).round(1)
    comptage["texte"] = comptage["nombre"].astype(str) + " (" + comptage["pourcentage"].astype(str) + " %)"
    fig = px.bar(comptage, x="etiquette", y="nombre", text="texte", color="etiquette",
                 color_discrete_map=couleurs,
                 labels={"etiquette": "Étiquette", "nombre": "Nombre de logements"},
                 title=titre)
    fig.update_layout(showlegend=False)
    montrer(fig, nom_fichier)


# 1. Étiquettes DPE (énergie)
barres_etiquettes("etiquette_dpe", "Répartition des étiquettes DPE à Villeurbanne", "etiquettes_dpe")

# 2. Étiquettes GES (climat)
barres_etiquettes("etiquette_ges", "Répartition des étiquettes GES à Villeurbanne", "etiquettes_ges")

# 3. Consommation par m² selon l'étiquette DPE (zoom 0 à 600)
fig = px.box(df, x="etiquette_dpe", y="conso_5_usages_par_m2_ep",
             category_orders={"etiquette_dpe": ordre}, color="etiquette_dpe",
             color_discrete_map=couleurs,
             labels={"etiquette_dpe": "Étiquette DPE",
                     "conso_5_usages_par_m2_ep": "Consommation (kWh/m²/an)"},
             title="Consommation par m² selon l'étiquette DPE (zoom 0 à 600)")
fig.update_yaxes(range=[0, 600])
fig.update_layout(showlegend=False)
montrer(fig, "conso_par_etiquette")

# 4. Étiquette DPE selon la période de construction (% par ligne)
croise = pd.crosstab(df["periode_construction"], df["etiquette_dpe"], normalize="index")[ordre] * 100
fig = px.imshow(croise.round(1), text_auto=True, aspect="auto",
                labels={"x": "Étiquette DPE", "y": "Période de construction", "color": "%"},
                title="Étiquette DPE par période de construction (% par ligne)")
montrer(fig, "etiquette_par_periode")

# 5. Matrice de corrélation des variables numériques
num = ["annee_construction", "surface_habitable_logement", "conso_5_usages_ep",
       "conso_5_usages_par_m2_ep", "emission_ges_5_usages", "cout_total_5_usages"]
fig = px.imshow(df[num].corr().round(2), text_auto=True, zmin=-1, zmax=1,
                color_continuous_scale="RdBu_r", title="Matrice de corrélation")
montrer(fig, "matrice_correlation")