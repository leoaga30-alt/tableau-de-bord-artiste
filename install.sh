#!/usr/bin/env bash
# Installation du tableau de bord : crée tes fichiers de données (vides) à partir des modèles,
# puis génère TABLEAU_DE_BORD.html. Relançable sans risque : rien d'existant n'est écrasé.
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 est nécessaire (https://www.python.org/downloads/). Installe-le puis relance ./install.sh"
  exit 1
fi
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' || { echo "Il faut Python 3.8 ou plus récent."; exit 1; }

copie() { [ -f "$2" ] || { cp "$1" "$2"; echo "  créé  $2"; }; }
echo "Fichiers de données :"
for f in config crm taches insta agenda; do copie "_retroplanning/modeles/$f.json" "_retroplanning/$f.json"; done
for f in sources deja_vus; do copie "VEILLE/_outil/modeles/$f.json" "VEILLE/_outil/$f.json"; done
copie "_retroplanning/modeles/PROFIL.md" "PROFIL.md"

echo
python3 _retroplanning/build.py

cat <<'TXT'

C'est installé. La suite :
  1. Ouvre ce dossier dans Claude Code (app Claude, onglet Code, ou `claude` dans un terminal ici).
  2. Écris « installe le tableau de bord » : Claude te pose quelques questions
     (prénom, projet, objectifs, agents du matin) et personnalise tout.
  3. Ouvre TABLEAU_DE_BORD.html dans Chrome ou Edge et clique « Connecter le dossier »
     (en bas à gauche) pour que tes coches et notes reviennent à Claude.
TXT
if [ "$(uname)" = "Darwin" ] && [ -t 1 ]; then open TABLEAU_DE_BORD.html 2>/dev/null || true; fi
