#!/usr/bin/env python3
"""Report data (drawdowns stored as negative numbers): trend filter (200-day SMA, checked at month end) + leverage 2x/3x/4x on SPY and QQQ.

Same model as leverage_test.py:
  synthetic daily-reset leveraged ETF  r_L = L*r - (L-1)*(rf+spread)/252 - fee/252
  fee 1x 0.10%, 2x 0.90%, 3x 0.95%, 4x 1.00% p.a.; spread 0.40% p.a. over the T-bill rate (^IRX)
  out of the market: cash at the T-bill rate; switching cost 10 bp; signal at close t, trade at close t+1.
Writes report/*.json, each {rows, meta} with this script's own text in meta.
"""
import json, math, random, os, datetime as dt
from daily_test import P, month_ends, pfade

r = json.load(open(os.path.join(pfade.INDIZES, "IRX.json")))["chart"]["result"][0]
IRX = {dt.date.fromtimestamp(t): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c is not None}
FEE = {1: 0.0010, 2: 0.0090, 3: 0.0095, 4: 0.0100}
SWITCH = 10 / 1e4
CODE = open(__file__).read()
OUT = "report"
os.makedirs(OUT, exist_ok=True)


def rf_series(days):
    last = 4.0; out = []
    for d in days:
        if d in IRX:
            last = IRX[d]
        out.append(last / 100)
    return out


def run(sym, L, mode, days, n=200, spread=0.004):
    me = month_ends(days); px = [P[sym][d] for d in days]; rfs = rf_series(days)
    eq = [1.0]; inside = True; pending = None; switches = 0; dead = False; inflag = [True]
    cs = [0.0]
    for p in px:
        cs.append(cs[-1] + p)
    for i in range(1, len(days)):
        rf = rfs[i]
        if dead:
            eq.append(0.0); inflag.append(False); continue
        rl = (L * (px[i] / px[i - 1] - 1) - (L - 1) * (rf + spread) / 252 - FEE[L] / 252) if inside else rf / 252
        e = eq[-1] * (1 + rl)
        if pending is not None:
            e *= 1 - SWITCH; inside = pending; pending = None; switches += 1
        if e <= 0:
            e = 0.0; dead = True
        eq.append(e); inflag.append(inside)
        if mode != "hold" and i >= n - 1 and (mode == "daily" or days[i] in me):
            want = px[i] > (cs[i + 1] - cs[i + 1 - n]) / n
            if want != inside:
                pending = want
    return eq, switches, inflag


def cagr(days, eq):
    yrs = (days[-1] - days[0]).days / 365.25
    return eq[-1] ** (1 / yrs) - 1 if eq[-1] > 0 else -1.0


def mdd(eq):
    peak = 0; m = 0
    for e in eq:
        peak = max(peak, e); m = max(m, 1 - e / peak if peak else 0)
    return m


def month_idx(days):
    me = sorted(month_ends(days) | {days[-1]})
    pos = {d: i for i, d in enumerate(days)}
    return me, [pos[d] for d in me]


def stats(days, eq, sw, inflag, bench_eq):
    yrs = (days[-1] - days[0]).days / 365.25
    c = cagr(days, eq)
    rets = [eq[i] / eq[i - 1] - 1 for i in range(1, len(eq)) if eq[i - 1] > 0]
    mu = sum(rets) / len(rets)
    vol = math.sqrt(sum((x - mu) ** 2 for x in rets) / len(rets) * 252)
    down = math.sqrt(sum(min(x, 0) ** 2 for x in rets) / len(rets) * 252)
    m = mdd(eq)
    # longest time under water (calendar days, peak to new peak or to the end)
    peak = eq[0]; pday = days[0]; longest = 0
    for d, e in zip(days, eq):
        if e >= peak:
            peak = e; pday = d
        longest = max(longest, (d - pday).days)
    years = {}
    for d, e in zip(days, eq):
        years.setdefault(d.year, [e, e])[1] = e
    full = {y: v for y, v in years.items() if y > days[0].year}
    worst = min((v[1] / v[0] - 1) if v[0] else -1 for v in full.values())
    best = max((v[1] / v[0] - 1) if v[0] else -1 for v in full.values())
    # rolling 5-year windows (monthly steps): share where the strategy beats 1x buy & hold
    me, mi = month_idx(days)
    wins = tot = 0
    for k in range(len(mi) - 60):
        a, b = mi[k], mi[k + 60]
        s = eq[b] / eq[a] if eq[a] else 0
        h = bench_eq[b] / bench_eq[a]
        tot += 1; wins += s > h
    return dict(cagr=c, vol=vol, sharpe=c / vol if vol else 0, sortino=c / down if down else 0, mdd=-m,
                calmar=c / m if m else 0, worst_year=worst, best_year=best, uw_years=longest / 365.25,
                invested=sum(inflag) / len(inflag), trades_py=sw / yrs, final=10000 * eq[-1],
                beat5=wins / tot if tot else None)


def montecarlo(days, eq, seed=7, n=10000, block=6):
    """Block bootstrap of monthly returns (6-month blocks), 10-year paths."""
    me, mi = month_idx(days)
    m = [eq[mi[k]] / eq[mi[k - 1]] - 1 if eq[mi[k - 1]] else -1 for k in range(1, len(mi))]
    rnd = random.Random(seed); dds = []; c5 = []; c10 = []
    for _ in range(n):
        path = []
        while len(path) < 120:
            s = rnd.randrange(len(m) - block)
            path += m[s:s + block]
        e = 1.0; peak = 1.0; dd = 0.0
        for j, x in enumerate(path[:120]):
            e *= 1 + x; peak = max(peak, e); dd = max(dd, 1 - e / peak)
            if j == 59:
                c5.append(e)
        dds.append(dd); c10.append(e)
    dds.sort(); c5.sort(); c10.sort()
    q = lambda a, p: a[int(p * (len(a) - 1))]
    return dict(dd50=-q(dds, .5), dd75=-q(dds, .75), dd95=-q(dds, .95),
                p_loss5=sum(x < 1 for x in c5) / n, p_loss10=sum(x < 1 for x in c10) / n,
                cagr10_p5=q(c10, .05) ** .1 - 1 if q(c10, .05) > 0 else -1, cagr10_p50=q(c10, .5) ** .1 - 1)


CRISES = [("Dotcom-Crash", dt.date(2000, 3, 24), dt.date(2002, 10, 9)),
          ("Finanzkrise", dt.date(2007, 10, 9), dt.date(2009, 3, 9)),
          ("Corona-Crash", dt.date(2020, 2, 19), dt.date(2020, 3, 23)),
          ("Zinswende 2022", dt.date(2022, 1, 3), dt.date(2022, 10, 12))]

VARIANTS = [(1, "hold", "1x Kaufen & Halten"), (1, "monthly", "1x mit Filter"),
            (2, "monthly", "2x mit Filter"), (3, "monthly", "3x mit Filter"), (4, "monthly", "4x mit Filter"),
            (2, "hold", "2x ohne Filter"), (3, "hold", "3x ohne Filter"), (4, "hold", "4x ohne Filter"),
            (2, "daily", "2x Filter täglich"), (3, "daily", "3x Filter täglich"), (4, "daily", "4x Filter täglich")]
MAIN = ["1x Kaufen & Halten", "2x mit Filter", "3x mit Filter", "4x mit Filter"]

if __name__ == "__main__":
    kpi, mc, equity, years, crises, oos, sens = [], [], [], [], [], [], []
    rd = lambda x, k=4: None if x is None else round(x, k)
    for sym in ("SPY", "QQQ"):
        days = sorted(d for d in P[sym] if d < dt.date(2026, 12, 12))
        bench, _, _ = run(sym, 1, "hold", days)
        curves = {}
        for L, mode, name in VARIANTS:
            eq, sw, inflag = run(sym, L, mode, days)
            curves[name] = eq
            s = stats(days, eq, sw, inflag, bench)
            kpi.append(dict(asset=sym, variante=name, hebel=L,
                            filter={"hold": "kein", "monthly": "Monatsende", "daily": "täglich"}[mode],
                            **{k: rd(v, 2 if k == "final" else 4) for k, v in s.items()}))
            if mode == "monthly" or name.startswith("1x Kaufen"):
                mc.append(dict(asset=sym, variante=name, **{k: rd(v) for k, v in montecarlo(days, eq).items()}))
            for cn, a, b in CRISES:
                if a < days[0] or name not in MAIN:
                    continue
                ia = next(i for i, d in enumerate(days) if d >= a); ib = max(i for i, d in enumerate(days) if d <= b)
                crises.append(dict(asset=sym, krise=cn, variante=name, rendite=rd(eq[ib] / eq[ia] - 1 if eq[ia] else -1)))
        # monthly equity + drawdown for the main variants
        me, mi = month_idx(days)
        for name in MAIN:
            eq = curves[name]; peak = 0
            pk = []
            for e in eq:
                peak = max(peak, e); pk.append(peak)
            for d, i in zip(me, mi):
                equity.append(dict(asset=sym, datum=d.isoformat(), variante=name, wert=round(10000 * eq[i], 2),
                                   drawdown=round(eq[i] / pk[i] - 1, 4)))
            ys = {}
            for d, e in zip(days, eq):
                ys.setdefault(d.year, [e, e])[1] = e
            prev = None
            for y in sorted(ys):
                start = ys[y][0] if prev is None else prev
                years.append(dict(asset=sym, jahr=y, variante=name, rendite=rd(ys[y][1] / start - 1 if start else -1),
                                  teiljahr=(y == days[0].year or y == days[-1].year)))
                prev = ys[y][1]
        # 80/20 split, each part run on its own
        cut = int(len(days) * 0.8)
        for part, nm in ((days[:cut], "In-Sample (erste 80 %)"), (days[cut:], "Out-of-Sample (letzte 20 %)")):
            for L, mode, name in VARIANTS[:5]:
                if name == "1x mit Filter":
                    continue
                e2, _, _ = run(sym, L, mode, part)
                oos.append(dict(asset=sym, zeitraum=nm, von=part[0].isoformat(), bis=part[-1].isoformat(), variante=name,
                                cagr=rd(cagr(part, e2)), mdd=rd(-mdd(e2))))
        # sensitivity: SMA length and financing spread
        for L in (2, 3, 4):
            for n in (150, 200, 250):
                e2, _, _ = run(sym, L, "monthly", days, n=n)
                sens.append(dict(asset=sym, test="SMA-Länge", parameter="%d Tage" % n, hebel=L,
                                 cagr=rd(cagr(days, e2)), mdd=rd(-mdd(e2))))
            for sp in (0.004, 0.01, 0.02):
                e2, _, _ = run(sym, L, "monthly", days, spread=sp)
                sens.append(dict(asset=sym, test="Finanzierung", parameter="T-Bill + %.1f %%" % (100 * sp), hebel=L,
                                 cagr=rd(cagr(days, e2)), mdd=rd(-mdd(e2))))

    meta = [{"label": "report_data.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Input", "value": "Yahoo Finance Tageskurse (adjclose) SPY, QQQ; ^IRX als Geldmarktzins"}]
    for name, rows in (("kpi", kpi), ("mc", mc), ("equity", equity), ("years", years), ("crises", crises),
                       ("oos", oos), ("sens", sens)):
        json.dump({"rows": rows, "meta": meta}, open("%s/%s.json" % (OUT, name), "w"), ensure_ascii=False)
        print(name, len(rows))
