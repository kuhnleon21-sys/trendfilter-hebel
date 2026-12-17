#!/usr/bin/env python3
"""BERICHT 1 – „100 Prop-Challenges mit der Momentum-Wochenstrategie“.

Liest report/challenges.json (Schritt 2) und report/testregeln.json (Schritt 1) und schreibt
report/Prop_Challenges_100.html. Daraus macht render_pdf.js das PDF in ../berichte/.

Aufruf:  python3 bericht1_challenges.py
"""
import datetime as dt
import html
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "gemeinsam"))
import pfade  # noqa: E402

C = json.load(open("report/challenges.json"))
R = json.load(open("report/testregeln.json")) if os.path.exists("report/testregeln.json") else None
HV = json.load(open("report/hebel_vergleich.json")) if os.path.exists("report/hebel_vergleich.json") else None
css = "\n" + open(pfade.STIL_CSS).read()
e = html.escape
INK, ACC, GOOD, BAD, MUTED, LINE = "#14213D", "#E07A2F", "#2E7D4F", "#B23A3A", "#6B7384", "#DDD6C8"
FEST, TRAIL = C["laeufe"]["kosten 0.0, fest"], C["laeufe"]["kosten 0.0, trailing"]
FEST2, TRAIL2 = C["laeufe"]["kosten 0.0002, fest"], C["laeufe"]["kosten 0.0002, trailing"]
V = C["vergleich"]
DEPOT = R["faelle"]["Eigenes Depot (0,1 % Kosten, mit Steuern)"] if R else None
H = C["regeln"]["hebel"]
HEBEL_TXT = "ohne Hebel" if H == 1 else "mit %s-fachem Hebel" % ("%g" % H).replace(".", ",")
JE_AKTIE = ("%g" % (20 * H)).replace(".", ",") + " %"


def pct(v, d=1, sign=False):
    s = ("%." + str(d) + "f") % (abs(v) * 100)
    return ("−" if v < 0 else ("+" if sign and v > 0 else "")) + s.replace(".", ",") + " %"


def zahl(v, d=2):
    return (("%." + str(d) + "f") % abs(v)).replace(".", ",") if v >= 0 else "−" + (("%." + str(d) + "f") % -v).replace(".", ",")


def tausend(v):
    return "{:,.0f}".format(v).replace(",", ".")


def monate(tage):
    return zahl(tage / 30.44, 0) + " Monate" if tage < 365 else zahl(tage / 365.25, 1) + " Jahre"


D = lambda s: dt.date.fromisoformat(s)
X0, X1 = dt.date(2006, 1, 1), dt.date(2027, 1, 1)
W, L, R_ = 720, 56, 712


def xs(d):
    return L + (D(d) - X0).days / (X1 - X0).days * (R_ - L)


def x_achse(y, oben=None):
    out = []
    for j in range(2006, 2027, 2):
        x = xs("%d-01-01" % j)
        if oben is not None:
            out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="1"/>' % (x, x, oben, y, "#EFEBE3"))
        out.append('<text class="tk" x="%.1f" y="%d" text-anchor="middle">%d</text>' % (x, y + 14, j))
    return "".join(out)


def depot_chart(h=190):
    """Depotverlauf der Strategie (ohne Kosten und Steuern), wöchentlich."""
    T, B = 10, h - 24
    werte = C["depot"]["wert"]
    y1 = int(-(-max(werte) * 1.05 // 20000) * 20000)
    ys = lambda v: B - v / y1 * (B - T)
    out = ['<svg viewBox="0 0 %d %d" width="100%%">' % (W, h)]
    for v in range(0, y1 + 1, 20000):
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (L, R_, ys(v), ys(v), "#EFEBE3"))
        out.append('<text class="tk" x="%d" y="%.1f" text-anchor="end">%s €</text>' % (L - 6, ys(v) + 3, tausend(v)))
    pts = " ".join("%.1f,%.1f" % (xs(d), ys(v)) for d, v in zip(C["depot"]["datum"], werte))
    out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>' % (pts, INK))
    xe, ye = xs(C["depot"]["datum"][-1]), ys(werte[-1])
    out.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#fff" stroke-width="2"/>' % (xe, ye, INK))
    out.append('<text class="el" x="%.1f" y="%.1f" text-anchor="end" fill="%s">%s €</text>' % (xe - 8, ye + 18, INK, tausend(werte[-1])))
    out.append(x_achse(B))
    out.append("</svg>")
    return "".join(out)


def zeitstrahl(lauf, h=360):
    """Jede Challenge eine Zeile: Balken vom Start bis zum Ende, grün = bestanden, rot mit ✕ = durchgefallen."""
    T, B = 4, h - 22
    n = len(lauf["challenges"])
    zeile = (B - T) / n
    out = ['<svg viewBox="0 0 %d %d" width="100%%">' % (W, h), x_achse(B, T)]
    for i, c in enumerate(lauf["challenges"]):
        y = T + i * zeile
        x0, x1 = xs(c["start"]), max(xs(c["ende"]), xs(c["start"]) + 1.5)
        farbe = GOOD if c["ergebnis"] == "bestanden" else BAD
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1" fill="%s"/>' % (x0, y + 0.4, x1 - x0, zeile - 0.8, farbe))
        if c["ergebnis"] == "durchgefallen":
            out.append('<text x="%.1f" y="%.1f" font-size="9" font-weight="700" fill="%s" font-family="Arial">✕</text>' % (x1 + 2, y + zeile + 1.5, BAD))
    for i in (0, n - 1):
        out.append('<text class="tk" x="%d" y="%.1f" text-anchor="end">Nr. %d</text>' % (L - 6, T + i * zeile + zeile, i + 1))
    out.append("</svg>")
    return "".join(out)


def kurve(h=250):
    """Anteil der 100 Challenges, die bis Tag x bestanden sind. Fest und trailing."""
    T, B, XL, XR = 12, h - 26, 56, 590
    xmax = 1500
    xs_ = lambda t: XL + t / xmax * (XR - XL)
    ys = lambda v: B - v / 100 * (B - T)
    out = ['<svg viewBox="0 0 %d %d" width="100%%">' % (W, h)]
    for v in range(0, 101, 25):
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#EFEBE3" stroke-width="1"/>' % (XL, XR, ys(v), ys(v)))
        out.append('<text class="tk" x="%d" y="%.1f" text-anchor="end">%d</text>' % (XL - 6, ys(v) + 3, v))
    for t in range(0, xmax + 1, 250):
        out.append('<text class="tk" x="%.1f" y="%d" text-anchor="middle">%d</text>' % (xs_(t), B + 14, t))
    for t, name in ((30, "30"), (60, "60"), (90, "90 Tage")):
        out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="1.5" stroke-dasharray="6 4"/>' % (xs_(t), xs_(t), T, B, MUTED))
    out.append('<text class="tk" x="%.1f" y="%d">übliche Zeitlimits: 30 / 60 / 90 Tage</text>' % (xs_(90) + 6, T + 10))
    for lauf, farbe, name in ((FEST, INK, "fest"), (TRAIL, ACC, "trailing")):
        tage = sorted(c["tage"] for c in lauf["challenges"] if c["ergebnis"] == "bestanden")
        pts, k = ["%.1f,%.1f" % (xs_(0), ys(0))], 0
        for t in tage:
            pts.append("%.1f,%.1f" % (xs_(min(t, xmax)), ys(k)))
            k += 1
            pts.append("%.1f,%.1f" % (xs_(min(t, xmax)), ys(k)))
        pts.append("%.1f,%.1f" % (xs_(xmax), ys(k)))
        out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round"/>' % (" ".join(pts), farbe))
        out.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#fff" stroke-width="2"/>' % (xs_(xmax), ys(k), farbe))
        out.append('<text class="el" x="%.1f" y="%.1f" fill="%s">%d bestanden, %s</text>' % (xs_(xmax) + 8, ys(k) + 4, INK, k, name))
    out.append('<text class="tk" x="%d" y="%d" text-anchor="middle">Tage seit Start der Challenge</text>' % ((XL + XR) / 2, h - 1))
    out.append("</svg>")
    return "".join(out)


def ergebnis_tabelle():
    zeilen = []
    for name, lauf, hl in (("Festes Limit, ohne Kosten", FEST, True), ("Trailing Limit, ohne Kosten", TRAIL, False),
                           ("Festes Limit, 0,02 % Kosten", FEST2, False), ("Trailing Limit, 0,02 % Kosten", TRAIL2, False)):
        q, bis = lauf["tage_quantile"], lauf["bestanden_bis_tag"]
        zeilen.append('<tr%s><td class="l">%s</td><td class="g">%d</td><td class="b">%d</td><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%d</td><td>%d</td><td>%d</td></tr>' % (
            ' class="hl"' if hl else "", name, lauf["bestanden"], lauf["durchgefallen"], lauf["am_tageslimit"],
            zahl(q["25"], 0), zahl(q["50"], 0), zahl(q["90"], 0), bis["30"], bis["60"], bis["90"]))
    return ('<table><tr><th class="l">Lauf (je 100 Challenges)</th><th>Bestanden</th><th>Durch&shy;gefallen</th><th>davon am Tageslimit</th>'
            '<th>Tage: schnellstes Viertel</th><th>Tage: Median</th><th>Tage: 90 %</th><th>In 30 Tagen</th><th>In 60 Tagen</th><th>In 90 Tagen</th></tr>'
            + "".join(zeilen) + "</table>")


def kontext_tabelle():
    g, t = V["gesamt"], V["letzte 20 %"]
    zeilen = [("Rendite pro Jahr 2006–2026", pct(g["Strategie"]["cagr"]), pct(g["Halten SPY"]["cagr"]), pct(g["Halten 22 Aktien"]["cagr"])),
              ("Größter Einbruch", pct(g["Strategie"]["mdd"], 0), pct(g["Halten SPY"]["mdd"], 0), pct(g["Halten 22 Aktien"]["mdd"], 0)),
              ("Sharpe (Rendite / Schwankung)", zahl(g["Strategie"]["sharpe"]), zahl(g["Halten SPY"]["sharpe"]), zahl(g["Halten 22 Aktien"]["sharpe"])),
              ("Letzte 20 %% (ab %s) pro Jahr" % D(t["von"]).strftime("%m/%Y"), pct(t["Strategie"]["cagr"]), pct(t["Halten SPY"]["cagr"]), pct(t["Halten 22 Aktien"]["cagr"]))]
    return ('<table><tr><th class="l">Ohne Kosten und Steuern, ohne Zins auf Cash</th><th>Strategie</th><th>SPY halten</th><th>22 Aktien halten</th></tr>'
            + "".join('<tr><td class="l">%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % z for z in zeilen) + "</table>")


fehl_jahre = sorted({D(c["start"]).year for c in FEST["challenges"] if c["ergebnis"] == "durchgefallen"})
q = FEST["tage_quantile"]
stand = D(C["daten_bis"]).strftime("%d.%m.%Y")
fehl_satz = ("Die Fehlschläge häufen sich bei Starts in %s, also in wenigen schwachen Marktphasen." % ", ".join(str(j) for j in fehl_jahre)) if len(fehl_jahre) <= 8 else (
    "Die Fehlschläge verteilen sich über fast alle Jahre (Starts in %d verschiedenen Jahren): Mit Hebel reicht oft schon eine normale schlechte Woche." % len(fehl_jahre))
n30 = FEST["bestanden_bis_tag"]["30"]
satz30 = "In 30 Tagen war keine einzige fertig." if n30 == 0 else "In 30 Tagen waren %d fertig." % n30
antwort = "sehr oft, aber langsam." if H == 1 else "seltener als ohne Hebel, dafür deutlich schneller."
markt = ("Bei der reinen Rendite liegt die Strategie dagegen hinter dem Markt, besonders in den letzten Jahren." if V["gesamt"]["Strategie"]["cagr"] < V["gesamt"]["Halten SPY"]["cagr"]
         else "Mit Hebel liegt sie bei der Rendite über dem SPY, aber mit deutlich größeren Einbrüchen als ohne Hebel.")
tl_satz = (" Die meisten zusätzlichen Fehlschläge kommen vom <b>Tageslimit</b>: Mit %s je Aktie reicht ein schlechter Tag." % JE_AKTIE) if FEST["am_tageslimit"] > 5 else (
    " Am Tageslimit scheitern nur %d Challenges: Dafür braucht es bei %s je Aktie schon einen Tag mit rund %s im ungehebelten Depot." % (FEST["am_tageslimit"], JE_AKTIE, pct(-0.05 / H, 0)))
empfehlung = ("Mit über drei Vierteln bestandener Challenges ist das ein guter Mittelweg für Prop Firms <b>ohne Zeitlimit und mit festem Limit</b>. Mit trailing Limit bestehen nur %d von 100, für Firmen mit 30 bis 60 Tagen Zeitlimit ist auch diese Variante zu langsam." % TRAIL["bestanden"]
              if FEST["bestanden"] >= 75 else
              "Sinnvoll für Firmen mit Zeitlimit von etwa 90 Tagen oder wenn eine schnelle Wiederholung billig ist. Ohne Zeitlimit ist eine Variante mit weniger Hebel besser.")
fazit = ("Für eine Prop Firm <b>ohne Zeitlimit</b> ist die Strategie interessant: Sie reißt das 10-%%-Limit selten, weil sie in Krisen meist in Cash ist (%d von 100 Challenges bestanden). Für Firmen mit 30 bis 90 Tagen Zeit ist sie zu langsam. Mit Hebel wird sie schneller, aber die Quote sinkt (siehe Variante „Propchallenge 18 %%“). Nächster sinnvoller Schritt: Papierhandel mit den genauen Regeln der gewählten Firma." % FEST["bestanden"]) if H == 1 else (
         "Der Hebel verkürzt die Zeit bis zum Ziel (Median) von %s auf %s Tage, kostet aber Erfolgsquote: %d statt %d von 100 Challenges bestanden.%s %s" % (zahl(HV["stufen"][0]["median"], 0), zahl(q["50"], 0), FEST["bestanden"], HV["stufen"][0]["bestanden"], tl_satz, empfehlung))


depot_satz = ("<p>Zum Vergleich nach den normalen Testregeln des Repos (eigenes Depot, 0,1 %% Kosten, deutsche Steuern, Zins auf Cash): nur %s pro Jahr, Test nicht bestanden. Die wöchentliche Umschichtung kostet dort zu viel.</p>" % pct(DEPOT["gesamt"]["Strategie"]["cagr"])) if DEPOT else ""


def hebel_tabelle():
    zeilen = "".join('<tr%s><td class="l">%sx (%s je Aktie)</td><td>%s</td><td>%s</td><td>%d</td><td>%d</td><td>%s</td><td>%d</td><td>%d</td></tr>' % (
        ' class="hl"' if z["hebel"] == H else "", ("%g" % z["hebel"]).replace(".", ","), ("%g" % (20 * z["hebel"])).replace(".", ",") + " %",
        pct(z["cagr"]), pct(z["mdd"], 0), z["bestanden"], z["tageslimit"], zahl(z["median"], 0), z["bis_60"], z["bis_90"]) for z in HV["stufen"])
    return ('<table><tr><th class="l">Hebel</th><th>Rendite pro Jahr</th><th>Größter Einbruch</th><th>Bestanden (fest)</th>'
            '<th>Gescheitert am Tageslimit</th><th>Median Tage</th><th>In 60 Tagen</th><th>In 90 Tagen</th></tr>' + zeilen + "</table>")


hebel_abschnitt = ("<h2>Warum gerade dieser Hebel?</h2><p>Mehr Hebel macht die Challenge schneller, aber jeder Schritt nach oben kostet Erfolgsquote, vor allem durch das Tageslimit von −5 %%. Alle Stufen ohne Kosten, festes Limit:</p>%s" % hebel_tabelle()) if HV else ""

doc = f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>100 Prop-Challenges</title><style>{css}</style></head><body>
<p class="eyebrow">Prop Firms · Propchallenge 30 % (FTMO-Nachtest) · vereinfachter Challenge-Test</p>
<h1>100 Prop-Challenges mit der Momentum-Wochenstrategie {HEBEL_TXT}</h1>
<p class="lede">Der Name nennt die Quote unter FTMO-Regeln (beide Phasen, Kosten, Tageslimit ab Saldo, siehe propfirmen/ftmo_realistisch). Dieser Bericht zeigt den <b>vereinfachten</b> Test: nur Phase 1, Schlusskurse, ohne Übernachtgebühren. Wie oft hätte die Strategie seit 2006 eine typische Prop-Challenge bestanden, und wie lange hätte es gedauert? Antwort: <b>{antwort}</b> Mit festem Verlustlimit wären {FEST['bestanden']} von 100 Challenges bestanden worden; die Hälfte der bestandenen brauchte rund {monate(q['50'])}. {satz30}</p>

<div class="box dark"><div class="big" style="justify-content:space-between;gap:6mm">
<div><p>Bestanden, festes Limit</p><div class="num a" style="white-space:nowrap;font-size:26pt">{FEST['bestanden']} / 100</div></div>
<div><p>Bestanden, trailing Limit</p><div class="num" style="white-space:nowrap;font-size:26pt">{TRAIL['bestanden']} / 100</div></div>
<div><p>Hälfte bestanden nach</p><div class="num" style="white-space:nowrap;font-size:26pt">{zahl(q['50'], 0)} Tagen</div></div>
<div><p>Bestanden in 30 Tagen</p><div class="num" style="font-size:26pt">{FEST['bestanden_bis_tag']['30']}</div></div>
</div></div>

<h2>So wurde getestet</h2>
<div class="grid">
<div class="card"><h3>Strategie</h3><p>Jeden Montag bis zu 5 von 22 Aktien kaufen, am Freitag verkaufen. Nur wenn der SPY über seinem 50-Tage-Durchschnitt (EMA50) liegt und die Aktie Momentum hat und am Montag höher eröffnet. Auswahl über ein Ranking aus 4 Faktoren, je Aktie {JE_AKTIE} des Kontos.</p></div>
<div class="card"><h3>Challenge-Regeln</h3><p>Ziel <b>+10 %</b>. Verlustlimit <b>−10 %</b>, entweder fest ab Startwert oder trailing ab dem bisher höchsten Kontostand. Tageslimit <b>−5 %</b>. {HEBEL_TXT.capitalize()}, ohne Zeitlimit, kein Zins auf freies Geld.</p></div>
<div class="card"><h3>100 Starts</h3><p>Etwa alle 10 Wochen startet eine neue Challenge (2006 bis Ende 2025) und läuft für sich auf den echten Kursen, bis sie bestanden oder durchgefallen ist. Ohne Kosten und Steuern; zur Probe auch mit 0,02 % je Kauf und Verkauf.</p></div>
</div>

<h2>Alle 100 Challenges auf der Zeitachse</h2>
<p>Oben das Konto der Strategie (Start 10.000 €, ohne Kosten). Darunter jede Challenge als Balken vom Start bis zum Ende. {fehl_satz}</p>
<figure>{depot_chart()}{zeitstrahl(FEST)}
<div class="legend"><span><i style="background:{GOOD}"></i>bestanden ({FEST['bestanden']})</span><span><i style="background:{BAD}"></i>✕ durchgefallen ({FEST['durchgefallen']})</span><span>festes Limit, ohne Kosten · Challenge Nr. 1 oben</span></div>
<figcaption>Kurze Balken: Ziel schnell erreicht. Lange Balken: Die Challenge hing über ein Jahr fest.</figcaption></figure>

<h2>Wie lange bis zum Ziel?</h2>
<p>Die Kurve zählt, wie viele der 100 Challenges bis zu einem Tag bestanden waren. Bis zu den üblichen Zeitlimits von 30 bis 90 Tagen kommen {FEST['bestanden_bis_tag']['30']} in 30 Tagen, {FEST['bestanden_bis_tag']['60']} in 60 Tagen und {FEST['bestanden_bis_tag']['90']} in 90 Tagen ins Ziel.</p>
<figure>{kurve()}
<div class="legend"><span><i style="background:{INK}"></i>festes Limit</span><span><i style="background:{ACC}"></i>trailing Limit</span><span>ohne Kosten</span></div></figure>

<h2>Alle Läufe im Überblick</h2>
{ergebnis_tabelle()}
<p class="src">Tage = Kalendertage vom Start bis zum Erreichen von +10 %. „Schnellstes Viertel“: 25 % der bestandenen Challenges waren schneller. „Tageslimit“: an einem Tag mehr als 5 % verloren.</p>

<h2>Die Strategie im Vergleich</h2>
{kontext_tabelle()}
<p>Im Prop-Konto zählt, das Verlustlimit nicht zu reißen. Hier ist die Strategie klar besser als Kaufen und Halten: Der SPY wäre 2008 um mehr als die Hälfte gefallen und hätte jedes Limit gerissen. {markt}</p>
{depot_satz}{hebel_abschnitt}

<h2>Was der Test nicht zeigt</h2>
<div class="grid two">
<div class="card"><span class="pill warn">Überlappung</span><h3>Keine 100 unabhängigen Versuche</h3><p>Alle Challenges laufen über dieselbe Kursgeschichte 2006–2026. Eine einzige schlechte Phase kann mehrere Fehlschläge auf einmal erzeugen; die Quote ist darum weniger sicher, als „100“ klingt.</p></div>
<div class="card"><span class="pill warn">Rückblick</span><h3>Aktienliste im Nachhinein gewählt</h3><p>NVIDIA, Tesla oder Netflix stehen in der Liste, weil man heute weiß, wie stark sie gestiegen sind. Mit einer Liste von 2006 wäre das Ergebnis vermutlich schwächer.</p></div>
<div class="card"><span class="pill warn">Kosten</span><h3>CFD-Spreads und Übernachtgebühren</h3><p>Die Strategie hält jede Woche 4 Nächte. Jede 0,01 % Kosten je Kauf und Verkauf kostet rund 0,6 % Rendite pro Jahr und verlängert die Challenge.</p></div>
<div class="card"><span class="pill warn">Steuern</span><h3>Fallen nicht ganz weg</h3><p>Pro Trade fällt keine Abgeltungsteuer an, aber Auszahlungen einer Prop Firm sind in Deutschland steuerpflichtiges Einkommen. Vor dem Start mit einem Steuerberater klären.</p></div>
</div>

<div class="box dark" style="margin-top:6mm"><h3>Fazit</h3>
<p>{fazit}</p></div>
<p class="src" style="margin-top:5mm">Historischer Backtest mit Tageskursen von Yahoo Finance (dividendenbereinigt), Kauf am Montagsschluss, Verkauf am Freitagsschluss. Daten bis {stand}. Keine Anlage- oder Steuerberatung. Backtests zeigen die Vergangenheit, nicht die Zukunft.</p>
</body></html>"""

open("report/Prop_Challenges_100.html", "w").write(doc)
print("ok", len(doc))
