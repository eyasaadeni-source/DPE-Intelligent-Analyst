
import duckdb
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

FICHIER_PAR_DEFAUT = (
    BASE_DIR / "data" / "dpe_villeurbanne_nettoye.csv"
)


def executer_requete(requete, fichier=None):
    """
    Exécute une requête SQL en lecture seule
    sur le dataset sélectionné.
    """

    fichier = Path(fichier) if fichier else FICHIER_PAR_DEFAUT

    if not fichier.is_absolute():
        fichier = BASE_DIR / fichier

    if not fichier.exists():
        raise FileNotFoundError(
            f"Le fichier dataset est introuvable : {fichier}"
        )

    connexion = duckdb.connect(database=":memory:")

    try:
        chemin = fichier.resolve().as_posix().replace("'", "''")

        connexion.execute(
            f"""
            CREATE VIEW logements AS
            SELECT *
            FROM read_csv_auto('{chemin}')
            """
        )

        resultat = connexion.execute(requete).df()
        return resultat

    finally:
        connexion.close()


def tester_duckdb():
    """Teste le SQL sur le dataset DPE par défaut."""

    requete = """
        SELECT COUNT(*) AS total_logements
        FROM logements
    """

    resultat = executer_requete(requete)

    print(resultat.to_string(index=False))


if __name__ == "__main__":
    tester_duckdb()
