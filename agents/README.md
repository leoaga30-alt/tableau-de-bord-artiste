# Agents du matin (facultatifs)

Modèles de tâches planifiées pour l'app Claude (Claude Code, onglet Code de l'app de bureau). Claude les crée pour toi pendant l'installation guidée : il remplace `{{DOSSIER}}` (chemin absolu du dossier) et `{{PRENOM}}`, et lit tes réglages (agendas, compte mail, compte Instagram) dans `PROFIL.md`.

| Agent | Quand | Ce qu'il fait | Il lui faut |
|---|---|---|---|
| `insta-du-matin.md` | chaque jour, 10h00 | lit les posts enregistrés dans une collection Instagram, range pistes et inspirations ; les pistes arrivent sur la home avec « Ajouter aux démarches » / « Écarter » | le navigateur intégré de l'app Claude, connecté au compte Instagram |
| `reco-du-matin.md` | chaque jour, 10h30 | relève agenda et courrier (lecture seule), écrit la reco du jour (bilan le lundi) | connecteur d'agenda et/ou de mail (facultatifs) |
| `veille.md` | le 1er et le 15 du mois | veille des appels, aides, résidences, lieux ; rapport dans `VEILLE/` | recherche web |

Les agents ne lancent jamais `sync_etat.py` et ne modifient les données que par les scripts prévus (`insta.py`, `reco.py`).
