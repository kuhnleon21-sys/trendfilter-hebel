# propfirmen – Strategien für Prop-Firm-Konten

Strategien, die nicht im eigenen Depot, sondern in einem **Prop-Firm-Konto** (Challenge, danach Funded Account) gehandelt werden sollen.
Aufbau wie bei `strategien/`: ein Ordner pro Strategie mit `STECKBRIEF.md`, `berichte/` (PDFs) und `code/`.

## Testregeln: was gilt, was ist angepasst

Grundlage sind die [Testregeln des Repos](../TESTREGELN.md). Für Prop Firms gilt dabei:

| Regel | Im Prop-Fall |
|---|---|
| Regeln vor dem Test festlegen, kein Blick in die Zukunft, Crashs einzeln, letzte 20 % getrennt, Steckbrief | **gilt unverändert** |
| Kosten 0,1 % je Kauf/Verkauf | **entfällt** (keine Kommission). Zur Sicherheit wird mit 0,02 % und 0,05 % je Seite gegengerechnet (CFD-Spreads, Übernachtgebühren) |
| Deutsche Steuern pro Trade | **entfällt.** Aber: Auszahlungen sind steuerpflichtiges Einkommen (vor dem Start mit Steuerberater klären) |
| Vergleich mit Kaufen und Halten | wird gezeigt, entscheidet aber nicht allein: Kaufen und Halten würde jedes Prop-Verlustlimit reißen |
| **Zusätzlich: Challenges nachspielen** | 100 Challenges mit gestaffeltem Start; Ziel, Gesamt- und Tageslimit wie bei der Firma. Entscheidend: wie viele bestanden, wie viele durchgefallen, wie lange bis zum Ziel |

Zum Vergleich wird jede Strategie zusätzlich nach den normalen Regeln (eigenes Depot, mit Kosten und Steuern) gerechnet.

## Strategien

| Nr. | Strategie | Markt | Challenges bestanden (fest / trailing) | Hälfte bestanden nach | Fazit |
|---|---|---|---|---|---|
| [01](01_momentum_woche/STECKBRIEF.md) | Momentum-Wochenstrategie | 22 US- und EU-Aktien | 91 / 83 von 100 | 183 Tagen | Zuverlässig, aber nur ohne Zeitlimit; fürs eigene Depot durchgefallen |
