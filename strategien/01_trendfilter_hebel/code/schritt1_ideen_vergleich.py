#!/usr/bin/env python3
"""SCHRITT 1 – Drei bekannte Ideen im Vergleich (der allererste Test).

Frage: Welche einfache Strategie mit Tageskursen ist überhaupt einen genaueren Blick wert?

Getestete Ideen (Regeln vor dem Test festgelegt):
  A  Trendfilter: S&P 500 (bzw. Nasdaq 100) halten, solange der Kurs über seinem
     200-Tage-Durchschnitt liegt, sonst Cash.
       A1 = jeden Tag prüfen, A2 = nur am Monatsende prüfen
  B  Donchian („Turtle Trading“) auf 9 ETFs, je 1/9 des Geldes:
     kaufen bei neuem 55-Tage-Hoch, verkaufen bei neuem 20-Tage-Tief
  C  Dual Momentum: am Monatsende die 2 ETFs mit dem stärksten 12-Monats-Anstieg halten
     (je 50 %), aber nur wenn dieser Anstieg positiv ist, sonst Cash

Vereinfachte Annahmen (nur für diesen ersten Vergleich):
  Signal am Schlusskurs von Tag t, gehandelt am Schlusskurs von Tag t+1.
  0,05 % Kosten pro Kauf/Verkauf, Cash bringt keine Zinsen, keine Steuern.
Vergleich: S&P 500 kaufen und halten, sowie 60 % Aktien / 40 % Anleihen.

Ergebnis: A2 (Trendfilter am Monatsende) war der beste Kandidat → daraus wurde Strategie 01.

Aufruf:  python3 schritt1_ideen_vergleich.py      (gibt eine Tabelle in der Konsole aus)
"""
import datetime as dt
import math
import random
import statistics as st

from grundlagen import ALLE_ETFS, KURSE, monatsenden

KOSTEN = 5 / 1e4        # 0,05 % pro Kauf oder Verkauf


def gemeinsame_tage(symbole):
    """Handelstage, an denen alle angegebenen ETFs einen Kurs haben (bis gestern)."""
    tage = sorted(set.intersection(*(set(KURSE[s]) for s in symbole)))
    return [d for d in tage if d < dt.date.today()]


def simuliere(tage, ziel_gewichte, symbole):
    """Spielt eine Strategie Tag für Tag durch.

    ziel_gewichte(i) gibt am Schlusskurs von Tag i die gewünschte Aufteilung zurück,
    z. B. {"SPY": 1.0} = alles in SPY, {} = alles in Cash, None = nichts ändern.
    Umgesetzt wird erst am nächsten Tag. Gibt (Depotwert-Verlauf, Anzahl Trades) zurück.
    """
    depot = [1.0]                                  # Depotwert, Start = 1
    gewicht = {s: 0.0 for s in symbole}            # aktuelle Aufteilung
    trades = 0
    start = ziel_gewichte(0)
    offen = {s: start.get(s, 0.0) for s in symbole} if start else None   # Auftrag für morgen
    for i in range(1, len(tage)):
        gestern, heute = tage[i - 1], tage[i]
        rendite = sum(gewicht[s] * (KURSE[s][heute] / KURSE[s][gestern] - 1) for s in symbole)
        wert = depot[-1] * (1 + rendite)
        if wert > 0:   # Gewichte verschieben sich mit den Kursen
            gewicht = {s: gewicht[s] * (KURSE[s][heute] / KURSE[s][gestern]) * depot[-1] / wert for s in symbole}
        if offen is not None:                      # gestrigen Auftrag heute ausführen
            umschichtung = sum(abs(offen[s] - gewicht[s]) for s in symbole)
            trades += sum(1 for s in symbole if abs(offen[s] - gewicht[s]) > 0.02)
            wert *= 1 - umschichtung * KOSTEN
            gewicht = dict(offen)
            offen = None
        depot.append(wert)
        ziel = ziel_gewichte(i)
        if ziel is not None and any(abs(ziel.get(s, 0) - gewicht[s]) > 1e-9 for s in symbole):
            offen = {s: ziel.get(s, 0.0) for s in symbole}
    return depot, trades


def kennzahlen(tage, depot):
    """Rendite pro Jahr, Schwankung, Sharpe, größter Einbruch, schlechtestes Jahr und
    die Wahrscheinlichkeit, nach 5 Jahren im Minus zu sein (Zufallsziehung aus Monatsrenditen)."""
    jahre = (tage[-1] - tage[0]).days / 365.25
    rendite_pa = depot[-1] ** (1 / jahre) - 1
    tagesrenditen = [depot[i] / depot[i - 1] - 1 for i in range(1, len(depot))]
    schwankung = st.pstdev(tagesrenditen) * math.sqrt(252)
    hoch = 0
    einbruch = 0
    for w in depot:
        hoch = max(hoch, w)
        einbruch = max(einbruch, 1 - w / hoch)
    je_jahr = {}
    for d, w in zip(tage, depot):
        je_jahr.setdefault(d.year, [w, w])[1] = w
    jahresrenditen = {y: v[1] / v[0] - 1 for y, v in je_jahr.items()}
    # Monatsrenditen für die Zufallsziehung
    enden = sorted(monatsenden(tage) | {tage[-1]})
    pos = {d: i for i, d in enumerate(tage)}
    monatsrenditen = [depot[pos[enden[k]]] / depot[pos[enden[k - 1]]] - 1 for k in range(1, len(enden))]
    random.seed(11)
    fuenf_jahre = [math.prod(1 + random.choice(monatsrenditen) for _ in range(60)) for _ in range(10000)]
    return {"cagr": rendite_pa, "vol": schwankung, "sharpe": rendite_pa / schwankung if schwankung else 0,
            "mdd": einbruch, "worst_year": min(jahresrenditen.values()),
            "p_loss_5y": sum(x < 1 for x in fuenf_jahre) / len(fuenf_jahre)}


def durchschnitt(symbol, tage, i, n):
    """Durchschnitt der letzten n Schlusskurse bis einschließlich Tag i (None, wenn zu wenig Daten)."""
    if i < n - 1:
        return None
    return sum(KURSE[symbol][tage[k]] for k in range(i - n + 1, i + 1)) / n


# ---------------------------------------------------------------- Strategien

def idee_a_trendfilter(symbol, nur_monatsende):
    """A: über der 200-Tage-Linie investiert, darunter Cash."""
    def baue(tage):
        enden = monatsenden(tage)

        def ziel(i):
            if nur_monatsende and tage[i] not in enden:
                return None
            linie = durchschnitt(symbol, tage, i, 200)
            if linie is None:
                return {}
            return {symbol: 1.0} if KURSE[symbol][tage[i]] > linie else {}
        return ziel
    return baue


def idee_b_donchian(tage):
    """B: je ETF kaufen bei 55-Tage-Hoch, verkaufen bei 20-Tage-Tief."""
    investiert = {s: False for s in ALLE_ETFS}

    def ziel(i):
        if i < 55:
            return None
        for s in ALLE_ETFS:
            kurs = KURSE[s][tage[i]]
            hoch55 = max(KURSE[s][tage[k]] for k in range(i - 55, i))
            tief20 = min(KURSE[s][tage[k]] for k in range(i - 20, i))
            if not investiert[s] and kurs > hoch55:
                investiert[s] = True
            elif investiert[s] and kurs < tief20:
                investiert[s] = False
        return {s: 1 / len(ALLE_ETFS) for s in ALLE_ETFS if investiert[s]}
    return ziel


def idee_c_dual_momentum(tage):
    """C: am Monatsende die 2 stärksten ETFs der letzten 12 Monate (nur wenn im Plus)."""
    enden = monatsenden(tage)

    def ziel(i):
        if tage[i] not in enden or i < 252:
            return None
        anstieg = {s: KURSE[s][tage[i]] / KURSE[s][tage[i - 252]] - 1 for s in ALLE_ETFS}
        beste_zwei = sorted(ALLE_ETFS, key=lambda s: -anstieg[s])[:2]
        return {s: 0.5 for s in beste_zwei if anstieg[s] > 0}
    return ziel


def vergleich_halten(symbol):
    """Einmal kaufen und nie wieder handeln."""
    def baue(tage):
        return lambda i: {symbol: 1.0} if i == 0 else None
    return baue


def vergleich_60_40(tage):
    """60 % S&P 500 / 40 % Anleihen, jeden Monat zurück auf 60/40."""
    enden = monatsenden(tage)
    return lambda i: {"SPY": 0.6, "IEF": 0.4} if i == 0 or tage[i] in enden else None


# ---------------------------------------------------------------- Auswertung

def teste(name, tage, baue, symbole):
    depot, trades = simuliere(tage, baue(tage), symbole)
    jahre = (tage[-1] - tage[0]).days / 365.25
    return name, kennzahlen(tage, depot), trades / jahre, depot


def zeige(zeilen):
    print("  %-34s %7s %6s %7s %8s %9s %8s %7s" % ("", "CAGR", "Vol", "Sharpe", "MaxDD", "Schl.Jahr", "Tr/Jahr", "P(Verl.5J)"))
    for name, k, trades_pa, _ in zeilen:
        print("  %-34s %+6.1f%% %5.1f%% %7.2f %7.1f%% %+8.1f%% %8.1f %8.1f%%"
              % (name, 100 * k["cagr"], 100 * k["vol"], k["sharpe"], 100 * k["mdd"], 100 * k["worst_year"],
                 trades_pa, 100 * k["p_loss_5y"]))


def teste_80_20(tage, baue, symbole, baue_vergleich, symbole_vergleich):
    """Erste 80 % und letzte 20 % der Zeit getrennt testen, jeweils gegen den Vergleich."""
    schnitt = int(len(tage) * 0.8)
    ergebnis = []
    for teil in (tage[:schnitt], tage[schnitt:]):
        _, k, _, _ = teste("", teil, baue, symbole)
        _, v, _, _ = teste("", teil, baue_vergleich, symbole_vergleich)
        ergebnis.append((teil[0], teil[-1], k, v))
    return ergebnis


if __name__ == "__main__":
    # A: Trendfilter auf S&P 500 und Nasdaq 100, lange Historie
    for sym in ("SPY", "QQQ"):
        tage = gemeinsame_tage([sym])
        print("\n=== A Trendfilter %s  %s .. %s" % (sym, tage[0], tage[-1]))
        zeilen = [teste("%s kaufen & halten" % sym, tage, vergleich_halten(sym), [sym]),
                  teste("A1 200-Tage-Linie, täglich", tage, idee_a_trendfilter(sym, False), [sym]),
                  teste("A2 200-Tage-Linie, Monatsende", tage, idee_a_trendfilter(sym, True), [sym])]
        zeige(zeilen)
        for name, baue in (("A1", idee_a_trendfilter(sym, False)), ("A2", idee_a_trendfilter(sym, True))):
            for von, bis, k, v in teste_80_20(tage, baue, [sym], vergleich_halten(sym), [sym]):
                print("    %s %s..%s: CAGR %+.1f%% Sharpe %.2f MaxDD %.0f%% | B&H CAGR %+.1f%% Sharpe %.2f MaxDD %.0f%%"
                      % (name, von, bis, 100 * k["cagr"], k["sharpe"], 100 * k["mdd"], 100 * v["cagr"], v["sharpe"], 100 * v["mdd"]))

    # B und C: alle 9 ETFs, gemeinsamer Zeitraum (ab 2006)
    tage = gemeinsame_tage(ALLE_ETFS)
    print("\n=== B/C Multi-Asset (9 ETFs)  %s .. %s" % (tage[0], tage[-1]))
    zeilen = [teste("SPY kaufen & halten", tage, vergleich_halten("SPY"), ALLE_ETFS),
              teste("60/40 SPY/IEF", tage, vergleich_60_40, ALLE_ETFS),
              teste("B Donchian 55/20", tage, idee_b_donchian, ALLE_ETFS),
              teste("C Dual-Momentum Top-2", tage, idee_c_dual_momentum, ALLE_ETFS)]
    zeige(zeilen)
    for name, baue in (("B", idee_b_donchian), ("C", idee_c_dual_momentum)):
        for von, bis, k, v in teste_80_20(tage, baue, ALLE_ETFS, vergleich_60_40, ALLE_ETFS):
            print("    %s %s..%s: CAGR %+.1f%% Sharpe %.2f MaxDD %.0f%% | 60/40 CAGR %+.1f%% Sharpe %.2f MaxDD %.0f%%"
                  % (name, von, bis, 100 * k["cagr"], k["sharpe"], 100 * k["mdd"], 100 * v["cagr"], v["sharpe"], 100 * v["mdd"]))

    # Verhalten in Krisen
    print("\n  Krisen (Rendite im Zeitraum):")
    krisen = [("Finanzkrise", dt.date(2007, 10, 9), dt.date(2009, 3, 9)), ("Corona", dt.date(2020, 2, 19), dt.date(2020, 3, 23)),
              ("2022", dt.date(2022, 1, 3), dt.date(2022, 10, 12))]
    pos = {d: i for i, d in enumerate(tage)}
    for name, k, trades_pa, depot in zeilen:
        teile = []
        for kname, von, bis in krisen:
            a = min(i for d, i in pos.items() if d >= von)
            b = max(i for d, i in pos.items() if d <= bis)
            teile.append("%s %+.0f%%" % (kname, 100 * (depot[b] / depot[a] - 1)))
        print("    %-26s %s" % (name, " | ".join(teile)))
