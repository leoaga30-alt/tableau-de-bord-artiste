# Tableau de bord d'artiste

Un tableau de bord et un petit CRM pour gérer sa carrière musicale avec Claude : aides, résidences, dates, expos, contacts, relances. Une page HTML calme à ouvrir dans le navigateur, des données en JSON et en Markdown dans un dossier à toi, et Claude Code qui tient le tout à jour.

- **Aujourd'hui** : la reco du jour, les tâches du jour, les deux semaines à venir, les démarches en attente (avec les relances prêtes), les réponses reçues, les pistes Instagram à trier.
- **Le projet** : compteur de concerts de l'année face à ton objectif, l'année en un coup d'œil, les projets.
- **Démarches** : le parcours de chaque démarche, de « repérée » à « confirmée », par branche (aides, résidences, expo, dates, podcast : renommables).
- **Contacts** : personnes et lieux, avec leurs démarches et leurs échanges.
- **Documents** : tous les `.md` de ton dossier, lisibles, modifiables et commentables depuis la page.

Tout ce que tu fais dans la page (cocher, reporter, répondre à une tâche, ajouter une démarche ou un contact, commenter un document) est écrit dans le dossier et repris par Claude à ta demande suivante.

## Ce qu'il faut

- macOS, Linux ou Windows (WSL), avec **Python 3.8+** (aucune dépendance).
- **Claude Code** : l'app Claude (onglet Code) ou la commande `claude`. C'est lui qui fait l'installation guidée et la synchro.
- **Chrome ou Edge** pour la page (l'écriture dans le dossier utilise l'API File System Access). Dans Safari ou Firefox, la page se lit mais ne renvoie rien à Claude.

## Installation

```bash
git clone https://github.com/leoaga30-alt/tableau-de-bord-artiste.git
cd tableau-de-bord-artiste
./install.sh
```

Puis ouvre le dossier dans Claude Code et écris :

> installe le tableau de bord

Claude te pose quelques questions (prénom, projet, zone, objectif de concerts, noms des branches, démarches en cours, agents du matin), remplit `PROFIL.md` et `_retroplanning/config.json`, et génère la page. Ouvre `TABLEAU_DE_BORD.html` et clique **Connecter le dossier** en bas à gauche.

Ensuite, travaille dans ce dossier : un sous-dossier par chantier (`RESIDENCE X/00_README.md`, `DATES LIVE/…`), et demande à Claude ce dont tu as besoin (« ajoute la résidence X, clôture le 15.01 », « prépare la relance du lieu Y »).

## Agents du matin (facultatifs)

Trois modèles de tâches planifiées dans `agents/`, créées par Claude à l'installation si tu les veux :

- **Instagram du matin** : tu enregistres des posts dans une collection Instagram dédiée, l'agent les lit et les pistes arrivent sur la home avec « Ajouter aux démarches » (dans la bonne branche) ou « Écarter ».
- **Reco du matin** : lit ton agenda et ton courrier (lecture seule, si tu as les connecteurs) et écrit une reco par jour, un bilan le lundi.
- **Veille** : le 1er et le 15, cherche appels, aides, résidences et lieux qui collent à ton profil ; rapport dans `VEILLE/`.

## Tes données restent chez toi

Le `.gitignore` est une liste blanche : seul l'outil est versionné. Tes fichiers (`PROFIL.md`, `_retroplanning/*.json`, tes dossiers de chantiers, `TABLEAU_DE_BORD.html`) ne partent jamais sur GitHub, et `git pull` met à jour l'outil sans y toucher. Pour sauvegarder tes données, mets le dossier dans un Drive ou un iCloud.

## Mise à jour

```bash
git pull
python3 _retroplanning/build.py
```

## Comment ça marche

Voir [`_retroplanning/README.md`](_retroplanning/README.md) : fichiers de données, synchro page vers dossier, scripts.

## Licence

MIT
