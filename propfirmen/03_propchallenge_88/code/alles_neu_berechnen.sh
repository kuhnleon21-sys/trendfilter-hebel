#!/usr/bin/env bash
# Rechnet alle Ergebnisse von Propchallenge 88 % (1,25x Hebel) neu und erzeugt den PDF-Bericht in ../berichte/
set -euo pipefail
cd "$(dirname "$0")"
python3 daten_laden.py               # Kursdaten laden, falls sie fehlen
python3 schritt2_challenges.py       # 100 Challenges mit 1,25x Hebel -> report/challenges.json
python3 schritt3_hebel_vergleich.py  # Hebelstufen 1x bis 3x         -> report/hebel_vergleich.json
python3 bericht1_challenges.py
node ../../../gemeinsam/bericht/render_pdf.js report/Prop_Challenges_100.html ../berichte/Prop_Challenges_100_Hebel_1_25.pdf "Prop Firms · Propchallenge 88 %"
echo "Fertig."
