# Propchallenge 30 % · Momentum-Wochenstrategie mit 1,25-fachem Hebel

> ⚠️ **Der Name nennt die Quote unter FTMO-Regeln** (Nachtest Dezember 2026). Bis dahin hieß die Variante „Propchallenge 88 %“ nach dem vereinfachten Test weiter unten (nur Phase 1, Schlusskurse, ohne Übernachtgebühren). Mit beiden Phasen, Tageslimit ab Saldo, Verlust während des Tages, Kosten und Wechselkurs: **30 von 100 (streng: 13). Der Vorteil gegenüber 1x verschwindet: Unter FTMO-Regeln ist 1x klar besser.** Siehe [FTMO-realistisch](../ftmo_realistisch/LIESMICH.md).

| | |
|---|---|
| **Status** | 🔬 Backtest fertig. Im FTMO-Nachtest schwächer als ohne Hebel |
| **Variante** | Gleiche Regeln wie [Propchallenge 53 %](../01_propchallenge_53/STECKBRIEF.md), nur **1,25x Hebel: 25 % des Kontos je Aktie** (bis 125 % investiert) |
| **Markt** | 22 US- und EU-Einzelaktien, als CFDs im Prop-Konto |
| **Vergleichsmaßstab** | Propchallenge 53 % (ohne Hebel) und [Propchallenge 18 %](../02_propchallenge_18/STECKBRIEF.md) (1,5x); Kaufen und Halten der 22 Aktien und des SPY |
| **Steuermodell** | keins pro Trade (Auszahlungen sind trotzdem steuerpflichtig) |
| **Handel** | Jede Woche: Kauf Montag, Verkauf Freitag |
| **Begonnen** | Dezember 2026 |

## Idee in einem Satz

Ohne Hebel ist die Strategie zuverlässig, aber langsam (Median 224 Tage). Mit 1,5x ist sie schneller, scheitert aber oft am Tageslimit. 1,25x soll Tempo gewinnen, ohne die Quote unter 75 % zu drücken.

## Regeln

Wie in [Propchallenge 53 %](../01_propchallenge_53/STECKBRIEF.md), mit einer Änderung: **je Aktie 25 % statt 20 % des Kontos.** Bei 5 Aktien sind also 125 % des Kontos investiert.

Die Stufe 1,25x wurde gewählt, **nachdem** 1x und 1,5x bekannt waren (Ziel: mindestens 75 % bestanden). Das ist eine Auswahl im Rückblick (Testregel 1): Die Quote von 88 % ist darum eher zu gut als zu schlecht.

Vorher geprüft und verworfen (je 100 Challenges, festes Limit, Regeln vor dem Test festgelegt):

| Idee | Bestanden | Median bis +10 % | Ergebnis |
|---|---|---|---|
| 1,5x + Stop-Loss −8 % / −5 % je Aktie | 69 / 65 | 99 / 95 Tage | kaum besser als 1,5x |
| 2,0x + Stop-Loss −5 % | 56 | 63 Tage | schneller, aber zu viele Fehlschläge |
| Gewichtung nach Schwankung (Ø 1,5x), mit/ohne Stop | 69 / 68 | 105 / 102 Tage | kein Vorteil |
| 1,5x nur bis +5 % Puffer, dann 1x | 71 | 106 Tage | kaum Vorteil |
| 1,5x nur zwischen −5 % und +5 %, sonst 1x | 74 | 112 Tage | kaum Vorteil |
| 2,0x bis +5 % Puffer (mit/ohne Bremse bei −4 %) | 61 / 62 | 83 / 94 Tage | zu viele Fehlschläge |
| 1,5x, unter −5 % nur 1x | 72 | 98 Tage | kaum Vorteil |

Grund: Die meisten Fehlschläge mit Hebel kommen vom **Tageslimit −5 %**. Ein Crash-Tag trifft das Konto unabhängig von Puffer oder Stops. Nur weniger Hebel hilft wirklich.

## Welcher Hebel? (100 Challenges je Stufe, ohne Kosten, festes Limit)

| Hebel | Je Aktie | Rendite p.a. | Größter Einbruch | Bestanden | Am Tageslimit gescheitert | Median bis +10 % | In 60 / 90 Tagen |
|---|---|---|---|---|---|---|---|
| 1,0x | 20 % | 8,6 % | −19 % | **91** | 1 | 224 Tage | 9 / 15 |
| **1,25x** | **25 %** | **10,6 %** | **−24 %** | **88** | **3** | **152 Tage** | **16 / 24** |
| 1,5x | 30 % | 12,6 % | −28 % | 68 | 17 | 96 Tage | 24 / 33 |
| 2,0x | 40 % | 16,5 % | −36 % | 56 | 28 | 58 Tage | 28 / 37 |
| 2,5x | 50 % | 20,1 % | −44 % | 49 | 43 | 41 Tage | 31 / 41 |
| 3,0x | 60 % | 23,5 % | −51 % | 45 | 48 | 30 Tage | 35 / 41 |

Bei 1,25x reißt erst ein Tag mit rund −4 % im ungehebelten Depot das Tageslimit (bei 1,5x schon rund −3,3 %). Solche Tage sind deutlich seltener.

## Ergebnis mit 1,25x (100 Challenges, Ziel +10 %, Limit −10 %, Tageslimit −5 %, ohne Zeitlimit, ohne Zins)

| | Bestanden | Durchgefallen | davon Tageslimit | Median bis Ziel | In 30 / 60 / 90 / 180 / 365 Tagen bestanden |
|---|---|---|---|---|---|
| Festes Limit | **88** | 12 | 3 | **152 Tage** | 2 / 16 / 24 / 52 / 69 |
| Trailing Limit | 68 | 32 | 3 | 115 Tage | 2 / 16 / 24 / 52 / 64 |
| Festes Limit, 0,02 % Kosten | 85 | 15 | 3 | 151 Tage | 1 / 15 / 23 / 51 / 67 |

| Ohne Kosten, 2006–2026 | Strategie 1,25x | Halten SPY | Halten 22 Aktien |
|---|---|---|---|
| Rendite pro Jahr | 10,6 % | 10,4 % | 21,1 % |
| Größter Einbruch | −24 % | −55 % | −57 % |
| Sharpe | 0,77 | 0,55 | 0,83 |
| Letzte 20 % ab 10/2022 pro Jahr | 5,5 % | 18,3 % | 25,4 % |

Bericht: [Prop_Challenges_100_Hebel_1_25.pdf](berichte/Prop_Challenges_100_Hebel_1_25.pdf) · Alle Zahlen: `code/report/*.json`

## Wann scheitert sie?

- **Trailing Limit:** Nur 68 statt 88 bestanden. Das Limit wandert mit dem Höchststand mit, und der größte Einbruch der Strategie (−24 %) ist größer als 10 %. **Nur bei Firmen mit festem Limit** (z. B. FTMO 2-Step) nutzen.
- **Lange Hänger:** Die Hälfte braucht über 5 Monate, gut 30 von 100 über ein Jahr. Inaktivitätsregeln (oft 30 Tage) beachten: Die Strategie ist bei fallendem Markt wochenlang in Cash, einmal 19 Wochen am Stück.
- **Tageslimit nur mit Schlusskursen geprüft:** Firmen wie FTMO zählen auch den Verlust während des Tages. Echte Quote eher etwas niedriger.
- Wie bei Propchallenge 53 %: Aktienliste im Nachhinein gewählt, die 100 Challenges überlappen, Finanzierungskosten der CFDs nicht eingerechnet.

## Entscheidung

Im vereinfachten Test der beste Mittelweg. **Nach dem FTMO-Nachtest nicht mehr empfohlen:** Dort besteht 1,25x nur 30 von 100 gegen 53 ohne Hebel. Bei trailing Limit oder Zeitlimit unter 90 Tagen ohnehin nicht geeignet.
