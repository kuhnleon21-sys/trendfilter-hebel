#!/usr/bin/env bash
# Rechnet alle Ergebnisse neu und erzeugt alle PDF-Berichte in ../berichte/
set -euo pipefail
cd "$(dirname "$0")"
python3 report_data.py          # Kennzahlen 1x-4x, Krisen, Monte-Carlo  -> report/*.json
python3 tax_test.py             # Auswertung nach deutschen Steuern       -> report/tax_*.json
python3 risk_overlay_test.py    # DD-Stopp und Vol-Targeting              -> report/overlay.json
python3 make_pdf.py && node ../../../gemeinsam/bericht/render_pdf.js report/Trendfilter_Hebel_Analyse.html ../berichte/Trendfilter_Hebel_Analyse.pdf
python3 make_tax_pdf.py && node ../../../gemeinsam/bericht/render_pdf.js report/Trendfilter_Hebel_nach_Steuern.html ../berichte/Trendfilter_Hebel_nach_Steuern.pdf
python3 make_david_pdf.py && node ../../../gemeinsam/bericht/render_pdf.js report/Ansatz_vs_David.html ../berichte/Trendfilter_vs_David_Vergleich.pdf
echo "Fertig."
