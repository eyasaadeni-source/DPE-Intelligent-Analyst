
import sys
import json
from pathlib import Path

import pandas as pd
from fastmcp import FastMCP

# --------------------------------------------------
# CHEMIN DU PROJET
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

# --------------------------------------------------
# IMPORTS DES MODULES DU PROJET
# --------------------------------------------------

from tools.analyse import (
    charger_donnees,
    obtenir_statistiques as fonction_statistiques,
    obtenir_diagnostic,
    obtenir_distributions as fonction_distributions,
    obtenir_correlations as fonction_correlations,
    obtenir_repartition_dpe as fonction_repartition_dpe,
    obtenir_consommation_par_classe as fonction_consommation,
    obtenir_logements_par_periode as fonction_periodes,
)

from tools.nettoyage import nettoyer_donnees
from tools.requete_sql import executer_requete

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

if len(sys.argv) > 1:
    FICHIER_DATASET = Path(sys.argv[1])
    if not FICHIER_DATASET.is_absolute():
        FICHIER_DATASET = BASE_DIR / FICHIER_DATASET
else:
    FICHIER_DATASET = BASE_DIR / "data" / "dpe_villeurbanne_nettoye.csv"

FICHIER_DATASET = FICHIER_DATASET.resolve()

mcp = FastMCP("DPE Intelligent Analyst")

# --------------------------------------------------
# CONVERSION DES RESULTATS
# --------------------------------------------------

def convertir_resultat(resultat):
    if isinstance(resultat, pd.DataFrame):
        return resultat.to_json(
            orient="records",
            force_ascii=False,
            date_format="iso"
        )

    if isinstance(resultat, pd.Series):
        return resultat.to_json(force_ascii=False)

    if isinstance(resultat, (dict, list, tuple)):
        return json.dumps(resultat, ensure_ascii=False, default=str)

    return str(resultat)

# --------------------------------------------------
# DIAGNOSTIC
# --------------------------------------------------

@mcp.tool()
def diagnostic_dataset() -> str:
    """Analyse la structure et la qualité du dataset."""
    return convertir_resultat(
        obtenir_diagnostic(str(FICHIER_DATASET))
    )

# --------------------------------------------------
# STATISTIQUES
# --------------------------------------------------

@mcp.tool()
def obtenir_statistiques() -> str:
    """Calcule les statistiques descriptives."""
    return convertir_resultat(
        fonction_statistiques(str(FICHIER_DATASET))
    )

# --------------------------------------------------
# DISTRIBUTIONS
# --------------------------------------------------

@mcp.tool()
def obtenir_distributions(colonne: str, limite: int = 20) -> str:
    """Calcule la distribution des valeurs d'une colonne."""
    return convertir_resultat(
        fonction_distributions(
            str(FICHIER_DATASET),
            colonne,
            limite
        )
    )

# --------------------------------------------------
# REPARTITION DPE
# --------------------------------------------------

@mcp.tool()
def obtenir_repartition_dpe() -> str:
    """Calcule la répartition des logements par classe DPE."""
    return convertir_resultat(
        fonction_repartition_dpe(str(FICHIER_DATASET))
    )

# --------------------------------------------------
# CONSOMMATION PAR CLASSE
# --------------------------------------------------

@mcp.tool()
def obtenir_consommation_par_classe() -> str:
    """Calcule la consommation moyenne par classe DPE."""
    return convertir_resultat(
        fonction_consommation(str(FICHIER_DATASET))
    )

# --------------------------------------------------
# CORRELATIONS
# --------------------------------------------------

@mcp.tool()
def obtenir_correlations() -> str:
    """Calcule les corrélations entre les variables numériques."""
    return convertir_resultat(
        fonction_correlations(str(FICHIER_DATASET))
    )

# --------------------------------------------------
# LOGEMENTS PAR PERIODE
# --------------------------------------------------

@mcp.tool()
def obtenir_logements_par_periode() -> str:
    """Calcule le nombre de logements par période de construction."""
    return convertir_resultat(
        fonction_periodes(str(FICHIER_DATASET))
    )

# --------------------------------------------------
# NETTOYAGE
# --------------------------------------------------

@mcp.tool()
def nettoyer_dataset_mcp() -> str:
    """Nettoie le dataset et sauvegarde une nouvelle copie."""
    global FICHIER_DATASET

    df = charger_donnees(str(FICHIER_DATASET))
    df_nettoye = nettoyer_donnees(df)

    fichier_nettoye = FICHIER_DATASET.with_name(
        FICHIER_DATASET.stem + "_nettoye_agent.csv"
    )

    df_nettoye.to_csv(
        fichier_nettoye,
        index=False,
        encoding="utf-8-sig"
    )

    FICHIER_DATASET = fichier_nettoye.resolve()

    resultat = {
        "message": "Nettoyage terminé avec succès.",
        "fichier_source": str(FICHIER_DATASET),
        "fichier_nettoye": str(fichier_nettoye.resolve()),
        "nombre_lignes": len(df_nettoye),
        "nombre_colonnes": len(df_nettoye.columns),
        "doublons_restants": int(df_nettoye.duplicated().sum())
    }

    return convertir_resultat(resultat)

# --------------------------------------------------
# REQUETES SQL
# --------------------------------------------------

@mcp.tool()
def executer_requete_sql(requete: str) -> str:
    """Exécute une requête SQL SELECT ou WITH sur le dataset."""
    requete_verification = requete.strip().lower()

    if not (
        requete_verification.startswith("select")
        or requete_verification.startswith("with")
    ):
        return "Erreur SQL : seules les requêtes SELECT et WITH sont autorisées."

    try:
        resultat = executer_requete(
            requete,
            fichier=str(FICHIER_DATASET)
        )
        return convertir_resultat(resultat)

    except Exception as erreur:
        return f"Erreur SQL : {erreur}"

# --------------------------------------------------
# DEMARRAGE DU SERVEUR MCP
# --------------------------------------------------

if __name__ == "__main__":
    mcp.run()
