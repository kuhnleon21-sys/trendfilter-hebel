# Trading-Strategien

Meine Suche nach Strategien, die nach Kosten und deutschen Steuern mehr bringen als einfaches Kaufen und Halten.
Jede Strategie hat einen eigenen Ordner mit Steckbrief, Code und Berichten.

## Übersicht

| Nr. | Strategie | Markt | Status | Rendite p.a. nach Steuer | Vergleich (halten) | Größter Einbruch | Fazit |
|---|---|---|---|---|---|---|---|
| [01](strategien/01_trendfilter_hebel/STECKBRIEF.md) | Trendfilter 2x (+ DD-Stopp) | S&P 500 | 🔬 Backtest fertig | 11,4 % (11,6 % mit Stopp) | 9,5 % | −53 % | Mehr Rendite, aber hohes Risiko und abhängig von großen Crashs |
| – | [ORB-Daytrading](verworfen/LIESMICH.md) | US-Aktien | ❌ verworfen | – | – | – | Kosten fressen den Vorteil auf |
| – | [VWAP intraday](verworfen/LIESMICH.md) | Nasdaq 100 | ❌ verworfen | – | – | – | Kein Gewinn nach Kosten |
| – | Donchian / Dual Momentum | 9 ETFs | ❌ verworfen | 3,0 % / 6,4 % (vor Steuer) | 10,6 % | – | Deutlich unter Kaufen und Halten (Test in `01/code/daily_test.py`) |

**Status:** 💡 Idee → 🔬 Backtest → 🟡 Papierhandel → 🟢 Live mit kleinem Geld → ❌ verworfen

## Testregeln (gelten für jede Strategie)

1. Die Regeln werden **vor** dem Test festgelegt und danach nicht mehr nachgebessert.
2. Gerechnet wird **mit Kosten und deutschen Steuern** (Steuermodell passend zum Markt, siehe `gemeinsam/steuer/`).
3. Verglichen wird mit **Kaufen und Halten im selben Markt** (Index-ETF, die Aktie, Bitcoin …).
4. Immer ein Test auf den **letzten Jahren**, die beim Entwickeln nicht benutzt wurden (z. B. 80/20).
5. Jede Strategie bekommt einen **Steckbrief** (Vorlage: `gemeinsam/vorlage_steckbrief.md`).
6. Eine Strategie kommt nur eine Stufe weiter, wenn sie den Test besteht.

## Ordner

| Pfad | Inhalt |
|---|---|
| `strategien/` | Eine Strategie pro Ordner, durchnummeriert (`01_…`, `02_…`) |
| `gemeinsam/` | Von allen Strategien genutzt: Kursdaten, Steuermodelle, PDF-Vorlage ([Erklärung](gemeinsam/LIESMICH.md)) |
| `verworfen/` | Getestete Ideen, die nicht funktioniert haben, mit Begründung |

## Neue Strategie anlegen

1. Ordner `strategien/NN_name/` mit `STECKBRIEF.md` (aus der Vorlage), `code/` und `berichte/` anlegen.
2. Zeile in die Übersicht oben eintragen (Status 💡).
3. Testregeln befolgen, Ergebnis und Status hier nachtragen.

Keine Anlage- oder Steuerberatung. Backtests zeigen die Vergangenheit, nicht die Zukunft.
