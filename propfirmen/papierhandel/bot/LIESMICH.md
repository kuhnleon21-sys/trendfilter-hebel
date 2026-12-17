# Bot · Propchallenge 91 % automatisch handeln (Windows + MetaTrader 5)

Der Bot macht automatisch, was im [Papierhandel](../LIESMICH.md) sonst von Hand passiert:

| Wann (Börsenzeit, Sommer-/Winterzeit rechnet der Bot selbst) | Was |
|---|---|
| Montag 17:15–17:30 Uhr | Signal berechnen (dieselben Regeln wie im Backtest), **EU-Aktien kaufen** |
| Montag kurz vor US-Schluss (meist 21:45–22:00 Uhr) | **US-Aktien kaufen** |
| Freitag zu denselben Zeiten | **alles verkaufen**, Woche ins Tagebuch, Vergleich mit dem Backtest |
| Immer, alle 5 Minuten | **Wächter:** Fehlt nur noch 1 % bis zum Tages- oder Gesamtlimit, schließt er alles und pausiert |
| Nach 25 Tagen ohne Trade | Mini-Trade gegen die FTMO-Inaktivitätsregel (wenn eingerichtet) |

Je Aktie 20 % des Kontos, ohne Hebel. Das Tagebuch landet wie beim Handeln von Hand in `../journal/`.

## Einrichten (einmalig, ca. 30 Minuten)

1. **Python installieren:** von python.org, Version 3.12. Beim Installieren **„Add python.exe to PATH“ anhaken.**
2. **Repo herunterladen:** auf GitHub „Code → Download ZIP“, entpacken, z. B. nach `C:\trading\trendfilter-hebel`. Oder mit Git: `git clone https://github.com/kuhnleon21-sys/trendfilter-hebel.git`
3. **Pakete installieren:** Eingabeaufforderung öffnen (Windows-Taste, `cmd`), dann
   ```
   cd C:\trading\trendfilter-hebel\propfirmen\papierhandel\bot
   pip install -r requirements.txt
   ```
4. **MetaTrader 5:** Bei FTMO das Demo-Konto (Free Trial) **mit Plattform MT5** anlegen, MT5 installieren und mit den Zugangsdaten von FTMO einloggen. Oben in MT5 den Knopf **„Algo Trading“** einschalten (grün).
5. **Konfiguration:** `konfig.beispiel.json` kopieren und die Kopie `konfig.json` nennen. Erst einmal so lassen (`"echt": false` = Probebetrieb).
6. **Aktiennamen prüfen:** Bei FTMO heißen die Aktien anders als bei Yahoo.
   ```
   python bot.py symbole
   ```
   zeigt die passenden MT5-Namen. Die richtigen in `konfig.json` unter `"symbole"` eintragen, dann
   ```
   python bot.py check
   ```
   Alle 22 sollten „ok“ zeigen. Fehlt eine Aktie bei FTMO, lässt der Bot sie aus (das weicht dann vom Backtest ab).
7. **Startkapital:** In `konfig.json` bei `"startkapital"` die Kontogröße eintragen (z. B. 100000). Daran misst der Wächter die Limits.
8. **Automatisch starten:** `aufgabe_einrichten.bat` doppelklicken. Ab jetzt läuft der Bot Mo–Fr alle 5 Minuten.
9. **Rechner wach halten:** Windows-Einstellungen → System → Energie: „Energiesparmodus“ auf **Nie**. MT5 muss geöffnet und eingeloggt bleiben, du musst am Rechner angemeldet sein (Bildschirm darf aus sein).

## Probebetrieb, dann echt

- **Mindestens 1–2 Wochen mit `"echt": false`:** Der Bot schreibt in `..\journal\bot.log`, was er kaufen und verkaufen würde, schickt aber keine Orders. Vergleiche das montags mit `python ..\papier.py montag --konto 100000`.
- Passt alles: in `konfig.json` `"echt": true` setzen. Ab dann handelt er im Demo-Konto.
- Für die echte Challenge später: dasselbe mit dem Challenge-Konto in MT5 und `"ziel": 0.10` (Phase 1) bzw. `0.05` (Phase 2). Ist das Ziel erreicht, schließt der Bot alles und pausiert.

## Wichtige Befehle

| Befehl | Wofür |
|---|---|
| `python bot.py check` | Verbindung, Modus, alle Aktien mit Positionsgröße |
| `python bot.py status` | Was der Bot gerade weiß (Woche, Signal, Käufe, Stopp) |
| `python bot.py weiter` | Nach einem Stopp durch den Wächter wieder freigeben |
| `python ..\papier.py bilanz` | Überblick und Abbruchregel (wie beim Handeln von Hand) |
| `aufgabe_entfernen.bat` | Bot abschalten |

## Einstellungen in `konfig.json`

| Feld | Bedeutung |
|---|---|
| `echt` | `false` = Probebetrieb ohne Orders, `true` = echte Orders |
| `startkapital` | Kontogröße beim Start, Grundlage für Tages- und Gesamtlimit |
| `anteil` | Anteil des Kontos je Aktie (0.20 = Propchallenge 91 %) |
| `tageslimit`, `gesamtlimit` | FTMO: 0.05 und 0.10 |
| `puffer` | Sicherheitsabstand des Wächters (0.01 = schließt bei −4 % statt −5 %) |
| `ziel` | `null` im Papierhandel; 0.10 bzw. 0.05 in der Challenge |
| `mini_trade_symbol` | z. B. ein Index-CFD; der Bot kauft und verkauft die Mindestgröße, wenn 25 Tage nichts gehandelt wurde |
| `mt5_pfad` | nur nötig, wenn mehrere MT5 installiert sind: Pfad zur `terminal64.exe` |
| `symbole` | Yahoo-Name → MT5-Name je Aktie |

## Was du wissen solltest

- **Der Bot wurde nicht an einem echten MT5 getestet**, nur an einem nachgebauten. Darum zuerst Probebetrieb und Demo-Konto.
- **Der Wächter verändert die Strategie leicht:** Im Backtest gibt es keinen Notausstieg. Er greift aber nur kurz vor einem Limit, an dem die Challenge sonst ohnehin verloren wäre. Er prüft alle 5 Minuten, ein schneller Absturz dazwischen ist möglich.
- **Feiertage:** Ist der Freitag ein Börsenfeiertag (z. B. Karfreitag), verkauft der Bot erst am nächsten Montag vor dem neuen Kauf. Der Backtest hätte diese Woche ausgelassen.
- **Rechner aus = keine Trades.** Verpasst der Bot das EU-Fenster am Montag, kauft er nur die US-Aktien und schreibt das ins Protokoll.
- FTMO erlaubt Bots (Expert Advisors) nach unserem Stand. Bitte vor dem Start in den FTMO-Regeln nachlesen.
