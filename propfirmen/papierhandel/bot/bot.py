#!/usr/bin/env python3
"""Handels-Bot für Propchallenge 91 % (Momentum-Woche, ohne Hebel) mit MetaTrader 5 unter Windows.

Die Windows-Aufgabenplanung startet `python bot.py lauf` alle 5 Minuten (Mo–Fr). Bei jedem Lauf schaut der Bot,
ob etwas zu tun ist. Die Börsenzeiten rechnet er selbst, auch bei Sommer- und Winterzeit:

  Montag 17:15–17:30 Uhr (Frankfurt)   Signal berechnen, EU-Aktien kaufen
  Montag 15:45–16:00 Uhr (New York)    US-Aktien kaufen (in Deutschland meist 21:45–22:00 Uhr)
  Freitag zu denselben Zeiten          alles verkaufen, Woche ins Tagebuch
  immer                                Wächter: schließt alles, bevor Tages- oder Gesamtlimit reißt

Befehle:
  python bot.py check      Verbindung zu MT5 prüfen, Aktiennamen und Positionsgrößen anzeigen
  python bot.py symbole    MT5-Namen der 22 Aktien suchen (Hilfe für konfig.json)
  python bot.py lauf       ein Durchgang (das macht die Aufgabenplanung)
  python bot.py status     was der Bot gerade weiß
  python bot.py weiter     nach einem Stopp durch den Wächter wieder freigeben

Solange in konfig.json "echt": false steht (Probebetrieb), schickt der Bot KEINE Orders, sondern schreibt nur,
was er tun würde.
"""
import argparse
import datetime as dt
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, ".."))
import signal_kern as K  # noqa: E402
import papier as P  # noqa: E402

JOURNAL = P.JOURNAL
STATUS = os.path.join(JOURNAL, "bot_status.json")
LOG = os.path.join(JOURNAL, "bot.log")
KONFIG = os.path.join(HIER, "konfig.json")
BERLIN, NEW_YORK = ZoneInfo("Europe/Berlin"), ZoneInfo("America/New_York")
EU_FENSTER = (dt.time(17, 15), dt.time(17, 30))   # Ortszeit Frankfurt/Paris/Madrid, Schluss 17:30
US_FENSTER = (dt.time(15, 45), dt.time(16, 0))    # Ortszeit New York, Schluss 16:00
MINI_NACH_TAGEN = 25                               # FTMO: nach 30 Tagen ohne Trade droht Inaktivität

mt5 = None   # wird in verbinden() geladen


# ---------------------------------------------------------------- Hilfen
def log(text):
    os.makedirs(JOURNAL, exist_ok=True)
    zeile = "%s  %s" % (dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text)
    print(zeile)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(zeile + "\n")


def lade_konfig():
    if not os.path.exists(KONFIG):
        sys.exit("konfig.json fehlt: konfig.beispiel.json kopieren, umbenennen und anpassen (siehe LIESMICH.md).")
    return json.load(open(KONFIG, encoding="utf-8"))


def lade_status():
    return json.load(open(STATUS, encoding="utf-8")) if os.path.exists(STATUS) else {}


def speichere_status(s):
    os.makedirs(JOURNAL, exist_ok=True)
    json.dump(s, open(STATUS, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def im_fenster(zeit, fenster):
    return fenster[0] <= zeit.time() < fenster[1]


# ---------------------------------------------------------------- MetaTrader 5
def verbinden(k):
    global mt5
    if mt5 is None:
        import MetaTrader5 as modul  # nur unter Windows verfügbar: pip install MetaTrader5
        mt5 = modul
    ok = mt5.initialize(path=k["mt5_pfad"]) if k.get("mt5_pfad") else mt5.initialize()
    if not ok:
        raise RuntimeError("Keine Verbindung zu MetaTrader 5: %s. Läuft MT5 und ist das Konto eingeloggt?" % (mt5.last_error(),))
    konto = mt5.account_info()
    if konto is None:
        raise RuntimeError("MT5 läuft, aber kein Konto eingeloggt.")
    return konto


def meine_positionen(k):
    return [p for p in (mt5.positions_get() or []) if p.magic == k["magic"]]


def fuellart(info):
    if info.filling_mode & 1:
        return mt5.ORDER_FILLING_FOK
    if info.filling_mode & 2:
        return mt5.ORDER_FILLING_IOC
    return mt5.ORDER_FILLING_RETURN


def symbol_bereit(name):
    info = mt5.symbol_info(name)
    if info is None:
        return None
    if not info.visible:
        mt5.symbol_select(name, True)
        info = mt5.symbol_info(name)
    return info


def lots_fuer(info, wert, preis):
    """Lots für einen Positionswert in Kontowährung. Der Wert je Lot kommt von MT5 selbst (inkl. Wechselkurs)."""
    wert_je_lot = preis * info.trade_tick_value / info.trade_tick_size
    if wert_je_lot <= 0:
        return 0.0
    roh = wert / wert_je_lot
    schritt = info.volume_step
    lots = math.floor(roh / schritt + 1e-9) * schritt
    lots = min(lots, info.volume_max)
    return round(lots, 8) if lots >= info.volume_min else 0.0


def kaufen(k, yahoo, wert):
    name = k["symbole"].get(yahoo)
    if not name:
        log("  %s: kein MT5-Name in konfig.json, übersprungen" % yahoo)
        return None
    info = symbol_bereit(name)
    tick = mt5.symbol_info_tick(name)
    if info is None or tick is None:
        log("  %s (%s): bei MT5 nicht gefunden, übersprungen" % (yahoo, name))
        return None
    lots = lots_fuer(info, wert, tick.ask)
    if lots <= 0:
        log("  %s (%s): Positionswert %.0f zu klein für die Mindestgröße, übersprungen" % (yahoo, name, wert))
        return None
    text = "KAUF %s (%s): %s Lots zu %.2f, Wert ca. %.0f %s" % (yahoo, name, lots, tick.ask, wert, k.get("waehrung", "USD"))
    if not k["echt"]:
        log("  PROBE  " + text)
        return {"yahoo": yahoo, "mt5": name, "lots": lots, "kurs": tick.ask}
    r = mt5.order_send({"action": mt5.TRADE_ACTION_DEAL, "symbol": name, "volume": lots, "type": mt5.ORDER_TYPE_BUY,
                        "price": tick.ask, "deviation": 30, "magic": k["magic"], "comment": "P91",
                        "type_time": mt5.ORDER_TIME_GTC, "type_filling": fuellart(info)})
    if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
        log("  FEHLER  %s -> %s" % (text, getattr(r, "comment", mt5.last_error())))
        return None
    log("  " + text + "  -> ausgeführt zu %.2f" % r.price)
    return {"yahoo": yahoo, "mt5": name, "lots": lots, "kurs": r.price}


def schliessen(k, pos, grund):
    tick = mt5.symbol_info_tick(pos.symbol)
    info = symbol_bereit(pos.symbol)
    text = "VERKAUF %s: %s Lots (%s), offen %+.2f" % (pos.symbol, pos.volume, grund, pos.profit)
    if not k["echt"]:
        log("  PROBE  " + text)
        return True
    r = mt5.order_send({"action": mt5.TRADE_ACTION_DEAL, "symbol": pos.symbol, "volume": pos.volume, "type": mt5.ORDER_TYPE_SELL,
                        "position": pos.ticket, "price": tick.bid, "deviation": 30, "magic": k["magic"], "comment": "P91",
                        "type_time": mt5.ORDER_TIME_GTC, "type_filling": fuellart(info)})
    if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
        log("  FEHLER  %s -> %s" % (text, getattr(r, "comment", mt5.last_error())))
        return False
    log("  " + text + "  -> ausgeführt zu %.2f" % r.price)
    return True


def ist_eu(k, mt5_name):
    rueck = {v: t for t, v in k["symbole"].items()}
    return K.WAEHRUNG.get(rueck.get(mt5_name, ""), "USD") == "EUR"


# ---------------------------------------------------------------- Ablauf
def neue_woche(s, montag):
    for f in ("signal", "eu_gekauft", "us_gekauft", "eu_verkauft", "us_verkauft", "konto_montag", "tief", "eingetragen", "kaeufe", "altbestand_geprueft"):
        s.pop(f, None)
    s["woche"] = str(montag)


def signal_holen(k, s, offline, konto):
    montag = dt.date.fromisoformat(s["woche"])
    m = P.markt(offline)
    sig = m.signal(montag)
    if "aussetzen" in sig:
        log("Signal: diese Woche NICHT handeln: " + sig["aussetzen"])
        s["signal"] = {"wahl": [], "grund": sig["aussetzen"]}
        return
    if sig["offen_fehlt"]:
        log("Signal: ACHTUNG, Montags-Eröffnung fehlt für %s (Daten von Yahoo noch unvollständig)" % ", ".join(sig["offen_fehlt"]))
    log("Signal: Marktfilter %s (SPY %.2f, EMA50 %.2f), Kandidaten: %s, Auswahl: %s" % (
        "AN" if sig["spy_ok"] else "AUS", sig["spy"], sig["spy_ema50"], ", ".join(sig["kandidaten"]) or "keine",
        ", ".join(sig["wahl"]) or "keine (Cash)"))
    s["signal"] = {"wahl": sig["wahl"], "konto": konto.balance, "offen_fehlt": sig["offen_fehlt"]}
    s["konto_montag"] = konto.equity


def kaufe_teil(k, s, waehrung):
    wahl = [t for t in s["signal"]["wahl"] if K.WAEHRUNG[t] == waehrung]
    wert = s["signal"]["konto"] * k["anteil"]
    for t in wahl:
        r = kaufen(k, t, wert)
        if r:
            s.setdefault("kaeufe", []).append(r)
            s["letzter_trade"] = dt.datetime.now().isoformat(timespec="minutes")
    if wahl:
        trades = [z for z in P.lies(P.TRADES) if z["montag"] != s["woche"] or z["aktie"] not in wahl]
        for t in wahl:
            r = next((x for x in s.get("kaeufe", []) if x["yahoo"] == t), None)
            trades.append({"montag": s["woche"], "aktie": t, "waehrung": waehrung, "stueck_plan": r["lots"] if r else "",
                           "kurs_plan": "%.2f" % r["kurs"] if r else "", "kauf_kurs": "%.2f" % r["kurs"] if r and k["echt"] else "",
                           "verkauf_kurs": "", "gebuehren_usd": "", "notiz": ("Bot" if k["echt"] else "Bot-Probe") if r else "nicht gekauft"})
        P.schreibe(P.TRADES, P.TRADE_FELDER, trades)


def woche_eintragen(k, s, offline, konto):
    montag = dt.date.fromisoformat(s["woche"])
    freitag = montag + dt.timedelta(days=4)
    wahl = s.get("signal", {}).get("wahl", [])
    m = P.markt(offline)
    import pandas as pd
    rb = P.backtest_rendite(m, pd.Timestamp(montag), pd.Timestamp(freitag), wahl, P.eurusd()) if wahl and pd.Timestamp(freitag) in m.tage else 0.0
    if not k["echt"]:
        log("Woche %s: Probebetrieb, laut Backtest %s. (Im Probebetrieb kein Eintrag in wochen.csv.)" % (montag, P.pct(rb)))
        return
    vorher = [z for z in P.lies(P.WOCHEN) if z["montag"] < str(montag)]
    konto_mo = float(vorher[-1]["konto_freitag"]) if vorher else s.get("konto_montag", konto.balance)
    rp = konto.balance / konto_mo - 1
    wochen = [z for z in P.lies(P.WOCHEN) if z["montag"] != str(montag)]
    wochen.append({"montag": str(montag), "freitag": str(freitag), "aktien": " ".join(wahl), "konto_montag": "%.2f" % konto_mo,
                   "konto_freitag": "%.2f" % konto.balance, "konto_tief": "%.2f" % s.get("tief", konto.balance),
                   "rendite_papier": "%.6f" % rp, "rendite_backtest": "%.6f" % rb, "abweichung": "%.6f" % (rp - rb)})
    P.schreibe(P.WOCHEN, P.WOCHEN_FELDER, sorted(wochen, key=lambda z: z["montag"]))
    log("Woche %s eingetragen: Konto %s, Backtest %s, Abweichung %s Prozentpunkte" % (montag, P.pct(rp), P.pct(rb), P.pp(rp - rb)))


def waechter(k, s, konto):
    """Schließt alles, bevor ein FTMO-Limit reißt. Gibt True zurück, wenn gestoppt wurde."""
    start, puffer = k["startkapital"], k["puffer"]
    ref = s.get("ref_saldo", konto.balance)
    tag_grenze = ref - (k["tageslimit"] - puffer) * start
    ges_grenze = start * (1 - k["gesamtlimit"] + puffer)
    grund = None
    if konto.equity <= tag_grenze:
        grund = "Tageslimit nah: Equity %.0f <= %.0f (Saldo um Mitternacht %.0f − %.0f %%)" % (konto.equity, tag_grenze, ref, (k["tageslimit"] - puffer) * 100)
    elif konto.equity <= ges_grenze:
        grund = "Gesamtlimit nah: Equity %.0f <= %.0f" % (konto.equity, ges_grenze)
    elif k.get("ziel") and konto.equity >= start * (1 + k["ziel"]):
        grund = "ZIEL ERREICHT: Equity %.0f >= %.0f" % (konto.equity, start * (1 + k["ziel"]))
    if not grund:
        return False
    log("WÄCHTER: " + grund + " -> alles schließen, Bot pausiert (python bot.py weiter zum Freigeben)")
    for p in meine_positionen(k):
        schliessen(k, p, "Wächter")
    s["gestoppt"] = grund
    return True


def mini_trade(k, s):
    name = k.get("mini_trade_symbol")
    if not name:
        log("Hinweis: seit %d Tagen kein Trade. FTMO-Inaktivität droht; mini_trade_symbol in konfig.json setzen oder von Hand handeln." % MINI_NACH_TAGEN)
        return
    info, tick = symbol_bereit(name), mt5.symbol_info_tick(name)
    if info is None or tick is None:
        log("Mini-Trade: %s nicht gefunden" % name)
        return
    if not k["echt"]:
        log("  PROBE  Mini-Trade %s: %s Lots kaufen und sofort verkaufen (gegen Inaktivität)" % (name, info.volume_min))
    else:
        r = mt5.order_send({"action": mt5.TRADE_ACTION_DEAL, "symbol": name, "volume": info.volume_min, "type": mt5.ORDER_TYPE_BUY,
                            "price": tick.ask, "deviation": 30, "magic": k["magic"], "comment": "P91 mini",
                            "type_time": mt5.ORDER_TIME_GTC, "type_filling": fuellart(info)})
        if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
            log("Mini-Trade FEHLER: %s" % getattr(r, "comment", mt5.last_error()))
            return
        for p in meine_positionen(k):
            if p.symbol == name and p.comment.startswith("P91 mini"):
                schliessen(k, p, "Mini-Trade")
        log("Mini-Trade %s ausgeführt (gegen Inaktivität)" % name)
    s["letzter_trade"] = dt.datetime.now().isoformat(timespec="minutes")


def lauf(a):
    k = lade_konfig()
    jetzt = dt.datetime.fromisoformat(a.jetzt).replace(tzinfo=BERLIN) if a.jetzt else dt.datetime.now(BERLIN)
    berlin, ny = jetzt.astimezone(BERLIN), jetzt.astimezone(NEW_YORK)
    konto = verbinden(k)
    s = lade_status()
    if s.get("tag") != str(berlin.date()):                    # erster Lauf des Tages: Saldo merken (FTMO-Tageslimit)
        s["tag"], s["ref_saldo"] = str(berlin.date()), konto.balance
    pos = meine_positionen(k)
    if pos:
        s["tief"] = min(s.get("tief", konto.equity), konto.equity)
    if s.get("gestoppt"):
        speichere_status(s)
        return
    if waechter(k, s, konto):
        speichere_status(s)
        return

    wt = berlin.weekday()
    montag = berlin.date() - dt.timedelta(days=wt)
    if s.get("woche") != str(montag):
        neue_woche(s, montag)

    if wt == 0:                                                 # Montag: kaufen
        eu, us = im_fenster(berlin, EU_FENSTER), im_fenster(ny, US_FENSTER)
        if (eu or us) and not s.get("altbestand_geprueft"):
            s["altbestand_geprueft"] = True
            alt = meine_positionen(k)
            if alt:
                log("Noch Positionen aus der Vorwoche offen (Freitag Feiertag oder verpasst?) -> zuerst schließen")
                for p in alt:
                    schliessen(k, p, "Altbestand")
                konto = mt5.account_info()
        if (eu or us) and "signal" not in s:
            log("Montag %s: Signal berechnen" % montag)
            signal_holen(k, s, a.offline, konto)
            if eu is False and us:
                log("EU-Kaufzeit war schon vorbei: EU-Aktien dieser Woche werden ausgelassen")
                s["eu_gekauft"] = True
        if eu and not s.get("eu_gekauft"):
            kaufe_teil(k, s, "EUR")
            s["eu_gekauft"] = True
        if us and not s.get("us_gekauft"):
            kaufe_teil(k, s, "USD")
            s["us_gekauft"] = True
    if wt == 4:                                                 # Freitag: verkaufen
        if im_fenster(berlin, EU_FENSTER) and not s.get("eu_verkauft"):
            for p in meine_positionen(k):
                if ist_eu(k, p.symbol):
                    schliessen(k, p, "Freitag")
            s["eu_verkauft"] = True
        if im_fenster(ny, US_FENSTER) and not s.get("us_verkauft"):
            for p in meine_positionen(k):
                schliessen(k, p, "Freitag")
            s["us_verkauft"] = True
        if s.get("us_verkauft") and not s.get("eingetragen") and ny.time() >= dt.time(15, 55):
            s["eingetragen"] = True
            woche_eintragen(k, s, a.offline, mt5.account_info())

    if 0 <= wt <= 4 and dt.time(16, 0) <= berlin.time() < dt.time(16, 5):   # einmal täglich: Inaktivität prüfen
        letzter = s.get("letzter_trade")
        tage = (berlin.date() - dt.date.fromisoformat(letzter[:10])).days if letzter else None
        if tage is not None and tage >= MINI_NACH_TAGEN and not meine_positionen(k):
            mini_trade(k, s)
        elif letzter is None:
            s["letzter_trade"] = berlin.isoformat(timespec="minutes")
    speichere_status(s)


def check(a):
    k = lade_konfig()
    konto = verbinden(k)
    print("Verbunden: Konto %s, Server %s, Währung %s, Saldo %.2f, Equity %.2f, Hebel 1:%s" % (
        konto.login, konto.server, konto.currency, konto.balance, konto.equity, konto.leverage))
    print("Modus: %s" % ("ECHTE ORDERS" if k["echt"] else "Probebetrieb (keine Orders)"))
    ti = mt5.terminal_info()
    if ti is not None and not ti.trade_allowed:
        print("ACHTUNG: In MT5 ist 'Algo Trading' ausgeschaltet. Für echte Orders den Knopf 'Algo Trading' einschalten.")
    wert = konto.balance * k["anteil"]
    print("\n%-8s %-14s %-8s %10s %8s %8s" % ("Yahoo", "MT5", "Status", "Kurs", "Lots", "Min"))
    fehlt = 0
    for t in K.AKTIEN:
        name = k["symbole"].get(t)
        info = symbol_bereit(name) if name else None
        tick = mt5.symbol_info_tick(name) if info else None
        if info is None:
            fehlt += 1
            print("%-8s %-14s %-8s" % (t, name or "-", "FEHLT"))
            continue
        preis = tick.ask if tick and tick.ask else info.ask
        print("%-8s %-14s %-8s %10.2f %8s %8s" % (t, name, "ok" if info.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL else "gesperrt",
                                                preis, lots_fuer(info, wert, preis) if preis else "?", info.volume_min))
    print("\n%d von 22 Aktien gefunden." % (22 - fehlt) + ("" if not fehlt else " Fehlende: Namen mit 'python bot.py symbole' suchen und in konfig.json eintragen."))


def symbole(a):
    k = lade_konfig()
    verbinden(k)
    for t in K.AKTIEN:
        wurzel = t.split(".")[0]
        treffer = [x.name for x in (mt5.symbols_get("*%s*" % wurzel) or [])][:8]
        print("%-8s -> %s" % (t, ", ".join(treffer) or "nichts gefunden"))


def status(a):
    print(json.dumps(lade_status(), indent=1, ensure_ascii=False))


def weiter(a):
    s = lade_status()
    if s.pop("gestoppt", None):
        log("Bot wieder freigegeben.")
    speichere_status(s)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("befehl", choices=["lauf", "check", "symbole", "status", "weiter"])
    p.add_argument("--jetzt", help="Zeit vortäuschen (Berliner Zeit, z. B. 2027-01-11T17:20), nur zum Testen")
    p.add_argument("--offline", action="store_true", help="keine neuen Kurse laden")
    a = p.parse_args()
    try:
        {"lauf": lauf, "check": check, "symbole": symbole, "status": status, "weiter": weiter}[a.befehl](a)
    except Exception as e:
        log("FEHLER: %s" % e)
        raise
    finally:
        if mt5 is not None:
            mt5.shutdown()
