# 01 · Trendfilter mit Hebel

| | |
|---|---|
| **Status** | 🔬 Backtest fertig · nächste Stufe: Papierhandel |
| **Markt** | S&P 500 (Hauptmarkt), Nasdaq 100 (zum Vergleich) |
| **Vergleichsmaßstab** | Index-ETF kaufen und halten |
| **Steuermodell** | `gemeinsam/steuer/aktien_etf.py` (Abgeltungsteuer, Teilfreistellung, Vorabpauschale) |
| **Handel** | ca. 1–2 Wechsel pro Jahr (mit DD-Stopp tägliche Prüfung nötig) |
| **Begonnen** | Dezember 2026 |

## Regeln auf einen Blick

| | Regel |
|---|---|
| **Prüfen** | Am letzten Handelstag jedes Monats: Liegt der Index über seinem 200-Tage-Durchschnitt? |
| **Kaufen** | Ja → 2x-gehebelten ETF auf den Index halten |
| **Verkaufen** | Nein → verkaufen, Geld verzinst parken |
| **Notausstieg (optional, DD-Stopp)** | Täglich: Liegt der Index 12 % oder mehr unter seinem Hoch der letzten 3 Monate → sofort verkaufen. Wieder rein erst am nächsten Monatsende, wenn der Trend stimmt |
| **Handel** | Am nächsten Handelstag nach dem Signal |

Wie getestet wurde und wann ein Test als bestanden gilt: [`TESTREGELN.md`](../../TESTREGELN.md)

**Ziel:** mehr Rendite als einfach einen Index-ETF zu kaufen und zu halten.

## Ergebnisse (S&P 500, 1993–2026, Start 10.000)

| Variante | Rendite p.a. vor Steuer | Rendite p.a. nach Steuer | Größter Einbruch |
|---|---|---|---|
| 1x Kaufen & Halten | 10,4 % | 9,5 % | −55 % |
| 2x mit Filter (Swap-ETF) | 14,7 % | 11,5 % | −48 % |
| 2x mit Filter (Aktienfonds, Teilfreistellung) | 14,7 % | 12,4 % | −48 % |
| 50 % ETF + 50 % 2x mit Filter | 13,1 % | 10,7 % | −45 % (nach Steuer) |
| Vol-Targeting + Filter (max. 2x) | 12,9 % | 9,8 % | −35 % |

**Kernaussagen**

- Vor Steuern schlägt 2x mit Filter den ETF deutlich, nach deutschen Steuern bleiben 2–3 Prozentpunkte pro Jahr.
- Der Vorsprung entsteht fast nur in großen, langsamen Bärenmärkten (2000–2002, 2008). Seit 2020 lag die Strategie beim S&P 500 hinter dem ETF.
- Die Sharpe Ratio ist kaum besser als beim ETF (Kritik eines Kollegen aus der Trading-Gruppe). Vol-Targeting verbessert das Risiko (Einbruch −35 % statt −55 %), bringt nach Steuern aber kaum Mehrrendite.
- DD-Stopp (Vorschlag des Kollegen: raus, wenn der Index 12 % unter seinem 3-Monats-Hoch liegt): S&P 500 11,6 % statt 11,4 % nach Steuer (Overlay-Rechnung), Nasdaq 100 14,9 % statt 13,3 %. Sinnvoll, wenn ein Bot täglich prüft.
- 3x und 4x: mehr Rendite im Rückblick, aber Einbrüche bis −96 %. Nicht empfohlen.

## Ordner

| Pfad | Inhalt |
|---|---|
| `berichte/Trendfilter_Hebel_Analyse.pdf` | Erster Bericht: 2x/3x/4x vor Steuern (in der Trading-Gruppe geteilt) |
| `berichte/Trendfilter_Hebel_nach_Steuern.pdf` | Zweiter Bericht: alles nach deutscher Besteuerung |
| `berichte/Trendfilter_vs_Kollege_Vergleich.pdf` | Dritter Bericht: mein Ansatz gegenüber den Ideen eines Kollegen (DD-Stopp, Vol-Targeting) |
| `code/LIESMICH.md` | **Wegweiser durch den Code**: welche Datei was macht, in welcher Reihenfolge |
| `code/grundlagen.py` | Kursdaten, Zinsen, Monatsenden, Krisen für alle Schritte |
| `code/schritt1_ideen_vergleich.py` | Erster Vergleich: Trendfilter, Donchian, Dual Momentum |
| `code/schritt2_hebel_1x_bis_5x.py` | Erster Hebel-Test 1x–5x (Konsolenausgabe) |
| `code/schritt3_kennzahlen.py` | Alle Kennzahlen für Bericht 1 → `code/report/*.json` |
| `code/schritt4_steuern.py` | Nach deutschen Steuern → `code/report/tax_*.json` |
| `code/schritt5_risikobremsen.py` | DD-Stopp und Vol-Targeting (bis 2x, bis 3x, ohne Hebel wie die Grundidee des Kollegen) → `code/report/overlay.json` |
| `code/bericht1_analyse.py`, `code/bericht2_steuern.py`, `code/bericht3_vergleich_kollege.py` | Erzeugen die Berichte |
| `code/alles_neu_berechnen.sh` | Rechnet alles neu und legt alle PDFs in `berichte/` |
| `../../gemeinsam/daten/` | Tageskurse von Yahoo Finance (SPY, QQQ u. a., ^IRX für Zinsen). Nicht im Repo, werden mit `lade_kursdaten.py` geladen |

## Neu berechnen

```bash
cd strategien/01_trendfilter_hebel/code && ./alles_neu_berechnen.sh    # lädt fehlende Kursdaten automatisch
```

## Annahmen und Grenzen

- Hebel-ETFs aus Indexkursen nachgebaut: tägliche Neugewichtung, Gebühr 0,9–1,0 % p.a., Finanzierung zum Geldmarktzins + 0,4 %.
- Signal am Monatsende, Handel am nächsten Tag, 0,1 % Kosten pro Wechsel, Dividenden enthalten.
- Steuern: heutiges deutsches Recht auf den ganzen Zeitraum, ohne Kirchensteuer, Basiszins vor 2018 geschätzt, Wechselkurs ignoriert.
- Rückblick auf eine sehr gute Phase des US-Markts. Keine Anlage- oder Steuerberatung.

## Prüfmethoden

80/20-Aufteilung, Monte-Carlo und Perzentil-Notbremse stammen aus einem Trading-Kurs (nicht im Repo).
