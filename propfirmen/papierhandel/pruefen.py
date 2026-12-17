#!/usr/bin/env python3
"""Prüft, dass signal_kern.py für jede Woche seit 2006 dieselben Aktien wählt wie der Backtest.

Nutzt dieselben Kursdateien und denselben Stichtag wie der Backtest. Aufruf: python3 pruefen.py
"""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "01_propchallenge_91", "code"))
import grundlagen as G  # noqa: E402
import signal_kern as K  # noqa: E402

m = K.Markt(G.ORDNER_AKTIEN, os.path.join(G.pfade.INDIZES, "SPY.json"), bis=G.DATEN_BIS)
neu, alt = m.alle_wochen(), G.WOCHEN
abw = [(a, b) for a, b in zip(alt, neu) if a[0] != b[0] or a[2] != b[2]]
print("Wochen Backtest: %d, Papierhandel-Kern: %d, Abweichungen: %d" % (len(alt), len(neu), len(abw) + abs(len(alt) - len(neu))))
for a, b in abw[:10]:
    print("  ", a[0].date(), a[2], "<->", b[0].date(), b[2])
sys.exit(1 if abw or len(alt) != len(neu) else 0)
