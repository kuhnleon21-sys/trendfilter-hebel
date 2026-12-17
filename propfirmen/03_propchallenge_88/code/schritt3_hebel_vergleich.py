#!/usr/bin/env python3
"""SCHRITT 3 – Welcher Hebel? 100 Challenges je Hebelstufe (1x bis 3x), ohne Kosten, festes Limit.

Zeigt, warum 1,25x gewählt wurde: Mehr Hebel macht die Challenge schneller, kostet aber Erfolgsquote,
vor allem durch das Tageslimit von −5 %.
Ergebnis: report/hebel_vergleich.json
"""
import json
from multiprocessing import Pool

import numpy as np
import pandas as pd

from grundlagen import ERSTER_TAG, LETZTER_TAG, simuliere, kennzahlen
from schritt2_challenges import ANZAHL, challenge

STUFEN = (1.0, 1.25, 1.5, 2.0, 2.5, 3.0)


def stufe(hebel):
    depot = simuliere(ERSTER_TAG, LETZTER_TAG, 0.0, False, hebel=hebel, zins=False)
    moegliche = depot.index[depot.index <= LETZTER_TAG - pd.Timedelta(days=365)]
    starts = [moegliche[int(i)] for i in np.linspace(0, len(moegliche) - 1, ANZAHL)]
    res = [challenge(depot, st, False) for st in starts]
    ok = [(ende - st).days for st, (r, ende, _) in zip(starts, res) if r == "bestanden"]
    k = kennzahlen(depot)
    return {"hebel": hebel, "cagr": k["cagr"], "mdd": k["mdd"], "bestanden": len(ok),
            "tageslimit": sum(g == "Tageslimit" for _, _, g in res), "median": float(np.median(ok)),
            "bis_30": sum(d <= 30 for d in ok), "bis_60": sum(d <= 60 for d in ok), "bis_90": sum(d <= 90 for d in ok)}


if __name__ == "__main__":
    with Pool(len(STUFEN)) as p:
        stufen = p.map(stufe, STUFEN)
    json.dump({"stufen": stufen}, open("report/hebel_vergleich.json", "w"), indent=1)
    for z in stufen:
        print("%gx  bestanden %3d  Tageslimit %2d  Median %4.0f Tage  in 60/90: %2d %2d" % (
            z["hebel"], z["bestanden"], z["tageslimit"], z["median"], z["bis_60"], z["bis_90"]))
