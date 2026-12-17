#!/usr/bin/env python3
"""Papierhandel für Propchallenge 91 % (Momentum-Woche, ohne Hebel): Kaufliste, Tagebuch, Vergleich mit dem Backtest.

  python3 papier.py montag  --konto 100000         Montag nach 15:30 Uhr (US-Börse offen): Signal und Kaufliste
  python3 papier.py freitag --konto 101250 --tief 99400
                                                   Freitag nach Börsenschluss: Kontostand eintragen, Vergleich mit dem Backtest
  python3 papier.py bilanz                         Alle Wochen im Überblick, Prüfung der Abbruchregel

  --datum JJJJ-MM-TT   anderer Montag bzw. Freitag (zum Nachtragen)
  --offline            keine neuen Kurse laden (nimmt die zuletzt geladenen)

Das Tagebuch liegt in journal/ (nicht im Repo, weil es deine Kontodaten enthält).
"""
import argparse
import csv
import datetime as dt
import os

import numpy as np
import pandas as pd

import signal_kern as K

HIER = os.path.dirname(os.path.abspath(__file__))
JOURNAL = os.path.join(HIER, "journal")
TRADES, WOCHEN = os.path.join(JOURNAL, "trades.csv"), os.path.join(JOURNAL, "wochen.csv")
TRADE_FELDER = ["montag", "aktie", "waehrung", "stueck_plan", "kurs_plan", "kauf_kurs", "verkauf_kurs", "gebuehren_usd", "notiz"]
WOCHEN_FELDER = ["montag", "freitag", "aktien", "konto_montag", "konto_freitag", "konto_tief", "rendite_papier", "rendite_backtest", "abweichung"]

# Abbruchregel, vor dem Start festgelegt (siehe LIESMICH.md)
MIN_WOCHEN = 8               # erst ab 8 Handelswochen bewerten
MAX_GEBUEHR_JE_WOCHE = 0.0015  # im Schnitt mehr als 0,15 % schlechter als der Backtest je Handelswoche -> Stopp
MAX_EINZEL = 0.015           # eine Woche mehr als 1,5 Prozentpunkte daneben -> einzeln prüfen
MAX_SUMME = 0.03             # zusammen mehr als 3 Prozentpunkte hinter dem Backtest -> Stopp
TAGESLIMIT = 0.05            # FTMO: Konto nie mehr als 5 % des Startkapitals unter dem Saldo vom Montag


def markt(offline):
    symbole = K.AKTIEN + ["SPY", "EURUSD=X"]
    if not offline:
        print("Lade aktuelle Kurse von Yahoo ...")
        for s in symbole:
            K.lade_neu(s)
    return K.Markt(K.ORDNER_LIVE, os.path.join(K.ORDNER_LIVE, "SPY.json"))


def eurusd():
    df = K.lade_yahoo(os.path.join(K.ORDNER_LIVE, "EURUSD=X.json"))
    return df["Close"].dropna()


def lies(pfad):
    return list(csv.DictReader(open(pfad))) if os.path.exists(pfad) else []


def schreibe(pfad, felder, zeilen):
    os.makedirs(JOURNAL, exist_ok=True)
    with open(pfad, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=felder)
        w.writeheader()
        w.writerows(zeilen)


def montag(a):
    mo = pd.Timestamp(a.datum) if a.datum else pd.Timestamp(dt.date.today())
    m = markt(a.offline)
    s = m.signal(mo)
    print("\n=== Signal für Montag %s ===" % mo.date())
    if "aussetzen" in s:
        print("Diese Woche NICHT handeln:", s["aussetzen"])
        return
    print("Marktfilter: SPY %.2f %s EMA50 %.2f (Freitag %s)  ->  %s" % (
        s["spy"], ">" if s["spy_ok"] else "<=", s["spy_ema50"], s["freitag_vorher"].date(), "AN" if s["spy_ok"] else "AUS: alles in Cash"))
    if s["offen_fehlt"]:
        print("ACHTUNG: Für %s fehlt noch die Montags-Eröffnung. Später noch einmal starten (US-Aktien ab 15:30 Uhr)." % ", ".join(s["offen_fehlt"]))
    print("Kandidaten (Momentum > 0 und Montag höher eröffnet): %s" % (", ".join(s["kandidaten"]) or "keine"))
    if not s["wahl"]:
        print("\nKeine Aktie diese Woche: Konto bleibt in Cash. (Wenn 30 Tage ohne Trade: Mini-Trade wegen FTMO-Inaktivität.)")
        return
    fx = eurusd().iloc[-1]
    fr = mo + pd.Timedelta(days=4)
    print("\nKAUFEN zum Montagsschluss (EU-Aktien vor 17:30 Uhr, US-Aktien vor 22:00 Uhr), je 20 %% des Kontos = %.0f USD:" % (a.konto * K.ANTEIL))
    print("%-8s %-4s %12s %12s   %s" % ("Aktie", "Whg", "Kurs jetzt", "Stück", "(Stück auf 2 Stellen; ganze Stück: abrunden)"))
    neu = []
    for t in s["wahl"]:
        kurs = m.close.loc[mo, t]
        wert = a.konto * K.ANTEIL / (fx if K.WAEHRUNG[t] == "EUR" else 1.0)
        stueck = wert / kurs
        print("%-8s %-4s %12.2f %12.2f" % (t, K.WAEHRUNG[t], kurs, stueck))
        neu.append({"montag": str(mo.date()), "aktie": t, "waehrung": K.WAEHRUNG[t], "stueck_plan": "%.2f" % stueck,
                    "kurs_plan": "%.2f" % kurs, "kauf_kurs": "", "verkauf_kurs": "", "gebuehren_usd": "", "notiz": ""})
    print("EUR/USD: %.4f" % fx)
    print("\nVERKAUFEN: alle Positionen am Freitag %s zum Schluss (EU vor 17:30, US vor 22:00 Uhr)." % fr.date())
    print("Tageslimit im Blick: Konto nie unter %.0f USD (Saldo Montag − 5 %% des Startkapitals, falls Konto = Startkapital)." % (a.konto * (1 - TAGESLIMIT)))
    alt = [z for z in lies(TRADES) if z["montag"] != str(mo.date())]
    schreibe(TRADES, TRADE_FELDER, alt + neu)
    print("\nEingetragen in journal/trades.csv. Bitte dort die echten Kauf- und Verkaufskurse und Gebühren ergänzen.")


def backtest_rendite(m, mo, fr, wahl, fx):
    """Wochenrendite laut Backtest: Kauf Montagsschluss, Verkauf Freitagsschluss, je 20 %, EU-Aktien in USD gerechnet."""
    r = 0.0
    for t in wahl:
        a0, a1 = m.adj[t].ffill().loc[mo], m.adj[t].ffill().loc[fr]
        f = (fx.asof(fr) / fx.asof(mo)) if K.WAEHRUNG[t] == "EUR" else 1.0
        r += K.ANTEIL * (a1 / a0 * f - 1)
    return r


def freitag(a):
    fr = pd.Timestamp(a.datum) if a.datum else pd.Timestamp(dt.date.today())
    mo = fr - pd.Timedelta(days=4)
    m = markt(a.offline)
    s = m.signal(mo)
    wahl = s.get("wahl", [])
    wochen = [z for z in lies(WOCHEN) if z["montag"] != str(mo.date())]
    vorher = [z for z in lies(WOCHEN) if z["montag"] < str(mo.date())]
    konto_mo = float(vorher[-1]["konto_freitag"]) if vorher else a.start
    rp = a.konto / konto_mo - 1
    rb = backtest_rendite(m, mo, fr, wahl, eurusd()) if wahl and fr in m.tage else 0.0
    print("\n=== Woche %s bis %s ===" % (mo.date(), fr.date()))
    print("Aktien: %s" % (", ".join(wahl) or "keine (Cash)"))
    print("Papierhandel: %s   Backtest: %s   Abweichung: %s Prozentpunkte" % (pct(rp), pct(rb), pp(rp - rb)))
    if a.tief is not None:
        abstand = (a.tief - konto_mo) / a.start
        print("Tiefster Stand der Woche: %.0f USD (%s vom Startkapital unter dem Montag)%s" % (
            a.tief, pct(abstand), "  ->  TAGESLIMIT GERISSEN" if abstand <= -TAGESLIMIT else ""))
    if abs(rp - rb) > MAX_EINZEL:
        print("Mehr als %.1f Prozentpunkte daneben: bitte die Trades dieser Woche prüfen (Kurse, Stückzahl, Gebühren)." % (MAX_EINZEL * 100))
    wochen.append({"montag": str(mo.date()), "freitag": str(fr.date()), "aktien": " ".join(wahl), "konto_montag": "%.2f" % konto_mo,
                   "konto_freitag": "%.2f" % a.konto, "konto_tief": "" if a.tief is None else "%.2f" % a.tief,
                   "rendite_papier": "%.6f" % rp, "rendite_backtest": "%.6f" % rb, "abweichung": "%.6f" % (rp - rb)})
    schreibe(WOCHEN, WOCHEN_FELDER, sorted(wochen, key=lambda z: z["montag"]))
    print("Eingetragen in journal/wochen.csv.")


def pp(x):
    return ("%+.2f" % (x * 100)).replace(".", ",")


def pct(x):
    return ("%+.2f %%" % (x * 100)).replace(".", ",")


def bilanz(a):
    w = lies(WOCHEN)
    if not w:
        print("Noch keine Wochen im Tagebuch.")
        return
    handel = [z for z in w if z["aktien"]]
    ab = np.array([float(z["abweichung"]) for z in handel]) if handel else np.zeros(0)
    print("\n=== Bilanz Papierhandel ===")
    print("Wochen: %d, davon mit Aktien: %d" % (len(w), len(handel)))
    print("Konto: %.0f -> %.0f USD (%s)" % (float(w[0]["konto_montag"]), float(w[-1]["konto_freitag"]),
                                            pct(float(w[-1]["konto_freitag"]) / float(w[0]["konto_montag"]) - 1)))
    rp = np.prod([1 + float(z["rendite_papier"]) for z in w]) - 1
    rb = np.prod([1 + float(z["rendite_backtest"]) for z in w]) - 1
    print("Zusammen: Papierhandel %s, Backtest %s, Unterschied %s Prozentpunkte" % (pct(rp), pct(rb), pp(rp - rb)))
    if len(ab):
        print("Je Handelswoche im Schnitt %s gegenüber dem Backtest (Gebühren, Spread, Ausführung)" % ("%+.3f %%" % (ab.mean() * 100)).replace(".", ","))
    gross = [z["montag"] for z in handel if abs(float(z["abweichung"])) > MAX_EINZEL]
    if gross:
        print("Wochen mit mehr als %.1f Prozentpunkten Abweichung: %s" % (MAX_EINZEL * 100, ", ".join(gross)))
    print("\nAbbruchregel:")
    if len(handel) < MIN_WOCHEN:
        print("  Noch zu früh: %d von %d Handelswochen." % (len(handel), MIN_WOCHEN))
        return
    stopp = []
    if ab.mean() < -MAX_GEBUEHR_JE_WOCHE:
        stopp.append("im Schnitt mehr als %.2f %% je Woche schlechter als der Backtest" % (MAX_GEBUEHR_JE_WOCHE * 100))
    if rp - rb < -MAX_SUMME:
        stopp.append("zusammen mehr als %.0f Prozentpunkte hinter dem Backtest" % (MAX_SUMME * 100))
    print("  STOPP: " + "; ".join(stopp) if stopp else "  Bestanden: Papierhandel verhält sich wie der Backtest. Nächster Schritt: echte Challenge.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("befehl", choices=["montag", "freitag", "bilanz"])
    p.add_argument("--konto", type=float, help="aktueller Kontostand in USD")
    p.add_argument("--tief", type=float, help="tiefster Kontostand der Woche in USD (Freitag)")
    p.add_argument("--start", type=float, default=100000.0, help="Startkapital des Kontos (Standard 100.000)")
    p.add_argument("--datum")
    p.add_argument("--offline", action="store_true")
    a = p.parse_args()
    if a.befehl in ("montag", "freitag") and a.konto is None:
        p.error("--konto fehlt")
    {"montag": montag, "freitag": freitag, "bilanz": bilanz}[a.befehl](a)
