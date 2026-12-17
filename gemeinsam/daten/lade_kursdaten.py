#!/usr/bin/env python3
"""Lädt die Tageskurse, die die Strategien brauchen, von Yahoo Finance herunter.

Die Kursdaten selbst liegen nicht im Repo (Yahoo erlaubt keine Weitergabe). Dieses Skript holt sie
bei Bedarf frisch und speichert sie in gemeinsam/daten/indizes/ (z. B. SPY.json). Danach laufen alle Skripte.

Aufruf:
    python3 lade_kursdaten.py              lädt alle fehlenden Dateien
    python3 lade_kursdaten.py --neu        lädt alles neu (aktuellster Stand)

Hinweis: Yahoo passt dividendenbereinigte Kurse rückwirkend leicht an. Frisch geladene Daten können
daher in den hinteren Nachkommastellen von den Zahlen in den Berichten abweichen.
"""
import json
import os
import sys
import time
import urllib.request

ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "indizes")

# Dateiname → Yahoo-Symbol
SYMBOLE = {
    "SPY": "SPY",    # S&P 500
    "QQQ": "QQQ",    # Nasdaq 100
    "EFA": "EFA",    # Aktien Europa, Japan, Australien
    "EEM": "EEM",    # Aktien Schwellenländer
    "TLT": "TLT",    # US-Staatsanleihen 20+ Jahre
    "IEF": "IEF",    # US-Staatsanleihen 7–10 Jahre
    "GLD": "GLD",    # Gold
    "DBC": "DBC",    # Rohstoffe
    "VNQ": "VNQ",    # US-Immobilien
    "IRX": "^IRX",   # Geldmarktzins (13-Wochen-T-Bills)
}

URL = ("https://query1.finance.yahoo.com/v8/finance/chart/%s"
       "?period1=0&period2=%d&interval=1d&events=div%%2Csplit&includeAdjustedClose=true")


def lade(symbol):
    anfrage = urllib.request.Request(URL % (urllib.request.quote(symbol), int(time.time())),
                                     headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(anfrage, timeout=60) as antwort:
        daten = json.load(antwort)
    if not daten.get("chart", {}).get("result"):
        raise RuntimeError("keine Daten für %s: %s" % (symbol, daten.get("chart", {}).get("error")))
    return daten


if __name__ == "__main__":
    neu = "--neu" in sys.argv
    os.makedirs(ORDNER, exist_ok=True)
    for datei, symbol in SYMBOLE.items():
        ziel = os.path.join(ORDNER, datei + ".json")
        if os.path.exists(ziel) and not neu:
            print("%-4s vorhanden" % datei)
            continue
        daten = lade(symbol)
        with open(ziel, "w") as f:
            json.dump(daten, f)
        print("%-4s geladen: %d Tage" % (datei, len(daten["chart"]["result"][0]["timestamp"])))
        time.sleep(1)
