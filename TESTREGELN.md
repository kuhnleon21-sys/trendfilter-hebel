# Testregeln auf einen Blick

Diese Regeln gelten für **jede** Strategie in diesem Repo. Sie sorgen dafür, dass Ergebnisse vergleichbar sind
und man sich nicht selbst etwas vormacht.

Den ganzen Weg von der Idee bis zum laufenden Bot (Monte-Carlo, Papierhandel, Stopp-Regeln) beschreibt der [Bot-Leitfaden](BOT_LEITFADEN.md).

## 1. Die Grundregeln

| # | Regel | Warum |
|---|---|---|
| 1 | **Regeln vor dem Test festlegen**, danach nicht mehr nachbessern | Sonst passt man die Strategie an die Vergangenheit an („Overfitting“) |
| 2 | **Kein Blick in die Zukunft:** Signal am Schlusskurs von Tag t, gehandelt wird am Schlusskurs von Tag t+1 | Man kann nicht zum Kurs handeln, den man gerade erst sieht |
| 3 | **Mit Kosten rechnen** (siehe Abschnitt 2) | Ohne Kosten sieht fast jede Strategie gut aus |
| 4 | **Mit deutschen Steuern rechnen**, Modell passend zum Markt | Häufiges Verkaufen kostet in Deutschland viel Rendite |
| 5 | **Vergleich mit Kaufen und Halten im selben Markt** (ETF, Aktie, Bitcoin …) | Eine Strategie lohnt sich nur, wenn sie das schlägt |
| 6 | **Test auf den letzten Jahren getrennt** (erste 80 % / letzte 20 %) | Zeigt, ob es auch in einer Zeit funktioniert, die man nicht „kannte“ |
| 7 | **Crashs einzeln anschauen** (Dotcom, Finanzkrise, Corona, 2022) | Zeigt, wann die Strategie scheitert |
| 8 | **Steckbrief schreiben** (Vorlage: `gemeinsam/vorlage_steckbrief.md`) | Damit man später noch weiß, was getestet wurde und warum |

## 2. Annahmen im Backtest

| Punkt | Annahme |
|---|---|
| Kurse | Tagesschlusskurse von Yahoo Finance, Dividenden eingerechnet |
| Startkapital | 10.000 € (Wechselkurs Dollar/Euro ignoriert) |
| Handelskosten | 0,1 % des gehandelten Betrags pro Kauf oder Verkauf |
| ETF-Gebühren pro Jahr | 1x: 0,10 % · 2x: 0,90 % · 3x: 0,95 % · 4x/5x: 1,00 % |
| Hebel-ETFs | Aus dem Index nachgebaut, täglich neu gehebelt, Finanzierung zum Geldmarktzins + 0,4 % |
| Geld in Cash | Bekommt den Geldmarktzins (US-T-Bills, ^IRX) |
| Steuern (Aktien/ETFs) | 26,375 % Abgeltungsteuer + Soli, ohne Kirchensteuer, Verlusttopf, Vorabpauschale, Teilfreistellung 30 % nur für normale Aktien-ETFs, am Ende wird alles verkauft und versteuert |

Ausnahme: Der allererste Vergleich verschiedener Ideen (`strategien/01_trendfilter_hebel/code/schritt1_ideen_vergleich.py`) lief einfacher: 0,05 % Kosten pro Seite, kein Zins auf Cash, ohne Steuern.

## 3. Wann gilt ein Test als bestanden?

| Prüfung | Bestanden, wenn … |
|---|---|
| Rendite | nach Steuern über den ganzen Zeitraum **mehr** als Kaufen und Halten |
| Letzte Jahre | in den letzten 20 % **nicht deutlich schlechter** als Kaufen und Halten |
| Risiko | größter Einbruch **nicht größer** als beim Kaufen und Halten |
| Startzeitpunkt | in der **Mehrheit** aller 10-Jahres-Zeiträume vorne |
| Rendite pro Risiko | Sharpe Ratio **besser** als beim Kaufen und Halten |

### So schneidet Strategie 01 (Trendfilter 2x, S&P 500) ab

| Prüfung | Ergebnis | |
|---|---|---|
| Rendite | 11,4 % statt 9,5 % pro Jahr nach Steuer | ✅ |
| Letzte Jahre (ab 2020) | 8,2 % statt 12,5 % pro Jahr nach Steuer | ❌ |
| Risiko | −54 % statt −55 % | ✅ knapp |
| Startzeitpunkt | in 72 % der 10-Jahres-Zeiträume vorne | ✅ |
| Rendite pro Risiko | Sharpe 0,57 statt 0,56 | ➖ kaum besser |

**Ergebnis:** teilweise bestanden. Deshalb nur mit Vorsicht weiter (Papierhandel, kleiner Teil des Depots).
