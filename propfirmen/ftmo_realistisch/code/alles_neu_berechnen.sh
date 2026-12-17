#!/usr/bin/env bash
# Rechnet den FTMO-realistischen Nachtest der drei Prop-Varianten neu (gut 30 Sekunden).
set -euo pipefail
cd "$(dirname "$0")"
python3 ../../01_propchallenge_91/code/daten_laden.py   # Kursdaten laden, falls sie fehlen (EUR/USD lädt ftmo_test.py selbst)
python3 ftmo_test.py                                     # -> report/ftmo.json
echo "Fertig."
