# Propchallenge 18 % · Momentum-Wochenstrategie mit 1,5-fachem Hebel

> ⚠️ **Der Name nennt die Quote unter FTMO-Regeln** (Nachtest Dezember 2026). Bis dahin hieß die Variante „Propchallenge 68 %“ nach dem vereinfachten Test weiter unten (nur Phase 1, Schlusskurse, ohne Übernachtgebühren). Mit beiden Phasen, Tageslimit ab Saldo, Verlust während des Tages, Kosten und Wechselkurs: **18 von 100 (streng: 6). Unter FTMO-Regeln ist 1x klar besser.** Siehe [FTMO-realistisch](../ftmo_realistisch/LIESMICH.md).

| | |
|---|---|
| **Status** | 🔬 Backtest fertig. Im FTMO-Nachtest nur 18 von 100; [Propchallenge 53 %](../01_propchallenge_53/STECKBRIEF.md) ist besser |
| **Variante** | Gleiche Regeln wie Propchallenge 53 %, nur **1,5x Hebel: 30 % des Kontos je Aktie** (bis 150 % investiert) |
| **Markt** | 22 US- und EU-Einzelaktien, als CFDs im Prop-Konto |
| **Vergleichsmaßstab** | Propchallenge 53 % (ohne Hebel); Kaufen und Halten der 22 Aktien und des SPY |
| **Steuermodell** | keins pro Trade (Auszahlungen sind trotzdem steuerpflichtig) |
| **Handel** | Jede Woche: Kauf Montag, Verkauf Freitag |
| **Begonnen** | Dezember 2026 |

## Idee in einem Satz

Die Strategie aus Propchallenge 53 % ist zuverlässig, aber langsam (Median 224 Tage bis +10 %). Mit etwas Hebel soll das Ziel schneller erreicht werden, ohne die Erfolgsquote zu sehr zu senken.

## Regeln

Wie in [Propchallenge 53 %](../01_propchallenge_53/STECKBRIEF.md), mit einer Änderung: **je Aktie 30 % statt 20 % des Kontos.** Bei 5 Aktien sind also 150 % des Kontos investiert.

Der Hebel 1,5x wurde **nach** dem Vergleich der Stufen 1x bis 3x gewählt (Tabelle unten). Das ist eine Auswahl im Rückblick (Testregel 1): Die Quote von 68 % ist darum eher zu gut als zu schlecht.

## Welcher Hebel? (100 Challenges je Stufe, ohne Kosten, festes Limit)

| Hebel | Je Aktie | Rendite p.a. | Größter Einbruch | Bestanden | Am Tageslimit gescheitert | Median bis +10 % | In 60 / 90 Tagen |
|---|---|---|---|---|---|---|---|
| 1,0x | 20 % | 8,6 % | −19 % | **91** | 1 | 224 Tage | 9 / 15 |
| **1,5x** | **30 %** | **12,6 %** | **−28 %** | **68** | **17** | **96 Tage** | **24 / 33** |
| 2,0x | 40 % | 16,5 % | −36 % | 56 | 28 | 58 Tage | 28 / 37 |
| 2,5x | 50 % | 20,1 % | −44 % | 49 | 43 | 41 Tage | 31 / 41 |
| 3,0x | 60 % | 23,5 % | −51 % | 45 | 48 | 30 Tage | 35 / 41 |

Gewählt wurde 1,5x, weil es die Zeit mehr als halbiert, die Quote aber noch über zwei Drittel bleibt. Ab 2x scheitert mehr als jede vierte Challenge allein am Tageslimit. Wer eine andere Stufe will: `HEBEL` in `code/schritt2_challenges.py` ändern und `alles_neu_berechnen.sh` laufen lassen.

## Ergebnis mit 1,5x (100 Challenges, Ziel +10 %, Limit −10 %, Tageslimit −5 %, ohne Zeitlimit, ohne Zins)

| | Bestanden | Durchgefallen | davon Tageslimit | Median bis Ziel | In 30 / 60 / 90 Tagen bestanden |
|---|---|---|---|---|---|
| Festes Limit | 68 | 32 | 17 | 96 Tage | 4 / 24 / 33 |
| Trailing Limit | 60 | 40 | 14 | 78 Tage | 4 / 24 / 33 |
| Festes Limit, 0,02 % Kosten | 66 | 34 | 17 | 92 Tage | 4 / 24 / 33 |

| Ohne Kosten, 2006–2026 | Strategie 1,5x | Halten SPY | Halten 22 Aktien |
|---|---|---|---|
| Rendite pro Jahr | 12,6 % | 10,4 % | 21,1 % |
| Größter Einbruch | −28 % | −55 % | −57 % |
| Sharpe | 0,76 | 0,55 | 0,83 |
| Letzte 20 % ab 10/2022 pro Jahr | 6,4 % | 18,3 % | 25,4 % |

Bericht: [Prop_Challenges_100_Hebel_1_5.pdf](berichte/Prop_Challenges_100_Hebel_1_5.pdf) · Alle Zahlen: `code/report/*.json`

## Wann scheitert sie?

- **Am Tageslimit:** 17 der 32 Fehlschläge kommen von einem einzigen Tag mit mehr als −5 %. Mit 30 % je Aktie reicht ein Kurssturz bei zwei Positionen.
- **Fehlschläge über fast alle Jahre verteilt**, nicht nur in Krisen: Eine normale schlechte Woche genügt.
- **Finanzierung:** Geliehenes Geld kostet im Test nichts. Bei CFDs zahlt man für die Übernachtung; mit Hebel wiegt das schwerer.
- Wie bei Propchallenge 53 %: Aktienliste im Nachhinein gewählt, die 100 Challenges überlappen, die Live-Zelle im Notebook muss erst an den Backtest angeglichen werden.

## Entscheidung

Nur für Prop Firms mit Zeitlimit von etwa 90 Tagen oder wenn eine Wiederholung der Challenge billig ist. Sonst Propchallenge 53 %.
