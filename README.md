# VeilleSec — Bot Discord de veille cybersécurité

Projet personnel réalisé pour automatiser ma veille en cybersécurité : un bot Discord qui surveille les publications officielles du CERT-FR et le catalogue des failles activement exploitées de la CISA, et qui poste chaque nouveauté dans un salon dédié.

![](captures/02_affichage_vulnerabilites.png)

## En bref

Faire de la veille à la main prend du temps, et on finit toujours par rater une publication importante. J'ai donc écrit en Python un bot qui le fait pour moi. Toutes les 30 minutes, il interroge deux sources officielles, repère ce qui est nouveau et le poste dans Discord, avec une couleur selon la gravité. Il garde en mémoire tout ce qu'il a déjà vu, ce qui lui permet de rattraper ce qui est sorti pendant qu'il était arrêté.

J'ai choisi deux sources complémentaires :

- le **CERT-FR**, le centre gouvernemental français, qui publie des avis (vulnérabilités à corriger) et des alertes (failles graves, souvent déjà exploitées) ;
- le **catalogue KEV de la CISA**, qui ne liste que les failles réellement exploitées par des attaquants. Il ne dit pas « ce qui est nouveau » mais « ce qui est attaqué en ce moment », ce qui en fait un bon outil pour prioriser les correctifs.

## Technologies

- **Python 3.14** et **discord.py** — le bot et ses messages
- **SQLite** — la mémoire du bot
- **feedparser** et **httpx** — lecture du flux RSS du CERT-FR et du fichier JSON de la CISA

## Comment ça marche

```mermaid
flowchart TD
    A["CERT-FR<br/>flux RSS · 40 publications"] --> C
    B["CISA KEV<br/>fichier JSON · 1 805 failles"] --> C
    C["sources.py<br/>met chaque info au même format"] --> D
    D["bot.py · toutes les 30 min<br/>demande à memoire.py si l'info est connue"] --> E{"Déjà vue ?"}
    E -- oui --> F["Ignorée<br/>rien n'est posté"]
    E -- non --> G["Postée dans #veille<br/>puis mémorisée"]
```

Le code tient en trois fichiers, chacun avec un seul rôle : `sources.py` va chercher les informations et les met au même format, `memoire.py` se souvient de ce qui a déjà été vu, et `bot.py` orchestre le tout et parle à Discord. Au tout premier lancement, le bot mémorise l'existant sans rien poster, pour ne pas inonder le salon avec des centaines d'anciennes publications.

## La sécurité du bot lui-même

Un outil de sécurité doit d'abord être sûr. J'ai fait plusieurs choix dans ce sens :

- le **token** du bot, qui lui sert de mot de passe, n'est accessible que par moi ;
- le bot n'a que **trois permissions** (voir les salons, envoyer des messages, intégrer des liens), et non les droits d'administrateur : si son token fuitait, les dégâts seraient limités ;
- les données venant d'Internet sont traitées comme **non fiables** : les requêtes SQL sont paramétrées pour empêcher toute injection ;
- une information n'est mémorisée **qu'après** avoir été envoyée : si Discord ne répond pas, elle sera retentée au passage suivant au lieu d'être perdue.

## Ce que j'en retiens

Ce projet m'a fait passer du côté du code : appeler des sources externes, stocker des données, gérer les erreurs, et surtout réfléchir à la sécurité d'un outil que j'écris moi-même. J'ai aussi appris à lire les sources de veille avec du recul : une faille de 2023 peut apparaître dans le catalogue de la CISA en 2026, le jour où des attaquants commencent à l'exploiter.

Le bot a une limite que j'assume : il ne tourne que lorsque mon PC est allumé, et le flux du CERT-FR ne conserve que ses 40 dernières publications. Après une absence de plus d'une semaine environ, les plus anciennes seraient manquées.

## Pour la suite

Cette première version pose les bases ; je compte la faire évoluer en deux temps. D'abord, ajouter un modèle de langage local qui résumera chaque publication en quelques lignes en français, pour comprendre l'essentiel sans ouvrir chaque avis. Ensuite, relier le bot à mon [mini-SOC Wazuh](https://github.com/Abarbes/mini-soc-wazuh) : quand une nouvelle faille sera publiée, il vérifiera si elle touche l'une des machines que je supervise et me le signalera en priorité.
