# propfirmen – Strategien für Prop-Firm-Konten

Strategien, die nicht im eigenen Depot, sondern in einem **Prop-Firm-Konto** (Challenge, danach Funded Account) gehandelt werden sollen.
Jede Variante hat einen eigenen, in sich vollständigen Ordner (`STECKBRIEF.md`, `berichte/`, `code/`), damit man jederzeit auf sie zurückgreifen kann.
**Der Name nennt die Bestehensquote** aus 100 nachgespielten Challenges unter den Regeln von **FTMO 2-Step** (beide Phasen, realistische Kosten), siehe [FTMO-realistisch](ftmo_realistisch/LIESMICH.md).

> ⚠️ Bis Dezember 2026 hießen die Ordner nach dem **vereinfachten Test** (nur Phase 1, Tageslimit mit Schlusskursen, ohne Übernachtgebühren und Wechselkurs): Propchallenge 91 %, 88 % und 68 %. Diese Werte stehen in der Spalte „Vereinfacht“ und in den PDFs. Unter FTMO-Regeln ist **ohne Hebel am besten**.

## Varianten

| Ordner | Strategie | Vereinfacht: bestanden (fest / trailing) | FTMO realistisch (beide Phasen) | Median bis +10 % | In 90 Tagen bestanden | Größter Einbruch | Wofür |
|---|---|---|---|---|---|---|---|
| [Propchallenge 53 %](01_propchallenge_53/STECKBRIEF.md) | Momentum-Wochenstrategie, ohne Hebel | 91 / 81 | **53** | 224 Tage | 15 | −19 % | Prop Firm **ohne Zeitlimit** |
| [Propchallenge 30 %](03_propchallenge_30/STECKBRIEF.md) | dieselbe, 1,25x Hebel | 88 / 68 | 30 | 152 Tage | 24 | −24 % | nur vereinfachter Test; unter FTMO-Regeln schwächer als 1x |
| [Propchallenge 18 %](02_propchallenge_18/STECKBRIEF.md) | dieselbe, 1,5x Hebel | 68 / 60 | 18 | 96 Tage | 33 | −28 % | nur vereinfachter Test; unter FTMO-Regeln schwächer als 1x |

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
