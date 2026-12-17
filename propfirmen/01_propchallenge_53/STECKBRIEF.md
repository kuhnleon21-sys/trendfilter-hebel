# Propchallenge 53 % · Momentum-Wochenstrategie ohne Hebel

> ⚠️ **Der Name nennt die Quote unter FTMO-Regeln** (Nachtest Dezember 2026). Bis dahin hieß die Variante „Propchallenge 91 %“ nach dem vereinfachten Test weiter unten (nur Phase 1, Schlusskurse, ohne Übernachtgebühren). Mit beiden Phasen, Tageslimit ab Saldo, Verlust während des Tages, Kosten und Wechselkurs: **53 von 100 (streng: 17), Median 332 Tage bis beide Phasen bestanden. Unter FTMO-Regeln trotzdem die beste der drei Varianten.** Siehe [FTMO-realistisch](../ftmo_realistisch/LIESMICH.md).

| | |
|---|---|
| **Status** | 🔬 Backtest fertig. Prop Firm ohne Zeitlimit: weiter zu Papierhandel denkbar · Eigenes Depot: ❌ durchgefallen |
| **Variante** | Ohne Hebel: 20 % des Kontos je Aktie. Varianten mit Hebel: [Propchallenge 30 %](../03_propchallenge_30/STECKBRIEF.md) (1,25x), [Propchallenge 18 %](../02_propchallenge_18/STECKBRIEF.md) (1,5x) |
| **Markt** | 22 US- und EU-Einzelaktien (FAANG, NVDA, TSLA, MSFT, BAC, … Airbus, Allianz, Bayer, Deutsche Bank, LVMH, VW …), als CFDs im Prop-Konto |
| **Vergleichsmaßstab** | Kaufen und Halten: alle 22 Aktien gleich gewichtet; zusätzlich SPY |
| **Steuermodell** | Prop: keins pro Trade · Eigenes Depot: 26,375 % mit Aktien-Verlusttopf (eigene Rechnung, da wöchentlich gehandelt); SPY über `gemeinsam/steuer/aktien_etf.py` |
| **Handel** | Jede Woche: Kauf Montag, Verkauf Freitag |
| **Begonnen** | Dezember 2026, nach einer ersten Version als Jupyter-Notebook |

## Idee in einem Satz

Jede Woche die 3–5 Aktien kaufen, die Momentum haben und am Montag mit einem Gap nach oben eröffnen, aber nur, wenn der S&P 500 über seinem 50-Tage-Durchschnitt liegt.

## Regeln (aus dem Notebook übernommen, nicht verändert)

1. **Wann kaufen?** SPY-Schluss am Freitag über EMA50. Kandidaten: Momentum 30 Tage > 0 und Montags-Eröffnung über dem Freitagsschluss. Ab 3 Kandidaten Ranking (Korrelation, Momentum, Volatilität, Entropie, je 25 %), die besten 3–5. Bei 1–2 Kandidaten diese.
2. **Wann verkaufen?** Freitag zum Schluss, immer.
3. **Wie viel?** 20 % des Kontos je Aktie, Rest in Cash.

Angepasst an Testregel 2: Das Signal braucht die Montags-Eröffnung, deshalb wird erst zum Montagsschluss gekauft (im Notebook zur Eröffnung). Das kostet kaum Rendite.

Im Prop-Konto bekommt freies Geld keinen Zins; die Prop-Zahlen unten sind deshalb ohne Zins gerechnet (das eigene Depot mit Zins, wie in den Testregeln).

## Warum sollte das funktionieren?

Kurzfristiges Momentum und ein Gap in Trendrichtung sollen Fortsetzung anzeigen; der Marktfilter hält das Konto in Bärenmärkten in Cash. Für ein Prop-Konto zählt vor allem Letzteres: kleine Einbrüche.

## Ergebnis (03.01.2006 – 16.12.2026)

| | Strategie | Halten 22 Aktien | Halten SPY |
|---|---|---|---|
| Rendite p.a. ohne Kosten und Steuer (Prop) | 8,6 % | 21,1 % | 10,4 % |
| Rendite p.a. mit 0,1 % Kosten, nach Steuer (eigenes Depot) | 2,7 % | 19,4 % | 9,4 % |
| Größter Einbruch (Prop) | −19 % | −57 % | −55 % |
| Sharpe (Prop) | 0,77 | 0,83 | 0,55 |
| Letzte 20 % ab 10/2022 (Prop) | 4,5 % | 25,4 % | 18,3 % |
| 10-Jahres-Zeiträume vor SPY (Prop) | 25 % | | |

Krisen (ohne Kosten): Finanzkrise −3,2 % (SPY −55 %), Corona −0,2 % (SPY −34 %), Zinswende 2022 +5,2 % (SPY −24 %).

**100 Prop-Challenges** (Ziel +10 %, Limit −10 %, Tageslimit −5 %, ohne Hebel und Zeitlimit, ohne Kosten, ohne Zins):

| | Bestanden | Durchgefallen | Median bis Ziel | In 30 / 60 / 90 Tagen bestanden |
|---|---|---|---|---|
| Festes Limit | 91 | 9 | 224 Tage | 0 / 9 / 15 |
| Trailing Limit | 81 | 19 | 181 Tage | 0 / 9 / 15 |
| Festes Limit, 0,02 % Kosten | 90 | 10 | 241 Tage | 0 / 6 / 14 |

Bericht: [Prop_Challenges_100.pdf](berichte/Prop_Challenges_100.pdf) · Alle Zahlen: `code/report/*.json`

## Wann scheitert sie?

- **An Zeitlimits:** Keine Challenge war in 30 Tagen fertig, nur 15 in 90 Tagen. Für Firmen mit 30–90 Tagen Zeit ungeeignet. Hebel hilft unter FTMO-Regeln nicht (siehe [FTMO-realistisch](../ftmo_realistisch/LIESMICH.md)).
- **An Kosten im eigenen Depot:** Jede Woche wird das ganze Depot umgeschlagen. 0,1 % je Seite kosten rund 6 Prozentpunkte Rendite pro Jahr. Auch im Prop-Konto kostet jede 0,01 % je Seite etwa 0,6 Prozentpunkte.
- **In starken Aufwärtsmärkten** (ab Ende 2022) liegt sie weit hinter Kaufen und Halten.
- Fehlschläge häufen sich bei Starts 2009–2011, 2014, 2020 und 2024/25.
- Die Aktienliste wurde im Nachhinein gewählt (Survivorship Bias); die 100 Challenges überlappen und sind keine unabhängigen Versuche.
- Die Live-Zelle im Notebook weicht vom Backtest ab (kein SPY-Filter, kein 4-Faktoren-Ranking). Für den Papierhandel muss sie erst angeglichen werden.

## Entscheidung

Eigenes Depot: verwerfen. Prop Firm **ohne Zeitlimit**: weiter zum Papierhandel mit den genauen Regeln der gewählten Firma und echten CFD-Kosten.
