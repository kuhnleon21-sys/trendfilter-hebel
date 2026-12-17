#!/usr/bin/env python3
"""SCHRITT 5 – Risiko-Bremsen: DD-Stopp und Vol-Targeting (Zahlen für Bericht 3, Vergleich mit den Ideen eines Kollegen)

Frage (Kritik eines Kollegen aus der Trading-Gruppe): Die 2x-Strategie hat kaum bessere Rendite pro Risiko als der ETF.
Helfen zusätzliche Bremsen gegen große Verluste? Alle Regeln wurden vor dem Test festgelegt.

Varianten:
  halten  1x ETF kaufen und halten (Vergleich, Aktien-ETF mit 30 % Teilfreistellung)
  basis   2x-ETF, solange der Index am Monatsende über der 200-Tage-Linie liegt, sonst Cash
  ddstopp wie basis, plus Notausstieg: schließt der Index 12 % oder mehr unter seinem Hoch der letzten
          63 Handelstage (≈ 3 Monate) → sofort alles in Cash. Wieder rein erst an einem Monatsende,
          wenn der Trend stimmt und der Index weniger als 12 % unter dem Hoch liegt.
  vt      Vol-Targeting mit Filter: bei Aufwärtstrend so viel Hebel, dass die Schwankung etwa 25 % pro Jahr
          beträgt: Hebel = min(2, 25 % / Schwankung der letzten 20 Tage). Anteil im 2x-ETF = Hebel / 2.
          Angepasst am letzten Handelstag der Woche, wenn der Anteil um mehr als 0,125 abweicht;
          Trendwechsel werden sofort gehandelt.
  vt_ohne wie vt, aber ohne Trendfilter
  vt1     Die Grundidee des Kollegen, vereinfacht (nicht sein Modell): nur 1x-ETF, kein Hebel, kein Trendfilter,
          Anteil = min(1, 15 % / Schwankung). Versteuert wie der normale ETF (30 % frei).
  vt3     wie vt, aber mit 3x-ETF (Gebühr 0,95 %) und höherem Ziel: Hebel = min(3, 35 % / Schwankung).
          Prüft sein Argument „bessere Sharpe → mehr Hebel → mehr Rendite bei gleichem Risiko“.

Kosten und Steuern:
  Hebel-ETF nachgebaut (Gebühr 0,90 % bei 2x, Finanzierung Zins + 0,4 %), Cash zum Geldmarktzins.
  Signal am Schlusskurs von Tag t, gehandelt am Schlusskurs von Tag t+1, 0,1 % Kosten auf den gehandelten Betrag.
  Steuer 26,375 %, Teilverkäufe mit Durchschnitts-Einstandspreis, Verlusttopf, Zinsen jährlich versteuert,
  Vorabpauschale auf den ETF-Wert am Jahresanfang, am Ende alles verkauft. Der Hebel-ETF gilt als Swap-ETF
  (keine Teilfreistellung). Hier wird die Steuer selbst gerechnet, weil Vol-Targeting auch Teilverkäufe macht.

Ergebnis: report/overlay.json  →  bericht3_vergleich_kollege.py

Aufruf:  python3 schritt5_risikobremsen.py
"""
import json
import math

from grundlagen import KURSE, KRISEN, handelstage, monatsenden, monatsende_positionen, zins_reihe
from schritt4_steuern import BASISZINS, STEUERSATZ

GEBUEHR = {1: 0.0010, 2: 0.0090, 3: 0.0095}    # Gebühr des ETFs pro Jahr
KOSTEN = 0.001                                  # 0,1 % auf den gehandelten Betrag
AUFSCHLAG = 0.004                               # Finanzierung des Hebels: Zins + 0,4 %


def signale(symbol, tage, variante):
    """Bestimmt für jeden Tag, was die Strategie am Schlusskurs möchte.

    basis / ddstopp:  Zahl 1.0 (voll im ETF) oder 0.0 (Cash)
    vt-Varianten:     Tupel (gewünschter Anteil im ETF, ist Wochenende?, Trend aufwärts?)
    """
    kurse = [KURSE[symbol][d] for d in tage]
    n = len(tage)
    enden = monatsenden(tage)
    tagesrendite = [0.0] + [kurse[i] / kurse[i - 1] - 1 for i in range(1, n)]
    summe = [0.0]
    for k in kurse:
        summe.append(summe[-1] + k)
    wochenenden = {tage[i] for i in range(n - 1) if tage[i + 1].isocalendar()[1] != tage[i].isocalendar()[1]}

    trend = True              # Liegt der Index über der 200-Tage-Linie? (nur am Monatsende neu bestimmt)
    gestoppt = False          # Hat der DD-Stopp ausgelöst?
    ziel = [None] * n
    for i in range(n):
        if i >= 199 and tage[i] in enden:
            trend = kurse[i] > (summe[i + 1] - summe[i - 199]) / 200
        hoch63 = max(kurse[max(0, i - 62):i + 1])
        abstand_vom_hoch = kurse[i] / hoch63 - 1

        if variante == "basis":
            ziel[i] = 1.0 if trend else 0.0

        elif variante == "ddstopp":
            if abstand_vom_hoch <= -0.12:
                gestoppt = True
            if gestoppt and tage[i] in enden and trend and abstand_vom_hoch > -0.12:
                gestoppt = False
            ziel[i] = 1.0 if (trend and not gestoppt) else 0.0

        else:   # Vol-Targeting
            mit_trend = variante in ("vt", "vt3")
            max_hebel, ziel_schwankung = {"vt1": (1.0, 0.15), "vt3": (3.0, 0.35)}.get(variante, (2.0, 0.25))
            if i >= 20:   # Schwankung der letzten 20 Tage, aufs Jahr hochgerechnet
                fenster = tagesrendite[i - 19:i + 1]
                mittel = sum(fenster) / 20
                schwankung = math.sqrt(sum((x - mittel) ** 2 for x in fenster) / 19 * 252)
            else:
                schwankung = 0.18
            hebel = min(max_hebel, ziel_schwankung / max(schwankung, 1e-6))
            anteil = hebel / max_hebel if (trend or not mit_trend) else 0.0
            ziel[i] = (anteil, tage[i] in wochenenden, (trend if mit_trend else True))
    return ziel


def simuliere(symbol, tage, hebel, variante, mit_steuer, teilfreistellung, start=10000.0):
    """Spielt eine Variante durch, wahlweise mit Steuern.
    Gibt (Depotwert je Tag, Hebel im Depot je Tag, Anzahl Trades, gezahlte Steuern) zurück."""
    kurse = [KURSE[symbol][d] for d in tage]
    n = len(tage)
    zinsen = zins_reihe(tage)
    ziel = signale(symbol, tage, variante) if variante != "halten" else None

    etf = start * (1 - KOSTEN)     # Wert im ETF (Kauf am ersten Tag kostet 0,1 %)
    cash = 0.0
    einstand = etf                 # Einstandswert des ETF-Bestands (für die Steuer)
    verlusttopf = 0.0
    zinsen_jahr = 0.0
    steuern = 0.0
    trades = 1
    etf_jahresanfang = etf
    kaeufe_jahr = 0.0
    letzter_trend = True
    verlauf = [etf]
    hebel_im_depot = [hebel * 1.0]

    def versteuern(gewinn):
        nonlocal verlusttopf, steuern, cash
        if not mit_steuer:
            return
        if gewinn < 0:
            verlusttopf += -gewinn
            return
        verrechnet = min(verlusttopf, gewinn)
        verlusttopf -= verrechnet
        gewinn -= verrechnet
        s = gewinn * STEUERSATZ
        cash -= s
        steuern += s

    def cash_ausgleichen():
        """Reicht das Cash nicht für die Steuer, wird ETF verkauft."""
        nonlocal etf, cash, einstand
        if cash < 0 and etf > 0:
            anteil = min(1.0, -cash / etf)
            etf -= -cash
            einstand *= 1 - anteil
            cash = 0.0

    auftrag = None
    for i in range(1, n):
        # 1. Rendite des Tages: ETF mit Hebel, Cash mit Zins
        index = kurse[i] / kurse[i - 1] - 1
        rendite_etf = hebel * index - (hebel - 1) * (zinsen[i] + AUFSCHLAG) / 252 - GEBUEHR[hebel] / 252
        etf *= 1 + rendite_etf
        zins_heute = cash * zinsen[i] / 252
        cash += zins_heute
        zinsen_jahr += zins_heute
        if etf < 0:
            etf = 0.0
        # 2. gestrigen Auftrag ausführen
        if auftrag is not None:
            gesamt = etf + cash
            etf_neu = auftrag * gesamt
            betrag = etf_neu - etf
            if abs(betrag) > 1e-9:
                trades += 1
                if betrag < 0:            # verkaufen: anteiligen Gewinn versteuern
                    anteil = -betrag / etf if etf else 0
                    if anteil > 0:
                        versteuern((etf - einstand) * anteil * (1 - teilfreistellung))
                    einstand *= 1 - anteil
                    etf = etf_neu
                    cash += -betrag
                    cash -= -betrag * KOSTEN
                else:                     # kaufen
                    etf = etf_neu
                    cash -= betrag
                    einstand += betrag
                    kaeufe_jahr += betrag
                    cash -= betrag * KOSTEN
            auftrag = None
            cash_ausgleichen()
        # 3. Signal für morgen
        if ziel is not None:
            z = ziel[i]
            gesamt = etf + cash
            aktuell = etf / gesamt if gesamt > 0 else 0
            if isinstance(z, tuple):      # Vol-Targeting
                anteil, wochenende, trend = z
                if trend != letzter_trend or (wochenende and abs(anteil - aktuell) > 0.125):
                    auftrag = anteil
                letzter_trend = trend
            elif abs(z - aktuell) > 0.5:  # rein oder raus
                auftrag = z
        # 4. Jahresende: Zinsen und Vorabpauschale versteuern
        jahresende = i == n - 1 or tage[i + 1].year != tage[i].year
        if jahresende and mit_steuer:
            versteuern(zinsen_jahr)
            zinsen_jahr = 0.0
            if i != n - 1 and etf > 0:
                basisertrag = etf_jahresanfang * BASISZINS.get(tage[i].year, 0) / 100 * 0.7
                gewinn_jahr = etf - etf_jahresanfang - kaeufe_jahr
                pauschale = max(0.0, min(basisertrag, gewinn_jahr))
                versteuern(pauschale * (1 - teilfreistellung))
                einstand += pauschale
            cash_ausgleichen()
        if jahresende:
            etf_jahresanfang = etf
            kaeufe_jahr = 0.0
        verlauf.append(etf + cash)
        gesamt = etf + cash
        hebel_im_depot.append(hebel * etf / gesamt if gesamt > 0 else 0)
    if mit_steuer:                        # am Ende alles verkaufen
        versteuern((etf - einstand) * (1 - teilfreistellung))
        versteuern(zinsen_jahr)
        verlauf[-1] = etf + cash
    return verlauf, hebel_im_depot, trades, steuern


def kennzahlen(tage, verlauf, hebel_im_depot, trades):
    jahre = (tage[-1] - tage[0]).days / 365.25
    rpa = (verlauf[-1] / verlauf[0]) ** (1 / jahre) - 1 if verlauf[-1] > 0 else -1
    tag = [verlauf[i] / verlauf[i - 1] - 1 for i in range(1, len(verlauf) - 1) if verlauf[i - 1] > 0]
    mittel = sum(tag) / len(tag)
    schwankung = math.sqrt(sum((x - mittel) ** 2 for x in tag) / len(tag) * 252)
    hoch = 0
    einbruch = 0
    for w in verlauf:
        hoch = max(hoch, w)
        einbruch = max(einbruch, 1 - w / hoch)
    zins = zins_reihe(tage)
    zins_schnitt = sum(zins) / len(zins)
    return dict(cagr=rpa, vol=schwankung, sharpe=rpa / schwankung, sharpe_rf=(rpa - zins_schnitt) / schwankung, mdd=-einbruch,
                calmar=rpa / einbruch if einbruch else 0, final=verlauf[-1],
                expo=sum(hebel_im_depot) / len(hebel_im_depot), trades_py=trades / jahre)


# (Name im Bericht, Hebel des ETFs, Variante, Teilfreistellung)
VARIANTEN = [("1x Kaufen & Halten", 1, "halten", 0.3), ("2x Filter (Basis)", 2, "basis", 0.0),
             ("2x Filter + DD-Stopp", 2, "ddstopp", 0.0), ("Vol-Targeting + Filter", 2, "vt", 0.0),
             ("Vol-Targeting ohne Filter", 2, "vt_ohne", 0.0),
             ("Vol-Targeting ohne Hebel (Idee des Kollegen)", 1, "vt1", 0.3), ("Vol-Targeting + Filter bis 3x", 3, "vt3", 0.0)]

if __name__ == "__main__":
    aus = dict(main=[], oos=[], crises=[], curve=[], roll=[])
    for sym in ("SPY", "QQQ"):
        tage = handelstage(sym)
        schnitt = int(len(tage) * 0.8)
        for name, hebel, var, tf in VARIANTEN:
            vor, expo, trades, _ = simuliere(sym, tage, hebel, var, False, tf)
            nach, _, _, steuern = simuliere(sym, tage, hebel, var, True, tf)
            a = kennzahlen(tage, vor, expo, trades)
            b = kennzahlen(tage, nach, expo, trades)
            aus["main"].append(dict(asset=sym, variante=name, cagr_vor=a["cagr"], cagr_nach=b["cagr"], vol=a["vol"],
                                    sharpe=a["sharpe"], sharpe_rf=a["sharpe_rf"], mdd=a["mdd"], calmar=a["calmar"],
                                    final_vor=a["final"], final_nach=b["final"], mdd_nach=b["mdd"],
                                    calmar_nach=b["cagr"] / -b["mdd"], expo=a["expo"], trades_py=a["trades_py"], steuern=steuern))
            # erste 80 % und letzte 20 % getrennt
            for teil, tname in ((tage[:schnitt], "erste 80 %"), (tage[schnitt:], "letzte 20 %")):
                v1, e1, t1, _ = simuliere(sym, teil, hebel, var, False, tf)
                v2, _, _, _ = simuliere(sym, teil, hebel, var, True, tf)
                k1 = kennzahlen(teil, v1, e1, t1)
                k2 = kennzahlen(teil, v2, e1, t1)
                aus["oos"].append(dict(asset=sym, variante=name, teil=tname, von=teil[0].isoformat(), bis=teil[-1].isoformat(),
                                       cagr_vor=k1["cagr"], cagr_nach=k2["cagr"], mdd=k1["mdd"], sharpe=k1["sharpe"]))
            # Krisen (vor Steuern)
            for kname, von, bis in KRISEN:
                if von < tage[0]:
                    continue
                ia = next(i for i, d in enumerate(tage) if d >= von)
                ib = max(i for i, d in enumerate(tage) if d <= bis)
                aus["crises"].append(dict(asset=sym, variante=name, krise=kname, rendite=vor[ib] / vor[ia] - 1))
            # Monatswerte für die Diagramme
            enden, pos = monatsende_positionen(tage)
            hoch = 0
            hochs = []
            for w in vor:
                hoch = max(hoch, w)
                hochs.append(hoch)
            for d, i in zip(enden, pos):
                aus["curve"].append(dict(asset=sym, variante=name, datum=d.isoformat(), wert=round(nach[i], 2), vor=round(vor[i], 2),
                                         dd=round(vor[i] / hochs[i] - 1, 4), expo=round(expo[i], 3)))
    with open("report/overlay.json", "w") as f:
        json.dump(aus, f, ensure_ascii=False)

    for r in aus["main"]:
        print("%s %-26s CAGR %5.1f%% -> %5.1f%%  vol %5.1f%%  Sharpe %.2f (rf %.2f)  MDD %5.1f%%  Calmar %.2f  expo %.2f  trades/J %.1f  End %s -> %s"
              % (r["asset"], r["variante"], 100 * r["cagr_vor"], 100 * r["cagr_nach"], 100 * r["vol"], r["sharpe"], r["sharpe_rf"],
                 100 * r["mdd"], r["calmar"], r["expo"], r["trades_py"], "{:,.0f}".format(r["final_vor"]), "{:,.0f}".format(r["final_nach"])))
    for r in aus["oos"]:
        print("  %s %-26s %-11s CAGR %5.1f%% -> %5.1f%%  MDD %5.1f%%  Sharpe %.2f" % (r["asset"], r["variante"], r["teil"], 100 * r["cagr_vor"], 100 * r["cagr_nach"], 100 * r["mdd"], r["sharpe"]))
    for r in aus["crises"]:
        print("  %s %-26s %-15s %+5.0f%%" % (r["asset"], r["variante"], r["krise"], 100 * r["rendite"]))
