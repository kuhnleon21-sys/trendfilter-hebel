"""Grundlagen für Strategie 01: Kursdaten, Zinsen, Monatsenden und Krisen.

Alle Schritte (schritt1 … schritt5) holen sich ihre Daten von hier, damit überall dieselben Zahlen benutzt werden.

Begriffe, die im ganzen Code vorkommen:
    tage       Liste der Handelstage (datetime.date), aufsteigend sortiert
    kurs       Schlusskurs inkl. Dividenden („adjusted close“) von Yahoo Finance
    zins       Geldmarktzins pro Jahr als Dezimalzahl (0,04 = 4 %), aus den US-T-Bills (^IRX)
    hebel      1 = normaler ETF, 2 = doppelter Hebel, 3 = dreifacher …
"""
import datetime as dt
import json
import os
import sys

# Gemeinsame Pfade des Repos (Ordner gemeinsam/) einbinden
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "gemeinsam"))
import pfade  # noqa: E402

# Die 9 ETFs, für die Kursdaten vorliegen (S&P 500, Nasdaq 100, Europa/Japan, Schwellenländer,
# lange und mittlere US-Anleihen, Gold, Rohstoffe, Immobilien)
ALLE_ETFS = ["SPY", "QQQ", "EFA", "EEM", "TLT", "IEF", "GLD", "DBC", "VNQ"]

# Letzter Datenstand für die Berichte. Fester Stichtag, damit die Berichte reproduzierbar bleiben.
DATEN_BIS = dt.date(2026, 12, 12)

# Wichtige Krisen: (Name, Beginn, Ende)
KRISEN = [("Dotcom-Crash", dt.date(2000, 3, 24), dt.date(2002, 10, 9)),
          ("Finanzkrise", dt.date(2007, 10, 9), dt.date(2009, 3, 9)),
          ("Corona-Crash", dt.date(2020, 2, 19), dt.date(2020, 3, 23)),
          ("Zinswende 2022", dt.date(2022, 1, 3), dt.date(2022, 10, 12))]


def _lade_yahoo(symbol):
    """Liest eine gespeicherte Yahoo-Antwort aus gemeinsam/daten/indizes/."""
    with open(os.path.join(pfade.INDIZES, "%s.json" % symbol)) as f:
        return json.load(f)["chart"]["result"][0]


def lade_kurse(symbol):
    """Tageskurse eines ETFs als {datum: kurs}. Kurse sind dividendenbereinigt."""
    daten = _lade_yahoo(symbol)
    kurse = daten["indicators"]["adjclose"][0]["adjclose"]
    return {dt.date.fromtimestamp(t): k for t, k in zip(daten["timestamp"], kurse) if k}


def lade_zinsen():
    """Geldmarktzins (US-T-Bills, ^IRX) in Prozent als {datum: zins}."""
    daten = _lade_yahoo("IRX")
    werte = daten["indicators"]["quote"][0]["close"]
    return {dt.date.fromtimestamp(t): z for t, z in zip(daten["timestamp"], werte) if z is not None}


KURSE = {s: lade_kurse(s) for s in ALLE_ETFS}
ZINSEN_PROZENT = lade_zinsen()


def handelstage(symbol, bis=DATEN_BIS):
    """Alle Handelstage eines ETFs vor dem Stichtag."""
    return sorted(d for d in KURSE[symbol] if d < bis)


def zins_reihe(tage):
    """Geldmarktzins pro Jahr für jeden Handelstag (als Dezimalzahl).
    Fehlt an einem Tag ein Wert, gilt der letzte bekannte (am Anfang 4 %)."""
    letzter = 4.0
    reihe = []
    for d in tage:
        if d in ZINSEN_PROZENT:
            letzter = ZINSEN_PROZENT[d]
        reihe.append(letzter / 100)
    return reihe


def monatsenden(tage):
    """Menge der letzten Handelstage jedes Monats (der allerletzte Tag der Liste zählt nicht)."""
    return {tage[i] for i in range(len(tage) - 1) if tage[i].month != tage[i + 1].month}


def monatsende_positionen(tage):
    """Monatsenden plus letzter Tag, und ihre Positionen in der Liste tage.
    Gibt (liste_der_daten, liste_der_positionen) zurück."""
    enden = sorted(monatsenden(tage) | {tage[-1]})
    position = {d: i for i, d in enumerate(tage)}
    return enden, [position[d] for d in enden]
