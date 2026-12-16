#!/usr/bin/env python3
"""Daily strategies, tested to the course protocol. Rules fixed before the run:

A  Trend filter: hold SPY (or QQQ) while its close > 200-day SMA, else cash.
   A1 checked every day, A2 checked only at month end.
B  Donchian (Turtle-style) on 9 ETFs: each slot 1/9 of capital. Enter when close > highest
   close of the previous 55 days, exit when close < lowest close of the previous 20 days.
C  Dual momentum rotation: at each month end rank the 9 ETFs by 12-month return; hold the
   top 2 (50/50) if their 12-month return > 0, otherwise that half in cash.

All signals use the close of day t and are traded at the close of day t+1 (no look-ahead).
Prices are dividend-adjusted. Costs: 5 bp per side on traded value. Cash earns 0 (conservative).
Benchmarks: SPY buy & hold, 60/40 SPY/IEF rebalanced monthly.
"""
import json, math, random, statistics as st, datetime as dt
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "gemeinsam"))
import pfade

SYMS = ["SPY", "QQQ", "EFA", "EEM", "TLT", "IEF", "GLD", "DBC", "VNQ"]
COST = 5 / 1e4


def load(s):
    r = json.load(open(os.path.join(pfade.INDIZES, "%s.json" % s)))["chart"]["result"][0]
    adj = r["indicators"]["adjclose"][0]["adjclose"]
    return {dt.date.fromtimestamp(t): a for t, a in zip(r["timestamp"], adj) if a}


P = {s: load(s) for s in SYMS}


def calendar(syms):
    days = sorted(set.intersection(*(set(P[s]) for s in syms)))
    today = dt.date.today()
    return [d for d in days if d < today]


def month_ends(days):
    return {days[i] for i in range(len(days) - 1) if days[i].month != days[i + 1].month}


def simulate(days, weights_fn, syms):
    """weights_fn(i) -> target weights decided at close of days[i]; applied from close of days[i+1]."""
    eq = [1.0]; w = {s: 0.0 for s in syms}; turnover = 0.0; trades = 0
    t0 = weights_fn(0)
    pending = {s: t0.get(s, 0.0) for s in syms} if t0 else None
    for i in range(1, len(days)):
        d0, d1 = days[i - 1], days[i]
        r = sum(w[s] * (P[s][d1] / P[s][d0] - 1) for s in syms)
        e = eq[-1] * (1 + r)
        # drift weights
        if e > 0:
            w = {s: w[s] * (P[s][d1] / P[s][d0]) * eq[-1] / e for s in syms}
        if pending is not None:                      # execute yesterday's decision today
            tv = sum(abs(pending[s] - w[s]) for s in syms)
            trades += sum(1 for s in syms if abs(pending[s] - w[s]) > 0.02)
            turnover += tv; e *= 1 - tv * COST; w = dict(pending); pending = None
        eq.append(e)
        tgt = weights_fn(i)
        if tgt is not None:
            if any(abs(tgt.get(s, 0) - w[s]) > 1e-9 for s in syms):
                pending = {s: tgt.get(s, 0.0) for s in syms}
    return eq, trades


def stats(days, eq):
    yrs = (days[-1] - days[0]).days / 365.25
    cagr = eq[-1] ** (1 / yrs) - 1
    rets = [eq[i] / eq[i - 1] - 1 for i in range(1, len(eq))]
    vol = st.pstdev(rets) * math.sqrt(252)
    peak = 0; mdd = 0
    for e in eq:
        peak = max(peak, e); mdd = max(mdd, 1 - e / peak)
    years = {}
    for d, e in zip(days, eq):
        years.setdefault(d.year, [e, e])[1] = e
    yr = {y: v[1] / v[0] - 1 for y, v in years.items()}
    # monthly returns for bootstrap
    me = sorted(month_ends(days) | {days[-1]}); idx = {d: i for i, d in enumerate(days)}
    mret = [eq[idx[me[k]]] / eq[idx[me[k - 1]]] - 1 for k in range(1, len(me))]
    random.seed(11); n = 60
    boot = [math.prod(1 + random.choice(mret) for _ in range(n)) for _ in range(10000)]
    return {"cagr": cagr, "vol": vol, "sharpe": cagr / vol if vol else 0, "mdd": mdd,
            "worst_year": min(yr.values()), "p_loss_5y": sum(b < 1 for b in boot) / len(boot)}


def sma(s, days, i, n):
    if i < n - 1:
        return None
    return sum(P[s][days[k]] for k in range(i - n + 1, i + 1)) / n


def strat_trend(sym, monthly):
    def make(days):
        me = month_ends(days); cache = {}
        def f(i):
            if monthly and days[i] not in me:
                return None
            m = sma(sym, days, i, 200)
            if m is None:
                return {}
            return {sym: 1.0} if P[sym][days[i]] > m else {}
        return f
    return make


def strat_donchian(days):
    state = {s: False for s in SYMS}
    def f(i):
        if i < 55:
            return None
        for s in SYMS:
            c = P[s][days[i]]
            hi = max(P[s][days[k]] for k in range(i - 55, i))
            lo = min(P[s][days[k]] for k in range(i - 20, i))
            if not state[s] and c > hi:
                state[s] = True
            elif state[s] and c < lo:
                state[s] = False
        return {s: 1 / len(SYMS) for s in SYMS if state[s]}
    return f


def strat_momentum(days):
    me = month_ends(days)
    def f(i):
        if days[i] not in me or i < 252:
            return None
        mom = {s: P[s][days[i]] / P[s][days[i - 252]] - 1 for s in SYMS}
        top = sorted(SYMS, key=lambda s: -mom[s])[:2]
        return {s: 0.5 for s in top if mom[s] > 0}
    return f


def bench_bh(sym):
    def make(days):
        def f(i):
            return {sym: 1.0} if i == 0 else None
        return f
    return make


def bench_6040(days):
    me = month_ends(days)
    def f(i):
        return {"SPY": 0.6, "IEF": 0.4} if i == 0 or days[i] in me else None
    return f


def run(label, days, make, syms):
    eq, trades = simulate(days, make(days), syms)
    s = stats(days, eq)
    yrs = (days[-1] - days[0]).days / 365.25
    return label, s, trades / yrs, eq


def show(rows):
    print("  %-34s %7s %6s %7s %8s %9s %8s %7s" % ("", "CAGR", "Vol", "Sharpe", "MaxDD", "Schl.Jahr", "Tr/Jahr", "P(Verl.5J)"))
    for label, s, tpy, _ in rows:
        print("  %-34s %+6.1f%% %5.1f%% %7.2f %7.1f%% %+8.1f%% %8.1f %8.1f%%"
              % (label, 100 * s["cagr"], 100 * s["vol"], s["sharpe"], 100 * s["mdd"], 100 * s["worst_year"],
                 tpy, 100 * s["p_loss_5y"]))


def split_check(days, make, syms, bench_make, bsyms):
    cut = int(len(days) * 0.8)
    out = []
    for part in (days[:cut], days[cut:]):
        _, s, _, _ = run("", part, make, syms)
        _, b, _, _ = run("", part, bench_make, bsyms)
        out.append((part[0], part[-1], s, b))
    return out


if __name__ == "__main__":
    # --- A: trend filter, long history
    for sym in ("SPY", "QQQ"):
        days = calendar([sym])
        print("\n=== A Trendfilter %s  %s .. %s" % (sym, days[0], days[-1]))
        rows = [run("%s kaufen & halten" % sym, days, bench_bh(sym), [sym]),
                run("A1 200-Tage-Linie, täglich", days, strat_trend(sym, False), [sym]),
                run("A2 200-Tage-Linie, Monatsende", days, strat_trend(sym, True), [sym])]
        show(rows)
        for lbl, mk in (("A1", strat_trend(sym, False)), ("A2", strat_trend(sym, True))):
            for a, b, s, bb in split_check(days, mk, [sym], bench_bh(sym), [sym]):
                print("    %s %s..%s: CAGR %+.1f%% Sharpe %.2f MaxDD %.0f%% | B&H CAGR %+.1f%% Sharpe %.2f MaxDD %.0f%%"
                      % (lbl, a, b, 100 * s["cagr"], s["sharpe"], 100 * s["mdd"], 100 * bb["cagr"], bb["sharpe"], 100 * bb["mdd"]))
    # --- B, C: multi-asset, common history
    days = calendar(SYMS)
    print("\n=== B/C Multi-Asset (9 ETFs)  %s .. %s" % (days[0], days[-1]))
    rows = [run("SPY kaufen & halten", days, bench_bh("SPY"), SYMS),
            run("60/40 SPY/IEF", days, bench_6040, SYMS),
            run("B Donchian 55/20", days, strat_donchian, SYMS),
            run("C Dual-Momentum Top-2", days, strat_momentum, SYMS)]
    show(rows)
    for lbl, mk in (("B", strat_donchian), ("C", strat_momentum)):
        for a, b, s, bb in split_check(days, mk, SYMS, bench_6040, SYMS):
            print("    %s %s..%s: CAGR %+.1f%% Sharpe %.2f MaxDD %.0f%% | 60/40 CAGR %+.1f%% Sharpe %.2f MaxDD %.0f%%"
                  % (lbl, a, b, 100 * s["cagr"], s["sharpe"], 100 * s["mdd"], 100 * bb["cagr"], bb["sharpe"], 100 * bb["mdd"]))
    # crisis windows
    print("\n  Krisen (Rendite im Zeitraum):")
    crises = [("Finanzkrise", dt.date(2007, 10, 9), dt.date(2009, 3, 9)), ("Corona", dt.date(2020, 2, 19), dt.date(2020, 3, 23)),
              ("2022", dt.date(2022, 1, 3), dt.date(2022, 10, 12))]
    for label, s, tpy, eq in rows:
        idx = {d: i for i, d in enumerate(days)}
        parts = []
        for name, a, b in crises:
            ia = min(i for d, i in idx.items() if d >= a); ib = max(i for d, i in idx.items() if d <= b)
            parts.append("%s %+.0f%%" % (name, 100 * (eq[ib] / eq[ia] - 1)))
        print("    %-26s %s" % (label, " | ".join(parts)))
