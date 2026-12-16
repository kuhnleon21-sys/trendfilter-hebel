#!/usr/bin/env python3
"""Trend filter + leverage, 1x to 5x, on SPY and QQQ. Rules fixed before the run.

Synthetic daily-reset leveraged ETF (like SSO/UPRO/TQQQ):
  r_L = L * r_index - (L-1) * (rf + 0.40%)/252 - fee/252
  fee: 1x 0.10%, 2x 0.90%, 3x 0.95%, 4x/5x 1.00% per year. A day below -100% wipes out the account.
Signal: underlying close vs its 200-day SMA, checked at month end (main) or daily (variant),
traded at the next day's close. Out of the market = cash earning the T-bill rate (^IRX).
Switching cost: 10 bp per side.
"""
import json, math, random, statistics as st, datetime as dt
from daily_test import P, load, month_ends, pfade, os

r = json.load(open(os.path.join(pfade.INDIZES, "IRX.json")))["chart"]["result"][0]
IRX = {dt.date.fromtimestamp(t): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c is not None}
FEE = {1: 0.0010, 2: 0.0090, 3: 0.0095, 4: 0.0100, 5: 0.0100}
SWITCH = 10 / 1e4


def rf_on(d, last=[4.0]):
    if d in IRX:
        last[0] = IRX[d]
    return last[0] / 100


def run(sym, L, mode, days):
    """mode: 'hold' (no filter), 'monthly', 'daily'."""
    me = month_ends(days); px = [P[sym][d] for d in days]
    eq = [1.0]; inside = True; pending = None; switches = 0; dead = False
    csum = [0.0]
    for p in px:
        csum.append(csum[-1] + p)
    for i in range(1, len(days)):
        rf = rf_on(days[i])
        if dead:
            eq.append(0.0); continue
        if inside:
            ri = px[i] / px[i - 1] - 1
            rl = L * ri - (L - 1) * (rf + 0.004) / 252 - FEE[L] / 252
        else:
            rl = rf / 252
        e = eq[-1] * (1 + rl)
        if pending is not None:
            e *= 1 - SWITCH; inside = pending; pending = None; switches += 1
        if e <= 0:
            e = 0.0; dead = True
        eq.append(e)
        if mode != "hold" and i >= 199 and (mode == "daily" or days[i] in me):
            sma = (csum[i + 1] - csum[i - 199]) / 200
            want = px[i] > sma
            if want != inside:
                pending = want
    return eq, switches


def stats(days, eq):
    yrs = (days[-1] - days[0]).days / 365.25
    final = eq[-1]
    cagr = final ** (1 / yrs) - 1 if final > 0 else -1.0
    rets = [eq[i] / eq[i - 1] - 1 for i in range(1, len(eq)) if eq[i - 1] > 0]
    vol = st.pstdev(rets) * math.sqrt(252)
    peak = 0; mdd = 0
    for e in eq:
        peak = max(peak, e); mdd = max(mdd, 1 - e / peak if peak else 0)
    years = {}
    for d, e in zip(days, eq):
        years.setdefault(d.year, [e, e])[1] = e
    worst = min((v[1] / v[0] - 1) if v[0] else -1 for v in years.values())
    me = sorted(month_ends(days) | {days[-1]}); idx = {d: i for i, d in enumerate(days)}
    mret = [eq[idx[me[k]]] / eq[idx[me[k - 1]]] - 1 if eq[idx[me[k - 1]]] else -1 for k in range(1, len(me))]
    random.seed(11)
    boot = sorted(math.prod(1 + random.choice(mret) for _ in range(60)) for _ in range(10000))
    return dict(cagr=cagr, vol=vol, sharpe=cagr / vol if vol else 0, mdd=mdd, worst=worst, final=final,
                p_loss5=sum(b < 1 for b in boot) / len(boot), p5_5y=boot[500] ** (1 / 5) - 1)


def crisis(days, eq, a, b):
    ia = next(i for i, d in enumerate(days) if d >= a); ib = max(i for i, d in enumerate(days) if d <= b)
    return eq[ib] / eq[ia] - 1 if eq[ia] else -1


CRISES = [("Dotcom", dt.date(2000, 3, 24), dt.date(2002, 10, 9)), ("Finanzkr.", dt.date(2007, 10, 9), dt.date(2009, 3, 9)),
          ("Corona", dt.date(2020, 2, 19), dt.date(2020, 3, 23)), ("2022", dt.date(2022, 1, 3), dt.date(2022, 10, 12))]

if __name__ == "__main__":
    for sym in ("SPY", "QQQ"):
        days = sorted(d for d in P[sym] if d < dt.date.today())
        print("\n=== %s  %s .. %s   (Start 10.000 $)" % (sym, days[0], days[-1]))
        print("  %-22s %7s %7s %6s %7s %8s %12s %9s %9s  %s" % ("", "CAGR", "Vol", "Sharpe", "MaxDD", "Schl.J.",
              "Endwert", "P(Verl5J)", "5%-CAGR5J", "Krisen"))
        cut = int(len(days) * 0.8)
        for mode in ("hold", "monthly", "daily"):
            for L in (1, 2, 3, 4, 5):
                eq, sw = run(sym, L, mode, days)
                s = stats(days, eq)
                cr = " ".join("%s %+.0f%%" % (n, 100 * crisis(days, eq, a, b)) for n, a, b in CRISES if a >= days[0])
                lbl = {"hold": "halten", "monthly": "200T Monatsende", "daily": "200T täglich"}[mode]
                print("  %-22s %+6.1f%% %6.1f%% %6.2f %6.1f%% %+7.1f%% %12s %8.1f%% %+8.1f%%  %s"
                      % ("%dx %s" % (L, lbl), 100 * s["cagr"], 100 * s["vol"], s["sharpe"], 100 * s["mdd"], 100 * s["worst"],
                         "{:,.0f}".format(10000 * s["final"]).replace(",", "."), 100 * s["p_loss5"], 100 * s["p5_5y"], cr))
                if mode != "hold" and L in (2, 3):
                    for part, nm in ((days[:cut], "erste 80%"), (days[cut:], "letzte 20%")):
                        e2, _ = run(sym, L, mode, part); s2 = stats(part, e2)
                        e1, _ = run(sym, 1, "hold", part); s1 = stats(part, e1)
                        print("      %-10s %s..%s: CAGR %+.1f%% MaxDD %.0f%% | 1x halten CAGR %+.1f%% MaxDD %.0f%%"
                              % (nm, part[0], part[-1], 100 * s2["cagr"], 100 * s2["mdd"], 100 * s1["cagr"], 100 * s1["mdd"]))
            print()
