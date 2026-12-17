#!/usr/bin/env python3
"""Lädt die Tageskurse der 22 Aktien (plus SPY und ^IRX) von Yahoo Finance.

Die Kursdaten liegen nicht im Repo (Yahoo erlaubt keine Weitergabe). Gespeichert wird im Yahoo-Format
nach gemeinsam/daten/aktien/<Symbol>.json bzw. gemeinsam/daten/indizes/ (SPY, IRX).

Aufruf:
    python3 daten_laden.py          lädt alle fehlenden Dateien
    python3 daten_laden.py --neu    lädt alles neu
"""
import json, os, sys, time, urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "..", "..", "gemeinsam"))
import pfade  # noqa: E402

AKTIEN = ['META', 'AMZN', 'AAPL', 'NFLX', 'GOOGL', 'BABA', 'BAC', 'MSFT', 'NVDA', 'PFE', 'RACE', 'T', 'TSLA', 'V', 'WMT',
          'AIR.PA', 'ALV.DE', 'BAYN.DE', 'DBK.DE', 'IBE.MC', 'MC.PA', 'VOW3.DE']
INDIZES = {"SPY": "SPY", "IRX": "^IRX"}
ORDNER_AKTIEN = os.path.join(pfade.DATEN, "aktien")
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/%s"
       "?period1=0&period2=%d&interval=1d&events=div%%2Csplit&includeAdjustedClose=true")


def lade(symbol):
    anfrage = urllib.request.Request(URL % (urllib.request.quote(symbol), int(time.time())),
                                     headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(anfrage, timeout=60) as antwort:
        daten = json.load(antwort)
    if not daten.get("chart", {}).get("result"):
        raise RuntimeError("keine Daten für %s" % symbol)
    return daten


if __name__ == "__main__":
    neu = "--neu" in sys.argv
    ziele = [(os.path.join(ORDNER_AKTIEN, s + ".json"), s) for s in AKTIEN]
    ziele += [(os.path.join(pfade.INDIZES, d + ".json"), s) for d, s in INDIZES.items()]
    for ziel, symbol in ziele:
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        if os.path.exists(ziel) and not neu:
            print("%-8s vorhanden" % symbol)
            continue
        with open(ziel, "w") as f:
            json.dump(lade(symbol), f)
        print("%-8s geladen" % symbol)
        time.sleep(1)
