# propfirmen – Strategien für Prop-Firm-Konten

Strategien, die nicht im eigenen Depot, sondern in einem **Prop-Firm-Konto** (Challenge, danach Funded Account) gehandelt werden sollen.
Jede Variante hat einen eigenen, in sich vollständigen Ordner (`STECKBRIEF.md`, `berichte/`, `code/`), damit man jederzeit auf sie zurückgreifen kann.
**Der Name nennt die Bestehensquote** aus 100 nachgespielten Challenges im vereinfachten Test (nur Phase 1, festes Limit, ohne Kosten).

> ⚠️ **Nachtest unter FTMO-Regeln:** Mit Phase 2, Tageslimit ab Saldo, Verlust während des Tages, Übernachtgebühren und Wechselkurs sinken die Quoten deutlich, auf **53 % (1x), 30 % (1,25x) und 18 % (1,5x)**. Ohne Hebel ist dort am besten. Details: [FTMO-realistisch](ftmo_realistisch/LIESMICH.md).

## Varianten

| Ordner | Strategie | Bestanden (fest / trailing) | FTMO realistisch (beide Phasen) | Median bis +10 % | In 90 Tagen bestanden | Größter Einbruch | Wofür |
|---|---|---|---|---|---|---|---|
| [Propchallenge 91 %](01_propchallenge_91/STECKBRIEF.md) | Momentum-Wochenstrategie, ohne Hebel | 91 / 81 | **53** | 224 Tage | 15 | −19 % | Prop Firm **ohne Zeitlimit** |
| [Propchallenge 88 %](03_propchallenge_88/STECKBRIEF.md) | dieselbe, 1,25x Hebel | 88 / 68 | 30 | 152 Tage | 24 | −24 % | nur vereinfachter Test; unter FTMO-Regeln schwächer als 1x |
| [Propchallenge 68 %](02_propchallenge_68/STECKBRIEF.md) | dieselbe, 1,5x Hebel | 68 / 60 | 18 | 96 Tage | 33 | −28 % | nur vereinfachter Test; unter FTMO-Regeln schwächer als 1x |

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
