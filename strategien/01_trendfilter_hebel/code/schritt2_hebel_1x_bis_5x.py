#!/usr/bin/env python3
"""SCHRITT 2 – Trendfilter mit Hebel von 1x bis 5x (erster Hebel-Test, nur Konsolenausgabe).

Frage: Der Trendfilter senkt das Risiko. Kann man das gesparte Risiko mit Hebel in mehr Rendite umwandeln?

Nachgebauter Hebel-ETF (täglich neu gehebelt, wie SSO / UPRO / TQQQ):
    Tagesrendite = Hebel × Indexrendite − (Hebel − 1) × (Zins + 0,4 %) / 252 − Gebühr / 252
    Gebühr pro Jahr: 1x 0,10 % · 2x 0,90 % · 3x 0,95 % · 4x/5x 1,00 %
    Fällt der ETF an einem Tag um mehr als 100 %, ist das Geld weg.
Signal: Index über / unter seinem 200-Tage-Durchschnitt, geprüft am Monatsende (Hauptvariante)
oder täglich, gehandelt am nächsten Schlusskurs. Außerhalb des Markts: Cash zum Geldmarktzins.
Kosten pro Wechsel: 0,1 %. Keine Steuern (die kommen in Schritt 4).

Die Berichts-Zahlen kommen aus Schritt 3, dieser Schritt war die erste Erkundung.

Aufruf:  python3 schritt2_hebel_1x_bis_5x.py
"""
import datetime as dt
import math
import random
import statistics as st

from grundlagen import KURSE, monatsenden, ZINSEN_PROZENT

GEBUEHR = {1: 0.0010, 2: 0.0090, 3: 0.0095, 4: 0.0100, 5: 0.0100}   # pro Jahr
KOSTEN_WECHSEL = 10 / 1e4                                          # 0,1 % pro Ein- oder Ausstieg
AUFSCHLAG = 0.004                                                  # Finanzierung des Hebels: Zins + 0,4 %


def zins_am(tag, letzter=[4.0]):
    """Geldmarktzins am Tag (Dezimalzahl). Fehlt der Wert, gilt der zuletzt gesehene."""
    if tag in ZINSEN_PROZENT:
        letzter[0] = ZINSEN_PROZENT[tag]
    return letzter[0] / 100


def simuliere(symbol, hebel, modus, tage):
    """modus: 'halten' (kein Filter), 'monatsende' oder 'taeglich'.
    Gibt (Depotwert-Verlauf, Anzahl Wechsel) zurück."""
    enden = monatsenden(tage)
    kurse = [KURSE[symbol][d] for d in tage]
    summe = [0.0]                       # laufende Summe der Kurse, für den 200-Tage-Durchschnitt
    for k in kurse:
        summe.append(summe[-1] + k)
    depot = [1.0]
    investiert = True
    auftrag = None                      # True = morgen kaufen, False = morgen verkaufen
    wechsel = 0
    pleite = False
    for i in range(1, len(tage)):
        zins = zins_am(tage[i])
        if pleite:
            depot.append(0.0)
            continue
        if investiert:
            index = kurse[i] / kurse[i - 1] - 1
            rendite = hebel * index - (hebel - 1) * (zins + AUFSCHLAG) / 252 - GEBUEHR[hebel] / 252
        else:
            rendite = zins / 252
        wert = depot[-1] * (1 + rendite)
        if auftrag is not None:         # gestriges Signal heute umsetzen
            wert *= 1 - KOSTEN_WECHSEL
            investiert = auftrag
            auftrag = None
            wechsel += 1
        if wert <= 0:
            wert = 0.0
            pleite = True
        depot.append(wert)
        pruefen = modus == "taeglich" or tage[i] in enden
        if modus != "halten" and i >= 199 and pruefen:
            linie = (summe[i + 1] - summe[i - 199]) / 200
            soll_investiert = kurse[i] > linie
            if soll_investiert != investiert:
                auftrag = soll_investiert
    return depot, wechsel


def kennzahlen(tage, depot):
    jahre = (tage[-1] - tage[0]).days / 365.25
    ende = depot[-1]
    rendite_pa = ende ** (1 / jahre) - 1 if ende > 0 else -1.0
    tagesrenditen = [depot[i] / depot[i - 1] - 1 for i in range(1, len(depot)) if depot[i - 1] > 0]
    schwankung = st.pstdev(tagesrenditen) * math.sqrt(252)
    hoch = 0
    einbruch = 0
    for w in depot:
        hoch = max(hoch, w)
        einbruch = max(einbruch, 1 - w / hoch if hoch else 0)
    je_jahr = {}
    for d, w in zip(tage, depot):
        je_jahr.setdefault(d.year, [w, w])[1] = w
    schlechtestes = min((v[1] / v[0] - 1) if v[0] else -1 for v in je_jahr.values())
    # Zufallsziehung aus Monatsrenditen: wie oft ist man nach 5 Jahren im Minus?
    enden = sorted(monatsenden(tage) | {tage[-1]})
    pos = {d: i for i, d in enumerate(tage)}
    monat = [depot[pos[enden[k]]] / depot[pos[enden[k - 1]]] - 1 if depot[pos[enden[k - 1]]] else -1
             for k in range(1, len(enden))]
    random.seed(11)
    fuenf = sorted(math.prod(1 + random.choice(monat) for _ in range(60)) for _ in range(10000))
    return dict(cagr=rendite_pa, vol=schwankung, sharpe=rendite_pa / schwankung if schwankung else 0, mdd=einbruch,
                worst=schlechtestes, final=ende, p_loss5=sum(x < 1 for x in fuenf) / len(fuenf),
                p5_5y=fuenf[500] ** (1 / 5) - 1)


def krise(tage, depot, von, bis):
    a = next(i for i, d in enumerate(tage) if d >= von)
    b = max(i for i, d in enumerate(tage) if d <= bis)
    return depot[b] / depot[a] - 1 if depot[a] else -1


KRISEN_KURZ = [("Dotcom", dt.date(2000, 3, 24), dt.date(2002, 10, 9)), ("Finanzkr.", dt.date(2007, 10, 9), dt.date(2009, 3, 9)),
               ("Corona", dt.date(2020, 2, 19), dt.date(2020, 3, 23)), ("2022", dt.date(2022, 1, 3), dt.date(2022, 10, 12))]

if __name__ == "__main__":
    for sym in ("SPY", "QQQ"):
        tage = sorted(d for d in KURSE[sym] if d < dt.date.today())
        print("\n=== %s  %s .. %s   (Start 10.000 $)" % (sym, tage[0], tage[-1]))
        print("  %-22s %7s %7s %6s %7s %8s %12s %9s %9s  %s" % ("", "CAGR", "Vol", "Sharpe", "MaxDD", "Schl.J.",
              "Endwert", "P(Verl5J)", "5%-CAGR5J", "Krisen"))
        schnitt = int(len(tage) * 0.8)
        for modus in ("halten", "monatsende", "taeglich"):
            for hebel in (1, 2, 3, 4, 5):
                depot, _ = simuliere(sym, hebel, modus, tage)
                k = kennzahlen(tage, depot)
                kr = " ".join("%s %+.0f%%" % (n, 100 * krise(tage, depot, a, b)) for n, a, b in KRISEN_KURZ if a >= tage[0])
                name = {"halten": "halten", "monatsende": "200T Monatsende", "taeglich": "200T täglich"}[modus]
                print("  %-22s %+6.1f%% %6.1f%% %6.2f %6.1f%% %+7.1f%% %12s %8.1f%% %+8.1f%%  %s"
                      % ("%dx %s" % (hebel, name), 100 * k["cagr"], 100 * k["vol"], k["sharpe"], 100 * k["mdd"], 100 * k["worst"],
                         "{:,.0f}".format(10000 * k["final"]).replace(",", "."), 100 * k["p_loss5"], 100 * k["p5_5y"], kr))
                if modus != "halten" and hebel in (2, 3):
                    for teil, tname in ((tage[:schnitt], "erste 80%"), (tage[schnitt:], "letzte 20%")):
                        d2, _ = simuliere(sym, hebel, modus, teil)
                        k2 = kennzahlen(teil, d2)
                        d1, _ = simuliere(sym, 1, "halten", teil)
                        k1 = kennzahlen(teil, d1)
                        print("      %-10s %s..%s: CAGR %+.1f%% MaxDD %.0f%% | 1x halten CAGR %+.1f%% MaxDD %.0f%%"
                              % (tname, teil[0], teil[-1], 100 * k2["cagr"], 100 * k2["mdd"], 100 * k1["cagr"], 100 * k1["mdd"]))
            print()
