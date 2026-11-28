"""Récupération des sources de veille, mises dans un format commun."""
import feedparser
import httpx

CERTFR_URL = "https://cert.cyber.gouv.fr/feed/"
KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
HEADERS = {"User-Agent": "VeilleSec-bot/0.1 (projet perso de veille)"}


def recuperer_certfr(client):
    """Publications du CERT-FR (avis, alertes...)."""
    r = client.get(CERTFR_URL)
    r.raise_for_status()
    feed = feedparser.parse(r.content)
    elements = []
    for entry in feed.entries:
        lien = entry.get("link", "")
        # ex. https://www.cert.cyber.gouv.fr/avis/CERTFR-2026-AVI-1598/
        #  -> type "avis", identifiant "CERTFR-2026-AVI-1598"
        morceaux = lien.rstrip("/").split("/")
        elements.append({
            "source": "certfr",
            "id": morceaux[-1],
            "type": morceaux[-2] if len(morceaux) >= 2 else "?",
            "titre": entry.get("title", "?"),
            "lien": lien,
            "date": entry.get("published", ""),
        })
    return elements


def recuperer_kev(client):
    """Failles activement exploitées (catalogue KEV de la CISA)."""
    r = client.get(KEV_URL)
    r.raise_for_status()
    data = r.json()
    elements = []
    for v in data["vulnerabilities"]:
        elements.append({
            "source": "kev",
            "id": v["cveID"],
            "type": "kev",
            "titre": v["vulnerabilityName"],
            "lien": f"https://nvd.nist.gov/vuln/detail/{v['cveID']}",
            "date": v["dateAdded"],
            "ransomware": v["knownRansomwareCampaignUse"] == "Known",
            "description": v["shortDescription"],
        })
    return elements


def recuperer_tout():
    """Interroge toutes les sources et renvoie {nom_source: [éléments]}."""
    with httpx.Client(headers=HEADERS, timeout=20, follow_redirects=True) as client:
        return {
            "certfr": recuperer_certfr(client),
            "kev": recuperer_kev(client),
        }