# FTMO-realistisch · Nachtest der drei Prop-Varianten

Die Quoten in den Ordnernamen (91 %, 88 %, 68 %) stammen aus einem **vereinfachten** Challenge-Test: nur Phase 1, Tageslimit nur mit Schlusskursen gegen den Vortag, ohne Übernachtgebühren und Wechselkurse.
Dieser Nachtest spielt dieselben 100 Starts unter den Regeln von **FTMO 2-Step** durch. Ergebnis: **Die echten Chancen sind deutlich kleiner.**

## Ergebnis (100 Challenges je Zeile, beide Phasen müssen bestanden werden)

| Variante | Vereinfachter Test (nur Phase 1) | **FTMO realistisch** | FTMO streng | Median bis Phase 2 bestanden (realistisch) | Letzte 20 Starts (realistisch) |
|---|---|---|---|---|---|
| [Propchallenge 91 %](../01_propchallenge_91/STECKBRIEF.md) · 1x | 91 | **53** | 17 | 332 Tage | 6 von 20 |
| [Propchallenge 88 %](../03_propchallenge_88/STECKBRIEF.md) · 1,25x | 88 | **30** | 13 | 182 Tage | 4 von 20 |
| [Propchallenge 68 %](../02_propchallenge_68/STECKBRIEF.md) · 1,5x | 68 | **18** | 6 | 113 Tage | 1 von 20 |

- **Realistisch:** Spread 0,02 % je Kauf/Verkauf, Übernachtgebühr Zins + 2,5 % p. a., Tagestief zur Hälfte angesetzt, Tageslimit ab Saldo um Mitternacht (Wortlaut der FTMO-FAQ).
- **Streng:** Spread 0,05 %, Übernachtgebühr Zins + 5 % p. a., alle Aktien gleichzeitig auf Tagestief, Tageslimit ab dem höheren Wert von Saldo und Equity (so beschreiben es manche Ratgeber).

**Folge:** Unter FTMO-Regeln ist **ohne Hebel (1x) am besten.** Der Hebel macht die Challenge nicht mehr sinnvoll schneller, er lässt sie nur öfter scheitern.

## Was kostet wie viel? (bestanden von 100)

| Schritt | 1x | 1,25x | 1,5x |
|---|---|---|---|
| 0 Wie bisher (Kontrolle: bildet den alten Test nach) | 89 | 87 | 71 |
| 1 + Tageslimit ab Saldo um Mitternacht | 85 | 75 | 60 |
| 2 + Verlust während des Tages (Tagestief zur Hälfte) | 77 | 64 | 51 |
| 3 + Spread 0,02 % und Übernachtgebühr | 75 | 58 | 47 |
| 4 + Wechselkurs EUR/USD bei den EU-Aktien | 74 | 50 | 40 |
| **5 + Phase 2 (+5 %) = FTMO realistisch** | **53** | **30** | **18** |
| 5b wie 5, aber jeden Abend schließen und neu eröffnen | 54 | 39 | 26 |
| 6 FTMO streng | 17 | 13 | 6 |

Die Kontrolle (Schritt 0) liegt nah an den alten Werten 91 / 88 / 68. Kleine Abweichung: Hier startet jede Challenge in Cash und kauft erst am nächsten Montag.

## Die drei wichtigsten Erkenntnisse

1. **Das Tageslimit ist in Wahrheit ein Wochenlimit.** FTMO misst den Tagesverlust ab dem *Saldo* um Mitternacht, offene Verluste zählen mit. Die Strategie verkauft erst am Freitag, also bleibt der Saldo die ganze Woche gleich: Fällt das Depot von Montag bis Donnerstag um 5 % des Startkapitals, ist die Challenge vorbei. Mit Hebel passiert das oft.
2. **Phase 2 kostet ein Viertel bis über die Hälfte der Erfolge.** Phase 2 beginnt oft nach einem starken Lauf des Marktes, kurz vor Rücksetzern.
3. **Die letzten Jahre sind schwach.** Von den letzten 20 Starts (ab etwa 2022) bestehen ohne Hebel nur 6, mit 1,5x nur 1. Das passt zur schwachen Rendite der Strategie seit 10/2022.

Jeden Abend schließen und neu eröffnen (5b) setzt das Tageslimit täglich zurück und spart die Übernachtgebühr, kostet aber doppelten Spread. Es hilft bei Hebel etwas, ändert am Gesamtbild aber nichts.

## Grenzen dieses Tests

- **Tagesverlauf geschätzt:** Ohne Minutendaten ist unklar, wie tief das Depot während des Tages wirklich fiel. „Mittel“ und „streng“ geben die Spanne an.
- **FTMO-Regeln** laut FAQ und Ratgebern, Stand Dezember 2026. Vor dem Kauf auf der offiziellen Seite (Trading Objectives) prüfen, besonders die Berechnung des Tageslimits und die Übernachtgebühren der Aktien-CFDs.
- **Inaktivität:** Bei rund der Hälfte der Challenges vergehen mehr als 30 Tage ohne Trade (Strategie in Cash). Angenommen ist, dass ein Mini-Trade das Konto offen hält.
- Weiterhin: Aktienliste im Nachhinein gewählt, die 100 Starts überlappen, nicht alle 22 Aktien sind bei FTMO sicher handelbar.

## Code

`code/ftmo_test.py` nutzt Kurse und Signale aus [`01_propchallenge_91/code/grundlagen.py`](../01_propchallenge_91/code/grundlagen.py) (für alle drei Varianten gleich) und lädt zusätzlich EUR/USD von Yahoo. Neu rechnen: `code/alles_neu_berechnen.sh`. Alle Zahlen: `code/report/ftmo.json`.
