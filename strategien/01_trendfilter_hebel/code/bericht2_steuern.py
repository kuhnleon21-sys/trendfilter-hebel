#!/usr/bin/env python3
"""BERICHT 2 – „Trendfilter mit Hebel nach Steuern“: Was nach deutschen Steuern übrig bleibt.

Liest die Zahlen aus Schritt 4 (report/tax_*.json) und schreibt report/Trendfilter_Hebel_nach_Steuern.html.
Daraus macht render_pdf.js das PDF in ../berichte/.

Aufbau dieser Datei:
  1. Zahlen laden, Namen und Farben der Varianten, Helfer zum Formatieren (pct, pp, eur)
  2. Diagramme und Tabellen (main_table, bars, curve, roll_chart, oos_table, allow_table, mix_table)
  3. Der Berichtstext als großer HTML-Block (die Variable doc, ein f-String)

Aufruf:  python3 bericht2_steuern.py
"""
import json, math, datetime as dt, html, statistics as st

T = {k: json.load(open("report/tax_%s.json" % k))["rows"] for k in ("main", "mix", "allow", "oos", "roll", "curve")}
import os, sys
# Ordner gemeinsam/ einbinden: dort liegen das Aussehen (stil.css) und das PDF-Werkzeug
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "gemeinsam"))
import pfade
css = "\n" + open(pfade.STIL_CSS).read()
e = html.escape
V1, VA, VS, V3, V4 = ("1x Kaufen & Halten", "2x mit Filter, Aktienfonds (30 % frei)", "2x mit Filter, Swap-ETF (0 % frei)",
                      "3x mit Filter, ETP (0 % frei)", "4x mit Filter, ETP (0 % frei)")
COL = {V1: "#8A8F99", VA: "#E07A2F", VS: "#2F6690", V3: "#6B4E9B", V4: "#B23A3A"}
SHORT = {V1: "1x Halten", VA: "2x Aktienfonds", VS: "2x Swap-ETF", V3: "3x ETP", V4: "4x ETP"}


def pct(v, d=1, sign=False):
    s = ("%." + str(d) + "f") % (abs(v) * 100)
    pre = "−" if v < 0 else ("+" if sign and v > 0 else "")
    return pre + s.replace(".", ",") + " %"


def pp(v):
    return ("−" if v < 0 else "+") + ("%.1f" % abs(v * 100)).replace(".", ",") + " Pp."


def eur(v):
    return ("%.2f Mio. €" % (v / 1e6)).replace(".", ",") if v >= 1e6 else "{:,.0f} €".format(int(v + 0.5)).replace(",", ".")


def m(asset, var, f):
    return next(r[f] for r in T["main"] if r["asset"] == asset and r["variante"] == var)


def main_table(asset):
    rows = []
    for v in (V1, VA, VS, V3, V4):
        hl = ' class="hl"' if v == VS else ""
        rows.append('<tr%s><td class="l">%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td class="b">%s</td><td>%s</td><td>%d</td><td>%s</td></tr>' % (
            hl, e(v), eur(m(asset, v, "vor")), eur(m(asset, v, "nach")), pct(m(asset, v, "cagr_vor")), pct(m(asset, v, "cagr_nach")),
            pp(m(asset, v, "cagr_nach") - m(asset, v, "cagr_vor")), eur(m(asset, v, "steuern")), m(asset, v, "verkaeufe"), pct(m(asset, v, "mdd_nach"), 0)))
    return ('<table><tr><th class="l">Variante</th><th>Endwert vor Steuer</th><th>Endwert nach Steuer</th><th>Rendite p.a. vor Steuer</th>'
            '<th>Rendite p.a. nach Steuer</th><th>Verlust durch Steuer</th><th>Gezahlte Steuern</th><th>Verkäufe</th><th>Max. Einbruch nach Steuer</th></tr>'
            + "".join(rows) + "</table>")


def bars(asset):
    """Grouped horizontal bars: return p.a. before and after tax."""
    W, rowh = 720, 34
    vs = (V1, VA, VS, V3, V4)
    H = len(vs) * rowh + 30
    L, R = 150, W - 70
    mx = max(m(asset, v, "cagr_vor") for v in vs) * 1.08
    X = lambda x: L + x / mx * (R - L)
    out = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="Rendite pro Jahr vor und nach Steuer je Variante">' % (W, H)]
    for t in [0, .05, .10, .15, .20]:
        if t <= mx:
            out.append('<line x1="%.1f" x2="%.1f" y1="0" y2="%d" stroke="#E3DDD0"/><text x="%.1f" y="%d" text-anchor="middle" class="tk">%s</text>'
                       % (X(t), X(t), H - 22, X(t), H - 6, pct(t, 0)))
    for i, v in enumerate(vs):
        y = i * rowh + 4
        a, b = m(asset, v, "cagr_vor"), m(asset, v, "cagr_nach")
        out.append('<text x="%d" y="%.1f" text-anchor="end" class="tk" style="font-size:11px;fill:#14213D">%s</text>' % (L - 8, y + 17, e(SHORT[v])))
        out.append('<rect x="%d" y="%d" width="%.1f" height="11" fill="#D9D2C3"/>' % (L, y + 3, X(a) - L))
        out.append('<rect x="%d" y="%d" width="%.1f" height="13" fill="%s"/>' % (L, y + 15, X(b) - L, COL[v]))
        out.append('<text x="%.1f" y="%d" class="tk">%s</text>' % (X(a) + 4, y + 12, pct(a)))
        out.append('<text x="%.1f" y="%d" class="tk" style="font-weight:600;fill:#14213D">%s</text>' % (X(b) + 4, y + 26, pct(b)))
    out.append("</svg>")
    return "".join(out)


def curve(asset, vs, h=320):
    rows = [r for r in T["curve"] if r["asset"] == asset and r["variante"] in vs]
    W = 720; L, Rr, Tp, B = 78, W - 160, 10, h - 28
    d0 = dt.date.fromisoformat(min(r["datum"] for r in rows)); d1 = dt.date.fromisoformat(max(r["datum"] for r in rows))
    lo, hi = math.log10(5000), math.log10(max(r["wert"] for r in rows) * 1.3)
    Y = lambda v: B - (math.log10(max(v, 5000)) - lo) / (hi - lo) * (B - Tp)
    X = lambda d: L + (d - d0).days / (d1 - d0).days * (Rr - L)
    out = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="Depotwert nach Steuern, logarithmisch">' % (W, h)]
    for t, lab in ((1e4, "10 Tsd. €"), (1e5, "100 Tsd. €"), (1e6, "1 Mio. €")):
        if Y(t) > Tp:
            out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#E3DDD0"/><text x="%d" y="%.1f" text-anchor="end" class="tk">%s</text>' % (L, Rr, Y(t), Y(t), L - 8, Y(t) + 4, lab))
    for y in range(d0.year + (5 - d0.year % 5) % 5, d1.year + 1, 5):
        out.append('<text x="%.1f" y="%d" text-anchor="middle" class="tk">%d</text>' % (X(dt.date(y, 1, 1)), h - 8, y))
    ends = []
    for v in vs:
        pts = [(X(dt.date.fromisoformat(r["datum"])), Y(r["wert"])) for r in rows if r["variante"] == v]
        out.append('<path d="M%s" fill="none" stroke="%s" stroke-width="%s"/>' % (" L".join("%.1f %.1f" % p for p in pts), COL[v], 2.4 if v == VS else 1.6))
        ends.append([pts[-1][1], v, m(asset, v, "nach")])
    ends.sort()
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 15)
    for y, v, val in ends:
        out.append('<text x="%d" y="%.1f" class="el" fill="%s">%s · %s</text>' % (Rr + 6, y + 4, COL[v] if v != V1 else "#5B6270", e(SHORT[v]), eur(val)))
    return "".join(out) + "</svg>"


def legend(vs):
    return '<div class="legend">' + "".join('<span><i style="background:%s"></i>%s</span>' % (COL[v], e(SHORT[v])) for v in vs) + "</div>"


def roll_chart(asset, h=260):
    rr = [r for r in T["roll"] if r["asset"] == asset]
    W = 720; L, Rr, Tp, B = 60, W - 20, 10, h - 28
    vs = (VA, VS)
    diffs = [r[v] - r[V1] for r in rr for v in vs]
    lo, hi = min(diffs + [-0.05]), max(diffs + [0.05])
    lo, hi = math.floor(lo * 20) / 20, math.ceil(hi * 20) / 20
    d0 = dt.date.fromisoformat(rr[0]["start"]); d1 = dt.date.fromisoformat(rr[-1]["start"])
    X = lambda d: L + (d - d0).days / (d1 - d0).days * (Rr - L)
    Y = lambda v: B - (v - lo) / (hi - lo) * (B - Tp)
    out = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="Vorsprung von 2x mit Filter gegenüber 1x Halten nach Steuern über 10 Jahre, nach Startdatum">' % (W, h)]
    out.append('<rect x="%d" y="%.1f" width="%d" height="%.1f" fill="#F6DADA" opacity="0.45"/>' % (L, Y(0), Rr - L, Y(lo) - Y(0)))
    t = lo
    while t <= hi + 1e-9:
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s"/><text x="%d" y="%.1f" text-anchor="end" class="tk">%s</text>'
                   % (L, Rr, Y(t), Y(t), "#14213D" if abs(t) < 1e-9 else "#E3DDD0", L - 6, Y(t) + 4, pp(t).replace(" Pp.", "") if t else "0"))
        t += 0.05
    for y in range(d0.year + 1, d1.year + 1, 3):
        out.append('<text x="%.1f" y="%d" text-anchor="middle" class="tk">%d</text>' % (X(dt.date(y, 1, 1)), h - 8, y))
    for v in vs:
        pts = [(X(dt.date.fromisoformat(r["start"])), Y(r[v] - r[V1])) for r in rr]
        out.append('<path d="M%s" fill="none" stroke="%s" stroke-width="2"/>' % (" L".join("%.1f %.1f" % p for p in pts), COL[v]))
    return "".join(out) + "</svg>"


def roll_stats(asset, v):
    rr = [r for r in T["roll"] if r["asset"] == asset]
    d = sorted(r[v] - r[V1] for r in rr)
    return dict(n=len(d), beat=sum(x > 0 for x in d) / len(d), med=d[len(d) // 2], worst=d[0], best=d[-1],
                first=rr[0]["start"], last=rr[-1]["start"])


def roll_table():
    out = ['<table><tr><th class="l">Index · Variante</th><th>Zeiträume</th><th>Besser als 1x Halten</th><th>Vorsprung typisch (Median)</th><th>Schlechtester Zeitraum</th><th>Bester Zeitraum</th></tr>']
    for a, an in (("SPY", "S&P 500"), ("QQQ", "Nasdaq 100")):
        for v in (VA, VS, V3):
            s = roll_stats(a, v)
            out.append('<tr%s><td class="l">%s · %s</td><td>%d</td><td>%s</td><td>%s</td><td class="b">%s</td><td class="g">%s</td></tr>' % (
                ' class="hl"' if v == VS else "", e(an), e(SHORT[v]), s["n"], pct(s["beat"], 0), pp(s["med"]), pp(s["worst"]), pp(s["best"])))
    return "".join(out) + "</table>"


def neg_starts(asset, v):
    rr = [r for r in T["roll"] if r["asset"] == asset]
    yrs = {}
    for r in rr:
        yrs.setdefault(int(r["start"][:4]), []).append(r[v] - r[V1])
    return [y for y, ds in sorted(yrs.items()) if st.mean(ds) < 0]


def oos_table():
    out = ['<table><tr><th class="l">Index · Variante</th><th>Zeitraum</th><th>Rendite p.a. vor Steuer</th><th>Rendite p.a. nach Steuer</th></tr>']
    for a, an in (("SPY", "S&P 500"), ("QQQ", "Nasdaq 100")):
        for r in [x for x in T["oos"] if x["asset"] == a]:
            fd = lambda s: s[8:10] + "." + s[5:7] + "." + s[:4]
            out.append('<tr%s><td class="l">%s · %s</td><td>%s – %s</td><td>%s</td><td>%s</td></tr>' % (
                ' class="hl"' if r["variante"] == VS else "", e(an), e(SHORT[r["variante"]]), fd(r["von"]), fd(r["bis"]), pct(r["cagr_vor"]), pct(r["cagr_nach"])))
    return "".join(out) + "</table>"


def allow_table():
    out = ['<table><tr><th class="l">Index</th><th>Startkapital</th><th>1x Halten</th><th>2x Aktienfonds</th><th>2x Swap-ETF</th><th>Vorsprung 2x Swap-ETF</th></tr>']
    for r in T["allow"]:
        out.append('<tr><td class="l">%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            "S&amp;P 500" if r["asset"] == "SPY" else "Nasdaq 100", eur(r["start"]), pct(r[V1]), pct(r[VA]), pct(r[VS]), pp(r[VS] - r[V1])))
    return "".join(out) + "</table>"


def mix_table():
    out = ['<table><tr><th class="l">Index · Depot</th><th>Rendite p.a. vor Steuer</th><th>Rendite p.a. nach Steuer</th><th>Endwert nach Steuer</th><th>Max. Einbruch nach Steuer</th></tr>']
    for a, an in (("SPY", "S&P 500"), ("QQQ", "Nasdaq 100")):
        out.append('<tr><td class="l">%s · 100 %% 1x Halten</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            an, pct(m(a, V1, "cagr_vor")), pct(m(a, V1, "cagr_nach")), eur(m(a, V1, "nach")), pct(m(a, V1, "mdd_nach"), 0)))
        for r in [x for x in T["mix"] if x["asset"] == a]:
            lab = "50/50 mit 2x Aktienfonds" if "Aktienfonds" in r["variante"] else "50/50 mit 2x Swap-ETF"
            out.append('<tr%s><td class="l">%s · %s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                ' class="hl"' if "Swap" in lab else "", an, lab, pct(r["cagr_vor"]), pct(r["cagr_nach"]), eur(r["nach"]), pct(r["mdd_nach"], 0)))
        out.append('<tr><td class="l">%s · 100 %% 2x Swap-ETF</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            an, pct(m(a, VS, "cagr_vor")), pct(m(a, VS, "cagr_nach")), eur(m(a, VS, "nach")), pct(m(a, VS, "mdd_nach"), 0)))
    return "".join(out) + "</table>"


S, Q = "SPY", "QQQ"
gap_vor = m(S, VS, "cagr_vor") - m(S, V1, "cagr_vor")
gap_s = m(S, VS, "cagr_nach") - m(S, V1, "cagr_nach")
gap_a = m(S, VA, "cagr_nach") - m(S, V1, "cagr_nach")
rs = roll_stats(S, VS)
neg = neg_starts(S, VS)
oos_s = {r["variante"]: r for r in T["oos"] if r["asset"] == S}
mixS = next(r for r in T["mix"] if r["asset"] == S and "Swap" in r["variante"])

doc = f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<title>Trendfilter mit Hebel nach Steuern</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400..700&family=Inter:wght@400;600&display=swap">
<style>{css}
table {{ font-size:8.5pt; }} th {{ font-size:7.5pt; }}
</style></head><body>

<p class="eyebrow">Backtest-Analyse nach deutscher Besteuerung · S&amp;P 500 1993–2026 · Nasdaq 100 1999–2026</p>
<h1>Trendfilter mit Hebel nach Steuern: Was wirklich übrig bleibt</h1>
<p class="lede">Die erste Auswertung hat Kosten, aber keine Steuern berücksichtigt. Weil die Strategie bei jedem Ausstieg Gewinne realisiert, zahlt sie in Deutschland laufend Steuern, während ein normaler ETF erst am Ende besteuert wird. Diese Auswertung rechnet beides mit der heutigen Abgeltungsteuer durch.</p>

<div class="box dark">
<p class="eyebrow" style="color:var(--accent)">Das Ergebnis nach Steuern · S&amp;P 500, Start 1993 mit 10.000 €</p>
<div class="big">
<div><div class="num a">{eur(m(S, VS, 'nach'))}</div><p>2x mit Filter (Swap-ETF) · {pct(m(S, VS, 'cagr_nach'))} pro Jahr nach Steuer<br>vor Steuer: {eur(m(S, VS, 'vor'))}</p></div>
<div><div class="num" style="font-size:22pt">{eur(m(S, V1, 'nach'))}</div><p>1x Kaufen &amp; Halten · {pct(m(S, V1, 'cagr_nach'))} pro Jahr nach Steuer<br>vor Steuer: {eur(m(S, V1, 'vor'))}</p></div>
</div></div>

<h2>Kurzfassung</h2>
<div class="grid">
<div class="card"><span class="pill warn">Vorsprung halbiert</span><h3>Steuern kosten die Strategie viel mehr</h3><p>Vor Steuer liegt 2x mit Filter beim S&amp;P 500 {pp(gap_vor)} pro Jahr vorne, nach Steuer noch {pp(gap_s)}. Der normale ETF verliert durch Steuern nur {pp(m(S, V1, 'cagr_nach') - m(S, V1, 'cagr_vor')).replace('−', '')} pro Jahr, die Strategie {pp(m(S, VS, 'cagr_nach') - m(S, VS, 'cagr_vor')).replace('−', '')}.</p></div>
<div class="card"><span class="pill ok">Hebel: Produktwahl</span><h3>Teilfreistellung lohnt sich</h3><p>Gilt der 2x-ETF als Aktienfonds (30 % des Gewinns steuerfrei), bleibt ein Vorsprung von {pp(gap_a)} statt {pp(gap_s)} pro Jahr. Bei Swap-ETFs und 3x-ETPs gibt es diese Freistellung nicht.</p></div>
<div class="card"><span class="pill no">Abhängig von Crashs</span><h3>Ohne großen Bärenmarkt verliert sie</h3><p>In {pct(rs['beat'], 0)} aller 10-Jahres-Zeiträume liegt 2x (Swap-ETF) nach Steuer vorne. Zeiträume, die {neg[0]}–{neg[-1]} beginnen und keinen großen Crash enthalten, enden fast alle hinter dem normalen ETF.</p></div>
</div>

<h2>1. Wie die Steuer berechnet wurde</h2>
<ul>
<li><b>Abgeltungsteuer und Soli:</b> 26,375 % auf realisierte Gewinne, ohne Kirchensteuer. Das heutige Recht wird auf den ganzen Zeitraum angewendet, auch auf Jahre, in denen andere Regeln galten.</li>
<li><b>Verkauf:</b> Bei jedem Ausstieg wird der Gewinn seit dem Kauf versteuert. Die Steuer geht vom Depot ab und fehlt beim nächsten Einstieg.</li>
<li><b>Verluste:</b> Verluste beim Verkauf kommen in den Verlusttopf und werden mit späteren Gewinnen und Zinsen verrechnet.</li>
<li><b>Teilfreistellung:</b> 30 % steuerfrei bei Aktienfonds (gilt für den normalen ETF und im Szenario „2x Aktienfonds“), auch auf Verluste. „2x Swap-ETF“ sowie 3x- und 4x-ETPs ohne Freistellung.</li>
<li><b>Vorabpauschale:</b> Für Fonds im Depot wird jedes Jahr eine Vorabpauschale versteuert (Basiszins × 0,7, höchstens der Jahresgewinn) und später beim Verkauf angerechnet. Basiszins ab 2018 amtlich, davor angenähert. ETPs zahlen keine Vorabpauschale.</li>
<li><b>Zinsen:</b> Zinsen auf das geparkte Geld werden jedes Jahr versteuert.</li>
<li><b>Ende:</b> Am Ende wird alles verkauft und versteuert, damit beide Varianten fair vergleichbar sind. Ohne Freibetrag gerechnet, Freibetrag siehe Abschnitt 6.</li>
<li><b>Vor Steuer wie im ersten Bericht:</b> Gebühren, Finanzierungskosten des Hebels, 0,1 % pro Wechsel und Dividenden sind eingerechnet. Beträge in Euro gerechnet, Wechselkurs nicht berücksichtigt.</li>
</ul>

<h2>2. S&amp;P 500: vor und nach Steuer</h2>
<figure><div class="legend"><span><i style="background:#D9D2C3"></i>vor Steuer</span><span><i style="background:#14213D"></i>nach Steuer (farbig)</span></div>{bars(S)}<figcaption>Rendite pro Jahr, S&amp;P 500, 1993–2026.</figcaption></figure>
{main_table(S)}
<p>Die Strategie verkauft 22-mal in 33 Jahren und zahlt dabei mehr als dreimal so viel Steuern wie der normale ETF. Mehr Hebel bringt auch nach Steuern noch mehr Endvermögen, aber die Einbrüche wachsen schneller: 3x verliert zwischenzeitlich {pct(m(S, V3, 'mdd_nach'), 0)}, 4x {pct(m(S, V4, 'mdd_nach'), 0)}.</p>
<figure>{legend((V1, VA, VS, V3))}{curve(S, (V1, VA, VS, V3))}<figcaption>Depotwert nach Steuern ab 10.000 €, logarithmische Skala, Monatsendwerte. Am letzten Punkt ist alles verkauft und versteuert.</figcaption></figure>

<h2>3. Nasdaq 100: vor und nach Steuer</h2>
<figure>{bars(Q)}<figcaption>Rendite pro Jahr, Nasdaq 100, 1999–2026.</figcaption></figure>
{main_table(Q)}
<p>Beim Nasdaq 100 bleibt der Vorsprung nach Steuern größer ({pp(m(Q, VS, 'cagr_nach') - m(Q, V1, 'cagr_nach'))} pro Jahr mit Swap-ETF), weil der normale ETF durch den Dotcom-Crash 83 % verloren hat. Die Einbrüche der Strategie bleiben aber sehr groß. 4x bringt nach Steuern weniger als 3x.</p>

<h2>4. Hängt es vom Startzeitpunkt ab? Alle 10-Jahres-Zeiträume</h2>
<p>Statt nur einen Zeitraum anzuschauen: Für jeden Monat als Startpunkt wird 10 Jahre lang investiert und am Ende alles versteuert. Die Linie zeigt, um wie viel Prozentpunkte pro Jahr 2x mit Filter nach Steuer besser (über 0) oder schlechter (unter 0, roter Bereich) war als der normale ETF.</p>
<figure>{legend((VA, VS))}{roll_chart(S)}<figcaption>S&amp;P 500. x-Achse: Startdatum des 10-Jahres-Zeitraums. Vorsprung pro Jahr nach Steuer, 2x mit Filter minus 1x Kaufen &amp; Halten.</figcaption></figure>
<p>Der Vorsprung entsteht fast nur in Zeiträumen mit einem großen, langsamen Bärenmarkt (2000–2002 oder 2008). Wer ab 2009 eingestiegen ist, hat einen langen Aufwärtsmarkt mit schnellen Crashs erwischt. Da hat die Strategie nach Steuern meist verloren.</p>
{roll_table()}
<figure>{legend((VA, VS))}{roll_chart(Q, 230)}<figcaption>Nasdaq 100, gleiche Darstellung.</figcaption></figure>

<h2>5. Die letzten Jahre nach Steuer</h2>
{oos_table()}
<p>Im jüngsten Abschnitt (S&amp;P 500 ab März 2020) lag 2x mit Filter schon vor Steuer hinter dem normalen ETF. Nach Steuer wird der Abstand größer: {pct(oos_s[VS]['cagr_nach'])} statt {pct(oos_s[V1]['cagr_nach'])} pro Jahr. Beim Nasdaq 100 lief es im selben Zeitraum gut.</p>

<h2>6. Freibetrag und Depotgröße</h2>
{allow_table()}
<p>Mit dem Sparer-Pauschbetrag von 1.000 € pro Jahr. Bei kleinen Depots fällt ein größerer Teil der Gewinne unter den Freibetrag, der Effekt ist aber klein, weil das Depot über die Jahre stark wächst. An der Grundaussage ändert er nichts.</p>

<h2>7. Als Beimischung: 50 % normaler ETF, 50 % Strategie</h2>
{mix_table()}
<p>Zwei getrennte Töpfe, ohne Umschichten. Die Mischung liegt nach Steuer zwischen beiden Varianten ({pct(mixS['cagr_nach'])} pro Jahr beim S&amp;P 500) und hat einen kleineren größten Einbruch ({pct(mixS['mdd_nach'], 0)}) als jede Variante allein, weil die beiden Teile zu unterschiedlichen Zeiten fallen.</p>

<h2>8. Bewertung</h2>
<div class="grid">
<div class="card"><span class="pill warn">Mit Vorbehalt</span><h3>2x mit Filter</h3><p>Nach Steuer im Durchschnitt besser als der normale ETF ({pp(gap_s)} bis {pp(gap_a)} pro Jahr beim S&amp;P 500), aber nur dank großer Bärenmärkte. In ruhigen Jahrzehnten hinten. Produkt mit Teilfreistellung wählen.</p></div>
<div class="card"><span class="pill ok">Vernünftiger Mittelweg</span><h3>Beimischung 50/50</h3><p>Etwas mehr Rendite als der normale ETF, kleinere Einbrüche als jede Variante allein, und der steuerlich günstige ETF-Teil wird nie verkauft.</p></div>
<div class="card"><span class="pill no">Nicht empfohlen</span><h3>3x und 4x</h3><p>Mehr Endvermögen im Rückblick, aber Einbrüche von {pct(m(S, V3, 'mdd_nach'), 0)} bis {pct(m(Q, V4, 'mdd_nach'), 0)}, keine Teilfreistellung und Emittentenrisiko der ETPs.</p></div>
</div>

<div class="box dark" style="margin-top:6mm">
<h3>Fazit</h3>
<p>Steuern halbieren den Vorsprung ungefähr. Die Strategie ist damit kein klarer Gewinner mehr, sondern eine Wette darauf, dass in den nächsten zehn Jahren ein großer, langsamer Bärenmarkt kommt, den der Filter umgehen kann. Wer das nicht weiß, und das weiß niemand, ist mit einem normalen ETF als Basis und höchstens einem Teil des Depots in der Strategie am besten aufgestellt.</p>
</div>
<p class="src" style="margin-top:5mm">Historischer Backtest mit vereinfachtem Steuermodell (heutiges deutsches Recht, ohne Kirchensteuer, Basiszins vor 2018 angenähert, ohne Wechselkurs). Keine Steuer- oder Anlageberatung. Für die eigene Situation bitte einen Steuerberater fragen. Stand der Daten: 11.12.2026.</p>
</body></html>"""
open("report/Trendfilter_Hebel_nach_Steuern.html", "w").write(doc)
print("ok", len(doc), neg)
