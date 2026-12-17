#!/usr/bin/env bash
# Rechnet alle Ergebnisse von Strategie 01 neu und erzeugt die drei PDF-Berichte in ../berichte/
# Aufruf: ./alles_neu_berechnen.sh   (dauert etwa eine halbe Minute)
set -euo pipefail
cd "$(dirname "$0")"
PDF="node ../../../gemeinsam/bericht/render_pdf.js"

# Kursdaten laden, falls sie noch fehlen (sie liegen nicht im Repo)
python3 ../../../gemeinsam/daten/lade_kursdaten.py

# Rechnen (Schritt 1 und 2 sind Erkundung mit Konsolenausgabe und werden hier nicht gebraucht)
python3 schritt3_kennzahlen.py       # 2x/3x/4x vor Steuern      -> report/kpi.json, mc.json, …
python3 schritt4_steuern.py          # nach deutschen Steuern     -> report/tax_*.json
python3 schritt5_risikobremsen.py    # DD-Stopp, Vol-Targeting    -> report/overlay.json

# Berichte bauen
python3 bericht1_analyse.py
$PDF report/Trendfilter_Hebel_Analyse.html    ../berichte/Trendfilter_Hebel_Analyse.pdf
python3 bericht2_steuern.py
$PDF report/Trendfilter_Hebel_nach_Steuern.html ../berichte/Trendfilter_Hebel_nach_Steuern.pdf
python3 bericht3_vergleich_kollege.py
$PDF report/Ansatz_vs_Kollege.html               ../berichte/Trendfilter_vs_Kollege_Vergleich.pdf
echo "Fertig."
