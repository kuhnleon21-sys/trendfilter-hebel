#!/usr/bin/env python3
"""After-tax backtest (German private investor, today's law applied to the whole period).

Uses the pre-tax daily equity and in/out flags from report_data.run() and adds:
  - Abgeltungsteuer + Soli 26.375 % (no church tax) on realized gains at each exit and at the end
  - Teilfreistellung tf (30 % for an equity fund, 0 % for swap ETFs / ETPs), also on losses
  - loss pot carried forward, offset against later gains
  - interest in cash taxed every year
  - Vorabpauschale on funds held at year end: start value * Basiszins * 0.7 * months/12,
    capped at the year's gain, credited against the later sale gain (approx. Basiszins per year below)
  - optional Sparer-Pauschbetrag per year
Tax is paid out of the investment. Values treated as EUR, currency effects ignored.
"""
import json, math, datetime as dt
import report_data as rd

TAX = 0.26375
# Basiszins proxy: official values from 2018, before that roughly the German 10y Bund yield at the start of the year
BASIS = {1993: 6.5, 1994: 5.7, 1995: 7.5, 1996: 6.0, 1997: 5.8, 1998: 5.3, 1999: 3.9, 2000: 5.3, 2001: 4.9, 2002: 5.0,
         2003: 4.3, 2004: 4.3, 2005: 3.6, 2006: 3.3, 2007: 4.0, 2008: 4.3, 2009: 3.0, 2010: 3.4, 2011: 2.9, 2012: 1.8,
         2013: 1.4, 2014: 1.9, 2015: 0.5, 2016: 0.6, 2017: 0.2, 2018: 0.87, 2019: 0.52, 2020: 0.07, 2021: 0.0,
         2022: 0.0, 2023: 2.55, 2024: 2.29, 2025: 2.53, 2026: 3.20}


def days_of(sym):
    return sorted(d for d in rd.P[sym] if d < dt.date(2026, 12, 12))


def taxsim(days, eq, inf, tf, fund=True, start=10000.0, allowance=0.0, a=0, b=None):
    """Simulate days[a..b]. Returns (path of after-tax value, total tax, number of taxable sales)."""
    b = len(days) - 1 if b is None else b
    val = start; pot = 0.0; taxes = 0.0; sales = 0
    holding = inf[a]
    basis = val; yr_start_val = val; held_from_month = days[a].month if holding else None
    interest = 0.0; allow_left = allowance; path = [val]

    def realize(x):
        nonlocal val, pot, taxes, allow_left
        if x < 0:
            pot += -x; return
        off = min(pot, x); pot -= off; x -= off
        use = min(allow_left, x); allow_left -= use; x -= use
        t = x * TAX; val -= t; taxes += t

    for i in range(a + 1, b + 1):
        r = eq[i] / eq[i - 1] - 1 if eq[i - 1] else -1
        before = val
        val *= 1 + r
        if not inf[i - 1]:
            interest += val - before
        if inf[i] != inf[i - 1]:
            if inf[i - 1]:                     # exit: sell the fund
                realize((val - basis) * (1 - tf)); sales += 1
                holding = False
            else:                              # re-entry: buy the fund
                holding = True; basis = val; yr_start_val = val; held_from_month = days[i].month
        last_of_year = i == b or days[i + 1].year != days[i].year
        if last_of_year:
            realize(interest); interest = 0.0
            if holding and fund and i != b:
                months = 12 - held_from_month + 1 if held_from_month else 12
                base = yr_start_val * BASIS.get(days[i].year, 0) / 100 * 0.7 * months / 12
                vp = max(0.0, min(base, val - yr_start_val))
                realize(vp * (1 - tf)); basis += vp
            allow_left = allowance
            yr_start_val = val; held_from_month = 1 if holding else None
        path.append(val)
    if holding:
        realize((val - basis) * (1 - tf)); sales += 1
        path[-1] = val
    return path, taxes, sales


def cagr(days, a, b, v0, v1):
    yrs = (days[b] - days[a]).days / 365.25
    return (v1 / v0) ** (1 / yrs) - 1 if v1 > 0 else -1


def mdd(path):
    pk = 0; m = 0
    for v in path:
        pk = max(pk, v); m = max(m, 1 - v / pk)
    return m


# variants: name, leverage, mode, Teilfreistellung, fund (Vorabpauschale)
VARS = [("1x Kaufen & Halten", 1, "hold", 0.3, True),
        ("2x mit Filter, Aktienfonds (30 % frei)", 2, "monthly", 0.3, True),
        ("2x mit Filter, Swap-ETF (0 % frei)", 2, "monthly", 0.0, True),
        ("3x mit Filter, ETP (0 % frei)", 3, "monthly", 0.0, False),
        ("4x mit Filter, ETP (0 % frei)", 4, "monthly", 0.0, False)]

if __name__ == "__main__":
    out = dict(main=[], mix=[], allow=[], oos=[], roll=[], curve=[])
    for sym in ("SPY", "QQQ"):
        days = days_of(sym); n = len(days) - 1
        runs = {}
        for name, L, mode, tf, fund in VARS:
            eq, sw, inf = rd.run(sym, L, mode, days)
            path, tx, sales = taxsim(days, eq, inf, tf, fund)
            runs[name] = (eq, inf, tf, fund, path)
            out["main"].append(dict(asset=sym, variante=name, hebel=L,
                                    vor=round(10000 * eq[-1], 2), nach=round(path[-1], 2),
                                    cagr_vor=round(cagr(days, 0, n, 1, eq[-1]), 4), cagr_nach=round(cagr(days, 0, n, 10000, path[-1]), 4),
                                    steuern=round(tx, 2), verkaeufe=sales, mdd_nach=round(-mdd(path), 4)))
            me, mi = rd.month_idx(days)
            for d, i in zip(me, mi):
                out["curve"].append(dict(asset=sym, datum=d.isoformat(), variante=name, wert=round(path[i - 0] if i < len(path) else path[-1], 2)))
        # 50/50 mix: two separate buckets, no rebalancing
        h = runs["1x Kaufen & Halten"][4]
        for name in ("2x mit Filter, Aktienfonds (30 % frei)", "2x mit Filter, Swap-ETF (0 % frei)"):
            s = runs[name][4]
            eqv = runs["1x Kaufen & Halten"][0]; eqs = runs[name][0]
            pre = 5000 * eqv[-1] + 5000 * eqs[-1]; post = (h[-1] + s[-1]) / 2
            mix_path = [(x + y) / 2 for x, y in zip(h, s)]
            out["mix"].append(dict(asset=sym, variante="50 % 1x Halten + 50 % " + name, vor=round(pre, 2), nach=round(post, 2),
                                   cagr_vor=round(cagr(days, 0, n, 10000, pre), 4), cagr_nach=round(cagr(days, 0, n, 10000, post), 4),
                                   mdd_nach=round(-mdd(mix_path), 4)))
        # Sparer-Pauschbetrag 1,000 EUR/year at different starting sizes
        for start in (10000, 50000, 250000):
            row = dict(asset=sym, start=start)
            for name, L, mode, tf, fund in VARS[:3]:
                eq, inf = runs[name][0], runs[name][1]
                p0, _, _ = taxsim(days, eq, inf, tf, fund, start=start, allowance=1000)
                row[name] = round(cagr(days, 0, n, start, p0[-1]), 4)
            out["allow"].append(row)
        # out-of-sample: last 20 %
        cut = int(len(days) * 0.8)
        for name, L, mode, tf, fund in VARS[:4]:
            part = days[cut:]
            eq, sw, inf = rd.run(sym, L, mode, part)
            p, _, _ = taxsim(part, eq, inf, tf, fund)
            out["oos"].append(dict(asset=sym, variante=name, von=part[0].isoformat(), bis=part[-1].isoformat(),
                                   cagr_vor=round(cagr(part, 0, len(part) - 1, 1, eq[-1]), 4),
                                   cagr_nach=round(cagr(part, 0, len(part) - 1, 10000, p[-1]), 4)))
        # rolling 10-year windows (monthly starts): after-tax CAGR difference vs 1x hold
        me, mi = rd.month_idx(days)
        for k in range(0, len(mi)):
            a = mi[k]
            bdate = days[a] + dt.timedelta(days=3652)
            if bdate > days[-1]:
                break
            b = max(j for j in mi if days[j] <= bdate)
            res = {}
            for name, (eq, inf, tf, fund, _) in runs.items():
                if name.startswith("4x"):
                    continue
                p, _, _ = taxsim(days, eq, inf, tf, fund, a=a, b=b)
                res[name] = cagr(days, a, b, 10000, p[-1])
            out["roll"].append(dict(asset=sym, start=days[a].isoformat(),
                                    **{nm: round(v, 4) for nm, v in res.items()}))
    for kname, rows in out.items():
        json.dump({"rows": rows}, open("report/tax_%s.json" % kname, "w"), ensure_ascii=False)
    for r in out["main"]:
        print("%s %-42s vor %10s %5.1f%%  nach %10s %5.1f%%  Steuern %10s  Verk. %3d  MDD %5.1f%%" % (
            r["asset"], r["variante"], "{:,.0f}".format(r["vor"]), 100 * r["cagr_vor"], "{:,.0f}".format(r["nach"]),
            100 * r["cagr_nach"], "{:,.0f}".format(r["steuern"]), r["verkaeufe"], 100 * r["mdd_nach"]))
    for r in out["mix"]:
        print(r)
    for r in out["allow"]:
        print(r)
    for r in out["oos"]:
        print(r)
    for sym in ("SPY", "QQQ"):
        rr = [r for r in out["roll"] if r["asset"] == sym]
        for nm in [v[0] for v in VARS[1:4]]:
            diffs = sorted(r[nm] - r["1x Kaufen & Halten"] for r in rr)
            print(sym, nm, "windows", len(rr), "beat %.0f%%" % (100 * sum(d > 0 for d in diffs) / len(diffs)),
                  "median diff %.2f" % (100 * diffs[len(diffs) // 2]), "worst %.2f" % (100 * diffs[0]))
