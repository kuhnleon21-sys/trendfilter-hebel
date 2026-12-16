#!/usr/bin/env python3
"""Risk overlays on the 2x trend-filter strategy, before and after German tax. Rules fixed before the run.

Instrument: synthetic 2x daily-reset ETF (fee 0.90 %, financing rf+0.40 %), held next to cash (T-bill rate).
Benchmark: 1x ETF (fee 0.10 %), bought once and held, Teilfreistellung 30 %.
Strategy instrument treated as a swap ETF: no Teilfreistellung, Vorabpauschale applies.
Signals at the close of day t, trades at the close of day t+1, 0.10 % cost on the traded amount.

Variants
  base   : 100 % in the 2x ETF while SPY/QQQ > 200-day SMA at month end, else cash
  ddstop : base, plus a daily stop: index closes >= 12 % below its 63-day high -> all cash.
           Back in only at a month end with trend up and the index < 12 % below its 63-day high.
  vt     : while trend up (month-end check), exposure = min(2, 25 % / realized 20-day vol of the index),
           i.e. weight in the 2x ETF = exposure / 2. Rebalanced on the last trading day of the week if the
           weight is off by more than 0.125 (0.25 exposure); trend changes are traded at once.
  vt_nof : vt without the trend filter.
  vt1    : David's basic idea, simplified (not his model): 1x ETF only, no trend filter, no leverage,
           exposure = min(1, 15 % / realized 20-day vol), same weekly rebalancing. Taxed like the 1x ETF (30 % free).
  vt3    : vt with a 3x ETF (fee 0.95 %) and a higher target: exposure = min(3, 35 % / vol), trend filter on.
           Tests the argument "better Sharpe -> take more leverage for more return at the same risk".
Tax: 26.375 %, average cost basis on partial sales, loss pot, interest taxed yearly, Vorabpauschale on
the ETF value at the start of the year (Basiszins as in tax_test.py), final liquidation.
"""
import json, math, datetime as dt
from daily_test import P, month_ends
from tax_test import BASIS, TAX, days_of
import report_data as rd

FEE = {1: 0.0010, 2: 0.0090, 3: 0.0095}
COST = 0.001
SPREAD = 0.004


def signals(sym, days, variant):
    px = [P[sym][d] for d in days]; n = len(days)
    me = month_ends(days)
    rets = [0.0] + [px[i] / px[i - 1] - 1 for i in range(1, n)]
    cs = [0.0]
    for p in px:
        cs.append(cs[-1] + p)
    week_end = {days[i] for i in range(n - 1) if days[i + 1].isocalendar()[1] != days[i].isocalendar()[1]}
    trend = True; stopped = False
    target = [None] * n           # desired weight decided at close i (None = no change wanted)
    for i in range(n):
        if i >= 199 and days[i] in me:
            trend = px[i] > (cs[i + 1] - cs[i - 199]) / 200
        hi63 = max(px[max(0, i - 62):i + 1]); dd = px[i] / hi63 - 1
        if variant == "base":
            target[i] = 1.0 if trend else 0.0
        elif variant == "ddstop":
            if dd <= -0.12:
                stopped = True
            if stopped and days[i] in me and trend and dd > -0.12:
                stopped = False
            target[i] = 1.0 if (trend and not stopped) else 0.0
        else:
            use_trend = variant in ("vt", "vt3")
            cap, tv = {"vt1": (1.0, 0.15), "vt3": (3.0, 0.35)}.get(variant, (2.0, 0.25))
            if i >= 20:
                m = sum(rets[i - 19:i + 1]) / 20
                vol = math.sqrt(sum((x - m) ** 2 for x in rets[i - 19:i + 1]) / 19 * 252)
            else:
                vol = 0.18
            e = min(cap, tv / max(vol, 1e-6))
            w = e / cap if (trend or not use_trend) else 0.0
            target[i] = (w, days[i] in week_end, (trend if use_trend else True))
    return target


def simulate(sym, days, L, variant, taxed, tf, start=10000.0):
    px = [P[sym][d] for d in days]; n = len(days)
    rf = rd.rf_series(days)
    tg = signals(sym, days, variant) if variant != "hold" else None
    E = start * (1 - COST); C = 0.0; basis = E
    pot = 0.0; interest = 0.0; taxes = 0.0; trades = 1
    eyear = E; buys_year = 0.0
    last_trend = True
    path = [E]; expo = [L * 1.0]

    def realize(x):
        nonlocal pot, taxes, C
        if not taxed:
            return
        if x < 0:
            pot += -x; return
        off = min(pot, x); pot -= off; x -= off
        t = x * TAX; C -= t; taxes += t

    def fix_cash():
        nonlocal E, C, basis
        if C < 0 and E > 0:
            f = min(1.0, -C / E); E -= -C; basis *= 1 - f; C = 0.0

    pending = None
    for i in range(1, n):
        r = px[i] / px[i - 1] - 1
        rE = L * r - (L - 1) * (rf[i] + SPREAD) / 252 - FEE[L] / 252
        E *= 1 + rE
        ci = C * rf[i] / 252; C += ci; interest += ci
        if E < 0:
            E = 0.0
        if pending is not None:                       # execute yesterday's decision
            tot = E + C; newE = pending * tot; amt = newE - E
            if abs(amt) > 1e-9:
                trades += 1
                if amt < 0:                           # sell
                    f = -amt / E if E else 0
                    realize((E - basis) * f * (1 - tf)) if f > 0 else None
                    basis *= 1 - f; E = newE; C += -amt
                    C -= -amt * COST
                else:                                 # buy
                    E = newE; C -= amt; basis += amt; buys_year += amt
                    C -= amt * COST
            pending = None
            fix_cash()
        if tg is not None:
            t = tg[i]
            tot = E + C; cur = E / tot if tot > 0 else 0
            if isinstance(t, tuple):
                w, weekend, trend = t
                if trend != last_trend or (weekend and abs(w - cur) > 0.125):
                    pending = w
                last_trend = trend
            else:
                if abs(t - cur) > 0.5:
                    pending = t
        last = i == n - 1 or days[i + 1].year != days[i].year
        if last and taxed:
            realize(interest); interest = 0.0
            if i != n - 1 and E > 0:
                base = eyear * BASIS.get(days[i].year, 0) / 100 * 0.7
                gain = E - eyear - buys_year
                vp = max(0.0, min(base, gain))
                realize(vp * (1 - tf)); basis += vp
            fix_cash()
        if last:
            eyear = E; buys_year = 0.0
        path.append(E + C)
        tot = E + C
        expo.append(L * E / tot if tot > 0 else 0)
    if taxed:
        realize((E - basis) * (1 - tf)); realize(interest)
        path[-1] = E + C
    return path, expo, trades, taxes


def stats(days, path, expo, trades):
    yrs = (days[-1] - days[0]).days / 365.25
    c = (path[-1] / path[0]) ** (1 / yrs) - 1 if path[-1] > 0 else -1
    rets = [path[i] / path[i - 1] - 1 for i in range(1, len(path) - 1) if path[i - 1] > 0]
    mu = sum(rets) / len(rets)
    vol = math.sqrt(sum((x - mu) ** 2 for x in rets) / len(rets) * 252)
    pk = 0; mdd = 0
    for v in path:
        pk = max(pk, v); mdd = max(mdd, 1 - v / pk)
    rf = rd.rf_series(days); rfa = sum(rf) / len(rf)
    return dict(cagr=c, vol=vol, sharpe=c / vol, sharpe_rf=(c - rfa) / vol, mdd=-mdd, calmar=c / mdd if mdd else 0,
                final=path[-1], expo=sum(expo) / len(expo), trades_py=trades / yrs)


VARS = [("1x Kaufen & Halten", 1, "hold", 0.3), ("2x Filter (Basis)", 2, "base", 0.0), ("2x Filter + DD-Stopp", 2, "ddstop", 0.0),
        ("Vol-Targeting + Filter", 2, "vt", 0.0), ("Vol-Targeting ohne Filter", 2, "vt_nof", 0.0),
        ("Vol-Targeting ohne Hebel (David-Idee)", 1, "vt1", 0.3), ("Vol-Targeting + Filter bis 3x", 3, "vt3", 0.0)]

if __name__ == "__main__":
    out = dict(main=[], oos=[], crises=[], curve=[], roll=[])
    for sym in ("SPY", "QQQ"):
        days = days_of(sym); cut = int(len(days) * 0.8)
        for name, L, var, tf in VARS:
            pre, expo, tr, _ = simulate(sym, days, L, var, False, tf)
            post, _, _, tx = simulate(sym, days, L, var, True, tf)
            a = stats(days, pre, expo, tr); b = stats(days, post, expo, tr)
            out["main"].append(dict(asset=sym, variante=name, cagr_vor=a["cagr"], cagr_nach=b["cagr"], vol=a["vol"], sharpe=a["sharpe"],
                                    sharpe_rf=a["sharpe_rf"], mdd=a["mdd"], calmar=a["calmar"], final_vor=a["final"], final_nach=b["final"],
                                    mdd_nach=b["mdd"], calmar_nach=b["cagr"] / -b["mdd"], expo=a["expo"], trades_py=a["trades_py"], steuern=tx))
            for part, nm in ((days[:cut], "erste 80 %"), (days[cut:], "letzte 20 %")):
                p1, e1, t1, _ = simulate(sym, part, L, var, False, tf); p2, _, _, _ = simulate(sym, part, L, var, True, tf)
                s1 = stats(part, p1, e1, t1); s2 = stats(part, p2, e1, t1)
                out["oos"].append(dict(asset=sym, variante=name, teil=nm, von=part[0].isoformat(), bis=part[-1].isoformat(),
                                       cagr_vor=s1["cagr"], cagr_nach=s2["cagr"], mdd=s1["mdd"], sharpe=s1["sharpe"]))
            for cn, ca, cb in rd.CRISES:
                if ca < days[0]:
                    continue
                ia = next(i for i, d in enumerate(days) if d >= ca); ib = max(i for i, d in enumerate(days) if d <= cb)
                out["crises"].append(dict(asset=sym, variante=name, krise=cn, rendite=pre[ib] / pre[ia] - 1))
            me, mi = rd.month_idx(days)
            pk = 0; pks = []
            for v in pre:
                pk = max(pk, v); pks.append(pk)
            for d, i in zip(me, mi):
                out["curve"].append(dict(asset=sym, variante=name, datum=d.isoformat(), wert=round(post[i], 2), vor=round(pre[i], 2),
                                         dd=round(pre[i] / pks[i] - 1, 4), expo=round(expo[i], 3)))
    json.dump(out, open("report/overlay.json", "w"), ensure_ascii=False)
    for r in out["main"]:
        print("%s %-26s CAGR %5.1f%% -> %5.1f%%  vol %5.1f%%  Sharpe %.2f (rf %.2f)  MDD %5.1f%%  Calmar %.2f  expo %.2f  trades/J %.1f  End %s -> %s"
              % (r["asset"], r["variante"], 100 * r["cagr_vor"], 100 * r["cagr_nach"], 100 * r["vol"], r["sharpe"], r["sharpe_rf"],
                 100 * r["mdd"], r["calmar"], r["expo"], r["trades_py"], "{:,.0f}".format(r["final_vor"]), "{:,.0f}".format(r["final_nach"])))
    for r in out["oos"]:
        print("  %s %-26s %-11s CAGR %5.1f%% -> %5.1f%%  MDD %5.1f%%  Sharpe %.2f" % (r["asset"], r["variante"], r["teil"], 100 * r["cagr_vor"], 100 * r["cagr_nach"], 100 * r["mdd"], r["sharpe"]))
    for r in out["crises"]:
        print("  %s %-26s %-15s %+5.0f%%" % (r["asset"], r["variante"], r["krise"], 100 * r["rendite"]))
