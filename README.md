# Trading-Strategien

Meine Suche nach Strategien, die nach Kosten und deutschen Steuern **mehr bringen als einfaches Kaufen und Halten**.

## 🧭 Schnellzugriff

| Was suchst du? | Hier klicken |
|---|---|
| 📏 **Testregeln** (wie getestet wird, wann ein Test bestanden ist) | [TESTREGELN.md](TESTREGELN.md) |
| 📊 **Strategie 01: Trendfilter mit Hebel** (Regeln, Ergebnisse) | [Steckbrief](strategien/01_trendfilter_hebel/STECKBRIEF.md) |
| 📄 Bericht 1: Analyse 2x/3x/4x (vor Steuern) | [PDF](strategien/01_trendfilter_hebel/berichte/Trendfilter_Hebel_Analyse.pdf) |
| 📄 Bericht 2: Alles nach deutschen Steuern | [PDF](strategien/01_trendfilter_hebel/berichte/Trendfilter_Hebel_nach_Steuern.pdf) |
| 📄 Bericht 3: Mein Ansatz und die Ideen eines Kollegen im Vergleich | [PDF](strategien/01_trendfilter_hebel/berichte/Trendfilter_vs_Kollege_Vergleich.pdf) |
| 🏦 **Prop Firms: Momentum-Wochenstrategie** (Steckbrief, 100 Challenges) | [Steckbrief](propfirmen/01_momentum_woche/STECKBRIEF.md) · [PDF](propfirmen/01_momentum_woche/berichte/Prop_Challenges_100.pdf) |
| 💻 **Code verstehen** (welche Datei was macht, in welcher Reihenfolge) | [Wegweiser](strategien/01_trendfilter_hebel/code/LIESMICH.md) |
| ❌ Was nicht funktioniert hat und warum | [Verworfen](verworfen/LIESMICH.md) |
| 🧰 Gemeinsame Daten, Steuermodell, Vorlage für neue Strategien | [Gemeinsam](gemeinsam/LIESMICH.md) |

## 📋 Alle Strategien

| Nr. | Strategie | Markt | Status | Rendite p.a. nach Steuer | Kaufen & Halten | Größter Einbruch | Fazit |
|---|---|---|---|---|---|---|---|
| [01](strategien/01_trendfilter_hebel/STECKBRIEF.md) | Trendfilter 2x (+ DD-Stopp) | S&P 500 | 🔬 Backtest fertig | 11,4 % (11,6 % mit Stopp) | 9,5 % | −53 % | Mehr Rendite, aber hohes Risiko und abhängig von großen Crashs |
| [P01](propfirmen/01_momentum_woche/STECKBRIEF.md) | Momentum-Wochenstrategie (Prop Firm) | 22 US/EU-Aktien | 🔬 Backtest fertig | 2,7 % (eigenes Depot) · 9,8 % ohne Kosten (Prop) | 9,4 % (SPY) | −19 % (Prop) | Im eigenen Depot durchgefallen; im Prop-Konto 91 von 100 Challenges bestanden, aber langsam |
| – | ORB-Daytrading | US-Aktien | ❌ verworfen | – | – | – | Kosten fressen den Vorteil auf |
| – | VWAP intraday | Nasdaq 100 | ❌ verworfen | – | – | – | Kein Gewinn nach Kosten |
| – | Donchian / Dual Momentum | 9 ETFs | ❌ verworfen | 3,0 % / 6,4 % (vor Steuer) | 10,6 % | – | Deutlich unter Kaufen und Halten |

**Status:** 💡 Idee → 🔬 Backtest → 🟡 Papierhandel → 🟢 Live mit kleinem Geld → ❌ verworfen

## 📏 Testregeln in Kurzform

Regeln vorher festlegen · kein Blick in die Zukunft · mit Kosten und deutschen Steuern · Vergleich mit Kaufen und Halten
im selben Markt · letzte Jahre getrennt testen · Crashs einzeln anschauen · Steckbrief schreiben.
**Alle Details und die Bestanden-Kriterien: [TESTREGELN.md](TESTREGELN.md)**

## 🗂️ Ordner

| Ordner | Inhalt |
|---|---|
| `strategien/` | Eine Strategie pro Ordner (`01_…`, `02_…`), darin `STECKBRIEF.md`, `berichte/` (PDFs) und `code/` |
| `gemeinsam/` | Von allen Strategien genutzt: Kursdaten, Steuermodelle, PDF-Vorlage |
| `propfirmen/` | Strategien für Prop-Firm-Konten, gleicher Aufbau; dort auch, welche Testregeln im Prop-Fall angepasst sind |
| `verworfen/` | Getestete Ideen, die nicht funktioniert haben |

**Neue Strategie:** Ordner `strategien/NN_name/` anlegen, Steckbrief aus der Vorlage, Zeile oben eintragen.

Keine Anlage- oder Steuerberatung. Backtests zeigen die Vergangenheit, nicht die Zukunft.
