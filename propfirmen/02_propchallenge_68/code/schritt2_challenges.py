#!/usr/bin/env python3
"""SCHRITT 2 – Wie oft besteht die Strategie eine Prop-Challenge, und wie lange dauert es?

100 Challenges, gleich verteilt gestartet von 2006 bis ein Jahr vor Datenende (etwa alle 10 Wochen).
Jede läuft für sich auf den echten Kursen, bis sie bestanden oder durchgefallen ist:
    Ziel +10 %, Gesamtlimit −10 % (fest ab Start oder trailing ab Höchststand), Tageslimit −5 %,
    Hebel siehe HEBEL, ohne Zeitlimit, ohne Steuern, kein Zins auf freies Geld. Kosten 0 % und zur Sicherheit 0,02 % je Seite.
Achtung: Die Starts überlappen und teilen dieselbe Kursgeschichte, es sind keine 100 unabhängigen Versuche.
Ergebnis: report/challenges.json
"""
import json

import numpy as np
import pandas as pd

from grundlagen import ERSTER_TAG, LETZTER_TAG, TAGE, simuliere, halten_aktien, halten_spy, kennzahlen

ZIEL, LIMIT, TAGESLIMIT, ANZAHL = 0.10, 0.10, 0.05, 100
HEBEL = 1.5   # Größe je Aktie = Konto / 5 × HEBEL (1,0 = 20 % je Aktie)


def challenge(depot, start, trailing):
    """Spielt eine Challenge ab start. Gibt (ergebnis, ende, grund) zurück."""
    v = depot.loc[start:]
    s = hoch = vorher = v.iloc[0]
    for d, x in v.iloc[1:].items():
        hoch = max(hoch, x)
        if x / vorher - 1 <= -TAGESLIMIT:
            return "durchgefallen", d, "Tageslimit"
        if x <= (hoch if trailing else s) * (1 - LIMIT):
            return "durchgefallen", d, "Gesamtlimit"
        if x >= s * (1 + ZIEL):
            return "bestanden", d, ""
        vorher = x
    return "offen", v.index[-1], ""


if __name__ == "__main__":
    ergebnis = {"regeln": {"ziel": ZIEL, "limit": LIMIT, "tageslimit": TAGESLIMIT, "anzahl": ANZAHL, "hebel": HEBEL}, "laeufe": {}}
    for kosten in (0.0, 0.0002):
        depot = simuliere(ERSTER_TAG, LETZTER_TAG, kosten, False, hebel=HEBEL, zins=False)
        moegliche = depot.index[depot.index <= LETZTER_TAG - pd.Timedelta(days=365)]
        starts = [moegliche[int(i)] for i in np.linspace(0, len(moegliche) - 1, ANZAHL)]
        for trailing in (False, True):
            liste = []
            for st in starts:
                r, ende, grund = challenge(depot, st, trailing)
                liste.append({"start": str(st.date()), "ende": str(ende.date()), "ergebnis": r, "grund": grund,
                              "tage": (ende - st).days})
            ok = [c["tage"] for c in liste if c["ergebnis"] == "bestanden"]
            name = "kosten %s, %s" % (kosten, "trailing" if trailing else "fest")
            ergebnis["laeufe"][name] = {
                "kosten": kosten, "trailing": trailing, "challenges": liste,
                "bestanden": len(ok), "durchgefallen": sum(c["ergebnis"] == "durchgefallen" for c in liste),
                "offen": sum(c["ergebnis"] == "offen" for c in liste),
                "am_tageslimit": sum(c["grund"] == "Tageslimit" for c in liste),
                "tage_quantile": {str(p): float(np.percentile(ok, p)) for p in (25, 50, 75, 90)},
                "bestanden_bis_tag": {str(t): sum(d <= t for d in ok) for t in (30, 60, 90, 180, 365, 730)}}
            print("%-22s bestanden %3d  durchgefallen %3d  offen %d  Median %3.0f Tage"
                  % (name, len(ok), ergebnis["laeufe"][name]["durchgefallen"], ergebnis["laeufe"][name]["offen"],
                     np.median(ok)))
        if kosten == 0.0:   # Depotverlauf (wöchentlich) für das Diagramm im Bericht und Vergleich mit Kaufen und Halten
            a, b = ERSTER_TAG, LETZTER_TAG
            schnitt = TAGE[TAGE >= a][int(len(TAGE[TAGE >= a]) * 0.8)]
            ergebnis["vergleich"] = {"gesamt": {"Strategie": kennzahlen(depot), "Halten SPY": kennzahlen(halten_spy(a, b, 0.0, False)),
                                                "Halten 22 Aktien": kennzahlen(halten_aktien(a, b, 0.0, False))},
                                     "letzte 20 %": {"von": str(schnitt.date()),
                                                     "Strategie": kennzahlen(simuliere(schnitt, b, 0.0, False, hebel=HEBEL, zins=False)),
                                                     "Halten SPY": kennzahlen(halten_spy(schnitt, b, 0.0, False)),
                                                     "Halten 22 Aktien": kennzahlen(halten_aktien(schnitt, b, 0.0, False))}}
            w = depot.resample("W-FRI").last().dropna()
            ergebnis["depot"] = {"datum": [str(d.date()) for d in w.index], "wert": [round(float(x), 2) for x in w.values]}
    ergebnis["daten_bis"] = str(LETZTER_TAG.date())
    json.dump(ergebnis, open("report/challenges.json", "w"), indent=1)
