#!/usr/bin/env python3
"""SCHRITT 3 – Alle Kennzahlen für Bericht 1 (Trendfilter mit 2x / 3x / 4x, vor Steuern).

Das Herzstück ist simuliere_strategie(): Sie spielt die Strategie Tag für Tag durch.
Schritt 4 (Steuern) benutzt genau diese Funktion weiter.

Die Strategie:
    Am letzten Handelstag jedes Monats: Liegt der Index über seinem 200-Tage-Durchschnitt?
    Ja → im Hebel-ETF investiert. Nein → Cash (bekommt den Geldmarktzins).
    Gehandelt wird am nächsten Schlusskurs, jeder Wechsel kostet 0,1 %.

Nachgebauter Hebel-ETF (täglich neu gehebelt):
    Tagesrendite = Hebel × Indexrendite − (Hebel − 1) × (Zins + 0,4 %) / 252 − Gebühr / 252
    Gebühr pro Jahr: 1x 0,10 % · 2x 0,90 % · 3x 0,95 % · 4x 1,00 %

Ergebnis: Dateien report/kpi.json, mc.json, equity.json, years.json, crises.json, oos.json, sens.json
(jeweils {"rows": [...], "meta": [...]}; Einbrüche als negative Zahlen). Daraus baut bericht1_analyse.py das PDF.

Aufruf:  python3 schritt3_kennzahlen.py
"""
import json
import math
import os
import random

from grundlagen import KURSE, KRISEN, handelstage, monatsenden, monatsende_positionen, zins_reihe

GEBUEHR = {1: 0.0010, 2: 0.0090, 3: 0.0095, 4: 0.0100}   # Gebühr des ETFs pro Jahr
KOSTEN_WECHSEL = 10 / 1e4                                 # 0,1 % pro Ein- oder Ausstieg
AUSGABE = "report"
os.makedirs(AUSGABE, exist_ok=True)


def simuliere_strategie(symbol, hebel, modus, tage, linie_tage=200, aufschlag=0.004):
    """Spielt die Strategie durch.

    modus:      "halten" (kein Filter, immer investiert), "monatsende" (Filter am Monatsende prüfen)
                oder "taeglich" (Filter jeden Tag prüfen)
    linie_tage: Länge des gleitenden Durchschnitts (Standard 200)
    aufschlag:  Finanzierungskosten des Hebels über dem Geldmarktzins (Standard 0,4 %)

    Gibt zurück:
      depot       Depotwert an jedem Tag (Start = 1,0)
      wechsel     Anzahl der Ein- und Ausstiege
      investiert  für jeden Tag True/False: war man im ETF?
    """
    enden = monatsenden(tage)
    kurse = [KURSE[symbol][d] for d in tage]
    zinsen = zins_reihe(tage)
    summe = [0.0]                         # laufende Summe der Kurse für den gleitenden Durchschnitt
    for k in kurse:
        summe.append(summe[-1] + k)

    depot = [1.0]
    im_markt = True                       # die Strategie startet investiert
    investiert = [True]
    auftrag = None                        # True = morgen kaufen, False = morgen verkaufen
    wechsel = 0
    pleite = False
    for i in range(1, len(tage)):
        zins = zinsen[i]
        if pleite:
            depot.append(0.0)
            investiert.append(False)
            continue
        # 1. Rendite des heutigen Tages
        if im_markt:
            index = kurse[i] / kurse[i - 1] - 1
            rendite = hebel * index - (hebel - 1) * (zins + aufschlag) / 252 - GEBUEHR[hebel] / 252
        else:
            rendite = zins / 252
        wert = depot[-1] * (1 + rendite)
        # 2. gestriges Signal zum heutigen Schlusskurs umsetzen
        if auftrag is not None:
            wert *= 1 - KOSTEN_WECHSEL
            im_markt = auftrag
            auftrag = None
            wechsel += 1
        if wert <= 0:
            wert = 0.0
            pleite = True
        depot.append(wert)
        investiert.append(im_markt)
        # 3. heute das Signal für morgen bestimmen
        pruefen = modus == "taeglich" or tage[i] in enden
        if modus != "halten" and i >= linie_tage - 1 and pruefen:
            linie = (summe[i + 1] - summe[i + 1 - linie_tage]) / linie_tage
            soll = kurse[i] > linie
            if soll != im_markt:
                auftrag = soll
    return depot, wechsel, investiert


def rendite_pro_jahr(tage, depot):
    """Durchschnittliche jährliche Rendite (CAGR) vom ersten bis zum letzten Tag."""
    jahre = (tage[-1] - tage[0]).days / 365.25
    return depot[-1] ** (1 / jahre) - 1 if depot[-1] > 0 else -1.0


def groesster_einbruch(depot):
    """Größter Verlust vom bisherigen Hoch (positive Zahl, 0,5 = −50 %)."""
    hoch = 0
    einbruch = 0
    for w in depot:
        hoch = max(hoch, w)
        einbruch = max(einbruch, 1 - w / hoch if hoch else 0)
    return einbruch


def kennzahlen(tage, depot, wechsel, investiert, depot_halten):
    """Alle Kennzahlen einer Variante. depot_halten = 1x kaufen und halten (für den 5-Jahres-Vergleich)."""
    jahre = (tage[-1] - tage[0]).days / 365.25
    rpa = rendite_pro_jahr(tage, depot)
    tag = [depot[i] / depot[i - 1] - 1 for i in range(1, len(depot)) if depot[i - 1] > 0]
    mittel = sum(tag) / len(tag)
    schwankung = math.sqrt(sum((x - mittel) ** 2 for x in tag) / len(tag) * 252)
    abwaerts = math.sqrt(sum(min(x, 0) ** 2 for x in tag) / len(tag) * 252)   # nur negative Tage (Sortino)
    einbruch = groesster_einbruch(depot)
    # längste Zeit unter dem alten Hoch (Kalendertage)
    hoch = depot[0]
    hoch_tag = tage[0]
    laengste = 0
    for d, w in zip(tage, depot):
        if w >= hoch:
            hoch = w
            hoch_tag = d
        laengste = max(laengste, (d - hoch_tag).days)
    # bestes und schlechtestes volles Kalenderjahr
    je_jahr = {}
    for d, w in zip(tage, depot):
        je_jahr.setdefault(d.year, [w, w])[1] = w
    volle = {y: v for y, v in je_jahr.items() if y > tage[0].year}
    schlechtestes = min((v[1] / v[0] - 1) if v[0] else -1 for v in volle.values())
    bestes = max((v[1] / v[0] - 1) if v[0] else -1 for v in volle.values())
    # alle 5-Jahres-Zeiträume (monatlich verschoben): wie oft schlägt die Strategie das Halten?
    _, pos = monatsende_positionen(tage)
    besser = gesamt = 0
    for k in range(len(pos) - 60):
        a, b = pos[k], pos[k + 60]
        strategie = depot[b] / depot[a] if depot[a] else 0
        halten = depot_halten[b] / depot_halten[a]
        gesamt += 1
        besser += strategie > halten
    return dict(cagr=rpa, vol=schwankung, sharpe=rpa / schwankung if schwankung else 0,
                sortino=rpa / abwaerts if abwaerts else 0, mdd=-einbruch,
                calmar=rpa / einbruch if einbruch else 0, worst_year=schlechtestes, best_year=bestes,
                uw_years=laengste / 365.25, invested=sum(investiert) / len(investiert),
                trades_py=wechsel / jahre, final=10000 * depot[-1], beat5=besser / gesamt if gesamt else None)


def monte_carlo(tage, depot, seed=7, anzahl=10000, block=6):
    """10.000 zufällige 10-Jahres-Verläufe aus echten Monatsrenditen (in 6-Monats-Blöcken gezogen).
    Zeigt, wie tief Einbrüche typischerweise werden und wie oft man nach 5 / 10 Jahren im Minus ist."""
    _, pos = monatsende_positionen(tage)
    monat = [depot[pos[k]] / depot[pos[k - 1]] - 1 if depot[pos[k - 1]] else -1 for k in range(1, len(pos))]
    zufall = random.Random(seed)
    einbrueche, nach5, nach10 = [], [], []
    for _ in range(anzahl):
        pfad = []
        while len(pfad) < 120:
            start = zufall.randrange(len(monat) - block)
            pfad += monat[start:start + block]
        wert = 1.0
        hoch = 1.0
        einbruch = 0.0
        for j, x in enumerate(pfad[:120]):
            wert *= 1 + x
            hoch = max(hoch, wert)
            einbruch = max(einbruch, 1 - wert / hoch)
            if j == 59:
                nach5.append(wert)
        einbrueche.append(einbruch)
        nach10.append(wert)
    einbrueche.sort()
    nach5.sort()
    nach10.sort()
    q = lambda liste, p: liste[int(p * (len(liste) - 1))]   # Perzentil
    return dict(dd50=-q(einbrueche, .5), dd75=-q(einbrueche, .75), dd95=-q(einbrueche, .95),
                p_loss5=sum(x < 1 for x in nach5) / anzahl, p_loss10=sum(x < 1 for x in nach10) / anzahl,
                cagr10_p5=q(nach10, .05) ** .1 - 1 if q(nach10, .05) > 0 else -1, cagr10_p50=q(nach10, .5) ** .1 - 1)


# Alle getesteten Varianten: (Hebel, Modus, Name im Bericht)
VARIANTEN = [(1, "halten", "1x Kaufen & Halten"), (1, "monatsende", "1x mit Filter"),
             (2, "monatsende", "2x mit Filter"), (3, "monatsende", "3x mit Filter"), (4, "monatsende", "4x mit Filter"),
             (2, "halten", "2x ohne Filter"), (3, "halten", "3x ohne Filter"), (4, "halten", "4x ohne Filter"),
             (2, "taeglich", "2x Filter täglich"), (3, "taeglich", "3x Filter täglich"), (4, "taeglich", "4x Filter täglich")]
HAUPTVARIANTEN = ["1x Kaufen & Halten", "2x mit Filter", "3x mit Filter", "4x mit Filter"]
FILTER_NAME = {"halten": "kein", "monatsende": "Monatsende", "taeglich": "täglich"}

if __name__ == "__main__":
    kpi, mc, equity, years, crises, oos, sens = [], [], [], [], [], [], []
    rund = lambda x, k=4: None if x is None else round(x, k)
    for sym in ("SPY", "QQQ"):
        tage = handelstage(sym)
        halten, _, _ = simuliere_strategie(sym, 1, "halten", tage)
        verlaeufe = {}
        # 1. Kennzahlen, Monte-Carlo und Krisen für jede Variante
        for hebel, modus, name in VARIANTEN:
            depot, wechsel, investiert = simuliere_strategie(sym, hebel, modus, tage)
            verlaeufe[name] = depot
            k = kennzahlen(tage, depot, wechsel, investiert, halten)
            kpi.append(dict(asset=sym, variante=name, hebel=hebel, filter=FILTER_NAME[modus],
                            **{f: rund(v, 2 if f == "final" else 4) for f, v in k.items()}))
            if modus == "monatsende" or name.startswith("1x Kaufen"):
                mc.append(dict(asset=sym, variante=name, **{f: rund(v) for f, v in monte_carlo(tage, depot).items()}))
            for kname, von, bis in KRISEN:
                if von < tage[0] or name not in HAUPTVARIANTEN:
                    continue
                a = next(i for i, d in enumerate(tage) if d >= von)
                b = max(i for i, d in enumerate(tage) if d <= bis)
                crises.append(dict(asset=sym, krise=kname, variante=name,
                                   rendite=rund(depot[b] / depot[a] - 1 if depot[a] else -1)))
        # 2. Monatswerte und Jahresrenditen der Hauptvarianten (für die Diagramme)
        enden, pos = monatsende_positionen(tage)
        for name in HAUPTVARIANTEN:
            depot = verlaeufe[name]
            hoch = 0
            hochs = []
            for w in depot:
                hoch = max(hoch, w)
                hochs.append(hoch)
            for d, i in zip(enden, pos):
                equity.append(dict(asset=sym, datum=d.isoformat(), variante=name, wert=round(10000 * depot[i], 2),
                                   drawdown=round(depot[i] / hochs[i] - 1, 4)))
            je_jahr = {}
            for d, w in zip(tage, depot):
                je_jahr.setdefault(d.year, [w, w])[1] = w
            vorher = None
            for y in sorted(je_jahr):
                start = je_jahr[y][0] if vorher is None else vorher
                years.append(dict(asset=sym, jahr=y, variante=name, rendite=rund(je_jahr[y][1] / start - 1 if start else -1),
                                  teiljahr=(y == tage[0].year or y == tage[-1].year)))
                vorher = je_jahr[y][1]
        # 3. Test auf getrennten Zeiträumen: erste 80 % und letzte 20 %, jeweils neu gestartet
        schnitt = int(len(tage) * 0.8)
        for teil, tname in ((tage[:schnitt], "In-Sample (erste 80 %)"), (tage[schnitt:], "Out-of-Sample (letzte 20 %)")):
            for hebel, modus, name in VARIANTEN[:5]:
                if name == "1x mit Filter":
                    continue
                d2, _, _ = simuliere_strategie(sym, hebel, modus, teil)
                oos.append(dict(asset=sym, zeitraum=tname, von=teil[0].isoformat(), bis=teil[-1].isoformat(), variante=name,
                                cagr=rund(rendite_pro_jahr(teil, d2)), mdd=rund(-groesster_einbruch(d2))))
        # 4. Empfindlichkeit: andere Linienlänge (150/200/250) und teurere Finanzierung
        for hebel in (2, 3, 4):
            for n in (150, 200, 250):
                d2, _, _ = simuliere_strategie(sym, hebel, "monatsende", tage, linie_tage=n)
                sens.append(dict(asset=sym, test="SMA-Länge", parameter="%d Tage" % n, hebel=hebel,
                                 cagr=rund(rendite_pro_jahr(tage, d2)), mdd=rund(-groesster_einbruch(d2))))
            for auf in (0.004, 0.01, 0.02):
                d2, _, _ = simuliere_strategie(sym, hebel, "monatsende", tage, aufschlag=auf)
                sens.append(dict(asset=sym, test="Finanzierung", parameter="T-Bill + %.1f %%" % (100 * auf), hebel=hebel,
                                 cagr=rund(rendite_pro_jahr(tage, d2)), mdd=rund(-groesster_einbruch(d2))))

    meta = [{"label": "schritt3_kennzahlen.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
            {"label": "Input", "value": "Yahoo Finance Tageskurse (adjclose) SPY, QQQ; ^IRX als Geldmarktzins"}]
    for name, zeilen in (("kpi", kpi), ("mc", mc), ("equity", equity), ("years", years), ("crises", crises),
                         ("oos", oos), ("sens", sens)):
        with open("%s/%s.json" % (AUSGABE, name), "w") as f:
            json.dump({"rows": zeilen, "meta": meta}, f, ensure_ascii=False)
        print(name, len(zeilen))
