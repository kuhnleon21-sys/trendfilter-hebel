"""Signal-Kern für den Papierhandel von Propchallenge 91 % (ohne Hebel).

Exakt dieselben Regeln wie im Backtest (../01_propchallenge_91/code/grundlagen.py), aber ohne festen
Stichtag, damit auch die aktuelle Woche berechnet werden kann. pruefen.py zeigt, dass dieser Kern
für jede Woche seit 2006 dieselben Aktien wählt wie der Backtest.
"""
import json
import os
import sys
import time
import urllib.request

import numpy as np
import pandas as pd

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "..", "gemeinsam"))
import pfade  # noqa: E402

AKTIEN = ['META', 'AMZN', 'AAPL', 'NFLX', 'GOOGL', 'BABA', 'BAC', 'MSFT', 'NVDA', 'PFE', 'RACE', 'T', 'TSLA', 'V', 'WMT',
          'AIR.PA', 'ALV.DE', 'BAYN.DE', 'DBK.DE', 'IBE.MC', 'MC.PA', 'VOW3.DE']
WAEHRUNG = {t: ("EUR" if "." in t else "USD") for t in AKTIEN}
START_DATEN = pd.Timestamp("2006-01-01")
MIN_AKTIEN, MAX_AKTIEN, FENSTER, ANTEIL = 3, 5, 30, 0.20
ORDNER_LIVE = os.path.join(pfade.DATEN, "papierhandel")      # frische Kurse (nicht im Repo)
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/%s"
       "?period1=0&period2=%d&interval=1d&events=div%%2Csplit&includeAdjustedClose=true")


def lade_neu(symbol, ordner=ORDNER_LIVE):
    """Holt die Tageskurse von Yahoo (inklusive des laufenden Tages) und speichert sie."""
    os.makedirs(ordner, exist_ok=True)
    anfrage = urllib.request.Request(URL % (urllib.request.quote(symbol), int(time.time()) + 86400),
                                     headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(anfrage, timeout=60) as antwort:
        daten = json.load(antwort)
    json.dump(daten, open(os.path.join(ordner, symbol.replace("^", "") + ".json"), "w"))


def lade_yahoo(pfad, bis=None):
    r = json.load(open(pfad))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({"Open": q["open"], "Close": q["close"], "Adj Close": r["indicators"]["adjclose"][0]["adjclose"]},
                      index=pd.to_datetime(r["timestamp"], unit="s").normalize(), dtype=float)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df[df.index >= START_DATEN]
    if bis is not None:
        df = df[df.index < bis]
    return df.dropna(how="all")


def entropie(renditen, fenster=FENSTER, faecher=10):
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


class Markt:
    """Alle Kennzahlen, die das Signal braucht. ordner_aktien/ordner_spy: wo die Yahoo-Dateien liegen."""

    def __init__(self, ordner_aktien, datei_spy, bis=None):
        self.roh = {t: lade_yahoo(os.path.join(ordner_aktien, t + ".json"), bis) for t in AKTIEN}
        self.T = sorted(AKTIEN)
        self.tage = pd.DatetimeIndex(sorted(set().union(*[set(self.roh[t].index) for t in self.T])))
        self.close = pd.DataFrame({t: self.roh[t]["Close"] for t in self.T}).reindex(self.tage)
        self.open = pd.DataFrame({t: self.roh[t]["Open"] for t in self.T}).reindex(self.tage)
        self.adj = pd.DataFrame({t: self.roh[t]["Adj Close"] for t in self.T}).reindex(self.tage)
        spy = lade_yahoo(datei_spy, bis)
        self.spy_close = spy["Close"]
        self.spy_ema50 = spy["Close"].ewm(span=50, adjust=False).mean()
        m, r, v, e = {}, {}, {}, {}
        for t in self.T:
            c = self.roh[t]["Close"].dropna()
            m[t] = (c / c.shift(FENSTER) - 1) * 100
            r[t] = c.pct_change()
            v[t] = r[t].rolling(FENSTER).std() * np.sqrt(252) * 100
            e[t] = entropie(r[t])
        self.mom, self.ren = pd.DataFrame(m).reindex(self.tage), pd.DataFrame(r).reindex(self.tage)
        self.vola, self.ent = pd.DataFrame(v).reindex(self.tage), pd.DataFrame(e).reindex(self.tage)

    def ranking(self, kandidaten, mom, vola, ent, korr):
        q = [t for t in kandidaten if t in korr.index]
        if len(q) < MIN_AKTIEN:
            return []
        avg_korr = pd.Series({t: korr.loc[t, q].drop(t, errors="ignore").mean() for t in q})
        m = mom.reindex(q).fillna(-np.inf)
        v, e = vola.reindex(q), ent.reindex(q)
        v = v.fillna(v.max() + 1 if v.notna().any() else 1e9)
        e = e.fillna(e.max() + 1 if e.notna().any() else 1e9)
        n = len(q)
        norm = lambda x: (x - 1) / (n - 1)
        score = (0.25 * norm(avg_korr.rank()) + 0.25 * norm(m.rank(ascending=False))
                 + 0.25 * norm(v.rank()) + 0.25 * norm(e.rank())).sort_values()
        return score.head(max(MIN_AKTIEN, min(MAX_AKTIEN, len(score)))).index.tolist()

    def signal(self, mo):
        """Signal für den Montag mo. Gibt dict mit Marktfilter, Kandidaten, Auswahl oder einem Grund zum Aussetzen."""
        mo = pd.Timestamp(mo).normalize()
        fr_vor = mo - pd.Timedelta(days=3)
        if mo.dayofweek != 0:
            return {"aussetzen": "%s ist kein Montag." % mo.date()}
        if mo not in self.tage:
            return {"aussetzen": "Für Montag %s gibt es noch keine Kurse (Feiertag oder Börse noch nicht offen)." % mo.date()}
        if fr_vor not in self.tage:
            return {"aussetzen": "Freitag %s war kein Handelstag: Im Backtest wird diese Woche ausgelassen." % fr_vor.date()}
        mom = self.mom.loc[fr_vor]
        spy_c = self.spy_close.reindex([fr_vor], method="ffill").iloc[0]
        spy_e = self.spy_ema50.reindex([fr_vor], method="ffill").iloc[0]
        spy_ok = bool(spy_c > spy_e)
        offen_fehlt = [t for t in self.T if np.isnan(self.open.loc[mo, t]) and not np.isnan(self.close.loc[fr_vor, t])]
        kand = (mom > 0) & (((self.open.loc[mo] - self.close.loc[fr_vor]) * np.sign(mom)) > 0)
        if not spy_ok:
            kand[:] = False
        kand = kand[kand].index.tolist()
        wahl = []
        if len(kand) >= MIN_AKTIEN:
            fenster = self.ren.loc[:fr_vor].tail(FENSTER)
            if len(fenster) >= 20:
                wahl = self.ranking(kand, mom, self.vola.loc[:fr_vor].iloc[-1], self.ent.loc[:fr_vor].iloc[-1], fenster.corr())
        if not wahl and kand:
            wahl = mom.loc[kand].sort_values(ascending=False).head(MAX_AKTIEN).index.tolist()
        return {"montag": mo, "freitag_vorher": fr_vor, "spy": spy_c, "spy_ema50": spy_e, "spy_ok": spy_ok,
                "kandidaten": kand, "wahl": wahl, "offen_fehlt": offen_fehlt}

    def alle_wochen(self):
        """Wie berechne_wochen() im Backtest: Wochen ohne Handelstag am Freitag danach fallen zusätzlich weg."""
        out, tagset = [], set(self.tage)
        for mo in self.tage[self.tage.dayofweek == 0]:
            fr = mo + pd.Timedelta(days=4)
            if fr not in tagset:
                continue
            s = self.signal(mo)
            if "aussetzen" in s:
                continue
            out.append((mo, fr, s["wahl"]))
        return out
