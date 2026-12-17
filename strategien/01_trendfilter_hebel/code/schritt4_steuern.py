#!/usr/bin/env python3
"""SCHRITT 4 – Was bleibt nach deutschen Steuern? (Zahlen für Bericht 2)

Nimmt die Depotverläufe aus Schritt 3 (vor Steuern) und rechnet sie mit dem deutschen Steuermodell
aus gemeinsam/steuer/aktien_etf.py nach Steuern um. Heutiges Recht wird auf den ganzen Zeitraum angewendet.

Varianten (Name, Hebel, Modus, Teilfreistellung, Vorabpauschale ja/nein):
    1x kaufen und halten (Aktien-ETF, 30 % steuerfrei)
    2x mit Filter als Aktienfonds (30 % frei) und als Swap-ETF (0 % frei)
    3x und 4x mit Filter als ETP (0 % frei, keine Vorabpauschale)

Ergebnis: report/tax_main.json, tax_mix.json, tax_allow.json, tax_oos.json, tax_roll.json, tax_curve.json
Daraus baut bericht2_steuern.py das PDF.

Aufruf:  python3 schritt4_steuern.py
"""
import datetime as dt
import json

import grundlagen  # noqa: F401  (bindet den Ordner gemeinsam/ ein)
from grundlagen import handelstage, monatsende_positionen
from schritt3_kennzahlen import simuliere_strategie
from steuer.aktien_etf import depot_nach_steuern, BASISZINS, STEUERSATZ  # noqa: F401  (von Schritt 5 benutzt)


def rendite_pro_jahr(tage, von, bis, anfang, ende):
    jahre = (tage[bis] - tage[von]).days / 365.25
    return (ende / anfang) ** (1 / jahre) - 1 if ende > 0 else -1


def groesster_einbruch(verlauf):
    hoch = 0
    einbruch = 0
    for w in verlauf:
        hoch = max(hoch, w)
        einbruch = max(einbruch, 1 - w / hoch)
    return einbruch


HALTEN = "1x Kaufen & Halten"
# (Name, Hebel, Modus, Teilfreistellung, Fonds mit Vorabpauschale?)
VARIANTEN = [(HALTEN, 1, "halten", 0.3, True),
             ("2x mit Filter, Aktienfonds (30 % frei)", 2, "monatsende", 0.3, True),
             ("2x mit Filter, Swap-ETF (0 % frei)", 2, "monatsende", 0.0, True),
             ("3x mit Filter, ETP (0 % frei)", 3, "monatsende", 0.0, False),
             ("4x mit Filter, ETP (0 % frei)", 4, "monatsende", 0.0, False)]

if __name__ == "__main__":
    aus = dict(main=[], mix=[], allow=[], oos=[], roll=[], curve=[])
    for sym in ("SPY", "QQQ"):
        tage = handelstage(sym)
        letzter = len(tage) - 1
        laeufe = {}
        # 1. Gesamter Zeitraum: vor und nach Steuern
        for name, hebel, modus, tf, fonds in VARIANTEN:
            depot, _, investiert = simuliere_strategie(sym, hebel, modus, tage)
            nach, steuern, verkaeufe = depot_nach_steuern(tage, depot, investiert, tf, fonds)
            laeufe[name] = (depot, investiert, tf, fonds, nach)
            aus["main"].append(dict(asset=sym, variante=name, hebel=hebel,
                                    vor=round(10000 * depot[-1], 2), nach=round(nach[-1], 2),
                                    cagr_vor=round(rendite_pro_jahr(tage, 0, letzter, 1, depot[-1]), 4),
                                    cagr_nach=round(rendite_pro_jahr(tage, 0, letzter, 10000, nach[-1]), 4),
                                    steuern=round(steuern, 2), verkaeufe=verkaeufe, mdd_nach=round(-groesster_einbruch(nach), 4)))
            enden, pos = monatsende_positionen(tage)
            for d, i in zip(enden, pos):
                aus["curve"].append(dict(asset=sym, datum=d.isoformat(), variante=name,
                                         wert=round(nach[i] if i < len(nach) else nach[-1], 2)))
        # 2. Mischung 50/50: zwei getrennte Töpfe, nie umgeschichtet
        halten_nach = laeufe[HALTEN][4]
        for name in ("2x mit Filter, Aktienfonds (30 % frei)", "2x mit Filter, Swap-ETF (0 % frei)"):
            strategie_nach = laeufe[name][4]
            vor = 5000 * laeufe[HALTEN][0][-1] + 5000 * laeufe[name][0][-1]
            nach = (halten_nach[-1] + strategie_nach[-1]) / 2
            mischung = [(x + y) / 2 for x, y in zip(halten_nach, strategie_nach)]
            aus["mix"].append(dict(asset=sym, variante="50 % 1x Halten + 50 % " + name, vor=round(vor, 2), nach=round(nach, 2),
                                   cagr_vor=round(rendite_pro_jahr(tage, 0, letzter, 10000, vor), 4),
                                   cagr_nach=round(rendite_pro_jahr(tage, 0, letzter, 10000, nach), 4),
                                   mdd_nach=round(-groesster_einbruch(mischung), 4)))
        # 3. Mit Sparer-Pauschbetrag (1.000 € pro Jahr) bei verschiedenen Depotgrößen
        for start in (10000, 50000, 250000):
            zeile = dict(asset=sym, start=start)
            for name, hebel, modus, tf, fonds in VARIANTEN[:3]:
                depot, investiert = laeufe[name][0], laeufe[name][1]
                nach, _, _ = depot_nach_steuern(tage, depot, investiert, tf, fonds, start=start, freibetrag=1000)
                zeile[name] = round(rendite_pro_jahr(tage, 0, letzter, start, nach[-1]), 4)
            aus["allow"].append(zeile)
        # 4. Nur die letzten 20 % (neu gestartet)
        schnitt = int(len(tage) * 0.8)
        for name, hebel, modus, tf, fonds in VARIANTEN[:4]:
            teil = tage[schnitt:]
            depot, _, investiert = simuliere_strategie(sym, hebel, modus, teil)
            nach, _, _ = depot_nach_steuern(teil, depot, investiert, tf, fonds)
            aus["oos"].append(dict(asset=sym, variante=name, von=teil[0].isoformat(), bis=teil[-1].isoformat(),
                                   cagr_vor=round(rendite_pro_jahr(teil, 0, len(teil) - 1, 1, depot[-1]), 4),
                                   cagr_nach=round(rendite_pro_jahr(teil, 0, len(teil) - 1, 10000, nach[-1]), 4)))
        # 5. Alle 10-Jahres-Zeiträume (Start an jedem Monatsende): Rendite nach Steuern je Variante
        enden, pos = monatsende_positionen(tage)
        for k in range(len(pos)):
            a = pos[k]
            ende_datum = tage[a] + dt.timedelta(days=3652)
            if ende_datum > tage[-1]:
                break
            b = max(j for j in pos if tage[j] <= ende_datum)
            ergebnis = {}
            for name, (depot, investiert, tf, fonds, _) in laeufe.items():
                if name.startswith("4x"):
                    continue
                nach, _, _ = depot_nach_steuern(tage, depot, investiert, tf, fonds, von=a, bis=b)
                ergebnis[name] = rendite_pro_jahr(tage, a, b, 10000, nach[-1])
            aus["roll"].append(dict(asset=sym, start=tage[a].isoformat(), **{n: round(v, 4) for n, v in ergebnis.items()}))

    for teil, zeilen in aus.items():
        with open("report/tax_%s.json" % teil, "w") as f:
            json.dump({"rows": zeilen}, f, ensure_ascii=False)

    # Kurze Zusammenfassung in der Konsole
    for r in aus["main"]:
        print("%s %-42s vor %10s %5.1f%%  nach %10s %5.1f%%  Steuern %10s  Verk. %3d  MDD %5.1f%%" % (
            r["asset"], r["variante"], "{:,.0f}".format(r["vor"]), 100 * r["cagr_vor"], "{:,.0f}".format(r["nach"]),
            100 * r["cagr_nach"], "{:,.0f}".format(r["steuern"]), r["verkaeufe"], 100 * r["mdd_nach"]))
    for r in aus["mix"] + aus["allow"] + aus["oos"]:
        print(r)
    for sym in ("SPY", "QQQ"):
        rr = [r for r in aus["roll"] if r["asset"] == sym]
        for name in [v[0] for v in VARIANTEN[1:4]]:
            diff = sorted(r[name] - r[HALTEN] for r in rr)
            print(sym, name, "windows", len(rr), "beat %.0f%%" % (100 * sum(d > 0 for d in diff) / len(diff)),
                  "median diff %.2f" % (100 * diff[len(diff) // 2]), "worst %.2f" % (100 * diff[0]))
