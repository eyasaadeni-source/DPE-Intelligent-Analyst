import sys
import json
import streamlit as st
import pandas as pd
import plotly.express as px

from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from agent.service import traiter_question_detaillee


st.set_page_config(
    page_title="DPE Intelligent Analyst",
    page_icon="🏠",
    layout="wide"
)


# ============================================================
# CHOIX DU DATASET
# ============================================================

st.sidebar.subheader("📂 Choisir un dataset")

datasets_disponibles = {
    "DPE Villeurbanne": BASE_DIR / "data" / "dpe_villeurbanne_nettoye.csv",
    "Iris": BASE_DIR / "data" / "iris.csv"
}

nom_dataset = st.sidebar.selectbox(
    "Dataset à analyser",
    list(datasets_disponibles.keys())
)

DATASET = datasets_disponibles[nom_dataset]
est_dataset_dpe = nom_dataset == "DPE Villeurbanne"


# Réinitialiser l'historique quand le dataset change
if st.session_state.get("dataset_actuel") != nom_dataset:
    st.session_state.dataset_actuel = nom_dataset
    st.session_state.messages = []


# ============================================================
# CHARGEMENT DES DONNEES
# ============================================================

@st.cache_data
def charger_donnees(chemin):
    return pd.read_csv(chemin)


try:
    df = charger_donnees(str(DATASET))

except Exception as erreur:
    st.error(f"Erreur de chargement du dataset : {erreur}")
    st.stop()


# ============================================================
# FONCTIONS D'AFFICHAGE
# ============================================================

def afficher_resultat_brut(resultat):
    """Affiche un résultat JSON sous forme de tableau si possible."""

    if isinstance(resultat, (dict, list)):
        donnees = resultat
    else:
        try:
            donnees = json.loads(resultat)
        except (ValueError, TypeError):
            st.code(str(resultat), language="text")
            return

    if isinstance(donnees, list):
        if donnees and isinstance(donnees[0], dict):
            st.dataframe(
                pd.DataFrame(donnees),
                use_container_width=True
            )
        else:
            st.write(donnees)

    elif isinstance(donnees, dict):
        st.json(donnees)

    else:
        st.write(donnees)


def afficher_details_agent(details):
    """Affiche le plan, les opérations, SQL et les résultats."""

    if not isinstance(details, dict):
        st.info("Les détails d'exécution ne sont pas disponibles.")
        return

    # PLAN D'EXECUTION
    st.markdown("#### 🧠 Plan d'exécution")

    plan = details.get("plan", [])

    if isinstance(plan, dict):
        plan = plan.get("outils", plan.get("operations", []))

    if isinstance(plan, str):
        plan = [plan]

    if plan:
        for numero, element in enumerate(plan, start=1):

            if isinstance(element, dict):
                nom = (
                    element.get("name")
                    or element.get("nom")
                    or element.get("outil")
                    or element.get("tool")
                    or "Outil non identifié"
                )
            else:
                nom = str(element)

            st.markdown(f"**{numero}.** `{nom}`")

    elif details.get("requete_sql"):
        st.info("L'agent a choisi une exécution SQL directe.")

    else:
        st.info("Aucun outil n'a été enregistré dans le plan.")

    # OPERATIONS REALISEES
    st.markdown("#### ⚙️ Opérations réalisées")

    operations = details.get("operations", [])

    if isinstance(operations, dict):
        operations = [operations]

    if operations:
        for numero, operation in enumerate(operations, start=1):

            if not isinstance(operation, dict):
                st.write(f"{numero}. {operation}")
                continue

            nom = (
                operation.get("nom")
                or operation.get("outil")
                or operation.get("name")
                or operation.get("tool")
                or "Opération"
            )

            statut = operation.get(
                "statut",
                operation.get("status", "Terminé")
            )

            duree = operation.get(
                "duree",
                operation.get("duration")
            )

            statut_normalise = str(statut).lower()

            if statut_normalise in [
                "réussi", "reussi", "success", "ok"
            ]:
                icone = "✅"
            elif statut_normalise in [
                "échec", "echec", "failed", "error"
            ]:
                icone = "❌"
            else:
                icone = "⏳"

            try:
                temps = (
                    f" — {float(duree):.2f} seconde(s)"
                    if duree is not None
                    else ""
                )
            except (ValueError, TypeError):
                temps = ""

            st.write(f"{icone} **{nom}** — {statut}{temps}")

    else:
        st.info("Aucune opération détaillée enregistrée.")

    # REQUETE SQL
    requete = details.get("requete_sql")

    if requete:
        with st.expander("🗄️ Voir la requête SQL"):
            st.code(str(requete), language="sql")

    # RESULTATS
    resultats = details.get("resultats", [])

    if isinstance(resultats, dict):
        resultats = [resultats]

    if resultats:
        with st.expander("📊 Voir les résultats détaillés"):

            for element in resultats:

                if isinstance(element, dict):
                    outil = (
                        element.get("outil")
                        or element.get("nom")
                        or element.get("name")
                        or "Résultat"
                    )

                    resultat = element.get(
                        "resultat",
                        element.get("result")
                    )

                    st.markdown(f"**Résultat : `{outil}`**")

                    if resultat is not None:
                        afficher_resultat_brut(resultat)
                    else:
                        st.write(element)

                else:
                    afficher_resultat_brut(element)

                st.divider()

    # ERREUR
    erreur = details.get("erreur")

    if erreur:
        st.error(f"Erreur : {erreur}")

    # TEMPS TOTAL
    duree = details.get("duree")

    if duree is not None:
        try:
            st.caption(
                f"Temps total de traitement : {float(duree):.2f} secondes"
            )
        except (ValueError, TypeError):
            pass


def afficher_message_assistant(message):

    if isinstance(message, str):
        st.markdown(message)
        return

    if not isinstance(message, dict):
        st.write(message)
        return

    st.markdown(
        message.get("reponse", "Aucune réponse disponible.")
    )

    details = message.get("details")

    if details:
        with st.expander("🔍 Voir le fonctionnement de l'agent"):
            afficher_details_agent(details)


# ============================================================
# TITRE
# ============================================================

if est_dataset_dpe:
    st.title("🏠 DPE Intelligent Analyst")
    st.markdown(
        """
        ### Assistant intelligent d'analyse énergétique

        Analyse des performances énergétiques des logements
        de Villeurbanne à l'aide de l'intelligence artificielle.
        """
    )
else:
    st.title("🌸 Analyse intelligente de données")
    st.markdown(
        """
        ### Exploration du dataset Iris

        Découverte et analyse des données des différentes espèces de fleurs.
        """
    )

st.caption(f"Dataset sélectionné : **{nom_dataset}**")
st.divider()


# ============================================================
# INDICATEURS PRINCIPAUX
# ============================================================

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Nombre de lignes",
        f"{len(df):,}".replace(",", " ")
    )

with col2:
    st.metric(
        "Nombre de variables",
        len(df.columns)
    )

with col3:
    colonnes_numeriques = df.select_dtypes(
        include="number"
    ).columns

    if len(colonnes_numeriques) > 0:
        moyenne = df[colonnes_numeriques].mean().mean()

        st.metric(
            "Moyenne numérique générale",
            f"{moyenne:.2f}"
        )
    else:
        st.metric("Variables numériques", 0)

st.divider()


# ============================================================
# MENU
# ============================================================

menus = [
    "Accueil",
    "Exploration des données",
    "Données du dataset"
]

if est_dataset_dpe:
    menus.extend([
        "Répartition DPE",
        "Consommation énergétique"
    ])

menu = st.sidebar.radio(
    "Navigation",
    menus
)


# ============================================================
# ACCUEIL
# ============================================================

if menu == "Accueil":

    st.subheader("Bienvenue dans votre espace d'analyse")

    if est_dataset_dpe:
        st.write(
            """
            Cette application permet d'explorer les données DPE,
            de comprendre la consommation énergétique des logements
            et de visualiser les principales informations du dataset.
            """
        )
        st.info(
            f"Le dataset contient {len(df):,} logements situés à Villeurbanne."
        )

    else:
        st.write(
            """
            Ce dataset contient des mesures de fleurs Iris.
            Il permet d'explorer les variables, de comparer les observations
            et de découvrir les relations entre les caractéristiques.
            """
        )
        st.info(
            f"Le dataset Iris contient {len(df)} observations "
            f"et {len(df.columns)} variables."
        )


# ============================================================
# EXPLORATION DES DONNEES
# ============================================================

elif menu == "Exploration des données":

    st.subheader("Exploration du dataset")

    st.write("Aperçu des premières lignes :")

    st.dataframe(
        df.head(20),
        use_container_width=True
    )

    st.write("Informations générales :")

    informations = pd.DataFrame({
        "Variable": df.columns,
        "Valeurs manquantes": df.isna().sum().values,
        "Type": df.dtypes.astype(str).values
    })

    st.dataframe(
        informations,
        use_container_width=True
    )

    st.write("Statistiques descriptives :")

    st.dataframe(
        df.describe(include="all").transpose(),
        use_container_width=True
    )


# ============================================================
# REPARTITION DPE
# ============================================================

elif menu == "Répartition DPE":

    st.subheader("Répartition des classes énergétiques")

    if "etiquette_dpe" in df.columns:

        repartition = (
            df["etiquette_dpe"]
            .value_counts()
            .reindex(list("ABCDEFG"), fill_value=0)
            .reset_index()
        )

        repartition.columns = [
            "Classe DPE",
            "Nombre de logements"
        ]

        fig = px.bar(
            repartition,
            x="Classe DPE",
            y="Nombre de logements",
            title="Nombre de logements par classe DPE",
            text="Nombre de logements"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            repartition,
            use_container_width=True
        )

    else:
        st.warning("La colonne etiquette_dpe est introuvable.")


# ============================================================
# CONSOMMATION ENERGETIQUE
# ============================================================

elif menu == "Consommation énergétique":

    st.subheader("Consommation énergétique par classe")

    if (
        "etiquette_dpe" in df.columns
        and "conso_5_usages_par_m2_ep" in df.columns
    ):

        consommation = (
            df.groupby("etiquette_dpe")[
                "conso_5_usages_par_m2_ep"
            ]
            .mean()
            .reindex(list("ABCDEFG"))
            .dropna()
            .reset_index()
        )

        consommation.columns = [
            "Classe DPE",
            "Consommation moyenne"
        ]

        fig = px.bar(
            consommation,
            x="Classe DPE",
            y="Consommation moyenne",
            title="Consommation moyenne par classe DPE",
            text_auto=".2f"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            consommation,
            use_container_width=True
        )

    else:
        st.warning("Les colonnes nécessaires sont introuvables.")


# ============================================================
# DONNEES DU DATASET
# ============================================================

elif menu == "Données du dataset":

    st.subheader("Données du dataset")

    st.write(f"Nombre de lignes : {len(df)}")
    st.write(f"Nombre de colonnes : {len(df.columns)}")

    st.dataframe(
        df,
        use_container_width=True
    )

    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Télécharger le dataset CSV",
        data=csv,
        file_name=f"{nom_dataset.lower().replace(' ', '_')}.csv",
        mime="text/csv"
    )


# ============================================================
# CHATBOT INTELLIGENT
# ============================================================

st.divider()

st.subheader("🤖 Assistant IA")

if est_dataset_dpe:
    st.write(
        """
        Posez vos questions sur les performances énergétiques
        des logements. L'agent peut sélectionner des outils,
        exécuter des analyses et générer des requêtes SQL.
        """
    )
else:
    st.write(
        """
        Posez vos questions sur les caractéristiques des fleurs Iris.
        L'agent peut analyser les variables, calculer des statistiques,
        étudier les corrélations et exécuter des requêtes SQL.
        """
    )


# ============================================================
# HISTORIQUE DES CONVERSATIONS
# ============================================================

if "messages" not in st.session_state:
    st.session_state.messages = []


# ============================================================
# AFFICHAGE DE L'HISTORIQUE
# ============================================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        if message["role"] == "assistant":
            afficher_message_assistant(message["content"])
        else:
            st.markdown(message["content"])


# ============================================================
# ZONE DE SAISIE
# ============================================================

question = st.chat_input(
    "Posez votre question sur le dataset sélectionné..."
)

if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner(
            f"L'agent analyse le dataset {nom_dataset}..."
        ):

            try:
                # Transmettre le chemin du dataset sélectionné au service
                details = traiter_question_detaillee(
                    question,
                    str(DATASET)
                )

                if isinstance(details, dict):
                    reponse = details.get(
                        "reponse",
                        "Aucune réponse n'a été générée."
                    )
                else:
                    reponse = str(details)

                contenu_assistant = {
                    "reponse": reponse,
                    "details": details if isinstance(details, dict) else None
                }

                afficher_message_assistant(contenu_assistant)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": contenu_assistant
                })

            except Exception as erreur:

                message_erreur = (
                    f"Une erreur est survenue pendant l'analyse : {erreur}"
                )

                st.error(message_erreur)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": message_erreur
                })