
import asyncio
import json
import time
import unicodedata
from pathlib import Path

import pandas as pd

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from ollama import AsyncClient

from agent.agent import (
    BASE_DIR,
    SERVEUR_MCP,
    convertir_outils_mcp,
    planifier_outils_avec_ia,
    filtrer_arguments,
    appeler_outil,
    interpreter_resultats,
    executer_sql_avec_correction
)


# ============================================================
# 1. NORMALISATION DES QUESTIONS
# ============================================================

def normaliser_texte(texte):
    texte = str(texte).lower().strip()

    texte = unicodedata.normalize("NFD", texte)

    texte = "".join(
        caractere
        for caractere in texte
        if unicodedata.category(caractere) != "Mn"
    )

    return texte


def detecter_analyse_complete(question):
    question = normaliser_texte(question)

    expressions = [
        "analyse complete",
        "analyse globale",
        "rapport global",
        "rapport complet",
        "analyse generale",
        "analyse complete du dataset",
        "rapport complet du dataset"
    ]

    return any(expression in question for expression in expressions)


def detecter_outil_cible(question):
    """
    Identifie les questions DPE précises afin d'éviter
    l'exécution inutile de plusieurs outils.
    """

    question = normaliser_texte(question)

    # Consommation énergétique par classe
    expressions_consommation = [
        "consommation par classe",
        "consommation energetique par classe",
        "consommation moyenne par classe",
        "consommation de chaque classe",
        "consommation energetique moyenne",
        "consommation moyenne pour chaque classe"
    ]

    if any(
        expression in question
        for expression in expressions_consommation
    ):
        return "obtenir_consommation_par_classe"

    # Répartition des classes DPE
    expressions_repartition = [
        "repartition des classes",
        "repartition dpe",
        "repartition energetique",
        "classe la plus representee",
        "classe dpe la plus representee",
        "classe la plus frequente",
        "nombre de logements par classe",
        "distribution des classes"
    ]

    if any(
        expression in question
        for expression in expressions_repartition
    ):
        return "obtenir_repartition_dpe"

    # Diagnostic du dataset
    expressions_diagnostic = [
        "diagnostic du dataset",
        "diagnostic dataset",
        "valeurs manquantes",
        "valeurs negatives",
        "doublons",
        "nombre de colonnes",
        "qualite du dataset"
    ]

    if any(
        expression in question
        for expression in expressions_diagnostic
    ):
        return "diagnostic_dataset"

    # Corrélations
    expressions_correlations = [
        "correlation",
        "correlations",
        "variables correlees",
        "relations entre les variables"
    ]

    if any(
        expression in question
        for expression in expressions_correlations
    ):
        return "obtenir_correlations"

    # Périodes de construction
    expressions_periodes = [
        "periode de construction",
        "periodes de construction",
        "logements par periode",
        "annee de construction"
    ]

    if any(
        expression in question
        for expression in expressions_periodes
    ):
        return "obtenir_logements_par_periode"

    return None


# ============================================================
# 2. LECTURE DES RESULTATS JSON
# ============================================================

def lire_json(resultat):
    try:
        if isinstance(resultat, str):
            return json.loads(resultat)

        return resultat

    except (ValueError, TypeError):
        return resultat


# ============================================================
# 3. FORMATAGE DES PERIODES
# ============================================================

def formater_periodes(resultat_brut):

    try:
        donnees = lire_json(resultat_brut)

        if not donnees:
            return "Aucune période de construction trouvée."

        lignes = [
            "Analyse des périodes de construction :\n"
        ]

        for element in donnees:
            lignes.append(
                f"- {element['periode_construction']} : "
                f"{element['nombre_logements']} logements"
            )

        return "\n".join(lignes)

    except (ValueError, TypeError, KeyError):
        return None


# ============================================================
# 4. FORMATAGE DE LA REPARTITION DPE
# ============================================================

def formater_repartition_dpe(resultat_brut):

    try:
        donnees = lire_json(resultat_brut)

        if not donnees:
            return "Aucune classe DPE trouvée."

        donnees_par_classe = {
            element["classe_dpe"]: int(element["nombre_logements"])
            for element in donnees
        }

        total = sum(donnees_par_classe.values())

        lignes = [
            "Répartition des logements par classe DPE :\n"
        ]

        for classe in "ABCDEFG":

            nombre = donnees_par_classe.get(classe, 0)

            pourcentage = (
                nombre / total * 100 if total else 0
            )

            lignes.append(
                f"- Classe {classe} : {nombre} logements "
                f"({pourcentage:.1f} %)"
            )

        if total:

            maximum = max(
                donnees_par_classe,
                key=donnees_par_classe.get
            )

            minimum = min(
                donnees_par_classe,
                key=donnees_par_classe.get
            )

            lignes.append(
                f"\nTotal : {total} logements"
            )

            lignes.append(
                f"Classe la plus représentée : {maximum}"
            )

            lignes.append(
                f"Classe la moins représentée : {minimum}"
            )

        return "\n".join(lignes)

    except (ValueError, TypeError, KeyError):
        return None


# ============================================================
# 5. FORMATAGE DE LA CONSOMMATION PAR CLASSE
# ============================================================

def formater_consommation_dpe(resultat_brut):

    try:
        donnees = lire_json(resultat_brut)

        if not donnees:
            return "Aucune donnée de consommation disponible."

        donnees_par_classe = {
            element["etiquette_dpe"]: element
            for element in donnees
        }

        lignes = [
            "Consommation énergétique moyenne par classe :\n"
        ]

        for classe in "ABCDEFG":

            element = donnees_par_classe.get(classe)

            if element:

                lignes.append(
                    f"- Classe {classe} : "
                    f"{float(element['mean']):.2f} kWh/m²/an "
                    f"({int(element['count'])} logements)"
                )

        return "\n".join(lignes)

    except (ValueError, TypeError, KeyError):
        return None


# ============================================================
# 6. FORMATAGE DES STATISTIQUES
# ============================================================

def formater_statistiques(resultat_brut):

    try:
        donnees = lire_json(resultat_brut)

        statistiques = {
            element["index"]: element
            for element in donnees
        }

        moyenne = statistiques["mean"]
        mediane = statistiques["50%"]

        nombre = int(
            statistiques["count"]["surface_habitable_logement"]
        )

        lignes = [
            "ANALYSE STATISTIQUE DU DATASET\n",
            f"Nombre de logements : {nombre}",
            "\nSurface habitable :",
            f"- Moyenne : {moyenne['surface_habitable_logement']:.2f} m²",
            f"- Médiane : {mediane['surface_habitable_logement']:.2f} m²",
            "\nConsommation énergétique :",
            f"- Moyenne : {moyenne['conso_5_usages_par_m2_ep']:.2f} kWh/m²/an",
            f"- Médiane : {mediane['conso_5_usages_par_m2_ep']:.2f} kWh/m²/an",
            "\nÉmissions de GES :",
            f"- Moyenne : {moyenne['emission_ges_5_usages']:.2f}",
            "\nCoût énergétique :",
            f"- Moyenne : {moyenne['cout_total_5_usages']:.2f} €/an"
        ]

        return "\n".join(lignes)

    except (ValueError, TypeError, KeyError):
        return None


# ============================================================
# 7. FORMATAGE DU DIAGNOSTIC
# ============================================================

def formater_diagnostic(resultat_brut):

    try:
        donnees = lire_json(resultat_brut)

        nombre_doublons = donnees.get(
            "nombre_doublons",
            donnees.get("doublons", "Non disponible")
        )

        lignes = [
            "DIAGNOSTIC DU DATASET\n",
            f"- Nombre de lignes : {donnees['nombre_lignes']}",
            f"- Nombre de colonnes : {donnees['nombre_colonnes']}",
            f"- Nombre de doublons : {nombre_doublons}"
        ]

        manquantes = donnees.get("valeurs_manquantes", {})

        lignes.append("\nValeurs manquantes :")

        if manquantes:

            for colonne, nombre in manquantes.items():
                lignes.append(
                    f"- {colonne} : {nombre}"
                )

        else:
            lignes.append("- Aucune")

        negatives = donnees.get("valeurs_negatives", {})

        lignes.append("\nValeurs négatives :")

        if negatives:

            for colonne, nombre in negatives.items():
                lignes.append(
                    f"- {colonne} : {nombre}"
                )

        else:
            lignes.append("- Aucune")

        return "\n".join(lignes)

    except (ValueError, TypeError, KeyError, AttributeError):
        return None


# ============================================================
# 8. FORMATAGE DES CORRELATIONS
# ============================================================

def formater_correlations(resultat_brut):

    try:
        donnees = lire_json(resultat_brut)

        if not donnees:
            return "Aucune corrélation disponible."

        lignes = [
            "ANALYSE DES CORRÉLATIONS\n"
        ]

        for element in donnees:

            correlation = float(element["correlation"])

            if pd.isna(correlation):
                continue

            if abs(correlation) >= 0.7:
                force = "forte"

            elif abs(correlation) >= 0.4:
                force = "modérée"

            else:
                force = "faible"

            sens = (
                "positive" if correlation > 0
                else "négative" if correlation < 0
                else "nulle"
            )

            lignes.append(
                f"- {element['variable_1']} / "
                f"{element['variable_2']} : "
                f"{correlation:+.2f} ({force} {sens})"
            )

        lignes.append(
            "\nAttention : une corrélation ne démontre pas "
            "une relation de causalité."
        )

        return "\n".join(lignes)

    except (ValueError, TypeError, KeyError):
        return None


# ============================================================
# 9. RAPPORT GLOBAL DPE
# ============================================================

def formater_analyse_complete(resultats):

    resultats_par_outil = {
        element["outil"]: element["resultat"]
        for element in resultats
    }

    formateurs = [
        ("diagnostic_dataset", formater_diagnostic),
        ("obtenir_statistiques", formater_statistiques),
        ("obtenir_repartition_dpe", formater_repartition_dpe),
        ("obtenir_consommation_par_classe", formater_consommation_dpe),
        ("obtenir_correlations", formater_correlations)
    ]

    sections = []

    for nom_outil, formateur in formateurs:

        if nom_outil not in resultats_par_outil:
            continue

        try:
            contenu = formateur(
                resultats_par_outil[nom_outil]
            )

            if contenu:
                sections.append(contenu)

        except Exception as erreur:

            sections.append(
                f"Erreur lors du formatage de {nom_outil} : {erreur}"
            )

    if not sections:
        return None

    conclusion = """
CONCLUSION

L'analyse permet d'identifier les caractéristiques générales
des logements, leur répartition énergétique et les différences
de consommation entre les classes DPE.

Les corrélations mettent en évidence certaines associations
entre les variables, sans démontrer de relation de causalité.
"""

    return (
        "RAPPORT GLOBAL DU DATASET DPE\n\n"
        + "\n\n".join(sections)
        + "\n\n"
        + conclusion
    )


# ============================================================
# 10. VERIFICATION DU TYPE DE DATASET
# ============================================================

def verifier_dataset_dpe(fichier):

    try:
        colonnes = pd.read_csv(
            fichier,
            nrows=0
        ).columns

        return "etiquette_dpe" in colonnes

    except Exception:
        return False


# ============================================================
# 11. TRAITEMENT PRINCIPAL
# ============================================================

async def traiter_question_detaillee_async(question, fichier=None):

    debut_total = time.perf_counter()

    details = {
        "plan": [],
        "operations": [],
        "requete_sql": None,
        "resultats": [],
        "reponse": "",
        "duree": 0,
        "erreur": None
    }

    if not SERVEUR_MCP.exists():

        details["erreur"] = "Serveur MCP introuvable."
        details["reponse"] = details["erreur"]

        return details

    if fichier is None:

        fichier = (
            BASE_DIR
            / "data"
            / "dpe_villeurbanne_nettoye.csv"
        )

    else:

        fichier = Path(fichier)

        if not fichier.is_absolute():
            fichier = BASE_DIR / fichier

    fichier = fichier.resolve()

    if not fichier.exists():

        details["erreur"] = f"Dataset introuvable : {fichier}"
        details["reponse"] = details["erreur"]

        return details

    dataset_dpe = verifier_dataset_dpe(fichier)

    transport = StdioTransport(
        command="python",
        args=[
            str(SERVEUR_MCP),
            str(fichier)
        ],
        cwd=str(BASE_DIR)
    )

    client_ollama = AsyncClient()

    try:

        async with Client(transport) as client_mcp:

            outils_mcp = await client_mcp.list_tools()

            outils_ollama, schemas_outils = convertir_outils_mcp(
                outils_mcp
            )

            noms_outils = {
                outil.name for outil in outils_mcp
            }

            # --------------------------------------------
            # PLANIFICATION
            # --------------------------------------------

            appels = await planifier_outils_avec_ia(
                client_ollama,
                question,
                outils_ollama,
                noms_outils
            )

            # --------------------------------------------
            # CORRECTION DU PLAN POUR LES QUESTIONS DPE
            # --------------------------------------------

            analyse_complete = detecter_analyse_complete(question)

            outil_cible = detecter_outil_cible(question)

            if (
                dataset_dpe
                and not analyse_complete
                and outil_cible
                and outil_cible in noms_outils
            ):

                appels = [
                    {
                        "name": outil_cible,
                        "arguments": {}
                    }
                ]

                print(
                    "\n[Agent] Question ciblée :",
                    outil_cible
                )

            details["plan"] = [
                appel["name"] for appel in appels
            ]

            print("\n[Agent] Dataset :", fichier.name)

            print(
                "[Agent] Plan d'exécution :",
                details["plan"]
            )

            if not appels:

                details["reponse"] = (
                    "Je n'ai pas identifié d'opération adaptée "
                    "à cette demande. Reformule ta question en "
                    "précisant la variable ou l'analyse souhaitée."
                )

                return details

            # --------------------------------------------
            # EXECUTION DES OUTILS
            # --------------------------------------------

            for appel in appels:

                nom_outil = appel["name"]

                operation = {
                    "nom": nom_outil,
                    "statut": "En cours",
                    "duree": None
                }

                details["operations"].append(operation)

                print(
                    f"\n[Agent] Exécution de {nom_outil}"
                )

                arguments = filtrer_arguments(
                    nom_outil,
                    appel.get("arguments", {}),
                    schemas_outils
                )

                debut = time.perf_counter()

                if nom_outil == "executer_requete_sql":

                    resultat_sql = await executer_sql_avec_correction(
                        client_ollama,
                        client_mcp,
                        question,
                        nombre_tentatives=3,
                        requete_initiale=arguments.get("requete")
                    )

                    sortie = resultat_sql["resultat"]

                    details["requete_sql"] = resultat_sql.get(
                        "requete"
                    )

                    if resultat_sql["statut"] == "échec":

                        operation["statut"] = "Échec"

                        details["erreur"] = str(sortie)

                        details["reponse"] = (
                            "La requête SQL a échoué après "
                            f"{resultat_sql['tentatives']} tentatives.\n"
                            f"{sortie}"
                        )

                        operation["duree"] = round(
                            time.perf_counter() - debut,
                            2
                        )

                        return details

                else:

                    sortie = await appeler_outil(
                        client_mcp,
                        nom_outil,
                        arguments
                    )

                    if isinstance(sortie, str) and sortie.startswith((
                        "Erreur de l'outil :",
                        "Erreur lors de l'exécution :"
                    )):

                        operation["statut"] = "Échec"

                        details["erreur"] = sortie

                        details["reponse"] = (
                            f"L'opération {nom_outil} a échoué.\n"
                            f"{sortie}"
                        )

                        operation["duree"] = round(
                            time.perf_counter() - debut,
                            2
                        )

                        return details

                operation["duree"] = round(
                    time.perf_counter() - debut,
                    2
                )

                operation["statut"] = "Réussi"

                print("[Agent] Résultat :", sortie)

                print(
                    f"[Agent] Durée : {operation['duree']} secondes"
                )

                details["resultats"].append({
                    "outil": nom_outil,
                    "resultat": sortie
                })

            # --------------------------------------------
            # FORMATAGE DE LA REPONSE
            # --------------------------------------------

            if dataset_dpe:

                if analyse_complete:

                    resultat_direct = formater_analyse_complete(
                        details["resultats"]
                    )

                    if resultat_direct:
                        details["reponse"] = resultat_direct

                else:

                    formateurs = {
                        "obtenir_statistiques": formater_statistiques,
                        "obtenir_repartition_dpe": formater_repartition_dpe,
                        "obtenir_consommation_par_classe": formater_consommation_dpe,
                        "obtenir_logements_par_periode": formater_periodes,
                        "diagnostic_dataset": formater_diagnostic,
                        "obtenir_correlations": formater_correlations
                    }

                    sections = []

                    for element in details["resultats"]:

                        nom = element["outil"]
                        brut = element["resultat"]

                        if nom in formateurs:

                            resultat_direct = formateurs[nom](brut)

                            if resultat_direct:
                                sections.append(resultat_direct)

                    if sections:

                        details["reponse"] = "\n\n".join(
                            sections
                        )

            # --------------------------------------------
            # POUR IRIS ET LES AUTRES DATASETS
            # --------------------------------------------

            if not details["reponse"]:

                details["reponse"] = await interpreter_resultats(
                    client_ollama,
                    question,
                    details["resultats"]
                )

    except Exception as erreur:

        print("[Erreur Agent]", erreur)

        details["erreur"] = str(erreur)

        details["reponse"] = (
            f"Erreur de traitement : {erreur}"
        )

    finally:

        details["duree"] = round(
            time.perf_counter() - debut_total,
            2
        )

        print(
            f"\n[TEMPS TOTAL] {details['duree']} secondes"
        )

    return details


# ============================================================
# 12. FONCTIONS COMPATIBLES AVEC L'ANCIEN CODE
# ============================================================

async def traiter_question_async(question, fichier=None):

    details = await traiter_question_detaillee_async(
        question,
        fichier
    )

    return details["reponse"]


def traiter_question_detaillee(question, fichier=None):

    return asyncio.run(
        traiter_question_detaillee_async(
            question,
            fichier
        )
    )


def traiter_question(question, fichier=None):

    return asyncio.run(
        traiter_question_async(
            question,
            fichier
        )
    )
