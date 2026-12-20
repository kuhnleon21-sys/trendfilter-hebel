# Trading-Strategien

Meine Suche nach Strategien, die nach Kosten und deutschen Steuern **mehr bringen als einfaches Kaufen und Halten**.

## 🧭 Schnellzugriff

| Was suchst du? | Hier klicken |
|---|---|
| 🧭 **Bot-Leitfaden: Grundgerüst für jeden neuen Bot** (9 Schritte von der Idee bis live, Pflicht und Spielraum) | [BOT_LEITFADEN.md](BOT_LEITFADEN.md) · [Checkliste zum Kopieren](gemeinsam/vorlage_bot_checkliste.md) |
| 📏 **Testregeln** (wie getestet wird, wann ein Test bestanden ist) | [TESTREGELN.md](TESTREGELN.md) |
| 📊 **Strategie 01: Trendfilter mit Hebel** (Regeln, Ergebnisse) | [Steckbrief](strategien/01_trendfilter_hebel/STECKBRIEF.md) |
| 📄 Bericht 1: Analyse 2x/3x/4x (vor Steuern) | [PDF](strategien/01_trendfilter_hebel/berichte/Trendfilter_Hebel_Analyse.pdf) |
| 📄 Bericht 2: Alles nach deutschen Steuern | [PDF](strategien/01_trendfilter_hebel/berichte/Trendfilter_Hebel_nach_Steuern.pdf) |
| 📄 Bericht 3: Trendfilter mit Risiko-Bremsen (DD-Stopp, Vol-Targeting) | [PDF](strategien/01_trendfilter_hebel/berichte/Trendfilter_Risikobremsen.pdf) |
| 🏦 **Prop Firms** (drei Varianten: Propchallenge 91 %, 88 % und 68 %) | [Übersicht](propfirmen/LIESMICH.md) · [PDF 91 %](propfirmen/01_propchallenge_91/berichte/Prop_Challenges_100.pdf) · [PDF 88 %](propfirmen/03_propchallenge_88/berichte/Prop_Challenges_100_Hebel_1_25.pdf) · [PDF 68 %](propfirmen/02_propchallenge_68/berichte/Prop_Challenges_100_Hebel_1_5.pdf) |
| 🏦 **Prop Firms: FTMO-Nachtest** (separat: die drei Varianten unter FTMO-2-Step-Regeln) | [Ergebnisse](propfirmen/ftmo_realistisch/LIESMICH.md) |
| 🏦 **Prop Firms: Papierhandel** (Propchallenge 91 %: Kaufliste jeden Montag, Tagebuch, Abbruchregel) | [Anleitung](propfirmen/papierhandel/LIESMICH.md) |
| 💻 **Code verstehen** (welche Datei was macht, in welcher Reihenfolge) | [Wegweiser](strategien/01_trendfilter_hebel/code/LIESMICH.md) |
| ❌ Was nicht funktioniert hat und warum | [Verworfen](verworfen/LIESMICH.md) |
| 🧰 Gemeinsame Daten, Steuermodell, Vorlage für neue Strategien | [Gemeinsam](gemeinsam/LIESMICH.md) |

## 📋 Alle Strategien

| Nr. | Strategie | Markt | Status | Rendite p.a. nach Steuer | Kaufen & Halten | Größter Einbruch | Fazit |
|---|---|---|---|---|---|---|---|
| [01](strategien/01_trendfilter_hebel/STECKBRIEF.md) | Trendfilter 2x (+ DD-Stopp) | S&P 500 | 🔬 Backtest fertig | 11,4 % (11,6 % mit Stopp) | 9,5 % | −53 % | Mehr Rendite, aber hohes Risiko und abhängig von großen Crashs |
| [P91](propfirmen/01_propchallenge_91/STECKBRIEF.md) | Propchallenge 91 %: Momentum-Woche, ohne Hebel | 22 US/EU-Aktien | 🔬 Backtest fertig | 2,7 % (eigenes Depot) · 8,6 % ohne Kosten (Prop) | 9,4 % (SPY) | −19 % (Prop) | Im eigenen Depot durchgefallen; Prop: 91 von 100 Challenges bestanden, Median 224 Tage |
| [P88](propfirmen/03_propchallenge_88/STECKBRIEF.md) | Propchallenge 88 %: Momentum-Woche, 1,25x Hebel | 22 US/EU-Aktien | 🔬 Backtest fertig | 10,6 % ohne Kosten (Prop) | 10,4 % (SPY, vor Steuer) | −24 % (Prop) | 88 von 100 Challenges bestanden (festes Limit), Median 152 Tage |
| [P68](propfirmen/02_propchallenge_68/STECKBRIEF.md) | Propchallenge 68 %: Momentum-Woche, 1,5x Hebel | 22 US/EU-Aktien | 🔬 Backtest fertig | 12,6 % ohne Kosten (Prop) | 10,4 % (SPY, vor Steuer) | −28 % (Prop) | 68 von 100 Challenges bestanden, Median 96 Tage |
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

**Neuer Bot:** dem [Bot-Leitfaden](BOT_LEITFADEN.md) folgen: Ordner `strategien/NN_name/` anlegen, Checkliste und Steckbrief aus `gemeinsam/` kopieren, Zeile oben eintragen.

Keine Anlage- oder Steuerberatung. Backtests zeigen die Vergangenheit, nicht die Zukunft.
