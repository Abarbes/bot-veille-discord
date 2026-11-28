"""VeilleSec : bot Discord de veille sécurité (CERT-FR + CISA KEV)."""
import asyncio
import os

import discord
from discord import app_commands
from discord.ext import tasks
from dotenv import load_dotenv

import memoire
from sources import recuperer_tout

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

INTERVALLE_MINUTES = 30
MAX_MESSAGES_PAR_PASSAGE = 10  # évite d'inonder le salon après une longue absence

# Couleurs des messages selon la gravité
ROUGE = 0xE74C3C
ORANGE = 0xE67E22
JAUNE = 0xF1C40F
GRIS = 0x95A5A6

intents = discord.Intents.default()  # aucun accès privilégié (moindre privilège)
client = discord.Client(intents=intents)
arbre = app_commands.CommandTree(client)  # commandes "/" (aucune pour l'instant)
commandes_synchronisees = False


def fabriquer_embed(e):
    """Transforme une info (format commun) en message Discord mis en forme."""
    if e["source"] == "kev":
        couleur = ROUGE if e.get("ransomware") else ORANGE
        description = e["titre"]
        if e.get("description"):
            description += f"\n\n{e['description']}"
        embed = discord.Embed(
            title=f"🔥 Faille exploitée : {e['id']}",
            url=e["lien"],
            description=description[:4000],
            color=couleur,
        )
        embed.add_field(name="Ajoutée au KEV le", value=e["date"] or "?")
        if e.get("ransomware"):
            embed.add_field(name="Ransomware", value="⚠️ utilisée par des rançongiciels")
        embed.set_footer(text="Source : CISA KEV (failles activement exploitées)")
    else:
        if e["type"] == "alerte":
            couleur, icone = ROUGE, "🚨"
        elif e["type"] == "avis":
            couleur, icone = JAUNE, "📄"
        else:
            couleur, icone = GRIS, "📰"
        embed = discord.Embed(
            title=f"{icone} {e['titre']}"[:256],
            url=e["lien"],
            color=couleur,
        )
        embed.add_field(name="Référence", value=e["id"] or "?")
        embed.set_footer(text=f"Source : CERT-FR ({e['type']})")
    return embed


async def verifier_sources():
    """Interroge les sources, poste les nouveautés et les mémorise."""
    salon = client.get_channel(CHANNEL_ID)
    if salon is None:
        print("Salon introuvable : vérifie CHANNEL_ID.")
        return

    # recuperer_tout() attend le réseau : on le lance à part
    # pour que le bot reste réactif pendant ce temps
    try:
        toutes = await asyncio.to_thread(recuperer_tout)
    except Exception as err:
        print(f"Erreur pendant la récupération des sources : {err}")
        return

    con = memoire.connexion()
    try:
        for source, elements in toutes.items():
            if not memoire.source_connue(con, source):
                memoire.marquer_vus(con, elements)
                print(f"[{source}] Premier passage : {len(elements)} éléments mémorisés.")
                continue

            nouveaux = memoire.filtrer_nouveaux(con, elements)
            print(f"[{source}] {len(nouveaux)} nouveauté(s).")
            for e in nouveaux[:MAX_MESSAGES_PAR_PASSAGE]:
                await salon.send(embed=fabriquer_embed(e))
                # On mémorise APRÈS l'envoi : si l'envoi échoue, on réessaiera
                memoire.marquer_vus(con, [e])

            reste = len(nouveaux) - MAX_MESSAGES_PAR_PASSAGE
            if reste > 0:
                await salon.send(f"… et {reste} autre(s) nouveauté(s) ({source}), au prochain passage.")
    finally:
        con.close()


@tasks.loop(minutes=INTERVALLE_MINUTES)
async def boucle_veille():
    # Une erreur imprévue ne doit pas arrêter la boucle pour toujours
    try:
        await verifier_sources()
    except Exception as err:
        print(f"Erreur pendant la vérification : {err}")


@client.event
async def on_ready():
    global commandes_synchronisees
    print(f"Connecté en tant que {client.user}")

    # Envoie à Discord la liste des commandes du bot (vide) :
    if not commandes_synchronisees:
        salon = client.get_channel(CHANNEL_ID)
        if salon is not None:
            await arbre.sync(guild=salon.guild)
            commandes_synchronisees = True

    # on_ready peut se déclencher plusieurs fois (reconnexion) : on ne lance qu'une boucle
    if not boucle_veille.is_running():
        boucle_veille.start()  # 1er passage tout de suite, puis toutes les 30 min


client.run(TOKEN)