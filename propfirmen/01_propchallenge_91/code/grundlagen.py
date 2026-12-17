"""Grundlagen der Prop-Varianten (Propchallenge 91 % / 68 % / 88 %): Kursdaten, Signale der Strategie und die Tag-für-Tag-Simulation.

Die Strategie stammt aus einer ersten Version als Jupyter-Notebook. Die Signale sind hier genau
nachgebaut, nur die Simulation folgt den Testregeln des Repos (TESTREGELN.md):

  Jede Woche (Montag):
    1. Marktfilter: SPY-Schluss am Freitag davor über seinem EMA50, sonst Cash.
    2. Kandidaten: Momentum 30 Tage > 0 UND Montags-Eröffnung über dem Freitagsschluss (Gap nach oben).
    3. Ab 3 Kandidaten: Ranking aus 4 Faktoren (Korrelation, Momentum, Volatilität, Entropie, je 25 %),
       die besten 3–5. Bei 1–2 Kandidaten werden diese genommen.
    4. Je Aktie 20 % des Depots, gehalten bis Freitagsschluss. Rest in Cash.

  Anpassung an Regel 2 (kein Blick in die Zukunft): Das Signal braucht die Montags-Eröffnung,
  deshalb wird erst zum Montagsschluss gekauft (im Notebook zur Eröffnung).

Begriffe:
    tage      alle Handelstage (Vereinigung der US- und EU-Börsen)
    wochen    Liste (montag, freitag, gewählte Aktien)
    kosten    Handelskosten je Kauf bzw. Verkauf als Anteil (0,001 = 0,1 %)
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "..", "..", "gemeinsam"))
import pfade  # noqa: E402
from daten_laden import AKTIEN, ORDNER_AKTIEN  # noqa: E402

START_DATEN = pd.Timestamp("2006-01-01")   # wie im Notebook
DATEN_BIS = pd.Timestamp("2026-12-17")     # fester Stichtag, damit die Ergebnisse reproduzierbar bleiben
STEUERSATZ = 0.26375
STARTKAPITAL = 10000.0
MIN_AKTIEN, MAX_AKTIEN, FENSTER = 3, 5, 30

# Krisen im Datenzeitraum (Dotcom liegt vor 2006)
KRISEN = [("Finanzkrise", "2007-10-09", "2009-03-09"), ("Corona-Crash", "2020-02-19", "2020-03-23"),
          ("Zinswende 2022", "2022-01-03", "2022-10-12")]


def lade_yahoo(pfad):
    """Yahoo-JSON als DataFrame mit Open, Close, Adj Close (Datum ohne Uhrzeit)."""
    r = json.load(open(pfad))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({"Open": q["open"], "Close": q["close"], "Adj Close": r["indicators"]["adjclose"][0]["adjclose"]},
                      index=pd.to_datetime(r["timestamp"], unit="s").normalize(), dtype=float)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df[(df.index >= START_DATEN) & (df.index < DATEN_BIS)].dropna(how="all")


ROH = {t: lade_yahoo(os.path.join(ORDNER_AKTIEN, t + ".json")) for t in AKTIEN}
T = sorted(AKTIEN)
TAGE = pd.DatetimeIndex(sorted(set().union(*[set(ROH[t].index) for t in T])))
CLOSE = pd.DataFrame({t: ROH[t]["Close"] for t in T}).reindex(TAGE)
OPEN = pd.DataFrame({t: ROH[t]["Open"] for t in T}).reindex(TAGE)
ADJ = pd.DataFrame({t: ROH[t]["Adj Close"] for t in T}).reindex(TAGE)
ADJ_F = ADJ.ffill()

SPY_ROH = lade_yahoo(os.path.join(pfade.INDIZES, "SPY.json"))
SPY_CLOSE, SPY_ADJ = SPY_ROH["Close"], SPY_ROH["Adj Close"]
SPY_EMA50 = SPY_CLOSE.ewm(span=50, adjust=False).mean()
ZINS = (lade_yahoo(os.path.join(pfade.INDIZES, "IRX.json"))["Close"].dropna() / 100).reindex(TAGE, method="ffill").fillna(0.04)


# ---------- Kennzahlen je Aktie (wie im Notebook, auf den eigenen Handelstagen der Aktie) ----------
def entropie(renditen, fenster=FENSTER, faecher=10):
    """Shannon-Entropie der letzten 30 Tagesrenditen, verteilt auf 10 gleich breite Fächer."""
    v = renditen.values
    out = np.full(len(v), np.nan)
    for i in range(fenster - 1, len(v)):
        x = v[i - fenster + 1:i + 1]
        x = x[~np.isnan(x)]
        if len(x) < max(10, fenster // 2):
            continue
        h, _ = np.histogram(x, bins=faecher)
        p = h / h.sum()
        p = p[p > 0]
        out[i] = -np.sum(p * np.log(p))
    return pd.Series(out, index=renditen.index)


_m, _r, _v, _e = {}, {}, {}, {}
for t in T:
    c = ROH[t]["Close"].dropna()
    _m[t] = (c / c.shift(FENSTER) - 1) * 100
    _r[t] = c.pct_change()
    _v[t] = _r[t].rolling(FENSTER).std() * np.sqrt(252) * 100
    _e[t] = entropie(_r[t])
MOMENTUM, RENDITE = pd.DataFrame(_m).reindex(TAGE), pd.DataFrame(_r).reindex(TAGE)
VOLA, ENTROPIE = pd.DataFrame(_v).reindex(TAGE), pd.DataFrame(_e).reindex(TAGE)


def ranking(kandidaten, mom, vola, ent, korr):
    """4-Faktoren-Ranking: kleinste gewichtete Rangsumme gewinnt. Gibt die besten 3–5 zurück."""
    q = [t for t in kandidaten if t in korr.index]
    if len(q) < MIN_AKTIEN:
        return []
    avg_korr = pd.Series({t: korr.loc[t, q].drop(t, errors="ignore").mean() for t in q})
    m = mom.reindex(q).fillna(-np.inf)
    v, e = vola.reindex(q), ent.reindex(q)
    v = v.fillna(v.max() + 1 if v.notna().any() else 1e9)
    e = e.fillna(e.max() + 1 if e.notna().any() else 1e9)
    n = len(q)
    norm = lambda r: (r - 1) / (n - 1)
    score = (0.25 * norm(avg_korr.rank()) + 0.25 * norm(m.rank(ascending=False))
             + 0.25 * norm(v.rank()) + 0.25 * norm(e.rank())).sort_values()
    return score.head(max(MIN_AKTIEN, min(MAX_AKTIEN, len(score)))).index.tolist()


def berechne_wochen():
    """Für jeden Montag: welche Aktien werden gekauft? Wochen ohne Handelstag am Freitag davor/danach fallen weg."""
    wochen, tagset = [], set(TAGE)
    for mo in TAGE[TAGE.dayofweek == 0]:
        fr_vor, fr = mo - pd.Timedelta(days=3), mo + pd.Timedelta(days=4)
        if fr_vor not in tagset or fr not in tagset:
            continue
        mom = MOMENTUM.loc[fr_vor]
        spy_ok = SPY_CLOSE.reindex([fr_vor], method="ffill").iloc[0] > SPY_EMA50.reindex([fr_vor], method="ffill").iloc[0]
        kand = (mom > 0) & (((OPEN.loc[mo] - CLOSE.loc[fr_vor]) * np.sign(mom)) > 0)
        if not spy_ok:
            kand[:] = False
        kand = kand[kand].index.tolist()
        wahl = []
        if len(kand) >= MIN_AKTIEN:
            fenster = RENDITE.loc[:fr_vor].tail(FENSTER)
            if len(fenster) >= 20:
                wahl = ranking(kand, mom, VOLA.loc[:fr_vor].iloc[-1], ENTROPIE.loc[:fr_vor].iloc[-1], fenster.corr())
        if not wahl and kand:
            wahl = mom.loc[kand].sort_values(ascending=False).head(MAX_AKTIEN).index.tolist()
        wochen.append((mo, fr, wahl))
    return wochen


WOCHEN = berechne_wochen()
_KAUF = {mo: (fr, wahl) for mo, fr, wahl in WOCHEN if wahl}
ERSTER_TAG = SPY_ADJ.dropna().index[0]
LETZTER_TAG = TAGE[-1]


def simuliere(von, bis, kosten, steuer, hebel=1.0, zins=True):
    """Depotverlauf (Start 10.000 €) Tag für Tag: Kauf Mo-Schluss, Verkauf Fr-Schluss.
    steuer=True: 26,375 % auf Aktiengewinne (Aktien-Verlusttopf) und Zinsen, jeweils zum Jahresende.
    hebel:       Größe je Aktie = Konto / 5 × hebel (1,0 = 20 % je Aktie, 2,0 = 40 %).
    zins=True:   Cash bekommt den Geldmarktzins (eigenes Depot). Im Prop-Konto gibt es keinen Zins (zins=False);
                 geliehenes Geld kostet dann ebenfalls nichts (Finanzierung steckt in den Kosten-Varianten)."""
    tage = TAGE[(TAGE >= von) & (TAGE <= bis)]
    cash, pos, einstand, verkauf_am = STARTKAPITAL, {}, {}, None
    g_aktien = g_zins = topf = 0.0
    werte, vorher = [], tage[0]
    for i, d in enumerate(tage):
        if i:
            z = (1 + ZINS.loc[vorher]) ** ((d - vorher).days / 365) - 1 if zins else 0.0
            g_zins += cash * z
            cash *= 1 + z
            for t in pos:
                pos[t] *= ADJ_F.loc[d, t] / ADJ_F.loc[vorher, t]
        letzter = i == len(tage) - 1
        if pos and (d == verkauf_am or letzter):          # Freitagsschluss (oder Datenende): alles verkaufen
            for t, v in pos.items():
                netto = v * (1 - kosten)
                g_aktien += netto - einstand[t]
                cash += netto
            pos, einstand, verkauf_am = {}, {}, None
        if d in _KAUF and not pos and not letzter and _KAUF[d][0] <= tage[-1]:   # Montagsschluss: kaufen
            fr, wahl = _KAUF[d]
            depot = cash
            for t in wahl:
                if np.isnan(ADJ_F.loc[d, t]):
                    continue
                betrag = depot / MAX_AKTIEN * hebel
                cash -= betrag
                pos[t], einstand[t] = betrag * (1 - kosten), betrag
            verkauf_am = fr
        if steuer and (letzter or tage[i + 1].year != d.year):
            if g_aktien < 0:
                topf, g_aktien = topf - g_aktien, 0.0
            verrechnet = min(topf, g_aktien)
            topf -= verrechnet
            cash -= (g_aktien - verrechnet + max(g_zins, 0)) * STEUERSATZ
            g_aktien = g_zins = 0.0
        werte.append(cash + sum(pos.values()))
        vorher = d
    return pd.Series(werte, index=tage)


def halten_aktien(von, bis, kosten, steuer):
    """Kaufen und Halten im selben Markt: alle beim Start handelbaren Aktien gleich gewichtet, am Ende verkauft."""
    tage = TAGE[(TAGE >= von) & (TAGE <= bis)]
    p = ADJ_F.loc[tage]
    da = p.iloc[0].dropna().index
    w = (p[da] / p[da].iloc[0] * STARTKAPITAL * (1 - kosten) / len(da)).sum(axis=1)
    w.iloc[-1] *= 1 - kosten
    if steuer:
        w.iloc[-1] -= max(w.iloc[-1] - STARTKAPITAL, 0) * STEUERSATZ
    return w


def halten_spy(von, bis, kosten, steuer):
    """Kaufen und Halten des SPY (Aktien-ETF: Teilfreistellung 30 %, Vorabpauschale)."""
    from steuer.aktien_etf import depot_nach_steuern
    s = SPY_ADJ.reindex(TAGE).ffill()
    tage = TAGE[(TAGE >= von) & (TAGE <= bis)]
    w = s.loc[tage] / s.loc[tage].iloc[0] * STARTKAPITAL * (1 - kosten)
    w.iloc[-1] *= 1 - kosten
    if not steuer:
        return w
    v, _, _ = depot_nach_steuern([d.date() for d in tage], list(w.values), [True] * len(tage), 0.30, True, start=w.iloc[0])
    return pd.Series(v, index=tage)


def kennzahlen(w):
    """Rendite pro Jahr, Schwankung, Sharpe (= Rendite / Schwankung wie in Strategie 01), größter Einbruch."""
    jahre = (w.index[-1] - w.index[0]).days / 365.25
    cagr = (w.iloc[-1] / STARTKAPITAL) ** (1 / jahre) - 1
    vol = w.pct_change().dropna().std(ddof=0) * math.sqrt(252)
    return {"cagr": cagr, "vol": vol, "sharpe": cagr / vol if vol else 0.0, "mdd": float((w / w.cummax() - 1).min())}
