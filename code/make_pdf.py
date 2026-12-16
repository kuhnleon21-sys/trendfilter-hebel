#!/usr/bin/env python3
"""Builds the readable PDF report (German) from report/*.json."""
import json, math, datetime as dt, html

R = {k: json.load(open("report/%s.json" % k))["rows"] for k in ("kpi", "mc", "equity", "years", "crises", "oos", "sens")}
SER = [("1x Kaufen & Halten", "#8A8F99"), ("2x mit Filter", "#E07A2F"), ("3x mit Filter", "#2F6690"), ("4x mit Filter", "#6B4E9B")]
COL = dict(SER)


def k(asset, var, f):
    return next(r[f] for r in R["kpi"] if r["asset"] == asset and r["variante"] == var)


def mc(asset, var, f):
    return next(r[f] for r in R["mc"] if r["asset"] == asset and r["variante"] == var)


def pct(v, d=1):
    s = ("%." + str(d) + "f") % (abs(v) * 100)
    return ("−" if v < 0 else "") + s.replace(".", ",") + " %"


def usd(v):
    return ("%.2f Mio. $" % (v / 1e6)).replace(".", ",") if v >= 1e6 else "{:,.0f} $".format(int(v + 0.5)).replace(",", ".")


e = html.escape


def line_chart(asset, field, h, log, ticks, tickfmt, aria):
    rows = [r for r in R["equity"] if r["asset"] == asset]
    W, H = 720, h
    L, Rr, T, B = 78, W - 150, 10, H - 28
    d0 = dt.date.fromisoformat(min(r["datum"] for r in rows)); d1 = dt.date.fromisoformat(max(r["datum"] for r in rows))
    vals = [r[field] for r in rows]
    if log:
        lo, hi = math.log10(5000), math.log10(max(vals) * 1.3)
        Y = lambda v: B - (math.log10(max(v, 5000)) - lo) / (hi - lo) * (B - T)
    else:
        lo, hi = min(vals), 0
        Y = lambda v: B - (v - lo) / (hi - lo) * (B - T)
    X = lambda d: L + (d - d0).days / (d1 - d0).days * (Rr - L)
    out = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="%s">' % (W, H, e(aria))]
    for t in ticks:
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#E3DDD0"/>' % (L, Rr, Y(t), Y(t)))
        out.append('<text x="%d" y="%.1f" text-anchor="end" class="tk">%s</text>' % (L - 8, Y(t) + 4, tickfmt(t)))
    for y in range(d0.year + (5 - d0.year % 5) % 5, d1.year + 1, 5):
        x = X(dt.date(y, 1, 1))
        out.append('<text x="%.1f" y="%d" text-anchor="middle" class="tk">%d</text>' % (x, H - 8, y))
    out.append('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="#9AA1AD"/>' % (L, Rr, B if log else Y(0), B if log else Y(0)))
    ends = []
    for name, col in SER:
        pts = [(X(dt.date.fromisoformat(r["datum"])), Y(r[field])) for r in rows if r["variante"] == name]
        out.append('<path d="M%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>'
                   % (" L".join("%.1f %.1f" % p for p in pts), col, 2.6 if name.startswith("2x") else 1.6))
        last = [r for r in rows if r["variante"] == name][-1]
        ends.append([pts[-1][1], col, name, last])
    if log:
        ends.sort(key=lambda x: x[0])
        for i in range(1, len(ends)):
            ends[i][0] = max(ends[i][0], ends[i - 1][0] + 15)
        for y, col, name, last in ends:
            out.append('<text x="%d" y="%.1f" class="el" fill="%s">%s · %s</text>' % (Rr + 6, y + 4, col if col != "#8A8F99" else "#5B6270", e(name.split(" ")[0]), usd(last["wert"])))
    out.append("</svg>")
    return "".join(out)


def legend():
    return '<div class="legend">' + "".join('<span><i style="background:%s"></i>%s</span>' % (c, e(n)) for n, c in SER) + "</div>"


def kpi_table(asset):
    rows = []
    for v in ["1x Kaufen & Halten", "1x mit Filter", "2x mit Filter", "3x mit Filter", "4x mit Filter"]:
        g = lambda f: k(asset, v, f)
        rows.append('<tr%s><td class="l">%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            ' class="hl"' if v == "2x mit Filter" else "", e(v), pct(g("cagr")), pct(g("mdd"), 0), ("%.2f" % g("sharpe")).replace(".", ","),
            ("%.2f" % g("calmar")).replace(".", ","), pct(g("worst_year"), 0), ("%.1f J." % g("uw_years")).replace(".", ","), usd(g("final"))))
    return ('<table><tr><th class="l">Variante</th><th>Rendite p.a.</th><th>Max. Einbruch</th><th>Sharpe</th><th>Calmar</th>'
            '<th>Schlechtestes Jahr</th><th>Längste Durststrecke</th><th>Endwert</th></tr>' + "".join(rows) + "</table>")


def filter_table(asset):
    rows = []
    for L in (2, 3, 4):
        a, b = "%dx ohne Filter" % L, "%dx mit Filter" % L
        rows.append('<tr><td class="l">%dx</td><td>%s</td><td class="b">%s</td><td>%s</td><td>%s</td></tr>' % (
            L, pct(k(asset, a, "cagr")), pct(k(asset, a, "mdd"), 0), pct(k(asset, b, "cagr")), pct(k(asset, b, "mdd"), 0)))
    return ('<table><tr><th class="l">Hebel</th><th>Rendite p.a. ohne Filter</th><th>Max. Einbruch ohne Filter</th>'
            '<th>Rendite p.a. mit Filter</th><th>Max. Einbruch mit Filter</th></tr>' + "".join(rows) + "</table>")


def crisis_table(asset):
    rows = [r for r in R["crises"] if r["asset"] == asset]
    out = ['<table><tr><th class="l">Krise (Hoch bis Tief)</th>' + "".join("<th>%s</th>" % e(n.replace(" mit Filter", " Filter").replace(" Kaufen & Halten", " Halten")) for n, _ in SER) + "</tr>"]
    for kr in dict.fromkeys(r["krise"] for r in rows):
        cells = []
        base = next(r["rendite"] for r in rows if r["krise"] == kr and r["variante"] == SER[0][0])
        for n, _ in SER:
            v = next(r["rendite"] for r in rows if r["krise"] == kr and r["variante"] == n)
            cls = "" if n == SER[0][0] else (' class="g"' if v > base else ' class="b"')
            cells.append("<td%s>%s</td>" % (cls, pct(v, 0)))
        out.append('<tr><td class="l">%s</td>%s</tr>' % (e(kr), "".join(cells)))
    return "".join(out) + "</table>"


def year_heat(asset):
    rows = [r for r in R["years"] if r["asset"] == asset]
    years = sorted({r["jahr"] for r in rows})
    out = ['<table class="heat"><tr><th class="l">Jahr</th>' + "".join("<th>%s</th>" % e(n.split(" ")[0]) for n, _ in SER) + "</tr>"]
    for y in years:
        tds = []
        for n, _ in SER:
            v = next(r["rendite"] for r in rows if r["jahr"] == y and r["variante"] == n)
            a = min(0.6, abs(v) * 0.7)
            bg = "rgba(46,125,79,%.2f)" % a if v >= 0 else "rgba(178,58,58,%.2f)" % a
            tds.append('<td style="background:%s">%s</td>' % (bg, ("+" if v > 0 else "") + pct(v, 0)))
        part = any(r["teiljahr"] for r in rows if r["jahr"] == y)
        out.append('<tr><td class="l">%d%s</td>%s</tr>' % (y, "*" if part else "", "".join(tds)))
    return "".join(out) + "</table>"


def mc_table(asset):
    out = ['<table><tr><th class="l">Variante</th><th>Rendite p.a. typisch</th><th>Rendite p.a. schlechteste 5 %</th>'
           '<th>Im Minus nach 5 J.</th><th>Einbruch 75. Perz.</th><th>Einbruch 95. Perz.</th></tr>']
    for n, _ in SER:
        p = mc(asset, n, "p_loss5")
        cls = "g" if p <= 0.05 else ("" if p <= 0.10 else "b")
        out.append('<tr%s><td class="l">%s</td><td>%s</td><td>%s</td><td class="%s">%s</td><td>%s</td><td>%s</td></tr>' % (
            ' class="hl"' if n.startswith("2x") else "", e(n), pct(mc(asset, n, "cagr10_p50")), pct(mc(asset, n, "cagr10_p5")),
            cls, pct(p), pct(mc(asset, n, "dd75"), 0), pct(mc(asset, n, "dd95"), 0)))
    return "".join(out) + "</table>"


def oos(asset, var, part, f):
    return next(r[f] for r in R["oos"] if r["asset"] == asset and r["variante"] == var and r["zeitraum"].startswith(part))


def sens(asset, test, par, L, f):
    return next(r[f] for r in R["sens"] if r["asset"] == asset and r["test"] == test and r["parameter"].startswith(par) and r["hebel"] == L)


fmt_usd_tick = lambda v: ("%g Mio. $" % (v / 1e6)).replace(".", ",") if v >= 1e6 else "%g Tsd. $" % (v / 1e3)
eq_spy = line_chart("SPY", "wert", 340, True, [1e4, 1e5, 1e6], fmt_usd_tick, "Depotwert S&P 500, logarithmisch")
dd_spy = line_chart("SPY", "drawdown", 220, False, [0, -0.25, -0.5, -0.75], lambda v: pct(v, 0) if v else "0 %", "Abstand zum Höchststand S&P 500")
eq_qqq = line_chart("QQQ", "wert", 300, True, [1e4, 1e5, 1e6], fmt_usd_tick, "Depotwert Nasdaq 100, logarithmisch")

S, Q = "SPY", "QQQ"
doc = f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<title>Trendfilter mit Hebel: Analyse 2x, 3x, 4x</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400..700&family=Inter:wght@400;600&display=swap">
<style>
@page {{ size: A4; margin: 16mm 15mm 18mm; }}
:root {{ --ink:#14213D; --body:#3F4757; --muted:#6B7384; --line:#DDD6C8; --paper:#F6F4EE; --accent:#E07A2F; --acc-t:#A84E0F; --good:#2E7D4F; --bad:#B23A3A; }}
body {{ font-family:Inter, Arial, sans-serif; color:var(--ink); font-size:10.5pt; line-height:1.5; margin:0; }}
h1, h2, h3, .num {{ font-family:'Space Grotesk', Arial, sans-serif; }}
h1 {{ font-size:28pt; line-height:1.1; margin:4mm 0 3mm; }}
h2 {{ font-size:16pt; margin:9mm 0 2mm; break-after:avoid; }}
h3 {{ font-size:12pt; margin:0 0 1.5mm; break-after:avoid; }}
p {{ margin:0 0 2.5mm; color:var(--body); }}
.eyebrow {{ font-size:8.5pt; font-weight:600; letter-spacing:.12em; text-transform:uppercase; color:var(--acc-t); margin:0; }}
.lede {{ font-size:12pt; color:var(--body); }}
.box {{ background:var(--paper); border-radius:6px; padding:5mm 6mm; margin:4mm 0; break-inside:avoid; }}
.box.dark {{ background:var(--ink); }} .box.dark p {{ color:#C9D3E0; }} .box.dark h3 {{ color:#F6F4EE; }}
.grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:4mm; margin:3mm 0; }}
.grid.two {{ grid-template-columns:repeat(2,1fr); }}
.card {{ border:1px solid var(--line); border-radius:6px; padding:4mm; break-inside:avoid; }}
.card.hi {{ border:2px solid var(--accent); background:#FFF6EE; }}
.card p {{ font-size:9.5pt; margin-bottom:1.5mm; }}
.pill {{ display:inline-block; font-size:8pt; font-weight:600; padding:1px 8px; border-radius:99px; margin-bottom:2mm; }}
.ok {{ background:#DCEFE3; color:#1E5C38; }} .warn {{ background:#FBE6D2; color:#8A3F0B; }} .no {{ background:#F6DADA; color:#8E2626; }}
.num {{ font-size:22pt; font-weight:600; line-height:1.1; margin:1mm 0; color:var(--ink); }}
.num.a {{ color:var(--acc-t); }}
.big {{ display:flex; gap:10mm; align-items:flex-end; margin:3mm 0; }}
.big .num {{ font-size:30pt; }} .dark .num {{ color:#F6F4EE; }} .dark .num.a {{ color:var(--accent); }}
ol.steps {{ margin:2mm 0; padding-left:6mm; }} ol.steps li {{ margin-bottom:1.5mm; color:var(--body); }}
ul {{ margin:1mm 0 3mm; padding-left:5mm; }} li {{ color:var(--body); margin-bottom:1mm; }}
table {{ width:100%; border-collapse:collapse; font-size:9pt; font-variant-numeric:tabular-nums; margin:2mm 0 3mm; break-inside:avoid; }}
th {{ font-weight:600; color:var(--muted); font-size:8pt; text-align:right; padding:4px 6px; border-bottom:1.5px solid var(--ink); vertical-align:bottom; }}
td {{ white-space:nowrap; text-align:right; padding:4px 6px; border-bottom:1px solid var(--line); }}
.l {{ text-align:left; }} tr.hl td {{ background:#FBE6D2; font-weight:600; }}
td.g {{ color:var(--good); }} td.b {{ color:var(--bad); }}
table.heat {{ width:60%; }} table.heat td {{ padding:2px 6px; font-size:8.5pt; border-bottom:1px solid #fff; }}
figure {{ margin:3mm 0 4mm; break-inside:avoid; }} h2 + p, h2 + figure, h2 + table, h2 + .grid {{ break-before:avoid; }}
figcaption {{ font-size:8.5pt; color:var(--muted); }}
svg .tk {{ font-size:10px; fill:#6B7384; font-family:Inter, Arial, sans-serif; }}
svg .el {{ font-size:10.5px; font-weight:600; font-family:Inter, Arial, sans-serif; }}
.legend {{ display:flex; gap:5mm; font-size:8.5pt; color:var(--muted); margin:1mm 0; }}
.legend i {{ display:inline-block; width:9px; height:9px; border-radius:2px; margin-right:4px; }}
.src {{ font-size:8.5pt; color:var(--muted); }}
.pb {{ break-before:page; }}
.cols {{ columns:2; column-gap:6mm; }}
</style></head><body>

<p class="eyebrow">Backtest-Analyse · S&amp;P 500 1993–2026 · Nasdaq 100 1999–2026</p>
<h1>Trendfilter mit Hebel: Eine einfache Monatsregel gegen Kaufen&nbsp;&amp;&nbsp;Halten</h1>
<p class="lede">Gesucht war eine Strategie, die mehr bringt als einfach einen Index-ETF zu kaufen. Das Ergebnis: Ein 2x-gehebelter ETF, der nur gehalten wird, solange der Markt über seinem 200-Tage-Durchschnitt liegt, hat den S&amp;P 500 über 33 Jahre deutlich geschlagen, bei sogar etwas kleineren Einbrüchen. Mehr Hebel bringt mehr Rendite, aber unverhältnismäßig mehr Risiko.</p>

<div class="box dark">
<p class="eyebrow" style="color:var(--accent)">Das Ergebnis in einem Bild · S&amp;P 500, Start 1993 mit 10.000 $</p>
<div class="big">
<div><div class="num a">{usd(k(S,'2x mit Filter','final'))}</div><p>2x mit Trendfilter · {pct(k(S,'2x mit Filter','cagr'))} pro Jahr · größter Einbruch {pct(k(S,'2x mit Filter','mdd'),0)}</p></div>
<div><div class="num" style="font-size:22pt">{usd(k(S,'1x Kaufen & Halten','final'))}</div><p>1x Kaufen &amp; Halten · {pct(k(S,'1x Kaufen & Halten','cagr'))} pro Jahr · größter Einbruch {pct(k(S,'1x Kaufen & Halten','mdd'),0)}</p></div>
</div></div>

<h2>Kurzfassung</h2>
<div class="grid">
<div class="card hi"><span class="pill ok">Empfehlung</span><h3>2x mit Filter</h3><div class="num a">{pct(k(S,'2x mit Filter','cagr'))}</div><p>pro Jahr auf den S&amp;P 500, größter Einbruch {pct(k(S,'2x mit Filter','mdd'),0)}. Bestes Verhältnis von Rendite zu Risiko.</p></div>
<div class="card"><span class="pill warn">Nur kleiner Teil</span><h3>3x mit Filter</h3><div class="num">{pct(k(S,'3x mit Filter','cagr'))}</div><p>pro Jahr, aber Einbrüche bis {pct(k(S,'3x mit Filter','mdd'),0)} (Nasdaq 100: {pct(k(Q,'3x mit Filter','mdd'),0)}).</p></div>
<div class="card"><span class="pill no">Nicht empfohlen</span><h3>4x mit Filter</h3><div class="num">{pct(k(S,'4x mit Filter','cagr'))}</div><p>pro Jahr, aber Einbrüche bis {pct(k(S,'4x mit Filter','mdd'),0)} (Nasdaq 100: {pct(k(Q,'4x mit Filter','mdd'),0)}).</p></div>
</div>

<h2>1. Ausgangsfrage: Was vorher nicht funktioniert hat</h2>
<div class="grid">
<div class="card"><span class="pill no">Verworfen</span><h3>Opening Range Breakout</h3><p>Day-Trading auf den Ausbruch aus der ersten Handelsviertelstunde. Backtest über 60 Tage: −15 %.</p></div>
<div class="card"><span class="pill no">Verworfen</span><h3>VWAP-Strategie</h3><p>Intraday-Strategie aus einer Studie zum Nasdaq 100. Mit realistischen Handelskosten bleibt kein Gewinn übrig.</p></div>
<div class="card"><span class="pill warn">Baustein</span><h3>Trendfilter allein</h3><p>Halbiert die großen Einbrüche ({pct(k(S,'1x mit Filter','mdd'),0)} statt {pct(k(S,'1x Kaufen & Halten','mdd'),0)}), bringt aber nicht mehr Rendite ({pct(k(S,'1x mit Filter','cagr'))} statt {pct(k(S,'1x Kaufen & Halten','cagr'))}).</p></div>
</div>

<h2>2. Die Idee: Hebel und Filter ergänzen sich</h2>
<div class="grid two">
<div class="card"><h3>Hebel</h3><p>Ein 2x-ETF macht jeden Tag die doppelte Bewegung des Index. In Aufwärtsphasen wächst das Geld viel schneller. <b>Problem:</b> In langen, schwankenden Abwärtsphasen bricht er fast vollständig ein, weil er täglich neu gehebelt wird.</p></div>
<div class="card"><h3>Trendfilter</h3><p>Investiert nur, wenn der Markt über seinem 200-Tage-Durchschnitt liegt. Allein bringt er kaum mehr Rendite. <b>Aber:</b> Er hält einen genau aus den langen Abwärtsphasen heraus, die den Hebel zerstören würden.</p></div>
</div>

<h2>3. Die Regel</h2>
<div class="box">
<ol class="steps">
<li>Am <b>letzten Handelstag des Monats</b> prüfen: Liegt der Schlusskurs des Index über dem Durchschnitt der letzten 200 Schlusskurse?</li>
<li><b>Ja:</b> am nächsten Handelstag den 2x-ETF kaufen oder weiter halten.</li>
<li><b>Nein:</b> verkaufen und das Geld verzinst parken (Tagesgeld/Geldmarkt), bis die Antwort wieder „Ja“ lautet.</li>
</ol>
<p style="margin:0">Im Schnitt {('%.1f' % k(S,'2x mit Filter','trades_py')).replace('.',',')} Wechsel pro Jahr beim S&amp;P 500. Investiert ist man rund {pct(k(S,'2x mit Filter','invested'),0)} der Zeit.</p>
</div>

<h2>4. So wurde getestet</h2>
<ul>
<li><b>Daten:</b> Tageskurse inklusive Dividenden von SPY (S&amp;P 500, ab 29.01.1993) und QQQ (Nasdaq 100, ab 10.03.1999) bis 11.12.2026. Geldmarktzins aus der 13-Wochen-US-Staatsanleihe.</li>
<li><b>Hebel-ETFs nachgebaut:</b> tägliche Neugewichtung, Gebühren von 0,9–1,0 % pro Jahr und Finanzierungskosten des Hebels (Geldmarktzins + 0,4 % pro Jahr). Echte 2x- und 3x-ETFs gibt es erst seit 2006 bzw. 2009.</li>
<li><b>Kein Blick in die Zukunft:</b> Signal am Monatsende, gehandelt erst zum Schlusskurs des nächsten Tages. 0,1 % Kosten pro Wechsel.</li>
<li><b>Prüfung nach dem Protokoll aus dem Kurs:</b> 80/20-Aufteilung der Daten, andere Einstellungen und 10.000 Monte-Carlo-Simulationen. Alle Regeln wurden vor dem Test festgelegt.</li>
</ul>

<h2>5. Ergebnis: S&amp;P 500</h2>
<figure>{legend()}{eq_spy}<figcaption>Depotwert ab 10.000 $, logarithmische Skala (jeder gleiche Abstand ist eine gleiche prozentuale Veränderung). Monatsendwerte.</figcaption></figure>
<p>Der Vorsprung entsteht in den Krisen: 2000–2002 und 2008 steht die Filter-Strategie weitgehend im Geldmarkt, während der normale ETF rund die Hälfte verliert. Danach startet der Hebel von einem höheren Niveau.</p>
<figure>{dd_spy}<figcaption>Abstand zum letzten Höchststand. Je tiefer und länger, desto schwerer ist es durchzuhalten.</figcaption></figure>
{kpi_table(S)}
<p class="src">Sharpe und Calmar: Rendite pro Risiko (höher ist besser). Längste Durststrecke: längste Zeit vom Höchststand bis zum nächsten neuen Höchststand.</p>

<h2>6. Ergebnis: Nasdaq 100</h2>
<figure>{legend()}{eq_qqq}<figcaption>Depotwert ab 10.000 $ seit 1999, logarithmisch. Der Start kurz vor dem Dotcom-Crash ist für den Nasdaq 100 besonders ungünstig.</figcaption></figure>
{kpi_table(Q)}
<p>Beim Nasdaq 100 ist die Rendite mit 2x höher ({pct(k(Q,'2x mit Filter','cagr'))} statt {pct(k(Q,'1x Kaufen & Halten','cagr'))}), aber die Schwankungen sind so groß, dass 4x weniger bringt als 3x. Der Hebel wird hier von der Schwankung aufgefressen.</p>

<h2>7. Warum der Filter entscheidend ist</h2>
{filter_table(S)}
<p>S&amp;P 500. Ohne Filter bringt mehr Hebel kaum mehr Rendite, aber fast einen Totalverlust. Beispiel für den Schwankungsverlust: Fällt ein 2x-ETF an einem Tag um 20 % und steigt am nächsten um 20 %, steht er bei 96 %, nicht bei 100 %. Mit Filter steigt die Rendite mit jedem Hebel, und die Einbrüche halbieren sich.</p>
<p>Täglich statt monatlich zu prüfen hilft nicht: Das erzeugt rund fünfmal so viele Wechsel und bringt mit 2x nur {pct(k(S,'2x Filter täglich','cagr'))} statt {pct(k(S,'2x mit Filter','cagr'))} pro Jahr.</p>

<h2>8. Verhalten in Krisen</h2>
{crisis_table(S)}
<p>S&amp;P 500, Rendite vom Hoch bis zum Tief des Index. Grün = besser als Kaufen &amp; Halten, Rot = schlechter. Lange Bärenmärkte (2000–2002, 2008) umgeht der Filter gut. Schnelle Einbrüche (Corona 2020: fünf Wochen) und ein Markt, der um den Durchschnitt pendelt (2022), treffen den Hebel voll.</p>

<h2>9. Robustheit: War das nur Glück?</h2>
<div class="grid">
<div class="card"><span class="pill warn">Gemischt</span><h3>Unbekannte Daten (80/20)</h3><p>Letzte 20 % der Historie, getrennt getestet.</p><p>S&amp;P 500 {oos(S,'2x mit Filter','Out','von')[:4]}–2026: <b>{pct(oos(S,'2x mit Filter','Out','cagr'))}</b> statt {pct(oos(S,'1x Kaufen & Halten','Out','cagr'))} beim Kaufen.</p><p>Nasdaq 100 {oos(Q,'2x mit Filter','Out','von')[:4]}–2026: <b>{pct(oos(Q,'2x mit Filter','Out','cagr'))}</b> statt {pct(oos(Q,'1x Kaufen & Halten','Out','cagr'))}.</p></div>
<div class="card"><span class="pill ok">Stabil</span><h3>Andere Einstellungen</h3><p>150 oder 250 statt 200 Tage (2x, S&amp;P 500): {pct(sens(S,'SMA-Länge','150',2,'cagr'))} bzw. {pct(sens(S,'SMA-Länge','250',2,'cagr'))} pro Jahr.</p><p>Hebel-Finanzierung 2 % statt 0,4 % über dem Geldmarkt: immer noch {pct(sens(S,'Finanzierung','T-Bill + 2.0',2,'cagr'))}.</p></div>
<div class="card"><span class="pill ok">Bestanden (S&amp;P 500)</span><h3>Monte-Carlo</h3><p>10.000 neu gemischte 10-Jahres-Verläufe aus 6-Monats-Blöcken.</p><p>Nach 5 Jahren im Minus: <b>{pct(mc(S,'2x mit Filter','p_loss5'))}</b>. Grenze laut Kurs: 5–10 %. Nasdaq 100: {pct(mc(Q,'2x mit Filter','p_loss5'))}, durchgefallen.</p></div>
</div>
<h3 style="margin-top:4mm">Monte-Carlo im Detail · S&amp;P 500</h3>
{mc_table(S)}
<h3>Monte-Carlo im Detail · Nasdaq 100</h3>
{mc_table(Q)}
<p class="src">„Einbruch 75./95. Perzentil“: So tief fiel das Depot in 75 % bzw. 95 % der simulierten 10-Jahres-Verläufe höchstens. Laut Kurs-Protokoll: ab dem 75. Perzentil Risiko reduzieren, ab dem 95. Perzentil die Strategie stoppen und neu prüfen.</p>

<h2>10. Rendite Jahr für Jahr · S&amp;P 500</h2>
{year_heat(S)}
<p class="src">* Teiljahr (Start Ende Januar 1993, Ende 11.12.2026).</p>

<h2>11. Was der Backtest nicht zeigt</h2>
<div class="grid two">
<div class="card"><h3>Starke Vergangenheit</h3><p>US-Aktien hatten seit 1993 eine außergewöhnlich gute Phase. Ein Markt, der zehn Jahre seitwärts läuft (wie Japan nach 1990), erzeugt viele Fehlsignale und Verluste.</p></div>
<div class="card"><h3>Schnelle Crashs</h3><p>Ein Tag wie der 19.10.1987 (S&amp;P 500 −20 %) hätte ein 3x-Produkt an einem Tag um rund 60 % einbrechen lassen. Der Filter reagiert erst am Monatsende.</p></div>
<div class="card"><h3>Steuern</h3><p>Jeder Ausstieg realisiert Gewinne. Die Abgeltungsteuer fällt also zwischendurch an und ist im Test nicht abgezogen. Ebenso nicht enthalten: Euro/Dollar-Schwankungen.</p></div>
<div class="card"><h3>Psychologie</h3><p>Wer bei {pct(k(S,'2x mit Filter','mdd'),0)} verkauft, verpasst die Erholung und steht schlechter da als mit einem normalen ETF. Das ist das größte praktische Risiko.</p></div>
</div>

<h2>12. Umsetzung in Deutschland</h2>
<ol class="steps">
<li><b>Produkt:</b> 2x-UCITS-ETF auf den S&amp;P 500 oder Nasdaq 100 (z. B. von Amundi oder Xtrackers, vor dem Kauf selbst prüfen). 3x gibt es nur als ETP mit Emittentenrisiko. US-ETFs wie SSO, UPRO oder TQQQ sind für Privatanleger in der EU nicht kaufbar.</li>
<li><b>Aufteilung:</b> z. B. die Hälfte in 2x mit Filter, die andere Hälfte in einen normalen ETF. Das dämpft die Einbrüche deutlich.</li>
<li><b>Rhythmus:</b> am letzten Handelstag des Monats prüfen, am nächsten Tag handeln.</li>
<li><b>Notbremse:</b> ab {pct(mc(S,'2x mit Filter','dd75'),0)} Risiko reduzieren, ab {pct(mc(S,'2x mit Filter','dd95'),0)} aussetzen und neu prüfen (75. und 95. Perzentil der Monte-Carlo-Simulation, S&amp;P 500).</li>
</ol>

<div class="box dark" style="margin-top:8mm">
<h3>Fazit</h3>
<p>Hebel plus Trendfilter hat Kaufen &amp; Halten historisch klar geschlagen, aber nur 2x bei vertretbarem Risiko. Einmal im Monat prüfen reicht, tägliches Prüfen bringt weniger. Die Strategie funktioniert nur, wenn man Einbrüche von rund 50 % aushält, ohne zu verkaufen.</p>
</div>
<p class="src" style="margin-top:6mm">Historischer Backtest, keine Anlageberatung. Vergangene Ergebnisse garantieren keine zukünftigen. Gehebelte Produkte können einen Totalverlust erleiden. Stand der Daten: 11.12.2026.</p>
</body></html>"""
open("report/Trendfilter_Hebel_Analyse.html", "w").write(doc)
print("ok", len(doc))
