#!/usr/bin/env bash
# Rechnet alle Ergebnisse von Propchallenge 91 % (ohne Hebel) neu und erzeugt den PDF-Bericht in ../berichte/
set -euo pipefail
cd "$(dirname "$0")"
python3 daten_laden.py               # Kursdaten laden, falls sie fehlen
python3 schritt1_testregeln.py       # -> report/testregeln.json
python3 schritt2_challenges.py       # -> report/challenges.json
python3 bericht1_challenges.py
node ../../../gemeinsam/bericht/render_pdf.js report/Prop_Challenges_100.html ../berichte/Prop_Challenges_100.pdf "Prop Firms · Propchallenge 91 %"
echo "Fertig."
