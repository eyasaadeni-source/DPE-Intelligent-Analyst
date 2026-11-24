import os
import pandas as pd
import plotly.express as px

df = pd.read_csv("data/dpe_villeurbanne.csv", low_memory=False)
os.makedirs("graphiques", exist_ok=True)

# 1. Histogramme : tranches de 5 m², de 0 à 200 m² (affichage seulement)
vue = df[df["surface_habitable_logement"] <= 200]
mediane = df["surface_habitable_logement"].median()

fig = px.histogram(vue, x="surface_habitable_logement",
                   labels={"surface_habitable_logement": "Surface habitable (m²)"},
                   title="Répartition des surfaces habitables (0 à 200 m²)")
fig.update_traces(xbins=dict(start=0, end=200, size=5))
fig.update_layout(yaxis_title="Nombre de logements", bargap=0.05)
fig.add_vline(x=mediane, line_dash="dash", annotation_text=f"médiane : {mediane:.1f} m²")
fig.write_html("graphiques/surface_histogramme.html")
fig.show()

# 2. Barres par grandes tranches, pour voir aussi les valeurs extrêmes
tranches = [0, 20, 40, 60, 80, 100, 150, 500, 10000]
noms = ["moins de 20", "20-40", "40-60", "60-80", "80-100", "100-150", "150-500", "plus de 500"]
df["tranche_surface"] = pd.cut(df["surface_habitable_logement"], bins=tranches, labels=noms)

comptage = df["tranche_surface"].value_counts().reindex(noms).reset_index()
comptage.columns = ["tranche_surface", "nombre_de_logements"]

fig = px.bar(comptage, x="tranche_surface", y="nombre_de_logements",
             text="nombre_de_logements",
             labels={"tranche_surface": "Tranche de surface (m²)",
                     "nombre_de_logements": "Nombre de logements"},
             title="Nombre de logements par tranche de surface")
fig.write_html("graphiques/surface_par_tranche.html")
fig.show()