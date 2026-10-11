#!/bin/bash
# Lancer dans un terminal (./preparer-linux.sh CHEMIN_DU_CD), ou glisser l'image du CD (.iso, .bin/.cue, .img/.ccd, .7z, .zip) ou son dossier dans la fenêtre et appuyer sur Entrée.
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Python 3 est nécessaire : https://www.python.org/downloads/"; read -r; exit 1; }
# outils installés une fois ; le marqueur .venv/.ok n'est posé qu'après une installation réussie
if [ ! -f .venv/.ok ]; then
  echo "Première utilisation : installation des outils (une minute, connexion Internet nécessaire)..."
  rm -rf .venv
  if python3 -m venv .venv && .venv/bin/pip -q install -r requirements.txt; then
    .venv/bin/pip -q install -r requirements-musique.txt 2>/dev/null || echo "(synthétiseur indisponible pour cette version de Python : musiques de Junior muettes)"
    touch .venv/.ok
  else echo "!! Installation des outils impossible (sous Debian/Ubuntu : sudo apt install python3-venv). Vérifiez la connexion puis relancez."; read -r; exit 1; fi
fi
CD="$1"
if [ -z "$CD" ]; then
  echo "Glissez ici l'image du CD (ou son dossier), puis appuyez sur Entrée :"; read -r CD
  # le terminal ajoute des \ (espaces, apostrophes, parenthèses...) ou des guillemets autour du chemin : on les retire
  if [ ! -e "$CD" ]; then D=$(printf '%s' "$CD" | xargs 2>/dev/null) && CD=$D; fi
fi
[ -e "$CD" ] || { echo "!! Introuvable : $CD"; echo "Appuyez sur Entrée pour fermer."; read -r; exit 1; }
.venv/bin/python preparer.py "$CD" --sortie "$(pwd)/apps"
echo; echo "Appuyez sur Entrée pour fermer."; read -r
