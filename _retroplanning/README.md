# Comment ça marche

## Fichiers

| Fichier | Rôle |
|---|---|
| `config.json` | prénom, projet, initiales, objectif de concerts, noms des branches, compte Instagram |
| `crm.json` | étapes, personnes, structures, démarches (`opportunites`), projets, événements, échanges, recos |
| `taches.json` | chantiers (avec `angle`) et tâches (`id`, `label`, `due`, `prio`, `doc`, `fait`, `court`) |
| `agenda.json` | 90 jours d'agenda relevés par la reco du matin |
| `insta.json` | posts Instagram lus (pistes, inspirations, codes vus, tri) |
| `etat.json` | écrit par la page : cases, reports, réponses, notes, archives, documents modifiés |
| `etat_integre.json` | ce que la synchro a déjà intégré |
| `modeles/` | versions vides copiées par `install.sh` |

Les `.md` de tout le dossier (hors `_retroplanning`, `_archives`, `agents`, `_outil`) sont lus et affichés dans « Documents ». Le dossier d'un `.md` donne sa couleur (branche du chantier qui le porte).

## Scripts

- `build.py` : régénère `TABLEAU_DE_BORD.html` (appelle `build_v2.py`, qui injecte les données dans `template_v2.html`).
- `sync_etat.py` : synchro page vers fichiers. `--auto` (lancé par le hook à chaque demande) intègre cases, reports et archives et liste ce que Claude doit traiter ; `--valider` range le reste ; sans option : résumé.
- `crm.py check` : cohérence `crm.json` et `taches.json` (0 erreur attendu) ; `crm.py resume` : vue d'ensemble.
- `reco.py` : outils de l'agent du matin (`contexte`, `ajouter`, `court`, `adresses`, `echange`, `agenda`).
- `insta.py` : outils de l'agent Instagram (`vus`, `ajouter`, `rapport`).

## Depuis la page

- Cocher, reporter, répondre à une tâche, archiver.
- **+ Démarche** et **+ Contact** : notes `new:opp:…` et `new:contact:…`, créées dans `crm.json` à la synchro.
- Documents : **Modifier** (le fichier est réécrit à la synchro, sauf conflit s'il a aussi changé sur le disque) et **Commenter** (Claude modifie le document ou ajoute une tâche en conséquence).
- Pistes Instagram sur la home : **Ajouter aux démarches** (branche choisie d'après la piste, modifiable) crée `new:opp:ig-<code>` ; **Écarter** crée `insta:<code>`. La synchro marque la piste `tri: ajoute | ecarte` dans `insta.json`.

L'écriture dans le dossier passe par l'API File System Access (Chrome, Edge) : bouton « Connecter le dossier ». L'état local de la page est dans le `localStorage` du navigateur.

## Règles

- Ne jamais éditer `TABLEAU_DE_BORD.html` à la main.
- Ne jamais changer l'`id` d'une tâche existante.
- Toute tâche est rattachée à une démarche ou à un projet dans `crm.json`.
