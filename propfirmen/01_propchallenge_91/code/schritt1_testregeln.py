#!/usr/bin/env python3
"""SCHRITT 1 – Hält die Strategie den Testregeln des Repos stand (TESTREGELN.md)?

Zwei Fälle:
  • Eigenes Depot: 0,1 % Kosten je Kauf/Verkauf, deutsche Steuern (Regeln wie für jede Strategie)
  • Prop Firm:     keine Kommission, keine Steuer pro Trade und kein Zins auf freies Geld. Zur Sicherheit auch mit 0,02 % und 0,05 %
                   je Seite gerechnet (Spreads und Übernachtgebühren bei CFDs)

Je Fall: Kennzahlen 2006–2026, erste 80 % / letzte 20 %, Krisen, alle 10-Jahres-Zeiträume.
Vergleich im selben Markt: die 22 Aktien gleich gewichtet kaufen und halten; zusätzlich SPY.
Ergebnis: report/testregeln.json
"""
import json
from multiprocessing import Pool

import pandas as pd

from grundlagen import (ERSTER_TAG, LETZTER_TAG, TAGE, KRISEN, WOCHEN, simuliere, halten_aktien, halten_spy, kennzahlen)

# Fall: (Kosten je Seite, Steuern, Zins auf Cash). Im Prop-Konto gibt es keinen Zins auf freies Geld.
FAELLE = {"Eigenes Depot (0,1 % Kosten, mit Steuern)": (0.001, True, True),
          "Prop Firm, ohne Kosten": (0.0, False, False),
          "Prop Firm, 0,02 % Kosten": (0.0002, False, False),
          "Prop Firm, 0,05 % Kosten": (0.0005, False, False)}


def rechne(fall):
    kosten, steuer, zins = FAELLE[fall]
    VARIANTEN = {"Strategie": lambda v, b, k, s: simuliere(v, b, k, s, zins=zins),
                 "Halten 22 Aktien": halten_aktien, "Halten SPY": halten_spy}
    a, b = ERSTER_TAG, LETZTER_TAG
    erg = {"kosten": kosten, "steuer": steuer, "zins_auf_cash": zins}
    voll = {n: f(a, b, kosten, steuer) for n, f in VARIANTEN.items()}
    erg["gesamt"] = {n: kennzahlen(w) for n, w in voll.items()}
    schnitt = TAGE[TAGE >= a][int(len(TAGE[TAGE >= a]) * 0.8)]
    erg["teile"] = {}
    for teil, (v, bb) in {"erste 80 %": (a, schnitt), "letzte 20 %": (schnitt, b)}.items():
        erg["teile"][teil] = {"von": str(v.date()), "bis": str(bb.date()),
                              **{n: kennzahlen(f(v, bb, kosten, steuer)) for n, f in VARIANTEN.items()}}
    vor = {n: f(a, b, kosten, False) for n, f in VARIANTEN.items()}
    erg["krisen"] = {k: {n: float(w.loc[v:bb].iloc[-1] / w.loc[v:bb].iloc[0] - 1) for n, w in vor.items()}
                     for k, v, bb in KRISEN}
    monatsenden = [TAGE[i] for i in range(len(TAGE) - 1) if TAGE[i].month != TAGE[i + 1].month and TAGE[i] >= a]
    zeitraeume = []
    for st in monatsenden:
        en = st + pd.Timedelta(days=3652)
        if en > b:
            break
        zeitraeume.append({"start": str(st.date()),
                           **{n: kennzahlen(f(st, en, kosten, steuer))["cagr"] for n, f in VARIANTEN.items()}})
    erg["zehn_jahre"] = {"anzahl": len(zeitraeume),
                         "vorne_vs_22_aktien": sum(z["Strategie"] > z["Halten 22 Aktien"] for z in zeitraeume) / len(zeitraeume),
                         "vorne_vs_spy": sum(z["Strategie"] > z["Halten SPY"] for z in zeitraeume) / len(zeitraeume)}
    return fall, erg


if __name__ == "__main__":
    with Pool(len(FAELLE)) as p:
        ergebnis = dict(p.map(rechne, FAELLE))
    ergebnis = {"zeitraum": [str(ERSTER_TAG.date()), str(LETZTER_TAG.date())], "wochen": len(WOCHEN),
                "wochen_investiert": sum(1 for w in WOCHEN if w[2]), "faelle": ergebnis}
    json.dump(ergebnis, open("report/testregeln.json", "w"), indent=1)
    for fall, e in ergebnis["faelle"].items():
        g = e["gesamt"]
        print("%-45s Strategie %5.1f %%  Sharpe %.2f  MaxDD %5.1f %% | SPY %5.1f %% | 22 Aktien %5.1f %% | 10J vor SPY %3.0f %%"
              % (fall, 100 * g["Strategie"]["cagr"], g["Strategie"]["sharpe"], 100 * g["Strategie"]["mdd"],
                 100 * g["Halten SPY"]["cagr"], 100 * g["Halten 22 Aktien"]["cagr"], 100 * e["zehn_jahre"]["vorne_vs_spy"]))
