#!/usr/bin/env python3
"""VERWORFEN – Papier-Trading-Bot für Opening-Range-Breakouts (Day-Trading).

Warum verworfen: Im Backtest über 60 Tage −15 %, Kosten fressen den Vorteil (siehe verworfen/LIESMICH.md).
Läuft so nicht mehr: braucht die Skills des day-trader-skill-Pakets unter /root/.claude/skills.

Originalbeschreibung:
Paper-trading bot built on the day-trader-skill pack.

One run ("tick"):
  1. manage open paper positions (stop / target / flat by 15:55 ET) from real 5-min bars
  2. if inside the entry window: scan for fresh opening-range breakouts, run each
     candidate through trader-entry -> trader-exit -> trader-timemachine and only
     take the trade when the odds clear the quality bar below
  3. write the journal (bot/state.json) and print a short report

`python3 bot.py report` prints the running results.
Paper only: no broker is ever called.
"""
import json, math, os, subprocess, sys, urllib.request, datetime as dt
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # /home/user/trading (has trader/)
SK = "/root/.claude/skills"
STATE = os.path.join(HERE, "state.json")
UA = "Mozilla/5.0 (paper-bot)"

CFG = {
    "start_cash": 5000.0,
    "max_loss_per_trade": 50.0,
    "position_cap_pct": 75,
    "max_trades_per_day": 3,
    "max_daily_loss": 150.0,
    "entries_from": "09:45",
    "entries_until": "15:00",
    "flat_by": "15:55",
    "fresh_minutes": 50,          # breakout must be at most this old
    "slippage_pct": 0.03,         # per side, against us
    # quality bar ("only trades with good odds")
    "require_target_over_stop": True,
    "min_mc_avg_R": 0.15,
    "min_hist_triggered": 10,
    "min_hist_avg_R": 0.0,
    "max_candidates": 8,
}

UNIVERSE = ("AAPL,MSFT,NVDA,AMZN,GOOGL,META,TSLA,AVGO,AMD,NFLX,JPM,BAC,WFC,GS,MS,C,V,MA,AXP,"
            "XOM,CVX,COP,OXY,UNH,LLY,JNJ,PFE,MRK,ABBV,AMGN,KO,PEP,WMT,COST,TGT,HD,LOW,DIS,NKE,"
            "INTC,MU,QCOM,TXN,ORCL,CRM,ADBE,NOW,PLTR,UBER,SHOP,COIN,PYPL,SOFI,F,GM,BA,CAT,DE,GE,"
            "HON,T,VZ,SBUX,MCD,CMG,SMCI,ARM,SNOW,RIVN,HOOD,MSTR,PANW,CRWD,ANET,DELL,LRCX,AMAT,"
            "KLAC,MRVL,ON,ABNB,DASH,RBLX,NET,DDOG,ZS,TTD,LULU,DAL,UAL,CCL,AAL,WBD,PDD,BABA,JD,"
            "NIO,TSM,ASML,SPOT")


EARLY_CLOSE = {"2026-11-27": "13:00", "2026-12-24": "13:00", "2027-11-26": "13:00",
               "2027-12-24": "13:00"}


def session_times(day):
    """(entries_until, flat_by) for that day, shortened on 1 p.m. early closes."""
    if day in EARLY_CLOSE:
        c = hm(EARLY_CLOSE[day])
        f = lambda m: "%02d:%02d" % divmod(m, 60)
        return f(c - 60), f(c - 5)
    return CFG["entries_until"], CFG["flat_by"]


def now_et():
    return dt.datetime.now(ET)


def hm(s):
    h, m = s.split(":"); return int(h) * 60 + int(m)


def mins(t):
    return t.hour * 60 + t.minute


def load():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"config": CFG, "cash": CFG["start_cash"], "open": [], "closed": [],
            "skipped": [], "ticks": []}


def save(st):
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w"), indent=1)
    os.replace(tmp, STATE)


def run(args, timeout=300):
    p = subprocess.run([sys.executable, "-I"] + args, cwd=ROOT, capture_output=True,
                       text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def bars(sym):
    """Today's 5-minute bars: list of (start datetime ET, o, h, l, c)."""
    url = "https://query2.finance.yahoo.com/v8/finance/chart/%s?range=1d&interval=5m" % sym
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    d = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    out = []
    for i, ts in enumerate(d.get("timestamp") or []):
        if None in (q["open"][i], q["high"][i], q["low"][i], q["close"][i]):
            continue
        out.append((dt.datetime.fromtimestamp(ts, ET), q["open"][i], q["high"][i],
                    q["low"][i], q["close"][i]))
    return out


def market_day(today):
    try:
        b = bars("SPY")
    except Exception:
        return None
    return any(x[0].date() == today for x in b)


# ---------------------------------------------------------------- positions
def manage(st, t):
    still = []
    for p in st["open"]:
        try:
            b = [x for x in bars(p["symbol"]) if x[0].date().isoformat() == p["date"]]
        except Exception as e:
            p.setdefault("notes", []).append("bars failed %s" % e); still.append(p); continue
        entry_close = hm(p["entry_bar_close"])
        flat = hm(session_times(p["date"])[1])
        exit_px = reason = exit_t = None
        for (s, o, h, l, c) in b:
            start = mins(s)
            if start + 5 <= entry_close:
                continue                      # bar finished before we got in
            if start + 5 > flat:
                break
            if l <= p["stop"]:                # stop first if both in one bar (conservative)
                exit_px, reason = min(p["stop"], o), "stop"; exit_t = s
                break
            if h >= p["target"]:
                exit_px, reason = max(p["target"], o), "target"
                exit_t = s
                break
            if start + 5 == flat:
                exit_px, reason, exit_t = c, "flat by close", s
                break
        if exit_px is None:
            past_flat = p["date"] < t.date().isoformat() or mins(t) >= flat
            if past_flat and b:
                last = [x for x in b if mins(x[0]) + 5 <= flat] or b
                exit_px, reason, exit_t = last[-1][4], "flat by close", last[-1][0]
        if exit_px is None:
            p["last"] = round(b[-1][4], 2) if b else None
            still.append(p); continue
        fill = round(exit_px * (1 - CFG["slippage_pct"] / 100), 2)
        pnl = round((fill - p["fill"]) * p["shares"], 2)
        p.update({"exit": fill, "exit_reason": reason,
                  "exit_time": exit_t.strftime("%H:%M") if exit_t else None,
                  "pnl": pnl, "R": round((fill - p["fill"]) / p["risk"], 2)})
        st["cash"] = round(st["cash"] + fill * p["shares"], 2)
        st["closed"].append(p)
    st["open"] = still


# ---------------------------------------------------------------- entries
def day_stats(st, day):
    trades = [p for p in st["open"] + st["closed"] if p["date"] == day]
    loss = -sum(min(p.get("pnl", 0), 0) for p in trades)
    risk_open = sum(p["max_loss"] for p in st["open"] if p["date"] == day)
    return trades, loss, risk_open


def look_for_entries(st, t, log):
    day = t.date().isoformat()
    trades, loss, risk_open = day_stats(st, day)
    if len(trades) >= CFG["max_trades_per_day"]:
        log.append("Tageslimit Trades erreicht"); return
    if loss + risk_open + CFG["max_loss_per_trade"] > CFG["max_daily_loss"]:
        log.append("Tagesverlust-Limit erlaubt keinen weiteren Trade"); return
    held = {p["symbol"] for p in trades}

    wl = os.path.join(HERE, "watch.json")
    rc, out, err = run([SK + "/trader-scanner/scan.py", "orb", "--symbols", UNIVERSE,
                        "--out", wl, "--quiet"], timeout=600)
    if rc != 0 or not os.path.exists(wl):
        log.append("Scanner-Fehler: " + (err or out)[-300:]); return
    hits = json.load(open(wl)).get("hits", [])
    log.append("Scanner: %d Ausbrüche über die Eröffnungsspanne" % len(hits))

    cands = []
    for h in hits:
        if h["symbol"] in held:
            continue
        rc, out, err = run([SK + "/trader-entry/entry.py", "check", h["symbol"], "--setup", "orb",
                            "--json"])
        try:
            e = json.loads(out)
        except Exception:
            continue
        if e.get("status") != "triggered":
            continue
        age = e.get("minutes_since") or 999
        last = (e.get("last") or {})
        if age > CFG["fresh_minutes"] or (last.get("vs_level_pct") or -1) <= 0:
            continue
        cands.append((h["symbol"], age, e))
    cands.sort(key=lambda x: x[1])
    log.append("Frische Signale (<= %d min, Kurs noch über der Spanne): %s" %
               (CFG["fresh_minutes"], ", ".join(c[0] for c in cands) or "keine"))

    best = None
    for sym, age, e in cands[:CFG["max_candidates"]]:
        last = e["last"]
        bs = dt.datetime.strptime(last["bar_start"], "%H:%M") + dt.timedelta(minutes=5)
        etime = bs.strftime("%I:%M %p").lstrip("0")
        entry = round(last["close"], 2)
        run([SK + "/trader-entry/entry.py", "check", sym, "--setup", "orb", "--write"])
        rc, out, err = run([SK + "/trader-exit/exit.py", "plan", "--entry", str(entry), "--time",
                            etime, "--stop", "or-mid", "--target", "2R", "--write"])
        if rc != 0:
            st["skipped"].append({"date": day, "time": t.strftime("%H:%M"), "symbol": sym,
                                  "why": "exit plan refused: " + (err or out).strip()[-160:]})
            continue
        rc, out, err = run([SK + "/trader-timemachine/timemachine.py", "run", "--json",
                            "--seed", "19"], timeout=600)
        try:
            tm = json.loads(out)
        except Exception:
            st["skipped"].append({"date": day, "time": t.strftime("%H:%M"), "symbol": sym,
                                  "why": "timemachine failed"}); continue
        mc, hi, plan = tm["mc"], tm["history"], tm["plan"]
        why = []
        if CFG["require_target_over_stop"] and mc["p_target"] <= mc["p_stop"]:
            why.append("Ziel %.0f%% <= Stop %.0f%%" % (mc["p_target"] * 100, mc["p_stop"] * 100))
        if mc["avg_R"] < CFG["min_mc_avg_R"]:
            why.append("Sim-Ø-R %.2f < %.2f" % (mc["avg_R"], CFG["min_mc_avg_R"]))
        if hi["triggered"] < CFG["min_hist_triggered"]:
            why.append("nur %d historische Signale" % hi["triggered"])
        if hi["avg_R"] <= CFG["min_hist_avg_R"]:
            why.append("Historie Ø-R %.2f" % hi["avg_R"])
        rec = {"date": day, "time": t.strftime("%H:%M"), "symbol": sym, "entry": plan["entry"],
               "stop": plan["stop"], "target": plan["target"], "p_target": mc["p_target"],
               "p_stop": mc["p_stop"], "mc_avg_R": mc["avg_R"], "hist_n": hi["triggered"],
               "hist_avg_R": hi["avg_R"], "verdict": tm.get("verdict")}
        if why:
            rec["why"] = "; ".join(why); st["skipped"].append(rec); continue
        if best is None or mc["avg_R"] > best[1]["mc_avg_R"]:
            best = (plan, rec)

    if not best:
        log.append("Kein Kandidat hat die Qualitätsschwelle geschafft -> kein Trade"); return
    plan, rec = best
    fill = round(plan["entry"] * (1 + CFG["slippage_pct"] / 100), 2)
    risk = round(fill - plan["stop"], 2)
    if risk <= 0:
        log.append("%s: Risiko nach Slippage <= 0, übersprungen" % plan["symbol"]); return
    equity = st["cash"] + sum(p["fill"] * p["shares"] for p in st["open"])
    shares = min(math.floor(CFG["max_loss_per_trade"] / risk),
                 math.floor(equity * CFG["position_cap_pct"] / 100 / fill),
                 math.floor(st["cash"] / fill))
    if shares < 1:
        log.append("%s: 0 Aktien passen ins Budget" % plan["symbol"]); return
    st["cash"] = round(st["cash"] - shares * fill, 2)
    pos = dict(rec, fill=fill, shares=shares, risk=risk, max_loss=round(risk * shares, 2),
               entry_bar_close=dt.datetime.strptime(plan["entry_time"], "%I:%M %p").strftime("%H:%M"))
    st["open"].append(pos)
    log.append("PAPER-KAUF %d %s @ %.2f | Stop %.2f | Ziel %.2f | max Verlust $%.2f | "
               "Sim: Ziel %.0f%% / Stop %.0f%%, Ø-R %.2f | Historie %d Signale Ø-R %.2f"
               % (shares, plan["symbol"], fill, plan["stop"], plan["target"], pos["max_loss"],
                  rec["p_target"] * 100, rec["p_stop"] * 100, rec["mc_avg_R"], rec["hist_n"],
                  rec["hist_avg_R"]))


# ---------------------------------------------------------------- report
def report(st):
    c = st["closed"]
    wins = [p for p in c if p["pnl"] > 0]
    pnl = sum(p["pnl"] for p in c)
    equity = st["cash"] + sum(p["fill"] * p["shares"] for p in st["open"])
    days = sorted({x["date"] for x in st["ticks"] if x.get("open", True)})
    lines = ["=== Paper-Bot Bilanz ===",
             "Handelstage beobachtet: %d | Ticks: %d" % (len(days), len(st["ticks"])),
             "Trades abgeschlossen: %d | offen: %d | abgelehnt (schlechte Chancen): %d"
             % (len(c), len(st["open"]), len([s for s in st["skipped"] if "why" in s])),
             "Gewinner: %d | Verlierer: %d | Trefferquote: %s"
             % (len(wins), len(c) - len(wins), ("%.0f%%" % (100 * len(wins) / len(c))) if c else "-"),
             "Summe G/V: %+.2f $ | Ø R pro Trade: %s"
             % (pnl, ("%+.2f" % (sum(p["R"] for p in c) / len(c))) if c else "-"),
             "Konto: %.2f $ (Start %.2f $, %+.2f%%)"
             % (equity, CFG["start_cash"], 100 * (equity / CFG["start_cash"] - 1))]
    for p in c:
        lines.append("  %s %s %d @ %.2f -> %.2f (%s %s)  %+.2f $  %+.2fR"
                     % (p["date"], p["symbol"], p["shares"], p["fill"], p["exit"], p["exit_reason"],
                        p["exit_time"], p["pnl"], p["R"]))
    for p in st["open"]:
        lines.append("  OFFEN %s %s %d @ %.2f stop %.2f ziel %.2f letzter %s"
                     % (p["date"], p["symbol"], p["shares"], p["fill"], p["stop"], p["target"],
                        p.get("last")))
    return "\n".join(lines)


def main():
    st = load()
    if len(sys.argv) > 1 and sys.argv[1] == "report":
        print(report(st)); return
    t = now_et()
    log = ["Tick %s ET" % t.strftime("%Y-%m-%d %H:%M")]
    if t.weekday() >= 5 or not market_day(t.date()):
        log.append("Börse heute geschlossen")
        if st["open"]:
            manage(st, t)
    else:
        manage(st, t)
        m = mins(t)
        until, _ = session_times(t.date().isoformat())
        if hm(CFG["entries_from"]) <= m <= hm(until):
            look_for_entries(st, t, log)
        else:
            log.append("außerhalb des Einstiegsfensters (%s-%s ET)" % (CFG["entries_from"], until))
    st["ticks"].append({"t": t.strftime("%Y-%m-%d %H:%M"), "date": t.date().isoformat(),
                        "open": "Börse heute geschlossen" not in log, "log": log})
    save(st)
    print("\n".join(log))
    print()
    print(report(st))


if __name__ == "__main__":
    main()
