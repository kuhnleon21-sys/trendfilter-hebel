# propfirmen – Strategien für Prop-Firm-Konten

Strategien, die nicht im eigenen Depot, sondern in einem **Prop-Firm-Konto** (Challenge, danach Funded Account) gehandelt werden sollen.
Jede Variante hat einen eigenen, in sich vollständigen Ordner (`STECKBRIEF.md`, `berichte/`, `code/`), damit man jederzeit auf sie zurückgreifen kann.
**Der Name nennt die Bestehensquote** aus 100 nachgespielten Challenges (festes Limit, ohne Kosten).

## Varianten

| Ordner | Strategie | Bestanden (fest / trailing) | Median bis +10 % | In 90 Tagen bestanden | Größter Einbruch | Wofür |
|---|---|---|---|---|---|---|
| [Propchallenge 91 %](01_propchallenge_91/STECKBRIEF.md) | Momentum-Wochenstrategie, ohne Hebel | 91 / 81 | 224 Tage | 15 | −19 % | Prop Firm **ohne Zeitlimit** |
| [Propchallenge 88 %](03_propchallenge_88/STECKBRIEF.md) | dieselbe, 1,25x Hebel | 88 / 68 | 152 Tage | 24 | −24 % | Prop Firm **ohne Zeitlimit, festes Limit**, schneller als 91 % |
| [Propchallenge 68 %](02_propchallenge_68/STECKBRIEF.md) | dieselbe, 1,5x Hebel | 68 / 60 | 96 Tage | 33 | −28 % | Prop Firm mit Zeitlimit um 90 Tage |

## Testregeln: was gilt, was ist angepasst

Grundlage sind die [Testregeln des Repos](../TESTREGELN.md). Für Prop Firms gilt dabei:

| Regel | Im Prop-Fall |
|---|---|
| Regeln vor dem Test festlegen, kein Blick in die Zukunft, Crashs einzeln, letzte 20 % getrennt, Steckbrief | **gilt unverändert** |
| Kosten 0,1 % je Kauf/Verkauf | **entfällt** (keine Kommission). Zur Sicherheit wird mit 0,02 % und 0,05 % je Seite gegengerechnet (CFD-Spreads, Übernachtgebühren) |
| Deutsche Steuern pro Trade | **entfällt.** Aber: Auszahlungen sind steuerpflichtiges Einkommen (vor dem Start mit Steuerberater klären) |
| Zins auf Cash | **entfällt:** Im Prop-Konto bekommt freies Geld keinen Zins |
| Vergleich mit Kaufen und Halten | wird gezeigt, entscheidet aber nicht allein: Kaufen und Halten würde jedes Prop-Verlustlimit reißen |
| **Zusätzlich: Challenges nachspielen** | 100 Challenges mit gestaffeltem Start; Ziel, Gesamt- und Tageslimit wie bei der Firma. Entscheidend: wie viele bestanden, wie viele durchgefallen, wie lange bis zum Ziel |

Zum Vergleich wird jede Strategie zusätzlich nach den normalen Regeln (eigenes Depot, mit Kosten, Steuern und Zins) gerechnet (in Ordner 01).

## Separat: FTMO-Nachtest

Die Varianten oben stammen aus dem vereinfachten Challenge-Test. Ein getrennter Nachtest spielt dieselben Signale unter den Regeln von FTMO 2-Step durch (beide Phasen, Tageslimit ab Saldo um Mitternacht, Verlust während des Tages, Übernachtgebühren, Wechselkurs): [FTMO-realistisch](ftmo_realistisch/LIESMICH.md).

## Papierhandel

Vor der ersten echten Challenge: 8 bis 12 Wochen Propchallenge 91 % auf einem Demo-Konto, mit Kaufliste, Tagebuch und Abbruchregel: [Papierhandel](papierhandel/LIESMICH.md).
