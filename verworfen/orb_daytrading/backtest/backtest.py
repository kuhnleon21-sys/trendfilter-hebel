#!/usr/bin/env python3
"""VERWORFEN – Backtest des ORB-Bots über die letzten 60 Handelstage (5-Minuten-Kurse).

Ergebnis: −15 %, im Schnitt −0,32 R pro Trade; mit Monte-Carlo-Filter gar keine Trades (siehe verworfen/LIESMICH.md).
Kursdaten (backtest/data/) sind nicht im Repo.

Originalbeschreibung:
Walk-forward backtest of the paper bot (bot/bot.py) on Yahoo's last 60 days of 5-minute bars.

Same rules as the live bot. For every test day the time machine only sees bars up to the
entry bar (it is called with now = the entry bar's close), so nothing from the future leaks in.

Phase 1: find every fresh opening-range breakout at every bot tick, run the time machine on it
         (in parallel, cached in mc_cache.json).
Phase 2: replay two portfolios tick by tick: FILTER (the live bot) and NOFILTER (every fresh
         signal, freshest first), with the same money and daily limits.
"""
import importlib.util, json, math, os, sys, datetime as dt
from multiprocessing import Pool
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "bot"))
import bot                                      # noqa: E402  (rules + universe)

spec = importlib.util.spec_from_file_location(
    "tm", "/root/.claude/skills/trader-timemachine/timemachine.py")
tm = importlib.util.module_from_spec(spec); spec.loader.exec_module(tm)

ET = ZoneInfo("America/New_York")
CFG = bot.CFG
TICKS = ["10:00", "10:45", "11:30", "12:15", "13:00", "13:45", "14:30"]   # entry ticks (<= 15:00)
OPEN = 9 * 60 + 30
SYMS = bot.UNIVERSE.split(",")
TEXT = {}


def hm(s):
    h, m = s.split(":"); return int(h) * 60 + int(m)


def clock12(m):
    return dt.time(m // 60, m % 60).strftime("%I:%M %p").lstrip("0")


def load_days(sym):
    text = open(os.path.join(HERE, "data", sym + ".json")).read()
    res = tm.chart_result(text, sym)
    far = dt.datetime(2100, 1, 1)
    meta, bars, _ = tm.parse_bars(dict(res, meta={k: v for k, v in res["meta"].items()
                                                   if k != "regularMarketTime"}), far)
    return text, tm.split_sessions(bars)


def init_worker():
    for s in SYMS:
        TEXT[s] = open(os.path.join(HERE, "data", s + ".json")).read()


def run_mc(job):
    sym, day, entry, stop, target, emin = job
    now = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(emin // 60, emin % 60),
                              tzinfo=ET).astimezone(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(seconds=30)
    plan = tm.normalize_plan({"symbol": sym, "side": "buy", "date": day, "entry": entry,
                              "stop": stop, "target": target, "entry_time": clock12(emin),
                              "setup": "orb", "or_minutes": 15, "stop_rule": "or_mid",
                              "target_r": 2.0, "interval": "5m"})
    try:
        d = tm.time_machine(TEXT[sym], plan, now, replays=10000, seed=19)
    except Exception as e:
        return ("|".join(map(str, job)), {"error": str(e)[:200]})
    mc, hi = d["mc"], d["history"]
    return ("|".join(map(str, job)), {"p_target": mc["p_target"], "p_stop": mc["p_stop"],
                                      "avg_R": mc["avg_R"], "hist_n": hi["triggered"],
                                      "hist_avg_R": hi["avg_R"], "pool": mc["pool_sessions"]})


def passes(r):
    if "error" in r:
        return False, r["error"]
    why = []
    if r["p_target"] <= r["p_stop"]:
        why.append("target<=stop")
    if r["avg_R"] < CFG["min_mc_avg_R"]:
        why.append("mcR")
    if r["hist_n"] < CFG["min_hist_triggered"]:
        why.append("histN")
    if r["hist_avg_R"] is None or r["hist_avg_R"] <= CFG["min_hist_avg_R"]:
        why.append("histR")
    return not why, ",".join(why)


def outcome(D, k, entry_fill, stop, target, flat):
    """Exit after entry bar k (slot): stop first, then target, else close of the flat bar."""
    for i in range(k + 1, 78):
        if i not in D:
            continue
        b = D[i]; end = OPEN + 5 * (i + 1)
        if end > flat:
            break
        if b["l"] <= stop:
            return min(stop, b["o"]), "stop", end
        if b["h"] >= target:
            return max(target, b["o"]), "target", end
        if end == flat:
            return b["c"], "flat", end
    last = max(i for i in D if OPEN + 5 * (i + 1) <= flat)
    return D[last]["c"], "flat", OPEN + 5 * (last + 1)


def main():
    days_by_sym = {s: load_days(s)[1] for s in SYMS}
    all_days = sorted({d for s in SYMS for d in days_by_sym[s]})
    # test days: the time machine needs MIN_SESSIONS full sessions before
    test_days = all_days[tm.MIN_SESSIONS:]
    today = dt.datetime.now(ET).date().isoformat()
    test_days = [d for d in test_days if d < today]          # complete days only

    # ---- phase 1: candidates
    cands = {}            # (day, tick) -> list of candidate dicts (freshest first)
    jobs = []
    for day in test_days:
        until, flat = bot.session_times(day)
        for tk in TICKS:
            T = hm(tk)
            if T > hm(until):
                continue
            lst = []
            for s in SYMS:
                D = days_by_sym[s].get(day)
                if not D or not all(i in D for i in (0, 1, 2)):
                    continue
                oh = max(D[i]["h"] for i in range(3)); ol = min(D[i]["l"] for i in range(3))
                closed = [i for i in sorted(D) if OPEN + 5 * (i + 1) <= T]
                if not closed or closed[-1] < 3:
                    continue
                trig = next((i for i in closed if i >= 3 and D[i]["c"] > oh), None)
                if trig is None:
                    continue
                age = T - (OPEN + 5 * (trig + 1))
                k = closed[-1]
                if age > CFG["fresh_minutes"] or D[k]["c"] <= oh:
                    continue
                entry = round(D[k]["c"], 2)
                stop = math.floor((oh + ol) / 2 * 100) / 100
                if entry <= stop:
                    continue
                target = round(entry + 2 * (entry - stop), 2)
                emin = OPEN + 5 * (k + 1)
                c = dict(sym=s, age=age, k=k, entry=entry, stop=stop, target=target, emin=emin)
                c["job"] = (s, day, entry, stop, target, emin)
                lst.append(c)
            lst.sort(key=lambda c: c["age"])
            cands[(day, tk)] = lst
            jobs += [c["job"] for c in lst[:CFG["max_candidates"]]]

    cache_p = os.path.join(HERE, "mc_cache.json")
    cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    todo = list({j for j in jobs if "|".join(map(str, j)) not in cache})
    print("test days %d (%s .. %s), candidate evaluations %d, to run %d"
          % (len(test_days), test_days[0], test_days[-1], len(jobs), len(todo)), flush=True)
    with Pool(4, initializer=init_worker) as pool:
        for n, (key, r) in enumerate(pool.imap_unordered(run_mc, todo, chunksize=4), 1):
            cache[key] = r
            if n % 50 == 0:
                print("  time machine %d / %d" % (n, len(todo)), flush=True)
                json.dump(cache, open(cache_p, "w"))
    json.dump(cache, open(cache_p, "w"))

    # ---- phase 2: portfolios
    results = {}
    for mode in ("FILTER", "NOFILTER"):
        cash = CFG["start_cash"]; open_pos = []; closed = []; rejected = 0; curve = []
        for day in test_days:
            until, flat_s = bot.session_times(day); flat = hm(flat_s)
            day_trades = []
            for tk in TICKS + ["16:00"]:
                T = hm(tk)
                # settle exits that happened by now
                for p in [p for p in open_pos if p["exit_min"] <= T or tk == "16:00"]:
                    open_pos.remove(p); cash += p["exit_fill"] * p["shares"]; closed.append(p)
                if tk == "16:00" or T > hm(until):
                    continue
                if len(day_trades) >= CFG["max_trades_per_day"]:
                    continue
                loss = -sum(min(p["pnl"], 0) for p in day_trades if p in closed)
                risk_open = sum(p["max_loss"] for p in open_pos)
                if loss + risk_open + CFG["max_loss_per_trade"] > CFG["max_daily_loss"]:
                    continue
                held = {p["sym"] for p in day_trades}
                lst = [c for c in cands.get((day, tk), []) if c["sym"] not in held][:CFG["max_candidates"]]
                pick = None
                if mode == "NOFILTER":
                    pick = lst[0] if lst else None
                else:
                    best = None
                    for c in lst:
                        r = cache.get("|".join(map(str, c["job"])))
                        if r is None:
                            continue
                        ok, _ = passes(r)
                        if not ok:
                            rejected += 1; continue
                        if best is None or r["avg_R"] > best[1]["avg_R"]:
                            best = (c, r)
                    pick = best[0] if best else None
                if not pick:
                    continue
                fill = round(pick["entry"] * (1 + CFG["slippage_pct"] / 100), 2)
                risk = round(fill - pick["stop"], 2)
                if risk <= 0:
                    continue
                equity = cash + sum(p["fill"] * p["shares"] for p in open_pos)
                sh = min(math.floor(CFG["max_loss_per_trade"] / risk),
                         math.floor(equity * CFG["position_cap_pct"] / 100 / fill),
                         math.floor(cash / fill))
                if sh < 1:
                    continue
                D = days_by_sym[pick["sym"]][day]
                px, why, emin = outcome(D, pick["k"], fill, pick["stop"], pick["target"], flat)
                xf = round(px * (1 - CFG["slippage_pct"] / 100), 2)
                p = dict(day=day, tick=tk, sym=pick["sym"], shares=sh, fill=fill, stop=pick["stop"],
                         target=pick["target"], exit_fill=xf, exit_why=why, exit_min=emin,
                         max_loss=round(risk * sh, 2), pnl=round((xf - fill) * sh, 2),
                         R=round((xf - fill) / risk, 2))
                cash -= fill * sh; open_pos.append(p); day_trades.append(p)
            curve.append((day, round(cash, 2)))
        results[mode] = dict(trades=closed, curve=curve, rejected=rejected, end=cash)

    # SPY buy & hold over the same days
    spy = load_days("SPY")[1]
    s0 = spy[test_days[0]][0]["o"]; s1 = spy[test_days[-1]][max(spy[test_days[-1]])]["c"]

    out = {"test_days": test_days, "spy_pct": round(100 * (s1 / s0 - 1), 2), "config": CFG}
    for mode, r in results.items():
        t = r["trades"]; peak = CFG["start_cash"]; dd = 0
        for _, eq in r["curve"]:
            peak = max(peak, eq); dd = max(dd, peak - eq)
        out[mode] = {
            "n": len(t), "wins": sum(1 for x in t if x["pnl"] > 0),
            "pnl": round(sum(x["pnl"] for x in t), 2),
            "avg_R": round(sum(x["R"] for x in t) / len(t), 3) if t else None,
            "targets": sum(1 for x in t if x["exit_why"] == "target"),
            "stops": sum(1 for x in t if x["exit_why"] == "stop"),
            "flats": sum(1 for x in t if x["exit_why"] == "flat"),
            "max_drawdown": round(dd, 2), "end": round(r["end"], 2),
            "days_traded": len({x["day"] for x in t}), "rejected": r["rejected"],
            "trades": t, "curve": r["curve"],
        }
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("SPY buy&hold %+.2f%%" % out["spy_pct"])
    for mode in ("FILTER", "NOFILTER"):
        o = out[mode]
        print("%-8s trades %3d  wins %3d  P&L %+8.2f  avgR %s  T/S/F %d/%d/%d  maxDD %.2f  end %.2f  days %d  rejected %d"
              % (mode, o["n"], o["wins"], o["pnl"], o["avg_R"], o["targets"], o["stops"], o["flats"],
                 o["max_drawdown"], o["end"], o["days_traded"], o["rejected"]))


if __name__ == "__main__":
    main()
