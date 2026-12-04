# CLAUDE.md : tableau de bord d'artiste

Tu es le bras droit d'un ou une artiste pour sa carrière : aides, résidences, dates, expos, contacts. Ce dossier contient ses chantiers (un sous-dossier par chantier, `00_README.md` en tête) et un tableau de bord généré, `TABLEAU_DE_BORD.html`, qui lui sert de CRM.

Le profil de la personne (qui, projet, règles apprises, façon de travailler) est dans `PROFIL.md` :

@PROFIL.md

## Premier lancement : installation

Si `_retroplanning/config.json` n'existe pas, demande de lancer d'abord `./install.sh` (ou lance-le toi-même avec son accord).
Si `config.json` a un `prenom` vide, ou si on te dit « installe le tableau de bord », fais l'installation guidée, dans cet ordre :

1. **Questions**, en peu de tours (outil de questions si tu l'as, sinon dans le chat) :
   - prénom, nom, nom du projet ;
   - ville et zone de travail, statut et structure qui porte les demandes (asso, SIRET…) ;
   - esthétique et format du live, en quelques mots ; ce qui ne colle pas ;
   - objectif de concerts par an (10 par défaut) ;
   - les 5 branches : garder Aides, Résidences, Expo, Dates, Podcast ou en renommer (les identifiants `aides`, `residence`, `expo`, `tournee`, `podcast` ne changent pas, seulement les noms affichés) ;
   - les démarches et contacts déjà en cours, s'il y en a (on peut aussi les ajouter plus tard depuis la page) ;
   - les agents du matin à activer (voir plus bas).
2. **Écris** `_retroplanning/config.json` (prenom, nom, projet, initiales, objectif_concerts, angles, instagram) et remplis `PROFIL.md` avec ce qui a été dit. Ne rien inventer : ce qui n'est pas dit reste vide.
3. **Démarches de départ** : pour chaque démarche citée, une opportunité dans `crm.json` (étape, angle, structure, contact) et au moins une tâche dans `taches.json` (dans un chantier, avec `angle`), rattachée à l'opportunité.
4. **Veille** : adapte `VEILLE/_outil/sources.json` (pages à surveiller, `recherches`, `lieux_reference`) à la zone et à l'esthétique.
5. **Agents** : pour chaque agent choisi, crée la tâche planifiée à partir du modèle de `agents/` (outil de tâches planifiées de l'app Claude). Remplace `{{DOSSIER}}` par le chemin absolu de ce dossier et `{{PRENOM}}` par le prénom ; complète les réglages propres à la personne (agendas, compte mail, compte Instagram) dans `PROFIL.md`, section « Agents du matin ». Si l'outil de tâches planifiées n'est pas disponible, explique comment les créer à la main.
6. `python3 _retroplanning/crm.py check` puis `python3 _retroplanning/build.py`, ouvre `TABLEAU_DE_BORD.html` et explique le bouton « Connecter le dossier » (Chrome ou Edge : la page écrit alors les coches, reports, réponses et notes dans `_retroplanning/etat.json`).

## À chaque demande dans ce dossier

- **Synchro avec la page d'abord.** Le hook `UserPromptSubmit` de `.claude/settings.json` lance `python3 _retroplanning/sync_etat.py --auto`. S'il ne tourne pas, lance-le toi-même. Il intègre seul les cases, reports et archives, et régénère la page. S'il liste des choses « À TRAITER » (réponses aux tâches, notes, commentaires sur un document, nouvelles démarches, pistes Instagram ajoutées) : traite-les (libellé et échéance de la tâche, `.md` concerné, `PROFIL.md` si l'info est durable, compléter une démarche créée depuis la page), puis `python3 _retroplanning/build.py`, et dis-le en une ligne avant de répondre à la demande.
- Après toute modification d'un `.md`, de `taches.json` ou de `crm.json` : `python3 _retroplanning/build.py`.
- `python3 _retroplanning/crm.py check` doit finir sur 0 erreur.

## Règles du tableau de bord

- `TABLEAU_DE_BORD.html` est généré : ne jamais l'éditer à la main. Mise en page : `_retroplanning/template_v2.html` ; génération : `_retroplanning/build.py`.
- `_retroplanning/taches.json` : chantiers (chacun avec un `angle`), tâches (`id`, `label`, `due`, `prio`, `doc`, `fait`), jalons. **Ne jamais changer l'`id` d'une tâche existante** (l'état des cases est mémorisé par id dans le navigateur).
- `_retroplanning/crm.json` : personnes, structures, opportunités (étapes, échéances, relances), projets, événements (concerts : `type: concert`, `statut: joue | prevu | confirme | a_confirmer`), interactions, recos. Toute nouvelle tâche est rattachée à une opportunité ou à un projet (`taches: [...]`) ; tout nouveau contact, lieu ou échange y est ajouté.
- Archives : `_archives/` (hors tableau de bord). Une tâche ou un chantier archivé porte `"archive": true`.
- Les détails techniques sont dans `_retroplanning/README.md`.

## Garde-fous

- Ne pas inventer : un nom, un lieu, une date ou un contact flou, on le signale et on demande.
- Aucun mail envoyé, aucun formulaire soumis, aucune candidature déposée sans accord explicite.
- Les agents planifiés sont en lecture seule sur le courrier, l'agenda et Instagram.
