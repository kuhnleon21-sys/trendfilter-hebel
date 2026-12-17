# Verworfen

Getestete Ideen, die nicht funktioniert haben. Sie bleiben hier, damit sie nicht noch einmal getestet werden.
Die großen Rohdaten (Minutenkurse) sind nicht im Repo, sie lassen sich mit den Skripten neu laden.

## orb_daytrading – Opening Range Breakout (Day-Trading)

- **Idee:** Kaufen, wenn eine Aktie über das Hoch der ersten 15 Handelsminuten ausbricht. Stopp und Ziel vorher festgelegt, vor dem Einstieg per Monte-Carlo („Time Machine“) geprüft. Nur Long.
- **Grundlage:** der `day-trader-skill` von GitHub (Jakeschincariol/day-trader-skill).
- **Ergebnis:** Backtest über 60 Tage −15 %, im Schnitt −0,32 R pro Trade. Mit dem Monte-Carlo-Filter: 0 Trades. Ein Papier-Test wurde vorzeitig gestoppt.
- **Warum verworfen:** Kein Vorteil, Kosten und Spread fressen die kleinen Gewinne.

| Pfad | Inhalt |
|---|---|
| `orb_daytrading/bot/bot.py` | Papier-Trading-Bot (erwartet die Skills, läuft so nicht mehr) |
| `orb_daytrading/backtest/backtest.py` | Walk-Forward-Backtest über 60 Tage → `results.json` (Kursdaten nicht im Repo) |
| `orb_daytrading/trader/` | Einstellungen und letzter Zustand (Watchlist, Pläne, Orders) |

## vwap – VWAP-Strategie für den Nasdaq 100 (QQQ)

- **Idee:** aus der Studie von Zarattini & Aziz: intraday long über dem VWAP, short darunter.
- **Ergebnis:** Mit 1-, 5- und 60-Minuten-Kursen getestet (Yahoo, Polygon ab Dez. 2024). Mit realistischen Handelskosten bleibt kein Gewinn, die Gewinnschwelle liegt unter 0,05 Basispunkten Kosten pro Seite.
- **Warum verworfen:** Funktioniert nur ohne Kosten.

| Pfad | Inhalt |
|---|---|
| `vwap/vwap_test.py` | Backtest (`python3 vwap_test.py polygon` für Polygon-Daten) |
| `vwap/fetch_polygon.py` | Lädt 1-Minuten-Kurse von Polygon (braucht einen API-Schlüssel) |
| `vwap/results*.json` | Ergebnisse |

## Donchian und Dual Momentum (9 ETFs)

Getestet in `strategien/01_trendfilter_hebel/code/schritt1_ideen_vergleich.py`, 2006–2026, vor Steuer:
Donchian 55/20 3,0 % p.a., Dual Momentum (Top 2) 6,4 % p.a., S&P 500 halten 10,6 % p.a.
**Warum verworfen:** Deutlich weniger Rendite als Kaufen und Halten. Der Trendfilter auf den S&P 500 war der beste Kandidat und wurde zu Strategie 01.
