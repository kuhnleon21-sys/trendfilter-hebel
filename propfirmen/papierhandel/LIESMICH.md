# Papierhandel · Propchallenge 91 % (Momentum-Woche, ohne Hebel)

Bevor echtes Geld in eine Challenge geht, wird die Strategie **8 bis 12 Wochen auf einem Demo-Konto** gehandelt, am besten in der kostenlosen FTMO-Testversion (echte Regeln und Gebühren).
Geprüft wird nicht, ob die Challenge bestanden wird (dafür ist die Zeit zu kurz), sondern **ob Kauf, Verkauf und Gebühren so laufen wie im Backtest.**

Gehandelt wird nur die Variante **ohne Hebel** (20 % des Kontos je Aktie). Die Varianten 88 % und 68 % kaufen dieselben Aktien, nur mehr davon. Ihre Ergebnisse lassen sich aus dem Tagebuch hochrechnen.

**Automatisch statt von Hand:** Der [Bot](bot/LIESMICH.md) erledigt Kauf, Verkauf und Tagebuch selbst (Windows + MetaTrader 5).

## Ablauf jede Woche (von Hand)

| Wann | Was | Befehl |
|---|---|---|
| **Montag ab 15:30 Uhr** (US-Börse offen) | Signal holen: Marktfilter an? Welche Aktien, wie viele Stück? | `python3 papier.py montag --konto 100000` |
| Montag vor 17:30 Uhr | EU-Aktien kaufen (kurz vor Börsenschluss) | von Hand im Demo-Konto |
| Montag vor 22:00 Uhr | US-Aktien kaufen (kurz vor Börsenschluss) | von Hand |
| Montag bis Freitag | Tiefsten Kontostand merken (Tageslimit: nie mehr als 5 % des Startkapitals unter dem Saldo vom Montag) | – |
| **Freitag** vor 17:30 / 22:00 Uhr | Alles verkaufen, EU- und US-Aktien jeweils kurz vor Schluss | von Hand |
| Freitag nach 22:00 Uhr | Kontostand und tiefsten Stand eintragen, Vergleich mit dem Backtest | `python3 papier.py freitag --konto 100850 --tief 99400` |
| Jederzeit | Überblick und Abbruchregel | `python3 papier.py bilanz` |

`--konto` ist immer der aktuelle Kontostand in USD. Bei einem anderen Startkapital als 100.000: `--start 10000` beim Freitag-Befehl.
Wochen nachtragen: `--datum 2027-01-11`. Ohne neue Kurse: `--offline`.

**Keine Aktie diese Woche** (Marktfilter aus oder keine Kandidaten): nichts tun, nur am Freitag den unveränderten Kontostand eintragen. Wenn seit 30 Tagen kein Trade war: einen Mini-Trade machen, sonst schließt FTMO das Konto wegen Inaktivität.

**Woche ausgelassen:** Wenn der Freitag davor oder der Freitag danach kein Handelstag ist (z. B. Karfreitag), handelt auch der Backtest nicht. Das Skript meldet es am Montag; den kommenden Freitag bitte selbst prüfen.

## Abbruchregel (vor dem Start festgelegt)

Erst ab **8 Handelswochen** bewertet. **Stopp**, wenn eins davon zutrifft:

1. Je Handelswoche im Schnitt mehr als **0,15 %** schlechter als der Backtest (zu hohe Gebühren, Spreads, schlechte Ausführung).
2. Zusammen mehr als **3 Prozentpunkte** hinter dem Backtest.

Einzelne Wochen mit mehr als 1,5 Prozentpunkten Abweichung werden gemeldet und einzeln geprüft (falsche Stückzahl, verpasster Schlusskurs).
Trifft nichts davon zu, verhält sich der Papierhandel wie der Backtest: **nächster Schritt ist die echte Challenge.**

Zusätzlich im Demo-Konto prüfen und notieren:
- Sind alle 22 Aktien handelbar? Fehlende Aktien in `journal/trades.csv` als Notiz vermerken.
- Wie hoch sind die Übernachtgebühren je Aktie wirklich (Spalte `gebuehren_usd`)?
- Wie zeigt die Plattform das Tageslimit an (ab Saldo oder ab Equity)?

## Dateien

| Datei | Inhalt |
|---|---|
| `papier.py` | Montag: Signal und Kaufliste · Freitag: Ergebnis eintragen und mit dem Backtest vergleichen · Bilanz |
| `signal_kern.py` | Die Regeln der Strategie, ohne festen Stichtag (lädt frische Kurse von Yahoo, nicht im Repo) |
| `pruefen.py` | Beweis, dass `signal_kern.py` für alle 1.032 Wochen seit 2006 dieselben Aktien wählt wie der Backtest |
| `bot/` | Automatischer Handel mit MetaTrader 5 unter Windows, siehe [bot/LIESMICH.md](bot/LIESMICH.md) |
| `journal/` | Dein Tagebuch (`trades.csv`, `wochen.csv`). Liegt nicht im Repo, weil es deine Kontodaten enthält |

Braucht Python mit `numpy` und `pandas`. Die Strategie: [Steckbrief Propchallenge 91 %](../01_propchallenge_91/STECKBRIEF.md).
