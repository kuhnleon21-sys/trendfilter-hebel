#!/usr/bin/env python3
"""VERWORFEN – VWAP-Strategie intraday auf den Nasdaq 100 (QQQ).

Regel: über dem VWAP des Tages long, darunter short, abends glattstellen.
Ergebnis: ohne Kosten Gewinn, mit realistischen Kosten keiner (siehe verworfen/LIESMICH.md).
Kursdaten (qqq_*.json) sind nicht im Repo; fetch_polygon.py lädt sie neu.
Aufruf: python3 vwap_test.py  (Yahoo-Daten)  oder  python3 vwap_test.py polygon

Originalbeschreibung:
VWAP intraday strategy on QQQ (after Zarattini & Aziz 2023, "VWAP: The Holy Grail for Day Trading").

Rule: at every bar close during regular hours, hold +1 (long) if close > session VWAP,
-1 (short) if close < VWAP. Position taken at that close, held to the next close.
Flat at the session close. Costs charged per unit traded (a flip long->short = 2 units).
"""
import json, random, statistics as st, datetime as dt
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")


def sessions_from(results):
    rows = {}
    for d in results:
        r = d["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        for i, ts in enumerate(r.get("timestamp") or []):
            o, h, l, c, v = (q[k][i] for k in ("open", "high", "low", "close", "volume"))
            if None in (h, l, c) or not v:
                continue
            t = dt.datetime.fromtimestamp(ts, ET)
            m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                rows[ts] = (t, h, l, c, v)
    days = {}
    for ts in sorted(rows):
        t, h, l, c, v = rows[ts]
        days.setdefault(t.date(), []).append((t, h, l, c, v))
    today = dt.datetime.now(ET).date()
    return {d: b for d, b in days.items() if d < today and len(b) > 3}


def sessions_from_polygon(path):
    raw = json.load(open(path))
    days = {}
    for ts in sorted(raw, key=int):
        o, h, l, c, v, vw = raw[ts]
        t = dt.datetime.fromtimestamp(int(ts) / 1000, ET)
        m = t.hour * 60 + t.minute
        if 570 <= m < 960 and v:
            days.setdefault(t.date(), []).append((t, h, l, c, v))
    today = dt.datetime.now(ET).date()
    return {d: b for d, b in days.items() if d < today and len(b) > 300}


def run_day(bars, cost_bp, mode):
    cum_pv = cum_v = 0.0
    pos = 0; ret = 0.0; turns = 0; trades = []; open_px = None
    for i, (t, h, l, c, v) in enumerate(bars):
        if i > 0 and pos:
            ret += pos * (c / bars[i - 1][3] - 1)
        cum_pv += (h + l + c) / 3 * v; cum_v += v
        vwap = cum_pv / cum_v
        last = i == len(bars) - 1
        want = 0 if last else (1 if c > vwap else -1 if c < vwap else pos)
        if mode == "long" and want < 0:
            want = 0
        if want != pos:
            if pos:                                   # close a trade
                trades.append(pos * (c / open_px - 1) - 2 * cost_bp / 1e4)
            turns += abs(want - pos)
            ret -= abs(want - pos) * cost_bp / 1e4
            pos = want; open_px = c if pos else None
    return ret, turns, trades


def evaluate(days, cost_bp, mode="longshort"):
    daily, trades, turns = [], [], 0
    for d in sorted(days):
        r, tn, tr = run_day(days[d], cost_bp, mode)
        daily.append(r); trades += tr; turns += tn
    eq = 1.0; peak = 1.0; mdd = 0.0
    for r in daily:
        eq *= 1 + r; peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak)
    wins = [x for x in trades if x > 0]; losses = [x for x in trades if x <= 0]
    pf = sum(wins) / -sum(losses) if losses and sum(losses) else float("inf")
    sharpe = (st.mean(daily) / st.pstdev(daily) * 252 ** 0.5) if st.pstdev(daily) else 0
    random.seed(7)
    boot = [sum(random.choice(daily) for _ in daily) for _ in range(10000)]
    return {"days": len(daily), "total_pct": round((eq - 1) * 100, 2), "max_dd_pct": round(mdd * 100, 2),
            "sharpe": round(sharpe, 2), "trades": len(trades), "trades_per_day": round(len(trades) / len(daily), 1),
            "hit_rate": round(100 * len(wins) / len(trades), 1) if trades else 0,
            "avg_trade_bp": round(1e4 * st.mean(trades), 2) if trades else 0, "profit_factor": round(pf, 2),
            "green_days_pct": round(100 * sum(r > 0 for r in daily) / len(daily), 1),
            "boot_loss_pct": round(100 * sum(b < 0 for b in boot) / len(boot), 1)}


def buy_hold(days):
    ds = sorted(days)
    return round((days[ds[-1]][-1][3] / days[ds[0]][0][3] - 1) * 100, 2)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "polygon":
        sets = {"1-Min Polygon (2 Jahre)": sessions_from_polygon("qqq_1m_polygon.json")}
    else:
        sets = {
            "1-Min (~4 Wochen)": sessions_from(json.load(open("qqq_1m_parts.json"))),
            "5-Min (60 Tage)": sessions_from([json.load(open("qqq_5m.json"))]),
            "60-Min (2 Jahre)": sessions_from([json.load(open("qqq_60m.json"))]),
        }
    out = {}
    for name, days in sets.items():
        ds = sorted(days)
        print("\n=== %s: %d Tage %s .. %s | QQQ Kaufen&Halten %+.2f%%" % (name, len(ds), ds[0], ds[-1], buy_hold(days)))
        for mode in ("longshort", "long"):
            for cost in (0, 1, 2):
                r = evaluate(days, cost, mode)
                out[f"{name}|{mode}|{cost}"] = r
                print("  %-9s Kosten %dbp/Seite: Rendite %+7.2f%%  MaxDD %5.2f%%  Sharpe %5.2f  Trades/Tag %4.1f  "
                      "Treffer %4.1f%%  Ø-Trade %+6.2fbp  PF %4.2f  Bootstrap-Verlust %4.1f%%"
                      % (mode, cost, r["total_pct"], r["max_dd_pct"], r["sharpe"], r["trades_per_day"],
                         r["hit_rate"], r["avg_trade_bp"], r["profit_factor"], r["boot_loss_pct"]))
        if len(ds) > 100:                         # in-sample / out-of-sample split 80/20
            cut = int(len(ds) * 0.8)
            a = {d: days[d] for d in ds[:cut]}; b = {d: days[d] for d in ds[cut:]}
            for lbl, part in (("erste 80%", a), ("letzte 20%", b)):
                r = evaluate(part, 1)
                print("  Split %-10s (%s..%s) Kosten 1bp: Rendite %+.2f%% Sharpe %.2f | QQQ %+.2f%%"
                      % (lbl, min(part), max(part), r["total_pct"], r["sharpe"], buy_hold(part)))
        if len(ds) > 100:                         # half-year windows: is it stable?
            halves = {}
            for d in ds:
                halves.setdefault("%d-H%d" % (d.year, 1 if d.month <= 6 else 2), {})[d] = days[d]
            for k in sorted(halves):
                r0 = evaluate(halves[k], 0); r1 = evaluate(halves[k], 1)
                print("  %s (%3d Tage): ohne Kosten %+7.2f%% | 1bp %+7.2f%% | QQQ %+7.2f%%"
                      % (k, len(halves[k]), r0["total_pct"], r1["total_pct"], buy_hold(halves[k])))
    json.dump(out, open("results_%s.json" % ("polygon" if len(sys.argv) > 1 else "yahoo"), "w"), indent=1)
