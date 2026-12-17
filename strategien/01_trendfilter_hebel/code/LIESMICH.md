# Code von Strategie 01 – so hängt alles zusammen

Die Dateien sind **in der Reihenfolge nummeriert, in der sie entstanden sind** und in der man sie lesen sollte.
Jede Datei erklärt oben in einem Kasten, welche Frage sie beantwortet, welche Regeln gelten und was herauskommt.

```
grundlagen.py                 Kursdaten, Zinsen, Monatsenden, Krisen  ← alle anderen holen sich die Daten hier
   │
   ├─ schritt1_ideen_vergleich.py     Welche einfache Idee lohnt sich?  (Trendfilter, Donchian, Dual Momentum)
   ├─ schritt2_hebel_1x_bis_5x.py     Trendfilter mit 1x bis 5x Hebel  (erste Erkundung)
   │
   └─ schritt3_kennzahlen.py          Herzstück: simuliere_strategie()  →  report/kpi.json …      →  bericht1_analyse.py
         └─ schritt4_steuern.py       + deutsches Steuermodell          →  report/tax_*.json     →  bericht2_steuern.py
               └─ schritt5_risikobremsen.py  + DD-Stopp, Vol-Targeting  →  report/overlay.json   →  bericht3_vergleich_kollege.py
```

| Datei | Beantwortet die Frage | Ergebnis |
|---|---|---|
| `grundlagen.py` | Woher kommen die Daten? | Kurse, Zinsen, Monatsenden für alle Schritte |
| `schritt1_ideen_vergleich.py` | Welche einfache Strategie ist einen genaueren Blick wert? | Tabelle in der Konsole |
| `schritt2_hebel_1x_bis_5x.py` | Bringt Hebel mit Trendfilter mehr Rendite? | Tabelle in der Konsole |
| `schritt3_kennzahlen.py` | Wie gut sind 2x, 3x, 4x genau (Einbrüche, Krisen, Monte-Carlo, letzte Jahre)? | `report/kpi.json` u. a. |
| `schritt4_steuern.py` | Was bleibt nach deutschen Steuern? | `report/tax_*.json` |
| `schritt5_risikobremsen.py` | Helfen DD-Stopp oder Vol-Targeting (Ideen eines Kollegen)? | `report/overlay.json` |
| `bericht1_analyse.py` | – | Bericht 1 (PDF) |
| `bericht2_steuern.py` | – | Bericht 2 (PDF) |
| `bericht3_vergleich_kollege.py` | – | Bericht 3 (PDF) |
| `alles_neu_berechnen.sh` | – | Lädt fehlende Kursdaten, rechnet Schritt 3–5 neu und baut alle drei PDFs |

Das Steuermodell selbst liegt in `../../../gemeinsam/steuer/aktien_etf.py` (Funktion `depot_nach_steuern`),
damit auch künftige Strategien es benutzen können.

## Wörter, die im Code oft vorkommen

| Im Code | Bedeutung |
|---|---|
| `tage` | Liste der Handelstage |
| `kurse` | Schlusskurse inklusive Dividenden |
| `depot` / `verlauf` | Depotwert an jedem Tag (in Schritt 3 startet er bei 1,0, sonst bei 10.000 €) |
| `hebel` | 1 = normaler ETF, 2 = doppelt, 3 = dreifach |
| `modus` | `"halten"` = immer investiert, `"monatsende"` = Filter am Monatsende, `"taeglich"` = Filter jeden Tag |
| `investiert` | für jeden Tag: im ETF (True) oder in Cash (False) |
| `auftrag` | Signal von heute, das morgen gehandelt wird (kein Blick in die Zukunft) |
| `linie` | 200-Tage-Durchschnitt des Index |
| `einbruch` | größter Verlust vom bisherigen Hoch (Drawdown) |
| `rendite_pro_jahr` / `cagr` | durchschnittliche Rendite pro Jahr |
| `teilfreistellung` | steuerfreier Anteil: 0,30 bei Aktien-ETFs, 0 bei Swap-ETFs und ETPs |

Die Felder in den JSON-Dateien (`cagr`, `mdd`, `sharpe` …) haben englische Kurznamen, weil die Berichte sie so lesen.

## Neu rechnen

Die Kursdaten liegen nicht im Repo. Das Skript lädt sie beim ersten Mal von Yahoo Finance
(`gemeinsam/daten/lade_kursdaten.py`). Frisch geladene Kurse können in den hinteren Nachkommastellen
leicht von den Berichten abweichen, weil Yahoo bereinigte Kurse nachträglich anpasst.

```bash
./alles_neu_berechnen.sh
```
