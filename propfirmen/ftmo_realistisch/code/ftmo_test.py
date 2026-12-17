#!/usr/bin/env python3
"""FTMO-REALISTISCH – die drei Prop-Varianten (1x / 1,25x / 1,5x) unter den Regeln von FTMO 2-Step.

Regeln vor dem Test festgelegt:
 - Phase 1: Ziel +10 %. Danach Phase 2 mit neuem Konto ab dem nächsten Handelstag: Ziel +5 %. Je mindestens 4 Handelstage.
 - Gesamtlimit: Equity nie unter 90 % des Startkapitals (fest).
 - Tageslimit: Equity nie unter dem Saldo um Mitternacht − 5 % des Startkapitals (FTMO-FAQ). Offene Verluste zählen mit.
   Weil die Strategie die ganze Woche hält, ändert sich der Saldo erst beim Verkauf am Freitag: Das Tageslimit
   wirkt dadurch fast wie ein Wochenlimit.
 - Verlust während des Tages: Abstand zwischen Schluss und Tagestief jeder Aktie, zur Hälfte (mittel) oder ganz
   (streng: alle Aktien gleichzeitig auf Tagestief) angesetzt. Ohne Minutendaten nur so schätzbar.
 - Kosten: Spread je Kauf und Verkauf, Übernachtgebühr (Zins ^IRX + Aufschlag) / 360 je Nacht, mittwochs dreifach.
 - EU-Aktien notieren in Euro, das Konto in Dollar (EUR/USD täglich).
 - Ziel erreicht: am selben Schluss alles verkaufen.
 - Inaktivität: Challenges mit mehr als 30 Tagen ohne Trade werden gezählt (angenommen: ein Mini-Trade hält das Konto offen).

Szenario „0 wie bisher“ bildet den alten Test nach (Kontrolle). Die Schritte 1–5 zeigen, was welcher Punkt kostet.
Aufruf:  python3 ftmo_test.py   ->  report/ftmo.json
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "..", "01_propchallenge_91", "code"))
import grundlagen as G  # noqa: E402  (Signale und Kurse wie in den drei Varianten)
import pfade  # noqa: E402
from daten_laden import lade  # noqa: E402

FX_DATEI = os.path.join(pfade.INDIZES, "EURUSD.json")
if not os.path.exists(FX_DATEI):
    json.dump(lade("EURUSD=X"), open(FX_DATEI, "w"))

TAGE = G.TAGE[G.TAGE >= G.ERSTER_TAG]
FX = G.lade_yahoo(FX_DATEI)["Close"].reindex(G.TAGE).ffill().bfill().reindex(TAGE)
def lade_low(t):
    r = json.load(open(os.path.join(G.ORDNER_AKTIEN, t + ".json")))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["low"], index=pd.to_datetime(r["timestamp"], unit="s").normalize(), dtype=float)
    return s[~s.index.duplicated(keep="last")]
LOW = pd.DataFrame({t: lade_low(t) for t in G.T}).reindex(G.TAGE)
EU = np.array([("." in t) for t in G.T])
fxm = np.where(EU[None, :], FX.values[:, None], 1.0)
A0 = G.ADJ_F.reindex(TAGE).values
A = A0 * fxm                     # Schluss, bereinigt, in USD (ffill für Feiertage)
FAK = (G.ADJ / G.CLOSE).reindex(TAGE).values
AL0 = LOW.reindex(TAGE).values * FAK
AL = AL0 * fxm                       # Tagestief bereinigt in USD (NaN = kein Handel)
NEU = ~np.isnan(G.ADJ.reindex(TAGE).values)                    # an dem Tag gehandelt
ZINS = G.ZINS.reindex(TAGE).values
WT = np.array([d.weekday() for d in TAGE])
IDX = {d: i for i, d in enumerate(TAGE)}
TI = {t: j for j, t in enumerate(G.T)}
EIN = {}
for mo, fr, w in G.WOCHEN:
    if w and mo in IDX and fr in IDX:
        EIN[IDX[mo]] = (IDX[fr], [TI[t] for t in w])
N = len(TAGE)

def phase(i0, ziel, hebel, spread, aufschlag, ref_equity, intraday, A, AL, ZINS, taeglich=False):
    """Spielt eine Phase ab Tag i0 (Konto in Cash). Gibt (ergebnis, endindex, grund, inaktiv) zurück."""
    K = 10000.0
    cash, pos, basis = K, np.zeros(22), np.zeros(22)   # pos = Marktwert, basis = Einstandswert
    exit_i, handelstage, letzter_trade, inaktiv = None, set(), i0, False
    ref = K
    for i in range(i0 + 1, N):
        if pos.any():
            r = np.where(NEU[i], A[i] / A[i - 1], 1.0)
            lo = np.where(NEU[i] & ~np.isnan(AL[i]), np.minimum(AL[i] / A[i - 1], r), r)
            lo = r - intraday * (r - lo)
            eq_lo = cash + (pos * lo).sum()
            pos = pos * np.nan_to_num(r, nan=1.0)
        else:
            eq_lo = cash
        if eq_lo < ref - 0.05 * K: return "durchgefallen", i, "Tageslimit", inaktiv
        if eq_lo < 0.9 * K: return "durchgefallen", i, "Gesamtlimit", inaktiv
        eq = cash + pos.sum()
        if eq < ref - 0.05 * K: return "durchgefallen", i, "Tageslimit", inaktiv
        if eq < 0.9 * K: return "durchgefallen", i, "Gesamtlimit", inaktiv
        # Ziel erreicht (nach Verkaufsspread) -> alles schließen
        if pos.any() and eq - pos.sum() * spread >= K * (1 + ziel):
            handelstage.add(i)
            fehlend = max(0, 4 - len(handelstage))
            return "bestanden", min(i + fehlend, N - 1), "", inaktiv
        if exit_i == i:
            cash += pos.sum() * (1 - spread); pos[:] = 0; basis[:] = 0; exit_i = None
            handelstage.add(i); letzter_trade = i
            if cash >= K * (1 + ziel):
                fehlend = max(0, 4 - len(handelstage))
                return "bestanden", min(i + fehlend, N - 1), "", inaktiv
        if i in EIN and exit_i is None:
            fr, wahl = EIN[i]
            konto = cash
            for j in wahl:
                if np.isnan(A[i, j]): continue
                b = konto * 0.2 * hebel
                cash -= b; basis[j] = b; pos[j] = b * (1 - spread)
            exit_i = fr; handelstage.add(i); letzter_trade = i
        if (TAGE[i] - TAGE[letzter_trade]).days > 30: inaktiv = True
        # Übernachtgebühr (Saldo sinkt)
        if pos.any() and i + 1 < N and i != exit_i:
            if taeglich:   # vor Mitternacht schließen und sofort neu eröffnen: Spread zweimal, keine Übernachtgebühr, Gewinn/Verlust realisiert
                cash -= pos.sum() * 2 * spread; basis[:] = pos; letzter_trade = i
            else:
                cash -= pos.sum() * (ZINS[i] + aufschlag) / 360 * (3 if WT[i] == 2 else 1)
        saldo = cash + basis.sum()
        ref = {'vortag': cash + pos.sum(), 'saldo': saldo, 'max': max(saldo, cash + pos.sum())}[ref_equity]
    return "offen", N - 1, "", inaktiv

SZEN = {  # spread, aufschlag, ref, anteil tagestief (0 = nur Schluss, 1 = alle gleichzeitig auf Tief), zwei phasen, fx
    "0 wie bisher": (0.0, None, "vortag", 0, False, False),
    "1 + Tageslimit ab Saldo (FTMO)": (0.0, None, "saldo", 0, False, False),
    "2 + Tagestiefs (mittel)": (0.0, None, "saldo", 0.5, False, False),
    "3 + Spread 0,02 % + Übernachtgebühr": (0.0002, 0.025, "saldo", 0.5, False, False),
    "4 + Wechselkurs": (0.0002, 0.025, "saldo", 0.5, False, True),
    "5 + Phase 2 = FTMO realistisch": (0.0002, 0.025, "saldo", 0.5, True, True),
    "6 FTMO streng": (0.0005, 0.05, "max", 1.0, True, True),
    "5b realistisch + jeden Abend schließen/neu eröffnen": (0.0002, 0.025, "saldo", 0.5, True, True, True),
    "6b streng + jeden Abend schließen/neu eröffnen": (0.0005, 0.05, "max", 1.0, True, True, True),
}
mog = TAGE[TAGE <= G.LETZTER_TAG - pd.Timedelta(days=365)]
STARTS = [IDX[mog[int(k)]] for k in np.linspace(0, len(mog) - 1, 100)]

def lauf(arg):
    hebel, sz = arg
    spread, aufschlag, refe, intra, zwei, fx, *tg = SZEN[sz]
    tg = bool(tg and tg[0])
    a, al = (A, AL) if fx else (A0, AL0)
    z = ZINS if aufschlag is not None else np.zeros(N)
    aufschlag = aufschlag or 0.0
    arr = (a, al, z, tg)
    res = []
    for s in STARTS:
        e1, i1, g1, in1 = phase(s, 0.10, hebel, spread, aufschlag, refe, intra, *arr)
        if e1 != "bestanden" or not zwei:
            res.append((e1, i1, g1 and "Phase 1: " + g1, in1)); continue
        e2, i2, g2, in2 = phase(i1, 0.05, hebel, spread, aufschlag, refe, intra, *arr)
        res.append((e2, i2, g2 and "Phase 2: " + g2, in1 or in2))
    ok = [(TAGE[i] - TAGE[s]).days for s, (e, i, g, _) in zip(STARTS, res) if e == "bestanden"]
    p1 = sum(1 for (e, i, g, _) in res if e == "bestanden" or g.startswith("Phase 2"))
    gr = {}
    for e, i, g, _ in res:
        if g: gr[g] = gr.get(g, 0) + 1
    return {"hebel": hebel, "szenario": sz, "phase1": p1, "bestanden": len(ok), "offen": sum(e == "offen" for e, *_ in res),
            "gruende": gr, "median": float(np.median(ok)) if ok else None,
            "bis": {t: sum(x <= t for x in ok) for t in (60, 90, 180, 365)},
            "inaktiv": sum(x[3] for x in res), "erste80": sum(e == "bestanden" for e, *_ in res[:80]),
            "letzte20": sum(e == "bestanden" for e, *_ in res[80:])}

if __name__ == "__main__":
    args = [(h, s) for h in (1.0, 1.25, 1.5) for s in SZEN]
    with Pool(12) as p:
        out = p.map(lauf, args)
    json.dump({"daten_bis": str(G.LETZTER_TAG.date()), "szenarien": {k: list(v) for k, v in SZEN.items()}, "laeufe": out},
              open(os.path.join(HIER, "report", "ftmo.json"), "w"), indent=1, ensure_ascii=False)
    for z in out:
        print("%-5gx %-50s P1 %3d | beide %3d | offen %d | Median %5s | 90/180/365: %2d %2d %2d | inaktiv %2d | 80/20: %d %d | %s" % (
            z["hebel"], z["szenario"], z["phase1"], z["bestanden"], z["offen"], z["median"], z["bis"][90], z["bis"][180], z["bis"][365],
            z["inaktiv"], z["erste80"], z["letzte20"], z["gruende"]))
