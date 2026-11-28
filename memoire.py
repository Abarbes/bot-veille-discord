"""Mémoire du bot : retient dans une petite base SQLite ce qui a déjà été vu."""
import sqlite3
from datetime import datetime, timezone

FICHIER = "veille.db"


def connexion():
    """Ouvre la base (la crée au besoin) et prépare la table."""
    con = sqlite3.connect(FICHIER)
    con.execute("""
        CREATE TABLE IF NOT EXISTS vus (
            source  TEXT NOT NULL,
            id      TEXT NOT NULL,
            titre   TEXT,
            vu_le   TEXT NOT NULL,
            PRIMARY KEY (source, id)
        )
    """)
    return con


def source_connue(con, source):
    """Vrai si on a déjà mémorisé au moins un élément de cette source."""
    ligne = con.execute("SELECT 1 FROM vus WHERE source = ? LIMIT 1", (source,)).fetchone()
    return ligne is not None


def filtrer_nouveaux(con, elements):
    """Garde seulement les éléments jamais vus."""
    nouveaux = []
    for e in elements:
        ligne = con.execute(
            "SELECT 1 FROM vus WHERE source = ? AND id = ?", (e["source"], e["id"])
        ).fetchone()
        if ligne is None:
            nouveaux.append(e)
    return nouveaux


def marquer_vus(con, elements):
    """Enregistre les éléments comme vus (date en UTC)."""
    maintenant = datetime.now(timezone.utc).isoformat(timespec="seconds")
    con.executemany(
        "INSERT OR IGNORE INTO vus (source, id, titre, vu_le) VALUES (?, ?, ?, ?)",
        [(e["source"], e["id"], e["titre"], maintenant) for e in elements],
    )
    con.commit()


# Petit test quand on lance directement : python memoire.py
if __name__ == "__main__":
    from sources import recuperer_tout

    con = connexion()
    for source, elements in recuperer_tout().items():
        if not source_connue(con, source):
            # Tout premier passage : on mémorise l'existant sans rien poster
            marquer_vus(con, elements)
            print(f"[{source}] Premier passage : {len(elements)} éléments mémorisés, rien à poster.")
            continue
        nouveaux = filtrer_nouveaux(con, elements)
        print(f"[{source}] {len(elements)} éléments lus, {len(nouveaux)} nouveauté(s).")
        for e in nouveaux:
            print(f"   NOUVEAU : {e['id']} | {e['titre']}")
        marquer_vus(con, nouveaux)
    con.close()