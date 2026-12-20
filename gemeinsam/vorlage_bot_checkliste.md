# Checkliste: NN · Name des Bots

In den Projektordner kopieren und unterwegs abhaken. Erklärung zu jedem Punkt: [BOT_LEITFADEN.md](../BOT_LEITFADEN.md).
🔒 = Pflicht · 🔧 = Spielraum (Abweichung im Steckbrief begründen)

**Bot-Art:** Langfrist/ETF ☐ · Swing/Aktien ☐ · Daytrading ☐ · Prop Firm ☐ · Krypto ☐

## 1. Idee
- [ ] 🔒 Idee als prüfbare Frage formuliert
- [ ] 🔒 In einem Satz begründet, warum es funktionieren sollte
- [ ] 🔒 Vergleichsmaßstab festgelegt (meist Kaufen und Halten im selben Markt)

## 2. Daten
- [ ] 🔒 Quelle und Zeitraum notiert
- [ ] 🔒 Auf Lücken, Ausreißer, Splits/Dividenden geprüft
- [ ] 🔧 Genug Historie für die Bot-Art (siehe Leitfaden)
- [ ] 🔒 Rohdaten nicht im Repo, Lade-Skript vorhanden

## 3. Regeln
- [ ] 🔒 Einstieg eindeutig
- [ ] 🔒 Ausstieg eindeutig
- [ ] 🔒 Positionsgröße eindeutig
- [ ] 🔒 Kein Blick in die Zukunft (Signal bei t, Handel frühestens danach)
- [ ] 🔒 Regeln im Steckbrief **vor** dem Test eingetragen

## 4. Backtest
- [ ] 🔒 Automatisch über den ganzen Zeitraum
- [ ] 🔒 Mit Kosten (Kommission, Spread, Schlupf, Finanzierung)
- [ ] 🔧 Mit Steuern passend zum Markt

## 5. Auswerten
- [ ] 🔒 Rendite pro Jahr, größter Einbruch, Kapitalkurve, Vergleich mit Kaufen und Halten
- [ ] 🔒 Bei vielen Trades: Durchschnitts-Trade deutlich über den Kosten
- [ ] 🔒 Bei vielen Trades: Profitfaktor (Richtwert 1,2 bis 2) und Trefferquote

## 6. Robustheit (Monte-Carlo)
- [ ] 🔒 Mindestens 1.000 Durchläufe
- [ ] 🔒 Median im Plus
- [ ] 🔒 Höchstens 5 bis 10 % der Durchläufe im Minus
- [ ] 🔒 75. und 95. Perzentil des Einbruchs notiert (für Größe und Stopp-Regeln)
- [ ] 🔧 Methode passend zur Bot-Art (Trades / Zeitblöcke / Challenges)

## 7. Überanpassung
- [ ] 🔒 Jede Regel hat eine logische Begründung
- [ ] 🔒 Letzte 20 % getrennt getestet, nicht deutlich schlechter
- [ ] 🔒 Nachbarwerte der Einstellungen getestet, nicht nur ein Glückswert gut
- [ ] 🔧 Optimiert erst grob, dann fein

## 8. Papierhandel
- [ ] 🔒 Demo-/Papierkonto läuft
- [ ] 🔒 Signale, Orders, Preise stimmen mit dem Backtest überein
- [ ] 🔒 Tagebuch geführt
- [ ] 🔧 Dauer passend zur Bot-Art
- [ ] 🔒 **Ausdrückliche eigene Freigabe** für echtes Geld

## 9. Live
- [ ] 🔒 Positionsgröße aus verkraftbarem Verlust ÷ realistischem Einbruch berechnet (anfangs kleiner)
- [ ] 🔒 Stopp-Regeln vor dem Start im Steckbrief notiert:
  - Bremsen bei Einbruch = ______ (75. Perzentil)
  - Harter Stopp bei Einbruch = ______ (95. Perzentil)
  - Prop Firm: eigener Stopp bei ______, also vor dem Firmenlimit von ______
- [ ] 🔒 Überwachung eingerichtet: Rendite/Durchschnitts-Trade live vs. Backtest, Einbruch live vs. erwartet
- [ ] 🔒 Keine Eingriffe von Hand, Änderungen nur im Backtest
- [ ] 🔒 Bei mehreren Bots: Gleichlauf mit den anderen Bots geprüft

## Entscheidung
- [ ] Weiter zur nächsten Stufe / verworfen, weil: …
