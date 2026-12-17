#!/usr/bin/env python3
"""BERICHT 3 – „Mein Ansatz und die Ideen eines Kollegen im Vergleich“ (DD-Stopp, Vol-Targeting).

Liest die Zahlen aus Schritt 5 (report/overlay.json) und schreibt report/Ansatz_vs_Kollege.html.
Daraus macht render_pdf.js das PDF in ../berichte/.

Aufbau dieser Datei:
  1. Zahlen laden, Namen, Kurznamen und Farben der Varianten, Helfer zum Formatieren (pct, num, eur)
  2. Tabellen und Diagramme (main_table, scatter = Rendite gegen Einbruch, curve, crisis_table, oos_table)
  3. Der Berichtstext als großer HTML-Block (die Variable doc, ein f-String)

Aufruf:  python3 bericht3_vergleich_kollege.py
"""
import json, math, datetime as dt, html

O = json.load(open("report/overlay.json"))
import os, sys
# Ordner gemeinsam/ einbinden: dort liegen das Aussehen (stil.css) und das PDF-Werkzeug
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "gemeinsam"))
import pfade
css = "\n" + open(pfade.STIL_CSS).read()
e = html.escape
B1, OURS, DDS, VT2, DAV, VT3 = ("1x Kaufen & Halten", "2x Filter (Basis)", "2x Filter + DD-Stopp", "Vol-Targeting + Filter",
                                "Vol-Targeting ohne Hebel (Idee des Kollegen)", "Vol-Targeting + Filter bis 3x")
VS = (B1, OURS, DDS, VT2, DAV, VT3)
NAME = {B1: "ETF kaufen & halten", OURS: "Mein Ansatz: 2x mit Trendfilter", DDS: "Mein Ansatz + Notausstieg (DD-Stopp)",
        VT2: "Mein Ansatz + Vol-Targeting (bis 2x)", DAV: "Idee des Kollegen: Vol-Targeting ohne Hebel", VT3: "Vol-Targeting mit Filter bis 3x"}
SHORT = {B1: "ETF halten", OURS: "Mein 2x", DDS: "2x + DD-Stopp", VT2: "2x + Vol-Target.", DAV: "Idee Kollege", VT3: "Vol-Target. bis 3x"}
WHO = {B1: "Vergleich", OURS: "ich", DDS: "Vorschlag Kollege", VT2: "Mischung", DAV: "Kollege", VT3: "Argument Kollege"}
COL = {B1: "#8A8F99", OURS: "#E07A2F", DDS: "#C9A227", VT2: "#2E7D4F", DAV: "#2F6690", VT3: "#B23A3A"}


def pct(v, d=1, sign=False):
    s = ("%." + str(d) + "f") % (abs(v) * 100)
    return ("−" if v < 0 else ("+" if sign and v > 0 else "")) + s.replace(".", ",") + " %"


def num(v, d=2):
    return ("%." + str(d) + "f") % v if v >= 0 else "−" + ("%." + str(d) + "f") % -v


def eur(v):
    return ("%.2f Mio. €" % (v / 1e6)).replace(".", ",") if v >= 1e6 else "{:,.0f} €".format(int(v + 0.5)).replace(",", ".")


def m(a, v, f):
    return next(r[f] for r in O["main"] if r["asset"] == a and r["variante"] == v)


def oos(a, v, part, f):
    return next(r[f] for r in O["oos"] if r["asset"] == a and r["variante"] == v and r["teil"] == part)


def cr(a, v, k):
    return next(r["rendite"] for r in O["crises"] if r["asset"] == a and r["variante"] == v and r["krise"] == k)


def num_c(x):
    return num(x).replace(".", ",")


def main_table(a):
    best_r = max(m(a, v, "cagr_nach") for v in VS); best_s = max(m(a, v, "sharpe") for v in VS); best_d = max(m(a, v, "mdd_nach") for v in VS)
    rows = []
    for v in VS:
        hl = ' class="hl"' if v == OURS else ""
        g = lambda f, b: ' class="g"' if abs(m(a, v, f) - b) < 1e-12 else ""
        rows.append('<tr%s><td class="l">%s</td><td class="l" style="color:var(--muted)">%s</td><td>%s</td><td%s>%s</td><td>%s</td><td%s>%s</td><td%s>%s</td><td>%s</td></tr>' % (
            hl, e(NAME[v]), WHO[v], pct(m(a, v, "cagr_vor")), g("cagr_nach", best_r), pct(m(a, v, "cagr_nach")), eur(m(a, v, "final_nach")),
            g("sharpe", best_s), num_c(m(a, v, "sharpe")), g("mdd_nach", best_d), pct(m(a, v, "mdd_nach"), 0), ("%.1f" % m(a, v, "trades_py")).replace(".", ",")))
    return ('<table><tr><th class="l">Variante</th><th class="l">Idee von</th><th>Rendite p.a. vor Steuer</th><th>Rendite p.a. nach Steuer</th>'
            '<th>Endwert nach Steuer</th><th>Sharpe</th><th>Größter Einbruch</th><th>Umschichtungen pro Jahr</th></tr>' + "".join(rows) + "</table>")


def scatter(a, h=330):
    """x = largest drawdown after tax (less negative = right), y = return p.a. after tax."""
    W = 720; L, R, T, B = 60, W - 20, 12, h - 34
    xs = [m(a, v, "mdd_nach") for v in VS]; ys = [m(a, v, "cagr_nach") for v in VS]
    x0, x1 = math.floor(min(xs) * 20) / 20, math.ceil(max(xs) * 20) / 20 + 0.05
    y0, y1 = math.floor(min(ys) * 100) / 100 - 0.005, math.ceil(max(ys) * 100) / 100 + 0.005
    X = lambda x: L + (x - x0) / (x1 - x0) * (R - L)
    Y = lambda y: B - (y - y0) / (y1 - y0) * (B - T)
    out = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="Rendite nach Steuer gegen größten Einbruch">' % (W, h)]
    t = x0
    while t <= x1 + 1e-9:
        out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#E3DDD0"/><text x="%.1f" y="%d" text-anchor="middle" class="tk">%s</text>' % (X(t), X(t), T, B, X(t), B + 15, pct(t, 0)))
        t += 0.05
    t = y0 + 0.005
    while t <= y1 + 1e-9:
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#E3DDD0"/><text x="%d" y="%.1f" text-anchor="end" class="tk">%s</text>' % (L, R, Y(t), Y(t), L - 6, Y(t) + 4, pct(t, 0)))
        t += 0.01
    bx = m(a, B1, "cagr_nach")
    out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#8A8F99" stroke-dasharray="4 3"/>' % (L, R, Y(bx), Y(bx)))
    out.append('<text x="%d" y="%.1f" class="tk" text-anchor="end">Rendite des ETF</text>' % (R - 4, Y(bx) - 5))
    out.append('<text x="%d" y="%d" class="tk" text-anchor="middle">größter Einbruch nach Steuer (weiter rechts = weniger Verlust)</text>' % ((L + R) / 2, h - 3))
    for v in VS:
        x, y = X(m(a, v, "mdd_nach")), Y(m(a, v, "cagr_nach"))
        out.append('<circle cx="%.1f" cy="%.1f" r="7" fill="%s"/>' % (x, y, COL[v]))
        anchor, dx = ("end", -11) if x > R - 140 else ("start", 11)
        dy = {DDS: -9, OURS: 13}.get(v, 0) if a == "SPY" else 0
        out.append('<text x="%.1f" y="%.1f" class="el" text-anchor="%s" fill="#14213D">%s · %s</text>' % (x + dx, y + 4 + dy, anchor, e(SHORT[v]), pct(m(a, v, "cagr_nach"))))
    return "".join(out) + "</svg>"


def curve(a, vs, h=300):
    rows = [r for r in O["curve"] if r["asset"] == a and r["variante"] in vs]
    W = 720; L, Rr, Tp, B = 78, W - 170, 10, h - 28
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
        out.append('<path d="M%s" fill="none" stroke="%s" stroke-width="%s"/>' % (" L".join("%.1f %.1f" % p for p in pts), COL[v], 2.4 if v in (OURS, DAV) else 1.6))
        ends.append([pts[-1][1], v])
    ends.sort()
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 15)
    for y, v in ends:
        out.append('<text x="%d" y="%.1f" class="el" fill="%s">%s · %s</text>' % (Rr + 6, y + 4, COL[v] if v != B1 else "#5B6270", e(SHORT[v]), eur(m(a, v, "final_nach"))))
    return "".join(out) + "</svg>"


def legend(vs):
    return '<div class="legend">' + "".join('<span><i style="background:%s"></i>%s</span>' % (COL[v], e(SHORT[v])) for v in vs) + "</div>"


def crisis_table(a):
    ks = [k for k in ("Dotcom-Crash", "Finanzkrise", "Corona-Crash", "Zinswende 2022") if any(r["krise"] == k and r["asset"] == a for r in O["crises"])]
    rows = []
    for v in VS:
        vals = [cr(a, v, k) for k in ks]
        rows.append('<tr%s><td class="l">%s</td>%s</tr>' % (' class="hl"' if v == OURS else "", e(NAME[v]),
                    "".join('<td%s>%s</td>' % (' class="g"' if x == max(cr(a, w, k) for w in VS) else "", pct(x, 0)) for x, k in zip(vals, ks))))
    return '<table><tr><th class="l">Variante</th>%s</tr>%s</table>' % ("".join("<th>%s</th>" % k for k in ks), "".join(rows))


def oos_table():
    rows = []
    for a, lab in (("SPY", "S&amp;P 500"), ("QQQ", "Nasdaq 100")):
        for v in (B1, OURS, DAV, VT2, VT3):
            rows.append('<tr%s><td class="l">%s</td><td class="l">%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                ' class="hl"' if v == OURS else "", lab, e(NAME[v]), pct(oos(a, v, "erste 80 %", "cagr_nach")), pct(oos(a, v, "letzte 20 %", "cagr_nach")),
                pct(oos(a, v, "erste 80 %", "mdd"), 0), pct(oos(a, v, "letzte 20 %", "mdd"), 0)))
    return ('<table><tr><th class="l">Index</th><th class="l">Variante</th><th>Rendite nach Steuer bis Feb. 2020</th><th>Rendite nach Steuer ab März 2020</th>'
            '<th>Größter Einbruch bis 2020</th><th>Größter Einbruch ab 2020</th></tr>' + "".join(rows) + "</table>")


S, Q = "SPY", "QQQ"
gap = m(S, OURS, "cagr_nach") - m(S, B1, "cagr_nach")

doc = f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<title>Mein Ansatz und die Ideen eines Kollegen im Vergleich</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400..700&family=Inter:wght@400;600&display=swap">
<style>{css}
table {{ font-size:8.5pt; }} th {{ font-size:7.5pt; }}
.vs td, .vs th {{ white-space:normal; text-align:left; vertical-align:top; }}
.vs td:first-child {{ font-weight:600; color:var(--ink); width:22%; }}
</style></head><body>

<p class="eyebrow">Gegenüberstellung · S&amp;P 500 1993–2026 · Nasdaq 100 1999–2026 · nach deutscher Steuer</p>
<h1>Mehr Rendite oder weniger Risiko? Mein Ansatz und die Ideen eines Kollegen im Vergleich</h1>
<p class="lede">Ein Kollege aus meiner Trading-Gruppe hat kritisiert, dass meine Strategie kaum ein besseres Verhältnis von Rendite zu Risiko hat als ein normaler ETF, und einen Filter gegen große Verluste vorgeschlagen. Sein eigenes Projekt steuert die Positionsgröße nach der Schwankung des Marktes. Dieses Dokument stellt beide Denkweisen nebeneinander und prüft sie mit denselben Daten, Kosten und Steuern.</p>

<div class="box dark">
<p class="eyebrow" style="color:var(--accent)">Das Ergebnis in einem Satz</p>
<p style="font-size:12pt;color:#F6F4EE">Beide haben recht, aber sie optimieren verschiedene Dinge: Der Ansatz des Kollegen macht die Fahrt ruhiger, meiner bringt mehr Geld. Was das Risiko senkt, kostet nach Steuern fast immer die Extra-Rendite.</p>
<div class="big">
<div><div class="num a">{pct(m(S, OURS, 'cagr_nach'))}</div><p>Mein Ansatz, Rendite pro Jahr nach Steuer<br>Sharpe {num_c(m(S, OURS, 'sharpe'))} · größter Einbruch {pct(m(S, OURS, 'mdd_nach'), 0)}</p></div>
<div><div class="num" style="font-size:22pt;color:#9CC3E4">{pct(m(S, DAV, 'cagr_nach'))}</div><p>Grundidee des Kollegen (vereinfacht)<br>Sharpe {num_c(m(S, DAV, 'sharpe'))} · größter Einbruch {pct(m(S, DAV, 'mdd_nach'), 0)}</p></div>
<div><div class="num" style="font-size:22pt">{pct(m(S, B1, 'cagr_nach'))}</div><p>ETF kaufen &amp; halten<br>Sharpe {num_c(m(S, B1, 'sharpe'))} · größter Einbruch {pct(m(S, B1, 'mdd_nach'), 0)}</p></div>
</div>
<p style="font-size:8.5pt">S&amp;P 500, 1993–2026, Start mit 10.000 €.</p>
</div>

<h2>1. Die beiden Ansätze auf einen Blick</h2>
<table class="vs">
<tr><th class="l"></th><th class="l">Mein Ansatz: Trendfilter mit Hebel</th><th class="l">Ansatz des Kollegen: Vol-Targeting nach Marktphasen</th></tr>
<tr><td>Ziel</td><td>Mehr Endvermögen als ein normaler ETF.</td><td>Gleichmäßigere Rendite, kleinere Einbrüche, bessere Rendite pro Risiko.</td></tr>
<tr><td>Grundregel</td><td>Liegt der Index am Monatsende über seiner 200-Tage-Linie, ist man voll in einem 2x-ETF. Sonst Cash.</td><td>Je stärker der Markt schwankt, desto kleiner die Position. Ein Modell erkennt drei Marktphasen (ruhig, neutral, Stress) und sagt die Schwankung voraus.</td></tr>
<tr><td>Hebel</td><td>Ja, 2x.</td><td>Nein, höchstens 100 % investiert.</td></tr>
<tr><td>Handel</td><td>Etwa 1-mal pro Jahr ein Wechsel.</td><td>Laufende Anpassung der Positionsgröße.</td></tr>
<tr><td>Steuern</td><td>Mit deutscher Abgeltungsteuer gerechnet.</td><td>Ohne Steuern gerechnet.</td></tr>
<tr><td>Getestet auf</td><td>S&amp;P 500 und Nasdaq 100, Tagesdaten seit 1993.</td><td>9 Kryptowährungen (stündlich) und über 1.000 US-Aktien (täglich).</td></tr>
<tr><td>Komplexität</td><td>Eine Regel, eine Kennzahl.</td><td>Machine Learning (Random Forest, Hidden Markov Model), viele Merkmale.</td></tr>
<tr><td>Stärke</td><td>Weicht langen Bärenmärkten aus, der Hebel holt in Aufwärtsphasen mehr heraus.</td><td>Deutlich ruhigerer Verlauf, beste Rendite pro Risiko.</td></tr>
<tr><td>Schwäche</td><td>Hohe Einbrüche bleiben, Sharpe kaum besser als beim ETF.</td><td>Ohne Hebel weniger Rendite als der ETF. Häufiges Umschichten kostet in Deutschland Steuern.</td></tr>
</table>

<h2>2. Die Kritik, einfach erklärt</h2>
<p>Die <b>Sharpe Ratio</b> misst, wie viel Rendite man pro Einheit Schwankung bekommt. Mein Ansatz liegt bei {num_c(m(S, OURS, 'sharpe'))}, der normale ETF bei {num_c(m(S, B1, 'sharpe'))}. Das ist praktisch gleich.</p>
<p>Ein Vergleich: Ich komme schneller ans Ziel, fahre aber auch riskanter. Pro Risiko fahre ich nicht besser, nur schneller. Die Mehrrendite kommt also vor allem vom Hebel, nicht davon, dass der Filter besonders klug wäre. Im schlimmsten Moment lag mein Depot trotzdem {pct(m(S, OURS, 'mdd_nach'), 0)} unter seinem Hoch.</p>
<p>Der Vorschlag des Kollegen: eine Bremse gegen große Verluste (DD-Filter, DD = Drawdown = Einbruch vom Hoch). Und sein eigenes Projekt zeigt eine zweite Bremse: die Position nach der Schwankung des Marktes steuern (Vol-Targeting).</p>

<h2>3. Was ich getestet habe</h2>
<p>Alle Varianten mit denselben Daten, Kosten (Gebühren, Hebelkosten, 0,1 % pro Umschichtung) und deutscher Steuer (26,375 %, Verlusttopf, Vorabpauschale). Die Regeln wurden vor dem Test festgelegt und nicht nachträglich optimiert.</p>
<ol class="steps">
<li><b>ETF kaufen &amp; halten:</b> der Vergleichsmaßstab.</li>
<li><b>Mein Ansatz:</b> 2x-ETF über der 200-Tage-Linie, sonst Cash. Prüfung nur am Monatsende.</li>
<li><b>Mein Ansatz + Notausstieg</b> (Vorschlag des Kollegen): zusätzlich sofort raus, wenn der Index 12 % unter seinem Hoch der letzten drei Monate liegt. Wieder rein erst am Monatsende.</li>
<li><b>Mein Ansatz + Vol-Targeting bis 2x:</b> bei Aufwärtstrend nicht immer voll 2x, sondern so viel, dass die Schwankung etwa 25 % pro Jahr beträgt. Ruhiger Markt: bis zu 2x. Wilder Markt: weniger. Wöchentlich angepasst.</li>
<li><b>Grundidee des Kollegen, vereinfacht:</b> normaler ETF ohne Hebel und ohne Trendfilter, Positionsgröße so, dass die Schwankung etwa 15 % pro Jahr beträgt, höchstens 100 %. <i>Das ist nicht sein Modell</i> (ohne Machine Learning und Marktphasen), sondern nur der Kern der Idee.</li>
<li><b>Vol-Targeting mit Filter bis 3x:</b> prüft das stärkste Argument des Kollegen: Wer eine bessere Sharpe hat, kann mehr Hebel nehmen und so bei gleichem Risiko mehr verdienen.</li>
</ol>

<h2>4. Ergebnisse S&amp;P 500</h2>
{main_table(S)}
<p class="src">Grün = bester Wert der Spalte. Sharpe vor Steuer, ohne Abzug des Zinses. Endwert ab 10.000 € im Januar 1993.</p>
<figure>{scatter(S)}<figcaption>Jeder Punkt ist eine Variante. Ideal wäre oben rechts: viel Rendite, wenig Einbruch. Über der gestrichelten Linie liegt die Variante nach Steuer vor dem ETF.</figcaption></figure>
<p><b>Was man sieht:</b> Es gibt keinen Punkt oben rechts. Die Grundidee des Kollegen hat die beste Sharpe ({num_c(m(S, DAV, 'sharpe'))}) und einen kleineren Einbruch als der ETF, verdient aber nach Steuer {pct(m(S, B1, 'cagr_nach') - m(S, DAV, 'cagr_nach')).replace(' %', ' Prozentpunkte')} pro Jahr weniger. Vol-Targeting bis 2x verkleinert den Einbruch meines Ansatzes deutlich ({pct(m(S, VT2, 'mdd_nach'), 0)} statt {pct(m(S, OURS, 'mdd_nach'), 0)}), landet aber bei der Rendite des ETF. Nur die Varianten mit vollem Hebel liegen deutlich über dem ETF.</p>
<figure>{legend((B1, OURS, VT2, DAV, VT3))}{curve(S, (B1, OURS, VT2, DAV, VT3))}<figcaption>Depotwert nach Steuern ab 10.000 €, logarithmische Skala. Am Ende ist alles verkauft und versteuert.</figcaption></figure>

<h2>5. Das stärkste Argument des Kollegen: mehr Hebel bei gleichem Risiko</h2>
<p>Die Idee ist richtig: Wenn eine Strategie pro Risiko besser ist, kann man sie stärker hebeln und bekommt bei gleichem Risiko mehr Rendite. Ich habe das mit bis zu 3x getestet.</p>
<div class="grid two">
<div class="card"><span class="pill ok">S&amp;P 500: teilweise bestätigt</span><h3>{pct(m(S, VT3, 'cagr_nach'))} statt {pct(m(S, OURS, 'cagr_nach'))} nach Steuer</h3><p>Bei fast gleichem größtem Einbruch ({pct(m(S, VT3, 'mdd_nach'), 0)} statt {pct(m(S, OURS, 'mdd_nach'), 0)}) bringt Vol-Targeting bis 3x etwa 1 Prozentpunkt mehr pro Jahr. Die Schwankung ist aber höher, die Sharpe sinkt auf {num_c(m(S, VT3, 'sharpe'))}.</p></div>
<div class="card"><span class="pill no">Nasdaq 100 und letzte Jahre: nicht bestätigt</span><h3>Nasdaq 100: {pct(m(Q, VT3, 'cagr_nach'))} statt {pct(m(Q, OURS, 'cagr_nach'))}</h3><p>Beim Nasdaq 100 schneidet die 3x-Variante schlechter ab als mein Ansatz. Beim S&amp;P 500 seit 2020 liegt sie nach Steuer nur bei {pct(oos(S, VT3, 'letzte 20 %', 'cagr_nach'))} pro Jahr, mit {pct(oos(S, VT3, 'letzte 20 %', 'mdd'), 0)} Einbruch.</p></div>
</div>
<p>Dazu kommt: 3x-Produkte sind ETPs mit Emittentenrisiko und ohne Teilfreistellung, und das wöchentliche Umschichten erzeugt rund {("%.0f" % m(S, VT3, 'trades_py'))} Umschichtungen pro Jahr statt einer.</p>

<h2>6. Wie sich die Varianten in Crashs verhalten (S&amp;P 500)</h2>
{crisis_table(S)}
<p class="src">Verlust vom Beginn bis zum Ende der Krise, vor Steuer. Grün = geringster Verlust.</p>
<p>Vol-Targeting mit Filter verliert in drei von vier Krisen am wenigsten. Die Grundidee des Kollegen schützt besser als der ETF, aber deutlich schlechter als die Varianten mit Trendfilter: Ohne Filter bleibt sie im Dotcom-Crash und in der Finanzkrise investiert, nur mit kleinerer Position. Dafür verliert sie 2022 am wenigsten. Bei der Zinswende 2022 war mein Ansatz schlechter als der ETF: Der Markt fiel langsam und hin und her, der Filter sprang mehrfach raus und rein.</p>

<h2>7. Nasdaq 100</h2>
{main_table(Q)}
<p>Beim Nasdaq 100 ist das Bild ähnlich. Mein Ansatz liegt nach Steuer klar vor dem ETF, aber mit {pct(m(Q, OURS, 'mdd_nach'), 0)} größtem Einbruch. Hier hilft der Vorschlag des Kollegen mit dem Notausstieg wirklich: mehr Rendite <i>und</i> kleinerer Einbruch. Das liegt aber fast nur am Dotcom-Crash 2000–2002 und gilt in den letzten Jahren nicht mehr. Die Grundidee des Kollegen hat wieder die beste Sharpe und die schwächste Rendite.</p>

<h2>8. Gilt das auch in den letzten Jahren?</h2>
<p>Ein wichtiger Test: Die ersten 80 % der Daten getrennt von den letzten 20 % (ab März 2020) auswerten. Funktioniert etwas nur in der fernen Vergangenheit, ist Vorsicht angebracht.</p>
{oos_table()}
<p>Beim S&amp;P 500 hat seit 2020 keine einzige Variante den ETF geschlagen. Mein Ansatz fällt auf {pct(oos(S, OURS, 'letzte 20 %', 'cagr_nach'))} pro Jahr, der ETF macht {pct(oos(S, B1, 'letzte 20 %', 'cagr_nach'))}. Beim Nasdaq 100 lief es dagegen für die Hebel-Varianten gut. Die Grundidee des Kollegen ist in beiden Abschnitten am stabilsten, aber immer unter dem ETF.</p>

<h2 class="pb">9. Bewertung</h2>
<div class="grid">
<div class="card"><span class="pill ok">Da hat der Kollege recht</span><h3>Risiko pro Rendite</h3><p>Mein Ansatz ist pro Risiko nicht besser als der ETF. Die Mehrrendite kommt vom Hebel. Vol-Targeting verbessert das Risiko deutlich und ist die robustere Idee.</p></div>
<div class="card"><span class="pill warn">Da punktet mein Ansatz</span><h3>Geld nach Steuern</h3><p>Wer am Ende mehr Euro haben will, kommt um Hebel nicht herum. Wenige Umschichtungen sparen in Deutschland Steuern. Die Grundidee des Kollegen liegt nach Steuer unter dem ETF.</p></div>
<div class="card"><span class="pill no">Für beide gilt</span><h3>Keine Gratis-Rendite</h3><p>Keine Variante bringt gleichzeitig mehr Rendite und weniger Risiko, verlässlich über alle Zeiträume. Seit 2020 schlägt beim S&amp;P 500 keine den ETF.</p></div>
</div>

<h2>10. Offene Fragen für die Diskussion</h2>
<ul>
<li>Was ist das Ziel: weniger Schwankung oder mehr Endvermögen? Davon hängt ab, welcher Ansatz „besser“ ist.</li>
<li>Wie sieht das vollständige Modell des Kollegen (mit Marktphasen und Machine Learning) auf S&amp;P 500 und Nasdaq 100 aus, nach Kosten und deutschen Steuern? Das habe ich noch nicht nachgerechnet.</li>
<li>Würde er sein Modell mit Hebel kombinieren, um die bessere Sharpe in Rendite umzuwandeln?</li>
<li>Wie stark ist sein Vorteil, wenn man bedenkt, dass sich die über 1.000 Aktien größtenteils gemeinsam bewegen und keine unabhängigen Tests sind?</li>
<li>Was macht man mit einem langsamen Seitwärts-Crash wie 2022, bei dem beide Bremsen wenig helfen?</li>
</ul>

<div class="box dark" style="margin-top:6mm">
<h3>Fazit</h3>
<p>Die Kritik des Kollegen trifft zu: Mein Ansatz ist eine gehebelte Wette, keine klügere. Seine Lösung macht das Risiko kleiner, nimmt aber nach Steuern die Mehrrendite weg. Wer ruhig schlafen will, ist mit Vol-Targeting besser bedient. Wer mehr Endvermögen will, muss den Hebel und die großen Einbrüche aushalten. Ein vernünftiger Mittelweg bleibt, nur einen Teil des Depots in eine Hebel-Strategie zu stecken und den Rest im normalen ETF zu lassen.</p>
</div>
<p class="src" style="margin-top:5mm">Historischer Backtest mit synthetischen Hebel-ETFs (täglich neu gehebelt, Gebühr 0,90 % bei 2x und 0,95 % bei 3x, Finanzierung zum Geldmarktzins + 0,4 %), Cash zum Geldmarktzins, Signale am Schlusskurs und Handel am nächsten Schlusskurs. Vereinfachtes deutsches Steuermodell nach heutigem Recht, ohne Kirchensteuer und Freibetrag, Hebel-ETFs ohne Teilfreistellung, normaler ETF mit 30 % Teilfreistellung. Das Modell des Kollegen selbst wurde nicht ausgeführt, nur seine Grundidee vereinfacht nachgebaut. Keine Anlage- oder Steuerberatung. Stand der Daten: 11.12.2026.</p>
</body></html>"""
open("report/Ansatz_vs_Kollege.html", "w").write(doc)
print("ok", len(doc))
